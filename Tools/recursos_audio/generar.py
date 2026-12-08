"""Genera los sonidos sintéticos de la fase 2 (latido, susurro, retumbe, ambiente de menú y efectos).

Uso:  python Tools/recursos_audio/generar.py
Escribe WAV mono 16 bit 44.1 kHz en Tools/recursos_audio/generados/. Semilla fija: mismo resultado siempre.
"""
import os
import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, sosfilt

SR = 44100
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "generados")
rng = np.random.default_rng(1234)


def t(seg):
    return np.arange(int(SR * seg)) / SR


def filtro(x, tipo, f):
    return sosfilt(butter(4, f, btype=tipo, fs=SR, output="sos"), x)


def env(n, ataque, caida):
    a = max(1, int(SR * ataque))
    e = np.exp(-np.arange(n) / (SR * caida))
    e[:a] *= np.linspace(0, 1, a)
    return e


def golpe(f0, f1, dur, caida, ruido=0.0, corte=400):
    x = t(dur)
    fase = 2 * np.pi * np.cumsum(np.linspace(f0, f1, len(x))) / SR
    s = np.sin(fase)
    if ruido:
        s = s + ruido * filtro(rng.standard_normal(len(x)), "lowpass", corte)
    return s * env(len(x), 0.004, caida)


def guardar(nombre, x, pico=0.9):
    x = np.asarray(x, dtype=np.float64)
    m = np.max(np.abs(x)) or 1.0
    x = x / m * pico
    os.makedirs(OUT, exist_ok=True)
    wavfile.write(os.path.join(OUT, nombre + ".wav"), SR, (x * 32767).astype(np.int16))
    print("ok", nombre, "%.2f s" % (len(x) / SR))


def mezclar(dur, *partes):
    y = np.zeros(int(SR * dur))
    for ini, s in partes:
        i = int(SR * ini)
        n = min(len(s), len(y) - i)
        y[i:i + n] += s[:n]
    return y


def latido():
    # 1 s exacto = 60 lpm; en el juego se acelera con el tono (x1 -> x1.8)
    lub = golpe(70, 45, 0.22, 0.06, ruido=0.3, corte=180)
    dub = golpe(85, 55, 0.18, 0.045, ruido=0.25, corte=200) * 0.7
    return mezclar(1.0, (0.0, lub), (0.27, dub))


def susurro():
    dur = 2.6
    x = t(dur)
    n = rng.standard_normal(len(x))
    s = filtro(n, "bandpass", [1800, 6500])
    # silabas: modulacion lenta e irregular
    mod = np.clip(np.sin(2 * np.pi * 3.1 * x + 1.5 * np.sin(2 * np.pi * 0.7 * x)), 0, 1) ** 1.5
    voz = filtro(n, "bandpass", [500, 1400]) * 0.35
    y = (s + voz) * mod * env(len(x), 0.4, 1.6)
    # eco corto
    d = int(SR * 0.11)
    y[d:] += 0.35 * y[:-d]
    return y


def retumbe():
    dur = 3.2
    x = t(dur)
    marron = np.cumsum(rng.standard_normal(len(x)))
    marron = filtro(marron - np.mean(marron), "lowpass", 90)
    marron /= np.max(np.abs(marron))
    sub = np.sin(2 * np.pi * (32 + 6 * x / dur) * x)
    crecer = np.linspace(0.15, 1, len(x)) ** 1.6
    y = (0.8 * marron + 0.7 * sub) * crecer
    y[-int(SR * 0.3):] *= np.linspace(1, 0, int(SR * 0.3))
    return y


def ambiente_menu():
    dur = 24.0
    x = t(dur)
    y = np.zeros(len(x))
    for f, a in ((55, 0.5), (55.4, 0.4), (82.5, 0.25), (110.7, 0.12)):
        y += a * np.sin(2 * np.pi * f * x + rng.uniform(0, 6.28))
    aire = filtro(rng.standard_normal(len(x)), "bandpass", [200, 900]) * 0.08
    y = (y + aire) * (0.75 + 0.25 * np.sin(2 * np.pi * x / dur * 2))
    # bucle sin corte: fundido cruzado del final sobre el principio
    c = int(SR * 2.0)
    r = np.linspace(0, 1, c)
    y[:c] = y[:c] * r + y[-c:] * (1 - r)
    return y[:-c]


def clic_linterna():
    a = golpe(2400, 1800, 0.03, 0.006, ruido=0.6, corte=6000)
    b = golpe(1600, 1200, 0.03, 0.008, ruido=0.4, corte=5000) * 0.6
    return mezclar(0.09, (0, a), (0.035, b))


def pila():
    a = golpe(900, 900, 0.06, 0.02, ruido=0.3, corte=4000)
    b = golpe(1350, 1350, 0.12, 0.05)
    return mezclar(0.25, (0, a), (0.07, b * 0.8))


def casillero():
    dur = 0.7
    x = t(dur)
    y = np.zeros(len(x))
    for f, a, c in ((310, 1, 0.25), (523, 0.6, 0.18), (797, 0.45, 0.12), (1240, 0.3, 0.08)):
        y += a * np.sin(2 * np.pi * f * x) * np.exp(-x / c)
    golpe_ = filtro(rng.standard_normal(len(x)), "lowpass", 2500) * np.exp(-x / 0.02)
    return y * 0.6 + golpe_


def pisada_pesada():
    # capa grave que se suma a un paso de piedra con tono bajo (Jukumari)
    return golpe(75, 38, 0.5, 0.12, ruido=0.5, corte=160)


if __name__ == "__main__":
    guardar("A_Latido", latido())
    guardar("A_Susurro", susurro(), 0.8)
    guardar("A_Retumbe", retumbe())
    guardar("A_AmbienteMenu", ambiente_menu(), 0.6)
    guardar("A_ClicLinterna", clic_linterna(), 0.7)
    guardar("A_Pila", pila(), 0.7)
    guardar("A_Casillero", casillero(), 0.8)
    guardar("A_PisadaPesada", pisada_pesada())
