// Ensamble por voto: aplica el preproceso de cada miembro, ejecuta los ONNX y promedia.
import { readFileSync } from "node:fs";
import path from "node:path";
import * as ort from "onnxruntime-node";

const carpeta = path.join(process.cwd(), "modelo");

export const preproceso = JSON.parse(readFileSync(path.join(carpeta, "preproceso.json"), "utf8")) as {
  columnas: string[];
  clases: string[];
  logistica: { medianas: number[]; indicadores: number[]; media: number[]; escala: number[]; recorte: number };
  bosque: { relleno: number };
  entrenado_hasta: string;
};

let sesiones: Promise<ort.InferenceSession[]> | undefined;
const cargar = () =>
  (sesiones ??= Promise.all(
    ["lr", "rf", "xgb", "lgbm"].map((n) => ort.InferenceSession.create(path.join(carpeta, `${n}.onnx`))),
  ));

function paraLogistica(x: number[]): number[] {
  const p = preproceso.logistica;
  const lleno = x.map((v, i) => (Number.isNaN(v) ? p.medianas[i] : v));
  const z = [...lleno, ...p.indicadores.map((i) => (Number.isNaN(x[i]) ? 1 : 0))];
  return z.map((v, i) => Math.min(p.recorte, Math.max(-p.recorte, (v - p.media[i]) / p.escala[i])));
}

/** x: las 41 variables en el orden de preproceso.columnas (NaN = sin dato). */
export async function predecir(x: number[]): Promise<number[]> {
  const modelos = await cargar();
  const entradas = [
    paraLogistica(x),
    x.map((v) => (Number.isNaN(v) ? preproceso.bosque.relleno : v)),
    x,
    x,
  ];
  const suma = [0, 0, 0];
  for (let m = 0; m < modelos.length; m++) {
    const s = modelos[m];
    const tensor = new ort.Tensor("float32", Float32Array.from(entradas[m]), [1, entradas[m].length]);
    const salida = await s.run({ [s.inputNames[0]]: tensor }, [s.outputNames[1]]);
    const probas = salida[s.outputNames[1]].data as Float32Array;
    for (let k = 0; k < 3; k++) suma[k] += probas[k] / modelos.length;
  }
  return suma;
}
