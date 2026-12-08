# -*- coding: utf-8 -*-
# Genera los fondos de los menus a partir de las imagenes de la landing (mismo tratamiento que la portada:
# oscurecido, desaturado, vineta y degradado). Uso: python hacer_fondos.py <carpeta img de la landing>
import os, sys
from PIL import Image, ImageEnhance, ImageDraw, ImageFilter

SRC = sys.argv[1]
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fondos")
W, H = 1920, 1080


def cubrir(im, fx=0.5, fy=0.5):
    s = max(W / im.width, H / im.height)
    im = im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS)
    x = round((im.width - W) * fx); y = round((im.height - H) * fy)
    return im.crop((x, y, x + W, y + H))


def mascara(kind):
    m = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(m)
    if kind == "radial":      # vineta centrada (portada)
        for i in range(60):
            t = i / 59
            r = 1.25 - t * 0.85
            a = round(255 * (t ** 1.6))
            d.ellipse([W / 2 - r * W * 0.62, H * 0.48 - r * H * 0.75, W / 2 + r * W * 0.62, H * 0.48 + r * H * 0.75], fill=a)
        m = m.filter(ImageFilter.GaussianBlur(40))
    else:                     # izquierda oscura -> derecha clara (capitulos de la landing)
        for x in range(W):
            t = x / (W - 1)
            a = 0.2 + 0.8 * min(1, max(0, (t - 0.12) / 0.6))
            d.line([(x, 0), (x, H)], fill=round(255 * a))
    # fundido a negro abajo
    g = Image.new("L", (W, H), 255); dg = ImageDraw.Draw(g)
    for y in range(H):
        t = y / (H - 1)
        dg.line([(0, y), (W, y)], fill=round(255 * (1 - max(0, (t - 0.55) / 0.45) * 0.9)))
    return Image.fromarray(__import__("numpy").minimum(__import__("numpy").array(m), __import__("numpy").array(g)))


def fondo(nombre, archivo, kind, brillo=0.5, sat=0.45, fx=0.54, fy=0.48):
    im = cubrir(Image.open(os.path.join(SRC, archivo)).convert("RGB"), fx, fy)
    im = ImageEnhance.Color(im).enhance(sat)
    im = ImageEnhance.Brightness(im).enhance(brillo)
    negro = Image.new("RGB", (W, H), (0, 0, 0))
    im = Image.composite(im, negro, mascara(kind))
    im.save(os.path.join(OUT, nombre + ".jpg"), quality=88)
    print("ok", nombre)


os.makedirs(OUT, exist_ok=True)
fondo("T_Fondo_Inicio", "03_corredor_infinito.jpeg", "radial", 0.5, 0.45)
fondo("T_Fondo_Atrapado", "19_kharisiri_encuentro.jpeg", "lado", 0.55, 0.6, 0.6, 0.5)
fondo("T_Fondo_Tiempo", "05_aula_repetida.jpeg", "lado", 0.55, 0.5)
fondo("T_Fondo_Final", "04_aula_vacia.jpeg", "lado", 0.6, 0.55)
# degradado con alfa para la pausa (se ve el juego detras)
g = Image.new("RGBA", (512, 8))
for x in range(512):
    t = x / 511
    a = round(255 * (0.93 - 0.38 * min(1, t / 0.75)))
    for y in range(8):
        g.putpixel((x, y), (0, 0, 0, a))
g.save(os.path.join(OUT, "T_Degradado_Pausa.png"))
print("ok degradado")
