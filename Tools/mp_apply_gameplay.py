# -*- coding: utf-8 -*-
# Aplica la logica de red (listen server) a los Blueprints de gameplay de BackrUms.
# Uso (consola del editor):  py "C:/Users/sevic/Documents/Unreal Projects/BackrUrms 5.8/Tools/mp_apply_gameplay.py"
import sys, importlib
sys.path.append("C:/Users/sevic/Documents/Unreal Projects/BackrUrms 5.8/Tools")
import mp_lib; importlib.reload(mp_lib)
from mp_lib import *
OUT = "C:/Users/sevic/Documents/Unreal Projects/BackrUrms 5.8/Tools/mp_apply_gameplay_log.txt"
NOTIFY = unreal.BlueprintVariableReplication.REP_NOTIFY
REPL = unreal.BlueprintVariableReplication.REPLICATED
TRAVEL = "ServerTravel /Game/BackrUms/Maps/LVL_Combined"
FPC = "/Game/FirstPerson/Blueprints/BP_FirstPersonCharacter.BP_FirstPersonCharacter_C"

def net_restart_chain(ge, from_out, standalone_in, ref):
    """from_out -> [IsStandalone? -> standalone_in : (HasAuthority? -> ServerTravel)]"""
    b1 = standalone_branch(ge, ref, 0, 300)
    P.break_pin_links(from_out)
    link(from_out, exec_in(b1))
    link(then(b1, "then"), standalone_in)
    b2 = auth_branch(ge, ref, 300, 300)
    link(then(b1, "else"), exec_in(b2))
    cmd = call(ge, "/Script/Engine.KismetSystemLibrary:ExecuteConsoleCommand", ref, 600, 300)
    setv(pin(cmd, "Command", IN_), TRAVEL)
    link(then(b2, "then"), exec_in(cmd))

def try_block(name, fn):
    log("== " + name)
    try: fn()
    except Exception as e:
        import traceback; err("%s: %s\n%s" % (name, e, traceback.format_exc()))

# ---------------------------------------------------------------- BP_Salida (fase 1)
salida = unreal.load_asset("/Game/BackrUms/Blueprints/BP_Salida")
def salida_phase1():
    set_cdo(salida, {"replicates": True, "always_relevant": True})
    # Reiniciar: en red -> ServerTravel desde el servidor; en local se mantiene lo original
    ge = graph(salida, "Reiniciar")
    entry = node(ge, "K2Node_FunctionEntry_0"); remove_lp = node(ge, "K2Node_CallFunction_2")
    net_restart_chain(ge, then(entry), exec_in(remove_lp), entry)
    # LlaveObtenida queda solo como mensaje (el bool ahora es RepNotify)
    ge = graph(salida, "LlaveObtenida")
    entry = node(ge, "K2Node_FunctionEntry_0"); setn = node(ge, "K2Node_VariableSet_0"); cw = node(ge, "K2Node_CreateWidget_0")
    P.break_pin_links(then(entry)); P.break_pin_links(exec_in(setn)); P.break_pin_links(then(setn))
    ge.remove_nodes([setn])
    link(then(entry), exec_in(cw))
    # MarcarLlave (solo servidor): pone LlaveRecogida = true (dispara OnRep en todos)
    set_rep(salida, "LlaveRecogida", NOTIFY)
    fge = G.create_and_edit_function_graph(salida, "MarcarLlave")
    fentry = [n for n in fge.list_all_nodes() if n.get_class().get_name() == "K2Node_FunctionEntry"][0]
    s = fge.add_set_member_variable_node("LlaveRecogida"); place(s, fentry, 300, 0)
    setv(pin(s, "LlaveRecogida", IN_), "true")
    link(then(fentry), exec_in(s))
    # OnRep_LlaveRecogida -> si es true, mostrar mensaje "Llave obtenida"
    oge = graph(salida, "OnRep_LlaveRecogida")
    oentry = [n for n in oge.list_all_nodes() if n.get_class().get_name() == "K2Node_FunctionEntry"][0]
    b = branch(oge, oentry, 300, 0)
    g = oge.add_get_member_variable_node("LlaveRecogida"); place(g, oentry, 100, 160)
    link(pin(g, "LlaveRecogida", OUT_), pin(b, "Condition", IN_))
    link(then(oentry), exec_in(b))
    c = call(oge, "/Game/BackrUms/Blueprints/BP_Salida.BP_Salida_C:LlaveObtenida", oentry, 600, 0)
    if c is None:
        c = call(oge, "/Game/BackrUms/Blueprints/BP_Salida.SKEL_BP_Salida_C:LlaveObtenida", oentry, 600, 0)
    if c: link(then(b, "then"), exec_in(c))
