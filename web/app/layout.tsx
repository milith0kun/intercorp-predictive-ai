import { Fraunces, IBM_Plex_Sans } from "next/font/google";
import type { ReactNode } from "react";
import "./estilos.css";

const titulos = Fraunces({ subsets: ["latin"], variable: "--f-titulo" });
const texto = IBM_Plex_Sans({ subsets: ["latin"], weight: ["400", "600", "700"], variable: "--f-texto" });

export const metadata = { title: "IFS en vivo", description: "Predicciones frente a la BVL" };

export default function Layout({ children }: { children: ReactNode }) {
  return (
    <html lang="es" className={`${titulos.variable} ${texto.variable}`}>
      <body>{children}</body>
    </html>
  );
}
