"""Ronda 5: CatBoost y red multicapa como votantes adicionales, SOLO en validación (2021-01 a 2025-05).

Candidatos y criterio fijados antes de ejecutar. Se cambia el modelo solo si un candidato supera a
Voto 4 · F en accuracy con el límite inferior del IC 95 % mayor que 0 y sin perder precision macro.

Uso (desde una carpeta que contenga datos_ifs_bvl.zip; requiere catboost):
    python -I ronda5_validacion.py <fuente_del_notebook.py> <salida.csv>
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
CANDIDATOS5 = {
    "Voto 4 (actual)": CUATRO,
    "CatBoost solo": ["cat"],
    "Voto 5 con CatBoost": CUATRO + ["cat"],
    "Voto 5 con red multicapa": CUATRO + ["mlp"],
    "Voto 6 con CatBoost y red": CUATRO + ["cat", "mlp"],
    "Voto 4, CatBoost en lugar de XGBoost": ["lr", "rf", "cat", "lgbm"],
}
indice = sesiones_a_evaluar("validacion")
y = real(indice)
voto = lambda m: sum(P[n] for n in m) / len(m)
ref = voto(CUATRO).idxmax(axis=1).to_numpy()
filas = []
for nombre, miembros in CANDIDATOS5.items():
    pred = voto(miembros).idxmax(axis=1).to_numpy()
    acc, prec = acc_prec(y, pred)
    dif, ic = diferencia_accuracy(y, pred, ref)
    filas.append({"candidato": nombre, "accuracy": 100 * acc, "precision_macro": 100 * prec,
                  "dif_acc_vs_ref": 100 * dif, "ic95_inf": 100 * ic[0], "ic95_sup": 100 * ic[1]})
tabla = pd.DataFrame(filas).round(2)
tabla.to_csv(salida, index=False)
print(f"sesiones de validación: {len(y)}\n{tabla.to_string(index=False)}")
