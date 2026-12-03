"""Genera docs/red_multicapa.md: la red completa y un ejemplo real de validación.

Uso: igual que ronda5_validacion.py; el segundo argumento es el .md de salida.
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
import numpy as np

entrenamiento, bloque = list(bloques("validacion"))[-1]
red = ajustar(MODELOS5["mlp"], F, entrenamiento)
dia = bloque[-1]
imputador, escalador, mlp = [p for _, p in red.steps]
x = X.loc[[dia], F]
z = escalador.transform(imputador.transform(x))
h = np.maximum(0, z @ mlp.coefs_[0] + mlp.intercepts_[0])[0]
salida_lineal = h @ mlp.coefs_[1] + mlp.intercepts_[1]
p = np.exp(salida_lineal) / np.exp(salida_lineal).sum()
assert np.allclose(p, red.predict_proba(x)[0])
NOMBRES3 = ["Sube", "Estable", "Baja"]
real_dia = NOMBRES3[int(Y.loc[dia]) - 1]

def que(c):
    if c.startswith("ret_1_rez"): k = c[-1]; return "rendimiento del día" if k == "0" else f"rendimiento de hace {k} sesiones"
    if c.startswith("ret_"): return f"rendimiento de {c[4:]} sesiones"
    if c.startswith("ema_"): return f"distancia a la media móvil exponencial de {c[4:]}"
    if c.startswith("haar_a"): return f"wavelet de Haar, tendencia, nivel {c[-1]}"
    if c.startswith("haar_d"): return f"wavelet de Haar, cambio, nivel {c[-1]}"
    if c.startswith("volatilidad_"): return f"desviación de los rendimientos, {c[12:]} sesiones"
    return {"rsi_14": "fuerza relativa (0 a 100)", "volumen_rel": "volumen frente a su media de 20",
        "volumen_5_20": "volumen medio de 5 frente al de 20", "log_monto": "logaritmo del monto negociado",
        "rango": "(máximo − mínimo) / cierre", "posicion_rango": "lugar del cierre entre mínimo y máximo",
        "cierre_vs_promedio": "cierre frente al precio promedio", "cierre_vs_apertura": "cierre frente a la apertura",
        "sin_precio": "1 si no hubo precio", "dias_sin_precio": "días seguidos sin precio",
        "dia_semana": "0 es lunes", "mes": "mes del año", "brecha": "precio en Nueva York frente a Lima",
        "brecha_rez1": "brecha del día anterior", "brecha_vs_media20": "brecha frente a su media de 20",
        "nyse_ret1": "rendimiento del día en Nueva York", "nyse_ret5": "rendimiento de 5 días en Nueva York",
        "nyse_volumen_rel": "volumen en Nueva York frente a su media de 20"}.get(c, c)

num = lambda v: "sin dato" if np.isnan(v) else f"{v:.4f}".replace(".", ",")
pct = lambda v: f"{100 * v:.1f} %".replace(".", ",")
filas = "\n".join(f"| {i + 1} | `{c}` | {que(c)} | {num(x.iloc[0, i])} | {num(z[0, i])} |" for i, c in enumerate(F))
ocultas = "\n".join(f"| h{i + 1} | {num(v)} | " + " | ".join(num(w) for w in mlp.coefs_[1][i]) + " |" for i, v in enumerate(h))
fecha = str(dia.date())
n_par = sum(w.size for w in mlp.coefs_) + sum(b.size for b in mlp.intercepts_)

md = f"""# Red neuronal multicapa aplicada a IFS

**No forma parte del modelo entregado.** Se probó en validación y no demostró ventaja
([registro de experimentos](../reports/registro_experimentos.md)).

## 1. El problema

Con los datos conocidos de una sesión, anticipar la siguiente: **Sube** (más de +0,55 %), **Baja**
(menos de −0,50 %) o **Estable**.

## 2. Arquitectura

```mermaid
flowchart LR
    E["Entrada<br/>41 variables"] --> P["Preparación<br/>mediana y escalado"]
    P -- "W1 (41×16) + b1" --> H["Capa oculta<br/>16 neuronas, ReLU"]
    H -- "W2 (16×3) + b2" --> O["Softmax"]
    O --> S1["Sube"]
    O --> S2["Estable"]
    O --> S3["Baja"]
```

| Elemento | Valor |
|---|---|
| Entradas | {len(F)} |
| Capas ocultas | 1, de 16 neuronas |
| Activación | ReLU en la oculta, softmax en la salida |
| Parámetros | {n_par} |
| Función de error | entropía cruzada con penalización L2 (alpha = 3) |
| Optimizador | Adam, hasta 2000 iteraciones |
| Entrenamiento | walk-forward: se reentrena cada 63 sesiones solo con el pasado |

## 3. Cómo aprende

1. Predice: `h = ReLU(W1·z + b1)` y `p = softmax(W2·h + b2)`.
2. Mide el error: `L = −Σ y·log(p) + penalización de pesos grandes`.
3. Reparte el error hacia atrás (retropropagación).
4. Corrige los pesos y repite.

## 4. Ejemplo calculado: sesión del {fecha}

La red se entrenó con {len(entrenamiento)} sesiones anteriores.

### 4.1 Las 41 entradas

«Escalado» es el valor que entra a la red: (valor − media) / desviación.

| N.º | Variable | Qué es | Valor | Escalado |
|---|---|---|---|---|
{filas}

### 4.2 Capa oculta y pesos hacia la salida

| Neurona | Activación | Peso a Sube | Peso a Estable | Peso a Baja |
|---|---|---|---|---|
{ocultas}

Los pesos de entrada a la capa oculta (41×16 = 656) no se listan.

### 4.3 Salida

| Sube | Estable | Baja |
|---|---|---|
| {pct(p[0])} | {pct(p[1])} | {pct(p[2])} |

**Predicción: {NOMBRES3[p.argmax()]}. Lo que pasó: {real_dia}.** Es un solo ejemplo: no mide qué tan buena es.

## 5. Resultados en validación (998 sesiones, 2021 a mayo de 2025)

| Modelo | Accuracy | Precision macro |
|---|---|---|
| Red multicapa sola | 41,28 % | 41,89 % |
| Ensamble de cuatro (entregado) | 45,79 % | 43,05 % |

| Días de entrenamiento | Acierta lo ya visto | Acierta lo nuevo |
|---|---|---|
| 250 | 75,9 % | 37,4 % |
| 500 | 70,3 % | 39,3 % |
| 1000 | 60,2 % | 41,7 % |
| 1500 | 56,7 % | 41,9 % |
| 2000 | 55,6 % | 42,0 % |
| Todos | 53,7 % | 41,3 % |

Con pocos datos memoriza; desde unas 1000 sesiones deja de mejorar.

## 6. Referencias

- Rumelhart, D. E., Hinton, G. E., y Williams, R. J. (1986). *Nature, 323*, 533–536. <https://doi.org/10.1038/323533a0>
- Kingma, D. P., y Ba, J. (2015). Adam. *ICLR*. <https://arxiv.org/abs/1412.6980>
- Grinsztajn, L., Oyallon, E., y Varoquaux, G. (2022). *NeurIPS*. <https://arxiv.org/abs/2207.08815>
"""
salida.write_text(md, encoding="utf-8", newline="\n")
print(fecha, len(entrenamiento), n_par, [pct(v) for v in p], NOMBRES3[p.argmax()], real_dia)
