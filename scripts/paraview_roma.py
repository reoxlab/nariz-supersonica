#!/usr/bin/env python3
"""Inspeccion ParaView del caso roma y toma «solver por dentro».

Receta de ~/workspace/reoxlab/parafoam-flujo-cfd.md: modulo paraview del
python3 del sistema con Xvfb propio (pvpython se cuelga por SSH).
Guarda resultados/paraview-roma.png con el campo Mach a escala fija
0..2,2 e imprime el rango de |U| y Mach del ultimo tiempo.
"""
import pathlib

BASE = pathlib.Path(__file__).resolve().parent.parent


def generar():
    """Lee el caso roma, colorea Mach y guarda el PNG de inspeccion.

    Parametros: ninguno. Devuelve: nada; imprime rangos medidos.
    """
    from paraview.simple import (ColorBy, GetActiveViewOrCreate,
                                 GetColorTransferFunction, GetScalarBar,
                                 OpenFOAMReader, Render, SaveScreenshot,
                                 Show, Slice)
    caso = BASE / "casos/roma/roma.foam"
    caso.touch()
    lector = OpenFOAMReader(FileName=str(caso))
    lector.MeshRegions = ["internalMesh"]
    lector.CellArrays = ["U", "p", "Ma"]
    lector.SkipZeroTime = 0
    lector.UpdatePipeline()
    # Ultimo tiempo disponible.
    tiempos = lector.TimestepValues
    corte = Slice(Input=lector)
    corte.SliceType = "Plane"
    corte.SliceType.Normal = [0, 0, 1]
    corte.SliceType.Origin = [0.1, 0, 0.005]
    vista = GetActiveViewOrCreate("RenderView")
    vista.ViewSize = [1000, 620]
    vista.BackgroundColorMode = "Single Color"
    vista.Background = [0.075, 0.075, 0.082]
    vista.OrientationAxesVisibility = 0
    vista.ViewTime = tiempos[-1]
    corte.UpdatePipeline(tiempos[-1])
    pantalla = Show(corte, vista)
    ColorBy(pantalla, ("CELLS", "Ma"))
    funcion = GetColorTransferFunction("Ma")
    funcion.RescaleTransferFunction(0.0, 2.2)
    barra = GetScalarBar(funcion, vista)
    barra.Title = "Mach"
    barra.ComponentTitle = ""
    barra.Visibility = 1
    barra.AutomaticLabelFormat = 0
    barra.LabelFormat = "%.1f"
    vista.UseColorPaletteForBackground = 0
    vista.Background = [0.075, 0.075, 0.082]
    # Encuadre cerrado sobre la nariz: x en [-0,22, 0,46], y en [-0,30, 0,30].
    vista.CameraPosition = [0.12, 0, 1]
    vista.CameraFocalPoint = [0.12, 0, 0]
    vista.CameraViewUp = [0, 1, 0]
    vista.CameraParallelScale = 0.30
    vista.CameraParallelProjection = 1
    Render()
    # SaveScreenshot puede reencuadrar: se reafirma la camara y se repinta.
    vista.CameraPosition = [0.12, 0, 1]
    vista.CameraFocalPoint = [0.12, 0, 0]
    vista.CameraParallelScale = 0.30
    Render()
    salida = BASE / "resultados/paraview-roma.png"
    salida.parent.mkdir(exist_ok=True)
    SaveScreenshot(str(salida), vista, ImageResolution=[1000, 620])
    info_u = corte.GetCellDataInformation().GetArray("U")
    info_ma = corte.GetCellDataInformation().GetArray("Ma")
    print("RANGO_U", info_u.GetRange(-1) if info_u else None)
    print("RANGO_MA", info_ma.GetRange(0) if info_ma else None)
    print("guardado", salida)


if __name__ == "__main__":
    generar()
