# E: Crouch -> Delay 0.2 -> UnCrouch (asi un toque rapido siempre llega al servidor)
import sys, importlib
sys.path.append("C:/Users/sevic/Documents/Unreal Projects/BackrUrms 5.8/Tools")
import mp_lib; importlib.reload(mp_lib)
from mp_lib import *
OUT = "C:/Users/sevic/Documents/Unreal Projects/BackrUrms 5.8/Tools/mp_e_tap_log.txt"
fpc = unreal.load_asset("/Game/FirstPerson/Blueprints/BP_FirstPersonCharacter")
ge = graph(fpc, "EventGraph")
ek = [n for n in ge.list_all_nodes() if n.get_class().get_name() == "K2Node_InputKey"][0]
cr = [n for n in ge.list_all_nodes() if L.get_node_title(n).split("\n")[0] == "Crouch"][0]
uc = [n for n in ge.list_all_nodes() if L.get_node_title(n).split("\n")[0] == "UnCrouch"][0]
P.break_pin_links(pin(ek, "Released", OUT_)); P.break_pin_links(exec_in(uc))
d = call(ge, "/Script/Engine.KismetSystemLibrary:Delay", cr, 300, 0)
setv(pin(d, "Duration", IN_), "0.2")
link(then(cr), exec_in(d)); link(then(d, "Completed"), exec_in(uc))
place(uc, cr, 600, 0)
compile_bp(fpc)
if not ERRORS: save(fpc)
flush(OUT)
unreal.log("[MP] e_tap terminado, errores=%d" % len(ERRORS))
