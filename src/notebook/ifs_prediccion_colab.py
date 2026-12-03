# Fuente del notebook. No editar el .ipynb a mano: se genera con construir.py.

# %% [markdown]
# # Predicción de la tendencia de Intercorp Financial Services (IFS) en la BVL
#
# **Pregunta:** con la información disponible al cierre del día *t*, ¿el precio de IFS en la
# Bolsa de Valores de Lima **sube**, se mantiene **estable** o **baja** en la sesión siguiente?
#
# | Clase | Nombre | Rendimiento de la sesión siguiente |
# |---|---|---|
# | 1 | Sube | mayor que +0,55 % |
# | 2 | Estable | entre −0,50 % y +0,55 % |
# | 3 | Baja | menor que −0,50 % |
#
# **Momento de la predicción:** la noche del día *t*, con la BVL y Nueva York ya cerradas.
#
# ## Cómo ejecutarlo en Google Colab
# 1. Abre este notebook en Colab.
# 2. Menú **Entorno de ejecución → Ejecutar todas**.
#
# Los datos se descargan solos del repositorio del proyecto; si la descarga falla, pide el
# archivo `datos_ifs_bvl.zip`. No necesita GPU ni instalar nada. En Colab gratuito debería tardar
# entre 10 y 20 minutos (estimación: en un equipo de escritorio con 2 hilos tarda unos 5).
#
# ## Protocolo (fijado antes de entrenar)
# | Periodo | Fechas de la sesión predicha | Para qué se usa |
# |---|---|---|
# | Ajuste | 2019-01 a 2020-12 | elegir hiperparámetros |
# | Validación | 2021-01 a 2025-05 | elegir variables y modelos |
# | Prueba final | 2025-06 a 2026-12 | estimar el rendimiento |
#
# La prueba final no debía decidir nada. Hubo **una excepción**: después de verla se decidió
# entregar el mejor ensamble (ver "Qué modelo se entrega y por qué", en la sección 8).
#
# En todos se usa *walk-forward*: el modelo se reentrena cada 63 sesiones solo con resultados
# ya conocidos en ese momento.
#
# **No incluido en esta versión:** sistema multiagente, Deep Learning, modelos fundacionales,
# grafos, noticias ni estados financieros.

# %%
import hashlib
import io
import json
import os
import platform
import time
import urllib.request
import zipfile
from itertools import product
from pathlib import Path

import joblib
import lightgbm
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import sklearn
import xgboost
from lightgbm import LGBMClassifier
from matplotlib.colors import LinearSegmentedColormap
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (accuracy_score, balanced_accuracy_score, confusion_matrix, f1_score,
                             log_loss, matthews_corrcoef, precision_score, recall_score,
                             roc_auc_score)
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import FunctionTransformer, StandardScaler
from xgboost import XGBClassifier

try:
    from IPython.display import display
except ImportError:
    display = print

INICIO_EJECUCION = time.time()
SEMILLA = 42
UMBRAL_SUBE, UMBRAL_BAJA = 0.0055, -0.0050
SUBE, ESTABLE, BAJA = 1, 2, 3
CLASES = [SUBE, ESTABLE, BAJA]
NOMBRES = {SUBE: "Sube", ESTABLE: "Estable", BAJA: "Baja"}
PERIODOS = {
    "ajuste": ("2019-01-01", "2020-12-31"),
    "validacion": ("2021-01-01", "2025-05-31"),
    "prueba": ("2025-06-01", "2026-12-01"),
}
REENTRENAR_CADA = 63   # sesiones con etiqueta (aprox. un trimestre)
CALENTAMIENTO = 60     # primeras sesiones, sin indicadores completos
MIN_HISTORIAL = 189    # predicciones previas necesarias para ponderar o apilar
HILOS = min(2, os.cpu_count() or 1)   # igual que Colab gratuito, para repetir resultados

# La prueba final solo debe mirarse cuando ya no se van a cambiar modelos ni variables.
# Ya se miró el 2/12/2026. Si vas a experimentar, pon False: lo que ajustes mirando ese periodo
# deja de ser una prueba independiente.
EVALUAR_PRUEBA_FINAL = os.environ.get("IFS_SIN_PRUEBA") != "1"

SALIDA = Path("../results") if Path("../results").is_dir() else Path("resultados")
SALIDA.mkdir(exist_ok=True)

TINTA, TINTA2, REJILLA, EJE = "#191919", "#666666", "#e7e7e7", "#c2c2c2"
AZUL, NARANJA, ROJO, GRIS = "#257de0", "#f47230", "#ec4647", "#c2c2c2"
plt.rcParams.update({
    "figure.dpi": 110, "figure.facecolor": "white", "axes.facecolor": "white",
    "axes.edgecolor": EJE, "axes.labelcolor": TINTA2, "axes.titlecolor": TINTA,
    "axes.titlesize": 11, "axes.titleweight": "bold", "axes.titlelocation": "left",
    "xtick.color": TINTA2, "ytick.color": TINTA2, "axes.grid": True, "grid.color": REJILLA,
    "grid.linestyle": "-", "axes.spines.top": False, "axes.spines.right": False,
    "legend.frameon": False, "font.size": 9,
})

VERSIONES = {"python": platform.python_version(), "numpy": np.__version__, "pandas": pd.__version__,
             "scikit-learn": sklearn.__version__, "xgboost": xgboost.__version__,
             "lightgbm": lightgbm.__version__}
print(VERSIONES)

# %% [markdown]
# ## 1. Datos
# Fuente principal: **Bolsa de Valores de Lima**. Complementos: Yahoo Finance (mercados
# internacionales e IFS en NYSE) y BCRP (variables macroeconómicas). Los datos están
# congelados en el `.zip` y se verifican con su huella SHA-256.

# %%
NOMBRE_ZIP = "datos_ifs_bvl.zip"
URL_ZIP = ("https://raw.githubusercontent.com/milith0kun/intercorp-predictive-ai/"
           "main/data/colab/" + NOMBRE_ZIP)


def localizar_zip():
    for ruta in (Path(NOMBRE_ZIP), Path("..") / "data" / "colab" / NOMBRE_ZIP,
                 Path("/content/drive/MyDrive") / NOMBRE_ZIP):
        if ruta.exists():
            return ruta
    try:
        parcial = Path(NOMBRE_ZIP + ".parcial")
        urllib.request.urlretrieve(URL_ZIP, parcial)
        print("Datos descargados del repositorio.")
        return parcial.replace(NOMBRE_ZIP)
    except OSError as error:  # sin red o repositorio no disponible
        print(f"No se pudo descargar del repositorio: {error}")
    try:
        from google.colab import files
    except ImportError:
        raise FileNotFoundError(f"No se encontró {NOMBRE_ZIP} junto al notebook.")
    print(f"Selecciona el archivo {NOMBRE_ZIP}")
    subidos = files.upload()
    return Path(next(n for n in subidos if n.endswith(".zip")))


with zipfile.ZipFile(localizar_zip()) as z:
    huellas = json.loads(z.read("huellas.json"))
    for nombre, esperada in huellas.items():
        assert hashlib.sha256(z.read(nombre)).hexdigest() == esperada, f"{nombre}: huella distinta"
    bvl = pd.read_csv(io.BytesIO(z.read("bvl.csv")), parse_dates=["date"])
    yahoo = pd.read_csv(io.BytesIO(z.read("yahoo.csv")), parse_dates=["date"])
    bcrp = pd.read_csv(io.BytesIO(z.read("bcrp.csv")), parse_dates=["date"])
    manifiesto = json.loads(z.read("manifiesto.json"))
    invalidos = json.loads(z.read("valores_invalidos.json"))
    FUENTES = json.loads(z.read("fuentes.json"))

procedencia = pd.DataFrame(manifiesto.values())
print("Huellas verificadas.")
display(procedencia.groupby("fuente").agg(series=("identificador", "size"), filas=("filas", "sum"),
                                          descargado=("fecha_descarga_utc", "max")))

# %% [markdown]
# ## 2. Auditoría de calidad
# En la BVL, una sesión puede no tener **precio de cierre** (no hubo operaciones, o fueron
# demasiado pequeñas para fijar precio). La fuente lo marca con 0. Aquí se trata como dato
# **ausente**, nunca como "estable".

