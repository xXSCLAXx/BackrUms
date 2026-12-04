import sys, importlib
sys.path.append("C:/Users/sevic/Documents/Unreal Projects/BackrUrms 5.8/Tools")
import mp_lib; importlib.reload(mp_lib)
from mp_lib import *
OUT = "C:/Users/sevic/Documents/Unreal Projects/BackrUrms 5.8/Tools/mp_verify_door.txt"
fpc = unreal.load_asset("/Game/FirstPerson/Blueprints/BP_FirstPersonCharacter")
cdo = unreal.get_default_object(fpc.generated_class())
cmc = cdo.get_editor_property("character_movement")
log("can_crouch=%s crouched_hh=%s speed_c=%s capsule_hh=%s" % (cmc.get_editor_property("nav_agent_props").get_editor_property("can_crouch"), cmc.get_editor_property("crouched_half_height"), cmc.get_editor_property("max_walk_speed_crouched"), cdo.get_editor_property("capsule_component").get_unscaled_capsule_half_height()))
for bp, gname, keys in [(fpc, "EventGraph", ["Crouch", "E", "Alternar", "Cast To BP_Door", "FindNearest", "HasAuthority", "GetAllActors", "float <", "Less", "Rama", "OnStartCrouch", "Evento On Start Crouch"]),
                        (unreal.load_asset("/Game/BackrUms/Blueprints/BP_Door"), None, None)]:
    for g in L.list_graphs(bp):
        if gname and g.get_name() != gname: continue
        ge = G.get_graph_editor(g)
        log("--- %s/%s" % (bp.get_name(), g.get_name()))
        for n in ge.list_all_nodes():
            t = L.get_node_title(n).replace('\n', ' ')
            if keys and not any(k.lower() in t.lower() for k in keys): continue
            if keys and t.startswith("E") and not (t == "E" or t.startswith("E ")): pass
            log("NODE %s" % t)
            for p in L.list_all_pins(n):
                cs = ["%s.%s" % (L.get_node_title(P.get_owning_node(c)).replace('\n', ' '), P.get_pin_name(c)) for c in P.list_connected_pins(p)]
                if cs or P.get_pin_value(p): log("   %s = %r -> %s" % (P.get_pin_name(p), P.get_pin_value(p), cs))
flush(OUT)
