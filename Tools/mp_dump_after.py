import unreal
OUT = "C:/Users/sevic/Documents/Unreal Projects/BackrUrms 5.8/Tools/mp_dump_after.txt"
L = unreal.BlueprintEditorLibrary; G = unreal.BlueprintGraphEditor; P = unreal.BlueprintGraphPinLibrary
lines = []
def w(s): lines.append(str(s))
w("=== DOCS")
DOCS=False
for f in ([] if not DOCS else sorted(x for x in dir(G) if not x.startswith('_'))):
    try: w("G.%s: %s" % (f, getattr(G,f).__doc__.split('\n')[0]))
    except: pass
for f in ([] if not DOCS else sorted(x for x in dir(P) if not x.startswith('_'))):
    try: w("P.%s: %s" % (f, getattr(P,f).__doc__.split('\n')[0]))
    except: pass
for f in []:
    w("L.%s: %s" % (f, getattr(L,f).__doc__))
BPS = ["/Game/BackrUms/Blueprints/BP_Salida","/Game/BackrUms/Blueprints/BP_Llave","/Game/BackrUms/Blueprints/BP_Criatura","/Game/BackrUms/Blueprints/BP_Door","/Game/BackrUms/Blueprints/BP_ZonaAparicion","/Game/BackrUms/Maps/LVL1_University_Danner.LVL1_University_Danner:PersistentLevel.LVL1_University_Danner"]
BPS_OLD = ["/Game/BackrUms/Blueprints/BP_Salida","/Game/BackrUms/Blueprints/BP_Llave","/Game/BackrUms/Blueprints/BP_Criatura",
       "/Game/BackrUms/Blueprints/BP_Door","/Game/BackrUms/Blueprints/BP_ZonaAparicion","/Game/BackrUms/UI/WBP_Mensaje",
       "/Game/BackrUms/Companion/BP_Companion","/Game/FirstPerson/Blueprints/BP_FirstPersonCharacter",
       "/Game/FirstPerson/Blueprints/BP_FirstPersonPlayerController","/Game/FirstPerson/Blueprints/BP_FirstPersonGameMode",
       "/Game/BackrUms/Blueprints/BP_TeleportTest","/Game/BackrUms/Blueprints/BP_Criatura_CF","/Game/BackrUms/Maps/LVL1_University_Danner.LVL1_University_Danner:PersistentLevel.LVL1_University_Danner"]
def pinstr(p):
    try:
        conns = P.list_connected_pins(p)
        cs = ["%s.%s" % (L.get_node_title(P.get_owning_node(c)).replace('\n',' | '), P.get_pin_name(c)) for c in conns]
    except Exception as e: cs=["ERR %s"%e]
    try: v = P.get_pin_value(p)
    except: v = "?"
    return "%s %s [%s] =%r -> %s" % ("IN " if P.get_pin_direction(p)==unreal.EdGraphPinDirection.EGPD_INPUT else "OUT", P.get_pin_name(p), P.get_pin_type_display_string(p), v, cs)
for path in BPS:
    bp = unreal.load_asset(path) if ":" not in path else unreal.load_object(None, path)
    if not bp: w("### MISSING "+path); continue
    w("\n########## " + path)
    try: w("parent: %s" % L.get_blueprint_parent_class(bp))
    except Exception as e: w(e)
    try:
        cdo = unreal.get_default_object(bp.generated_class()) if "Maps" not in path else None
        if cdo is None: raise Exception("skip")
        for prop in ["replicates","replicate_movement","always_relevant","net_load_on_client","b_replicates"]:
            try: w("CDO %s=%s" % (prop, cdo.get_editor_property(prop)))
            except: pass
    except Exception as e: w("cdo err %s"%e)
    try:
        for v in L.list_member_variable_names(bp, False):
            try: rep = L.get_blueprint_variable_replication(bp, v)
            except Exception as e: rep = "?"
            w("VAR %s : %s rep=%s" % (v, L.get_member_variable_type(bp, v) if hasattr(L,'get_member_variable_type') else '', rep))
    except Exception as e: w("vars err %s"%e)
    for g in L.list_graphs(bp):
        w("\n--- GRAPH %s" % g.get_name())
        try: nodes = G.get_graph_editor(g).list_all_nodes()
        except Exception as e:
            w("list nodes err %s"%e); continue
        for n in nodes:
            try:
                w("NODE <%s> %s  @%s" % (n.get_class().get_name(), L.get_node_title(n).replace('\n',' | '), n.get_name()))
                for p in L.list_all_pins(n):
                    w("    " + pinstr(p))
            except Exception as e: w("  node err %s"%e)
open(OUT,"w",encoding="utf-8").write("\n".join(lines))
unreal.log("[MPDUMP] done %d lines" % len(lines))