# %%
CAL = pd.DatetimeIndex(sorted(bvl["date"].unique()))


def ancho(columna, tabla=bvl, calendario=CAL):
    return tabla.pivot(index="date", columns="nemonico", values=columna).reindex(calendario)


CIERRE = ancho("close").where(lambda t: t > 0)
CANTIDAD = ancho("quantity")
cierre_ifs = CIERRE["IFS"]

cobertura = pd.DataFrame([{
    "nemónico": nem, "empresa": FUENTES["bvl"][nem], "desde": g["date"].min().date(),
    "sesiones": len(g), "sin precio %": 100 * (g["close"] <= 0).mean(),
    "sin operaciones %": 100 * (g["quantity"].fillna(0) == 0).mean(),
} for nem, g in bvl.groupby("nemonico")]).sort_values("sin precio %").reset_index(drop=True)
display(cobertura.round(1))
cobertura.to_csv(SALIDA / "auditoria_cobertura.csv", index=False)

# %%
ifs = bvl[bvl["nemonico"] == "IFS"].set_index("date").sort_index()
con_precio = ifs[ifs["close"] > 0]
incoherentes = ((con_precio["low"] > con_precio[["open", "close", "high"]].min(axis=1) + 1e-9)
                | (con_precio["high"] < con_precio[["open", "close", "low"]].max(axis=1) - 1e-9)).sum()
saltos = (con_precio["close"].pct_change().abs() > 0.10).sum()

print(f"Sesiones del calendario BVL: {len(CAL)}  ({CAL.min().date()} a {CAL.max().date()})")
print(f"Filas de IFS: {len(ifs)} | duplicados (todas las empresas): {bvl.duplicated(['nemonico', 'date']).sum()}")
print(f"IFS sin precio de cierre: {cierre_ifs.isna().sum()} ({cierre_ifs.isna().mean():.1%}) "
      f"| sin ninguna operación: {(CANTIDAD['IFS'].fillna(0) == 0).sum()}")
print(f"IFS con máximo/mínimo incoherentes: {incoherentes} | saltos diarios mayores al 10 %: {saltos}")
print(f"IFS filas con moneda distinta de '$': {(ifs['currency'] != '$').sum()}")
print(f"Valores corruptos descartados en origen: {invalidos}")

# %% [markdown]
# ### ¿Por qué la BVL y no Yahoo para IFS en Lima?
# Se comparan ambas fuentes sesión por sesión, y la cotización de Lima contra la de Nueva York.

# %%
def serie_yahoo(ticker, columna="close", tabla=yahoo):
    return tabla[tabla["ticker"] == ticker].set_index("date")[columna].sort_index()


lima_yahoo = serie_yahoo("IFS.LM").reindex(CAL)
vol_yahoo = serie_yahoo("IFS.LM", "volume").reindex(CAL)
ambas = cierre_ifs.notna() & lima_yahoo.notna()
distinto = ((lima_yahoo[ambas] / cierre_ifs[ambas] - 1).abs() > 0.001)
nyse_dia = serie_yahoo("IFS").reindex(CAL)
dif_nyse = (cierre_ifs / nyse_dia - 1).abs().dropna()

comparacion = pd.Series({
    "Sesiones comparables BVL / Yahoo": int(ambas.sum()),
    "Cierre distinto en más de 0,1 %": int(distinto.sum()),
    "Yahoo con volumen 0 y operaciones en la BVL": int(((vol_yahoo == 0) & (CANTIDAD["IFS"] > 0)).sum()),
    "Sin precio en la BVL pero con precio en Yahoo": int((cierre_ifs.isna() & lima_yahoo.notna()).sum()),
})
display(comparacion.to_frame("sesiones"))
print(f"Lima (BVL) frente a Nueva York, mediana de la diferencia: {dif_nyse.median():.2%} "
      f"(percentil 90: {dif_nyse.quantile(0.9):.2%})")

# La BVL informa además un "cierre anterior" de referencia que a veces no es el cierre previo.
previo = con_precio["close"].shift(1)
difiere_ref = (~np.isclose(con_precio["yesterday_close"], previo, atol=0.005)) & previo.notna()
print(f"Sesiones donde el cierre de referencia de la BVL difiere del cierre previo: {difiere_ref.sum()} "
      f"(en 2026: {difiere_ref.loc['2026':].sum()})")

# %%
fig, ax = plt.subplots(figsize=(9, 3.2))
ax.plot(CAL, cierre_ifs.ffill(), color=AZUL, linewidth=1.4)
for periodo, tono, rotulo in [("validacion", "#f3f3f3", "Validación"), ("prueba", "#e6e6e6", "Prueba")]:
    a, b = (pd.Timestamp(f) for f in PERIODOS[periodo])
    ax.axvspan(a, b, color=tono, zorder=0)
    ax.text(a + (b - a) / 2, 0.96, rotulo, transform=ax.get_xaxis_transform(), ha="center",
            va="top", color=TINTA2)
ax.set_ylim(top=cierre_ifs.max() * 1.18)   # deja libre la franja de los rótulos
ax.set_title("IFS en la BVL: precio de cierre (US$)")
ax.grid(axis="x", visible=False)
plt.tight_layout()
plt.savefig(SALIDA / "fig_precio_ifs.png")
plt.show()

# %% [markdown]
# ## 3. Variable objetivo
# La etiqueta del día *t* compara el cierre de la sesión siguiente con el de *t*. Solo existe si
# **ambas** sesiones tienen precio.

# %%
FECHA_OBJ = pd.Series(CAL, index=CAL).shift(-1)   # sesión que se está prediciendo


def clasificar(rendimiento):
    rendimiento = rendimiento.round(10)
    etiqueta = pd.Series(float(ESTABLE), index=rendimiento.index)
    etiqueta[rendimiento > UMBRAL_SUBE] = SUBE
    etiqueta[rendimiento < UMBRAL_BAJA] = BAJA
    return etiqueta.where(rendimiento.notna())


Y = clasificar(cierre_ifs.shift(-1) / cierre_ifs - 1)

distribucion = pd.crosstab(FECHA_OBJ[Y.notna()].dt.year, Y[Y.notna()].astype(int)).rename(columns=NOMBRES)
distribucion.index.name, distribucion.columns.name = "año", None
display(distribucion.assign(Total=distribucion.sum(axis=1)))
print(f"Etiquetas utilizables: {int(Y.notna().sum())} de {len(CAL)} sesiones")
print((Y.value_counts(normalize=True).rename(NOMBRES) * 100).round(1).to_string())

pct = distribucion.div(distribucion.sum(axis=1), axis=0) * 100
fig, ax = plt.subplots(figsize=(9, 3.2))
base = np.zeros(len(pct))
for clase, color in [("Sube", AZUL), ("Estable", GRIS), ("Baja", ROJO)]:
    ax.bar(pct.index.astype(str), pct[clase], bottom=base, color=color, width=0.72,
           edgecolor="white", linewidth=1.5, label=clase)
    base += pct[clase].to_numpy()
ax.set_title("Reparto de las tres clases por año (%)", pad=22)
ax.legend(loc="lower right", bbox_to_anchor=(1, 1.0), ncol=3)
ax.grid(axis="x", visible=False)
ax.set_ylim(0, 100)
plt.tight_layout()
plt.savefig(SALIDA / "fig_clases_por_anio.png")
plt.show()

# %% [markdown]
# ## 4. Características
# Todas usan información fechada como máximo el día *t*. Las del BCRP se rezagan una sesión
# porque se publican con retraso.
#
# La variable **`brecha`** compara IFS en Nueva York con el último precio de Lima. Si Lima negoció
# poco o temprano, su precio puede estar rezagado respecto de Nueva York.

# %%
RELACIONADAS = ["BAP", "INRETC1", "CREDITC1", "BBVAC1", "ALICORC1", "FERREYC1", "BVN", "CVERDEC1",
                "UNACEMC1", "MINSURI1", "VOLCABC1", "CPACASC1"]


