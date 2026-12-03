import type { ReactNode } from "react";
import datos from "../datos/historico.json";

type Dia = {
  fecha: string; real: string; modelo: string; regla: string;
  confianza: number; cierre: number | null; cambio: number | null;
};
const dias = datos as Dia[];
const CLASES = ["Sube", "Estable", "Baja"];

const num = (v: number, d = 1) => v.toLocaleString("es-PE", { minimumFractionDigits: d, maximumFractionDigits: d });
const pct = (v: number) => `${num(100 * v)} %`;
const signo = (v: number) => `${v > 0 ? "+" : ""}${num(100 * v, 2)} %`;
const fecha = (f: string, o: Intl.DateTimeFormatOptions = { day: "numeric", month: "short", year: "numeric" }) =>
  new Date(`${f}T00:00:00Z`).toLocaleDateString("es-PE", { ...o, timeZone: "UTC" });
const mes = (m: string) => fecha(`${m}-01`, { month: "short", year: "2-digit" });

const mesLargo = (m: string) => fecha(`${m}-01`, { month: "long", year: "numeric" });

const acierta = (d: Dia, c: "modelo" | "regla" = "modelo") => d[c] === d.real;
const tasa = (v: Dia[], c: "modelo" | "regla" = "modelo") => v.filter((d) => acierta(d, c)).length / v.length;
const precision = (c: "modelo" | "regla") =>
  CLASES.reduce((s, k) => {
    const v = dias.filter((d) => d[c] === k);
    return s + (v.length ? tasa(v, c) : 0);
  }, 0) / CLASES.length;

function agrupar(clave: (d: Dia) => string) {
  const g = new Map<string, Dia[]>();
  for (const d of dias) g.set(clave(d), [...(g.get(clave(d)) ?? []), d]);
  return [...g];
}

/** Rachas consecutivas de aciertos, de la más larga a la más corta. */
function rachas() {
  const r: Dia[][] = [];
  let actual: Dia[] = [];
  for (const d of dias) {
    if (acierta(d)) actual.push(d);
    else if (actual.length) { r.push(actual); actual = []; }
  }
  if (actual.length) r.push(actual);
  return r.sort((a, b) => b.length - a.length);
}

const ANCHO = 640, IZQ = 40, DER = 630;
const x = (i: number, n: number) => IZQ + (i * (DER - IZQ)) / (n - 1);

function Lineas({ series, fechas, min, max, marcas, formato, etiqueta, referencia }: {
  series: { nombre: string; clase: string; valores: number[] }[]; fechas: string[];
  min: number; max: number; marcas: number[]; formato: (v: number) => string; etiqueta: string; referencia?: number;
}) {
  const n = fechas.length;
  const y = (v: number) => 190 - ((v - min) / (max - min)) * 175;
  const paso = (DER - IZQ) / (n - 1);
  return (
    <>
      <div className="leyenda">
        {series.map((s) => <span key={s.nombre}><b className={`muestra ${s.clase}`} /> {s.nombre}</span>)}
        {referencia !== undefined && <span><b className="muestra azar" /> Azar entre 3 clases (33 %)</span>}
      </div>
      <svg viewBox={`0 0 ${ANCHO} 215`} role="img" aria-label={etiqueta}>
        {marcas.map((v) => (
          <g key={v}>
            <line x1={IZQ} x2={DER} y1={y(v)} y2={y(v)} className="rejilla" />
            <text x={IZQ - 6} y={y(v) + 3} textAnchor="end">{Math.round(v * 100)} %</text>
          </g>
        ))}
        {referencia !== undefined && <line x1={IZQ} x2={DER} y1={y(referencia)} y2={y(referencia)} className="azar" />}
        {series.map((s) => (
          <polyline key={s.nombre} className={`serie ${s.clase}`} points={s.valores.map((v, i) => `${x(i, n)},${y(v)}`).join(" ")} />
        ))}
        {fechas.map((f, i) => (
          <rect key={f} className="zona" x={x(i, n) - paso / 2} y="10" width={paso} height="185">
            <title>{`${fecha(f)}\n${series.map((s) => `${s.nombre}: ${formato(s.valores[i])}`).join("\n")}`}</title>
          </rect>
        ))}
        {[0, Math.floor(n / 2), n - 1].map((i, k) => (
          <text key={i} x={x(i, n)} y="210" textAnchor={k === 0 ? "start" : k === 2 ? "end" : "middle"}>{fecha(fechas[i])}</text>
        ))}
      </svg>
    </>
  );
}

