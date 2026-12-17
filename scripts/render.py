#!/usr/bin/env python3
"""Renderiza el video 9:16 de nariz-supersonica (45,0 s, 30 fps).

Esqueleto maestro Reox Lab: gancho con promesa, referencia, cambio,
nucleo tecnico con codigo fijo y malla, bucle abierto y contraste a
misma escala, veredicto y tarjeta de suscripcion al final. Campos Mach
y presion medidos con OpenFOAM (resultados/campos.npz), particulas en
movimiento sobre el campo final, logo v2 en cabecera, pastilla
«Modelado con OpenFOAM», tema musical CC0 por hash del slug.
"""
import hashlib
import json
import math
import pathlib
import subprocess

import numpy as np
from PIL import Image, ImageDraw, ImageFont

BASE = pathlib.Path(__file__).resolve().parent.parent
W, H, FPS, DUR = 1080, 1920, 30, 45
FONDO = (19, 19, 21)        # carbon #131315
VINO = (128, 0, 30)         # #80001E
DORADO = (204, 167, 87)     # #CCA757
TEXTO = (245, 240, 232)
GRIS = (175, 168, 158)
FUENTE = "/home/rixuko/.fonts/Montserrat-Variable.ttf"
MONO = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"

RES = json.loads((BASE / "resultados/resultados.json").read_text())
CAMPOS = np.load(BASE / "resultados/campos.npz")
XS, YS = CAMPOS["xs"], CAMPOS["ys"]


_FUENTES = {}


def fuente(tamano, peso="Bold"):
    """Carga Montserrat variable con el peso pedido.

    Parametros: tamano en px; peso ('Bold', 'SemiBold', 'Regular').
    Devuelve: ImageFont lista para dibujar.
    """
    clave = (tamano, peso)
    if clave not in _FUENTES:
        f = ImageFont.truetype(FUENTE, tamano)
        try:
            f.set_variation_by_name(peso)
        except Exception:
            pass
        _FUENTES[clave] = f
    return _FUENTES[clave]


def coma(valor, decimales=2):
    """Formatea un numero con coma decimal (regla de marca).

    Parametros: valor y decimales. Devuelve: texto, p. ej. '0,25'.
    """
    return f"{valor:.{decimales}f}".replace(".", ",")


def texto_centrado(d, y, texto, tamano, color=TEXTO, peso="Bold"):
    """Dibuja texto centrado horizontalmente en la altura y.

    Parametros: dibujo, y, texto, tamano, color y peso. Devuelve: nada.
    """
    f = fuente(tamano, peso)
    ancho = d.textlength(texto, font=f)
    d.text(((W - ancho) / 2, y), texto, font=f, fill=color)


def mapa_color(valores, vmin, vmax):
    """Colorea un campo con la rampa carbon-vino-dorado-blanco.

    Parametros: arreglo 2D (puede traer NaN en el cuerpo) y escala comun.
    Devuelve: imagen RGB (alto, ancho, 3) uint8; NaN queda carbon.
    """
    paradas = np.array([[24, 24, 38], [70, 10, 40], [128, 0, 30],
                        [190, 80, 40], [204, 167, 87], [250, 240, 210]],
                       dtype=float)
    t = np.clip((valores - vmin) / (vmax - vmin), 0, 1)
    t = np.where(np.isnan(t), 0, t)
    pos = t * (len(paradas) - 1)
    i0 = np.floor(pos).astype(int)
    frac = (pos - i0)[..., None]
    rgb = paradas[i0] * (1 - frac) + paradas[np.minimum(i0 + 1, 5)] * frac
    rgb[np.isnan(valores)] = (42, 42, 48)
    return rgb.astype(np.uint8)


def recorte(caso, campo, indice_t, caja):
    """Recorta el campo de un caso a la caja fisica pedida.

    Parametros: caso, 'mach' o 'p', indice de tiempo y caja
    (xmin, xmax, ymin, ymax) en metros. Devuelve: arreglo 2D con la
    fila 0 arriba (y maxima), listo para colorear.
    """
    datos = CAMPOS[f"{caso}_{campo}"][indice_t]
    ix = (XS >= caja[0]) & (XS <= caja[1])
    iy = (YS >= caja[2]) & (YS <= caja[3])
    return datos[np.ix_(iy, ix)][::-1]


_PANELES = {}