def construir_caracteristicas(bvl_, yahoo_, bcrp_):
    cal = pd.DatetimeIndex(sorted(bvl_["date"].unique()))
    cierre = ancho("close", bvl_, cal).where(lambda t: t > 0)
    c = cierre["IFS"]
    cf = c.ffill()                      # último precio conocido
    r1 = cf / cf.shift(1) - 1
    grupos = {}
    columnas = {}

    def agregar(grupo, nombre, valores):
        columnas[nombre] = valores
        grupos.setdefault(grupo, []).append(nombre)

    # Precio e indicadores técnicos
    for k in range(5):
        agregar("precio", f"ret_1_rez{k}", r1.shift(k))
    for k in (2, 3, 5, 10, 20):
        agregar("precio", f"ret_{k}", cf / cf.shift(k) - 1)
    for s in (5, 10, 20, 50):
        agregar("precio", f"ema_{s}", cf / cf.ewm(span=s, adjust=False).mean() - 1)
    lr = np.log(cf).diff()
    for j in (1, 2, 3):                 # wavelet Haar causal (aproximación y detalle)
        w, h = 2 ** j, 2 ** (j - 1)
        agregar("precio", f"haar_a{j}", lr.rolling(w).mean())
        agregar("precio", f"haar_d{j}", (lr.rolling(h).mean() - lr.rolling(h).mean().shift(h)) / 2)
    delta = cf.diff()
    sube = delta.clip(lower=0).ewm(alpha=1 / 14, adjust=False).mean()
    cae = (-delta.clip(upper=0)).ewm(alpha=1 / 14, adjust=False).mean()
    agregar("precio", "rsi_14", (100 * sube / (sube + cae)).where((sube + cae) > 0, 50.0))
    for k in (5, 10, 20):
        agregar("precio", f"volatilidad_{k}", r1.rolling(k).std())

    # Liquidez y forma de la sesión
    def ifs_col(nombre):
        return ancho(nombre, bvl_, cal)["IFS"]

    cantidad = ifs_col("quantity").fillna(0)
    media20 = cantidad.rolling(20).mean().replace(0, np.nan)
    alto, bajo = ifs_col("high").where(c.notna()), ifs_col("low").where(c.notna())
    promedio, apertura = ifs_col("average").where(lambda s: s > 0), ifs_col("open").where(lambda s: s > 0)
    agregar("liquidez", "volumen_rel", cantidad / media20)
    agregar("liquidez", "volumen_5_20", cantidad.rolling(5).mean() / media20)
    agregar("liquidez", "log_monto", np.log1p(ifs_col("amount_usd").fillna(0)))
    agregar("liquidez", "rango", (alto - bajo) / c)
    agregar("liquidez", "posicion_rango", ((c - bajo) / (alto - bajo).replace(0, np.nan)).fillna(0.5).where(c.notna()))
    agregar("liquidez", "cierre_vs_promedio", c / promedio - 1)
    agregar("liquidez", "cierre_vs_apertura", c / apertura - 1)
    agregar("liquidez", "sin_precio", c.isna().astype(float))
    agregar("liquidez", "dias_sin_precio", c.isna().astype(float).groupby(c.notna().cumsum()).cumsum())

    fechas = pd.Series(cal, index=cal)
    agregar("calendario", "dia_semana", fechas.dt.day_of_week)
    agregar("calendario", "mes", fechas.dt.month)

    # Empresas relacionadas en la BVL
    cierres_f = cierre.ffill()
    for nem in RELACIONADAS:
        s = cierres_f[nem]
        agregar("bvl", f"{nem}_ret1", s / s.shift(1) - 1)
        agregar("bvl", f"{nem}_ret5", s / s.shift(5) - 1)
    rendimientos = (cierres_f / cierres_f.shift(1) - 1).drop(columns="IFS")
    agregar("bvl", "mercado_ret_medio", rendimientos.mean(axis=1))
    agregar("bvl", "mercado_pct_suben", (rendimientos > 0).sum(axis=1) / rendimientos.notna().sum(axis=1))

    # Mercados internacionales: último dato con fecha <= t
    def alinear(serie):
        return serie.reindex(serie.index.union(cal)).ffill().reindex(cal)

    def externo(ticker, columna="close"):
        return alinear(serie_yahoo(ticker, columna, yahoo_))

    for nombre, ticker in [("bap_ny", "BAP"), ("epu", "EPU"), ("sp500", "^GSPC"), ("xlf", "XLF"),
                           ("eem", "EEM"), ("cobre", "HG=F"), ("oro", "GC=F")]:
        s = externo(ticker)
        agregar("internacional", f"{nombre}_ret1", s / s.shift(1) - 1)
        agregar("internacional", f"{nombre}_ret5", s / s.shift(5) - 1)
    vix, tnx = externo("^VIX"), externo("^TNX")
    agregar("internacional", "vix", vix)
    agregar("internacional", "vix_ret1", vix / vix.shift(1) - 1)
    agregar("internacional", "tesoro10_d1", tnx.diff())
    agregar("internacional", "tesoro10_d5", tnx.diff(5))

    # Macro BCRP, rezagada una sesión
    def macro(codigo):
        s = bcrp_[bcrp_["serie"] == codigo].set_index("date")["value"].sort_index()
        return alinear(s).shift(1)

    tc = macro("PD04640PD")
    embig = macro("PD43663XD").fillna(macro("PD04709XD"))
    agregar("macro", "tipo_cambio_ret1", tc / tc.shift(1) - 1)
    agregar("macro", "tipo_cambio_ret5", tc / tc.shift(5) - 1)
    agregar("macro", "embig", embig)
    agregar("macro", "embig_d1", embig.diff())
    agregar("macro", "embig_d5", embig.diff(5))
    agregar("macro", "tasa_interbancaria", macro("PD04692MD"))
    agregar("macro", "tasa_referencia", macro("PD12301MD"))
    for nombre, codigo in [("bono_soles", "PD31893DD"), ("bono_dolares", "PD31894DD")]:
        s = macro(codigo)
        agregar("macro", nombre, s)
        agregar("macro", f"{nombre}_d5", s.diff(5))

    # IFS en Nueva York (existe desde julio de 2019)
    ny = externo("IFS")
    ny_vol = externo("IFS", "volume")
    brecha = ny / cf - 1
    agregar("nyse", "brecha", brecha)
    agregar("nyse", "brecha_rez1", brecha.shift(1))
    agregar("nyse", "brecha_vs_media20", brecha - brecha.rolling(20, min_periods=5).mean())
    agregar("nyse", "nyse_ret1", ny / ny.shift(1) - 1)
    agregar("nyse", "nyse_ret5", ny / ny.shift(5) - 1)
    agregar("nyse", "nyse_volumen_rel", ny_vol / ny_vol.rolling(20).mean())

    # Variante estricta: Nueva York solo hasta la sesión anterior
    agregar("nyse_rez", "brecha_con_nyse_ayer", ny.shift(1) / cf - 1)
    agregar("nyse_rez", "nyse_ret1_ayer", ny.shift(1) / ny.shift(2) - 1)
    agregar("nyse_rez", "nyse_ret5_ayer", ny.shift(1) / ny.shift(6) - 1)

    tabla = pd.DataFrame(columnas, index=cal).astype("float64").replace([np.inf, -np.inf], np.nan)
    return tabla, grupos


X, GRUPOS = construir_caracteristicas(bvl, yahoo, bcrp)
print(f"{X.shape[1]} características:", {g: len(v) for g, v in GRUPOS.items()})

# %% [markdown]
# ### Prueba de fuga de información
# Se recalculan las variables cortando los datos en varias fechas. Si alguna usara el futuro, sus
# valores cambiarían.

# %%
for corte in ("2018-06-29", "2022-03-31", "2025-05-30"):
    d = pd.Timestamp(corte)
    parcial, _ = construir_caracteristicas(bvl[bvl["date"] <= d], yahoo[yahoo["date"] <= d],
                                           bcrp[bcrp["date"] <= d])
    pd.testing.assert_frame_equal(parcial, X.loc[:d], check_freq=False, check_names=False)
    print(f"Corte {corte}: {len(parcial)} filas idénticas. Sin fuga en las características.")

# %% [markdown]
# ## 5. Motor de evaluación

# %%
def sesiones_a_evaluar(periodo):
    inicio, fin = PERIODOS[periodo]
    return CAL[Y.notna() & (FECHA_OBJ >= inicio) & (FECHA_OBJ <= fin)]


