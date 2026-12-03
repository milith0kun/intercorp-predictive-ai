// Llama a la tarea diaria desde dentro del contenedor (Dokploy Schedules).
const puerto = process.env.PORT ?? 3000;
const r = await fetch(`http://127.0.0.1:${puerto}/api/pipeline`, {
  method: "POST",
  headers: { authorization: `Bearer ${process.env.CRON_SECRET}` },
});
console.log(r.status, await r.text());
process.exit(r.ok ? 0 : 1);