try_block("BP_Salida fase 1", salida_phase1)
compile_bp(salida)

# ---------------------------------------------------------------- BP_Llave
llave = unreal.load_asset("/Game/BackrUms/Blueprints/BP_Llave")
def llave_fix():
    set_cdo(llave, {"replicates": True, "always_relevant": True})
    ge = graph(llave, "EventGraph")
    cast = node(ge, "K2Node_DynamicCast_0"); rec = node(ge, "K2Node_CallFunction_1")
    b = auth_branch(ge, cast, 350, 200)
    P.break_pin_links(then(cast)); link(then(cast), exec_in(b)); link(then(b, "then"), exec_in(rec))
    # Recoger: LlaveObtenida -> MarcarLlave (servidor)
    ge = graph(llave, "Recoger")
    entry = node(ge, "K2Node_FunctionEntry_0"); old = node(ge, "K2Node_CallFunction_1"); gs = node(ge, "K2Node_VariableGet_0")
    c = call(ge, "/Game/BackrUms/Blueprints/BP_Salida.BP_Salida_C:MarcarLlave", old, 0, 200)
    P.break_pin_links(exec_in(old)); P.break_pin_links(pin(old, "self", IN_))
    ge.remove_nodes([old])
    link(then(entry), exec_in(c)); link(pin(gs, "Salida", OUT_), pin(c, "self", IN_))
try_block("BP_Llave", llave_fix)
compile_bp(llave)

# ---------------------------------------------------------------- BP_Door
door = unreal.load_asset("/Game/BackrUms/Blueprints/BP_Door")
def door_fix():
    set_cdo(door, {"replicates": True, "always_relevant": True})
    set_rep(door, "TargetAlpha", REPL)
    ge = graph(door, "EventGraph")
    for ev, setn, dy in [("K2Node_ComponentBoundEvent_0", "K2Node_VariableSet_0", 0), ("K2Node_ComponentBoundEvent_1", "K2Node_VariableSet_1", 0)]:
        e = node(ge, ev); s = node(ge, setn)
        b = auth_branch(ge, e, 300, 250)
        P.break_pin_links(then(e)); link(then(e), exec_in(b)); link(then(b, "then"), exec_in(s))
try_block("BP_Door", door_fix)
compile_bp(door)

# ---------------------------------------------------------------- BP_ZonaAparicion
zona = unreal.load_asset("/Game/BackrUms/Blueprints/BP_ZonaAparicion")
def zona_fix():
    set_cdo(zona, {"replicates": True, "always_relevant": True})
    ge = graph(zona, "EventGraph")
    e = node(ge, "K2Node_ComponentBoundEvent_0"); ap = node(ge, "K2Node_CallFunction_0")
    b = auth_branch(ge, e, 300, 250)
    P.break_pin_links(then(e)); link(then(e), exec_in(b)); link(then(b, "then"), exec_in(ap))
try_block("BP_ZonaAparicion", zona_fix)
compile_bp(zona)

