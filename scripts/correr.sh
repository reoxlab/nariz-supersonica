#!/bin/bash
# Malla con Gmsh y corre un caso completo en HAL (OpenFOAM 14).
# Uso: bash scripts/correr.sh puntiaguda|roma
# Conserva todos los tiempos escritos (el ultimo es el campo final).
set -e
source /opt/openfoam14/etc/bashrc
CASO=$1
cd "$(dirname "$0")/../casos/$CASO"
gmsh -3 -format msh2 nariz.geo -o nariz.msh > log.gmsh 2>&1
gmshToFoam nariz.msh > log.gmshToFoam 2>&1
python3 ../../scripts/ajustar_parches.py .
checkMesh > log.checkMesh 2>&1
grep -E "cells:|Mesh OK|Failed" log.checkMesh | head -3
rm -rf processor* postProcessing
# Tiempos previos de corridas anteriores (se conserva el 0 inicial).
for d in [0-9]*; do [ "$d" != "0" ] && rm -rf "$d"; done
decomposePar -force > log.decompose 2>&1
mpirun --oversubscribe -np 8 foamRun -parallel > log.foamRun 2>&1
reconstructPar > log.reconstruct 2>&1
tail -5 log.foamRun
