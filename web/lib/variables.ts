// Las 41 variables del modelo, con las mismas definiciones que el notebook (pandas).
// `npm run paridad` comprueba que coinciden.

export type FilaBvl = {
  date: string; open: number; high: number; low: number; close: number;
  average: number; quantity: number; amountUsd: number;
};
export type FilaNy = { date: string; close: number; volume: number };

type S = number[];
const N = Number.NaN;
const hay = (v: number) => !Number.isNaN(v);

const desplazar = (s: S, k: number): S => s.map((_, i) => (i >= k ? s[i - k] : N));
const op = (a: S, b: S, f: (x: number, y: number) => number): S => a.map((x, i) => f(x, b[i]));
const razon = (a: S, b: S): S => op(a, b, (x, y) => x / y - 1);
const rellenar = (s: S): S => { let u = N; return s.map((v) => (hay(v) ? (u = v) : u)); };

function movil(s: S, w: number, f: (v: number[]) => number, minimo = w): S {
  return s.map((_, i) => {
    const v = s.slice(Math.max(0, i - w + 1), i + 1).filter(hay);
    return v.length >= minimo ? f(v) : N;
  });
}
const media = (v: number[]) => v.reduce((a, b) => a + b, 0) / v.length;
const desviacion = (v: number[]) => {
  const m = media(v);
  return Math.sqrt(v.reduce((a, b) => a + (b - m) ** 2, 0) / (v.length - 1));
};

/** Equivale a ewm(alpha, adjust=False).mean() sin huecos intermedios. */
function exponencial(s: S, alfa: number): S {
  let m = N;
  return s.map((v) => {
    if (hay(v)) m = hay(m) ? (1 - alfa) * m + alfa * v : v;
    return m;
  });
}

/** Último dato de Nueva York con fecha <= cada sesión de Lima. */
function alinear(cal: string[], serie: Map<string, number>): S {
  const fechas = [...serie.keys()].sort();
  let j = 0;
  let ultimo = N;
  return cal.map((d) => {
    while (j < fechas.length && fechas[j] <= d) {
      const v = serie.get(fechas[j++])!;
      if (hay(v)) ultimo = v;
    }
    return ultimo;
  });
}

export function calcularVariables(bvl: FilaBvl[], ny: FilaNy[]) {
  const filas = [...bvl].sort((a, b) => a.date.localeCompare(b.date));
  const cal = filas.map((f) => f.date);
  const c = filas.map((f) => (f.close > 0 ? f.close : N));
  const cf = rellenar(c);
  const r1 = razon(cf, desplazar(cf, 1));
  const x: Record<string, S> = {};

  for (let k = 0; k < 5; k++) x[`ret_1_rez${k}`] = desplazar(r1, k);
  for (const k of [2, 3, 5, 10, 20]) x[`ret_${k}`] = razon(cf, desplazar(cf, k));
  for (const s of [5, 10, 20, 50]) x[`ema_${s}`] = razon(cf, exponencial(cf, 2 / (s + 1)));

  const logs = cf.map(Math.log);
  const lr = op(logs, desplazar(logs, 1), (a, b) => a - b);
  for (const j of [1, 2, 3]) {
    const w = 2 ** j, h = 2 ** (j - 1);
    const mitad = movil(lr, h, media);
    x[`haar_a${j}`] = movil(lr, w, media);
    x[`haar_d${j}`] = op(mitad, desplazar(mitad, h), (a, b) => (a - b) / 2);
  }

  const delta = op(cf, desplazar(cf, 1), (a, b) => a - b);
  const sube = exponencial(delta.map((d) => (hay(d) ? Math.max(d, 0) : N)), 1 / 14);
  const cae = exponencial(delta.map((d) => (hay(d) ? Math.max(-d, 0) : N)), 1 / 14);
  x.rsi_14 = op(sube, cae, (a, b) => (a + b > 0 ? (100 * a) / (a + b) : 50));
  for (const k of [5, 10, 20]) x[`volatilidad_${k}`] = movil(r1, k, desviacion);

  const cantidad = filas.map((f) => (hay(f.quantity) ? f.quantity : 0));
  const media20 = movil(cantidad, 20, media).map((v) => (v === 0 ? N : v));
  const alto = filas.map((f, i) => (hay(c[i]) ? f.high : N));
  const bajo = filas.map((f, i) => (hay(c[i]) ? f.low : N));
  const promedio = filas.map((f) => (f.average > 0 ? f.average : N));
  const apertura = filas.map((f) => (f.open > 0 ? f.open : N));
  x.volumen_rel = op(cantidad, media20, (a, b) => a / b);
  x.volumen_5_20 = op(movil(cantidad, 5, media), media20, (a, b) => a / b);
  x.log_monto = filas.map((f) => Math.log1p(hay(f.amountUsd) ? f.amountUsd : 0));
  x.rango = c.map((v, i) => (alto[i] - bajo[i]) / v);
  x.posicion_rango = c.map((v, i) => {
    if (!hay(v)) return N;
    const ancho = alto[i] - bajo[i];
    const p = ancho === 0 ? N : (v - bajo[i]) / ancho;
    return hay(p) ? p : 0.5;
  });
  x.cierre_vs_promedio = razon(c, promedio);
  x.cierre_vs_apertura = razon(c, apertura);
  x.sin_precio = c.map((v) => (hay(v) ? 0 : 1));
  let dias = 0;
  x.dias_sin_precio = c.map((v) => (dias = hay(v) ? 0 : dias + 1));

  x.dia_semana = cal.map((d) => (new Date(`${d}T00:00:00Z`).getUTCDay() + 6) % 7);
  x.mes = cal.map((d) => Number(d.slice(5, 7)));

  const precioNy = alinear(cal, new Map(ny.map((f) => [f.date, f.close])));
  const volNy = alinear(cal, new Map(ny.map((f) => [f.date, f.volume])));
  const brecha = razon(precioNy, cf).map((v, i) => (hay(precioNy[i]) ? v : N));
  x.brecha = brecha;
  x.brecha_rez1 = desplazar(brecha, 1);
  x.brecha_vs_media20 = op(brecha, movil(brecha, 20, media, 5), (a, b) => a - b);
  x.nyse_ret1 = razon(precioNy, desplazar(precioNy, 1));
  x.nyse_ret5 = razon(precioNy, desplazar(precioNy, 5));
  x.nyse_volumen_rel = op(volNy, movil(volNy, 20, media), (a, b) => a / b);

  for (const k of Object.keys(x)) x[k] = x[k].map((v) => (Number.isFinite(v) ? v : N));
  return { fechas: cal, cierre: c, variables: x };
}