function Precio() {
  const v = dias.filter((d) => d.cierre !== null);
  const precios = v.map((d) => d.cierre!);
  const min = Math.floor(Math.min(...precios) / 5) * 5, max = Math.ceil(Math.max(...precios) / 5) * 5;
  const y = (p: number) => 190 - ((p - min) / (max - min)) * 175;
  return (
    <>
      <div className="leyenda">
        <span><b className="punto acierto" /> Sesión acertada</span>
        <span><b className="punto fallo" /> Sesión fallada</span>
      </div>
      <svg viewBox={`0 0 ${ANCHO} 215`} role="img" aria-label="Precio de cierre de IFS con aciertos y fallos del modelo">
        {[0, 1, 2, 3, 4].map((k) => {
          const p = min + ((max - min) * k) / 4;
          return (
            <g key={k}>
              <line x1={IZQ} x2={DER} y1={y(p)} y2={y(p)} className="rejilla" />
              <text x={IZQ - 6} y={y(p) + 3} textAnchor="end">{num(p, 0)}</text>
            </g>
          );
        })}
        <polyline className="serie precio" points={v.map((d, i) => `${x(i, v.length)},${y(d.cierre!)}`).join(" ")} />
        {v.map((d, i) => (
          <circle key={d.fecha} cx={x(i, v.length)} cy={y(d.cierre!)} r="2.6" className={acierta(d) ? "acierto" : "fallo"}>
            <title>{`${fecha(d.fecha)}\nCierre US$ ${num(d.cierre!, 2)}\nModelo: ${d.modelo} · Real: ${d.real}`}</title>
          </circle>
        ))}
        <text x={IZQ} y="210">{fecha(v[0].fecha)}</text>
        <text x={DER} y="210" textAnchor="end">{fecha(v.at(-1)!.fecha)}</text>
      </svg>
    </>
  );
}

const Barra = ({ nombre, valor, detalle }: { nombre: ReactNode; valor: number; detalle: string }) => (
  <div className="barra grupo">
    <span>{nombre}</span>
    <div className="pista"><div className="relleno" style={{ width: `${valor * 100}%` }} /></div>
    <strong>{pct(valor)}</strong>
    <small>{detalle}</small>
  </div>
);

export const Titulo = ({ paso, pregunta, respuesta }: { paso: string; pregunta: string; respuesta: string }) => (
  <header className="titulo">
    <b aria-hidden>{paso}</b>
    <div><h2>{pregunta}</h2><p>{respuesta}</p></div>
  </header>
);

const COMPARACION = [
  ["Este modelo", 0.4982, "propio"], ["LightGBM solo", 0.4912, ""], ["Regla de Nueva York", 0.4735, ""],
  ["Mañana como hoy", 0.3428, ""], ["Decir siempre lo mismo", 0.2827, ""],
] as const;

