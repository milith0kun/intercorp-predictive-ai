"""Ronda 4: intentos de mejora comparados SOLO en validación (2021-01 a 2025-05).

Reutiliza las celdas del notebook hasta el motor de evaluación; no ejecuta nada de la prueba final.
La lista de candidatos se fijó antes de ejecutar. Referencia a batir: Voto 4 · F.

Uso (desde una carpeta que contenga datos_ifs_bvl.zip):
    python -I ronda4_validacion.py <fuente_del_notebook.py> <salida.csv>
"""

import os
import re
import sys
from pathlib import Path

os.environ["IFS_SIN_PRUEBA"] = "1"
os.environ["MPLBACKEND"] = "Agg"

import numpy as np
import pandas as pd
from sklearn.discriminant_analysis import LinearDiscriminantAnalysis
from sklearn.ensemble import ExtraTreesClassifier, HistGradientBoostingClassifier
from sklearn.impute import SimpleImputer
from sklearn.neighbors import KNeighborsClassifier
from sklearn.neural_network import MLPClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC

fuente, salida = Path(sys.argv[1]), Path(sys.argv[2]).resolve()
texto = fuente.read_text(encoding="utf-8")
texto = texto[:texto.index("# ## 6. Líneas base")]          # datos, variables y motor
for bloque in re.split(r"(?m)^# %%", texto)[1:]:
    cabecera, _, cuerpo = bloque.partition("\n")
    if cabecera.strip() != "[markdown]":
        exec(cuerpo, globals())

# modelos del notebook, con los hiperparámetros ya elegidos en 2019-2020
modelos_src = fuente.read_text(encoding="utf-8")
exec(modelos_src[modelos_src.index("def regresion_logistica"):modelos_src.index("CONSTRUCTORES = {")], globals())
assert max(PERIODOS["validacion"]) < PERIODOS["prueba"][0]

BASE = {
    "lr": lambda: regresion_logistica(C=0.003, class_weight=None),
    "rf": lambda: random_forest(max_depth=6, min_samples_leaf=20),
    "xgb": lambda: modelo_xgboost(max_depth=3, learning_rate=0.01),
    "lgbm": lambda: modelo_lightgbm(num_leaves=4, min_child_samples=30),
}


def escalado(modelo):
    return lambda: make_pipeline(SimpleImputer(strategy="median", keep_empty_features=True),
                                 StandardScaler(), modelo())


NUEVOS = {
    "extra": lambda: make_pipeline(
        SimpleImputer(strategy="constant", fill_value=-999.0, keep_empty_features=True),
        ExtraTreesClassifier(n_estimators=400, max_depth=8, min_samples_leaf=20,
                             random_state=SEMILLA, n_jobs=HILOS)),
    "hist": lambda: HistGradientBoostingClassifier(max_depth=3, learning_rate=0.02, max_iter=200,
                                                   min_samples_leaf=40, l2_regularization=5.0,
                                                   early_stopping=False, random_state=SEMILLA),
    "svm": escalado(lambda: SVC(C=0.3, gamma="scale", probability=True, random_state=SEMILLA)),
    "knn": escalado(lambda: KNeighborsClassifier(n_neighbors=75)),
    "mlp": escalado(lambda: MLPClassifier(hidden_layer_sizes=(16,), alpha=3.0, max_iter=2000,
                                          random_state=SEMILLA)),
    "lda": escalado(lambda: LinearDiscriminantAnalysis(solver="lsqr", shrinkage="auto")),
}

# --- variables nuevas, todas con información hasta el día t ---
cf = cierre_ifs.ffill()
r1 = cf / cf.shift(1) - 1
brecha = X["brecha"]
extra = pd.DataFrame(index=X.index)
extra["brecha_sobre_vol"] = brecha / X["volatilidad_20"].replace(0, np.nan)
extra["brecha_senal"] = np.where(brecha > UMBRAL_SUBE, 1.0, np.where(brecha < UMBRAL_BAJA, -1.0, 0.0))
extra.loc[brecha.isna(), "brecha_senal"] = np.nan
extra["brecha_sin_precio"] = brecha * X["sin_precio"]
extra["brecha_x_volumen"] = brecha * X["volumen_rel"].clip(upper=5)
extra["ny_menos_lima_1"] = X["nyse_ret1"] - r1
extra["brecha_vs_media5"] = brecha - brecha.rolling(5, min_periods=2).mean()
extra["brecha_vs_media60"] = brecha - brecha.rolling(60, min_periods=20).mean()
externos = construir_caracteristicas(bvl, yahoo, bcrp)[0][
    ["sp500_ret1", "xlf_ret1", "epu_ret1", "bap_ny_ret1", "eem_ret1", "vix_ret1"]]
