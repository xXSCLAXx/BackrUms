# Genera T_Flecha.png: punta de flecha blanca que apunta hacia arriba (brujula del HUD). Uso: python hacer_flecha.py
from PIL import Image, ImageDraw, ImageFilter
S = 256
a = Image.new("L", (S, S), 0)
d = ImageDraw.Draw(a)
# punta tipo "chevron" con muesca abajo
d.polygon([(S / 2, 18), (S - 34, S - 30), (S / 2, S - 92), (34, S - 30)], fill=255)
a = a.filter(ImageFilter.GaussianBlur(1.5))
img = Image.new("RGBA", (S, S), (255, 255, 255, 0))
img.putalpha(a)
img.save("T_Flecha.png")
print("ok")
