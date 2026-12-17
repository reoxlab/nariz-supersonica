#!/usr/bin/env python3
"""Mide las cifras del video desde los campos OpenFOAM ya calculados.

Lee el ultimo tiempo de cada caso (centros de celda reconstruidos desde
la malla), el historial de fuerzas y calcula: coeficiente de arrastre
de presion Cd (area frontal D x envergadura), presion maxima junto a la
nariz, angulo de la onda oblicua de la puntiaguda frente a la teoria
theta-beta-Mach, distancia de desprendimiento del choque de la roma y
perfil de Mach sobre el eje. Escribe resultados/resultados.json y
resultados/campos.npz (rejillas para el render). Unidades SI.
"""
import json
import math
import pathlib
import re

import numpy as np
from scipy.interpolate import NearestNDInterpolator

BASE = pathlib.Path(__file__).resolve().parent.parent
P_INF, T_INF, MACH = 101325.0, 288.0, 2.0
R_GAS = 8314.0 / 28.96
GAMMA = 1005.0 / (1005.0 - R_GAS)
A_INF = math.sqrt(GAMMA * R_GAS * T_INF)
U_INF = MACH * A_INF
RHO_INF = P_INF / (R_GAS * T_INF)
Q_INF = 0.5 * RHO_INF * U_INF ** 2          # presion dinamica [Pa]
AREA_REF = 0.10 * 0.01                       # frontal x envergadura [m2]


def extraer_lista(texto, marca):
    """Extrae el cuerpo de la lista que sigue a una marca con conteo.

    Parametros: texto completo y marca (p. ej. 'internalField').
    Devuelve: (conteo, cuerpo entre parentesis de la lista).
    """
    resto = texto[texto.index(marca):]
    m = re.search(r"(\d+)\s*\(", resto)
    conteo = int(m.group(1))
    ini = m.end()  # justo tras el parentesis de apertura
    nivel = 1
    i = ini
    while nivel:
        if resto[i] == "(":
            nivel += 1
        elif resto[i] == ")":
            nivel -= 1
        i += 1
    return conteo, resto[ini:i - 1]


def leer_lista(ruta, es_vector=False):
    """Lee la lista interna no uniforme de un campo OpenFOAM ASCII.

    Parametros: ruta del archivo; es_vector si cada entrada es (x y z).
    Devuelve: arreglo numpy (n,) o (n, 3).
    """
    texto = ruta.read_text()
    if "nonuniform" not in texto.split("boundaryField")[0]:
        raise ValueError(f"campo uniforme inesperado en {ruta}")
    conteo, cuerpo = extraer_lista(texto, "internalField")
    if es_vector:
        tripletas = re.findall(r"\(([^)]+)\)", cuerpo)
        datos = np.array([[float(v) for v in t.split()] for t in tripletas])
    else:
        datos = np.array([float(v) for v in cuerpo.split()])
    assert len(datos) == conteo, (ruta, len(datos), conteo)
    return datos


def leer_malla_lista(ruta):
    """Lee una lista de polyMesh (points/faces/owner/neighbour).

    Parametros: ruta del archivo. Devuelve: (conteo, cuerpo).
    """
    texto = ruta.read_text()
    # La lista va tras la cabecera FoamFile: primer conteo con parentesis.
    return extraer_lista(texto, "FoamFile")


def centros_celda(caso):
    """Reconstruye los centros de celda desde puntos/caras/propietarios.

    Parametros: caso = ruta del caso. Devuelve: arreglo (n, 3) en metros.
    Aproximacion: media de los centros de cara de cada celda; basta para
    muestrear el campo en la rejilla del render (celdas ~1 mm).
    """
    malla = caso / "constant/polyMesh"
    _, cuerpo = leer_malla_lista(malla / "points")
    puntos = np.array([[float(v) for v in t.split()]
                       for t in re.findall(r"\(([^)]+)\)", cuerpo)])
    _, cuerpo = leer_malla_lista(malla / "faces")
    caras = [[int(v) for v in g.split()]
             for g in re.findall(r"\d+\(([^)]*)\)", cuerpo)]
    _, cuerpo = leer_malla_lista(malla / "owner")
    duenos = np.array([int(v) for v in cuerpo.split()])
    _, cuerpo = leer_malla_lista(malla / "neighbour")
    vecinos = np.array([int(v) for v in cuerpo.split()])
    n = int(max(duenos.max(), vecinos.max())) + 1
    suma = np.zeros((n, 3))
    cuenta = np.zeros(n)
    for i, cara in enumerate(caras):
        centro = puntos[cara].mean(axis=0)
        suma[duenos[i]] += centro
        cuenta[duenos[i]] += 1
        if i < len(vecinos):
            suma[vecinos[i]] += centro
            cuenta[vecinos[i]] += 1
    return suma / cuenta[:, None]


