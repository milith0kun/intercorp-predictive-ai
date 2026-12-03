"""Curva de aprendizaje de la red multicapa según cuánta historia reciente usa. Solo validación.

Uso: igual que ronda5_validacion.py (el segundo argumento no se usa).
"""

import os
import re
import sys
from pathlib import Path

os.environ["IFS_SIN_PRUEBA"] = "1"
os.environ["MPLBACKEND"] = "Agg"

import pandas as pd
from catboost import CatBoostClassifier
from sklearn.impute import SimpleImputer
from sklearn.neural_network import MLPClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

fuente, salida = Path(sys.argv[1]), Path(sys.argv[2]).resolve()
texto = fuente.read_text(encoding="utf-8")
for bloque in re.split(r"(?m)^# %%", texto[:texto.index("# ## 6. Líneas base")])[1:]:
    cabecera, _, cuerpo = bloque.partition("\n")
    if cabecera.strip() != "[markdown]":
        exec(cuerpo, globals())
exec(texto[texto.index("def regresion_logistica"):texto.index("CONSTRUCTORES = {")], globals())
assert max(PERIODOS["validacion"]) < PERIODOS["prueba"][0]

MODELOS5 = {
    "lr": lambda: regresion_logistica(C=0.003, class_weight=None),
    "rf": lambda: random_forest(max_depth=6, min_samples_leaf=20),
    "xgb": lambda: modelo_xgboost(max_depth=3, learning_rate=0.01),
    "lgbm": lambda: modelo_lightgbm(num_leaves=4, min_child_samples=30),
    "cat": lambda: CatBoostClassifier(iterations=300, depth=4, learning_rate=0.02, l2_leaf_reg=5.0,
                                      loss_function="MultiClass", random_seed=SEMILLA,
                                      thread_count=HILOS, verbose=False, allow_writing_files=False),
    "mlp": lambda: make_pipeline(SimpleImputer(strategy="median", keep_empty_features=True), StandardScaler(),
                                 MLPClassifier(hidden_layer_sizes=(16,), alpha=3.0, max_iter=2000,
                                               random_state=SEMILLA)),
}
F = [c for g in ["precio", "liquidez", "calendario", "nyse"] for c in GRUPOS[g]]
CUATRO = ["lr", "rf", "xgb", "lgbm"]
indice = sesiones_a_evaluar("validacion")
y = real(indice)
for ventana in (250, 500, 1000, 1500, 2000, None):
    filas = [len(e) for e, _ in bloques("validacion", ventana)]
    acc, prec = acc_prec(y, walk_forward(MODELOS5["mlp"], F, "validacion", ventana).idxmax(axis=1).to_numpy())
    entrenamiento = []
    for e, _ in bloques("validacion", ventana):
        m = ajustar(MODELOS5["mlp"], F, e)
        entrenamiento.append((m.predict(X.loc[e, F]) == Y.loc[e].astype(int) - 1).mean())
    print(f"ventana {str(ventana):5s} filas {min(filas)}-{max(filas)} | entrenamiento {sum(entrenamiento) / len(entrenamiento):.2%}"
          f" | validación {acc:.2%} | precision {prec:.2%}", flush=True)
