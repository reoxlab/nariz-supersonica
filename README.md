# Nariz supersónica: puntiaguda vs roma

Vídeo corto Reox Lab (45,0 s, 1080×1920). Mismo cuerpo de 0,10 m de
ancho, aire a Mach 2,0 (680 m/s, 101 325 Pa, 288 K), dos narices:
cuña de semiángulo 15° frente a semicírculo de radio 0,05 m.

**Modelado con OpenFOAM** 14 en HAL: `foamRun -solver shockFluid`
(el solver que sustituye a `rhoCentralFoam`, mismo esquema central de
Kurganov–Tadmor), flujo de Euler (sin fricción: se mide el arrastre de
presión), malla Gmsh ajustada al cuerpo (~70 000 celdas por caso, misma
receta de tamaños en ambos), dominio x ∈ [−0,28, 0,58] m,
y ∈ [−0,70, 0,70] m, envergadura 0,01 m. El cuerpo sale por la salida:
no se modela la estela de la base.

## Reproducir

```sh
python3 scripts/generar_casos.py     # casos/puntiaguda y casos/roma
bash scripts/correr.sh puntiaguda    # Gmsh + gmshToFoam + foamRun (8 núcleos)
bash scripts/correr.sh roma
python3 scripts/analizar.py          # cifras + rejillas del render
python3 scripts/paraview_roma.py     # inspección ParaView (con Xvfb)
python3 scripts/render.py            # vídeo + portada (tema CC0 por hash)
python3 tests/test_resultados.py     # pruebas de las cifras
```

## Cifras medidas

En `resultados/resultados.json` (se regenera con `analizar.py`):
coeficiente de arrastre de presión de cada nariz (área frontal),
ángulo de la onda oblicua contra la teoría θ–β–Mach, distancia de
desprendimiento del choque en la roma y presión máxima junto a la
nariz. Nada copiado de ningún reel de referencia.

Música propia CC0 1.0 (tema Reox Lab, variante por hash del slug).
