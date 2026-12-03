# Predicción de la tendencia bursátil de Intercorp (IFS) en la BVL

Con lo que se sabe al cierre de hoy, ¿la acción de Intercorp Financial Services **sube**, se
mantiene **estable** o **baja** en la próxima sesión de la Bolsa de Valores de Lima?

Proyecto académico del curso Análisis de Datos Empresariales, con datos reales hasta el 1 de
diciembre de 2026.

[![Abrir en Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/milith0kun/intercorp-predictive-ai/blob/main/notebooks/IFS_prediccion_colab.ipynb)

## Dónde ver cada cosa

| Qué | Archivo |
|---|---|
| Notebook ejecutado, con tablas y gráficos | [IFS_prediccion_colab.ipynb](notebooks/IFS_prediccion_colab.ipynb) |
| Informe de resultados | [informe_fase1.md](reports/informe_fase1.md) |
| Auditoría de los datos | [calidad_de_datos.md](reports/calidad_de_datos.md) |
| Todo lo que se probó, también lo que no mejoró | [registro_experimentos.md](reports/registro_experimentos.md) |
| Predicciones y probabilidades | [predicciones.csv](results/predicciones.csv) |
| Ranking de los 72 candidatos | [ranking_validacion.csv](results/ranking_validacion.csv) |

## El modelo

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

| Clase | Rendimiento de la sesión siguiente |
|---|---|
| Sube | mayor que +0,55 % |
| Estable | entre −0,50 % y +0,55 % |
| Baja | menor que −0,50 % |

## Resultado

Prueba final: 283 sesiones, de junio de 2025 a diciembre de 2026.

| Modelo | Accuracy | Precision macro |
|---|---|---|
| **Ensamble entregado** | **49,82 %** | **50,48 %** |
| LightGBM solo (primero en validación) | 49,12 % | 48,01 % |
| Regla de una línea: comparar Nueva York con Lima | 47,35 % | 50,71 % |
| Diseño del ensamble anterior, reimplementado | 37,46 % | 38,32 % |
| Persistencia (mañana ocurre lo mismo que hoy) | 34,28 % | 34,96 % |
| Clase mayoritaria | 28,27 % | 9,42 % |

Cómo leer estas cifras:

- El intervalo del 95 % del ensamble es de 42,8 a 58,0 en accuracy y de 40,8 a 61,2 en precision
  macro.
- La decisión de entregar el ensamble se tomó **después de ver la prueba**, así que su cifra es algo
  optimista. El procedimiento fijado de antemano elegía LightGBM.
- Su ventaja sobre la regla simple **no es concluyente**.
- **No se supera** el resultado anterior de 60,00 % / 55,56 %, que se midió en 15 jornadas. Con este
  ensamble, la accuracy de un tramo de 15 jornadas va de 13,3 % a 86,7 %.
- Acertar la clase no equivale a ganar dinero: el precio de Lima puede estar rezagado y no se
  incluyen costos.

![Accuracy y precision macro en la prueba, con intervalos del 95 %](results/fig_prueba_final.png)

<img src="results/fig_matriz_confusion.png" alt="Matriz de confusión del ensamble en la prueba" width="420">

El ensamble reconoce bien las subidas y las bajadas, pero casi nunca predice «estable».

## Lo que se aprendió

**La señal está en Nueva York.** Al desordenar su información, el ensamble pierde 8,6 puntos de
accuracy; con el resto de grupos de variables pierde 1,1 o menos.

![Accuracy perdida al desordenar cada grupo de variables](results/fig_importancia_grupos.png)

**Selección entre 72 candidatos**, hecha solo con el periodo de validación (2021 a mayo de 2025):

![Los diez mejores candidatos en validación y las líneas base](results/fig_ranking_validacion.png)

**La acción cambió de comportamiento.** Hasta 2019 «estable» era la clase más frecuente; desde 2020
las tres están más equilibradas.

![Precio de cierre de IFS en la BVL](results/fig_precio_ifs.png)

![Reparto de las tres clases por año](results/fig_clases_por_anio.png)

## Cómo se midió

- Ajuste de hiperparámetros con 2019–2020 y elección de variables y modelos con 2021 a mayo de 2025.
- *Walk-forward*: reentrenamiento cada 63 sesiones, solo con resultados ya conocidos.
- Prueba automática de fuga de información.
- Intervalos por bootstrap de bloques de 10 sesiones.

## Ejecutarlo en Google Colab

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

| Fuente | Qué se usa |
|---|---|
| [Bolsa de Valores de Lima](https://www.bvl.com.pe/) | 27 empresas, desde 2012 |
| [Yahoo Finance](https://finance.yahoo.com/) | IFS y BAP en NYSE, índices, ETF, tasas y materias primas |
| [BCRPData](https://estadisticas.bcrp.gob.pe/estadisticas/series/) | tipo de cambio, riesgo país y tasas |

La URL, la fecha de descarga y la huella SHA-256 de cada serie están en
[manifiesto.json](data/raw/manifiesto.json).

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

Estado del arte y antecedentes, sistema multiagente, noticias y hechos de importancia, estados
financieros, regímenes de mercado, ARIMA/GARCH, Deep Learning, modelos fundacionales, grafos, SHAP,
Optuna, dashboard y prueba prospectiva.

---

Proyecto de investigación. No es una recomendación de inversión.
