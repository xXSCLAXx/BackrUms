import unreal
OUT = "C:/Users/sevic/Documents/Unreal Projects/BackrUrms 5.8/Tools/mp_comp_probe.txt"
L = []
bp = unreal.load_asset("/Game/FirstPerson/Blueprints/BP_FirstPersonCharacter")
sds = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
BFL = unreal.SubobjectDataBlueprintFunctionLibrary
for h in sds.k2_gather_subobject_data_for_blueprint(bp):
    d = BFL.get_data(h)
    o = BFL.get_object(d)
    ph = BFL.get_parent_handle(d)
    pn = BFL.get_variable_name(BFL.get_data(ph)) if BFL.is_handle_valid(ph) else None
    line = "%s (%s) parent=%s" % (BFL.get_variable_name(d), o.get_class().get_name() if o else None, pn)
    if isinstance(o, unreal.SceneComponent):
        try: line += " socket=%s loc=%s rot=%s" % (o.get_attach_socket_name(), o.get_editor_property("relative_location"), o.get_editor_property("relative_rotation"))
        except Exception as e: line += " err %s" % e
    if isinstance(o, unreal.SkeletalMeshComponent):
        for p in ["leader_pose_component", "anim_class", "only_owner_see", "owner_no_see", "first_person_primitive_type"]:
            try: line += " %s=%s" % (p, o.get_editor_property(p))
            except Exception as e: pass
    L.append(line)
open(OUT, "w").write("\n".join(L))
unreal.log("[MP] comp probe listo")
