# Red neuronal multicapa aplicada a IFS

**No forma parte del modelo entregado.** Se probó en validación y no demostró ventaja
([registro de experimentos](../reports/registro_experimentos.md)).

## 1. El problema

Con los datos conocidos de una sesión, anticipar la siguiente: **Sube** (más de +0,55 %), **Baja**
(menos de −0,50 %) o **Estable**.

## 2. Arquitectura

![Red multicapa 41-16-3 con un ejemplo](img/red_multicapa.png)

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
| Entradas | 41 |
| Capas ocultas | 1, de 16 neuronas |
| Activación | ReLU en la oculta, softmax en la salida |
| Parámetros | 723 |
| Función de error | entropía cruzada con penalización L2 (alpha = 3) |
| Optimizador | Adam, hasta 2000 iteraciones |
| Entrenamiento | walk-forward: se reentrena cada 63 sesiones solo con el pasado |

## 3. Cómo aprende

1. Predice: `h = ReLU(W1·z + b1)` y `p = softmax(W2·h + b2)`.
2. Mide el error: `L = −Σ y·log(p) + penalización de pesos grandes`.
3. Reparte el error hacia atrás (retropropagación).
4. Corrige los pesos y repite.

## 4. Ejemplo calculado: sesión del 2025-05-29

La red se entrenó con 2829 sesiones anteriores.

### 4.1 Las 41 entradas

«Escalado» es el valor que entra a la red: (valor − media) / desviación.

| N.º | Variable | Qué es | Valor | Escalado |
|---|---|---|---|---|
| 1 | `ret_1_rez0` | rendimiento del día | -0,0209 | -1,0666 |
| 2 | `ret_1_rez1` | rendimiento de hace 1 sesión | -0,0132 | -0,6798 |
| 3 | `ret_1_rez2` | rendimiento de hace 2 sesiones | -0,0087 | -0,4496 |
| 4 | `ret_1_rez3` | rendimiento de hace 3 sesiones | 0,0000 | -0,0076 |
| 5 | `ret_1_rez4` | rendimiento de hace 4 sesiones | 0,0164 | 0,8374 |
| 6 | `ret_2` | rendimiento de 2 sesiones | -0,0339 | -1,2661 |
| 7 | `ret_3` | rendimiento de 3 sesiones | -0,0423 | -1,2844 |
| 8 | `ret_5` | rendimiento de 5 sesiones | -0,0267 | -0,6223 |
| 9 | `ret_10` | rendimiento de 10 sesiones | -0,0209 | -0,3589 |
| 10 | `ret_20` | rendimiento de 20 sesiones | 0,0463 | 0,4904 |
| 11 | `ema_5` | distancia a la media móvil exponencial de 5 | -0,0195 | -1,1001 |
| 12 | `ema_10` | distancia a la media móvil exponencial de 10 | -0,0182 | -0,6347 |
| 13 | `ema_20` | distancia a la media móvil exponencial de 20 | -0,0023 | -0,0417 |
| 14 | `ema_50` | distancia a la media móvil exponencial de 50 | 0,0363 | 0,5557 |
| 15 | `haar_a1` | wavelet de Haar, tendencia, nivel 1 | -0,0172 | -1,2690 |
| 16 | `haar_d1` | wavelet de Haar, cambio, nivel 1 | -0,0039 | -0,2803 |
| 17 | `haar_a2` | wavelet de Haar, tendencia, nivel 2 | -0,0108 | -1,1099 |
| 18 | `haar_d2` | wavelet de Haar, cambio, nivel 2 | -0,0064 | -0,6878 |
| 19 | `haar_a3` | wavelet de Haar, tendencia, nivel 3 | -0,0016 | -0,2136 |
| 20 | `haar_d3` | wavelet de Haar, cambio, nivel 3 | -0,0092 | -1,3869 |
| 21 | `rsi_14` | fuerza relativa (0 a 100) | 52,9105 | 0,1487 |
| 22 | `volatilidad_5` | desviación de los rendimientos, 5 sesiones | 0,0143 | -0,0383 |
| 23 | `volatilidad_10` | desviación de los rendimientos, 10 sesiones | 0,0118 | -0,3443 |
| 24 | `volatilidad_20` | desviación de los rendimientos, 20 sesiones | 0,0123 | -0,3874 |
| 25 | `volumen_rel` | volumen frente a su media de 20 | 0,6088 | -0,2861 |
| 26 | `volumen_5_20` | volumen medio de 5 frente al de 20 | 1,3233 | 0,4297 |
| 27 | `log_monto` | logaritmo del monto negociado | 11,3917 | -0,3792 |
| 28 | `rango` | (máximo − mínimo) / cierre | 0,0023 | -0,6612 |
| 29 | `posicion_rango` | lugar del cierre entre mínimo y máximo | 1,0000 | 1,2222 |
| 30 | `cierre_vs_promedio` | cierre frente al precio promedio | 0,0018 | 0,1908 |
| 31 | `cierre_vs_apertura` | cierre frente a la apertura | 0,0011 | 0,0456 |
| 32 | `sin_precio` | 1 si no hubo precio | 0,0000 | 0,0000 |
| 33 | `dias_sin_precio` | días seguidos sin precio | 0,0000 | 0,0000 |
| 34 | `dia_semana` | 0 es lunes | 3,0000 | 0,7267 |
| 35 | `mes` | mes del año | 5,0000 | -0,4194 |
| 36 | `brecha` | precio en Nueva York frente a Lima | 0,0031 | 0,2950 |
| 37 | `brecha_rez1` | brecha del día anterior | -0,0112 | -0,6725 |
| 38 | `brecha_vs_media20` | brecha frente a su media de 20 | 0,0001 | -0,0271 |
| 39 | `nyse_ret1` | rendimiento del día en Nueva York | -0,0068 | -0,3948 |
| 40 | `nyse_ret5` | rendimiento de 5 días en Nueva York | -0,0255 | -0,6580 |
| 41 | `nyse_volumen_rel` | volumen en Nueva York frente a su media de 20 | 0,9732 | 0,1195 |

