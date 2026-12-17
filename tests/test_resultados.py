#!/usr/bin/env python3
"""Pruebas de las cifras medidas y de la teoria theta-beta-Mach.

Se corren con python3 -m pytest tests/ o directamente. No necesitan
OpenFOAM: leen resultados/resultados.json ya calculado en HAL.
"""
import json
import math
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parent.parent / "scripts"))
from analizar import teoria_oblicua  # noqa: E402

BASE = pathlib.Path(__file__).parent.parent
RES = json.loads((BASE / "resultados/resultados.json").read_text())


def test_teoria_oblicua_mach2_15():
    """Beta debil a Mach 2 y deflexion 15 grados: unos 45,3 grados."""
    beta = teoria_oblicua(2.0, 15.0)
    assert 44.5 < beta < 46.0, beta


def test_angulo_medido_cerca_de_teoria():
    """El angulo medido en la simulacion queda a menos de 3 grados."""
    dif = abs(RES["angulo_choque_grados"]
              - RES["angulo_choque_teoria_grados"])
    assert dif < 3.0, dif


def test_roma_arrastra_mucho_mas():
    """Cd de la roma al menos 2,5 veces el de la puntiaguda."""
    assert RES["razon_cd"] > 2.5, RES["razon_cd"]
    assert 0.10 < RES["casos"]["puntiaguda"]["cd"] < 0.45
    assert 0.5 < RES["casos"]["roma"]["cd"] < 1.6


def test_desprendimiento_positivo_y_chico():
    """El choque de la roma se despega entre 0,3 y 9 cm de la punta."""
    assert 0.003 < RES["desprendimiento_m"] < 0.09


def test_presion_estancamiento_roma():
    """p_max de la roma cerca de la teorica tras choque normal (±25 %)."""
    medida = RES["casos"]["roma"]["p_max_pa"]
    teoria = RES["p_estancamiento_teoria_pa"]
    assert abs(medida - teoria) / teoria < 0.25, (medida, teoria)
    # Y muy por encima de la puntiaguda.
    assert medida > 2 * RES["casos"]["puntiaguda"]["p_max_pa"]


def test_cd_estable_al_final():
    """Cd del ultimo tiempo a menos del 5 % de la media final."""
    for caso in ("puntiaguda", "roma"):
        serie = RES["casos"][caso]["cd_serie"]
        ultimo = serie[-1][1]
        media = RES["casos"][caso]["cd"]
        assert abs(ultimo - media) / media < 0.05, (caso, ultimo, media)


if __name__ == "__main__":
    for nombre, fn in sorted(globals().items()):
        if nombre.startswith("test_"):
            fn()
            print("ok", nombre)
    print("todas las pruebas en verde")