X = pd.concat([X, extra, externos[[c for c in externos if c not in X]]], axis=1)

F = [c for g in ["precio", "liquidez", "calendario", "nyse"] for c in GRUPOS[g]]
CONJ = {
    "F": F,
    "F+brecha": F + list(extra),
    "F+brecha+ext": F + list(extra) + list(externos),
    "NY+liq": GRUPOS["nyse"] + GRUPOS["liquidez"] + list(extra),
}

CACHE = {}


def probas(modelo, conjunto="F", ventana=None):
    clave = (modelo, conjunto, ventana)
    if clave not in CACHE:
        fabrica = {**BASE, **NUEVOS}[modelo]
        CACHE[clave] = walk_forward(fabrica, CONJ[conjunto], "validacion", ventana)
    return CACHE[clave]


def voto(miembros, conjunto="F", ventana=None):
    return sum(probas(m, conjunto, ventana) for m in miembros) / len(miembros)


CUATRO = list(BASE)
indice = sesiones_a_evaluar("validacion")
y = real(indice)
regla = clasificar(X["brecha"]).loc[indice].fillna(ESTABLE).astype(int)
regla_p = pd.DataFrame({c: (regla == c).astype(float) for c in CLASES})


def con_umbral_aprendido(p):
    """Pondera cada clase con factores elegidos solo con predicciones anteriores."""
    salida_p = p.copy()
    P = p.to_numpy()
    rejilla = [np.array([a, b, 1.0]) for a in (0.8, 0.9, 1.0, 1.1, 1.25) for b in (0.8, 1.0, 1.2, 1.4, 1.6)]
    for k in range(MIN_HISTORIAL, len(p), REENTRENAR_CADA):
        w = max(rejilla, key=lambda v: sum(acc_prec(y[:k], (P[:k] * v).argmax(axis=1) + 1)))
        salida_p.iloc[k:k + REENTRENAR_CADA] = P[k:k + REENTRENAR_CADA] * w
    return salida_p


candidatos = {"Voto 4 · F (referencia)": lambda: voto(CUATRO)}
for m in NUEVOS:
    candidatos[f"{m} · F"] = lambda m=m: probas(m)
for c in ("F+brecha", "F+brecha+ext", "NY+liq"):
    candidatos[f"Voto 4 · {c}"] = lambda c=c: voto(CUATRO, c)
    candidatos[f"lgbm · {c}"] = lambda c=c: probas("lgbm", c)
    candidatos[f"lr · {c}"] = lambda c=c: probas("lr", c)
candidatos["Voto 4+extra+hist"] = lambda: voto(CUATRO + ["extra", "hist"])
candidatos["Voto 4+svm+lda"] = lambda: voto(CUATRO + ["svm", "lda"])
candidatos["Voto 10 modelos"] = lambda: voto(CUATRO + list(NUEVOS))
for w in (0.15, 0.30):
    candidatos[f"Voto 4 + regla brecha {w}"] = lambda w=w: (1 - w) * voto(CUATRO) + w * regla_p
candidatos["Voto 4 · clases ponderadas"] = lambda: con_umbral_aprendido(voto(CUATRO))
for v in (500, 1000, 1500):
    candidatos[f"Voto 4 · F · móvil {v}"] = lambda v=v: voto(CUATRO, "F", v)

ref = voto(CUATRO).idxmax(axis=1).to_numpy()
filas = []
for nombre, f in candidatos.items():
    pred = f().idxmax(axis=1).to_numpy()
    acc, prec = acc_prec(y, pred)
    dif, ic = diferencia_accuracy(y, pred, ref)
    filas.append({"candidato": nombre, "accuracy": 100 * acc, "precision_macro": 100 * prec,
                  "puntaje": 50 * (acc + prec), "dif_acc_vs_ref": 100 * dif,
                  "ic95_inf": 100 * ic[0], "ic95_sup": 100 * ic[1]})
    print(f"{nombre:34s} acc {acc:.2%}  prec {prec:.2%}", flush=True)

tabla = pd.DataFrame(filas).sort_values("puntaje", ascending=False).round(2)
tabla.to_csv(salida, index=False)
print("\n" + tabla.head(10).to_string(index=False))
