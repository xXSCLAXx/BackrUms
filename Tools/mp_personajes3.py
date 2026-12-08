# -*- coding: utf-8 -*-
# Paso 3: cuerpo del jugador = Anakin (host) / Richard (cliente o jugador 2 local), replicado.
import sys, importlib
sys.path.append("C:/Users/sevic/Documents/Unreal Projects/BackrUrms 5.8/Tools")
import mp_lib; importlib.reload(mp_lib)
from mp_lib import *
OUT = "C:/Users/sevic/Documents/Unreal Projects/BackrUrms 5.8/Tools/mp_personajes3_log.txt"
ANAKIN = "/Game/BackrUms/Characters/Anakin/Richard+choque__1_/SkeletalMeshes/Richard+choque__1_"
RICHARD = "/Game/BackrUms/Characters/Richard/richard+choque/SkeletalMeshes/richard+choque"
ABP_A = "/Game/BackrUms/Characters/Retarget/Anakin/ABP_Unarmed_Anakin"
ABP_R = "/Game/BackrUms/Characters/Retarget/Richard/ABP_Unarmed_Richard"
def try_block(name, fn):
    log("== " + name)
    try: return fn()
    except Exception as e:
        import traceback; err("%s: %s\n%s" % (name, e, traceback.format_exc()))
fpc = unreal.load_asset("/Game/FirstPerson/Blueprints/BP_FirstPersonCharacter")
a_mesh = unreal.load_asset(ANAKIN); r_mesh = unreal.load_asset(RICHARD)
a_cls = unreal.load_asset(ABP_A).generated_class(); r_cls = unreal.load_asset(ABP_R).generated_class()
manny_h = unreal.load_asset("/Game/Characters/Mannequins/Meshes/SKM_Manny_Simple").get_bounds().box_extent.z * 2
scale = manny_h / (a_mesh.get_bounds().box_extent.z * 2)
log("escala %.3f" % scale)
def cdo_setup():
    cdo = unreal.get_default_object(fpc.generated_class())
    m = cdo.get_editor_property("mesh")
    m.set_editor_property("skeletal_mesh_asset", a_mesh)
    m.set_editor_property("animation_mode", unreal.AnimationMode.ANIMATION_BLUEPRINT)
    m.set_editor_property("anim_class", a_cls)
    m.set_editor_property("relative_scale3d", unreal.Vector(scale, scale, scale))
    log("  Mesh -> %s / %s / escala %.3f" % (m.get_editor_property("skeletal_mesh_asset").get_name(), m.get_editor_property("anim_class").get_name(), scale))
try_block("CDO Mesh", cdo_setup)
def graph_setup():
    if "IndicePersonaje" not in [str(v) for v in L.list_member_variable_names(fpc, False)]:
        L.add_member_variable(fpc, "IndicePersonaje", L.get_basic_type_by_name("int"))
    L.set_blueprint_variable_replication(fpc, "IndicePersonaje", unreal.BlueprintVariableReplication.REP_NOTIFY)
    ge = graph(fpc, "EventGraph")
    names = ge.list_available_nodes([])
    c = [x for x in names if x.lower().replace(" ", "").endswith("eventopossessed") or x.lower().replace(" ", "").endswith("eventpossessed")]
    log("  candidatos Possessed: %s" % c)
    ev = ge.create_node_from_name(c[0], unreal.Vector2D(0, 2400), [])
    log("  Possessed pins %s" % [str(P.get_pin_name(p)) for p in L.list_all_pins(ev)])
    gpc = call(ge, "/Script/Engine.GameplayStatics:GetPlayerController", ev, 250, 200)
    eq = call(ge, "/Script/Engine.KismetMathLibrary:EqualEqual_ObjectObject", ev, 450, 150)
    link(pin(ev, "NewController", OUT_), pin(eq, "A", IN_)); link(pin(gpc, "ReturnValue", OUT_), pin(eq, "B", IN_))
    b = branch(ge, ev, 700, 0); link(then(ev), exec_in(b)); link(pin(eq, "ReturnValue", OUT_), pin(b, "Condition", IN_))
    s0 = ge.add_set_member_variable_node("IndicePersonaje"); place(s0, ev, 1000, -80); setv(pin(s0, "IndicePersonaje", IN_), "0")
    s1 = ge.add_set_member_variable_node("IndicePersonaje"); place(s1, ev, 1000, 120); setv(pin(s1, "IndicePersonaje", IN_), "1")
    link(then(b, "then"), exec_in(s0)); link(then(b, "else"), exec_in(s1))
    # OnRep: cambia malla + animacion del cuerpo
    oge = graph(fpc, "OnRep_IndicePersonaje")
    oe = [n for n in oge.list_all_nodes() if n.get_class().get_name() == "K2Node_FunctionEntry"][0]
    gi = oge.add_get_member_variable_node("IndicePersonaje"); place(gi, oe, 100, 200)
    ieq = call(oge, "/Script/Engine.KismetMathLibrary:EqualEqual_IntInt", oe, 250, 200)
    link(pin(gi, "IndicePersonaje", OUT_), pin(ieq, "A", IN_)); setv(pin(ieq, "B", IN_), "0")
    ob = branch(oge, oe, 450, 0); link(then(oe), exec_in(ob)); link(pin(ieq, "ReturnValue", OUT_), pin(ob, "Condition", IN_))
    gm = oge.add_get_member_variable_node("Mesh", "/Script/Engine.Character"); place(gm, oe, 600, 300)
    if gm is None: err("no Get Mesh"); return
    mout = [p for p in L.list_all_pins(gm) if P.get_pin_direction(p) == OUT_][0]
    for row, (mesh, cls, outname) in enumerate([(a_mesh, a_cls, "then"), (r_mesh, r_cls, "else")]):
        sm = call(oge, "/Script/Engine.SkeletalMeshComponent:SetSkeletalMeshAsset", oe, 800, row * 250 - 80)
        sa = call(oge, "/Script/Engine.SkeletalMeshComponent:SetAnimInstanceClass", oe, 1100, row * 250 - 80)
        log("  SetMesh pins %s / SetAnim pins %s" % ([str(P.get_pin_name(p)) for p in L.list_all_pins(sm)], [str(P.get_pin_name(p)) for p in L.list_all_pins(sa)]))
        link(then(ob, outname), exec_in(sm)); link(then(sm), exec_in(sa))
        link(mout, pin(sm, "self", IN_)); link(mout, pin(sa, "self", IN_))
        setv(pin(sm, "NewMesh", IN_), mesh.get_path_name()); setv(pin(sa, "NewClass", IN_), cls.get_path_name())
try_block("Grafo IndicePersonaje", graph_setup)
compile_bp(fpc)
# Bonus: el companero (malla de Anakin) deja la pose T y usa las animaciones retargeteadas
comp = unreal.load_asset("/Game/BackrUms/Companion/BP_Companion")
def companion():
    m = unreal.get_default_object(comp.generated_class()).get_editor_property("mesh")
    m.set_editor_property("animation_mode", unreal.AnimationMode.ANIMATION_BLUEPRINT)
    m.set_editor_property("anim_class", a_cls)
    log("  Companion anim -> %s" % m.get_editor_property("anim_class").get_name())
try_block("BP_Companion", companion)
compile_bp(comp)
if ERRORS: log("HAY ERRORES -> no se guarda")
else:
    save(fpc); save(comp)
flush(OUT)
unreal.log("[MP] personajes3 terminado, errores=%d" % len(ERRORS))