### 4.2 Capa oculta y pesos hacia la salida

| Neurona | Activación | Peso a Sube | Peso a Estable | Peso a Baja |
|---|---|---|---|---|
| h1 | 0,4372 | -0,2670 | 0,1616 | 0,0797 |
| h2 | 0,0000 | 0,1577 | -0,2133 | 0,0751 |
| h3 | 0,1706 | 0,1319 | 0,3101 | -0,3306 |
| h4 | 0,6413 | -0,2897 | -0,1508 | 0,3875 |
| h5 | 0,2202 | 0,1411 | 0,0571 | -0,1639 |
| h6 | 0,6422 | -0,2045 | 0,3127 | -0,1531 |
| h7 | 0,3652 | -0,2618 | 0,0735 | 0,1535 |
| h8 | 0,0000 | -0,0272 | -0,2157 | 0,2209 |
| h9 | 0,5192 | -0,2371 | 0,2992 | -0,0806 |
| h10 | 0,0000 | 0,0100 | 0,0039 | -0,0205 |
| h11 | 0,1581 | 0,0652 | 0,0208 | -0,0920 |
| h12 | 0,0000 | 0,1444 | -0,1067 | -0,0124 |
| h13 | 0,2398 | -0,1875 | -0,0180 | 0,2149 |
| h14 | 0,3522 | 0,1414 | -0,0188 | -0,1286 |
| h15 | 0,0000 | -0,0920 | 0,0658 | 0,0669 |
| h16 | 0,5941 | 0,1269 | -0,2496 | 0,1970 |

Los pesos de entrada a la capa oculta (41×16 = 656) no se listan.

### 4.3 Salida

| Sube | Estable | Baja |
|---|---|---|
| 28,1 % | 40,7 % | 31,2 % |

**Predicción: Estable. Lo que pasó: Estable.** Es un solo ejemplo: no mide qué tan buena es.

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