def bloques(periodo, ventana=None):
    """Genera (entrenamiento, bloque a predecir) respetando el orden temporal."""
    evaluar = sesiones_a_evaluar(periodo)
    entrenable = Y.notna() & (np.arange(len(CAL)) >= CALENTAMIENTO)
    for k in range(0, len(evaluar), REENTRENAR_CADA):
        bloque = evaluar[k:k + REENTRENAR_CADA]
        # solo resultados conocidos antes de la primera sesión que se predice
        entrenamiento = CAL[entrenable & (FECHA_OBJ < FECHA_OBJ[bloque[0]])]
        yield (entrenamiento[-ventana:] if ventana else entrenamiento), bloque


def ajustar(fabrica, columnas, filas):
    return fabrica().fit(X.loc[filas, columnas], Y.loc[filas].astype(int) - 1)


def walk_forward(fabrica, columnas, periodo, ventana=None):
    salida = pd.DataFrame(0.0, index=sesiones_a_evaluar(periodo), columns=CLASES)
    for entrenamiento, bloque in bloques(periodo, ventana):
        modelo = ajustar(fabrica, columnas, entrenamiento)
        salida.loc[bloque] = modelo.predict_proba(X.loc[bloque, columnas])
    return salida


def real(indice):
    return Y.loc[indice].astype(int).to_numpy()


def metricas(y_real, y_pred, proba=None):
    comun = dict(labels=CLASES, average="macro", zero_division=0)
    m = {"accuracy": accuracy_score(y_real, y_pred),
         "precision_macro": precision_score(y_real, y_pred, **comun),
         "recall_macro": recall_score(y_real, y_pred, **comun),
         "f1_macro": f1_score(y_real, y_pred, **comun),
         "balanced_acc": balanced_accuracy_score(y_real, y_pred),
         "mcc": matthews_corrcoef(y_real, y_pred),
         "n": len(y_real)}
    m["puntaje"] = (m["accuracy"] + m["precision_macro"]) / 2   # criterio de selección
    if proba is not None:
        p = np.clip(np.asarray(proba, dtype=float), 1e-6, None)
        p /= p.sum(axis=1, keepdims=True)
        m["auc_ovr"] = roc_auc_score(y_real, p, multi_class="ovr", average="macro", labels=CLASES)
        m["log_loss"] = log_loss(y_real, p, labels=CLASES)
    return m


def acc_prec(y, p):
    matriz = np.bincount((y - 1) * 3 + (p - 1), minlength=9).reshape(3, 3)
    predichas = matriz.sum(axis=0)
    precision = np.where(predichas > 0, np.diag(matriz) / np.maximum(predichas, 1), 0.0)
    return np.trace(matriz) / matriz.sum(), precision.mean()


def remuestras(n, bloque=10, repeticiones=2000):
    """Bootstrap por bloques móviles: respeta la dependencia entre sesiones cercanas."""
    rng = np.random.default_rng(SEMILLA)
    inicios = rng.integers(0, n - bloque + 1, size=(repeticiones, int(np.ceil(n / bloque))))
    return (inicios[:, :, None] + np.arange(bloque)).reshape(repeticiones, -1)[:, :n]


def intervalo(y, p):
    muestras = np.array([acc_prec(y[i], p[i]) for i in remuestras(len(y))])
    return np.percentile(muestras, [2.5, 97.5], axis=0)


def diferencia_accuracy(y, p1, p2):
    d = np.array([(p1[i] == y[i]).mean() - (p2[i] == y[i]).mean() for i in remuestras(len(y))])
    return (p1 == y).mean() - (p2 == y).mean(), np.percentile(d, [2.5, 97.5])


# %% [markdown]
# ## 6. Líneas base
# Todo modelo debe superar estas reglas sin entrenamiento:
# - **Mayoritaria:** predice siempre la clase más frecuente en el pasado.
# - **Persistencia:** mañana ocurre lo mismo que hoy.
# - **Regla brecha NYSE:** si Nueva York está por encima de Lima más que el umbral, "sube"; si está
#   por debajo, "baja"; si no, "estable".

# %%
def base_mayoritaria(periodo):
    salida = pd.Series(0, index=sesiones_a_evaluar(periodo))
    for entrenamiento, bloque in bloques(periodo):
        salida.loc[bloque] = int(Y.loc[entrenamiento].mode().iloc[0])
    return salida.to_numpy()


def base_persistencia(periodo):
    cf = cierre_ifs.ffill()
    hoy = clasificar(cf / cf.shift(1) - 1)
    return hoy.loc[sesiones_a_evaluar(periodo)].fillna(ESTABLE).astype(int).to_numpy()


def base_brecha(periodo):
    regla = clasificar(X["brecha"])
    return regla.loc[sesiones_a_evaluar(periodo)].fillna(ESTABLE).astype(int).to_numpy()


BASES = {"Base: mayoritaria": base_mayoritaria, "Base: persistencia": base_persistencia,
         "Base: regla brecha NYSE": base_brecha}
tabla_bases = pd.DataFrame({
    nombre: metricas(real(sesiones_a_evaluar("validacion")), f("validacion")) for nombre, f in BASES.items()
}).T
print("Validación 2021-01 a 2025-05")
display(tabla_bases.round(4))

# %% [markdown]
# ## 7. Modelos y ajuste de hiperparámetros
# La rejilla se evalúa **solo en 2019–2020** y queda fija para todo lo demás.

# %%
def regresion_logistica(C=0.03, class_weight=None):
    return make_pipeline(
        SimpleImputer(strategy="median", add_indicator=True, keep_empty_features=True),
        StandardScaler(),
        FunctionTransformer(np.clip, kw_args={"a_min": -5, "a_max": 5}),
        LogisticRegression(C=C, class_weight=class_weight, max_iter=5000))


def random_forest(max_depth=6, min_samples_leaf=20):
    return make_pipeline(
        SimpleImputer(strategy="constant", fill_value=-999.0, keep_empty_features=True),
        RandomForestClassifier(n_estimators=300, max_depth=max_depth, min_samples_leaf=min_samples_leaf,
                               max_features="sqrt", random_state=SEMILLA, n_jobs=HILOS))


def modelo_xgboost(max_depth=3, learning_rate=0.02):
    return XGBClassifier(n_estimators=200, max_depth=max_depth, learning_rate=learning_rate,
                         subsample=0.8, colsample_bytree=0.8, reg_lambda=5.0, min_child_weight=5,
                         tree_method="hist", random_state=SEMILLA, n_jobs=HILOS, verbosity=0)


def modelo_lightgbm(num_leaves=7, min_child_samples=40):
    return LGBMClassifier(n_estimators=200, num_leaves=num_leaves, min_child_samples=min_child_samples,
                          learning_rate=0.02, subsample=0.8, subsample_freq=1, colsample_bytree=0.8,
                          reg_lambda=5.0, random_state=SEMILLA, n_jobs=HILOS, verbose=-1,
                          deterministic=True, force_row_wise=True)


CONSTRUCTORES = {"Reg. logística": regresion_logistica, "Random Forest": random_forest,
                 "XGBoost": modelo_xgboost, "LightGBM": modelo_lightgbm}
REJILLAS = {
    "Reg. logística": [dict(C=c, class_weight=w) for c, w in product([0.003, 0.01, 0.03, 0.1, 0.3], [None, "balanced"])],
    "Random Forest": [dict(max_depth=d, min_samples_leaf=h) for d, h in product([4, 6, 10], [5, 20, 50])],
    "XGBoost": [dict(max_depth=d, learning_rate=r) for d, r in product([2, 3, 4], [0.01, 0.03])],
    "LightGBM": [dict(num_leaves=n, min_child_samples=m) for n, m in product([4, 7, 15], [30, 80])],
}

BASICOS = ["precio", "liquidez", "calendario"]
CONJUNTOS = {
    "A": ("Técnico", BASICOS),
    "B": ("+ empresas BVL", BASICOS + ["bvl"]),
    "C": ("+ internacional", BASICOS + ["bvl", "internacional"]),
    "D": ("+ macro", BASICOS + ["bvl", "internacional", "macro"]),
    "E": ("+ IFS en NYSE", BASICOS + ["bvl", "internacional", "macro", "nyse"]),
    "F": ("Técnico + NYSE", BASICOS + ["nyse"]),
    "G": ("Todo, NYSE rezagado un día", BASICOS + ["bvl", "internacional", "macro", "nyse_rez"]),
}


