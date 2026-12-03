// Tarea diaria: descargar, predecir la siguiente sesión y anotar lo que pasó con las anteriores.
import { descargarBvl, descargarNy } from "./datos.ts";
import { consulta } from "./db.ts";
import { predecir, preproceso } from "./modelo.ts";
import { calcularVariables } from "./variables.ts";

const clasificar = (r: number) => {
  const v = Math.round(r * 1e10) / 1e10;
  return v > 0.0055 ? "Sube" : v < -0.005 ? "Baja" : "Estable";
};

export async function ejecutarPipeline() {
  const [bvl, ny] = await Promise.all([descargarBvl(), descargarNy()]);
  const { fechas, cierre, variables } = calcularVariables(bvl, ny);

  const t = fechas.length - 1;
  const x = preproceso.columnas.map((c) => variables[c][t]);
  const p = await predecir(x);
  const brecha = variables.brecha[t];
  const nueva = await consulta(
    `INSERT INTO predicciones (fecha_decision, prediccion, p_sube, p_estable, p_baja, regla, fecha_ny)
     VALUES ($1,$2,$3,$4,$5,$6,$7) ON CONFLICT (fecha_decision) DO NOTHING RETURNING fecha_decision`,
    [fechas[t], preproceso.clases[p.indexOf(Math.max(...p))], p[0], p[1], p[2],
     Number.isNaN(brecha) ? "Estable" : clasificar(brecha), ny.at(-1)?.date ?? null],
  );

  const pendientes = await consulta<{ f: string }>(
    "SELECT fecha_decision::text AS f FROM predicciones WHERE sesion_predicha IS NULL",
  );
  let resueltas = 0;
  for (const { f } of pendientes) {
    const i = fechas.indexOf(f);
    if (i < 0 || i + 1 >= fechas.length) continue;
    const real = Number.isNaN(cierre[i]) || Number.isNaN(cierre[i + 1])
      ? null
      : clasificar(cierre[i + 1] / cierre[i] - 1);
    // a tiempo: guardada antes de las 08:30 de Lima del día de la sesión predicha
    await consulta(
      `UPDATE predicciones SET sesion_predicha = $2::date, real = $3,
         a_tiempo = creada_en < (($2::date + time '08:30') AT TIME ZONE 'America/Lima'), resuelta_en = now()
       WHERE fecha_decision = $1`,
      [f, fechas[i + 1], real],
    );
    resueltas++;
  }
  return { ultimaSesion: fechas[t], prediccionNueva: nueva.length === 1, resueltas };
}

export const historial = () =>
  consulta(
    `SELECT fecha_decision::text, creada_en, prediccion, p_sube, p_estable, p_baja, regla,
            fecha_ny::text, sesion_predicha::text, real, a_tiempo
     FROM predicciones ORDER BY fecha_decision DESC LIMIT 500`,
  );
