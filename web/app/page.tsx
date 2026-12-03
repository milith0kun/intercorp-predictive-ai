import { historial } from "../lib/pipeline.ts";

export const dynamic = "force-dynamic";

type Fila = {
  fecha_decision: string; creada_en: Date; prediccion: string; p_sube: number; p_estable: number;
  p_baja: number; regla: string; fecha_ny: string | null; sesion_predicha: string | null;
  real: string | null; a_tiempo: boolean | null;
};

const pct = (v: number) => `${(100 * v).toLocaleString("es-PE", { minimumFractionDigits: 1, maximumFractionDigits: 1 })} %`;
const fecha = (f: string) =>
  new Date(`${f}T00:00:00Z`).toLocaleDateString("es-PE", { day: "numeric", month: "short", year: "numeric", timeZone: "UTC" });
const FLECHA: Record<string, string> = { Sube: "▲", Estable: "●", Baja: "▼" };

const Clase = ({ valor }: { valor: string }) => (
  <span className={`clase ${valor.toLowerCase()}`}>
    <i aria-hidden>{FLECHA[valor]}</i> {valor}
  </span>
);

/** Porcentaje de aciertos acumulado, modelo frente a la regla (de la sesión más antigua a la última). */
function Evolucion({ filas }: { filas: Fila[] }) {
  if (filas.length < 2) {
    return <p className="vacio">El gráfico aparecerá cuando haya al menos dos sesiones comprobadas.</p>;
  }
  const serie = (campo: "prediccion" | "regla") => {
    let n = 0;
    return filas.map((f, i) => (n += f[campo] === f.real ? 1 : 0) / (i + 1));
  };
  const x = (i: number) => 40 + (i * 590) / (filas.length - 1);
  const y = (v: number) => 180 - v * 160;
  const linea = (s: number[]) => s.map((v, i) => `${x(i)},${y(v)}`).join(" ");
  const modelo = serie("prediccion"), regla = serie("regla");
  return (
    <>
      <div className="leyenda">
        <span><b className="muestra modelo" /> Modelo: {pct(modelo.at(-1)!)}</span>
        <span><b className="muestra regla" /> Regla de Nueva York: {pct(regla.at(-1)!)}</span>
      </div>
      <svg viewBox="0 0 640 205" role="img" aria-label="Aciertos acumulados del modelo y de la regla">
        {[0, 0.25, 0.5, 0.75, 1].map((v) => (
          <g key={v}>
            <line x1="40" x2="630" y1={y(v)} y2={y(v)} className="rejilla" />
            <text x="34" y={y(v) + 3} textAnchor="end">{v * 100}</text>
          </g>
        ))}
        <polyline points={linea(regla)} className="serie regla" />
        <polyline points={linea(modelo)} className="serie modelo" />
        <text x="40" y="200">{fecha(filas[0].sesion_predicha!)}</text>
        <text x="630" y="200" textAnchor="end">{fecha(filas.at(-1)!.sesion_predicha!)}</text>
      </svg>
    </>
  );
}

