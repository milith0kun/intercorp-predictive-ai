// Descarga de IFS: Bolsa de Valores de Lima y Nueva York (Yahoo, sin vía oficial).
import type { FilaBvl, FilaNy } from "./variables.ts";

const CABECERAS = { "User-Agent": "research-client/1.0", Accept: "application/json" };

const fechaEn = (zona: string, d = new Date()) =>
  new Intl.DateTimeFormat("en-CA", { timeZone: zona }).format(d);
const horaLima = () =>
  Number(new Intl.DateTimeFormat("en-GB", { timeZone: "America/Lima", hour: "2-digit", hourCycle: "h23" }).format(new Date()));

/** La sesión de hoy solo vale cuando ya cerró (desde las 18:00 de Lima). */
const cerrada = (fecha: string) => {
  const hoy = fechaEn("America/Lima");
  return fecha < hoy || (fecha === hoy && horaLima() >= 18);
};

async function json(url: string) {
  const r = await fetch(url, { headers: CABECERAS, cache: "no-store", signal: AbortSignal.timeout(60_000) });
  if (!r.ok) throw new Error(`${new URL(url).host} respondió ${r.status}`);
  return r.json();
}

export async function descargarBvl(): Promise<FilaBvl[]> {
  const manana = fechaEn("America/Lima", new Date(Date.now() + 86_400_000));
  // los extremos del rango son excluyentes
  const datos = (await json(
    `https://dataondemand.bvl.com.pe/v1/issuers/stock/IFS?startDate=2011-12-31&endDate=${manana}`,
  )) as Record<string, any>[];
  const num = (v: unknown) => (v === null || v === undefined || v === "" ? Number.NaN : Number(v));
  const filas = datos
    .map((f) => ({
      date: String(f.date).slice(0, 10), open: num(f.open), high: num(f.high), low: num(f.low),
      close: num(f.close), average: num(f.average), quantity: num(f.quantityNegotiated),
      amountUsd: num(f.dollarAmountNegotiated),
    }))
    .filter((f) => f.date >= "2012-01-01" && cerrada(f.date));
  if (filas.length < 3000) throw new Error(`la BVL devolvió solo ${filas.length} filas`);
  return filas;
}

export async function descargarNy(): Promise<FilaNy[]> {
  const hasta = Math.floor(Date.now() / 1000) + 86_400;
  const r = (await json(
    `https://query1.finance.yahoo.com/v8/finance/chart/IFS?period1=1546300800&period2=${hasta}&interval=1d`,
  )) as any;
  const serie = r.chart.result[0];
  const q = serie.indicators.quote[0];
  const filas = (serie.timestamp as number[])
    .map((t, i) => ({
      date: fechaEn("America/New_York", new Date(t * 1000)),
      close: q.close[i] ?? Number.NaN,
      volume: q.volume[i] ?? Number.NaN,
    }))
    .filter((f) => cerrada(f.date));
  if (filas.length < 1500) throw new Error(`Yahoo devolvió solo ${filas.length} filas`);
  return filas;
}
