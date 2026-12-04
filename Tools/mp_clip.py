# Copia un archivo de texto (ASCII) al portapapeles de Windows. Uso: py mp_clip.py [archivo]
import subprocess, sys, unreal
f = sys.argv[1] if len(sys.argv) > 1 else "mp_menu_widgets.t3d"
t = open("C:/Users/sevic/Documents/Unreal Projects/BackrUrms 5.8/Tools/" + f, encoding="ascii").read()
subprocess.run(["clip"], input=t.encode("ascii"), check=True)
unreal.log("[MP] clipboard listo %s %d" % (f, len(t)))