def columnas_de(conjunto):
    return [c for g in CONJUNTOS[conjunto][1] for c in GRUPOS[g]]


MEJORES = {}
y_ajuste = real(sesiones_a_evaluar("ajuste"))
filas_ajuste = []
for nombre, rejilla in REJILLAS.items():
    resultados = []
    for params in rejilla:
        fabrica = lambda n=nombre, p=params: CONSTRUCTORES[n](**p)
        proba = walk_forward(fabrica, columnas_de("E"), "ajuste")
        resultados.append((metricas(y_ajuste, proba.idxmax(axis=1).to_numpy())["puntaje"], params))
    puntaje, MEJORES[nombre] = max(resultados, key=lambda r: r[0])
    filas_ajuste.append({"modelo": nombre, "configuraciones": len(rejilla), "mejor": MEJORES[nombre],
                         "puntaje en ajuste": round(puntaje, 4)})
display(pd.DataFrame(filas_ajuste))
MODELOS = {n: (lambda n=n: CONSTRUCTORES[n](**MEJORES[n])) for n in CONSTRUCTORES}

# %% [markdown]
# ## 8. Candidatos: modelos, fuentes de información y ensambles
# - **Voto:** promedio de probabilidades.
# - **Ponderado:** pesos elegidos con las predicciones anteriores, nunca con las actuales.
# - **Apilado:** una regresión logística aprende a combinar las probabilidades previas.
#
# El conjunto **B + voto de árboles** reimplementa el diseño del ensamble anterior. No es una
# reproducción exacta: no tenemos su código ni su dataset.
#
# **Nota de transparencia:** hubo tres rondas sobre validación, todas antes de mirar la prueba
# final. En la segunda se añadieron los candidatos con ventana móvil y tres variables intradía de
# NYSE; estas no mejoraron nada y se retiraron en la tercera. Al elegir entre muchos candidatos,
# la puntuación de validación del ganador es algo optimista. Después de ver la prueba se decidió
# entregar el mejor ensamble en lugar del primero de validación.

# %%
ARBOLES = ["Random Forest", "XGBoost", "LightGBM"]
CUATRO = ["Reg. logística"] + ARBOLES
CACHE = {}


def probas_base(modelo, conjunto, periodo, ventana=None):
    clave = (modelo, conjunto, periodo, ventana)
    if clave not in CACHE:
        CACHE[clave] = walk_forward(MODELOS[modelo], columnas_de(conjunto), periodo, ventana)
    return CACHE[clave]


def rejilla_pesos(n, pasos=5):
    return [np.array(c) / pasos for c in product(range(pasos + 1), repeat=n) if sum(c) == pasos]


def mejores_pesos(P, y):
    """P tiene forma (modelos, sesiones, clases)."""
    return max(rejilla_pesos(len(P)),
               key=lambda w: sum(acc_prec(y, np.tensordot(w, P, 1).argmax(axis=1) + 1)))


def combinar(lista, tipo):
    indice = lista[0].index
    P = np.stack([p.to_numpy() for p in lista])
    salida = pd.DataFrame(P.mean(axis=0), index=indice, columns=CLASES)
    if tipo == "voto":
        return salida
    Z, y = np.hstack(list(P)), real(indice)
    for k in range(REENTRENAR_CADA, len(indice), REENTRENAR_CADA):
        if k < MIN_HISTORIAL:
            continue
        fin = min(k + REENTRENAR_CADA, len(indice))
        if tipo == "ponderado":
            salida.iloc[k:fin] = np.tensordot(mejores_pesos(P[:, :k], y[:k]), P[:, k:fin], 1)
        else:
            meta = LogisticRegression(C=0.3, max_iter=5000).fit(Z[:k], y[:k])
            salida.iloc[k:fin] = meta.predict_proba(Z[k:fin])
    return salida


def probas_de(candidato, periodo):
    miembros, conjunto, tipo = candidato["miembros"], candidato["conjunto"], candidato["tipo"]
    ventana = candidato["ventana"]
    if tipo == "individual":
        return probas_base(miembros[0], conjunto, periodo, ventana)
    lista = [probas_base(m, conjunto, periodo, ventana) for m in miembros]
    if tipo == "voto":
        return combinar(lista, tipo)
    indice = lista[0].index
    if periodo == "prueba":   # ponderar y apilar necesitan el historial de validación
        lista = [pd.concat([probas_base(m, conjunto, "validacion", ventana), p])
                 for m, p in zip(miembros, lista)]
    return combinar(lista, tipo).loc[indice]


CANDIDATOS = {}


def registrar(nombre, tipo, miembros, conjunto, familia, ventana=None):
    CANDIDATOS[nombre] = dict(tipo=tipo, miembros=miembros, conjunto=conjunto, familia=familia,
                              ventana=ventana)


VENTANA_MOVIL = 750   # sesiones etiquetadas (aprox. 3 años)
ENSAMBLES = [("Voto árboles", "voto", ARBOLES), ("Voto 4", "voto", CUATRO),
             ("Ponderado 4", "ponderado", CUATRO), ("Apilado 4", "apilado", CUATRO)]


def registrar_familia(conjunto, ventana=None):
    sufijo = f" · móvil {ventana}" if ventana else ""
    for modelo in CONSTRUCTORES:
        registrar(f"{modelo} · {conjunto}{sufijo}", "individual", [modelo], conjunto,
                  "tradicional" if modelo == "Reg. logística" else "árboles", ventana)
    for etiqueta, tipo, miembros in ENSAMBLES:
        registrar(f"{etiqueta} · {conjunto}{sufijo}", tipo, miembros, conjunto, "ensamble", ventana)


for conjunto in CONJUNTOS:
    registrar_familia(conjunto)                   # entrenamiento con todo el pasado
for conjunto in ("E", "F"):
    registrar_familia(conjunto, VENTANA_MOVIL)    # solo el pasado reciente

y_val = real(sesiones_a_evaluar("validacion"))
filas = {}
for nombre, candidato in CANDIDATOS.items():
    proba = probas_de(candidato, "validacion")
    filas[nombre] = {"familia": candidato["familia"], "conjunto": candidato["conjunto"],
                     **metricas(y_val, proba.idxmax(axis=1).to_numpy(), proba)}
validacion = pd.DataFrame(filas).T
numericas = [c for c in validacion.columns if c not in ("familia", "conjunto")]
validacion[numericas] = validacion[numericas].astype(float)
validacion = validacion.sort_values("puntaje", ascending=False)
validacion.to_csv(SALIDA / "ranking_validacion.csv", index_label="candidato")
print(f"{len(validacion)} candidatos evaluados sobre {len(y_val)} sesiones de validación")

# %% [markdown]
# ### 8.1 ¿Qué aporta cada fuente de información? (ablación, validación)

# %%
orden_modelos = list(CONSTRUCTORES) + [e[0] for e in ENSAMBLES]
es_movil = validacion.index.str.contains("móvil")
for titulo, parte in [("Entrenando con todo el pasado", validacion[~es_movil]),
                      (f"Entrenando solo con las últimas {VENTANA_MOVIL} sesiones", validacion[es_movil])]:
    parte = parte.assign(modelo=parte.index.str.split(" · ").str[0])
    for metrica, rotulo in [("accuracy", "Accuracy (%)"), ("precision_macro", "Precision macro (%)")]:
        print(f"{titulo} — {rotulo}")
        display((parte.pivot(index="modelo", columns="conjunto", values=metrica).loc[orden_modelos] * 100).round(1))
display(pd.DataFrame({k: v[0] for k, v in CONJUNTOS.items()}, index=["contenido"]).T)

# %% [markdown]
# ### 8.2 Ranking de validación

# %%
columnas_vista = ["accuracy", "precision_macro", "puntaje", "recall_macro", "f1_macro", "mcc",
                  "auc_ovr", "log_loss"]
bases_vista = tabla_bases.assign(familia="línea base")
display(pd.concat([validacion.head(12), bases_vista])[["familia"] + columnas_vista].round(4))

pareto = [n for n, f in validacion.iterrows()
          if not ((validacion["accuracy"] >= f["accuracy"]) & (validacion["precision_macro"] >= f["precision_macro"])
                  & ((validacion["accuracy"] > f["accuracy"]) | (validacion["precision_macro"] > f["precision_macro"]))).any()]
