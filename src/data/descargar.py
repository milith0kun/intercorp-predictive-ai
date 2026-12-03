"""Descarga los datos originales y registra su procedencia.

Uso (desde la raíz del proyecto):
    .venv\\Scripts\\python.exe -I src\\data\\descargar.py            # solo lo que falta
    .venv\\Scripts\\python.exe -I src\\data\\descargar.py --forzar   # vuelve a descargar todo

Los archivos de data/raw no se editan a mano.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import logging
import time
import warnings
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import pandas as pd
import requests
import yfinance as yf

RAIZ = Path(__file__).resolve().parents[2]
CRUDO = RAIZ / "data" / "raw"
MANIFIESTO = CRUDO / "manifiesto.json"
AGENTE = {"User-Agent": "research-client/1.0"}
PAUSA = 1.5  # segundos entre peticiones, para no cargar los servidores

URL_BVL = "https://dataondemand.bvl.com.pe/v1/issuers/stock/{nemonico}"
URL_BCRP = "https://estadisticas.bcrp.gob.pe/estadisticas/series/api/{codigo}/json/{desde}/{hasta}"

CONDICIONES = {
    "bvl": "API pública que usa bvl.com.pe. Condiciones de uso no verificadas: solo uso académico.",
    "yahoo": "Obtenido con yfinance (cliente no oficial). Las condiciones de Yahoo limitan la redistribución: solo uso académico.",
    "bcrp": "Series estadísticas de BCRPData. Citar al Banco Central de Reserva del Perú.",
}


def pedir(url: str, params: dict | None = None) -> requests.Response:
    """GET con hasta tres intentos ante fallos transitorios."""
    ultimo = None
    for intento in range(3):
        try:
            r = requests.get(url, params=params, headers=AGENTE, timeout=120)
            if r.status_code in (401, 403):
                raise PermissionError(f"Acceso denegado ({r.status_code}) en {url}. No se fuerza.")
            r.raise_for_status()
            return r
        except PermissionError:
            raise
        except requests.RequestException as error:
            ultimo = error
            time.sleep(5 * (intento + 1))
    raise RuntimeError(f"No se pudo descargar {url}: {ultimo}")


def registrar(manifiesto: dict, fuente: str, ident: str, ruta: Path, url: str,
              filas: int, desde: str | None, hasta: str | None) -> None:
    manifiesto[f"{fuente}:{ident}"] = {
        "fuente": fuente,
        "identificador": ident,
        "archivo": ruta.relative_to(RAIZ).as_posix(),
        "url": url,
        "fecha_descarga_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "filas": filas,
        "desde": desde,
        "hasta": hasta,
        "sha256": hashlib.sha256(ruta.read_bytes()).hexdigest(),
        "condiciones": CONDICIONES[fuente],
    }
    MANIFIESTO.write_text(json.dumps(manifiesto, ensure_ascii=False, indent=2), encoding="utf-8")


def descargar_bvl(nemonico: str, inicio: date, corte: date, manifiesto: dict) -> int:
    ruta = CRUDO / "bvl" / f"{nemonico}.json"
    # Los extremos de la API de la BVL son excluyentes: se amplía un día a cada lado.
    params = {"startDate": (inicio - timedelta(days=1)).isoformat(),
              "endDate": (corte + timedelta(days=1)).isoformat()}
    r = pedir(URL_BVL.format(nemonico=nemonico), params)
    datos = r.json()
    if not isinstance(datos, list) or not datos:
        raise ValueError("respuesta vacía o con formato inesperado")
    ruta.write_bytes(r.content)
    fechas = sorted(x["date"] for x in datos)
    registrar(manifiesto, "bvl", nemonico, ruta, r.url, len(datos), fechas[0], fechas[-1])
    return len(datos)


def descargar_yahoo(ticker: str, inicio: date, corte: date, manifiesto: dict) -> int:
    ruta = CRUDO / "yahoo" / f"{ticker.replace('^', 'idx_').replace('=', '_')}.csv"
    h = yf.Ticker(ticker).history(start=inicio.isoformat(), end=(corte + timedelta(days=1)).isoformat(),
                                  auto_adjust=False)
    if h.empty:
        raise ValueError("Yahoo no devolvió datos")
    h.index = pd.Index([d.date().isoformat() for d in h.index], name="date")
    h.to_csv(ruta, encoding="utf-8")
    url = f"https://finance.yahoo.com/quote/{ticker}/history/"
    registrar(manifiesto, "yahoo", ticker, ruta, url, len(h), h.index.min(), h.index.max())
    return len(h)


def descargar_bcrp(codigo: str, inicio: date, corte: date, manifiesto: dict) -> int:
    ruta = CRUDO / "bcrp" / f"{codigo}.json"
    url = URL_BCRP.format(codigo=codigo, desde=inicio.isoformat(), hasta=corte.isoformat())
    r = pedir(url)
    datos = json.loads(r.content.decode("utf-8-sig"))
    periodos = datos["periods"]
    ruta.write_bytes(r.content)
    con_dato = [p["name"] for p in periodos if p["values"][0] != "n.d."]
    registrar(manifiesto, "bcrp", codigo, ruta, url, len(con_dato),
              con_dato[0] if con_dato else None, con_dato[-1] if con_dato else None)
    return len(con_dato)


def main() -> None:
    analizador = argparse.ArgumentParser()
    analizador.add_argument("--forzar", action="store_true")
    args = analizador.parse_args()

    warnings.filterwarnings("ignore")
    logging.getLogger("yfinance").setLevel(logging.CRITICAL)

    cfg = json.loads((RAIZ / "configs" / "fuentes.json").read_text(encoding="utf-8"))
    inicio, corte = date.fromisoformat(cfg["inicio"]), date.fromisoformat(cfg["fecha_corte"])
    manifiesto = json.loads(MANIFIESTO.read_text(encoding="utf-8")) if MANIFIESTO.exists() else {}

    funciones = {"bvl": descargar_bvl, "yahoo": descargar_yahoo, "bcrp": descargar_bcrp}
    fallos = []
    for fuente, funcion in funciones.items():
        (CRUDO / fuente).mkdir(parents=True, exist_ok=True)
        for ident in cfg[fuente]:
            clave = f"{fuente}:{ident}"
            if not args.forzar and clave in manifiesto and (RAIZ / manifiesto[clave]["archivo"]).exists():
                print(f"{clave:22s} ya descargado")
                continue
            try:
                filas = funcion(ident, inicio, corte, manifiesto)
                print(f"{clave:22s} {filas:6d} filas")
            except Exception as error:  # una fuente caída no detiene el resto
                fallos.append((clave, f"{type(error).__name__}: {error}"))
                print(f"{clave:22s} FALLÓ  {type(error).__name__}: {str(error)[:120]}")
            time.sleep(PAUSA)

    (CRUDO / "fallos.json").write_text(json.dumps(fallos, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nDescargas registradas: {len(manifiesto)}  |  fallos en esta ejecución: {len(fallos)}")


if __name__ == "__main__":
    main()
