import subprocess, unreal
r = subprocess.run(["powershell", "-NoProfile", "-Command", "Get-Clipboard -Raw"], capture_output=True)
open("C:/Users/sevic/Documents/Unreal Projects/BackrUrms 5.8/Tools/mp_clip_read.txt", "wb").write(r.stdout)
unreal.log("[MP] clip leido %d" % len(r.stdout))
