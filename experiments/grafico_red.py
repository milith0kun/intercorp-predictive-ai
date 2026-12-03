"""Dibuja la red multicapa (41-16-3) con el ejemplo del 29-05-2025 de docs/red_multicapa.md.

Uso: python -I grafico_red.py <raíz del proyecto>
"""
import re
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

raiz = Path(sys.argv[1])
md = (raiz / "docs" / "red_multicapa.md").read_text(encoding="utf-8")
entradas = re.findall(r"^\| (\d+) \| `(\w+)` \|[^|]*\| ([^|]+) \|", md, re.M)
activ = [float(v.replace(",", ".")) for v in re.findall(r"^\| h\d+ \| ([\d,]+) \|", md, re.M)]
assert len(entradas) == 41 and len(activ) == 16

fig, ax = plt.subplots(figsize=(14, 16), dpi=110)
yi, yh, yo = np.linspace(1, 0, 41), np.linspace(0.86, 0.14, 16), np.array([0.68, 0.5, 0.32])
for a in yi:
    for b in yh:
        ax.plot([0, 1], [a, b], color="#9aa7bd", lw=0.25, alpha=0.35, zorder=1)
for a in yh:
    for b in yo:
        ax.plot([1, 1.8], [a, b], color="#5b6b8c", lw=0.7, alpha=0.5, zorder=1)
ny = [n.startswith(("brecha", "nyse")) for _, n, _ in entradas]
ax.scatter(np.zeros(41), yi, s=130, c=["#e0661f" if v else "#257de0" for v in ny], zorder=2)
for (k, nombre, valor), y in zip(entradas, yi):
    ax.text(-0.04, y, f"{nombre} = {valor.strip()}", ha="right", va="center", fontsize=9)
ax.scatter(np.ones(16), yh, s=620, c=activ, cmap="Blues", vmin=-0.15, vmax=0.8, edgecolors="#14213d", zorder=2)
for i, (v, y) in enumerate(zip(activ, yh)):
    ax.text(1, y, f"h{i + 1}", ha="center", va="center", fontsize=8, color="white" if v > 0.4 else "#14213d", zorder=3)
for nombre, p, y in zip(["Sube", "Estable", "Baja"], ["28,1 %", "40,7 %", "31,2 %"], yo):
    gana = nombre == "Estable"
    ax.scatter(1.8, y, s=2600, c="#257de0" if gana else "#d9dee8", edgecolors="#14213d", zorder=2)
    ax.text(1.9, y, f"{nombre}\n{p}", ha="left", va="center", fontsize=15, fontweight="bold" if gana else "normal")
for x, t in [(0, "ENTRADA\n41 variables"), (1, "CAPA OCULTA\n16 neuronas (ReLU)"), (1.8, "SALIDA\n3 clases (softmax)")]:
    ax.text(x, 1.045, t, ha="center", va="bottom", fontsize=12, fontweight="bold")
ax.text(0.9, -0.04, "Ejemplo: sesión del 29-05-2025 · predijo Estable y fue Estable · naranja: variables de Nueva York\n"
        "Red probada en validación; no forma parte del modelo entregado", ha="center", va="top", fontsize=11)
ax.set_xlim(-0.75, 2.2)
ax.set_ylim(-0.09, 1.1)
ax.axis("off")
fig.savefig(raiz / "docs" / "img" / "red_multicapa.png", bbox_inches="tight", facecolor="white")
