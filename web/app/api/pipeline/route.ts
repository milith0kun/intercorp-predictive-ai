import { timingSafeEqual } from "node:crypto";
import { ejecutarPipeline } from "../../../lib/pipeline.ts";

export const dynamic = "force-dynamic";

export async function POST(peticion: Request) {
  const secreto = process.env.CRON_SECRET;
  const recibido = Buffer.from(peticion.headers.get("authorization") ?? "");
  const esperado = Buffer.from(`Bearer ${secreto}`);
  if (!secreto || recibido.length !== esperado.length || !timingSafeEqual(recibido, esperado)) {
    return Response.json({ error: "no autorizado" }, { status: 401 });
  }
  try {
    return Response.json(await ejecutarPipeline());
  } catch (e) {
    console.error(e);
    return Response.json({ error: e instanceof Error ? e.message : "fallo" }, { status: 500 });
  }
}
