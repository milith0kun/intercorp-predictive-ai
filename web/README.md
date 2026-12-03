# App en vivo (Next.js + PostgreSQL)

Cada día descarga IFS (BVL y Nueva York), predice la siguiente sesión con el ensamble convertido a
ONNX y anota si las predicciones anteriores acertaron. Solo cuentan las guardadas antes de las 08:30
de Lima de la sesión predicha. No reentrena el modelo.

| Variable | Contenido |
|---|---|
| `DATABASE_URL` | conexión a PostgreSQL; la tabla se crea sola |
| `CRON_SECRET` | cadena larga que protege la tarea diaria |

| Ruta | Función |
|---|---|
| `/` | tablero |
| `/api/historial` | predicciones y resultados (pública) |
| `POST /api/pipeline` | tarea diaria, con `Authorization: Bearer $CRON_SECRET` |

- Tarea programada dentro del contenedor: `node scripts/pipeline.mjs`
- Comprobar que coincide con el modelo original: `npm run paridad`
- Los datos de Nueva York salen de una dirección no oficial de Yahoo y pueden dejar de funcionar.
- Proyecto de investigación, no es una recomendación de inversión.
