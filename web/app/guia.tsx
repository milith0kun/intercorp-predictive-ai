import datos from "../datos/historico.json";
import { Titulo } from "./historico.tsx";

const corta = (f: string) => new Date(`${f}T00:00:00Z`).toLocaleDateString("es-PE", { month: "short", year: "numeric", timeZone: "UTC" });
const dolares = (v: number) => `US$ ${Math.round(v).toLocaleString("es-PE")}`;

/** De cada 100 veces que el modelo dijo `clase`, cuántas ocurrió. */
const deCien = (clase: string) => {
  const v = datos.filter((d) => d.modelo === clase);
  return { n: v.length, k: Math.round((100 * v.filter((d) => d.real === clase).length) / v.length) };
};

export function QueHago({ senal }: { senal?: string }) {
  const hoy = senal ? deCien(senal) : null;
  const frase: Record<string, string> = { Sube: "el precio suba", Estable: "el precio casi no se mueva", Baja: "el precio baje" };
  return (
    <section id="guia">
      <Titulo paso="2" pregunta="No entiendo de bolsa. ¿Qué hago con esto?" respuesta="No compres ni vendas solo porque lo diga el modelo: se equivoca la mitad de las veces." />
      <div className="cifras">
        {senal && hoy && (
          <div className="panel">
            <p className="etiqueta">Qué significa «{senal}»</p>
            <p>El modelo cree que lo más probable es que {frase[senal]}. En la prueba, cuando dijo «{senal}», ocurrió <strong>{hoy.k} de cada 100 veces</strong>.</p>
          </div>
        )}
        <div className="panel">
          <p className="etiqueta">Qué no significa</p>
          <p>No es una orden de compra o venta, no dice cuánto subirá o bajará y no conoce tu situación ni las noticias del día.</p>
        </div>
        <div className="panel">
          <p className="etiqueta">Cuándo ya no sirve</p>
          <p>La predicción es para una sola sesión. Si esa sesión ya abrió, es historia.</p>
        </div>
      </div>
      <div className="panel">
        <p className="etiqueta">Antes de poner dinero en cualquier acción</p>
        <ol className="lista">
          <li><strong>Usa solo dinero que no vayas a necesitar</strong> y que aceptes perder en parte.</li>
          <li><strong>Pregunta las comisiones</strong> a una sociedad agente de bolsa autorizada por la SMV, con su monto mínimo por operación.</li>
          <li><strong>No pongas todo en una sola empresa.</strong></li>
          <li><strong>Practica primero sin dinero:</strong> anota la señal cada día y compárala con lo que pasa.</li>
          <li><strong>Si tienes dudas, consulta a un asesor autorizado.</strong> Esta página es un proyecto académico.</li>
        </ol>
      </div>
      <details>
        <summary>Palabras que aparecen en esta página</summary>
        <dl className="panel">
          <dt>Acción</dt><dd>Una parte pequeña de una empresa. Su precio cambia según compras y ventas.</dd>
          <dt>Sesión</dt><dd>Un día en que la bolsa opera.</dd>
          <dt>Apertura y cierre</dt><dd>El primer y el último precio de la sesión.</dd>
          <dt>Sube, Estable, Baja</dt><dd>Sube: más de +0,55 %. Baja: menos de −0,50 %. Estable: entre ambos.</dd>
          <dt>Comisión</dt><dd>Lo que se paga al intermediario cada vez que compras o vendes.</dd>
          <dt>Regla de Nueva York</dt><dd>Comparar el precio de la acción en Nueva York con el de Lima, sin ningún modelo.</dd>
        </dl>
      </details>
    </section>
  );
}

const COSTOS = [0, 0.002, 0.005];