export default async function Pagina() {
  let filas: Fila[] = [];
  let error = false;
  try {
    filas = (await historial()) as Fila[];
  } catch (e) {
    console.error(e);
    error = true;
  }
  const ultima = filas[0];
  const validas = filas.filter((f) => f.real && f.a_tiempo).reverse();
  const aciertos = (c: "prediccion" | "regla") => validas.filter((f) => f[c] === f.real).length;
  const marcador = (c: "prediccion" | "regla") => (validas.length ? pct(aciertos(c) / validas.length) : "—");

  return (
    <main>
      <nav><strong>En vivo</strong><a href="/analisis">Ver análisis y gráficas →</a></nav>
      <header>
        <p className="antetitulo">Intercorp Financial Services · Bolsa de Valores de Lima</p>
        <h1>Predicción diaria frente al mercado</h1>
        <p className="sub">Cada día el modelo dice si la acción subirá, quedará estable o bajará, y luego se compara con lo que pasó.</p>
      </header>

      {error && <p className="aviso">No se pudo leer la base de datos.</p>}
      {!error && !ultima && <p className="aviso">Todavía no hay predicciones. Aparecerán tras la primera tarea diaria.</p>}

      {ultima && (
        <section className="panel destacado">
          <div>
            <p className="etiqueta">Sesión siguiente al {fecha(ultima.fecha_decision)}</p>
            <p className={`veredicto ${ultima.prediccion.toLowerCase()}`}>
              <i aria-hidden>{FLECHA[ultima.prediccion]}</i> {ultima.prediccion}
            </p>
            <p className="nota">La regla simple de Nueva York dice: <Clase valor={ultima.regla} /></p>
          </div>
          <div className="barras">
            {([["Sube", ultima.p_sube], ["Estable", ultima.p_estable], ["Baja", ultima.p_baja]] as const).map(([n, p]) => (
              <div className="barra" key={n}>
                <span>{n}</span>
                <div className="pista"><div className={`relleno ${n.toLowerCase()}`} style={{ width: `${p * 100}%` }} /></div>
                <strong>{pct(p)}</strong>
              </div>
            ))}
            <p className="nota">Probabilidades del ensamble, sin calibrar.</p>
          </div>
        </section>
      )}

      <h2>Marcador en la realidad</h2>
      <section className="cifras">
        <div className="panel"><p className="etiqueta">Modelo</p><p className="cifra">{marcador("prediccion")}</p><p className="nota">{validas.length ? `${aciertos("prediccion")} de ${validas.length} sesiones` : "aún sin sesiones comprobadas"}</p></div>
        <div className="panel"><p className="etiqueta">Regla de Nueva York</p><p className="cifra">{marcador("regla")}</p><p className="nota">{validas.length ? `${aciertos("regla")} de ${validas.length} sesiones` : "aún sin sesiones comprobadas"}</p></div>
        <div className="panel"><p className="etiqueta">Referencia: prueba histórica</p><p className="cifra">{pct(0.4982)}</p><p className="nota">modelo, 283 sesiones (2025–2026)</p></div>
      </section>
      <section className="panel"><Evolucion filas={validas} /></section>

      <h2>Prueba histórica: aciertos en 283 sesiones</h2>
      <section className="panel">
        {([["Ensamble (este modelo)", 0.4982, "propio"], ["LightGBM solo", 0.4912, ""], ["Regla de Nueva York", 0.4735, ""], ["Mañana como hoy", 0.3428, ""], ["Clase más frecuente", 0.2827, ""]] as const).map(([n, v, c]) => (
          <div className={`barra ancha ${c}`} key={n}>
            <span>{n}</span>
            <div className="pista"><div className="relleno" style={{ width: `${v * 100}%` }} /></div>
            <strong>{pct(v)}</strong>
          </div>
        ))}
        <p className="nota">De junio de 2025 a diciembre de 2026. El ensamble se eligió después de ver esta prueba y su ventaja sobre la regla no es concluyente.</p>
      </section>

      <h2>Historial</h2>
      <section className="panel tabla">
        <table>
          <thead><tr><th>Datos hasta</th><th>Sesión predicha</th><th>Modelo</th><th>Regla</th><th>Qué pasó</th><th>Resultado</th></tr></thead>
          <tbody>
            {filas.map((f) => (
              <tr key={f.fecha_decision}>
                <td>{fecha(f.fecha_decision)}</td>
                <td>{f.sesion_predicha ? fecha(f.sesion_predicha) : "—"}</td>
                <td><Clase valor={f.prediccion} /></td>
                <td><Clase valor={f.regla} /></td>
                <td>{f.real ? <Clase valor={f.real} /> : f.sesion_predicha ? "Sin precio" : "—"}</td>
                <td>
                  <span className="estado">
                    {!f.sesion_predicha ? "Pendiente" : !f.real ? "No evaluable" : !f.a_tiempo ? "Fuera de plazo" : f.prediccion === f.real ? "✓ Acierto" : "✕ Fallo"}
                  </span>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>

      <h2>Cómo funciona</h2>
      <section className="cifras pasos">
        <div className="panel"><p className="etiqueta">1. Datos</p><p>Precios de IFS en Lima y en Nueva York, convertidos en 41 variables.</p></div>
        <div className="panel"><p className="etiqueta">2. Ensamble</p><p>Regresión logística, Random Forest, XGBoost y LightGBM promedian sus probabilidades.</p></div>
        <div className="panel"><p className="etiqueta">3. Comprobación</p><p>Solo cuentan las predicciones guardadas antes de que abriera la sesión.</p></div>
      </section>

      <footer>
        Proyecto académico de investigación. No es una recomendación de inversión. ·{" "}
        <a href="https://github.com/milith0kun/intercorp-predictive-ai">Código y metodología</a> ·{" "}
        <a href="/api/historial">API</a>
      </footer>
    </main>
  );
}