def tiempos(caso):
    """Lista los tiempos escritos del caso, ordenados.

    Parametros: caso = ruta. Devuelve: lista de flotantes > 0.
    """
    salida = []
    for hijo in caso.iterdir():
        try:
            t = float(hijo.name)
        except ValueError:
            continue
        if t > 0 and hijo.is_dir():
            salida.append(t)
    return sorted(salida)


def nombre_tiempo(caso, t):
    """Devuelve la carpeta cuyo nombre vale t (formato general de OF).

    Parametros: caso y tiempo buscado. Devuelve: pathlib.Path.
    """
    for hijo in caso.iterdir():
        try:
            if abs(float(hijo.name) - t) < 1e-12:
                return hijo
        except ValueError:
            continue
    raise FileNotFoundError(f"tiempo {t} no esta en {caso}")


def rejilla(centros, valores, xs, ys):
    """Muestrea un campo de celdas sobre una rejilla regular (vecino).

    Parametros: centros (n,2), valores (n,), ejes xs/ys de la rejilla.
    Devuelve: arreglo (len(ys), len(xs)).
    """
    interp = NearestNDInterpolator(centros, valores)
    xx, yy = np.meshgrid(xs, ys)
    return interp(xx, yy)


def dentro_cuerpo(caso, xs, ys):
    """Mascara booleana de la rejilla que cae dentro del cuerpo.

    Parametros: caso = 'puntiaguda'/'roma'; ejes de la rejilla.
    Devuelve: arreglo booleano (len(ys), len(xs)).
    """
    xx, yy = np.meshgrid(xs, ys)
    if caso == "puntiaguda":
        largo = 0.05 / math.tan(math.radians(15.0))
        semialtura = np.where(xx < largo, np.maximum(xx, 0.0)
                              * math.tan(math.radians(15.0)), 0.05)
        return (xx >= 0) & (np.abs(yy) <= semialtura)
    return ((xx - 0.05) ** 2 + yy ** 2 <= 0.05 ** 2) | \
        ((xx >= 0.05) & (np.abs(yy) <= 0.05))


def teoria_oblicua(mach, deflexion_grados):
    """Angulo de choque debil beta segun theta-beta-Mach.

    Parametros: Mach de entrada y deflexion en grados.
    Devuelve: beta en grados (raiz debil, la fisica en una cuna).
    """
    theta = math.radians(deflexion_grados)

    def residuo(beta):
        """Residuo de la relacion theta-beta-Mach para un beta dado."""
        mn = mach * math.sin(beta)
        num = 2 / math.tan(beta) * (mn ** 2 - 1)
        den = mach ** 2 * (GAMMA + math.cos(2 * beta)) + 2
        return math.atan(num / den) - theta

    lo, hi = math.asin(1 / mach) + 1e-6, math.radians(65)
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        if residuo(mid) > 0:
            hi = mid
        else:
            lo = mid
    return math.degrees(0.5 * (lo + hi))


def caras_parche(caso, parche="nariz"):
    """Vectores de area y celdas duenas de las caras de un parche.

    Parametros: caso = ruta; parche = nombre. Devuelve: (areas (m,3) con
    normal saliente del fluido, duenos (m,)). Se usa para integrar la
    presion sobre la nariz sin el functionObject forces (mu = 0).
    """
    malla = caso / "constant/polyMesh"
    _, cuerpo = leer_malla_lista(malla / "points")
    puntos = np.array([[float(v) for v in t.split()]
                       for t in re.findall(r"\(([^)]+)\)", cuerpo)])
    _, cuerpo = leer_malla_lista(malla / "faces")
    caras = [[int(v) for v in g.split()]
             for g in re.findall(r"\d+\(([^)]*)\)", cuerpo)]
    _, cuerpo = leer_malla_lista(malla / "owner")
    duenos_todos = np.array([int(v) for v in cuerpo.split()])
    texto = (malla / "boundary").read_text()
    bloque = re.search(parche + r"\s*\{([^}]*)\}", texto).group(1)
    n = int(re.search(r"nFaces\s+(\d+)", bloque).group(1))
    ini = int(re.search(r"startFace\s+(\d+)", bloque).group(1))
    areas = []
    for cara in caras[ini:ini + n]:
        pts = puntos[cara]
        # Vector de area por la formula del poligono (Newell).
        area = 0.5 * np.sum(np.cross(pts, np.roll(pts, -1, axis=0)), axis=0)
        areas.append(area)
    return np.array(areas), duenos_todos[ini:ini + n]


