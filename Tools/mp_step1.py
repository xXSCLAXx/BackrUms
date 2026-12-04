import sys, importlib
sys.path.append("C:/Users/sevic/Documents/Unreal Projects/BackrUrms 5.8/Tools")
import mp_lib; importlib.reload(mp_lib)
from mp_lib import *
OUT = "C:/Users/sevic/Documents/Unreal Projects/BackrUrms 5.8/Tools/mp_step1.txt"
for f in ["add_component_bound_event_node","list_component_events","add_custom_event_node","add_member_variable","add_set_member_variable_node"]:
    log("DOC G.%s: %s" % (f, getattr(G,f).__doc__))
for f in ["add_member_variable","get_basic_type_by_name","find_graph","rename_graph"]:
    log("DOC L.%s: %s" % (f, getattr(L,f).__doc__))
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
log("load_level: %s" % les.load_level("/Game/BackrUms/Maps/LVL_Combined"))
world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
log("world %s" % world.get_name())
ws = world.get_world_settings()
for p in ["default_game_mode"]:
    try: log("WS %s=%s" % (p, ws.get_editor_property(p)))
    except Exception as e: log("WS %s fail %s" % (p, e))
for lv in unreal.EditorLevelUtils.get_levels(world):
    log("LEVEL %s" % lv.get_path_name())
acts = unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors()
for a in acts:
    cn = a.get_class().get_name()
    if cn.startswith("BP_") or "PlayerStart" in cn:
        log("ACTOR %s (%s) lvl=%s loc=%s" % (a.get_actor_label(), cn, a.get_level().get_path_name(), a.get_actor_location()))
for path in ["/Game/BackrUms/Maps/LVL1_University_Danner.LVL1_University_Danner:PersistentLevel.LVL1_University_Danner",
             "/Game/BackrUms/Maps/LVL_Test_Danner.LVL_Test_Danner:PersistentLevel.LVL_Test_Danner",
             "/Game/BackrUms/Maps/LVL_Combined.LVL_Combined:PersistentLevel.LVL_Combined"]:
    bp = unreal.load_object(None, path)
    log("\n#### LEVELBP %s -> %s" % (path, bp))
    if not bp: continue
    for g in L.list_graphs(bp):
        ge = G.get_graph_editor(g)
        log("--- graph %s" % g.get_name())
        for n in ge.list_all_nodes():
            log("NODE <%s> %s @%s" % (n.get_class().get_name(), L.get_node_title(n).replace('\n',' | '), n.get_name()))
            for p in L.list_all_pins(n):
                cs = ["%s.%s" % (P.get_owning_node(c).get_name(), P.get_pin_name(c)) for c in P.list_connected_pins(p)]
                v = P.get_pin_value(p)
                if cs or v: log("    %s %s =%r -> %s" % ("IN " if P.get_pin_direction(p)==IN_ else "OUT", P.get_pin_name(p), v, cs))
flush(OUT)