export function Historico() {
  const n = dias.length;
  const aciertos = dias.filter((d) => acierta(d)).length;

  const V = 30;
  const movil = (c: "modelo" | "regla") => dias.slice(V - 1).map((_, i) => tasa(dias.slice(i, i + V), c));
  const movilModelo = movil("modelo");

  const meses = agrupar((d) => d.fecha.slice(0, 7)).map(([m, v]) => ({ m, v, modelo: tasa(v), regla: tasa(v, "regla") }));
  const completos = meses.filter((m) => m.v.length >= 10).sort((a, b) => b.modelo - a.modelo);
  const mejores = completos.slice(0, 3), peores = completos.slice(-3).reverse();
  const largas = rachas().slice(0, 3);

  const grandes = dias.filter((d) => d.cambio !== null).sort((a, b) => Math.abs(b.cambio!) - Math.abs(a.cambio!)).slice(0, 10);
  const tramos = [[0, 0.4], [0.4, 0.5], [0.5, 0.6], [0.6, 1.01]].map(([a, b]) => ({
    nombre: a === 0 ? "Menos de 40 %" : b > 1 ? "60 % o más" : `${a * 100} a ${b * 100} %`,
    v: dias.filter((d) => d.confianza >= a && d.confianza < b),
  })).filter((t) => t.v.length);
  const semana = ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes"].map((nombre, i) => ({
    nombre, v: dias.filter((d) => new Date(`${d.fecha}T00:00:00Z`).getUTCDay() === i + 1),
  }));

  const porClase = (c: string) => Math.round(100 * tasa(dias.filter((d) => d.real === c)));
  const deCien = Math.round((100 * aciertos) / n);

  return (
    <>
      <section id="rendimiento">
        <Titulo paso="4" pregunta="¿Qué tan bueno es?" respuesta={`Acierta ${deCien} de cada 100 días. Es mejor que adivinar, pero falla la otra mitad.`} />
        <div className="dos">
          <div className="panel">
            <div className="cien" role="img" aria-label={`${deCien} de cada 100 sesiones acertadas`}>
              {Array.from({ length: 100 }, (_, i) => <i key={i} className={i < deCien ? "si" : ""} style={{ animationDelay: `${i * 8}ms` }} />)}
            </div>
            <p className="nota">Cada cuadro es 1 de cada 100 sesiones. Pintados: aciertos ({aciertos} de {n} en total).</p>
          </div>
          <div className="panel">
            <p className="etiqueta">Comparado con otras formas de predecir</p>
            {COMPARACION.map(([nombre, v, c]) => (
              <div className={`barra ancha ${c}`} key={nombre}>
                <span>{nombre}</span>
                <div className="pista"><div className="relleno" style={{ width: `${v * 100}%` }} /></div>
                <strong>{pct(v)}</strong>
              </div>
            ))}
            <p className="nota">La ventaja sobre la regla de Nueva York es pequeña y no es concluyente. El modelo se eligió después de ver esta prueba.</p>
          </div>
        </div>
        <div className="cifras tres">
          <div className="panel"><p className="etiqueta">Aciertos (accuracy)</p><p className="cifra">{pct(aciertos / n)}</p><p className="nota">de todas las predicciones, cuántas acertó</p></div>
          <div className="panel"><p className="etiqueta">Fiabilidad del anuncio (precision macro)</p><p className="cifra">{pct(precision("modelo"))}</p><p className="nota">cuando anuncia una clase, cuántas veces ocurre (regla: {pct(precision("regla"))})</p></div>
          <div className="panel"><p className="etiqueta">Mejor racha</p><p className="cifra">{largas[0].length}</p><p className="nota">aciertos seguidos</p></div>
        </div>
      </section>

      <section id="meses">
        <Titulo paso="5" pregunta="¿Cuándo le fue mejor?" respuesta={`Su mejor mes fue ${mesLargo(mejores[0].m)} (${pct(mejores[0].modelo)}) y el peor ${mesLargo(peores[0].m)} (${pct(peores[0].modelo)}).`} />
        <div className="panel">
        <div className="leyenda"><span><b className="punto acierto" /> Modelo</span><span><b className="punto regla" /> Regla</span></div>
        <svg viewBox={`0 0 ${ANCHO} 215`} role="img" aria-label="Aciertos por mes">
          {[0, 0.25, 0.5, 0.75, 1].map((v) => (
            <g key={v}>
              <line x1={IZQ} x2={DER} y1={190 - v * 175} y2={190 - v * 175} className="rejilla" />
              <text x={IZQ - 6} y={193 - v * 175} textAnchor="end">{v * 100}</text>
            </g>
          ))}
          {meses.map((m, i) => {
            const ancho = (DER - IZQ) / meses.length, x0 = IZQ + i * ancho, b = ancho * 0.36;
            return (
              <g key={m.m}>
                <title>{`${mes(m.m)} (${m.v.length} sesiones)\nModelo: ${pct(m.modelo)}\nRegla: ${pct(m.regla)}`}</title>
                <rect x={x0 + ancho * 0.12} y={190 - m.modelo * 175} width={b} height={m.modelo * 175} className="acierto" />
                <rect x={x0 + ancho * 0.12 + b + 2} y={190 - m.regla * 175} width={b} height={m.regla * 175} className="regla" />
                {i % 2 === 0 && <text x={x0 + ancho / 2} y="208" textAnchor="middle">{mes(m.m)}</text>}
              </g>
            );
          })}
        </svg>
        </div>
      <section className="dos">
        {([["Mejores meses", mejores], ["Peores meses", peores]] as const).map(([titulo, lista]) => (
          <div className="panel" key={titulo}>
            <p className="etiqueta">{titulo}</p>
            {lista.map((m) => <Barra key={m.m} nombre={mes(m.m)} valor={m.modelo} detalle={`${m.v.filter((d) => acierta(d)).length}/${m.v.length}`} />)}
          </div>
        ))}
      </section>

        <div className="panel separado">
          <p className="etiqueta">Día por día</p>
        <div className="leyenda"><span><b className="punto acierto" /> Acierto</span><span><b className="punto fallo" /> Fallo</span></div>
        {meses.map((m) => (
          <div className="calendario" key={m.m}>
            <span>{mes(m.m)}</span>
            <div>
              {m.v.map((d) => (
                <i key={d.fecha} className={acierta(d) ? "acierto" : "fallo"} title={`${fecha(d.fecha)} · Modelo: ${d.modelo} · Real: ${d.real}`}>
                  {Number(d.fecha.slice(8))}
                </i>
              ))}
            </div>
            <strong>{pct(m.modelo)}</strong>
          </div>
        ))}
        <p className="nota">Mejores rachas: {largas.map((r) => `${r.length} seguidos (${fecha(r[0].fecha)} a ${fecha(r.at(-1)!.fecha)})`).join("; ")}.</p>
        </div>
      </section>

      <section id="mercado">
        <Titulo paso="6" pregunta="¿Cómo se vio en el mercado?" respuesta="El rendimiento cambia mucho según el periodo: no es estable." />
        <div className="panel">
          <p className="etiqueta">Precio de IFS en Lima (US$) y resultado de cada predicción</p>
          <Precio />
        </div>
        <div className="panel separado">
          <p className="etiqueta">Aciertos en las últimas {V} sesiones, a lo largo del tiempo</p>
        <Lineas etiqueta="Aciertos en ventanas de 30 sesiones" fechas={dias.slice(V - 1).map((d) => d.fecha)}
          series={[{ nombre: "Regla de Nueva York", clase: "regla", valores: movil("regla") }, { nombre: "Modelo", clase: "modelo", valores: movilModelo }]}
          min={0} max={1} marcas={[0, 0.25, 0.5, 0.75, 1]} formato={pct} referencia={1 / 3} />
          <p className="nota">El modelo se movió entre {pct(Math.min(...movilModelo))} y {pct(Math.max(...movilModelo))}.</p>
        </div>
      </section>

      <section id="fallos">
        <Titulo paso="7" pregunta="¿Dónde falla?" respuesta={`Reconoce ${porClase("Sube")} de cada 100 subidas y ${porClase("Baja")} de cada 100 bajadas, pero solo ${porClase("Estable")} de cada 100 días estables.`} />
        <div className="panel tabla">
          <p className="etiqueta">Los 10 días en que más se movió la acción</p>
        <table>
          <thead><tr><th>Sesión</th><th>Variación</th><th>Real</th><th>Modelo</th><th>Regla</th><th>Resultado del modelo</th></tr></thead>
          <tbody>
            {grandes.map((d) => (
              <tr key={d.fecha}>
                <td>{fecha(d.fecha)}</td><td>{signo(d.cambio!)}</td><td>{d.real}</td><td>{d.modelo}</td><td>{d.regla}</td>
                <td><span className="estado">{acierta(d) ? "✓ Acierto" : "✕ Fallo"}</span></td>
              </tr>
            ))}
          </tbody>
        </table>
        <p className="nota">El modelo acertó {grandes.filter((d) => acierta(d)).length} de estos 10; la regla, {grandes.filter((d) => acierta(d, "regla")).length}.</p>
        </div>
        <details>
          <summary>Ver detalle técnico: matriz de confusión, confianza y día de la semana</summary>
      <section className="dos">
        <div className="panel tabla">
          <p className="etiqueta">Matriz de confusión</p>
          <table className="matriz">
            <thead><tr><th>Real ↓ · Predicho →</th>{CLASES.map((c) => <th key={c}>{c}</th>)}</tr></thead>
            <tbody>
              {CLASES.map((r) => {
                const fila = dias.filter((d) => d.real === r);
                return (
                  <tr key={r}>
                    <th>{r}</th>
                    {CLASES.map((p) => {
                      const k = fila.filter((d) => d.modelo === p).length;
                      return <td key={p} style={{ background: `color-mix(in srgb, var(--modelo) ${Math.round((k / fila.length) * 55)}%, transparent)` }}>{k}</td>;
                    })}
                  </tr>
                );
              })}
            </tbody>
          </table>
          <p className="nota">La clase Estable es la que peor reconoce.</p>
        </div>
        <div className="panel">
          <p className="etiqueta">Por clase real</p>
          {CLASES.map((c) => {
            const v = dias.filter((d) => d.real === c);
            return <Barra key={c} nombre={c} valor={tasa(v)} detalle={`n=${v.length}`} />;
          })}
        </div>
        <div className="panel">
          <p className="etiqueta">Según la confianza del modelo</p>
          {tramos.map((t) => <Barra key={t.nombre} nombre={t.nombre} valor={tasa(t.v)} detalle={`n=${t.v.length}`} />)}
          <p className="nota">Confianza: probabilidad de la clase elegida, sin calibrar.</p>
        </div>
        <div className="panel">
          <p className="etiqueta">Por día de la semana</p>
          {semana.map((s) => <Barra key={s.nombre} nombre={s.nombre} valor={tasa(s.v)} detalle={`n=${s.v.length}`} />)}
          <p className="nota">Con tan pocas sesiones por grupo, las diferencias pueden ser azar.</p>
        </div>
      </section>

        </details>
      </section>
    </>
  );
}
