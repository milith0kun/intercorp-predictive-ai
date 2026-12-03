"""Genera notebooks/IFS_prediccion_colab.ipynb a partir de ifs_prediccion_colab.py.

Uso:
    .venv\\Scripts\\python.exe -I src\\notebook\\construir.py              # solo genera
    .venv\\Scripts\\python.exe -I src\\notebook\\construir.py --ejecutar   # genera y ejecuta
"""

import re
import sys
from pathlib import Path

import nbformat

RAIZ = Path(__file__).resolve().parents[2]
FUENTE = Path(__file__).with_name("ifs_prediccion_colab.py")
DESTINO = RAIZ / "notebooks" / "IFS_prediccion_colab.ipynb"


def celdas(texto: str) -> list:
    resultado = []
    for bloque in re.split(r"(?m)^# %%", texto)[1:]:
        cabecera, _, cuerpo = bloque.partition("\n")
        cuerpo = cuerpo.strip("\n")
        if cabecera.strip() == "[markdown]":
            lineas = [re.sub(r"^# ?", "", linea) for linea in cuerpo.split("\n")]
            resultado.append(nbformat.v4.new_markdown_cell("\n".join(lineas)))
        else:
            resultado.append(nbformat.v4.new_code_cell(cuerpo))
    return resultado


def main() -> None:
    nb = nbformat.v4.new_notebook(
        cells=celdas(FUENTE.read_text(encoding="utf-8")),
        metadata={"kernelspec": {"name": "python3", "display_name": "Python 3", "language": "python"},
                  "language_info": {"name": "python"},
                  "colab": {"provenance": [], "toc_visible": True}})
    DESTINO.parent.mkdir(parents=True, exist_ok=True)
    if "--ejecutar" in sys.argv:
        from nbclient import NotebookClient

        cliente = NotebookClient(nb, timeout=3600, kernel_name="python3",
                                 resources={"metadata": {"path": str(DESTINO.parent)}})
        cliente.execute()
    nbformat.validate(nb)
    nbformat.write(nb, DESTINO)
    print(f"{DESTINO.relative_to(RAIZ)}: {len(nb.cells)} celdas")


if __name__ == "__main__":
    main()
