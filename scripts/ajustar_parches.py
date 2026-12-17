#!/usr/bin/env python3
"""Ajusta tipos de parche tras gmshToFoam (todo llega como patch).

frenteFondo pasa a empty (calculo 2D, una celda en z) y nariz a wall.
Uso: python3 ajustar_parches.py <caso>. Devuelve: nada; reescribe
constant/polyMesh/boundary y falla si un parche no aparece una vez.
"""
import pathlib
import re
import sys


def ajustar(caso):
    """Cambia los tipos de frenteFondo y nariz en el archivo boundary.

    Parametros: caso = ruta del caso. Devuelve: nada.
    """
    ruta = pathlib.Path(caso) / "constant/polyMesh/boundary"
    texto = ruta.read_text()
    for parche, tipo in (("frenteFondo", "empty"), ("nariz", "wall")):
        patron = re.compile(r"(" + parche + r"\s*\{\s*type\s+)patch(\s*;)")
        texto, n = patron.subn(r"\1" + tipo + r"\2", texto)
        if n != 1:
            raise SystemExit(f"{parche} no encontrado una vez en {ruta}")
        print(parche, "->", tipo)
    ruta.write_text(texto)


if __name__ == "__main__":
    ajustar(sys.argv[1])
