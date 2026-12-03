import { historial } from "../lib/pipeline.ts";

export const dynamic = "force-dynamic";

const pct = (v: number) => `${(100 * v).toFixed(1)} %`;

export default async function Pagina() {
  let filas: any[] = [];
  let error = false;
  try {
    filas = await historial();
  } catch (e) {
    console.error(e);
    error = true;
  }
  const ultima = filas[0];
  const validas = filas.filter((f) => f.real && f.a_tiempo);
  const aciertos = (campo: "prediccion" | "regla") => validas.filter((f) => f[campo] === f.real).length;

  return (
    <main>
      <h1>IFS en la BVL: predicción frente a la realidad</h1>
      {error && <p>No se pudo leer la base de datos.</p>}
      {!error && !ultima && <p>Todavía no hay predicciones. Aparecerán después de la primera tarea diaria.</p>}
      {ultima && (
        <section className="tarjetas">
          <div className="tarjeta">
            Sesión siguiente al {ultima.fecha_decision}
            <div className="grande">{ultima.prediccion}</div>
            <small>Sube {pct(ultima.p_sube)} · Estable {pct(ultima.p_estable)} · Baja {pct(ultima.p_baja)}</small>
          </div>
          <div className="tarjeta">
            Aciertos del modelo
            <div className="grande">{validas.length ? pct(aciertos("prediccion") / validas.length) : "—"}</div>
            <small>{aciertos("prediccion")} de {validas.length} sesiones comprobadas</small>
          </div>
          <div className="tarjeta">
            Regla simple de Nueva York
            <div className="grande">{validas.length ? pct(aciertos("regla") / validas.length) : "—"}</div>
            <small>{aciertos("regla")} de {validas.length} sesiones comprobadas</small>
          </div>
        </section>
      )}
      <h2>Historial</h2>
      <div className="tabla">
        <table>
          <thead>
            <tr><th>Decidida</th><th>Sesión</th><th>Modelo</th><th>Regla</th><th>Real</th><th>Resultado</th></tr>
          </thead>
          <tbody>
            {filas.map((f) => (
              <tr key={f.fecha_decision}>
                <td>{f.fecha_decision}</td>
                <td>{f.sesion_predicha ?? "pendiente"}</td>
                <td>{f.prediccion}</td>
                <td>{f.regla}</td>
                <td>{f.real ?? (f.sesion_predicha ? "sin precio" : "—")}</td>
                <td>
                  {!f.real ? "—" : !f.a_tiempo ? "fuera de plazo" : f.prediccion === f.real ? "acierto" : "fallo"}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p>
        <small>
          Solo cuentan las predicciones guardadas antes de que abriera la sesión. Proyecto de investigación;
          no es una recomendación de inversión.
        </small>
      </p>
    </main>
  );
}
