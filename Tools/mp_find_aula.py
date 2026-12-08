import unreal, math
OUT = "C:/Users/sevic/Documents/Unreal Projects/BackrUrms 5.8/Tools/mp_find_aula.txt"
L = []
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
if world.get_name() != "LVL_Combined":
    les.load_level("/Game/BackrUms/Maps/LVL_Combined")
acts = unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors()
comp = [a for a in acts if a.get_class().get_name() == "BP_Companion_C"][0]
cl = comp.get_actor_location()
L.append("companion %s" % cl)
for a in acts:
    lvl = a.get_level().get_path_name()
    if "University_Danner" not in lvl: continue
    cn = a.get_class().get_name()
    loc = a.get_actor_location()
    mesh = ""
    if cn == "StaticMeshActor":
        try: mesh = a.static_mesh_component.static_mesh.get_name()
        except: pass
    if cn in ("PlayerStart",) or cn.startswith("BP_") or any(k in mesh.lower() for k in ["carteira","desk","chair","silla","board","pizarra","tv","mesa","whiteboard"]):
        d = math.hypot(loc.x - cl.x, loc.y - cl.y)
        L.append("%-28s %-40s %-30s loc=(%.0f, %.0f, %.0f) d=%.0f rot=%.0f" % (a.get_actor_label()[:28], cn[:40], mesh[:30], loc.x, loc.y, loc.z, d, a.get_actor_rotation().yaw))
open(OUT, "w").write("\n".join(L))
unreal.log("[MP] find aula listo")
