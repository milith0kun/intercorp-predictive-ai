import { historial } from "../lib/pipeline.ts";
import datos from "../datos/historico.json";
import { Dinero, QueHago } from "./guia.tsx";
import { Historico, Titulo } from "./historico.tsx";

export const dynamic = "force-dynamic";

type Fila = {
  fecha_decision: string; creada_en: Date; prediccion: string; p_sube: number; p_estable: number;
  p_baja: number; regla: string; fecha_ny: string | null; sesion_predicha: string | null;
  real: string | null; a_tiempo: boolean | null;
};

const pct = (v: number) => `${(100 * v).toLocaleString("es-PE", { minimumFractionDigits: 1, maximumFractionDigits: 1 })} %`;
const fecha = (f: string) =>
  new Date(`${f}T00:00:00Z`).toLocaleDateString("es-PE", { day: "numeric", month: "short", year: "numeric", timeZone: "UTC" });
/** Día al que corresponde la predicción y si es hoy (hora de Lima). Sin precio aún: siguiente día de lunes a viernes. */
function diaPredicho(f: Fila) {
  const d = new Date(`${f.sesion_predicha ?? f.fecha_decision}T00:00:00Z`);
  if (!f.sesion_predicha) do d.setUTCDate(d.getUTCDate() + 1); while (d.getUTCDay() % 6 === 0);
  const iso = d.toISOString().slice(0, 10);
  const lima = (ms: number) => new Date(ms).toLocaleDateString("en-CA", { timeZone: "America/Lima" });
  const cuando = iso === lima(Date.now()) ? "HOY" : iso === lima(Date.now() + 86_400_000) ? "MAÑANA" : iso < lima(Date.now()) ? "YA PASÓ" : "PRÓXIMA";
  const nombre = d.toLocaleDateString("es-PE", { weekday: "long", day: "numeric", month: "long", timeZone: "UTC" });
  return { cuando, nombre };
}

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
      <nav>
        <strong>IFS · predicción diaria</strong>
        <div>
          <a href="#hoy">Hoy</a><a href="#guia">¿Qué hago?</a><a href="#dinero">Mi dinero</a><a href="#rendimiento">Rendimiento</a><a href="#meses">Mejores meses</a>
          <a href="#mercado">Mercado</a><a href="#fallos">Fallos</a><a href="#vivo">En vivo</a>
        </div>
      </nav>
      <header className="portada" id="hoy">
        <p className="antetitulo">Intercorp Financial Services · Bolsa de Valores de Lima</p>
        <h1>¿La acción subirá, quedará estable o bajará?</h1>
        <p className="sub">Un modelo lo predice cada día. Aquí se ve qué dice ahora y cuánto ha acertado.</p>
      </header>

      {error && <p className="aviso">No se pudo leer la base de datos.</p>}
      {!error && !ultima && <p className="aviso">Todavía no hay predicciones. Aparecerán tras la primera tarea diaria.</p>}

      {ultima && (
        <section className="panel destacado">
          <div>
            <p className="etiqueta">1 · Predicción del modelo</p>
            <p className="cuando"><b>{diaPredicho(ultima).cuando}</b> {diaPredicho(ultima).nombre}</p>
            <p className={`veredicto ${ultima.prediccion.toLowerCase()}`}>
              <i aria-hidden>{FLECHA[ultima.prediccion]}</i> {ultima.prediccion}
            </p>
            <p>Cree que el precio <strong>{ultima.prediccion === "Sube" ? "subirá" : ultima.prediccion === "Baja" ? "bajará" : "casi no se moverá"}</strong>. No es seguro.</p>
            <p className="nota">Hecha con precios hasta el {fecha(ultima.fecha_decision)}. Si el día de arriba es feriado, vale para el siguiente día de bolsa.</p>
            <p className="nota">Comparar solo con el precio de Nueva York, sin modelo, dice: <Clase valor={ultima.regla} /></p>
          </div>
          <div className="barras">
            <p className="etiqueta">Cuánto se inclina por cada opción</p>
            {([["Sube", ultima.p_sube], ["Estable", ultima.p_estable], ["Baja", ultima.p_baja]] as const).map(([n, p]) => (
              <div className="barra" key={n}>
                <span>{n}</span>
                <div className="pista"><div className={`relleno ${n.toLowerCase()}`} style={{ width: `${p * 100}%` }} /></div>
                <strong>{pct(p)}</strong>
              </div>
            ))}
            <p className="nota">
              Las tres suman 100 %. Gana la barra más larga. No son una garantía: en la prueba, cuando el modelo dijo «{ultima.prediccion}», ocurrió{" "}
              {Math.round((100 * datos.filter((d) => d.modelo === ultima.prediccion && d.real === ultima.prediccion).length) / datos.filter((d) => d.modelo === ultima.prediccion).length)} de cada 100 veces.
            </p>
          </div>
        </section>
      )}

      <QueHago senal={ultima?.prediccion} />
      <Dinero />
      <Historico />

      <section id="vivo">
        <Titulo paso="8" pregunta="¿Y en la vida real?" respuesta={validas.length ? `Acertó ${aciertos("prediccion")} de ${validas.length} sesiones publicadas antes de abrir el mercado.` : "Todavía no hay sesiones comprobadas en vivo: se irán acumulando cada día."} />
      <section className="cifras">
        <div className="panel"><p className="etiqueta">Modelo</p><p className="cifra">{marcador("prediccion")}</p><p className="nota">{validas.length ? `${aciertos("prediccion")} de ${validas.length} sesiones` : "aún sin sesiones comprobadas"}</p></div>
        <div className="panel"><p className="etiqueta">Regla de Nueva York</p><p className="cifra">{marcador("regla")}</p><p className="nota">{validas.length ? `${aciertos("regla")} de ${validas.length} sesiones` : "aún sin sesiones comprobadas"}</p></div>
        <div className="panel"><p className="etiqueta">Referencia: prueba histórica</p><p className="cifra">{pct(0.4982)}</p><p className="nota">modelo, 283 sesiones (2025–2026)</p></div>
      </section>
      <section className="panel"><Evolucion filas={validas} /></section>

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

      </section>

      <h2 className="aparte">Cómo funciona</h2>
      <section className="cifras pasos">
        <div className="panel"><p className="etiqueta">1. Datos</p><p>Precios de IFS en Lima y en Nueva York, convertidos en 41 variables.</p></div>
        <div className="panel"><p className="etiqueta">2. Ensamble</p><p>Regresión logística, Random Forest, XGBoost y LightGBM promedian sus probabilidades.</p></div>
        <div className="panel"><p className="etiqueta">3. Comprobación</p><p>Solo cuentan las predicciones guardadas antes de que abriera la sesión.</p></div>
      </section>

      <footer>
        Las secciones 2 a 7 una prueba retrospectiva de 283 sesiones (jun. 2025 a dic. 2026), no predicciones publicadas en vivo; los mejores meses se conocen solo después. Proyecto académico de investigación. No es una recomendación de inversión. ·{" "}
        <a href="https://github.com/milith0kun/intercorp-predictive-ai">Código y metodología</a> ·{" "}
        <a href="/api/historial">API</a>
      </footer>
    </main>
  );
}
