"""Convierte data/raw en tres tablas planas y las empaqueta para Colab.

Uso:
    .venv\\Scripts\\python.exe -I src\\data\\preparar.py

No corrige ni rellena valores: los ceros y los "n.d." se conservan o se omiten tal
como llegan; el tratamiento queda a la vista en el notebook.
"""

from __future__ import annotations

import hashlib
import json
import zipfile
from datetime import date
from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parents[2]
CRUDO = RAIZ / "data" / "raw"
PROCESADO = RAIZ / "data" / "processed"
ZIP_COLAB = RAIZ / "data" / "colab" / "datos_ifs_bvl.zip"

MESES = {"Ene": 1, "Feb": 2, "Mar": 3, "Abr": 4, "May": 5, "Jun": 6,
         "Jul": 7, "Ago": 8, "Set": 9, "Oct": 10, "Nov": 11, "Dic": 12}


def tabla_bvl(cfg: dict) -> pd.DataFrame:
    columnas = {"nemonico": "nemonico", "date": "date", "open": "open", "high": "high", "low": "low",
                "close": "close", "average": "average", "quantityNegotiated": "quantity",
                "dollarAmountNegotiated": "amount_usd", "solAmountNegotiated": "amount_sol",
                "yesterdayClose": "yesterday_close", "currencySymbol": "currency"}
    partes = []
    for nemonico in cfg["bvl"]:
        datos = json.loads((CRUDO / "bvl" / f"{nemonico}.json").read_text(encoding="utf-8"))
        partes.append(pd.DataFrame(datos)[list(columnas)].rename(columns=columnas))
    t = pd.concat(partes, ignore_index=True)
    return t.sort_values(["nemonico", "date"]).reset_index(drop=True)


def tabla_yahoo(cfg: dict) -> pd.DataFrame:
    partes = []
    for ticker in cfg["yahoo"]:
        archivo = CRUDO / "yahoo" / f"{ticker.replace('^', 'idx_').replace('=', '_')}.csv"
        h = pd.read_csv(archivo)
        h.columns = [c.strip().lower().replace(" ", "_") for c in h.columns]
        h.insert(0, "ticker", ticker)
        partes.append(h)
    t = pd.concat(partes, ignore_index=True)
    columnas = ["ticker", "date", "open", "high", "low", "close", "adj_close", "volume",
                "dividends", "stock_splits"]
    return t[columnas].sort_values(["ticker", "date"]).reset_index(drop=True)


def fecha_bcrp(texto: str) -> date:
    """'02.Set.26' -> 2026-09-02."""
    dia, mes, anio = texto.split(".")
    return date(2000 + int(anio), MESES[mes], int(dia))


def tabla_bcrp(cfg: dict, invalidos: list) -> pd.DataFrame:
    filas = []
    for codigo in cfg["bcrp"]:
        datos = json.loads((CRUDO / "bcrp" / f"{codigo}.json").read_text(encoding="utf-8-sig"))
        for periodo in datos["periods"]:
            valor = periodo["values"][0]
            if valor == "n.d.":
                continue
            fecha = fecha_bcrp(periodo["name"]).isoformat()
            try:
                filas.append((codigo, fecha, float(valor)))
            except ValueError:  # dato roto en origen: se descarta y se deja constancia
                invalidos.append({"serie": codigo, "date": fecha, "valor_recibido": valor})
    t = pd.DataFrame(filas, columns=["serie", "date", "value"])
    return t.sort_values(["serie", "date"]).reset_index(drop=True)


def main() -> None:
    cfg = json.loads((RAIZ / "configs" / "fuentes.json").read_text(encoding="utf-8"))
    PROCESADO.mkdir(parents=True, exist_ok=True)
    ZIP_COLAB.parent.mkdir(parents=True, exist_ok=True)

    corte = cfg["fecha_corte"]
    invalidos: list = []
    tablas = {"bvl.csv": tabla_bvl(cfg), "yahoo.csv": tabla_yahoo(cfg), "bcrp.csv": tabla_bcrp(cfg, invalidos)}
    (PROCESADO / "valores_invalidos.json").write_text(
        json.dumps(invalidos, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"valores inválidos descartados: {invalidos}")
    for nombre, tabla in tablas.items():
        tabla = tabla[(tabla["date"] >= cfg["inicio"]) & (tabla["date"] <= corte)]
        tabla.to_csv(PROCESADO / nombre, index=False, lineterminator="\n", encoding="utf-8")
        print(f"{nombre:10s} {len(tabla):7d} filas  {tabla['date'].min()} -> {tabla['date'].max()}")

    huellas = {n: hashlib.sha256((PROCESADO / n).read_bytes()).hexdigest() for n in tablas}
    (PROCESADO / "huellas.json").write_text(json.dumps(huellas, indent=2), encoding="utf-8")

    with zipfile.ZipFile(ZIP_COLAB, "w", zipfile.ZIP_DEFLATED) as z:
        for nombre in [*tablas, "huellas.json", "valores_invalidos.json"]:
            z.write(PROCESADO / nombre, nombre)
        z.write(CRUDO / "manifiesto.json", "manifiesto.json")
        z.write(RAIZ / "configs" / "fuentes.json", "fuentes.json")
    print(f"\n{ZIP_COLAB.relative_to(RAIZ)}  {ZIP_COLAB.stat().st_size / 1024:.0f} KB")


if __name__ == "__main__":
    main()