export function Dinero() {
  const compras = datos.filter((d) => d.modelo === "Sube" && d.intradia !== null);
  const seguir = (costo: number) => {
    let m = 1000;
    return datos.map((d) => (m *= d.modelo === "Sube" && d.intradia !== null ? (1 + d.intradia) * (1 - costo) ** 2 : 1));
  };
  const primero = datos[0];
  const base = primero.cierre! / (1 + primero.cambio!);
  let ultimo = 1000;
  const mantener = datos.map((d) => (ultimo = d.cierre === null ? ultimo : (1000 * d.cierre) / base));
  const curvas = COSTOS.map(seguir);
  const finales = curvas.map((c) => c.at(-1)!);
  const series = [
    { nombre: "Comprar una vez y esperar", clase: "regla", v: mantener },
    { nombre: "Seguir al modelo, sin comisiones", clase: "modelo", v: curvas[0] },
    { nombre: "Seguir al modelo, 0,5 % de costo", clase: "costo", v: curvas[2] },
  ];
  const max = Math.ceil(Math.max(...series.flatMap((s) => s.v)) / 500) * 500;
  const x = (i: number) => 50 + (i * 580) / (datos.length - 1);
  const y = (v: number) => 190 - (v / max) * 175;
  const filas = [
    ["Comprar al inicio y no hacer nada más", mantener.at(-1)!],
    ["Seguir al modelo, sin comisiones", finales[0]],
    ["Seguir al modelo, costo de 0,2 % por compra y por venta", finales[1]],
    ["Seguir al modelo, costo de 0,5 % por compra y por venta", finales[2]],
  ] as const;

  return (
    <section id="dinero">
      <Titulo paso="3" pregunta="¿Y si hubiera invertido US$ 1000 siguiéndolo?" respuesta={`Habría terminado con ${dolares(finales[0])} aun sin pagar comisiones. Comprando una vez y esperando: ${dolares(mantener.at(-1)!)}.`} />
      <div className="cifras pares">
        {filas.map(([nombre, v]) => (
          <div className="panel" key={nombre}>
            <p className="nota">{nombre}</p>
            <p className="cifra">{dolares(v)}</p>
            <p className={v >= 1000 ? "ganancia" : "perdida"}>{v >= 1000 ? "▲ ganó" : "▼ perdió"} {dolares(Math.abs(v - 1000))}</p>
          </div>
        ))}
      </div>
      <div className="panel">
        <div className="leyenda">{series.map((s) => <span key={s.nombre}><b className={`muestra ${s.clase}`} /> {s.nombre}</span>)}</div>
        <svg viewBox="0 0 640 210" role="img" aria-label="Evolución de US$ 1000 con cada forma de invertir">
          {[0, 0.25, 0.5, 0.75, 1].map((k) => (
            <g key={k}>
              <line x1="50" x2="630" y1={y(k * max)} y2={y(k * max)} className="rejilla" />
              <text x="44" y={y(k * max) + 3} textAnchor="end">{Math.round(k * max)}</text>
            </g>
          ))}
          <line x1="50" x2="630" y1={y(1000)} y2={y(1000)} className="azar" />
          {series.map((s) => (
            <polyline key={s.nombre} className={`serie ${s.clase}`} points={s.v.map((v, i) => `${x(i)},${y(v)}`).join(" ")}>
              <title>{`${s.nombre}: termina en ${dolares(s.v.at(-1)!)}`}</title>
            </polyline>
          ))}
          <text x="50" y="207">{corta(datos[0].fecha)}</text>
          <text x="630" y="207" textAnchor="end">{corta(datos.at(-1)!.fecha)}</text>
        </svg>
        <p className="nota">La línea punteada es tu dinero inicial.</p>
      </div>
      <div className="panel separado">
        <p><strong>¿Por qué pierde si acierta más que al azar?</strong> Gran parte del movimiento ya ocurre antes de que puedas comprar: el precio abre ajustado a lo que pasó en Nueva York. Además, cada compra y venta cuesta dinero.</p>
        <p className="nota">Supuestos: {compras.length} operaciones; se compra al precio de apertura cuando el modelo dice «Sube» y se vende al cierre del mismo día. Los costos son escenarios de ejemplo, no la tarifa de un intermediario. No incluye dividendos, impuestos ni la falta de compradores o vendedores. Un solo periodo: lo que pasó no indica lo que pasará.</p>
      </div>
    </section>
  );
}
