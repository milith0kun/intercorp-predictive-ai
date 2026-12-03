// Compara variables y probabilidades de la app con las del modelo original de Python.
// Uso (en web/): npm run paridad
import { readFileSync } from "node:fs";
import { predecir, preproceso } from "../lib/modelo.ts";
import { calcularVariables, type FilaBvl, type FilaNy } from "../lib/variables.ts";

function csv(ruta: string) {
  const [cabecera, ...lineas] = readFileSync(ruta, "utf8").trim().split(/\r?\n/);
  const nombres = cabecera.split(",");
  return lineas.map((l) => Object.fromEntries(l.split(",").map((v, i) => [nombres[i], v])));
}
const num = (v: string) => (v === "" ? Number.NaN : Number(v));

const bvl: FilaBvl[] = csv("../data/processed/bvl.csv")
  .filter((f) => f.nemonico === "IFS")
  .map((f) => ({
    date: f.date, open: num(f.open), high: num(f.high), low: num(f.low), close: num(f.close),
    average: num(f.average), quantity: num(f.quantity), amountUsd: num(f.amount_usd),
  }));
const ny: FilaNy[] = csv("../data/processed/yahoo.csv")
  .filter((f) => f.ticker === "IFS")
  .map((f) => ({ date: f.date, close: num(f.close), volume: num(f.volume) }));

const { fechas, variables } = calcularVariables(bvl, ny);
const ref = JSON.parse(readFileSync("modelo/paridad.json", "utf8")) as {
  fechas: string[]; x: (number | null)[][]; probabilidades: number[][];
};

let maxVariable = 0, peorVariable = "", maxProba = 0, clasesDistintas = 0;
for (let i = 0; i < ref.fechas.length; i++) {
  const t = fechas.indexOf(ref.fechas[i]);
  const x = preproceso.columnas.map((c) => variables[c][t]);
  preproceso.columnas.forEach((c, j) => {
    const a = ref.x[i][j];
    const d = a === null || Number.isNaN(x[j])
      ? (a === null && Number.isNaN(x[j]) ? 0 : Infinity)
      : Math.abs(a - x[j]) / Math.max(1, Math.abs(a));
    if (d > maxVariable) { maxVariable = d; peorVariable = `${c} ${ref.fechas[i]} (${a} / ${x[j]})`; }
  });
  const p = await predecir(x);
  const q = ref.probabilidades[i];
  maxProba = Math.max(maxProba, ...p.map((v, k) => Math.abs(v - q[k])));
  if (p.indexOf(Math.max(...p)) !== q.indexOf(Math.max(...q))) clasesDistintas++;
}
console.log(`sesiones comparadas: ${ref.fechas.length}`);
console.log(`diferencia máxima en variables: ${maxVariable.toExponential(2)} ${peorVariable}`);
console.log(`diferencia máxima en probabilidades: ${maxProba.toFixed(6)}`);
console.log(`clases distintas: ${clasesDistintas}`);
if (maxVariable > 1e-6 || maxProba > 0.005 || clasesDistintas > 0) process.exit(1);
