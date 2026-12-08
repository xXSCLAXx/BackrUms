# -*- coding: utf-8 -*-
# Paso 4: Mesh vuelve a Manny (fuente invisible para brazos/camara) + componente CuerpoTripo (Anakin/Richard)
import sys, importlib
sys.path.append("C:/Users/sevic/Documents/Unreal Projects/BackrUrms 5.8/Tools")
import mp_lib; importlib.reload(mp_lib)
from mp_lib import *
OUT = "C:/Users/sevic/Documents/Unreal Projects/BackrUrms 5.8/Tools/mp_personajes4_log.txt"
ANAKIN = "/Game/BackrUms/Characters/Anakin/Richard+choque__1_/SkeletalMeshes/Richard+choque__1_"
ABP_A = "/Game/BackrUms/Characters/Retarget/Anakin/ABP_Unarmed_Anakin"
def try_block(name, fn):
    log("== " + name)
    try: return fn()
    except Exception as e:
        import traceback; err("%s: %s\n%s" % (name, e, traceback.format_exc()))
fpc = unreal.load_asset("/Game/FirstPerson/Blueprints/BP_FirstPersonCharacter")
a_mesh = unreal.load_asset(ANAKIN); a_cls = unreal.load_asset(ABP_A).generated_class()
manny = unreal.load_asset("/Game/Characters/Mannequins/Meshes/SKM_Manny_Simple")
scale = manny.get_bounds().box_extent.z / a_mesh.get_bounds().box_extent.z
sds = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
BFL = unreal.SubobjectDataBlueprintFunctionLibrary
def handles():
    return {str(BFL.get_variable_name(BFL.get_data(h))): h for h in sds.k2_gather_subobject_data_for_blueprint(fpc)}
def mesh_fix():
    cdo = unreal.get_default_object(fpc.generated_class())
    m = cdo.get_editor_property("mesh")
    m.set_editor_property("skeletal_mesh_asset", manny)
    m.set_editor_property("anim_class", unreal.load_asset("/Game/Characters/Mannequins/Anims/Unarmed/ABP_Unarmed").generated_class())
    m.set_editor_property("relative_scale3d", unreal.Vector(1, 1, 1))
    m.set_editor_property("visible", False)
    m.set_editor_property("visibility_based_anim_tick_option", unreal.VisibilityBasedAnimTickOption.ALWAYS_TICK_POSE_AND_REFRESH_BONES)
    log("  Mesh = Manny, invisible, siempre anima")
try_block("Mesh fuente", mesh_fix)
def add_comp():
    hs = handles()
    log("  componentes: %s" % list(hs.keys()))
    if "CuerpoTripo" not in hs:
        params = unreal.AddNewSubobjectParams(parent_handle=hs["Mesh"], new_class=unreal.SkeletalMeshComponent, blueprint_context=fpc)
        res = sds.add_new_subobject(params)
        h = res[0] if isinstance(res, tuple) else res
        log("  add_new_subobject -> %s" % (res,))
        sds.rename_subobject(h, unreal.Text("CuerpoTripo"))
    hs = handles()
    c = BFL.get_object(BFL.get_data(hs["CuerpoTripo"]))
    log("  CuerpoTripo = %s" % c)
    c.set_editor_property("skeletal_mesh_asset", a_mesh)
    c.set_editor_property("animation_mode", unreal.AnimationMode.ANIMATION_BLUEPRINT)
    c.set_editor_property("anim_class", a_cls)
    c.set_editor_property("relative_scale3d", unreal.Vector(scale, scale, scale))
    c.set_editor_property("relative_location", unreal.Vector(0, 0, 0))
    c.set_editor_property("relative_rotation", unreal.Rotator(0, 0, 0))
    c.set_editor_property("owner_no_see", True)
    try: c.set_editor_property("first_person_primitive_type", unreal.FirstPersonPrimitiveType.WORLD_SPACE_REPRESENTATION)
    except Exception as e: log("  fp type: %s" % e)
    c.set_collision_profile_name("NoCollision")
    log("  CuerpoTripo listo escala %.3f" % scale)
try_block("CuerpoTripo", add_comp)
compile_bp(fpc)
def onrep_fix():
    oge = graph(fpc, "OnRep_IndicePersonaje")
    gm = [n for n in oge.list_all_nodes() if n.get_class().get_name() == "K2Node_VariableGet" and L.get_node_title(n).replace("Get ", "").strip() in ("Mesh",)]
    if not gm: err("no encuentro Get Mesh en OnRep"); return
    gm = gm[0]
    outs = list(P.list_connected_pins([p for p in L.list_all_pins(gm) if P.get_pin_direction(p) == OUT_][0]))
    gc = oge.add_get_member_variable_node("CuerpoTripo"); place(gc, gm, 0, 80)
    cout = [p for p in L.list_all_pins(gc) if P.get_pin_direction(p) == OUT_][0]
    for t in outs: link(cout, t)
    oge.remove_nodes([gm]); log("  OnRep usa CuerpoTripo (%d conexiones)" % len(outs))
try_block("OnRep", onrep_fix)
compile_bp(fpc)
if ERRORS: log("HAY ERRORES -> no se guarda")
else: save(fpc)
flush(OUT)
unreal.log("[MP] personajes4 terminado, errores=%d" % len(ERRORS))
