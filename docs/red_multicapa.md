# Red neuronal multicapa aplicada a IFS

**No forma parte del modelo entregado.** Se probó en validación y no demostró ventaja
([registro de experimentos](../reports/registro_experimentos.md)).

## La red

```mermaid
flowchart LR
    subgraph E["Entrada: 41 variables"]
        A["Precio e indicadores (24)"]
        B["Volumen y dentro del día (9)"]
        C["Calendario (2)"]
        D["Nueva York (6)"]
    end
    subgraph P["Preparación"]
        M["Rellenar con la mediana<br/>y escalar"]
    end
    subgraph O["Capa oculta"]
        H["16 neuronas<br/>ReLU"]
    end
    subgraph S["Salida: softmax"]
        S1["Sube"]
        S2["Estable"]
        S3["Baja"]
    end
    A --> M
    B --> M
    C --> M
    D --> M
    M -- "W1" --> H
    H -- "W2" --> S1
    H --> S2
    H --> S3
```

Todas las entradas se conectan con las 16 neuronas, y cada neurona con las 3 salidas: 723 parámetros.

## Datos de entrada

Una fila por sesión de la BVL. Ejemplo real: **1 de diciembre de 2026** (0,01 equivale a 1 %; valores
antes de escalar).

| Grupo | Variable | Qué es | Valor |
|---|---|---|---|
| Precio | `ret_1_rez0` | rendimiento del día | −0,0358 |
| Precio | `ret_5` | rendimiento de 5 sesiones | 0,0349 |
| Precio | `ema_20` | distancia a la media móvil exponencial de 20 | −0,0091 |
| Precio | `rsi_14` | fuerza relativa, de 0 a 100 | 47,3 |
| Precio | `volatilidad_20` | desviación de los rendimientos | 0,0312 |
| Volumen | `volumen_rel` | volumen frente a su media de 20 | 0,3759 |
| Dentro del día | `rango` | (máximo − mínimo) / cierre | 0,0200 |
| Calendario | `dia_semana` | 0 es lunes | 1 |
| Nueva York | `brecha` | precio en Nueva York frente a Lima | 0,0073 |
| Nueva York | `nyse_ret1` | rendimiento del día en Nueva York | −0,0335 |

**Salida que se le enseña:** lo que pasó en la sesión siguiente: Sube (más de +0,55 %), Baja (menos de
−0,50 %) o Estable.

## Resultado en validación (998 sesiones, 2021 a mayo de 2025)

| Modelo | Accuracy | Precision macro |
|---|---|---|
| Red multicapa sola | 41,28 % | 41,89 % |
| Ensamble de cuatro | 45,79 % | 43,05 % |

## Referencias

- Rumelhart, D. E., Hinton, G. E., y Williams, R. J. (1986). *Nature, 323*, 533–536. <https://doi.org/10.1038/323533a0>
- Kingma, D. P., y Ba, J. (2015). Adam. *ICLR*. <https://arxiv.org/abs/1412.6980>
- Grinsztajn, L., Oyallon, E., y Varoquaux, G. (2022). *NeurIPS*. <https://arxiv.org/abs/2207.08815>