# ---------------------------------------------------------------- BP_Criatura (fase 1)
cri = unreal.load_asset("/Game/BackrUms/Blueprints/BP_Criatura")
def criatura_phase1():
    set_cdo(cri, {"always_relevant": True})
    ge = graph(cri, "EventGraph")
    # Variables replicadas con notificacion
    L.add_member_variable(cri, "Aparecida", L.get_basic_type_by_name("bool"))
    set_rep(cri, "Aparecida", NOTIFY)
    set_rep(cri, "Atrapado", NOTIFY)
    # Aparecer (servidor) -> Aparecida = true ; AplicarAparicion (todos) -> mostrar/colision/timer
    ap = node(ge, "K2Node_CustomEvent_1"); hide_off = node(ge, "K2Node_CallFunction_45")
    P.break_pin_links(then(ap))
    s = ge.add_set_member_variable_node("Aparecida"); place(s, ap, 300, -200)
    setv(pin(s, "Aparecida", IN_), "true"); link(then(ap), exec_in(s))
    aplica = ge.add_custom_event_node("AplicarAparicion"); place(aplica, ap, 0, 200)
    link(then(aplica), exec_in(hide_off))
    # Atrapado: Set Atrapado (servidor) dispara OnRep; MostrarAtrapado (todos) -> sonido, mensaje, reinicio
    set_atr = node(ge, "K2Node_VariableSet_4"); snd = node(ge, "K2Node_CallFunction_0")
    P.break_pin_links(then(set_atr))
    mostrar = ge.add_custom_event_node("MostrarAtrapado"); place(mostrar, snd, -350, 250)
    link(then(mostrar), exec_in(snd))
    # Reinicio tras el Delay: local -> OpenLevel original ; red -> ServerTravel (solo servidor)
    delay = node(ge, "K2Node_CallFunction_39"); ol = node(ge, "K2Node_CallFunction_40")
    net_restart_chain(ge, then(delay), exec_in(ol), delay)
    # Perseguir: solo servidor, persigue al jugador mas cercano (cooperativo)
    per = node(ge, "K2Node_CustomEvent_0"); mv = node(ge, "K2Node_CallFunction_4")
    gpc = node(ge, "K2Node_CallFunction_6"); dist = node(ge, "K2Node_CallFunction_32"); lt = node(ge, "K2Node_PromotableOperator_3")
    b = auth_branch(ge, per, 250, -250)
    gaa = call(ge, "/Script/Engine.GameplayStatics:GetAllActorsOfClass", per, 550, -250)
    setv(pin(gaa, "ActorClass", IN_), FPC)
    loc = call(ge, "/Script/Engine.Actor:K2_GetActorLocation", per, 550, -50)
    near = call(ge, "/Script/Engine.GameplayStatics:FindNearestActor", per, 850, -50)
    P.break_pin_links(then(per))
    link(then(per), exec_in(b)); link(then(b, "then"), exec_in(gaa)); link(then(gaa), exec_in(mv))
    link(pin(loc, "ReturnValue", OUT_), pin(near, "Origin", IN_))
    if not link(pin(gaa, "OutActors", OUT_), pin(near, "ActorsToCheck", IN_)):
        setv(pin(gaa, "ActorClass", IN_), "/Script/Engine.Character")
        link(pin(gaa, "OutActors", OUT_), pin(near, "ActorsToCheck", IN_))
    P.break_pin_links(pin(mv, "Goal", IN_))
    link(pin(near, "ReturnValue", OUT_), pin(mv, "Goal", IN_))
    P.break_pin_links(pin(lt, "A", IN_))
    link(pin(near, "Distance", OUT_), pin(lt, "A", IN_))
    P.break_pin_links(pin(dist, "OtherActor", IN_))
    ge.remove_nodes([dist])
try_block("BP_Criatura fase 1", criatura_phase1)
compile_bp(cri)

def criatura_phase2():
    for repname, var, ev in [("OnRep_Aparecida", "Aparecida", "AplicarAparicion"), ("OnRep_Atrapado", "Atrapado", "MostrarAtrapado")]:
        oge = graph(cri, repname)
        oentry = [n for n in oge.list_all_nodes() if n.get_class().get_name() == "K2Node_FunctionEntry"][0]
        b = branch(oge, oentry, 300, 0)
        g = oge.add_get_member_variable_node(var); place(g, oentry, 100, 160)
        link(pin(g, var, OUT_), pin(b, "Condition", IN_))
        link(then(oentry), exec_in(b))
        c = call(oge, "/Game/BackrUms/Blueprints/BP_Criatura.BP_Criatura_C:" + ev, oentry, 600, 0)
        if c: link(then(b, "then"), exec_in(c))
try_block("BP_Criatura fase 2", criatura_phase2)
compile_bp(cri)
cf = unreal.load_asset("/Game/BackrUms/Blueprints/BP_Criatura_CF")
set_cdo(cf, {"always_relevant": True})
compile_bp(cf)

# ---------------------------------------------------------------- Level Blueprint LVL1_University_Danner
lvlbp = unreal.load_object(None, "/Game/BackrUms/Maps/LVL1_University_Danner.LVL1_University_Danner:PersistentLevel.LVL1_University_Danner")
def level_fix():
    ge = graph(lvlbp, "EventGraph")
    bp_ev = node(ge, "K2Node_Event_0"); create = node(ge, "K2Node_CallFunction_0")
    b = standalone_branch(ge, bp_ev, 250, 150)
    P.break_pin_links(then(bp_ev)); link(then(bp_ev), exec_in(b)); link(then(b, "then"), exec_in(create))
    tick = node(ge, "K2Node_Event_1"); mv = node(ge, "K2Node_CallFunction_11")
    b2 = standalone_branch(ge, tick, 250, 250)
    P.break_pin_links(then(tick)); link(then(tick), exec_in(b2)); link(then(b2, "then"), exec_in(mv))
try_block("LevelBP LVL1_University_Danner", level_fix)
compile_bp(lvlbp)

# ---------------------------------------------------------------- Guardado
if ERRORS:
    log("HAY ERRORES -> NO se guarda nada. Revisa el log.")
else:
    for a in [salida, llave, door, zona, cri, cf]: save(a)
    ok = EAL.save_asset("/Game/BackrUms/Maps/LVL1_University_Danner", False)
    log("  saved level LVL1_University_Danner: %s" % ok)
flush(OUT)
unreal.log("[MP] apply_gameplay terminado, errores=%d" % len(ERRORS))
