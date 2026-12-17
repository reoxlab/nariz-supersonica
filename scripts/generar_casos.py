#!/usr/bin/env python3
"""Genera los dos casos OpenFOAM de nariz-supersonica (puntiaguda y roma).

Mismo cuerpo de diametro 0,10 m y mismo flujo Mach 2,0; solo cambia la
nariz: cuna de semiangulo 15 grados frente a semicirculo de radio 0,05 m.
Solver: foamRun -solver shockFluid (en OpenFOAM 14 sustituye a
rhoCentralFoam, mismo esquema central de Kurganov-Tadmor). Flujo de
Euler (mu = 0): se mide el arrastre de presion, que es el efecto del
choque; no hay friccion viscosa. Todo en SI.
"""
import math
import pathlib

BASE = pathlib.Path(__file__).resolve().parent.parent
R = 0.05            # radio del cuerpo [m]
ANGULO = 15.0       # semiangulo de la cuna [grados]
MACH = 2.0
P_INF = 101325.0    # [Pa]
T_INF = 288.0       # [K]
R_GAS = 8314.0 / 28.96
GAMMA = 1005.0 / (1005.0 - R_GAS)
A_INF = math.sqrt(GAMMA * R_GAS * T_INF)   # velocidad del sonido [m/s]
U_INF = MACH * A_INF                       # [m/s]
RHO_INF = P_INF / (R_GAS * T_INF)          # [kg/m3]


def poligono(caso):
    """Contorno 2D del cuerpo (x, y) en metros (referencia geometrica).

    Parametros: caso = 'puntiaguda' o 'roma'.
    Devuelve: lista de vertices; el cuerpo se prolonga hasta x = 0,65 m,
    mas alla de la salida (0,58 m), para no modelar la estela de la base.
    """
    if caso == "puntiaguda":
        largo = R / math.tan(math.radians(ANGULO))
        return [(0.0, 0.0), (largo, R), (0.65, R), (0.65, -R), (largo, -R)]
    # Roma: semicirculo de centro (R, 0); la punta queda en x = 0.
    puntos = []
    for i in range(37):
        theta = math.pi / 2 + i * math.pi / 36  # de 90 a 270 grados
        puntos.append((R + R * math.cos(theta), R * math.sin(theta)))
    puntos += [(0.65, -R), (0.65, R)]
    return puntos


