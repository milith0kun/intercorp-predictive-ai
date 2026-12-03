// Prueba de solo lectura de la base de datos. No imprime la contraseña.
// Uso (en web/): node --env-file=.env.local scripts/probar-bd.mjs
import pg from "pg";

if (!process.env.DATABASE_URL) {
  console.error("Falta DATABASE_URL en web/.env.local");
  process.exit(1);
}
const url = new URL(process.env.DATABASE_URL);
url.searchParams.delete("sslmode");
// el certificado del servidor es autofirmado: se cifra, pero no se verifica su identidad
const cliente = new pg.Client({
  connectionString: url.toString(),
  ssl: { rejectUnauthorized: false },
  connectionTimeoutMillis: 15000,
});

try {
  await cliente.connect();
  console.log(`conexión correcta: ${url.hostname}:${url.port}${url.pathname}`);
  const { rows } = await cliente.query(
    "SELECT count(*)::int AS filas, max(fecha_decision)::text AS ultima FROM predicciones",
  );
  console.log(`tabla predicciones: ${rows[0].filas} fila(s), última con datos al ${rows[0].ultima}`);
} catch (e) {
  console.error(`falló: ${e.message}`);
  process.exitCode = 1;
} finally {
  await cliente.end().catch(() => {});
}
