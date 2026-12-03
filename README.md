# Predicción de la tendencia bursátil de Intercorp (IFS) en la BVL

Con lo que se sabe al cierre de hoy, ¿la acción de Intercorp Financial Services **sube**, se
mantiene **estable** o **baja** en la próxima sesión de la Bolsa de Valores de Lima?

Proyecto académico del curso Análisis de Datos Empresariales, con datos reales hasta el 1 de
diciembre de 2026.

[![Abrir en Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/milith0kun/intercorp-predictive-ai/blob/main/notebooks/IFS_prediccion_colab.ipynb)

## Contenido

| Para | Ir a |
|---|---|
| Entenderlo en un minuto | [El proyecto en un minuto](#el-proyecto-en-un-minuto) |
| Explicar el fundamento | [Marco teórico](#marco-teórico) |
| Mostrar las cifras | [Resultados](#resultados) · [Qué aportó cada componente](#qué-aportó-cada-componente) |
| Responder preguntas | [Limitaciones](#limitaciones) · [Preguntas frecuentes](#preguntas-frecuentes) |
| Ejecutar o revisar archivos | [Ejecutar en Google Colab](#ejecutar-en-google-colab) · [Dónde ver cada cosa](#dónde-ver-cada-cosa) |
| Citar | [Referencias](#referencias) |

## El proyecto en un minuto

| Pregunta | Respuesta |
|---|---|
| ¿Qué se predice? | Si IFS subirá, quedará estable o bajará en la siguiente sesión de la BVL |
| ¿Con qué información? | 41 variables de la cotización de IFS en Lima y en Nueva York |
| ¿Con qué modelo? | Cuatro clasificadores que votan promediando sus probabilidades |
| ¿Cómo se probó? | Entrenando siempre con el pasado y prediciendo el futuro (*walk-forward*) |
| ¿Qué se obtuvo? | **49,82 % de accuracy y 50,48 % de precision macro** en 283 sesiones |
| ¿Qué se descubrió? | La información útil viene sobre todo de Nueva York |

```mermaid
flowchart LR
    A["IFS en la BVL<br/>precio y volumen"] --> C["41 variables<br/>sin información futura"]
    B["IFS en Nueva York"] --> C
    C --> D1["Regresión logística"]
    C --> D2["Random Forest"]
    C --> D3["XGBoost"]
    C --> D4["LightGBM"]
    D1 --> E["Voto: promedio<br/>de probabilidades"]
    D2 --> E
    D3 --> E
    D4 --> E
    E --> F["Sube · Estable · Baja"]
```

## Marco teórico

### 1. El problema

Es un problema de **clasificación supervisada de tres clases**: el modelo estudia días pasados (lo
que se sabía ese día y lo que ocurrió después) y aprende a asignar una clase a un día nuevo.

Lo que se clasifica es el rendimiento de la sesión siguiente, donde *P* es el precio de cierre de
IFS en la BVL (en dólares):

```math
r_{t+1} = \frac{P_{t+1}}{P_t} - 1
```

| Clase | Condición |
|---|---|
| **Sube** | rendimiento mayor que +0,55 % |
| **Estable** | entre −0,50 % y +0,55 % |
| **Baja** | rendimiento menor que −0,50 % |

Ejemplo: si IFS cierra hoy en 50,00 y mañana en 50,40, el rendimiento es +0,80 %: **Sube**.

- La predicción se hace la noche del día *t*, con Lima y Nueva York ya cerradas.
- Los umbrales vienen del trabajo anterior y no se cambiaron para mejorar las cifras.
- Si una de las dos sesiones no tiene precio de cierre, no hay etiqueta. No se cuenta como
  «estable»: no negociar no es lo mismo que no moverse.

### 2. Por qué es difícil

- **Mercado eficiente.** La hipótesis del mercado eficiente (Fama, 1970) sostiene que los precios ya
  reflejan la información disponible. Si es así, lo que ya se sabe no debería anticipar el siguiente
  movimiento, y cualquier ventaja hay que demostrarla con datos que el modelo no haya visto.
- **Poca negociación.** El 7,6 % de las sesiones de IFS en Lima no tiene precio de cierre.
- **El comportamiento cambia.** Hasta 2019 «estable» era la clase más frecuente; desde 2020 las tres
  están más equilibradas.
- **Pocos datos.** Hay 3 213 días con etiqueta, poco para modelos muy complejos.

![Reparto de las tres clases por año](results/fig_clases_por_anio.png)

### 3. La idea central: Lima y Nueva York

IFS cotiza en Lima y, desde julio de 2019, también en Nueva York (NYSE). Cuando un mismo título
cotiza en varios mercados, la información nueva puede incorporarse antes en uno de ellos. Hasbrouck
(1995) propuso cómo medirlo y encontró que, en las 30 acciones del Dow Jones, ocurre sobre todo en
NYSE. Aquí no se aplica su método; se toma la idea: **el precio de Lima puede ir detrás**.

Esa diferencia se mide con la **brecha**:

```math
\text{brecha}_t = \frac{P^{\,NY}_t}{P^{\,Lima}_t} - 1
```

Ejemplo: si en Lima el último precio es 50,00 y en Nueva York 50,60, la brecha es +1,2 %: Nueva York
ya valora más la acción y, si la idea es correcta, Lima tenderá a subir para alcanzarla.

Con la brecha se construyó una **regla de una línea**, sin entrenamiento: si supera +0,55 %, «sube»;
si es menor que −0,50 %, «baja»; si no, «estable». Es el rival que cualquier modelo debe superar.

### 4. Los datos

| Fuente | Qué se descargó | Series | Filas |
|---|---|---|---|
| Bolsa de Valores de Lima | precios y volúmenes de 27 empresas | 27 | 99 553 |
| Yahoo Finance | IFS y BAP en NYSE, índices, ETF, tasas, cobre y oro | 11 | 39 357 |
| BCRPData | tipo de cambio, riesgo país y tasas | 7 | 25 315 |

Periodo: del 2 de enero de 2012 al 1 de diciembre de 2026 (3 743 sesiones). Reparto de las clases:
estable 40,1 %, sube 30,6 %, baja 29,3 %.

El modelo entregado usa **solo IFS en Lima y en Nueva York**. Lo demás se probó y, teniendo Nueva
York, no mejoró el resultado.

Antes de modelar se auditó todo ([informe de calidad](reports/calidad_de_datos.md)):

- Yahoo no es fiable para IFS en Lima: 302 de 3 399 cierres difieren de la BVL. Por eso se usa la BVL.
- No se rellenan precios inventados ni se interpola.
- Un dato corrupto del BCRP se descartó y quedó registrado.

### 5. Las variables

Las 41 se calculan **solo con información disponible hasta el día *t***.

| Familia | Cuántas | Qué son | Qué intentan captar |
|---|---|---|---|
| Rendimientos | 10 | de cada uno de los últimos 5 días, y acumulados a 2, 3, 5, 10 y 20 sesiones | inercia o rebote |
| Medias móviles exponenciales (EMA) | 4 | distancia del precio a su EMA de 5, 10, 20 y 50 | tendencia |
| Wavelet de Haar | 6 | aproximación y detalle a 2, 4 y 8 sesiones | separar tendencia de ruido |
| RSI | 1 | índice de fuerza relativa de 14 sesiones | subidas o bajadas excesivas |
| Volatilidad | 3 | desviación estándar de los rendimientos a 5, 10 y 20 | cuánto se está moviendo |
| Liquidez y forma de la sesión | 9 | volumen relativo, monto, rango del día, cierre frente a apertura y promedio, días sin precio | cuánto y cómo se negoció |
| Calendario | 2 | día de la semana y mes | patrones de calendario |
| Nueva York | 6 | brecha (hoy, ayer y frente a su media de 20), rendimiento a 1 y 5 días, volumen relativo | lo que Nueva York ya sabe |

**EMA.** Un promedio que pesa más lo reciente. La variable es cuánto se aleja el precio de él.

```math
\text{EMA}_t = \alpha P_t + (1-\alpha)\,\text{EMA}_{t-1}, \qquad \alpha = \frac{2}{n+1}
```

**RSI** (Wilder, 1978). Compara las subidas medias (*G*) con las caídas medias (*L*). Va de 0 a 100:
cerca de 100 ha subido casi siempre; cerca de 0, bajado casi siempre.

```math
\text{RSI}_t = 100 \cdot \frac{G_t}{G_t + L_t}
```

**Wavelet de Haar** (versión simplificada). Para tramos de 2, 4 y 8 sesiones, la *aproximación* es la
media de los rendimientos logarítmicos del tramo (tendencia) y el *detalle* es la mitad de la
diferencia entre su mitad reciente y su mitad anterior (cambio brusco).

Si un día no hay precio, se usa el último **ya conocido**, nunca uno posterior. Antes de julio de
2019 no existía la cotización en Nueva York y esas variables quedan vacías.

### 6. Los modelos

Cada modelo devuelve **tres probabilidades** (sube, estable, baja) que suman 1.

**Regresión logística** (Cox, 1958), en su versión de tres clases. Calcula una puntuación lineal por
clase y la convierte en probabilidad:

```math
P(y=k \mid x) = \frac{\exp(\beta_{k0} + \beta_k^{\top} x)}{\sum_{j=1}^{3} \exp(\beta_{j0} + \beta_j^{\top} x)}
```

Es el modelo sencillo de referencia. Se penalizan los coeficientes grandes para que no se ajuste al
ruido.

**Árbol de decisión.** Hace preguntas encadenadas (por ejemplo, «¿la brecha es mayor que 0,8 %?»)
hasta llegar a una respuesta. Un árbol solo tiende a memorizar; por eso se combinan muchos.

**Random Forest** (Breiman, 2001). Construye 300 árboles **independientes**, cada uno con una muestra
distinta de días y eligiendo en cada pregunta entre unas pocas variables al azar. Se promedian, lo
que reduce la inestabilidad de un solo árbol.

**Gradient boosting** (Friedman, 2001). Construye los árboles **en cadena**: cada uno nuevo (*h*)
corrige los errores de los anteriores (*F*), avanzando con pasos pequeños (*η*):

```math
F_m(x) = F_{m-1}(x) + \eta \, h_m(x)
```

**XGBoost** (Chen y Guestrin, 2016) y **LightGBM** (Ke et al., 2017) son dos implementaciones de esa
idea. Ambas penalizan la complejidad; LightGBM destaca por hacer crecer los árboles hoja por hoja.

| Modelo | Configuración usada |
|---|---|
| Regresión logística | C = 0,003; variables estandarizadas y recortadas a ±5 |
| Random Forest | 300 árboles, profundidad 6, mínimo 20 casos por hoja |
| XGBoost | 200 rondas, profundidad 3, tasa de aprendizaje 0,01 |
| LightGBM | 200 rondas, 4 hojas, mínimo 30 casos por hoja, tasa 0,02 |

Los ajustes principales se eligieron con 2019–2020, con pocas combinaciones por modelo (de 6 a 10),
y quedaron fijos.

**¿Por qué estos cuatro?** XGBoost, Random Forest y LightGBM formaban el ensamble anterior. Se añadió
la regresión logística como modelo lineal, que además se equivoca de forma distinta.

### 7. El ensamble: voto suave

Se promedian las probabilidades de los cuatro modelos y gana la clase con el promedio más alto:

```math
P(k) = \frac{1}{4}\sum_{m=1}^{4} P_m(k), \qquad \hat{y} = \arg\max_{k} P(k)
```

Ejemplo ilustrativo (números inventados solo para explicar el cálculo):

| Modelo | Sube | Estable | Baja |
|---|---|---|---|
| Regresión logística | 0,45 | 0,25 | 0,30 |
| Random Forest | 0,35 | 0,35 | 0,30 |
| XGBoost | 0,38 | 0,22 | 0,40 |
| LightGBM | 0,50 | 0,20 | 0,30 |
| **Promedio** | **0,420** | 0,255 | 0,325 |

El resultado es «Sube», aunque XGBoost prefería «Baja». Se llama voto **suave** porque no cuenta
votos: tiene en cuenta cuánta seguridad muestra cada modelo.

**¿Por qué combinar?** Un ensamble mejora a sus miembros cuando estos aciertan razonablemente y se
equivocan en sitios distintos (Dietterich, 2000). Aquí la correlación entre sus errores va de 0,56 a
0,78 (1 sería fallar igual): son bastante parecidos, así que la ganancia es pequeña. La logística es
la más distinta.

Un antecedente cercano es Yan et al. (2026), que combina árboles como Random Forest, XGBoost y
LightGBM mediante voto, apilado y *blending* en acciones tecnológicas de Estados Unidos. Aquí no se
reproduce su método.

### 8. Cómo se valida

En series de tiempo no se pueden repartir los días al azar: el modelo aprendería del futuro. Se usa
**walk-forward**, una evaluación fuera de muestra con origen móvil (Tashman, 2000): se entrena con el
pasado, se predicen las siguientes 63 sesiones (un trimestre), se avanza y se vuelve a entrenar.

```text
Bloque 1   entrenar ████████████          predecir ▒▒
Bloque 2   entrenar ██████████████        predecir   ▒▒
Bloque 3   entrenar ████████████████      predecir     ▒▒
           ───────────────────── tiempo ─────────────────────▶
```

Además, el tiempo se divide en tres periodos:

| Periodo | Sesiones predichas | Para qué se usa |
|---|---|---|
| Ajuste | 2019 y 2020 | elegir la configuración de cada modelo |
| Validación | enero 2021 a mayo 2025 (998) | comparar 72 candidatos |
| Prueba final | junio 2025 a diciembre 2026 (283) | medir el resultado |

- **72 candidatos:** 4 modelos solos y 4 ensambles sobre cada uno de 7 grupos de variables (56), más
  16 variantes que entrenan solo con las últimas 750 sesiones.
- **Criterio de selección:** la media de accuracy y precision macro.
- **Fuga de información:** las variables se recalcularon cortando los datos en tres fechas y salieron
  idénticas, es decir, no usan el futuro.
- **Incertidumbre:** los intervalos del 95 % se calculan con *bootstrap* por bloques (Künsch, 1989):
  se remuestrean tramos de 10 sesiones seguidas, porque los días cercanos no son independientes.
- **Líneas base:** clase mayoritaria (siempre la más frecuente), persistencia (mañana como hoy) y la
  regla de la brecha.

### 9. Las métricas

**Accuracy:** de todas las predicciones, cuántas fueron correctas.

**Precision de una clase:** de las veces que el modelo dijo esa clase, cuántas acertó.
**Precision macro:** la media de las tres, con el mismo peso para cada una.

**Recall de una clase:** de las veces que esa clase ocurrió, cuántas detectó el modelo.

Se calculan con la matriz de confusión. Esta es la real del modelo en la prueba:

| Real \ Predicho | Sube | Estable | Baja | Total real |
|---|---|---|---|---|
| **Sube** | **73** | 6 | 28 | 107 |
| **Estable** | 37 | **11** | 32 | 80 |
| **Baja** | 35 | 4 | **57** | 96 |
| **Total predicho** | 145 | 21 | 117 | 283 |

- Accuracy = (73 + 11 + 57) / 283 = **49,82 %**
- Precision: Sube 73/145 = 50,3 %; Estable 11/21 = 52,4 %; Baja 57/117 = 48,7 %
- Precision macro = (50,3 + 52,4 + 48,7) / 3 = **50,48 %**
- Recall: Sube 68,2 %; Estable 13,8 %; Baja 59,4 %

## Resultados

Prueba final: 283 sesiones, de junio de 2025 a diciembre de 2026.

| Modelo | Accuracy | Precision macro |
|---|---|---|
| **Ensamble entregado** | **49,82 %** | **50,48 %** |
| LightGBM solo (primero en validación) | 49,12 % | 48,01 % |
| Regresión logística, entrenando solo con lo reciente | 47,35 % | 48,25 % |
| Regla de la brecha, sin entrenamiento | 47,35 % | 50,71 % |
| Diseño del ensamble anterior, reimplementado | 37,46 % | 38,32 % |
| Persistencia | 34,28 % | 34,96 % |
| Clase mayoritaria | 28,27 % | 9,42 % |

Cómo leer estas cifras:

- El intervalo del 95 % del ensamble es de 42,8 a 58,0 en accuracy y de 40,8 a 61,2 en precision
  macro.
- La decisión de entregar el ensamble se tomó **después de ver la prueba**, así que su cifra es algo
  optimista. El procedimiento fijado de antemano elegía LightGBM.
- Su ventaja sobre la regla de la brecha **no es concluyente**.
- **No se supera** el resultado anterior de 60,00 % / 55,56 %, medido en 15 jornadas.

![Accuracy y precision macro en la prueba, con intervalos del 95 %](results/fig_prueba_final.png)

<img src="results/fig_matriz_confusion.png" alt="Matriz de confusión del ensamble en la prueba" width="420">

**Selección entre los 72 candidatos**, hecha solo con el periodo de validación:

![Los diez mejores candidatos en validación y las líneas base](results/fig_ranking_validacion.png)

![Precio de cierre de IFS en la BVL, con los periodos de validación y prueba](results/fig_precio_ifs.png)

## Qué aportó cada componente

Accuracy del ensamble en validación al ir añadiendo información:

| Información usada | Accuracy |
|---|---|
| A. Indicadores técnicos de IFS en Lima | 36,1 % |
| B. A + otras empresas de la BVL | 37,5 % |
| C. B + mercados internacionales | 37,7 % |
| D. C + macroeconomía del BCRP | 35,0 % |
| E. D + IFS en Nueva York | 44,4 % |
| **F. A + IFS en Nueva York (el entregado)** | **45,8 %** |
| G. Como E, pero con Nueva York del día anterior | 39,3 % |

| Componente | Qué problema resuelve | Cuánto aportó |
|---|---|---|
| IFS en Nueva York | el precio de Lima puede estar atrasado | +9,7 puntos en validación (de A a F). Es lo más importante |
| Indicadores técnicos | describen tendencia, movimiento y liquidez | solos llegan a 36,1 % frente a 27,3 % de la clase mayoritaria |
| Otras empresas, mercados y macro | dar contexto | poco o nada; no se usan en el modelo final |
| Voto de cuatro modelos | no depender de uno solo | frente a LightGBM: −0,4 puntos en validación y +0,7 en prueba (no concluyente) |
| Pesos aprendidos y apilado | combinar mejor | sin ventaja clara sobre el voto simple |
| *Walk-forward* | evitar usar el futuro | no sube la accuracy: hace creíble la cifra |

Otra forma de medirlo es desordenar cada grupo de variables y ver cuánta accuracy se pierde:

![Accuracy perdida al desordenar cada grupo de variables](results/fig_importancia_grupos.png)

Esto muestra asociación predictiva, **no causalidad**.

## Limitaciones

- **Acertar la clase no equivale a ganar dinero.** El precio de Lima puede estar atrasado y no ser
  operable, y no se incluyen costos.
- La predicción supone conocer el cierre de Nueva York del día *t*.
- El modelo casi no reconoce los días estables (recall de 13,8 %).
- La prueba final ya se miró: no sirve para evaluar de forma independiente cambios futuros.
- Las probabilidades no están calibradas.
- No se conoce la hora de la última operación en Lima.

## Preguntas frecuentes

<details>
<summary><b>¿Por qué «solo» 50 %?</b></summary>

Son tres clases: elegir al azar acertaría alrededor del 33 %, y repetir la clase más frecuente da
28,27 % en la prueba. Anticipar precios es difícil (Fama, 1970).

</details>

<details>
<summary><b>¿Por qué no se supera el 60 % del trabajo anterior?</b></summary>

Aquel se midió en 15 jornadas. Con nuestras mismas predicciones, la accuracy de los tramos de 15
sesiones va de 13,3 % a 86,7 %, y el 37,9 % de los tramos llega a 60 % o más. Con tan pocos días, la
cifra depende mucho de qué días tocan. Además, no se dispuso de su código ni de su dataset.

</details>

<details>
<summary><b>¿Cómo saben que el modelo no vio el futuro?</b></summary>

Se entrena solo con resultados ya conocidos (<i>walk-forward</i>), las variables del BCRP se rezagan
una sesión y las 41 variables se recalcularon cortando los datos en tres fechas sin cambiar.

</details>

<details>
<summary><b>Si LightGBM ganó en validación, ¿por qué se entrega el ensamble?</b></summary>

Fue una decisión posterior a la prueba, y se declara. En accuracy la diferencia es de 2 aciertos en
283 sesiones, y no es concluyente. Cuál de los ensambles usar sí se decidió solo con validación.

</details>

<details>
<summary><b>Si una regla de una línea llega casi igual, ¿para qué el modelo?</b></summary>

En estas pruebas la ventaja del modelo no está demostrada: 49,82 % frente a 47,35 % en accuracy, y
50,48 % frente a 50,71 % en precision macro. Es un resultado importante: la señal principal está en
la brecha con Nueva York.

</details>

<details>
<summary><b>¿Por qué casi nunca predice «estable»?</b></summary>

El modelo rara vez da a «estable» la probabilidad más alta. Una explicación posible, no comprobada,
es que las variables distinguen mejor una dirección que la ausencia de movimiento.

</details>

<details>
<summary><b>¿Por qué no se usó Deep Learning o un sistema multiagente?</b></summary>

No se implementaron todavía. El siguiente paso recomendado es sumar información nueva (noticias,
hechos de importancia, resultados trimestrales), porque las variables de mercado ya probadas aportan
poco, y comparar cualquier propuesta contra el ensamble y la regla de la brecha.

</details>

## Dónde ver cada cosa

| Qué | Archivo |
|---|---|
| Notebook ejecutado, con tablas y gráficos | [IFS_prediccion_colab.ipynb](notebooks/IFS_prediccion_colab.ipynb) |
| Informe de resultados | [informe_fase1.md](reports/informe_fase1.md) |
| Auditoría de los datos | [calidad_de_datos.md](reports/calidad_de_datos.md) |
| Todo lo que se probó, también lo que no mejoró | [registro_experimentos.md](reports/registro_experimentos.md) |
| Predicciones y probabilidades | [predicciones.csv](results/predicciones.csv) |
| Ranking de los 72 candidatos | [ranking_validacion.csv](results/ranking_validacion.csv) |

## Ejecutar en Google Colab

1. Pulsa **Abrir en Colab**.
2. **Entorno de ejecución → Ejecutar todas**.

El notebook descarga los datos de este repositorio. No necesita GPU ni instalar paquetes. Duración
estimada en Colab gratuito: de 10 a 20 minutos (todavía no se ha medido en Colab).

## Reproducir en local

```powershell
py -3.11 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements-datos.txt
.venv\Scripts\python.exe -I src\data\descargar.py      # solo descarga lo que falte
.venv\Scripts\python.exe -I src\data\preparar.py       # crea el zip para Colab
.venv\Scripts\python.exe -I src\notebook\construir.py  # genera el notebook, sin ejecutarlo
```

**Cuidado:** `construir.py` sustituye el notebook ejecutado por uno sin resultados (con
`--ejecutar` lo vuelve a ejecutar).

Las cifras de referencia se obtuvieron con las versiones de [requirements.txt](requirements.txt)
(las de Colab, Python 3.13). Con otras versiones cambian ligeramente, y `modelo_final.joblib` solo
se carga con esas.

Para ampliar los datos: cambia `fecha_corte` en `configs/fuentes.json`, descarga con `--forzar` y
vuelve a preparar. `--forzar` reemplaza `data/raw`.

## Datos y fuentes

Fuentes: [Bolsa de Valores de Lima](https://www.bvl.com.pe/),
[Yahoo Finance](https://finance.yahoo.com/) y
[BCRPData](https://estadisticas.bcrp.gob.pe/estadisticas/series/). La URL, la fecha de descarga y la
huella SHA-256 de cada serie están en [manifiesto.json](data/raw/manifiesto.json).

Los datos se incluyen **solo para reproducir este trabajo académico** y pertenecen a sus fuentes. No
se verificaron las condiciones de uso de la BVL, y las de Yahoo limitan la redistribución. Si eres
titular de algún dato y quieres que se retire, abre un *issue*.

## Estructura

| Carpeta | Contenido |
|---|---|
| `configs/` | empresas, series y fecha de corte |
| `data/raw/` | respuestas originales y `manifiesto.json` |
| `data/processed/`, `data/colab/` | tablas planas y paquete para Colab |
| `src/data/` | descarga y preparación |
| `src/notebook/` | fuente del notebook (se edita aquí, no el `.ipynb`) y generador |
| `notebooks/` | notebook ejecutado |
| `results/` | rankings, predicciones, gráficos y `modelo_final.joblib` |
| `reports/` | informe, auditoría y registro de experimentos |

## Lo que todavía no está implementado

Estado del arte ampliado y antecedentes, sistema multiagente, noticias y hechos de importancia,
estados financieros, regímenes de mercado, ARIMA/GARCH, Deep Learning, modelos fundacionales,
grafos, SHAP, Optuna, dashboard y prueba prospectiva.

## Referencias

- Breiman, L. (2001). Random forests. *Machine Learning, 45*(1), 5–32.
  <https://doi.org/10.1023/A:1010933404324>
- Chen, T., y Guestrin, C. (2016). XGBoost: A scalable tree boosting system. En *Proceedings of the
  22nd ACM SIGKDD International Conference on Knowledge Discovery and Data Mining* (pp. 785–794).
  <https://doi.org/10.1145/2939672.2939785>
- Cox, D. R. (1958). The regression analysis of binary sequences. *Journal of the Royal Statistical
  Society: Series B, 20*(2), 215–232. <https://doi.org/10.1111/j.2517-6161.1958.tb00292.x>
- Dietterich, T. G. (2000). Ensemble methods in machine learning. En *Multiple Classifier Systems*
  (pp. 1–15). Springer. <https://doi.org/10.1007/3-540-45014-9_1>
- Fama, E. F. (1970). Efficient capital markets: A review of theory and empirical work. *The Journal
  of Finance, 25*(2), 383–417. <https://doi.org/10.2307/2325486>
- Friedman, J. H. (2001). Greedy function approximation: A gradient boosting machine. *The Annals of
  Statistics, 29*(5), 1189–1232. <https://doi.org/10.1214/aos/1013203451>
- Hasbrouck, J. (1995). One security, many markets: Determining the contributions to price discovery.
  *The Journal of Finance, 50*(4), 1175–1199. <https://doi.org/10.1111/j.1540-6261.1995.tb04054.x>
- Ke, G., Meng, Q., Finley, T., Wang, T., Chen, W., Ma, W., Ye, Q., y Liu, T.-Y. (2017). LightGBM: A
  highly efficient gradient boosting decision tree. *Advances in Neural Information Processing
  Systems, 30*.
  <https://proceedings.neurips.cc/paper/2017/hash/6449f44a102fde848669bdd9eb6b76fa-Abstract.html>
- Künsch, H. R. (1989). The jackknife and the bootstrap for general stationary observations. *The
  Annals of Statistics, 17*(3), 1217–1241. <https://doi.org/10.1214/aos/1176347265>
- Tashman, L. J. (2000). Out-of-sample tests of forecasting accuracy: An analysis and review.
  *International Journal of Forecasting, 16*(4), 437–450.
  <https://doi.org/10.1016/S0169-2070(00)00065-0>
- Wilder, J. W. (1978). *New concepts in technical trading systems*. Trend Research.
- Yan, K., Yue, Z., Wu, C. C., He, Q., Zhou, J., Hao, Z., y Li, Y. (2026). Flexible target prediction
  for quantitative trading in the American stock market: A hybrid framework integrating ensemble
  models, fusion models and transfer learning. *Entropy, 28*(1), 84.
  <https://doi.org/10.3390/e28010084>

---

Proyecto de investigación. No es una recomendación de inversión.
