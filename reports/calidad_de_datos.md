# Auditoría y calidad de datos

Descarga: 2 de diciembre de 2026 (hora de Lima). Periodo: 2 de enero de 2012 a 1 de diciembre de
2026. La URL, fecha, número de filas y huella SHA-256 de cada serie están en
[manifiesto.json](../data/raw/manifiesto.json).

## Fuentes

| Fuente | Contenido | Series | Filas | Condiciones |
|---|---|---|---|---|
| [BVL](https://www.bvl.com.pe/), API `dataondemand.bvl.com.pe/v1/issuers/stock/{nemónico}` | Apertura, máximo, mínimo, cierre, promedio, cantidad, montos, cierre de referencia, moneda | 27 | 99 553 | **No verificadas.** Solo uso académico |
| [Yahoo Finance](https://finance.yahoo.com/), con `yfinance` | IFS y BAP en NYSE, ETF, índices, tasas, cobre, oro, `IFS.LM` | 11 | 39 357 | Cliente no oficial; limitan la redistribución; solo uso académico |
| [BCRPData](https://estadisticas.bcrp.gob.pe/estadisticas/series/), API | Tipo de cambio, EMBIG, tasas, bonos | 7 | 25 315 | Citar al BCRP |

## IFS en la BVL

| Indicador | Valor |
|---|---|
| Sesiones | 3 743 (sin fechas faltantes ni duplicadas) |
| Sin precio de cierre | 283 (7,6 %) |
| · sin ninguna operación | 190 |
| · con operaciones pero sin fijar precio | 93 |
| Cierre sin operaciones que lo respalden | 0 |
| Máximo y mínimo incoherentes | 0 |
| Etiquetas utilizables | 3 213: estable 40,1 %, sube 30,6 %, baja 29,3 % |

La cobertura de las 27 empresas está en [auditoria_cobertura.csv](../results/auditoria_cobertura.csv). Las menos líquidas
(Shougang, Rímac, Interbank, Poderosa, Scotiabank) tienen más del 50 % de sesiones sin precio.

## Hallazgos

1. **Yahoo no es fiable para IFS en Lima.** De 3 399 sesiones comparables, 302 tienen un cierre
   distinto del de la BVL en más de 0,1 %. Hay 235 sesiones sin precio en la BVL en las que Yahoo
   sí muestra uno. En algunas fechas Yahoo repite el día anterior y corre los datos un día. Por eso
   la fuente de IFS en Lima es la BVL.
2. **El cierre de referencia de la BVL no siempre es el cierre previo:** 43 sesiones, 31 de ellas en
   2026. En muchos de los casos recientes revisados coincide con el cierre de Nueva York. La causa
   no se ha confirmado. En toda la muestra cambiaría 17 de 3 213 etiquetas.
3. **Lima y Nueva York** difieren una mediana de 0,50 % (percentil 90: 1,60 %).
4. **Dato corrupto en el BCRP:** la tasa de referencia del 14/09/2017 (`PD12301MD`) llega como
   texto concatenado. Se descarta; se usa el último valor anterior.
5. **EMBIG:** la serie `PD04709XD` dejó de actualizarse; se usa `PD43663XD` y la antigua solo donde
   falta la vigente.
6. **API de la BVL:** los extremos del rango de fechas son excluyentes. El descargador lo compensa.
7. **Moneda:** IFS cotiza en dólares; 4 filas traen `-.-`.
8. **Dividendos:** las caídas en fecha ex-dividendo no se ajustan; hay 6 en validación y 1 en la
   prueba. Las fechas provienen de Yahoo y no se contrastaron con la BVL.

## Tratamiento

- Los archivos originales (`data/raw`) no se modifican.
- Cierre igual a 0 se trata como ausente. No se interpola ni se generan valores.
- Para las variables, se arrastra el último precio **ya conocido**; nunca uno futuro.
- Las series del BCRP se rezagan una sesión.

## No obtenido

- Cotizaciones anteriores a 2012 (IFS cotiza en Lima desde 2007).
- Número de operaciones y cierre ajustado: la consulta histórica de la BVL no los incluye.
- Fundamentales, noticias, hechos de importancia y datos de órdenes.
