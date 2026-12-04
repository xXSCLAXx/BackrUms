# -*- coding: utf-8 -*-
# 1) Spawn de ambos jugadores en el aula (PlayerStart / PlayerStart2 de LVL1_University_Danner)
# 2) BP_Door: ya no se abre sola; se abre/cierra con E (servidor autoritativo) + aviso "Presiona E"
import sys, importlib
sys.path.append("C:/Users/sevic/Documents/Unreal Projects/BackrUrms 5.8/Tools")
import mp_lib; importlib.reload(mp_lib)
from mp_lib import *
OUT = "C:/Users/sevic/Documents/Unreal Projects/BackrUrms 5.8/Tools/mp_aula_puerta_log.txt"
FPC_PATH = "/Game/FirstPerson/Blueprints/BP_FirstPersonCharacter"
DOOR_C = "/Game/BackrUms/Blueprints/BP_Door.BP_Door_C"
MSG_C = "/Game/BackrUms/UI/WBP_Mensaje.WBP_Mensaje_C"

def try_block(name, fn):
    log("== " + name)
    try: fn()
    except Exception as e:
        import traceback; err("%s: %s\n%s" % (name, e, traceback.format_exc()))

# ------------------------------------------------------------ 1) PlayerStarts en el aula
def mover_starts():
    les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    if world.get_name() != "LVL_Combined":
        les.load_level("/Game/BackrUms/Maps/LVL_Combined")
        world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    acts = unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors()
    starts = sorted([a for a in acts if isinstance(a, unreal.PlayerStart) and "University_Danner" in a.get_level().get_path_name()], key=lambda a: a.get_actor_label())
    log("starts: %s" % [a.get_actor_label() for a in starts])
    # fondo del aula (pared trasera en Y=-481, piso Z=-315), en los pasillos entre filas, mirando a la pizarra (+Y)
    spots = [unreal.Vector(150010.0, -405.0, -218.0), unreal.Vector(150305.0, -405.0, -218.0)]
    for a, p in zip(starts, spots):
        a.modify()
        a.set_actor_location(p, False, True)
        a.set_actor_rotation(unreal.Rotator(0.0, 0.0, 90.0), True)
        log("  %s -> %s yaw=%s" % (a.get_actor_label(), a.get_actor_location(), a.get_actor_rotation().yaw))
        # comprobacion de espacio libre (capsula del jugador)
        hits = unreal.SystemLibrary.capsule_overlap_actors(world, p, 40.0, 92.0, [unreal.ObjectTypeQuery.OBJECT_TYPE_QUERY1, unreal.ObjectTypeQuery.OBJECT_TYPE_QUERY2], None, [a])
        log("     solapes: %s" % [h.get_actor_label() for h in (hits[1] if isinstance(hits, tuple) else hits or [])])
try_block("PlayerStarts", mover_starts)

