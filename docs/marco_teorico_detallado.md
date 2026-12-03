# Marco teórico: explicación detallada

## 1. El problema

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

## 2. Por qué es difícil

- **Mercado eficiente.** La hipótesis del mercado eficiente (Fama, 1970) sostiene que los precios ya
  reflejan la información disponible. Si es así, lo que ya se sabe no debería anticipar el siguiente
  movimiento, y cualquier ventaja hay que demostrarla con datos que el modelo no haya visto.
- **Poca negociación.** El 7,6 % de las sesiones de IFS en Lima no tiene precio de cierre.
- **El comportamiento cambia.** Hasta 2019 «estable» era la clase más frecuente; desde 2020 las tres
  están más equilibradas.
- **Pocos datos.** Hay 3 213 días con etiqueta, poco para modelos muy complejos.

![Reparto de las tres clases por año](../results/fig_clases_por_anio.png)

## 3. La idea central: Lima y Nueva York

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

## 4. Los datos

| Fuente | Qué se descargó | Series | Filas |
|---|---|---|---|
| Bolsa de Valores de Lima | precios y volúmenes de 27 empresas | 27 | 99 553 |
| Yahoo Finance | IFS y BAP en NYSE, índices, ETF, tasas, cobre y oro | 11 | 39 357 |
| BCRPData | tipo de cambio, riesgo país y tasas | 7 | 25 315 |

Periodo: del 2 de enero de 2012 al 1 de diciembre de 2026 (3 743 sesiones). Reparto de las clases:
estable 40,1 %, sube 30,6 %, baja 29,3 %.

El modelo entregado usa **solo IFS en Lima y en Nueva York**. Lo demás se probó y, teniendo Nueva
York, no mejoró el resultado.

Antes de modelar se auditó todo ([informe de calidad](../reports/calidad_de_datos.md)):

- Yahoo no es fiable para IFS en Lima: 302 de 3 399 cierres difieren de la BVL. Por eso se usa la BVL.
- No se rellenan precios inventados ni se interpola.
- Un dato corrupto del BCRP se descartó y quedó registrado.

## 5. Las variables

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

## 6. Los modelos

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

## 7. El ensamble: voto suave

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

## 8. Cómo se valida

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

## 9. Las métricas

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