def fuerza_arrastre(caso, ts):
    """Integra (p - p_inf) sobre la nariz en cada tiempo escrito.

    Parametros: caso = ruta; ts = tiempos escritos. Devuelve:
    (Fx media del ultimo 20 % [N], serie (t, Fx)). La presion de cara se
    aproxima con la de la celda duena (celdas ~1 mm junto a la pared).
    """
    areas, duenos = caras_parche(caso)
    serie = []
    for t in ts:
        p = leer_lista(nombre_tiempo(caso, t) / "p")
        fx = float(np.sum((p[duenos] - P_INF) * areas[:, 0]))
        serie.append((t, fx))
    serie = np.array(serie)
    corte = serie[:, 0].max() * 0.8
    return float(serie[serie[:, 0] >= corte, 1].mean()), serie


def cruce(xs, valores, umbral):
    """Primer x donde valores cruza el umbral subiendo (interpolado).

    Parametros: eje xs creciente, valores y umbral. Devuelve: x o None.
    """
    for i in range(1, len(xs)):
        if valores[i - 1] < umbral <= valores[i]:
            f = (umbral - valores[i - 1]) / (valores[i] - valores[i - 1])
            return float(xs[i - 1] + f * (xs[i] - xs[i - 1]))
    return None


def main():
    """Calcula todas las cifras y guarda JSON + rejillas del render."""
    xs = np.linspace(-0.28, 0.58, 860)
    ys = np.linspace(-0.38, 0.38, 760)
    resultados = {"mach": MACH, "u_inf_m_s": U_INF, "p_inf_pa": P_INF,
                  "t_inf_k": T_INF, "rho_inf_kg_m3": RHO_INF,
                  "q_inf_pa": Q_INF, "diametro_m": 0.10,
                  "semiangulo_grados": 15.0, "casos": {}}
    rejillas = {"xs": xs, "ys": ys}
    for caso in ("puntiaguda", "roma"):
        ruta = BASE / "casos" / caso
        ts = tiempos(ruta)
        centros = centros_celda(ruta)
        datos = {}
        # Rejillas de Mach/presion/velocidad en varios tiempos (transitorio
        # para el movimiento) y el campo final completo.
        elegidos = [ts[i] for i in
                    np.linspace(0, len(ts) - 1, min(16, len(ts))).astype(int)]
        machs, presiones = [], []
        for t in elegidos:
            carpeta = nombre_tiempo(ruta, t)
            ma = leer_lista(carpeta / "Ma")
            p = leer_lista(carpeta / "p")
            machs.append(rejilla(centros[:, :2], ma, xs, ys))
            presiones.append(rejilla(centros[:, :2], p, xs, ys))
        mascara = dentro_cuerpo(caso, xs, ys)
        machs = np.array(machs)
        presiones = np.array(presiones)
        machs[:, mascara] = np.nan
        presiones[:, mascara] = np.nan
        carpeta = nombre_tiempo(ruta, ts[-1])
        u = leer_lista(carpeta / "U", es_vector=True)
        rejillas[f"{caso}_mach"] = machs.astype(np.float32)
        rejillas[f"{caso}_p"] = presiones.astype(np.float32)
        rejillas[f"{caso}_tiempos"] = np.array(elegidos)
        rejillas[f"{caso}_ux"] = rejilla(centros[:, :2], u[:, 0],
                                         xs, ys).astype(np.float32)
        rejillas[f"{caso}_uy"] = rejilla(centros[:, :2], u[:, 1],
                                         xs, ys).astype(np.float32)
        rejillas[f"{caso}_mascara"] = mascara

        fx, serie = fuerza_arrastre(ruta, ts)
        datos["celdas"] = int(len(centros))
        datos["tiempo_final_s"] = ts[-1]
        datos["fx_n"] = fx
        datos["cd"] = fx / (Q_INF * AREA_REF)
        datos["cd_serie"] = [[float(t), float(f / (Q_INF * AREA_REF))]
                             for t, f in serie[::max(1, len(serie) // 60)]]
        p_final = presiones[-1]
        cerca = (np.abs(ys)[:, None] < 0.08) & (xs[None, :] > -0.05) \
            & (xs[None, :] < 0.25)
        datos["p_max_pa"] = float(np.nanmax(np.where(cerca, p_final, np.nan)))
        # Perfil de Mach sobre el eje (y = 0), aguas arriba y la nariz.
        fila = int(np.argmin(np.abs(ys)))
        datos["perfil_eje_x_m"] = [float(v) for v in xs[::8]]
        datos["perfil_eje_mach"] = [None if np.isnan(v) else float(v)
                                    for v in machs[-1, fila, ::8]]
        resultados["casos"][caso] = datos
        print(caso, "celdas", datos["celdas"], "Cd", round(datos["cd"], 4),
              "p_max kPa", round(datos["p_max_pa"] / 1000, 1))

    # Angulo de la onda oblicua: cruce de presion media a varias alturas.
    beta_teoria = teoria_oblicua(MACH, 15.0)
    mn = MACH * math.sin(math.radians(beta_teoria))
    p2 = P_INF * (1 + 2 * GAMMA / (GAMMA + 1) * (mn ** 2 - 1))
    umbral = 0.5 * (P_INF + p2)
    p_rej = rejillas["puntiaguda_p"][-1]
    puntos = []
    for y_obj in np.linspace(0.07, 0.22, 16):
        fila = int(np.argmin(np.abs(ys - y_obj)))
        x_c = cruce(xs, np.nan_to_num(p_rej[fila], nan=0.0), umbral)
        if x_c is not None:
            puntos.append((x_c, float(ys[fila])))
    puntos = np.array(puntos)
    pendiente = np.polyfit(puntos[:, 0], puntos[:, 1], 1)[0]
    beta_medida = math.degrees(math.atan(pendiente))
    resultados["angulo_choque_grados"] = beta_medida
    resultados["angulo_choque_teoria_grados"] = beta_teoria
    resultados["p_tras_oblicua_pa"] = p2
    print("beta medida", round(beta_medida, 2), "teoria",
          round(beta_teoria, 2), "puntos", len(puntos))

    # Desprendimiento en la roma: sobre el eje, cruce de la presion media
    # entre la libre y la tras choque normal (p2/p1 = 4,5 a Mach 2).
    p_normal = P_INF * (1 + 2 * GAMMA / (GAMMA + 1) * (MACH ** 2 - 1))
    fila = int(np.argmin(np.abs(ys)))
    p_eje = np.nan_to_num(rejillas["roma_p"][-1, fila], nan=0.0)
    x_choque = cruce(xs, p_eje, 0.5 * (P_INF + p_normal))
    resultados["desprendimiento_m"] = -x_choque
    ma_eje = rejillas["roma_mach"][-1, fila]
    sub = xs[(ma_eje < 1.0) & (xs < 0)]
    resultados["bolsa_subsonica_desde_m"] = float(sub.min()) if len(sub) else None
    resultados["p_tras_normal_pa"] = p_normal
    # Presion de estancamiento teorica tras choque normal (referencia).
    p02 = p_normal * (1 + (GAMMA - 1) / 2 *
                      ((1 + (GAMMA - 1) / 2 * MACH ** 2) /
                       (GAMMA * MACH ** 2 - (GAMMA - 1) / 2))) ** \
        (GAMMA / (GAMMA - 1))
    resultados["p_estancamiento_teoria_pa"] = p02
    print("desprendimiento m", resultados["desprendimiento_m"],
          "bolsa subsonica desde", resultados["bolsa_subsonica_desde_m"])

    cd_p = resultados["casos"]["puntiaguda"]["cd"]
    cd_r = resultados["casos"]["roma"]["cd"]
    resultados["razon_cd"] = cd_r / cd_p
    print("razon Cd roma/puntiaguda", round(resultados["razon_cd"], 3))

    salida = BASE / "resultados"
    salida.mkdir(exist_ok=True)
    (salida / "resultados.json").write_text(
        json.dumps(resultados, indent=2, ensure_ascii=False))
    np.savez_compressed(salida / "campos.npz", **rejillas)
    print("guardado", salida)


if __name__ == "__main__":
    main()
