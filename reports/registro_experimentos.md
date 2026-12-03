# Registro de experimentos y decisiones

Fecha de todos los registros: 2 de diciembre de 2026. Cifras en accuracy / precision macro (%).

## Rondas sobre validación (998 sesiones)

| Ronda | Cambio | Candidatos | Primero | Cifras | Conclusión |
|---|---|---|---|---|---|
| 1 | Diseño inicial | 60 | LightGBM · F | 46,29 / 44,27 | — |
| 2 | Ventana móvil de 750 para todos los modelos y 3 variables intradía de NYSE | 72 | LightGBM · E · móvil 750 | 45,69 / 44,18 | Las variables intradía **no mejoran** |
| 3 | Se retiran las variables intradía | 72 | LightGBM · F | 46,29 / 44,27 | Diseño congelado |

Las rondas 1 a 3 se corrieron con Python 3.11, scikit-learn 1.9.1 y XGBoost 3.2.0. Con las
versiones de Colab (referencia), la ronda 3 da 46,19 / 44,04 para LightGBM · F. El mejor ensamble
según validación cambia de "Ponderado 4" a "Voto 4" entre ambos entornos: las diferencias entre
ellos son muy pequeñas.

Código y resultados de las rondas 1 y 2: [results/experimentos](../results/experimentos/).

## Mirada a la prueba final (283 sesiones)

| Orden | Qué pasó |
|---|---|
| 1 | Diseño congelado. Las celdas de la prueba se ensayaron antes con un periodo ficticio tomado de validación. |
| 2 | Primera evaluación. LightGBM · F: 49,12 / 48,01. Voto 4 · F: 49,82 / 50,48. |
| 3 | Se añadió el diagnóstico de tramos de 15 jornadas y texto. Predicciones idénticas. |
| 4 | **Decisión posterior a la prueba**, a pedido del equipo: entregar Voto 4 · F en lugar de LightGBM · F. |

Consecuencia: cualquier cambio posterior que se compare en estas 283 sesiones debe tratarse como
validación, no como prueba.

## Decisiones

- Fuente de IFS en Lima: BVL, no Yahoo (ver `calidad_de_datos.md`).
- Comienzo de la serie: 2012, lo que entrega la API de la BVL.
- Los umbrales de las clases se mantienen sin cambios.
- Se añadió como rival la regla de la brecha NYSE, sin entrenamiento y con los mismos umbrales.
- La idea de usar la brecha con Nueva York surgió al auditar los datos, antes de entrenar modelos.

## Lo que no mejoró

- Empresas de la BVL, mercados internacionales y macro sin NYSE: máximo 40,1 de accuracy.
- Variables intradía de NYSE.
- Apilado y pesos aprendidos frente al voto simple: sin ventaja clara.
- Diseño del ensamble anterior: 38,48 / 40,73 en validación y 37,46 / 38,32 en la prueba.

## Ronda 4 (3 de diciembre de 2026): intentos de mejora, solo en validación

24 variantes nuevas frente al ensamble entregado, sin evaluar la prueba final. Código:
[ronda4_validacion.py](../experiments/ronda4_validacion.py); tabla completa:
[ronda4_ranking_validacion.csv](../experiments/ronda4_ranking_validacion.csv).

| Variante | Accuracy | Precision macro |
|---|---|---|
| Ensamble entregado (referencia) | 45,79 | 43,05 |
| LightGBM con variables nuevas de la brecha y mercados externos del día | 46,69 | 43,62 |
| Ensamble con esas mismas variables | 46,29 | 43,09 |
| Ensamble mezclado al 15 % con la regla de la brecha | 43,69 | 46,58 |

- La mayor ganancia en accuracy es de 0,9 puntos (IC 95 % de −1,3 a +2,8): **no concluyente**.
- Mezclar con la regla de la brecha sube la precision y baja la accuracy.
- No mejoraron: ExtraTrees, HistGradientBoosting, SVM, KNN, MLP, LDA, ponderar las clases ni las
  ventanas de 500, 1 000 o 1 500 sesiones.

**Decisión:** el modelo entregado no cambia.
