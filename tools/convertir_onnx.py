"""Convierte results/modelo_final.joblib a ONNX para ejecutarlo desde Next.js (se usa una sola vez).

Genera en web/modelo/:
  lr.onnx rf.onnx xgb.onnx lgbm.onnx   los cuatro clasificadores
  preproceso.json                      columnas y parámetros que se aplican antes de cada uno
  paridad.json                         entradas y probabilidades originales de las sesiones de prueba

Uso (desde una carpeta que contenga datos_ifs_bvl.zip):
    python -I convertir_onnx.py <raíz del proyecto>
"""

import json
import os
import re
import sys
from pathlib import Path

os.environ["IFS_SIN_PRUEBA"] = "1"
os.environ["MPLBACKEND"] = "Agg"

import joblib
import numpy as np
import onnxruntime as ort
from onnxmltools import convert_lightgbm, convert_xgboost
from onnxmltools.convert.common.data_types import FloatTensorType as FloatML
from skl2onnx import convert_sklearn
from skl2onnx.common.data_types import FloatTensorType

raiz = Path(sys.argv[1]).resolve()
destino = raiz / "web" / "modelo"

# Variables exactamente como las calcula el notebook
fuente = (raiz / "src" / "notebook" / "ifs_prediccion_colab.py").read_text(encoding="utf-8")
for bloque in re.split(r"(?m)^# %%", fuente[:fuente.index("# ## 5. Motor de evaluación")])[1:]:
    cabecera, _, cuerpo = bloque.partition("\n")
    if cabecera.strip() != "[markdown]":
        exec(cuerpo, globals())

modelo = joblib.load(raiz / "results" / "modelo_final.joblib")
columnas = modelo["columnas"]
n = len(columnas)
logistica, bosque, xgb, lgbm = modelo["miembros"]
imputador, escalador, _, clasificador_lr = [paso for _, paso in logistica.steps]
imputador_rf, clasificador_rf = [paso for _, paso in bosque.steps]

preproceso = {
    "columnas": columnas,
    "clases": ["Sube", "Estable", "Baja"],
    "logistica": {
        "medianas": imputador.statistics_.tolist(),
        "indicadores": imputador.indicator_.features_.tolist(),
        "media": escalador.mean_.tolist(),
        "escala": escalador.scale_.tolist(),
        "recorte": 5,
    },
    "bosque": {"relleno": float(imputador_rf.fill_value)},
    "entrenado_hasta": modelo["entrenado_hasta"],
}


def a_matriz_lr(x):
    p = preproceso["logistica"]
    lleno = np.where(np.isnan(x), p["medianas"], x)
    z = np.hstack([lleno, np.isnan(x)[:, p["indicadores"]].astype(float)])
    return np.clip((z - p["media"]) / p["escala"], -p["recorte"], p["recorte"])


def guardar(onx, nombre):
    (destino / f"{nombre}.onnx").write_bytes(onx.SerializeToString())


n_lr = clasificador_lr.coef_.shape[1]
guardar(convert_sklearn(clasificador_lr, initial_types=[("x", FloatTensorType([None, n_lr]))],
                        options={"zipmap": False}), "lr")
guardar(convert_sklearn(clasificador_rf, initial_types=[("x", FloatTensorType([None, n]))],
                        options={"zipmap": False}), "rf")
booster = xgb.get_booster()
nombres_originales, booster.feature_names = booster.feature_names, None
guardar(convert_xgboost(xgb, initial_types=[("x", FloatML([None, n]))]), "xgb")
booster.feature_names = nombres_originales
guardar(convert_lightgbm(lgbm, initial_types=[("x", FloatML([None, n]))], zipmap=False), "lgbm")


def probar(nombre, matriz):
    sesion = ort.InferenceSession(destino / f"{nombre}.onnx")
    salidas = sesion.run(None, {sesion.get_inputs()[0].name: matriz.astype(np.float32)})
    return np.asarray(salidas[1])


# Paridad sobre todas las sesiones con datos y, aparte, el detalle de las de prueba
filas = X.iloc[60:][columnas]
x = filas.to_numpy(dtype=float)
originales = [m.predict_proba(filas) for m in modelo["miembros"]]
convertidos = [
    probar("lr", a_matriz_lr(x)),
    probar("rf", np.where(np.isnan(x), preproceso["bosque"]["relleno"], x)),
    probar("xgb", x),
    probar("lgbm", x),
]
for nombre, a, b in zip(["logística", "random forest", "xgboost", "lightgbm"], originales, convertidos):
    d = np.abs(a - b).max(axis=1)
    print(f"{nombre:14s} diferencia máxima {d.max():.6f} | filas con diferencia > 0.001: {(d > 1e-3).sum()}")
voto_a, voto_b = np.mean(originales, axis=0), np.mean(convertidos, axis=0)
d = np.abs(voto_a - voto_b).max(axis=1)
print(f"\nensamble: {len(filas)} filas | diferencia máxima {d.max():.6f} | "
      f"clases distintas: {(voto_a.argmax(1) != voto_b.argmax(1)).sum()}")

en_prueba = filas.index >= "2025-05-30"
(destino / "preproceso.json").write_text(json.dumps(preproceso), encoding="utf-8")
(destino / "paridad.json").write_text(json.dumps({
    "fechas": [str(f.date()) for f in filas.index[en_prueba]],
    "x": [[None if np.isnan(v) else v for v in fila] for fila in x[en_prueba]],
    "probabilidades": voto_a[en_prueba].tolist(),
}), encoding="utf-8")
print("archivos:", {p.name: f"{p.stat().st_size / 1024:.0f} KB" for p in sorted(destino.iterdir())})
