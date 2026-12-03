import { historial } from "../../../lib/pipeline.ts";

export const dynamic = "force-dynamic";

export async function GET() {
  try {
    return Response.json(await historial());
  } catch (e) {
    console.error(e);
    return Response.json({ error: "base de datos no disponible" }, { status: 503 });
  }
}