# ------------------------------------------------------------ 2a) BP_Door
door = unreal.load_asset("/Game/BackrUms/Blueprints/BP_Door")
def door_fix():
    ge = graph(door, "EventGraph")
    begin = node(ge, "K2Node_ComponentBoundEvent_0"); endov = node(ge, "K2Node_ComponentBoundEvent_1")
    cast_old = node(ge, "K2Node_DynamicCast_0"); cw_old = node(ge, "K2Node_CreateWidget_0")
    set1 = node(ge, "K2Node_VariableSet_0"); set0 = node(ge, "K2Node_VariableSet_1")
    # quitar apertura automatica por solapamiento (ramas HasAuthority + sets)
    rm = []
    for ev in (begin, endov):
        for t in list(P.list_connected_pins(then(ev))):
            rm.append(P.get_owning_node(t))
    for n in rm:
        for p in L.list_all_pins(n):
            if str(P.get_pin_name(p)) == "Condition":
                for c in P.list_connected_pins(p): rm.append(P.get_owning_node(c))
    rm += [set1, set0, cw_old]
    rm = [n for i, n in enumerate(rm) if n is not None and n not in rm[:i]]
    for n in rm:
        for p in L.list_all_pins(n): P.break_pin_links(p)
    ge.remove_nodes(rm); log("  quitados %d nodos de auto-apertura" % len(rm))
    # variable para el aviso
    ok = L.add_member_variable(door, "AvisoPuerta", L.get_object_reference_type(unreal.load_object(None, MSG_C)))
    log("  var AvisoPuerta: %s" % ok)
    # --- Begin overlap: aviso "Presiona E" solo para el jugador local
    link(then(begin), exec_in(cast_old))
    b = branch(ge, cast_old, 350, 0)
    loc = call(ge, "/Script/Engine.Pawn:IsLocallyControlled", cast_old, 350, 160)
    link(pin(cast_old, "AsBP First Person Character", OUT_), pin(loc, "self", IN_))
    link(pin(loc, "ReturnValue", OUT_), pin(b, "Condition", IN_))
    link(then(cast_old), exec_in(b))
    cw = ge.create_node_from_name("InterfazDeUsuario|Crearwidget", unreal.Vector2D(0, 0), []); place(cw, cast_old, 650, 0)
    setv(pin(cw, "Class", IN_), MSG_C)
    gpc = call(ge, "/Script/Engine.GameplayStatics:GetPlayerController", cast_old, 650, 200)
    link(pin(gpc, "ReturnValue", OUT_), pin(cw, "OwningPlayer", IN_))
    link(then(b, "then"), exec_in(cw))
    gtm = ge.add_get_member_variable_node("TextoMensaje", MSG_C); place(gtm, cast_old, 950, 200)
    link(pin(cw, "ReturnValue", OUT_), pin(gtm, "self", IN_))
    st = call(ge, "/Script/UMG.TextBlock:SetText", cast_old, 1150, 0)
    link(pin(gtm, "TextoMensaje", OUT_), pin(st, "self", IN_))
    setv(pin(st, "InText", IN_), 'NSLOCTEXT("BackrUms", "AvisoPuerta", "Presiona E para abrir / cerrar la puerta")')
    link(then(cw), exec_in(st))
    add = call(ge, "/Script/UMG.UserWidget:AddToViewport", cast_old, 1450, 0)
    link(then(st), exec_in(add)); link(pin(cw, "ReturnValue", OUT_), pin(add, "self", IN_))
    sv = ge.add_set_member_variable_node("AvisoPuerta"); place(sv, cast_old, 1700, 0)
    link(then(add), exec_in(sv)); link(pin(cw, "ReturnValue", OUT_), pin(sv, "AvisoPuerta", IN_))
    # --- End overlap: quitar aviso del jugador local
    cast2 = ge.create_node_from_name("Utilidades|Casting|CastToBP_FirstPersonCharacter", unreal.Vector2D(0, 0), [])
    if cast2 is None: err("no se pudo crear Cast To BP_FirstPersonCharacter")
    place(cast2, endov, 350, 0)
    link(then(endov), exec_in(cast2)); link(pin(endov, "OtherActor", OUT_), pin(cast2, "Object", IN_))
    b2 = branch(ge, endov, 700, 0)
    loc2 = call(ge, "/Script/Engine.Pawn:IsLocallyControlled", endov, 700, 160)
    link(pin(cast2, "AsBP First Person Character", OUT_), pin(loc2, "self", IN_))
    link(pin(loc2, "ReturnValue", OUT_), pin(b2, "Condition", IN_)); link(then(cast2), exec_in(b2))
    b3 = branch(ge, endov, 1000, 0)
    ga = ge.add_get_member_variable_node("AvisoPuerta"); place(ga, endov, 900, 200)
    iv = call(ge, "/Script/Engine.KismetSystemLibrary:IsValid", endov, 1000, 200)
    link(pin(ga, "AvisoPuerta", OUT_), pin(iv, "Object", IN_)); link(pin(iv, "ReturnValue", OUT_), pin(b3, "Condition", IN_))
    link(then(b2, "then"), exec_in(b3))
    rfp = call(ge, "/Script/UMG.Widget:RemoveFromParent", endov, 1300, 0)
    link(then(b3, "then"), exec_in(rfp)); link(pin(ga, "AvisoPuerta", OUT_), pin(rfp, "self", IN_))
    # --- Funcion Alternar (se llama en el servidor): TargetAlpha = TargetAlpha < 0.5 ? 1 : 0
    fge = G.create_and_edit_function_graph(door, "Alternar")
    fe = [n for n in fge.list_all_nodes() if n.get_class().get_name() == "K2Node_FunctionEntry"][0]
    s = fge.add_set_member_variable_node("TargetAlpha"); place(s, fe, 500, 0)
    g = fge.add_get_member_variable_node("TargetAlpha"); place(g, fe, 0, 200)
    less = call(fge, "/Script/Engine.KismetMathLibrary:Less_DoubleDouble", fe, 200, 200)
    sel = call(fge, "/Script/Engine.KismetMathLibrary:SelectFloat", fe, 350, 150)
    link(pin(g, "TargetAlpha", OUT_), pin(less, "A", IN_)); setv(pin(less, "B", IN_), "0.5")
    setv(pin(sel, "A", IN_), "1.0"); setv(pin(sel, "B", IN_), "0.0")
    link(pin(less, "ReturnValue", OUT_), pin(sel, "bPickA", IN_))
    link(pin(sel, "ReturnValue", OUT_), pin(s, "TargetAlpha", IN_))
    link(then(fe), exec_in(s))
try_block("BP_Door", door_fix)
compile_bp(door)

