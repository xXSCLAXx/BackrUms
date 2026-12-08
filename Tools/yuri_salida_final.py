# -*- coding: utf-8 -*-
# Salida final (la U): siguen haciendo falta LOS DOS jugadores en la zona para ganar, pero el aviso ya no
# desaparece a los 2.5 s. Mientras uno este dentro y el otro no, se ve fijo "Falta un jugador en la salida · N m"
# (N = distancia del que falta), actualizado cada ~0.5 s. Se quita si el que estaba dentro sale, al ganar o
# al acabarse el tiempo.
#   MsgEspera: QuitarMsg -> [Terminado? fin] -> GetAllActorsOfClass(jugador) -> mensaje con distancia
#              -> temporizador "Comprobar" (0.5 s) en vez de "QuitarMsg" (2.5 s): Comprobar vuelve a elegir
#              MsgEspera / MsgVictoria / QuitarMsg segun quien este dentro.
# Con el editor de Unreal CERRADO:
#   UnrealEditor.exe BackrUrms.uproject "-ExecCmds=py C:/backrums/Tools/yuri_salida_final.py --quit"
import os, sys, importlib, traceback
import unreal
_T = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()), "Tools")
if _T not in sys.path:
    sys.path.append(_T)
import mp_lib; importlib.reload(mp_lib)
import yuri_lib; importlib.reload(yuri_lib)
from yuri_lib import *

OUT = os.path.join(LOGDIR, "salida_final_log.txt")
QUIT = "--quit" in sys.argv
SF = BP + "BP_SalidaFinal"


def aviso_espera():
    sf = unreal.load_asset(SF)
    ge = graph(sf, "MsgEspera")
    reset_spawners()
    e = entry_of(ge)
    tm = [n for n in ge.list_all_nodes() if "SetTimer" in L.get_node_title(n).replace(" ", "")]
    if len(tm) != 1:
        err("MsgEspera: se esperaba 1 temporizador, hay %d" % len(tm)); return
    tm = tm[0]
    if P.get_pin_value(pin(tm, "FunctionName", IN_)) == "Comprobar":
        log("  MsgEspera ya tiene el aviso fijo"); return
    st = [n for n in ge.list_all_nodes() if L.get_node_title(n).replace(" ", "").startswith("SetText")][0]
    cw = [n for n in ge.list_all_nodes() if n.get_class().get_name() == "K2Node_CreateWidget"][0]
    q = P.get_owning_node(P.list_connected_pins(exec_in(cw))[0])        # QuitarMsg -> Crear widget
    # QuitarMsg -> Rama(!Terminado) -> GetAllActorsOfClass -> Crear widget
    P.break_pin_links(exec_in(cw))
    b = branch(ge, q, 250, 0)
    link(then(q), exec_in(b))
    X = Expr(ge, q, 250, 300)
    link(X.not_(X.var("Terminado")), pin(b, "Condition", IN_))
    ga = call(ge, GS + "GetAllActorsOfClass", q, 500, 0)
    setv(pin(ga, "ActorClass", IN_), CH_C)
    link(then(b, "then"), exec_in(ga)); link(then(ga), exec_in(cw))
    # distancia del jugador mas lejano a la salida (el que falta)
    Y = Expr(ge, q, 500, 600)
    ds = []
    for i in (0, 1):
        g = call(ge, KA + "Array_Get", q, 700 + i * 250, 250)
        link(pin(ga, "OutActors", OUT_), pin_like(g, "TargetArray")); setv(pin_like(g, "Index"), str(i))
        ds.append(Y.r(ACT + "GetDistanceTo", OtherActor=pin_like(g, "Item", OUT_)))
    m = Y.r(KM + "FTrunc", A=Y.add(Y.mul(Y.fmax(ds[0], ds[1]), 0.01), 0.5))
    texto = Y.cat("Falta un jugador en la salida  ·  ", Y.r(KSTR + "Conv_IntToString", InInt=m), " m")
    link(Y.r(KT + "Conv_StringToText", InString=texto), pin(st, "InText", IN_))
    # vuelve a comprobar en vez de quitar el mensaje
    setv(pin(tm, "FunctionName", IN_), "Comprobar")
    setv(pin(tm, "Time", IN_), "0.5")
    compile_bp(sf); save(sf)
    log("  BP_SalidaFinal: aviso fijo con distancia mientras falte un jugador")


def quitar_al_ganar():
    """Al ganar se quita el aviso (si no, queda debajo de la pantalla ESCAPARON: el juego se pausa y el
    temporizador que lo renovaba ya no corre)."""
    sf = unreal.load_asset(SF)
    ge = graph(sf, "MsgVictoria")
    e = entry_of(ge)
    sig = [P.get_owning_node(q) for q in P.list_connected_pins(then(e))]
    if any("QuitarMsg" in str(L.get_node_title(n)) for n in sig):
        log("  MsgVictoria ya quita el aviso"); return
    q = call(ge, BP + "BP_SalidaFinal.BP_SalidaFinal_C:QuitarMsg", e, 150, -200)
    insert_after(then(e), exec_in(q), then(q))
    compile_bp(sf); save(sf)
    log("  BP_SalidaFinal: MsgVictoria quita el aviso")


def terminar():
    flush(OUT)
    if QUIT:
        unreal.SystemLibrary.execute_console_command(None, "QUIT_EDITOR")


try:
    try_block("aviso de espera en la salida final", aviso_espera)
    try_block("quitar el aviso al ganar", quitar_al_ganar)
except Exception:
    err(traceback.format_exc())
terminar()
