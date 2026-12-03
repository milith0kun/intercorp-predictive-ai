// Genera datos/historico.json con la prueba histórica (predicciones walk-forward del notebook).
// Uso (en web/): node scripts/historico.ts
import { readFileSync, writeFileSync } from "node:fs";
import { calcularVariables } from "../lib/variables.ts";

function csv(ruta: string) {
  const [cabecera, ...lineas] = readFileSync(ruta, "utf8").trim().split(/\r?\n/);
  const nombres = cabecera.split(",");
  return lineas.map((l) => Object.fromEntries(l.split(",").map((v, i) => [nombres[i], v])));
}
const num = (v: string) => (v === "" ? Number.NaN : Number(v));

const bvl = csv("../data/processed/bvl.csv").filter((f) => f.nemonico === "IFS").map((f) => ({
  date: f.date, open: num(f.open), high: num(f.high), low: num(f.low), close: num(f.close),
  average: num(f.average), quantity: num(f.quantity), amountUsd: num(f.amount_usd),
}));
const ny = csv("../data/processed/yahoo.csv").filter((f) => f.ticker === "IFS")
  .map((f) => ({ date: f.date, close: num(f.close), volume: num(f.volume) }));
const { fechas, cierre, variables } = calcularVariables(bvl, ny);

const dias = csv("../results/predicciones.csv").filter((f) => f.periodo === "prueba").map((f) => {
  const t = fechas.indexOf(f.fecha_decision);
  const b = Math.round(variables.brecha[t] * 1e10) / 1e10;
  const p = [num(f.p_sube), num(f.p_estable), num(f.p_baja)];
  return {
    fecha: f.sesion_predicha,
    real: f.real,
    modelo: f.prediccion,
    regla: b > 0.0055 ? "Sube" : b < -0.005 ? "Baja" : "Estable",
    confianza: Math.max(...p),
    // lo que sí se puede operar: comprar en la apertura y vender al cierre de la sesión predicha
    intradia: bvl.find((b) => b.date === f.sesion_predicha)!.open > 0 ? cierre[t + 1] / bvl.find((b) => b.date === f.sesion_predicha)!.open - 1 : null,
    cierre: cierre[t + 1],
    cambio: cierre[t + 1] / cierre[t] - 1,
  };
});
writeFileSync("datos/historico.json", JSON.stringify(dias));
const ok = (c: "modelo" | "regla") => dias.filter((d) => d[c] === d.real).length;
console.log(dias.length, "sesiones | aciertos modelo", ok("modelo"), "| regla", ok("regla"));