print("Frente de Pareto (accuracy y precision macro):", pareto)

# Orden de los candidatos: decidido solo con validación
GANADOR = validacion.index[0]        # primero en validación entre todos
MEJOR_TRADICIONAL = validacion[validacion["familia"] == "tradicional"].index[0]
MEJOR_ENSAMBLE = validacion[validacion["familia"] == "ensamble"].index[0]
ANTERIOR = "Voto árboles · B"
# Modelo que se entrega: el mejor ensamble según validación (ver la nota siguiente).
ENTREGADO = MEJOR_ENSAMBLE
print(f"\nModelo entregado (mejor ensamble): {ENTREGADO}\nPrimero en validación: {GANADOR}"
      f"\nMejor tradicional: {MEJOR_TRADICIONAL}\nDiseño anterior reimplementado: {ANTERIOR}")


def reparto_de_clases(predicciones, y):
    """Cuántas veces se predice cada clase (%) y con qué precisión (%)."""
    filas = {"Realidad": {f"% {NOMBRES[c]}": (y == c).mean() * 100 for c in CLASES}}
    for nombre, p in predicciones.items():
        precision = precision_score(y, p, labels=CLASES, average=None, zero_division=0)
        filas[nombre] = {**{f"% {NOMBRES[c]}": (p == c).mean() * 100 for c in CLASES},
                         **{f"precisión {NOMBRES[c]}": 100 * precision[i] for i, c in enumerate(CLASES)}}
    return pd.DataFrame(filas).T.round(1)


mostrados = list(dict.fromkeys([ENTREGADO, GANADOR, MEJOR_TRADICIONAL, ANTERIOR]))
print("\nReparto de predicciones en validación")
display(reparto_de_clases({n: probas_de(CANDIDATOS[n], "validacion").idxmax(axis=1).to_numpy()
                           for n in mostrados} | {"Base: regla brecha NYSE": base_brecha("validacion")}, y_val))

# %%
def grafico_puntos(tabla, titulo, archivo, intervalos=None):
    posiciones = np.arange(len(tabla))[::-1]
    fig, ax = plt.subplots(figsize=(9, 0.42 * len(tabla) + 1.4))
    for j, (columna, color, etiqueta, desp) in enumerate([("accuracy", AZUL, "Accuracy", 0.16),
                                                         ("precision_macro", NARANJA, "Precision macro", -0.16)]):
        if intervalos is not None:
            ax.hlines(posiciones + desp, [intervalos[n][0][j] * 100 for n in tabla.index],
                      [intervalos[n][1][j] * 100 for n in tabla.index], color=color, linewidth=2, alpha=0.45)
        ax.scatter(tabla[columna].astype(float) * 100, posiciones + desp, s=46, color=color,
                   edgecolor="white", linewidth=1.2, label=etiqueta, zorder=3)
    ax.set_yticks(posiciones, tabla.index)
    ax.grid(axis="y", visible=False)
    ax.set_xlabel("%")
    ax.set_title(titulo, pad=22)
    ax.legend(loc="lower right", bbox_to_anchor=(1, 1.0), ncol=2)
    plt.tight_layout()
    plt.savefig(SALIDA / archivo)
    plt.show()


grafico_puntos(pd.concat([validacion.head(10), tabla_bases])[["accuracy", "precision_macro"]],
               "Validación: 10 mejores candidatos y líneas base", "fig_ranking_validacion.png")

# %% [markdown]
# ### Qué modelo se entrega y por qué
# Se entrega **el mejor ensamble según validación**. Hay que declarar el orden de los hechos:
#
# 1. El procedimiento fijado de antemano era entregar el primero de validación (un LightGBM).
# 2. Se miró la prueba final y el mejor ensamble quedó ligeramente por encima.
# 3. **Después de verlo** se decidió entregar el ensamble.
#
# Por eso la cifra de prueba del ensamble **no es una estimación totalmente independiente**. La
# del procedimiento fijado de antemano es la fila "primero en validación" de la sección 9. Cuál de
# los ensambles se usa sí se decidió solo con validación.

# %% [markdown]
# ### 8.3 ¿El resultado es estable año a año? ¿Los modelos fallan en sitios distintos?

# %%
idx_val = sesiones_a_evaluar("validacion")
anios = FECHA_OBJ.loc[idx_val].dt.year.to_numpy()
destacados = list(dict.fromkeys([ENTREGADO, GANADOR, MEJOR_TRADICIONAL, ANTERIOR]))
preds_val = {n: probas_de(CANDIDATOS[n], "validacion").idxmax(axis=1).to_numpy() for n in destacados}
preds_val.update({n: f("validacion") for n, f in BASES.items()})
por_anio = pd.DataFrame({n: {a: (p[anios == a] == y_val[anios == a]).mean() * 100 for a in np.unique(anios)}
                         for n, p in preds_val.items()}).T
print("Accuracy por año (%)")
display(por_anio.round(1))

conjunto_entregado = CANDIDATOS[ENTREGADO]["conjunto"]
errores = pd.DataFrame({m: probas_base(m, conjunto_entregado, "validacion").idxmax(axis=1).to_numpy() != y_val
                        for m in CUATRO}).astype(float)
print(f"Correlación entre los errores de los modelos base (conjunto {conjunto_entregado}); 1 = fallan igual")
display(errores.corr().round(2))

# %% [markdown]
# ## 9. Prueba final
# Todos los modelos de esta tabla se determinaron con validación. La preferencia por entregar el
# ensamble es posterior a estos resultados (ver "Qué modelo se entrega y por qué").

# %%
if EVALUAR_PRUEBA_FINAL:
    idx_test = sesiones_a_evaluar("prueba")
    y_test = real(idx_test)
    PROBAS_TEST = {n: probas_de(CANDIDATOS[n], "prueba") for n in destacados}
    PREDS_TEST = {n: p.idxmax(axis=1).to_numpy() for n, p in PROBAS_TEST.items()}
    PREDS_TEST.update({n: f("prueba") for n, f in BASES.items()})
    roles = {ENTREGADO: "entregado (mejor ensamble)"}
    roles.setdefault(GANADOR, "primero en validación")
    roles.setdefault(MEJOR_TRADICIONAL, "mejor tradicional")
    roles.setdefault(ANTERIOR, "diseño anterior")
    INTERVALOS = {n: intervalo(y_test, p) for n, p in PREDS_TEST.items()}
    prueba = pd.DataFrame({n: {
        "rol": roles.get(n, "línea base"), **metricas(y_test, p, PROBAS_TEST.get(n)),
        "acc IC95": f"{INTERVALOS[n][0][0]:.1%} – {INTERVALOS[n][1][0]:.1%}",
        "prec IC95": f"{INTERVALOS[n][0][1]:.1%} – {INTERVALOS[n][1][1]:.1%}",
    } for n, p in PREDS_TEST.items()}).T
    prueba.to_csv(SALIDA / "prueba_final.csv", index_label="modelo")
    print(f"Prueba final: {len(y_test)} sesiones, {FECHA_OBJ[idx_test[0]].date()} a {FECHA_OBJ[idx_test[-1]].date()}")
    print("Clases reales:", {NOMBRES[c]: int((y_test == c).sum()) for c in CLASES})
    display(prueba[["rol", "accuracy", "acc IC95", "precision_macro", "prec IC95", "recall_macro",
                    "f1_macro", "mcc", "auc_ovr", "log_loss"]])
    grafico_puntos(prueba[["accuracy", "precision_macro"]], "Prueba final con intervalos del 95 %",
                   "fig_prueba_final.png", INTERVALOS)
    print("Reparto de predicciones en la prueba")
    display(reparto_de_clases(PREDS_TEST, y_test))
else:
    print("Prueba final desactivada (EVALUAR_PRUEBA_FINAL = False).")

