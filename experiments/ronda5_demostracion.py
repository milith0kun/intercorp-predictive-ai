"""Ronda 5, demostración: ¿es real la ventaja de sumar la red multicapa? Solo validación.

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
P = {n: walk_forward(f, F, "validacion") for n, f in MODELOS5.items()}
CUATRO = ["lr", "rf", "xgb", "lgbm"]
import numpy as np

CUATRO = ["lr", "rf", "xgb", "lgbm"]
indice = sesiones_a_evaluar("validacion")
y = real(indice)
base = sum(P[n] for n in CUATRO)
a = (base / 4).idxmax(axis=1).to_numpy()
b = ((base + P["mlp"]) / 5).idxmax(axis=1).to_numpy()
solo_a, solo_b = int(((a == y) & (b != y)).sum()), int(((b == y) & (a != y)).sum())
print(f"sesiones {len(y)} | misma predicción {(a == b).sum()} | acierta solo el actual {solo_a} | acierta solo con la red {solo_b}")
from scipy.stats import binomtest
print(f"prueba exacta de McNemar: p = {binomtest(solo_b, solo_a + solo_b, 0.5).pvalue:.2f}")
d = np.array([(b[i] == y[i]).mean() - (a[i] == y[i]).mean() for i in remuestras(len(y))])
print(f"remuestreos en que la red NO mejora: {(d <= 0).mean():.0%}")
anios = FECHA_OBJ.loc[indice].dt.year.to_numpy()
for an in np.unique(anios):
    m = anios == an
    print(f"{an}: actual {(a[m] == y[m]).mean():.2%} | con red {(b[m] == y[m]).mean():.2%} | n={m.sum()}")
for semilla in (1, 2, 3, 4, 5):
    f = lambda: make_pipeline(SimpleImputer(strategy="median", keep_empty_features=True), StandardScaler(),
                              MLPClassifier(hidden_layer_sizes=(16,), alpha=3.0, max_iter=2000, random_state=semilla))
    c = ((base + walk_forward(f, F, "validacion")) / 5).idxmax(axis=1).to_numpy()
    acc, prec = acc_prec(y, c)
    print(f"semilla {semilla}: accuracy {acc:.2%} precision {prec:.2%}")