def panel_campo(caso, campo, fase, caja, ancho, alto):
    """Imagen de un panel de campo interpolando el transitorio.

    Parametros: caso, campo, fase 0..1 del transitorio, caja fisica y
    tamano del panel en px. Devuelve: Image RGB del panel con el cuerpo
    perfilado en dorado.
    """
    clave = (caso, campo, round(fase, 2), caja, ancho, alto)
    if clave in _PANELES:
        return _PANELES[clave].copy()
    tiempos = CAMPOS[f"{caso}_tiempos"]
    pos = fase * (len(tiempos) - 1)
    i0 = int(min(math.floor(pos), len(tiempos) - 2))
    frac = pos - i0
    a = recorte(caso, campo, i0, caja)
    b = recorte(caso, campo, i0 + 1, caja)
    valores = a * (1 - frac) + b * frac
    if campo == "mach":
        rgb = mapa_color(valores, 0.0, 2.2)
    else:
        rgb = mapa_color(valores / 1000.0, 90.0, 600.0)
    img = Image.fromarray(rgb).resize((ancho, alto), Image.BILINEAR)
    d = ImageDraw.Draw(img)
    # Contorno del cuerpo en el panel.
    def px(x, y):
        """Convierte coordenadas fisicas (m) a pixeles del panel."""
        return ((x - caja[0]) / (caja[1] - caja[0]) * ancho,
                (caja[3] - y) / (caja[3] - caja[2]) * alto)
    if caso == "puntiaguda":
        largo = 0.05 / math.tan(math.radians(15))
        puntos = [px(0, 0), px(largo, 0.05), px(caja[1], 0.05),
                  px(caja[1], -0.05), px(largo, -0.05)]
    else:
        puntos = [px(0.05 + 0.05 * math.cos(a), 0.05 * math.sin(a))
                  for a in np.linspace(math.pi / 2, 3 * math.pi / 2, 40)]
        puntos += [px(caja[1], -0.05), px(caja[1], 0.05)]
    d.polygon(puntos, fill=(38, 38, 44), outline=DORADO, width=3)
    d.rectangle([0, 0, ancho - 1, alto - 1], outline=(90, 84, 76), width=2)
    _PANELES[clave] = img
    return img.copy()


def escala_color(d, x, y, ancho, etiquetas, titulo):
    """Dibuja la barra de escala comun bajo un panel.

    Parametros: dibujo, esquina, ancho, etiquetas extremas y titulo.
    Devuelve: nada.
    """
    grad = mapa_color(np.linspace(0, 1, ancho)[None, :], 0, 1)
    barra = Image.fromarray(np.repeat(grad, 18, axis=0))
    d._image.paste(barra, (x, y))
    f = fuente(30, "SemiBold")
    d.text((x, y + 24), etiquetas[0], font=f, fill=GRIS)
    der = etiquetas[1]
    d.text((x + ancho - d.textlength(der, font=f), y + 24), der,
           font=f, fill=GRIS)
    texto_centrado(d, y + 24, titulo, 30, TEXTO, "SemiBold")