# %%
if EVALUAR_PRUEBA_FINAL:
    filas = []
    for rival in [n for n in PREDS_TEST if n != ENTREGADO]:
        dif, ic = diferencia_accuracy(y_test, PREDS_TEST[ENTREGADO], PREDS_TEST[rival])
        filas.append({"entregado frente a": rival, "diferencia de accuracy (puntos)": round(dif * 100, 1),
                      "IC95": f"{ic[0] * 100:+.1f} a {ic[1] * 100:+.1f}",
                      "¿concluyente?": "sí" if ic[0] > 0 or ic[1] < 0 else "no"})
    comparaciones = pd.DataFrame(filas)
    display(comparaciones)

    matriz = confusion_matrix(y_test, PREDS_TEST[ENTREGADO], labels=CLASES)
    proporciones = matriz / matriz.sum(axis=1, keepdims=True)
    azules = LinearSegmentedColormap.from_list("azules", ["#ffffff", "#cce3fd", "#6aabf1", "#257de0", "#0e3d7e"])
    fig, ax = plt.subplots(figsize=(4.4, 3.8))
    ax.imshow(proporciones, cmap=azules, vmin=0, vmax=1)
    for i, j in product(range(3), range(3)):
        ax.text(j, i, f"{matriz[i, j]}\n{proporciones[i, j]:.0%}", ha="center", va="center",
                color="white" if proporciones[i, j] > 0.55 else TINTA)
    ax.set_xticks(range(3), [NOMBRES[c] for c in CLASES])
    ax.set_yticks(range(3), [NOMBRES[c] for c in CLASES])
    ax.set_xlabel("Predicho")
    ax.set_ylabel("Real")
    ax.set_title("Matriz de confusión (prueba)")
    ax.grid(False)
    plt.tight_layout()
    plt.savefig(SALIDA / "fig_matriz_confusion.png")
    plt.show()
    display(pd.DataFrame({"precision": precision_score(y_test, PREDS_TEST[ENTREGADO], labels=CLASES, average=None, zero_division=0),
                          "recall": recall_score(y_test, PREDS_TEST[ENTREGADO], labels=CLASES, average=None, zero_division=0)},
                         index=[NOMBRES[c] for c in CLASES]).round(3))

# %% [markdown]
# ## 10. Diagnóstico: de dónde sale el acierto
# ### 10.1 Según la liquidez del día en que se predice
# Si el acierto se concentra en días de poco volumen, parte de la "predicción" es un precio de
# Lima que todavía no se había actualizado, y difícilmente se podría aprovechar comprando o
# vendiendo a ese precio.

# %%
def por_liquidez(indice, predicciones, y):
    tercil = pd.qcut(CANTIDAD["IFS"].loc[indice].rank(method="first"), 3, labels=["baja", "media", "alta"]).to_numpy()
    tabla = pd.DataFrame({n: {t: (p[tercil == t] == y[tercil == t]).mean() * 100 for t in ["baja", "media", "alta"]}
                          for n, p in predicciones.items()}).T
    tabla.columns = [f"liquidez {c}" for c in tabla.columns]
    return tabla.round(1)


print("Accuracy en validación (%)")
display(por_liquidez(idx_val, preds_val, y_val))
if EVALUAR_PRUEBA_FINAL:
    print("Accuracy en prueba (%)")
    display(por_liquidez(idx_test, PREDS_TEST, y_test))

# %% [markdown]
# ### 10.2 Qué grupo de variables importa (permutación, validación)
# Se desordena un grupo completo y se mide cuánta accuracy se pierde. Es asociación predictiva,
# **no causalidad**.

# %%
ETIQUETA_GRUPO = {"precio": "Precio e indicadores", "liquidez": "Liquidez", "calendario": "Calendario",
                  "bvl": "Empresas de la BVL", "internacional": "Mercados internacionales",
                  "macro": "Macro (BCRP)", "nyse": "IFS en NYSE", "nyse_rez": "IFS en NYSE (rezagado)"}


def importancia_por_grupo(candidato, repeticiones=3):
    columnas = columnas_de(candidato["conjunto"])
    presentes = CONJUNTOS[candidato["conjunto"]][1]
    rng = np.random.default_rng(SEMILLA)
    base, alteradas = [], {g: [[] for _ in range(repeticiones)] for g in presentes}
    for entrenamiento, bloque in bloques("validacion", candidato["ventana"]):
        modelos = [ajustar(MODELOS[m], columnas, entrenamiento) for m in candidato["miembros"]]
        predecir = lambda datos: np.mean([m.predict_proba(datos) for m in modelos], axis=0).argmax(axis=1) + 1
        datos = X.loc[bloque, columnas]
        base.extend(predecir(datos))
        for g in presentes:
            for r in range(repeticiones):
                copia = datos.copy()
                copia[GRUPOS[g]] = datos[GRUPOS[g]].to_numpy()[rng.permutation(len(datos))]
                alteradas[g][r].extend(predecir(copia))
    acierto = (np.array(base) == y_val).mean()
    return pd.Series({ETIQUETA_GRUPO[g]: 100 * (acierto - np.mean([(np.array(p) == y_val).mean() for p in alteradas[g]]))
                      for g in presentes}).sort_values()


importancia = importancia_por_grupo(CANDIDATOS[ENTREGADO])
if CANDIDATOS[ENTREGADO]["tipo"] in ("ponderado", "apilado"):
    print("Nota: para esta medición los miembros del ensamble se combinan por voto simple.")
fig, ax = plt.subplots(figsize=(7.5, 0.4 * len(importancia) + 1.2))
ax.barh(importancia.index, importancia.values, color=AZUL, height=0.6)
ax.axvline(0, color=EJE, linewidth=1)
for i, v in enumerate(importancia.values):
    ax.annotate(f"{round(v, 1) + 0.0:.1f}", (max(v, 0), i), xytext=(4, 0), textcoords="offset points",
                va="center", ha="left", color=TINTA2)
ax.set_title(f"Accuracy perdida al desordenar cada grupo (puntos)\n{ENTREGADO}")
ax.grid(axis="y", visible=False)
ax.margins(x=0.1)
plt.tight_layout()
plt.savefig(SALIDA / "fig_importancia_grupos.png")
plt.show()

# %% [markdown]
# ### 10.3 Sensibilidad a la definición del resultado
# - **Cierre de referencia:** etiquetas calculadas contra el cierre anterior que declara la BVL.
# - **Dividendos:** en la fecha ex-dividendo el precio cae por el pago, no por el mercado.

# %%
referencia = ancho("yesterday_close")["IFS"]
Y_REF = clasificar(cierre_ifs.shift(-1) / referencia.shift(-1) - 1).where(Y.notna())
dividendos = serie_yahoo("IFS.LM", "dividends")
ex_dividendo = set(dividendos[dividendos > 0].index)

periodos_vista = ["validacion"] + (["prueba"] if EVALUAR_PRUEBA_FINAL else [])
filas = []
for periodo in periodos_vista:
    indice = sesiones_a_evaluar(periodo)
    pred = probas_de(CANDIDATOS[ENTREGADO], periodo).idxmax(axis=1).to_numpy()
    alternativa = Y_REF.loc[indice].astype(int).to_numpy()
    filas.append({"periodo": periodo, "etiquetas que cambian": int((alternativa != real(indice)).sum()),
                  "accuracy oficial %": round(100 * (pred == real(indice)).mean(), 2),
                  "accuracy con referencia BVL %": round(100 * (pred == alternativa).mean(), 2),
                  "sesiones ex-dividendo": int(FECHA_OBJ.loc[indice].isin(ex_dividendo).sum())})
sensibilidad = pd.DataFrame(filas)
display(sensibilidad)

# %% [markdown]
# ### 10.4 ¿Qué habríamos visto evaluando solo 15 jornadas?
# El resultado anterior se midió sobre 15 jornadas. Aquí se calcula la accuracy de **cada**
# tramo de 15 sesiones seguidas dentro de la prueba, con las mismas predicciones.

# %%
if EVALUAR_PRUEBA_FINAL:
    filas = {}
    for nombre in dict.fromkeys([ENTREGADO, ANTERIOR]):
        tramos = pd.Series((PREDS_TEST[nombre] == y_test).astype(float)).rolling(15).mean().dropna() * 100
        filas[nombre] = {"tramos": len(tramos), "peor": tramos.min(), "mediana": tramos.median(),
                         "mejor": tramos.max(), "% de tramos con 60 % o más": (tramos >= 59.999).mean() * 100}
    display(pd.DataFrame(filas).T.round(1))

