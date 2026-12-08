# -*- coding: utf-8 -*-
# 1) Spawn de ambos jugadores en el aula (PlayerStart / PlayerStart2 de LVL1_University_Danner)
# 2) BP_Door: ya no se abre sola; se abre/cierra con E (servidor autoritativo) + aviso "Presiona E"
import sys, importlib
sys.path.append("C:/Users/sevic/Documents/Unreal Projects/BackrUrms 5.8/Tools")
import mp_lib; importlib.reload(mp_lib)
from mp_lib import *
OUT = "C:/Users/sevic/Documents/Unreal Projects/BackrUrms 5.8/Tools/mp_aula_puerta2_log.txt"
FPC_PATH = "/Game/FirstPerson/Blueprints/BP_FirstPersonCharacter"
DOOR_C = "/Game/BackrUms/Blueprints/BP_Door.BP_Door_C"
MSG_C = "/Game/BackrUms/UI/WBP_Mensaje.WBP_Mensaje_C"

def try_block(name, fn):
    log("== " + name)
    try: fn()
    except Exception as e:
        import traceback; err("%s: %s\n%s" % (name, e, traceback.format_exc()))


door = unreal.load_asset("/Game/BackrUms/Blueprints/BP_Door")
fpc = unreal.load_asset(FPC_PATH)
def fpc_fix():
    ge = graph(fpc, "EventGraph")
    if not [n for n in ge.list_all_nodes() if "Crouch" == L.get_node_title(n).split("\n")[0].strip() or L.get_node_title(n).startswith("Crouch")]:
        err("no encuentro el nodo Crouch creado antes"); return
    ev = L.add_event_override(fpc, "K2_OnStartCrouch", unreal.IntPoint(0, 2000))

    log("  OnStartCrouch %s" % ev)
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
try_block("BP_FirstPersonCharacter (resto)", fpc_fix)
compile_bp(fpc)
compile_bp(door)
if ERRORS:
    log("HAY ERRORES -> no se guarda")
else:
    for a in (door, fpc): save(a)
    log("  saved level: %s" % EAL.save_asset("/Game/BackrUms/Maps/LVL1_University_Danner", False))
flush(OUT)
unreal.log("[MP] aula_puerta2 terminado, errores=%d" % len(ERRORS))
