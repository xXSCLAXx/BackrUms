import unreal
OUT = "C:/Users/sevic/Documents/Unreal Projects/BackrUrms 5.8/Tools/mp_probe_aula.txt"
L = []
world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
SL = unreal.SystemLibrary
def trace(a, b):
    r = SL.line_trace_single(world, a, b, unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, False, [], unreal.DrawDebugTrace.NONE, True)
    hit = r[0] if isinstance(r, tuple) else r
    try:
        t = hit.to_tuple()
        return t
    except Exception as e:
        return str(hit)
import itertools
for x in [149990, 150160, 150310]:
    for y in [-450, -520, -600, -700]:
        t = trace(unreal.Vector(x, y, -150), unreal.Vector(x, y, -800))
        # t: (blocking_hit, initial_overlap, time, distance, location, impact_point, normal, impact_normal, phys_mat, hit_actor, hit_component, hit_bone_name, bone_name, hit_item, element_index, face_index, trace_start, trace_end)
        try: L.append("floor x=%d y=%d hit=%s z=%.1f actor=%s" % (x, y, t[0], t[4].z, t[9].get_name() if t[9] else None))
        except Exception as e: L.append("floor x=%d y=%d raw=%s" % (x, y, t))
# walls: trace from class center towards -Y
for x in [149990, 150310]:
    t = trace(unreal.Vector(x, 0, -230), unreal.Vector(x, -2000, -230))
    try: L.append("wall -Y from x=%d: hit=%s y=%.1f actor=%s" % (x, t[0], t[4].y, t[9].get_name() if t[9] else None))
    except Exception as e: L.append("wall raw %s" % (t,))
for y in [-450, -550]:
    for d in [1, -1]:
        t = trace(unreal.Vector(150150, y, -230), unreal.Vector(150150 + d * 2000, y, -230))
        try: L.append("wall X%+d at y=%d: hit=%s x=%.1f actor=%s" % (d, y, t[0], t[4].x, t[9].get_name() if t[9] else None))
        except Exception as e: L.append("wall raw %s" % (t,))
# names of InputKey nodes
G = unreal.BlueprintGraphEditor; Lb = unreal.BlueprintEditorLibrary
bp = unreal.load_asset("/Game/FirstPerson/Blueprints/BP_FirstPersonCharacter")
ge = G.get_graph_editor(Lb.find_event_graph(bp))
for s in ge.list_available_nodes([]):
    sl = s.lower()
    if sl.endswith("|e") or "teclado|e" in sl or sl.endswith("|keye"):
        L.append("AV " + s)
open(OUT, "w").write("\n".join(L))
unreal.log("[MP] probe aula listo")