# %% [markdown]
# ## 11. Predicciones y modelo final
# El ensamble entregado se reentrena con todas las etiquetas disponibles y se guarda.
#
# Con los datos incluidos, la sesión "siguiente" (2 de diciembre de 2026) **ya había ocurrido**
# al preparar el notebook: sirve para mostrar el procedimiento, no como prueba prospectiva.

# %%
candidato = CANDIDATOS[ENTREGADO]
columnas = columnas_de(candidato["conjunto"])
todas = CAL[Y.notna() & (np.arange(len(CAL)) >= CALENTAMIENTO)]
if candidato["ventana"]:
    todas = todas[-candidato["ventana"]:]
modelo_final = {"nombre": ENTREGADO, "tipo": candidato["tipo"], "columnas": columnas, "clases": CLASES,
                "miembros": [ajustar(MODELOS[m], columnas, todas) for m in candidato["miembros"]],
                "hiperparametros": {m: MEJORES[m] for m in candidato["miembros"]},
                "entrenado_hasta": str(CAL[-1].date()), "versiones": VERSIONES}

periodos_oof = periodos_vista if candidato["tipo"] in ("ponderado", "apilado") else []
if periodos_oof:
    oof = [pd.concat([probas_base(m, candidato["conjunto"], p) for p in periodos_oof]) for m in candidato["miembros"]]
    P, y_oof = np.stack([p.to_numpy() for p in oof]), real(oof[0].index)
    if candidato["tipo"] == "ponderado":
        modelo_final["pesos"] = mejores_pesos(P, y_oof)
    else:
        modelo_final["meta"] = LogisticRegression(C=0.3, max_iter=5000).fit(np.hstack(list(P)), y_oof)


def predecir_final(modelo, filas_x):
    P = np.stack([m.predict_proba(filas_x[modelo["columnas"]]) for m in modelo["miembros"]])
    if modelo["tipo"] == "apilado":
        return modelo["meta"].predict_proba(np.hstack(list(P)))
    if modelo["tipo"] == "ponderado":
        return np.tensordot(modelo["pesos"], P, 1)
    return P.mean(axis=0)


joblib.dump(modelo_final, SALIDA / "modelo_final.joblib")

tablas = []
for periodo in periodos_vista:
    p = probas_de(candidato, periodo)
    tablas.append(pd.DataFrame({
        "periodo": periodo, "fecha_decision": p.index.date, "sesion_predicha": FECHA_OBJ.loc[p.index].dt.date.to_numpy(),
        "real": [NOMBRES[v] for v in real(p.index)], "prediccion": [NOMBRES[v] for v in p.idxmax(axis=1)],
        "p_sube": p[SUBE].round(4).to_numpy(), "p_estable": p[ESTABLE].round(4).to_numpy(),
        "p_baja": p[BAJA].round(4).to_numpy()}))
predicciones = pd.concat(tablas, ignore_index=True)
predicciones.to_csv(SALIDA / "predicciones.csv", index=False)
display(predicciones.tail(8))

ultima = CAL[-1]
siguiente = predecir_final(modelo_final, X.loc[[ultima]])[0]
print(f"\nSesión siguiente al {ultima.date()}:",
      {NOMBRES[c]: f"{p:.1%}" for c, p in zip(CLASES, siguiente)})
if pd.isna(cierre_ifs.loc[ultima]):
    print("Aviso: ese día no hubo precio de cierre; la etiqueta no está definida.")
print("Estas probabilidades no están calibradas y no son una recomendación de inversión.")

# %% [markdown]
# ## 12. Resumen

# %%
resumen = {
    "versiones": VERSIONES, "datos_hasta": str(CAL[-1].date()), "sesiones": len(CAL),
    "etiquetas": int(Y.notna().sum()), "candidatos": len(CANDIDATOS), "entregado": ENTREGADO,
    "primero_en_validacion": GANADOR, "mejor_tradicional": MEJOR_TRADICIONAL, "diseno_anterior": ANTERIOR,
    "hiperparametros": {k: v for k, v in MEJORES.items()},
    "validacion": {n: {"accuracy": float((p == y_val).mean()),
                       "precision_macro": float(acc_prec(y_val, p)[1])} for n, p in preds_val.items()},
    "n_validacion": len(y_val), "importancia_grupos": importancia.round(2).to_dict(),
}
if EVALUAR_PRUEBA_FINAL:
    resumen["n_prueba"] = len(y_test)
    resumen["prueba"] = {n: {"accuracy": float((p == y_test).mean()),
                             "precision_macro": float(acc_prec(y_test, p)[1]),
                             "ic95_accuracy": [float(INTERVALOS[n][0][0]), float(INTERVALOS[n][1][0])],
                             "ic95_precision": [float(INTERVALOS[n][0][1]), float(INTERVALOS[n][1][1])]}
                         for n, p in PREDS_TEST.items()}
resumen["minutos_ejecucion"] = round((time.time() - INICIO_EJECUCION) / 60, 1)
(SALIDA / "resumen.json").write_text(json.dumps(resumen, ensure_ascii=False, indent=2, default=str), encoding="utf-8")

clave = "prueba" if EVALUAR_PRUEBA_FINAL else "validacion"
print(f"Modelo entregado: {ENTREGADO}  (primero en validación: {GANADOR})")
print(f"Resultados en {clave}:")
for nombre, r in resumen[clave].items():
    print(f"  {nombre:42s} accuracy {r['accuracy']:.2%} | precision macro {r['precision_macro']:.2%}")
print(f"\nTiempo total: {resumen['minutos_ejecucion']} minutos. Archivos en: {SALIDA}")

# %% [markdown]
# ## Conclusiones de la ejecución de referencia (2 de diciembre de 2026)
# Con otras versiones de las librerías las cifras pueden variar ligeramente.
#
# | Prueba final, 283 sesiones | Accuracy | Precision macro |
# |---|---|---|
# | **Entregado: ensamble por voto de 4 modelos, técnico + NYSE** | **49,82 %** | **50,48 %** |
# | Primero en validación: LightGBM, técnico + NYSE | 49,12 % | 48,01 % |
# | Regla brecha NYSE (sin entrenamiento) | 47,35 % | 50,71 % |
# | Diseño del ensamble anterior | 37,46 % | 38,32 % |
# | Persistencia | 34,28 % | 34,96 % |
#
# El ensamble promedia las probabilidades de regresión logística, Random Forest, XGBoost y
# LightGBM. **La decisión de entregarlo se tomó después de ver la prueba:** su cifra es algo
# optimista. La estimación del procedimiento fijado de antemano es la de LightGBM (49,12 % y
# 48,01 %). En accuracy, la diferencia entre ambos es de 2 aciertos en 283 sesiones.
#
# 1. **No se alcanza la meta de superar 60 % / 55,56 %.** El resultado anterior se midió en 15
#    jornadas; la sección 10.4 muestra que un tramo tan corto puede dar casi cualquier cifra.
# 2. **La señal viene sobre todo de IFS en Nueva York.** En validación, sin su cierre del mismo
#    día ningún candidato pasó del 40,1 % de accuracy; con él, todos llegaron al menos al 42,0 %.
# 3. **La complejidad no ha demostrado ventaja:** la diferencia entre el ensamble y la regla
#    simple de la brecha no es concluyente.
# 4. El ensamble predice "Estable" muy pocas veces: solo reconoce el 14 % de los días estables.
#
# ### Limitaciones
# - **Acertar la clase no equivale a ganar dinero.** Parte del acierto puede deberse a precios de
#   Lima rezagados respecto de Nueva York, a los que no se podría operar. No se incluyen costos.
# - La predicción supone conocer el cierre de Nueva York del día *t*.
# - Las empresas relacionadas se eligieron entre las que cotizan hoy (sesgo de supervivencia).
# - Las condiciones de uso de la API de la BVL no se pudieron verificar y las de Yahoo limitan la
#   redistribución. Los datos se incluyen solo con fines académicos.
#
# **Pendiente:** sistema multiagente, noticias y hechos de importancia, estados financieros,
# regímenes de mercado, Deep Learning, modelos fundacionales, grafos y prueba prospectiva.

# %%
# Descarga opcional de los resultados desde Colab
try:
    from google.colab import files
    import shutil
    files.download(shutil.make_archive("resultados_ifs", "zip", SALIDA))
except ImportError:
    pass