# ------------------------------------------------------------ 2b) BP_FirstPersonCharacter: tecla E
fpc = unreal.load_asset(FPC_PATH)
def fpc_fix():
    ge = graph(fpc, "EventGraph")
    # borrar el evento pegado sin usar ("CustomEvent")
    junk = [n for n in ge.list_all_nodes() if n.get_class().get_name() == "K2Node_CustomEvent" and L.get_node_title(n).startswith("CustomEvent")]
    if junk: ge.remove_nodes(junk); log("  quitado evento pegado sin usar")
    # Agachado "invisible": misma altura y velocidad -> solo sirve para avisar al servidor (CharacterMovement lo replica)
    cdo = unreal.get_default_object(fpc.generated_class())
    cap = cdo.get_editor_property("capsule_component")
    hh = cap.get_unscaled_capsule_half_height()
    cmc = cdo.get_editor_property("character_movement")
    nav = cmc.get_editor_property("nav_agent_props"); nav.set_editor_property("can_crouch", True)
    cmc.set_editor_property("nav_agent_props", nav)
    for prop, val in [("crouched_half_height", hh), ("max_walk_speed_crouched", cmc.get_editor_property("max_walk_speed"))]:
        try: cmc.set_editor_property(prop, val); log("  CMC %s=%s" % (prop, val))
        except Exception as e:
            try: cmc.call_method("SetCrouchedHalfHeight", (val,)); log("  CMC SetCrouchedHalfHeight(%s)" % val)
            except Exception as e2: err("CMC %s: %s / %s" % (prop, e, e2))
    # E pulsada -> Crouch ; E soltada -> UnCrouch
    ek = ge.create_node_from_name("Entrada|KeyboardEvents|E", unreal.Vector2D(0, 1700), [])
    if ek is None: err("no se pudo crear el evento de tecla E"); return
    log("  E pins %s" % [str(P.get_pin_name(p)) for p in L.list_all_pins(ek)])
    cr = call(ge, "/Script/Engine.Character:Crouch", ek, 300, 0)
    uc = call(ge, "/Script/Engine.Character:UnCrouch", ek, 300, 150)
    link(pin(ek, "Pressed", OUT_), exec_in(cr)); link(pin(ek, "Released", OUT_), exec_in(uc))
    # Servidor: al "agacharse" -> alterna la puerta mas cercana (si esta a < 350 uu)
    names = ge.list_available_nodes([])
    cands = [x for x in names if "startcrouch" in x.lower().replace(" ", "")]
    log("  candidatos OnStartCrouch: %s" % cands)
    evname = [x for x in cands if x.lower().startswith("a")] or cands
    if not evname: err("no hay nodo OnStartCrouch disponible"); return
    ev = ge.create_node_from_name(evname[0], unreal.Vector2D(0, 2000), [])
    if ev is None: err("no se pudo crear OnStartCrouch con %s" % evname[0]); return
    log("  OnStartCrouch %s pins %s" % (ev.get_name(), [str(P.get_pin_name(p)) for p in L.list_all_pins(ev)]))
    b = auth_branch(ge, ev, 300, 0)
    link(then(ev), exec_in(b))
    gaa = call(ge, "/Script/Engine.GameplayStatics:GetAllActorsOfClass", ev, 600, 0)
    setv(pin(gaa, "ActorClass", IN_), DOOR_C)
    link(then(b, "then"), exec_in(gaa))
    loc = call(ge, "/Script/Engine.Actor:K2_GetActorLocation", ev, 600, 200)
    near = call(ge, "/Script/Engine.GameplayStatics:FindNearestActor", ev, 900, 150)
    link(pin(loc, "ReturnValue", OUT_), pin(near, "Origin", IN_))
    link(pin(gaa, "OutActors", OUT_), pin(near, "ActorsToCheck", IN_))
    b2 = branch(ge, ev, 1200, 0)
    lt = call(ge, "/Script/Engine.KismetMathLibrary:Less_DoubleDouble", ev, 1100, 250)
    link(pin(near, "Distance", OUT_), pin(lt, "A", IN_)); setv(pin(lt, "B", IN_), "350.0")
    link(pin(lt, "ReturnValue", OUT_), pin(b2, "Condition", IN_))
    link(then(gaa), exec_in(b2))
    cd = ge.create_node_from_name("Utilidades|Casting|CastToBP_Door", unreal.Vector2D(0, 0), [])
    if cd is None: err("no se pudo crear Cast To BP_Door"); return
    place(cd, ev, 1500, 0)
    link(then(b2, "then"), exec_in(cd)); link(pin(near, "ReturnValue", OUT_), pin(cd, "Object", IN_))
    alt = call(ge, DOOR_C + ":Alternar", ev, 1800, 0)
    link(then(cd), exec_in(alt)); link(pin(cd, "AsBP Door", OUT_), pin(alt, "self", IN_))
try_block("BP_FirstPersonCharacter", fpc_fix)
compile_bp(fpc)

if ERRORS:
    log("HAY ERRORES -> no se guarda")
else:
    for a in (door, fpc): save(a)
    log("  saved level: %s" % EAL.save_asset("/Game/BackrUms/Maps/LVL1_University_Danner", False))
flush(OUT)
unreal.log("[MP] aula_puerta terminado, errores=%d" % len(ERRORS))
