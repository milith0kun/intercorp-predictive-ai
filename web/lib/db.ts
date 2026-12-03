import pg from "pg";

let pool: pg.Pool | undefined;
let lista: Promise<unknown> | undefined;

const ESQUEMA = `
CREATE TABLE IF NOT EXISTS predicciones (
  fecha_decision   date PRIMARY KEY,
  creada_en        timestamptz NOT NULL DEFAULT now(),
  prediccion       text NOT NULL,
  p_sube           real NOT NULL,
  p_estable        real NOT NULL,
  p_baja           real NOT NULL,
  regla            text NOT NULL,
  fecha_ny         date,
  sesion_predicha  date,
  real             text,
  a_tiempo         boolean,
  resuelta_en      timestamptz
)`;

export async function consulta<T extends pg.QueryResultRow = any>(sql: string, valores: unknown[] = []) {
  if (!process.env.DATABASE_URL) throw new Error("falta la variable DATABASE_URL");
  pool ??= new pg.Pool({ connectionString: process.env.DATABASE_URL, max: 3 });
  lista ??= pool.query(ESQUEMA).catch((e) => { lista = undefined; throw e; });
  await lista;
  return (await pool.query<T>(sql, valores)).rows;
}
