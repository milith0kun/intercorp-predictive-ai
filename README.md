# Predicción de la tendencia bursátil de Intercorp (IFS) en la BVL

Con lo que se sabe al cierre de hoy, ¿la acción de Intercorp Financial Services **sube**, se
mantiene **estable** o **baja** en la próxima sesión de la Bolsa de Valores de Lima?

Proyecto académico del curso Análisis de Datos Empresariales, con datos reales hasta el 1 de
diciembre de 2026.

[![Abrir en Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/milith0kun/intercorp-predictive-ai/blob/main/notebooks/IFS_prediccion_colab.ipynb)

**Página en vivo: <https://ifs-en-vivo.72.60.114.137.nip.io>**

## Contenido

| Para | Ir a |
|---|---|
| Mostrar la página | [La página en vivo](#la-página-en-vivo) |
| Entenderlo en un minuto | [El proyecto en un minuto](#el-proyecto-en-un-minuto) |
| Explicar el fundamento | [Marco teórico](#marco-teórico) |
| Mostrar las cifras | [Resultados](#resultados) · [Qué aportó cada componente](#qué-aportó-cada-componente) |
| Responder preguntas | [Limitaciones](#limitaciones) · [Preguntas frecuentes](#preguntas-frecuentes) |
| Ejecutar o revisar archivos | [Ejecutar en Google Colab](#ejecutar-en-google-colab) · [Dónde ver cada cosa](#dónde-ver-cada-cosa) |
| Citar | [Referencias](#referencias) |

## La página en vivo

<https://ifs-en-vivo.72.60.114.137.nip.io>

![Predicción del día](docs/img/app_hoy.png)

Se lee de arriba abajo; el menú salta a cada parte.

| N.º | Sección | Qué responde |
|---|---|---|
| 1 | Predicción del modelo | para qué día es, qué dice y cuánto se inclina por cada opción |
| 2 | No entiendo de bolsa | qué significa la señal, qué no significa y qué revisar antes de invertir |
| 3 | US$ 1000 | qué habría pasado siguiendo al modelo, con y sin costos |
| 4 | ¿Qué tan bueno es? | aciertos frente a otras formas de predecir |
| 5 | ¿Cuándo le fue mejor? | mes a mes y día por día |
| 6 | En el mercado | precio de la acción con cada acierto y fallo |
| 7 | ¿Dónde falla? | por clase y en los días de mayor movimiento |
| 8 | En vivo | predicciones guardadas y lo que pasó después |

**Cómo mostrarla en dos minutos**

1. Sección 1: «Esto dice el modelo para el próximo día de bolsa».
2. Sección 4: «Acierta cerca de 50 de cada 100; al azar serían unos 33».
3. Sección 7: «Lo que peor reconoce son los días estables».
4. Sección 3: «Acertar no es lo mismo que ganar dinero».
5. Sección 8: «Desde ahora se comprueba cada día con el mercado real».

Las secciones 2 a 7 se basan en la prueba histórica de 283 sesiones. Solo la 8 contiene predicciones
guardadas en vivo, y la 1 muestra la más reciente. Las capturas son del 3 de diciembre de 2026.

### Simulación con US$ 1000

![Simulación de inversión](docs/img/app_dinero.png)

Comprando en la apertura cuando el modelo dice «Sube» y vendiendo al cierre del mismo día (junio de
2025 a diciembre de 2026), US$ 1000 terminan en **934** sin costos, **523** con 0,2 % por operación y
**218** con 0,5 %. Comprar al inicio y esperar termina en **1417**. Los costos son escenarios de
ejemplo; no se incluyen dividendos, impuestos ni liquidez.

Cómo está construida y cómo desplegarla: [web/README.md](web/README.md).

## ¿Es un problema de series temporales?

Sí: son precios ordenados por fecha y se predice lo que viene después. Se resuelve como
**clasificación supervisada**: el historial se convierte en variables (rezagos, medias móviles,
volatilidad) y se valida con *walk-forward*, sin mezclar fechas. No se probaron modelos clásicos de
series temporales como ARIMA.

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

El modelo usado es un **ensamble por voto suave** de cuatro clasificadores supervisados (regresión
logística, Random Forest, XGBoost y LightGBM) que predice si la acción de Intercorp Financial Services
(IFS) en la Bolsa de Valores de Lima **subirá** (más de +0,55 %), quedará **estable** o **bajará**
(menos de −0,50 %) en la sesión siguiente. Recibe 41 variables calculadas solo con información
disponible el día de la predicción (rendimientos, medias móviles exponenciales, wavelet de Haar, RSI,
volatilidad, liquidez, calendario y la diferencia de precio de IFS entre Nueva York y Lima); cada
clasificador estima la probabilidad de las tres clases, se promedian las cuatro estimaciones y se elige
la clase más alta. La regresión logística capta relaciones lineales (Cox, 1958), Random Forest promedia
árboles independientes (Breiman, 2001), XGBoost y LightGBM encadenan árboles que corrigen errores
anteriores (Chen y Guestrin, 2016; Ke et al., 2017), y combinar los cuatro reduce la dependencia de uno
solo (Dietterich, 2000). La diferencia principal con el diseño anterior, un ensamble de XGBoost, Random
Forest y LightGBM con 196 registros de cuatro empresas y evaluado en 15 sesiones, es que ahora se
incorpora la cotización de IFS en Nueva York, que aporta información de precio antes de que Lima la
refleje (Hasbrouck, 1995), se añade la regresión logística y se evalúa en 283 sesiones. La validación
es *walk-forward*: el modelo se reentrena cada 63 sesiones solo con resultados ya conocidos y predice
las siguientes. En la prueba de junio de 2025 a diciembre de 2026 obtuvo **49,82 % de *accuracy* y
50,48 % de *precision macro***, frente a 37,46 % y 38,32 % del diseño anterior reimplementado y 34,28 %
y 34,96 % de repetir el resultado del día previo. Queda validado que supera a ambos en esa prueba
histórica; **no** queda validado que supere a la regla simple de comparar Nueva York con Lima (47,35 % y
50,71 %), que alcance el 60,00 % reportado antes ni que genere ganancias. El ensamble se eligió como
entrega después de ver la prueba, por lo que su cifra es algo optimista.

Explicación detallada, con fórmulas y ejemplos: [marco_teorico_detallado.md](docs/marco_teorico_detallado.md).

Investigaciones relacionadas, con resumen y enlace: [investigaciones.md](docs/investigaciones.md).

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
  operable. La [simulación](#simulación-con-us-1000) de apertura a cierre termina en pérdida.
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
grafos, SHAP y Optuna. La prueba en vivo ya empezó, pero aún no tiene sesiones suficientes para sacar
conclusiones.

## Referencias

Diez investigaciones de 2026 relacionadas: [investigaciones.md](docs/investigaciones.md).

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