class Particulas:
    """Particulas trazadoras advectadas en el campo final de un caso."""

    def __init__(self, caso, n, rng):
        """Siembra n particulas al azar en la caja visible.

        Parametros: caso, numero y generador aleatorio. Devuelve: nada.
        """
        self.caso = caso
        self.rng = rng
        self.ux = CAMPOS[f"{caso}_ux"]
        self.uy = CAMPOS[f"{caso}_uy"]
        self.mascara = CAMPOS[f"{caso}_mascara"]
        self.pos = np.column_stack([
            rng.uniform(-0.24, 0.45, n), rng.uniform(-0.30, 0.30, n)])
        self.edad = rng.uniform(0, 2, n)

    def velocidad(self, x, y):
        """Velocidad (m/s) interpolada en el punto fisico (x, y).

        Parametros: coordenadas en metros. Devuelve: (ux, uy) o (0, 0)
        fuera del dominio o dentro del cuerpo.
        """
        ix = int((x - XS[0]) / (XS[1] - XS[0]))
        iy = int((y - YS[0]) / (YS[1] - YS[0]))
        if not (0 <= ix < len(XS) and 0 <= iy < len(YS)):
            return 0.0, 0.0
        if self.mascara[iy, ix]:
            return 0.0, 0.0
        return float(self.ux[iy, ix]), float(self.uy[iy, ix])

    def avanzar(self, dt):
        """Avanza las particulas dt segundos de video (escala visual).

        Parametros: dt de video. Devuelve: nada. La velocidad fisica se
        escala 1:900 para que el ojo siga el flujo; las que salen o
        entran al cuerpo renacen aguas arriba.
        """
        ix = ((self.pos[:, 0] - XS[0]) / (XS[1] - XS[0])).astype(int)
        iy = ((self.pos[:, 1] - YS[0]) / (YS[1] - YS[0])).astype(int)
        dentro = (ix >= 0) & (ix < len(XS)) & (iy >= 0) & (iy < len(YS))
        ix = np.clip(ix, 0, len(XS) - 1)
        iy = np.clip(iy, 0, len(YS) - 1)
        ux = np.where(dentro & ~self.mascara[iy, ix], self.ux[iy, ix], 0)
        uy = np.where(dentro & ~self.mascara[iy, ix], self.uy[iy, ix], 0)
        self.pos[:, 0] += ux * dt / 900.0
        self.pos[:, 1] += uy * dt / 900.0
        self.edad += dt
        renacer = ((self.pos[:, 0] > 0.46) | (np.abs(self.pos[:, 1]) > 0.31)
                   | (self.edad > 3.5) | ((ux == 0) & (uy == 0)))
        n = int(renacer.sum())
        if n:
            self.pos[renacer, 0] = self.rng.uniform(-0.24, -0.18, n)
            self.pos[renacer, 1] = self.rng.uniform(-0.30, 0.30, n)
            self.edad[renacer] = 0

    def dibujar(self, d, caja, origen, tamano):
        """Dibuja las particulas sobre un panel ya pegado.

        Parametros: dibujo, caja fisica, esquina y tamano del panel.
        Devuelve: nada.
        """
        for x, y in self.pos:
            if not (caja[0] <= x <= caja[1] and caja[2] <= y <= caja[3]):
                continue
            px = origen[0] + (x - caja[0]) / (caja[1] - caja[0]) * tamano[0]
            py = origen[1] + (caja[3] - y) / (caja[3] - caja[2]) * tamano[1]
            d.ellipse([px - 3, py - 3, px + 3, py + 3],
                      fill=(255, 250, 235))


def cabecera(img, d, logo):
    """Cabecera fija: logo v2, REOX LAB y pastilla de OpenFOAM.

    Parametros: imagen, dibujo y logo. Devuelve: nada.
    """
    if logo is not None:
        lg = logo.copy()
        lg.thumbnail((110, 110))
        img.paste(lg, (48, 36), lg if lg.mode == "RGBA" else None)
    d.text((176, 58), "REOX LAB", font=fuente(54), fill=TEXTO)
    texto = "Modelado con OpenFOAM"
    f = fuente(34, "SemiBold")
    ancho = d.textlength(texto, font=f) + 44
    d.rounded_rectangle([48, 168, 48 + ancho, 168 + 56], 28,
                        fill=VINO, outline=DORADO, width=2)
    d.text((70, 178), texto, font=f, fill=TEXTO)


def rotulo(d, y, texto, tamano=52, color=TEXTO):
    """Rotulo de seccion centrado con fondo semitransparente no: plano.

    Parametros: dibujo, y, texto, tamano y color. Devuelve: nada.
    """
    texto_centrado(d, y, texto, tamano, color)


