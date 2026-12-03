import type { ReactNode } from "react";
import "./estilos.css";

export const metadata = { title: "IFS en vivo", description: "Predicciones frente a la BVL" };

export default function Layout({ children }: { children: ReactNode }) {
  return (
    <html lang="es">
      <body>{children}</body>
    </html>
  );
}