def escribir_geo(caso, ruta):
    """Escribe la geometria Gmsh 2D del dominio con la nariz como borde.

    Parametros: caso = 'puntiaguda' o 'roma'; ruta = archivo .geo.
    Devuelve: nada. El cuerpo sale por la salida (sin estela de base) y
    los campos de tamano refinan junto a la nariz y en la caja del choque.
    """
    largo = R / math.tan(math.radians(ANGULO))
    hombro_x = largo if caso == "puntiaguda" else R
    lineas = [
        "lc = 0.02;",
        "Point(1) = {-0.28, -0.70, 0, lc};",
        "Point(2) = {0.58, -0.70, 0, lc};",
        "Point(3) = {0.58, -0.05, 0, lc};",
        f"Point(4) = {{{hombro_x:.6f}, -0.05, 0, lc}};",
        "Point(5) = {0, 0, 0, lc};",
        f"Point(6) = {{{hombro_x:.6f}, 0.05, 0, lc}};",
        "Point(7) = {0.58, 0.05, 0, lc};",
        "Point(8) = {0.58, 0.70, 0, lc};",
        "Point(9) = {-0.28, 0.70, 0, lc};",
    ]
    if caso == "roma":
        lineas.append("Point(10) = {0.05, 0, 0, lc};")
        nariz = ["Line(4) = {3, 4};", "Circle(5) = {4, 10, 5};",
                 "Circle(6) = {5, 10, 6};", "Line(7) = {6, 7};"]
    else:
        nariz = ["Line(4) = {3, 4};", "Line(5) = {4, 5};",
                 "Line(6) = {5, 6};", "Line(7) = {6, 7};"]
    lineas += [
        "Line(1) = {1, 2};", "Line(2) = {2, 3};", "Line(3) = {3, 3};",
    ]
    lineas = [l for l in lineas if "Line(3) = {3, 3}" not in l]
    lineas += nariz + [
        "Line(8) = {7, 8};", "Line(9) = {8, 9};", "Line(10) = {9, 1};",
        "Curve Loop(1) = {1, 2, 4, 5, 6, 7, 8, 9, 10};",
        "Plane Surface(1) = {1};",
        'Physical Curve("inferior") = {1};',
        'Physical Curve("salida") = {2, 8};',
        'Physical Curve("nariz") = {4, 5, 6, 7};',
        'Physical Curve("superior") = {9};',
        'Physical Curve("entrada") = {10};',
        "out[] = Extrude {0, 0, 0.01} { Surface{1}; Layers{1}; Recombine; };",
        'Physical Surface("frenteFondo") = {1, out[0]};',
        'Physical Surface("inferior") = {out[2]};',
        'Physical Surface("salida") = {out[3], out[8]};',
        'Physical Surface("nariz") = {out[4], out[5], out[6], out[7]};',
        'Physical Surface("superior") = {out[9]};',
        'Physical Surface("entrada") = {out[10]};',
        'Physical Volume("fluido") = {out[1]};',
        "Field[1] = Distance;",
        "Field[1].CurvesList = {4, 5, 6, 7};",
        "Field[1].Sampling = 400;",
        "Field[2] = Threshold;",
        "Field[2].InField = 1;",
        "Field[2].SizeMin = 0.0018;",
        "Field[2].SizeMax = 0.02;",
        "Field[2].DistMin = 0.008;",
        "Field[2].DistMax = 0.16;",
        "Field[3] = Box;",
        "Field[3].VIn = 0.0035;",
        "Field[3].VOut = 0.02;",
        "Field[3].XMin = -0.16; Field[3].XMax = 0.40;",
        "Field[3].YMin = -0.27; Field[3].YMax = 0.27;",
        "Field[3].Thickness = 0.05;",
        "Field[4] = Min;",
        "Field[4].FieldsList = {2, 3};",
        "Background Field = 4;",
        "Mesh.CharacteristicLengthExtendFromBoundary = 0;",
        "Mesh.CharacteristicLengthFromPoints = 0;",
        "Mesh.CharacteristicLengthFromCurvature = 0;",
        "Mesh.Algorithm = 6;",
    ]
    ruta.write_text("\n".join(lineas) + "\n")


def cabecera(clase, objeto, ubicacion):
    """Devuelve la cabecera FoamFile de un diccionario.

    Parametros: clase, objeto y ubicacion del diccionario OpenFOAM.
    Devuelve: texto de la cabecera.
    """
    return ("FoamFile\n{\n    format ascii;\n"
            f"    class {clase};\n    location \"{ubicacion}\";\n"
            f"    object {objeto};\n}}\n")


def campo(nombre, dimensiones, interno, fronteras):
    """Arma el texto de un campo inicial en 0/.

    Parametros: nombre, dimensiones, valor interno y dict de fronteras
    (nombre -> lineas del bloque). Devuelve: texto completo del campo.
    """
    texto = cabecera("volVectorField" if nombre == "U" else "volScalarField",
                     nombre, "0")
    texto += f"dimensions {dimensiones};\ninternalField uniform {interno};\n"
    texto += "boundaryField\n{\n"
    for parche, lineas in fronteras.items():
        texto += f"    {parche}\n    {{\n{lineas}    }}\n"
    return texto + "}\n"