def fotograma(t, logo, particulas, paraview):
    """Compone el fotograma del instante t segun el esqueleto maestro.

    Parametros: t en s, logo, dict de particulas por caso y la imagen
    ParaView opcional. Devuelve: Image RGB 1080x1920.
    """
    img = Image.new("RGB", (W, H), FONDO)
    d = ImageDraw.Draw(img)
    cd_p = RES["casos"]["puntiaguda"]["cd"]
    cd_r = RES["casos"]["roma"]["cd"]
    razon = RES["razon_cd"]
    beta = RES["angulo_choque_grados"]
    despr = RES["desprendimiento_m"] * 100
    p_p = RES["casos"]["puntiaguda"]["p_max_pa"] / 1000
    p_r = RES["casos"]["roma"]["p_max_pa"] / 1000
    caja = (-0.22, 0.46, -0.30, 0.30)

    if t >= 42:  # Tarjeta final de suscripcion.
        img = Image.new("RGB", (W, H), VINO)
        d = ImageDraw.Draw(img)
        if logo is not None:
            lg = logo.copy()
            lg.thumbnail((520, 520))
            img.paste(lg, ((W - lg.width) // 2, 330),
                      lg if lg.mode == "RGBA" else None)
        texto_centrado(d, 920, "¡Suscríbete!", 84, DORADO)
        texto_centrado(d, 1040, "Ciencia y tecnología sin humo", 50)
        texto_centrado(d, 1130, "@reoxlab", 64, DORADO)
        texto_centrado(d, 1260, "Comenta NARIZ y te mando el código",
                       38, TEXTO, "SemiBold")
        return img

    cabecera(img, d, logo)

    if t < 3:  # Gancho con promesa: ambas narices ya en movimiento.
        rotulo(d, 260, "¿Qué nariz cuesta menos", 64)
        rotulo(d, 336, "a Mach 2,0?", 64, DORADO)
        for i, caso in enumerate(("puntiaguda", "roma")):
            y0 = 450 + i * 560
            panel = panel_campo(caso, "mach", min(1, 0.55 + t / 6),
                                caja, 1000, 500)
            img.paste(panel, (40, y0))
            particulas[caso].dibujar(d, caja, (40, y0), (1000, 500))
            d.text((64, y0 + 18),
                   "Puntiaguda" if caso == "puntiaguda" else "Roma",
                   font=fuente(40), fill=TEXTO)
        rotulo(d, 1600, "Al final, el arrastre exacto de cada una", 44,
               DORADO)
        escala_color(d, 40, 1680, 1000, ("0", "2,2"), "Mach")
    elif t < 10:  # Referencia: la puntiaguda y su onda pegada.
        rotulo(d, 260, "Mismo cuerpo, 0,10 m de ancho", 54)
        rotulo(d, 330, "Aire a 680 m/s · Mach 2,0", 46, DORADO)
        panel = panel_campo("puntiaguda", "mach", min(1, (t - 3) / 4),
                            caja, 1000, 880)
        img.paste(panel, (40, 430))
        particulas["puntiaguda"].dibujar(d, caja, (40, 430), (1000, 880))
        escala_color(d, 40, 1340, 1000, ("0", "2,2"), "Mach")
        rotulo(d, 1460, "La puntiaguda pega su onda de choque", 48)
        rotulo(d, 1540, f"Ángulo medido: {coma(beta, 1)}°", 56, DORADO)
        rotulo(d, 1640, "Cuña de 15° · choque oblicuo", 40, GRIS)
    elif t < 20:  # Cambio: solo cambia la nariz.
        rotulo(d, 260, "Solo cambia la nariz", 60)
        rotulo(d, 340, "La roma despega el choque", 48, DORADO)
        panel = panel_campo("roma", "mach", min(1, (t - 10) / 4),
                            caja, 1000, 880)
        img.paste(panel, (40, 430))
        particulas["roma"].dibujar(d, caja, (40, 430), (1000, 880))
        escala_color(d, 40, 1340, 1000, ("0", "2,2"), "Mach")
        rotulo(d, 1460, "Delante queda una bolsa subsónica", 48)
        rotulo(d, 1540, f"Choque a {coma(despr, 1)} cm de la punta",
               54, DORADO)
        rotulo(d, 1640, "Ahí el aire casi se detiene", 40, GRIS)
    elif t < 24:  # Nucleo tecnico: codigo fijo, malla y solver por dentro.
        rotulo(d, 260, "Así se calculó", 60)
        if paraview is not None:
            pv = paraview.copy()
            pv.thumbnail((1000, 620))
            img.paste(pv, ((W - pv.width) // 2, 370))
            rotulo(d, 1010, "El solver por dentro (ParaView)", 38, GRIS)
        else:
            panel = panel_campo("roma", "mach", 1, caja, 1000, 620)
            img.paste(panel, (40, 370))
        codigo = [
            "solver shockFluid;  // rhoCentralFoam",
            "fluxScheme Kurganov;",
            "reconstruct(U) vanLeerV;",
            "entrada: Mach 2,0 · 680 m/s",
            "nariz { type slip; }  // sin fricción",
        ]
        d.rounded_rectangle([40, 1080, 1040, 1080 + 5 * 62 + 36], 18,
                            fill=(28, 28, 32), outline=DORADO, width=2)
        f = ImageFont.truetype(MONO, 37)
        for i, linea in enumerate(codigo):
            d.text((72, 1104 + i * 62), linea, font=f, fill=TEXTO)
        celdas = RES["casos"]["roma"]["celdas"]
        rotulo(d, 1500, f"Malla Gmsh: {celdas:,} celdas".replace(",", " "),
               44)
        rotulo(d, 1570, "Euler: arrastre de presión, sin fricción",
               40, GRIS)
    elif t < 36:  # Bucle abierto y contraste a misma escala (presion).
        if t < 26:
            rotulo(d, 260, "Y eso no es lo peor:", 60)
            rotulo(d, 340, "mira la presión en la punta", 52, DORADO)
        else:
            rotulo(d, 260, "Misma escala de presión", 56)
            rotulo(d, 340, "Presión máxima junto a la nariz", 44, DORADO)
        for i, caso in enumerate(("puntiaguda", "roma")):
            y0 = 450 + i * 560
            panel = panel_campo(caso, "p", 1, caja, 1000, 500)
            img.paste(panel, (40, y0))
            particulas[caso].dibujar(d, caja, (40, y0), (1000, 500))
            pmax = p_p if caso == "puntiaguda" else p_r
            etiqueta = ("Puntiaguda" if caso == "puntiaguda" else "Roma")
            d.text((64, y0 + 18), f"{etiqueta}: {coma(pmax, 0)} kPa",
                   font=fuente(44), fill=TEXTO)
        escala_color(d, 40, 1600, 1000, ("90", "600"), "Presión [kPa]")
    else:  # Veredicto: Cd de cada una y la razon.
        rotulo(d, 260, "El veredicto", 64)
        for i, caso in enumerate(("puntiaguda", "roma")):
            y0 = 380 + i * 520
            panel = panel_campo(caso, "mach", 1, caja, 1000, 460)
            img.paste(panel, (40, y0))
            particulas[caso].dibujar(d, caja, (40, y0), (1000, 460))
            cd = cd_p if caso == "puntiaguda" else cd_r
            etiqueta = ("Puntiaguda" if caso == "puntiaguda" else "Roma")
            d.text((64, y0 + 16), f"{etiqueta}: Cd = {coma(cd)}",
                   font=fuente(46), fill=TEXTO)
        rotulo(d, 1460, f"La roma arrastra {coma(razon, 1)}× más", 64,
               DORADO)
        rotulo(d, 1560, "Por eso los misiles supersónicos", 46)
        rotulo(d, 1630, "llevan la nariz puntiaguda", 46)
    texto_centrado(d, 1780, "Música propia CC0 1.0", 30, GRIS, "Regular")
    return img


def main():
    """Genera el MP4 y la portada (t = 30 s) con la variante por hash."""
    variantes = ["epica", "ambiente", "pulso"]
    idx = int(hashlib.md5(b"nariz-supersonica").hexdigest(), 16) % 3
    musica = BASE / f"reoxlab-tema-{variantes[idx]}-45s-norm.wav"
    print("variante musical:", variantes[idx])
    logo_ruta = BASE / "logo-reoxlab-v2.png"
    logo = Image.open(logo_ruta).convert("RGBA") if logo_ruta.exists() else None
    pv_ruta = BASE / "resultados/paraview-roma.png"
    paraview = Image.open(pv_ruta).convert("RGB") if pv_ruta.exists() else None
    rng = np.random.default_rng(42)
    particulas = {caso: Particulas(caso, 260, rng)
                  for caso in ("puntiaguda", "roma")}
    for _ in range(120):  # el flujo ya viene en marcha en t = 0
        for part in particulas.values():
            part.avanzar(1 / FPS)
    salida = BASE / "nariz-supersonica-9x16-v100.mp4"
    proc = subprocess.Popen(
        ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
         "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", str(musica),
         "-t", str(DUR), "-c:v", "libx264", "-pix_fmt", "yuv420p",
         "-crf", "19", "-c:a", "aac", "-shortest", str(salida)],
        stdin=subprocess.PIPE)
    portada = None
    for n in range(FPS * DUR):
        t = n / FPS
        for part in particulas.values():
            part.avanzar(1 / FPS)
        img = fotograma(t, logo, particulas, paraview)
        if abs(t - 30) < 1e-9:
            portada = img.copy()
        proc.stdin.write(img.tobytes())
    proc.stdin.close()
    proc.wait()
    if portada is not None:
        portada.save(BASE / "nariz-supersonica-portada.png")
    print("video:", salida)


if __name__ == "__main__":
    main()
