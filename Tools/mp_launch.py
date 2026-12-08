# Lanza instancias de juego para probar el multijugador en la misma PC.
# Uso: py ".../mp_launch.py" host|client|both
import subprocess, sys, unreal
EXE = r"C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe"
PROJ = r"C:\Users\sevic\Documents\Unreal Projects\BackrUrms 5.8\BackrUrms.uproject"
LOGS = r"C:\Users\sevic\Documents\Unreal Projects\BackrUrms 5.8\Saved\Logs"
mode = sys.argv[1] if len(sys.argv) > 1 else "host"
if mode in ("killclient", "killall"):
    flt = "MP_Client" if mode == "killclient" else "-ABSLOG="
    ps = "Get-CimInstance Win32_Process -Filter \"Name='UnrealEditor.exe'\" | Where-Object { $_.CommandLine -like '*%s*' } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force }" % flt
    subprocess.run(["powershell", "-NoProfile", "-Command", ps]); unreal.log("[MP] cerrado " + mode)
def launch(name, x, extra=[]):
    args = [EXE, PROJ] + extra + ["-game", "-windowed", "-ResX=900", "-ResY=520", "-WinX=%d" % x, "-WinY=40", "-nosound", "-ABSLOG=" + LOGS + "\\MP_" + name + ".log"]
    subprocess.Popen(args); unreal.log("[MP] lanzado %s: %s" % (name, " ".join(args)))
if mode in ("host", "both"): launch("Host", 0)
if mode in ("client", "both"): launch("Client", 960)
if mode == "joinlocal": launch("Client", 700, ["127.0.0.1"])
if mode == "pair":
    # host directo (listen) y cliente que se conecta solo a los 35 s; luego se cierra el editor para liberar la GPU
    launch("Host", 0, ["/Game/BackrUms/Maps/LVL_Combined?listen"])
    cargs = '"%s" "%s" 127.0.0.1 -game -windowed -ResX=900 -ResY=520 -WinX=700 -WinY=40 -nosound "-ABSLOG=%s\\MP_Client.log"' % (EXE, PROJ, LOGS)
    ps = "Start-Sleep -Seconds 35; Start-Process -FilePath '%s' -ArgumentList '%s'" % (EXE, cargs.replace('"%s" ' % EXE, '', 1).replace("'", "''"))
    subprocess.Popen(["powershell", "-NoProfile", "-WindowStyle", "Hidden", "-Command", ps], creationflags=0x00000008)
    unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
    unreal.log("[MP] pair lanzado, cerrando editor")
    unreal.SystemLibrary.quit_editor()
