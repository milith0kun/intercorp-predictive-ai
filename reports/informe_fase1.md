# Predicción de la tendencia de IFS en la BVL: fase 1

**Datos hasta el 1 de diciembre de 2026.** Notebook:
[IFS_prediccion_colab.ipynb](../notebooks/IFS_prediccion_colab.ipynb).

## Resultado

Clasificación de la sesión siguiente en sube (> +0,55 %), estable o baja (< −0,50 %).
Prueba final: 283 sesiones, del 2 de junio de 2025 al 1 de diciembre de 2026.

| Modelo | Accuracy | IC 95 % | Precision macro | IC 95 % |
|---|---|---|---|---|
| **Entregado: ensamble por voto** (logística, Random Forest, XGBoost, LightGBM) | **49,82 %** | 42,8 – 58,0 | **50,48 %** | 40,8 – 61,2 |
| LightGBM solo (primero en validación) | 49,12 % | 42,4 – 56,9 | 48,01 % | 39,7 – 57,1 |
| Regresión logística, ventana móvil (mejor modelo tradicional) | 47,35 % | 41,7 – 54,4 | 48,25 % | 30,5 – 65,9 |
| Regla brecha NYSE, sin entrenamiento | 47,35 % | 42,4 – 53,0 | 50,71 % | 45,6 – 56,7 |
| Diseño del ensamble anterior, reimplementado | 37,46 % | 31,1 – 42,8 | 38,32 % | 32,0 – 43,2 |
| Persistencia | 34,28 % | 28,6 – 39,2 | 34,96 % | 29,1 – 39,5 |
| Clase mayoritaria | 28,27 % | 21,6 – 34,6 | 9,42 % | 7,2 – 11,5 |

El ensamble y los dos modelos individuales usan indicadores técnicos de IFS más su cotización en
Nueva York.

**Cómo se eligió el modelo entregado.** El procedimiento fijado de antemano era entregar el primero
de validación (LightGBM). Después de ver la prueba se decidió entregar el mejor ensamble, que había
quedado segundo de 72 candidatos en validación. Por eso el 49,82 % / 50,48 % es algo optimista; la
cifra del procedimiento original es 49,12 % / 48,01 %. En accuracy la diferencia entre ambos es de
2 aciertos en 283 y no es concluyente.

**Frente a la meta.** No se supera el 60,00 % / 55,56 % anterior.

## Qué se aprendió

### 1. La señal está en la cotización de Nueva York

Accuracy en validación (998 sesiones) según la información usada, entrenando con todo el pasado:

| Información | Reg. logística | LightGBM | Ensamble |
|---|---|---|---|
| A. Técnica de IFS | 34,3 | 35,9 | 36,1 |
| B. A + empresas de la BVL | 34,8 | 38,7 | 37,5 |
| C. B + mercados internacionales | 35,2 | 38,8 | 37,7 |
| D. C + macro del BCRP | 33,0 | 36,4 | 35,0 |
| E. D + IFS en NYSE | 42,3 | 45,3 | 44,4 |
| F. A + IFS en NYSE | 43,2 | 46,2 | 45,8 |
| G. Como E, con NYSE de la sesión anterior | 37,5 | 38,9 | 39,3 |

Sin Nueva York, añadir las empresas de la BVL suma entre 0,5 y 2,8 puntos, y los mercados
internacionales y la macro no suman. Con Nueva York, prescindir de todo lo demás (F) iguala o mejora
a incluirlo (E). Al desordenar cada grupo de variables
del ensamble, la accuracy cae 8,6 puntos con NYSE, 1,1 con precio e indicadores, 0,5 con liquidez y
0,2 con calendario. Es asociación predictiva, no causalidad.

### 2. La complejidad no ha demostrado ventaja

Una regla de una línea (comparar Nueva York con Lima) queda al nivel del ensamble: +2,5 puntos de
accuracy para el ensamble, con intervalo de −4,9 a +9,5, y una precision macro casi igual.

### 3. Quince jornadas no bastan para medir

Con las predicciones del ensamble, la accuracy de cada tramo de 15 sesiones seguidas va de 13,3 %
a 86,7 %, y el 37,9 % de los tramos llega a 60 % o más. El resultado anterior (60 % en 15 jornadas)
no se puede distinguir del azar de muestreo.

La reimplementación del diseño anterior no es exacta: no se dispuso de su código ni de su dataset.

### 4. IFS cambió de comportamiento

Hasta 2019, entre el 18 % y el 29 % de las sesiones terminaba exactamente sin variación; desde 2020,
entre el 3 % y el 6 %. El reparto de clases pasó de estar dominado por "estable" a ser mucho más
equilibrado. El cambio coincide con el inicio de la cotización en Nueva York (julio de 2019) y con
la volatilidad de la pandemia (2020); no se separó el efecto de cada cosa.

### 5. Dónde falla

| Clase (prueba, ensamble) | Precision | Recall |
|---|---|---|
| Sube | 50,3 % | 68,2 % |
| Estable | 52,4 % | 13,8 % |
| Baja | 48,7 % | 59,4 % |

El ensamble casi no predice "estable".

## Cómo se midió

- Ajuste de hiperparámetros: 2019–2020. Elección de variables y modelos: 2021 a mayo de 2025.
- *Walk-forward* con reentrenamiento cada 63 sesiones y solo resultados ya conocidos.
- 72 candidatos. Criterio: media de accuracy y precision macro.
- Intervalos: bootstrap por bloques de 10 sesiones.
- Prueba de fuga: las variables no cambian al recortar los datos en tres fechas distintas.
- Una sesión sin precio de cierre queda sin etiqueta; no se cuenta como "estable".
- Sensibilidad: si el rendimiento se calcula contra el cierre de referencia de la BVL, cambian 8
  etiquetas de la prueba y la accuracy del ensamble baja a 48,06 %.

## Limitaciones

- **Acertar la clase no equivale a ganar dinero.** El precio de Lima puede estar rezagado respecto
  de Nueva York y no ser operable. En validación el ensamble acierta más en días de poca liquidez
  (48,3 % frente a 43,2 %), pero en la prueba no se ve ese patrón (51,1 % frente a 49,5 %). No se
  conoce la hora de la última operación. No se incluyen costos.
- La predicción supone conocer el cierre de Nueva York del día *t*.
- La prueba final ya se miró: no sirve como evaluación independiente de cambios futuros.
- Las empresas relacionadas se eligieron entre las que cotizan hoy (sesgo de supervivencia).
- Las probabilidades no están calibradas.
- No se verificaron las condiciones de uso de la API de la BVL.

## Pendiente respecto del encargo

Estado del arte y antecedentes, sistema multiagente, noticias y hechos de importancia, estados
financieros, regímenes de mercado, ARIMA/GARCH, Deep Learning, modelos fundacionales, grafos,
SHAP, Optuna, dashboard y prueba prospectiva. Nada de esto está implementado.

## Siguientes pasos recomendados

1. **Registrar predicciones antes de cada sesión.** Es la única evaluación limpia que queda.
2. **Conseguir la hora de las operaciones de IFS en la BVL**, para saber cuánto del acierto es
   precio rezagado.
3. **Añadir información nueva con fecha y hora** (hechos de importancia, noticias, resultados
   trimestrales). Las variables de precio y mercado ya probadas aportan poco.
4. **Multiagente después del paso 3**, comparado contra el ensamble y la regla de la brecha.
