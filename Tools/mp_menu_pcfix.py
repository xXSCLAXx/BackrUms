import sys, importlib
sys.path.append("C:/Users/sevic/Documents/Unreal Projects/BackrUrms 5.8/Tools")
import mp_lib; importlib.reload(mp_lib)
from mp_lib import *
OUT = "C:/Users/sevic/Documents/Unreal Projects/BackrUrms 5.8/Tools/mp_menu_pcfix_log.txt"
pc = unreal.load_asset("/Game/BackrUms/Network/BP_MenuPlayerController")
ge = graph(pc, "EventGraph")
bad = [n for n in ge.list_all_nodes() if n.get_class().get_name() == "K2Node_VariableGet"]
log("quito %s" % [n.get_name() for n in bad]); ge.remove_nodes(bad)
cw = ge.list_nodes_of_class(unreal.K2Node_CreateWidget)[0]
im = [n for n in ge.list_all_nodes() if "UIOnly" in L.get_node_title(n).replace(" ", "") or "Input Mode" in L.get_node_title(n) or "Modo de entrada" in L.get_node_title(n)]
log("im candidates %s" % [L.get_node_title(n) for n in im])
gpc = call(ge, "/Script/Engine.GameplayStatics:GetPlayerController", cw, 0, 200)
link(pin(gpc, "ReturnValue", OUT_), pin(cw, "OwningPlayer", IN_))
for n in ge.list_all_nodes():
    for p in L.list_all_pins(n):
        if str(P.get_pin_name(p)) == "PlayerController" and P.get_pin_direction(p) == IN_:
            link(pin(gpc, "ReturnValue", OUT_), p)
compile_bp(pc)
for n in ge.list_all_nodes():
    log("NODE %s" % L.get_node_title(n).replace('\n',' '))
    for p in L.list_all_pins(n):
        cs = ["%s.%s" % (L.get_node_title(P.get_owning_node(c)).replace('\n',' '), P.get_pin_name(c)) for c in P.list_connected_pins(p)]
        if cs or P.get_pin_value(p): log("   %s = %r -> %s" % (P.get_pin_name(p), P.get_pin_value(p), cs))
if not ERRORS: save(pc)
flush(OUT)