def generar(caso):
    """Crea el arbol completo del caso OpenFOAM en casos/<caso>.

    Parametros: caso = 'puntiaguda' o 'roma'. Devuelve: ruta del caso.
    La malla base y los refinamientos son identicos en ambos casos.
    """
    raiz = BASE / "casos" / caso
    for sub in ("0", "constant", "system"):
        (raiz / sub).mkdir(parents=True, exist_ok=True)
    escribir_geo(caso, raiz / "nariz.geo")

    u = f"({U_INF:.4f} 0 0)"
    fijo_u = f"        type fixedValue;\n        value uniform {u};\n"
    libre_u = ("        type inletOutlet;\n        inletValue uniform "
               f"{u};\n        value uniform {u};\n")
    fijo_p = f"        type fixedValue;\n        value uniform {P_INF:.1f};\n"
    libre_p = ("        type inletOutlet;\n        inletValue uniform "
               f"{P_INF:.1f};\n        value uniform {P_INF:.1f};\n")
    fijo_t = f"        type fixedValue;\n        value uniform {T_INF:.1f};\n"
    libre_t = ("        type inletOutlet;\n        inletValue uniform "
               f"{T_INF:.1f};\n        value uniform {T_INF:.1f};\n")
    vacio = "        type empty;\n"
    cero = "        type zeroGradient;\n"
    (raiz / "0/U").write_text(campo("U", "[velocity]", u, {
        "entrada": fijo_u, "salida": libre_u, "superior": libre_u,
        "inferior": libre_u, "nariz": "        type slip;\n",
        "frenteFondo": vacio}))
    (raiz / "0/p").write_text(campo("p", "[pressure]", f"{P_INF:.1f}", {
        "entrada": fijo_p, "salida": libre_p, "superior": libre_p,
        "inferior": libre_p, "nariz": cero, "frenteFondo": vacio}))
    (raiz / "0/T").write_text(campo("T", "[temperature]", f"{T_INF:.1f}", {
        "entrada": fijo_t, "salida": libre_t, "superior": libre_t,
        "inferior": libre_t, "nariz": cero, "frenteFondo": vacio}))

    (raiz / "constant/physicalProperties").write_text(
        cabecera("dictionary", "physicalProperties", "constant") + """
thermoType
{
    type hePsiThermo;
    mixture pureMixture;
    transport const;
    thermo hConst;
    equationOfState perfectGas;
    specie specie;
    energy sensibleInternalEnergy;
}
mixture
{
    specie { molWeight 28.96; }
    thermodynamics { Cp 1005; hf 0; }
    transport { mu 0; Pr 0.71; }
}
""")
    (raiz / "constant/momentumTransport").write_text(
        cabecera("dictionary", "momentumTransport", "constant")
        + "\nsimulationType laminar;\n")

    (raiz / "system/controlDict").write_text(
        cabecera("dictionary", "controlDict", "system") + f"""
solver shockFluid;
startFrom startTime;
startTime 0;
stopAt endTime;
endTime 0.003;
deltaT 1e-7;
writeControl adjustableRunTime;
writeInterval 0.00015;
purgeWrite 0;
writeFormat ascii;
writePrecision 8;
runTimeModifiable true;
adjustTimeStep yes;
maxCo 0.4;
maxDeltaT 2e-5;
functions
{{
    mach
    {{
        type MachNo;
        libs ("libfieldFunctionObjects.so");
        writeControl writeTime;
    }}
}}
""")

    (raiz / "system/fvSchemes").write_text(
        cabecera("dictionary", "fvSchemes", "system") + """
fluxScheme Kurganov;
ddtSchemes { default Euler; }
gradSchemes { default Gauss linear; }
divSchemes { default none; }
laplacianSchemes { default Gauss linear corrected; }
interpolationSchemes
{
    default linear;
    reconstruct(rho) vanLeer;
    reconstruct(U) vanLeerV;
    reconstruct(T) vanLeer;
}
snGradSchemes { default corrected; }
""")
    (raiz / "system/fvSolution").write_text(
        cabecera("dictionary", "fvSolution", "system") + """
solvers
{
    "rho.*" { solver diagonal; }
    "U.*" { solver smoothSolver; smoother symGaussSeidel; tolerance 1e-9; relTol 0; }
    "e.*" { solver smoothSolver; smoother symGaussSeidel; tolerance 1e-9; relTol 0; }
}
PIMPLE {}
""")
    (raiz / "system/decomposeParDict").write_text(
        cabecera("dictionary", "decomposeParDict", "system") + """
numberOfSubdomains 8;
method scotch;
""")
    return raiz


def main():
    """Genera ambos casos e imprime las condiciones de corriente libre."""
    print(f"a = {A_INF:.2f} m/s, U = {U_INF:.2f} m/s, "
          f"rho = {RHO_INF:.4f} kg/m3, gamma = {GAMMA:.4f}")
    for caso in ("puntiaguda", "roma"):
        print(caso, generar(caso))


if __name__ == "__main__":
    main()
