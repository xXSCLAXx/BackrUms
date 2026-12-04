# -*- coding: utf-8 -*-
# Logica de WBP_MenuConexion: Hostear (listen server), Unirse por IP, Local, Salir
import sys, importlib
sys.path.append("C:/Users/sevic/Documents/Unreal Projects/BackrUrms 5.8/Tools")
import mp_lib; importlib.reload(mp_lib)
from mp_lib import *
OUT = "C:/Users/sevic/Documents/Unreal Projects/BackrUrms 5.8/Tools/mp_menu_graph_log.txt"
MAP = "/Game/BackrUms/Maps/LVL_Combined"
w = unreal.load_asset("/Game/BackrUms/Network/WBP_MenuConexion")
ge = graph(w, "EventGraph")
# reinicia el grafo (solo contiene los eventos por defecto + lo que crea este script)
keep = [n for n in ge.list_all_nodes() if n.get_class().get_name() == "K2Node_Event"]
extra = [n for n in ge.list_all_nodes() if n not in keep]
for n in extra:
    for p in L.list_all_pins(n): P.break_pin_links(p)
if extra: ge.remove_nodes(extra)
for n in keep:
    for p in L.list_all_pins(n): P.break_pin_links(p)
log("limpiados %d nodos" % len(extra))
if True:
    cons = ge.find_event_node("Construct")
    if cons is None:
        cons = L.add_event_override(w, "Construct", unreal.Vector2D(0, 600))
    log("Construct = %s" % cons)
    prev = then(cons)
    x = 0
    handlers = {}
    for i, (btn, evname) in enumerate([("BtnHostear", "AlHostear"), ("BtnUnirse", "AlUnirse"), ("BtnLocal", "AlJugarLocal"), ("BtnSalir", "AlSalir")]):
        g = ge.add_get_member_variable_node(btn); place(g, cons, 250 + i * 350, 200)
        b = ge.create_node_from_name("Botón|Evento|BindEventtoOnClicked", unreal.Vector2D(0, 0), [])
        if b is None: err("no se pudo crear BindEventtoOnClicked"); break
        place(b, cons, 250 + i * 350, 0)
        log("bind pins %s" % [str(P.get_pin_name(p)) for p in L.list_all_pins(b)])
        link(prev, exec_in(b))
        link(pin(g, btn, OUT_), pin(b, "self", IN_))
        ce = ge.add_custom_event_node(evname); place(ce, cons, 250 + i * 350, 400 + 0)
        link(pin(ce, "OutputDelegate", OUT_), pin(b, "Delegate", IN_))
        prev = then(b)
        handlers[evname] = ce
    # Hostear: OpenLevel(LVL_Combined, options "listen")
    ce = handlers.get("AlHostear")
    if ce:
        ce.set_node_pos(0, 1100) if False else None
        ol = call(ge, "/Script/Engine.GameplayStatics:OpenLevel", ce, 300, 700)
        place(ce, cons, 0, 1000); place(ol, cons, 300, 1000)
        setv(pin(ol, "LevelName", IN_), MAP); setv(pin(ol, "Options", IN_), "listen")
        link(then(ce), exec_in(ol))
    # Unirse: "open " + IP (127.0.0.1 si esta vacio)
    ce = handlers.get("AlUnirse")
    if ce:
        place(ce, cons, 0, 1300)
        gip = ge.add_get_member_variable_node("TxtIP"); place(gip, cons, 0, 1450)
        gt = call(ge, "/Script/UMG.EditableTextBox:GetText", cons, 200, 1450)
        ts = call(ge, "/Script/Engine.KismetTextLibrary:Conv_TextToString", cons, 400, 1450)
        tr = call(ge, "/Script/Engine.KismetStringLibrary:Trim", cons, 600, 1450)
        em = call(ge, "/Script/Engine.KismetStringLibrary:IsEmpty", cons, 800, 1550)
        sel = call(ge, "/Script/Engine.KismetMathLibrary:SelectString", cons, 1000, 1450)
        cat = call(ge, "/Script/Engine.KismetStringLibrary:Concat_StrStr", cons, 1200, 1450)
        cmd = call(ge, "/Script/Engine.KismetSystemLibrary:ExecuteConsoleCommand", cons, 1400, 1300)
        link(pin(gip, "TxtIP", OUT_), pin(gt, "self", IN_))
        link(pin(gt, "ReturnValue", OUT_), pin(ts, "InText", IN_))
        link(pin(ts, "ReturnValue", OUT_), pin(tr, "SourceString", IN_))
        link(pin(tr, "ReturnValue", OUT_), pin(em, "InString", IN_))
        setv(pin(sel, "A", IN_), "127.0.0.1")
        link(pin(tr, "ReturnValue", OUT_), pin(sel, "B", IN_))
        link(pin(em, "ReturnValue", OUT_), pin(sel, "bPickA", IN_))
        setv(pin(cat, "A", IN_), "open ")
        link(pin(sel, "ReturnValue", OUT_), pin(cat, "B", IN_))
        link(pin(cat, "ReturnValue", OUT_), pin(cmd, "Command", IN_))
        link(then(ce), exec_in(cmd))
    # Local (pantalla dividida, como antes)
    ce = handlers.get("AlJugarLocal")
    if ce:
        place(ce, cons, 0, 1800)
        ol = call(ge, "/Script/Engine.GameplayStatics:OpenLevel", cons, 300, 1800)
        setv(pin(ol, "LevelName", IN_), MAP)
        link(then(ce), exec_in(ol))
    # Salir
    ce = handlers.get("AlSalir")
    if ce:
        place(ce, cons, 0, 2100)
        q = call(ge, "/Script/Engine.KismetSystemLibrary:QuitGame", cons, 300, 2100)
        op = call(ge, "/Script/Engine.GameplayStatics:GetPlayerController", cons, 100, 2250)
        link(pin(op, "ReturnValue", OUT_), pin(q, "SpecificPlayer", IN_))
        link(then(ce), exec_in(q))
compile_bp(w)
for n in ge.list_all_nodes():
    log("NODE %s" % L.get_node_title(n).replace('\n', ' '))
    for p in L.list_all_pins(n):
        cs = ["%s.%s" % (L.get_node_title(P.get_owning_node(c)).replace('\n', ' '), P.get_pin_name(c)) for c in P.list_connected_pins(p)]
        if cs or P.get_pin_value(p): log("   %s = %r -> %s" % (P.get_pin_name(p), P.get_pin_value(p), cs))
if not ERRORS: save(w)
flush(OUT)
unreal.log("[MP] menu graph terminado, errores=%d" % len(ERRORS))
