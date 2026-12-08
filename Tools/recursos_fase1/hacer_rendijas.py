# Genera T_Rendijas.png: vista desde dentro de un casillero (negro con rendijas horizontales). Uso: python hacer_rendijas.py
from PIL import Image, ImageDraw, ImageFilter
W, H = 1920, 1080
a = Image.new("L", (W, H), 255)                 # alfa: 255 = negro opaco
d = ImageDraw.Draw(a)
y0, n, alto, gap = 380, 5, 34, 30
for i in range(n):
    y = y0 + i * (alto + gap)
    d.rounded_rectangle([560, y, W - 560, y + alto], radius=10, fill=40)
a = a.filter(ImageFilter.GaussianBlur(6))
img = Image.new("RGBA", (W, H), (6, 4, 4, 255))
img.putalpha(a)
img.save("T_Rendijas.png")
print("ok")
