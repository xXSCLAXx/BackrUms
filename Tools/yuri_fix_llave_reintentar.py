# -*- coding: utf-8 -*-
# Arregla la llave (no avisaba a la salida) y agrega un menu "Reintentar" al ser atrapado.
# Uso (consola del editor):  py "<proyecto>/Tools/yuri_fix_llave_reintentar.py"
# o sin abrir el editor:     UnrealEditor-Cmd.exe BackrUrms.uproject -run=pythonscript -script="<ruta>"
import os, sys, importlib
import unreal
TOOLS = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()), "Tools")
sys.path.append(TOOLS)
import mp_lib; importlib.reload(mp_lib)
from mp_lib import *

LOGDIR = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir()), "YuriTools")
os.makedirs(LOGDIR, exist_ok=True)
OUT = os.path.join(LOGDIR, "fix_llave_reintentar_log.txt")

MAP_JUEGO = "/Game/BackrUms/Maps/LVL_Combined"
MAP_MENU = "/Game/BackrUms/Maps/LVL_Menu"
WBP_SRC = "/Game/BackrUms/Network/WBP_MenuConexion"
WBP_DST = "/Game/BackrUms/UI/WBP_Reintentar"
WBP_CLASS = WBP_DST + ".WBP_Reintentar_C"
EXE = "/Script/Engine.KismetSystemLibrary:"
GS = "/Script/Engine.GameplayStatics:"
WBL = "/Script/UMG.WidgetBlueprintLibrary:"


def try_block(name, fn):
    log("== " + name)
    try:
        fn()
    except Exception as e:
        import traceback
        err("%s: %s\n%s" % (name, e, traceback.format_exc()))


def spawn(ge, menu_name, ref=None, dx=0, dy=0):
    n = ge.create_node_from_name(menu_name, unreal.Vector2D(0, 0), [])
    if n is None:
        err("no se pudo crear nodo '%s'" % menu_name)
        return None
    if ref is not None:
        place(n, ref, dx, dy)
    return n


def pin_like(n, sub, direction=IN_):
    for p in L.list_all_pins(n):
        if sub.lower() in str(P.get_pin_name(p)).lower() and P.get_pin_direction(p) == direction:
            return p
    err("pin ~%s no encontrado en %s" % (sub, L.get_node_title(n)))
    return None


def by_title(ge, name, expected):
    n = node(ge, name)
    if n is not None and expected.lower() not in L.get_node_title(n).lower().replace(" ", ""):
        err("nodo %s es '%s', se esperaba '%s'" % (name, L.get_node_title(n), expected))
        return None
    return n


# ------------------------------------------------------------------ 1) Llave -> Salida
def fix_llave():
    les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    for m in ("/Game/BackrUms/Maps/LVL_Test_Danner", "/Game/BackrUms/Maps/LVL_Test"):
        les.load_level(m)
        acts = eas.get_all_level_actors()
        llaves = [a for a in acts if a.get_class().get_name() == "BP_Llave_C"]
        salidas = [a for a in acts if a.get_class().get_name() == "BP_Salida_C"]
        if len(salidas) != 1:
            err("%s: se esperaba 1 BP_Salida, hay %d" % (m, len(salidas)))
            continue
        for k in llaves:
            k.modify()
            k.set_editor_property("Salida", salidas[0])
            v = k.get_editor_property("Salida")
            log("  %s: %s.Salida = %s" % (m, k.get_actor_label(), v.get_actor_label() if v else None))
            if v is None:
                err("no se pudo asignar Salida en " + m)
        if not ERRORS:
            log("  guardado %s: %s" % (m, les.save_current_level()))


# ------------------------------------------------------------------ 2) WBP_Reintentar (copia del menu)
def make_widget():
    if EAL.does_asset_exist(WBP_DST):
        EAL.delete_asset(WBP_DST)
    w = EAL.duplicate_asset(WBP_SRC, WBP_DST)
    if w is None:
        err("no se pudo duplicar " + WBP_SRC)
        return None
    def wt(name):
        o = unreal.find_object(None, "%s.WBP_Reintentar:WidgetTree.%s" % (WBP_DST, name))
        if o is None:
            err("widget %s no encontrado" % name)
        return o
    # No se borran (dejaria GUIDs huerfanos en el WBP): se ocultan.
    for gone in ("TxtIP", "BtnUnirse"):
        o = wt(gone)
        if o:
            o.set_editor_property("visibility", unreal.SlateVisibility.COLLAPSED)
    textos = {
        "TxtTitulo": "TE ATRAPARON",
        "TxtAyuda": "En partida por red solo el anfitrion puede reintentar.",
        "TxtBtnHostear": "REINTENTAR",
        "TxtBtnLocal": "MENU PRINCIPAL",
        "TxtBtnSalir": "SALIR DEL JUEGO",
    }
    for name, t in textos.items():
        o = wt(name)
        if o:
            o.set_editor_property("text", unreal.Text(t))
    try:
        wt("TxtTitulo").set_editor_property(
            "color_and_opacity", unreal.SlateColor(unreal.LinearColor(0.82, 0.12, 0.17, 1.0)))
        wt("FondoMenu").set_editor_property("brush_color", unreal.LinearColor(0.01, 0.01, 0.015, 0.88))
    except Exception as e:
        log("  (estilo opcional no aplicado: %s)" % e)
    w.modify()
    return w


def widget_graph(w):
    ge = graph(w, "EventGraph")
    keep = [n for n in ge.list_all_nodes() if n.get_class().get_name() == "K2Node_Event"]
    extra = [n for n in ge.list_all_nodes() if n not in keep]
    for n in extra + keep:
        for p in L.list_all_pins(n):
            P.break_pin_links(p)
    if extra:
        ge.remove_nodes(extra)
    cons = ge.find_event_node("Construct") or L.add_event_override(w, "Construct", unreal.Vector2D(0, 0))
    prev = then(cons)
    handlers = {}
    for i, (btn, ev) in enumerate([("BtnHostear", "AlReintentar"), ("BtnLocal", "AlMenuPrincipal"), ("BtnSalir", "AlSalirDelJuego")]):
        g = ge.add_get_member_variable_node(btn); place(g, cons, 250 + i * 350, 200)
        b = spawn(ge, "Botón|Evento|BindEventtoOnClicked", cons, 250 + i * 350, 0)
        link(prev, exec_in(b)); link(pin(g, btn, OUT_), pin(b, "self", IN_))
        ce = ge.add_custom_event_node(ev); place(ce, cons, 0, 700 + i * 500)
        link(pin(ce, "OutputDelegate", OUT_), pin(b, "Delegate", IN_))
        prev = then(b)
        handlers[ev] = ce

    # Cliente en red: ocultar REINTENTAR (lo decide el host).
    br = branch(ge, cons, 1400, 0)
    o = call(ge, "/Script/Engine.KismetMathLibrary:BooleanOR", cons, 1200, 200)
    sa = call(ge, EXE + "IsStandalone", cons, 1000, 200)
    sv = call(ge, EXE + "IsServer", cons, 1000, 320)
    link(pin(sa, "ReturnValue", OUT_), pin(o, "A", IN_)); link(pin(sv, "ReturnValue", OUT_), pin(o, "B", IN_))
    link(pin(o, "ReturnValue", OUT_), pin(br, "Condition", IN_))
    link(prev, exec_in(br))
    vis_b = call(ge, "/Script/UMG.Widget:SetVisibility", cons, 1700, 150)
    gb = ge.add_get_member_variable_node("BtnHostear"); place(gb, cons, 1550, 200)
    link(pin(gb, "BtnHostear", OUT_), pin(vis_b, "self", IN_)); setv(pin(vis_b, "InVisibility", IN_), "Collapsed")
    link(then(br, "else"), exec_in(vis_b))
    # Raton visible y entrada solo UI
    own = call(ge, "/Script/UMG.Widget:GetOwningPlayer", cons, 1900, 300)
    ui = call(ge, WBL + "SetInputMode_UIOnlyEx", cons, 2000, 0)
    link(pin(own, "ReturnValue", OUT_), pin(ui, "PlayerController", IN_))
    link(then(br, "then"), exec_in(ui)); link(then(vis_b), exec_in(ui))
    cur = spawn(ge, "Clase|PlayerController|EstablecerShowMouseCursor", cons, 2300, 0)
    link(then(ui), exec_in(cur)); link(pin(own, "ReturnValue", OUT_), pin(cur, "self", IN_))
    setv(pin_like(cur, "MouseCursor"), "true")

    def volver_al_juego(ce):
        """Entrada de juego + ocultar raton; devuelve el ultimo exec."""
        ow = call(ge, "/Script/UMG.Widget:GetOwningPlayer", ce, 100, 200)
        go = call(ge, WBL + "SetInputMode_GameOnly", ce, 300, 0)
        link(then(ce), exec_in(go)); link(pin(ow, "ReturnValue", OUT_), pin(go, "PlayerController", IN_))
        c = spawn(ge, "Clase|PlayerController|EstablecerShowMouseCursor", ce, 600, 0)
        link(then(go), exec_in(c)); link(pin(ow, "ReturnValue", OUT_), pin(c, "self", IN_))
        setv(pin_like(c, "MouseCursor"), "false")
        return then(c)

    def quitar_jugador2(ce, after, dx):
        """Solo en local: quita al jugador 2 (el nivel lo vuelve a crear). Devuelve exec final."""
        pc1 = call(ge, GS + "GetPlayerController", ce, dx, 250); setv(pin(pc1, "PlayerIndex", IN_), "1")
        iv = call(ge, EXE + "IsValid", ce, dx + 150, 250)
        link(pin(pc1, "ReturnValue", OUT_), pin(iv, "Object", IN_))
        b = branch(ge, ce, dx + 300, 0); link(after, exec_in(b))
        link(pin(iv, "ReturnValue", OUT_), pin(b, "Condition", IN_))
        rp = call(ge, GS + "RemovePlayer", ce, dx + 550, 0)
        link(then(b, "then"), exec_in(rp)); link(pin(pc1, "ReturnValue", OUT_), pin(rp, "Player", IN_))
        setv(pin(rp, "bDestroyPawn", IN_), "true")
        return [then(rp), then(b, "else")]

    # REINTENTAR: local -> recargar mapa ; red (host) -> ServerTravel para todos
    ce = handlers["AlReintentar"]
    last = volver_al_juego(ce)
    sb = standalone_branch(ge, ce, 900, 0); link(last, exec_in(sb))
    ends = quitar_jugador2(ce, then(sb, "then"), 1200)
    ol = call(ge, GS + "OpenLevel", ce, 2000, 0); setv(pin(ol, "LevelName", IN_), MAP_JUEGO)
    for e in ends:
        link(e, exec_in(ol))
    st = call(ge, EXE + "ExecuteConsoleCommand", ce, 1200, 350)
    setv(pin(st, "Command", IN_), "ServerTravel " + MAP_JUEGO)
    link(then(sb, "else"), exec_in(st))

    # MENU PRINCIPAL: local -> quitar jugador 2 ; luego abrir el menu (en red desconecta)
    ce = handlers["AlMenuPrincipal"]
    sb = standalone_branch(ge, ce, 300, 0); link(then(ce), exec_in(sb))
    ends = quitar_jugador2(ce, then(sb, "then"), 600)
    om = call(ge, GS + "OpenLevel", ce, 1400, 0); setv(pin(om, "LevelName", IN_), MAP_MENU)
    for e in ends + [then(sb, "else")]:
        link(e, exec_in(om))

    # SALIR
    ce = handlers["AlSalirDelJuego"]
    q = call(ge, EXE + "QuitGame", ce, 300, 0)
    ow = call(ge, "/Script/UMG.Widget:GetOwningPlayer", ce, 100, 200)
    link(then(ce), exec_in(q)); link(pin(ow, "ReturnValue", OUT_), pin(q, "SpecificPlayer", IN_))
    compile_bp(w)


# ------------------------------------------------------------------ 3) BP_Criatura: mostrar el menu en vez de reiniciar solo
def fix_criatura():
    cri = unreal.load_asset("/Game/BackrUms/Blueprints/BP_Criatura")
    ge = graph(cri, "EventGraph")
    delay = by_title(ge, "K2Node_CallFunction_39", "Delay")
    gpc0 = by_title(ge, "K2Node_CallFunction_35", "GetPlayerController")
    viejos = [("K2Node_IfThenElse_4", "Rama"), ("K2Node_CallFunction_1", "IsStandalone"),
              ("K2Node_IfThenElse_5", "Rama"), ("K2Node_CallFunction_2", "HasAuthority"),
              ("K2Node_CallFunction_7", "ExecuteConsoleCommand"), ("K2Node_CallFunction_40", "OpenLevel")]
    old = [by_title(ge, n, t) for n, t in viejos]
    if ERRORS or delay is None:
        return
    for n in old:
        for p in L.list_all_pins(n):
            P.break_pin_links(p)
    ge.remove_nodes(old)
    setv(pin(delay, "Duration", IN_), "2.0")
    # local: pausar (congela criatura y ambos jugadores); red: cada maquina ya bloqueo su input
    sb = standalone_branch(ge, delay, 300, 0)
    link(then(delay), exec_in(sb))
    pa = call(ge, GS + "SetGamePaused", delay, 600, 0); setv(pin(pa, "bPaused", IN_), "true")
    link(then(sb, "then"), exec_in(pa))
    cw = spawn(ge, "InterfazDeUsuario|Crearwidget", delay, 900, 0)
    setv(pin(cw, "Class", IN_), WBP_CLASS)
    link(pin(gpc0, "ReturnValue", OUT_), pin(cw, "OwningPlayer", IN_))
    link(then(pa), exec_in(cw)); link(then(sb, "else"), exec_in(cw))
    add = call(ge, "/Script/UMG.UserWidget:AddToViewport", delay, 1250, 0)
    link(then(cw), exec_in(add)); link(pin(cw, "ReturnValue", OUT_), pin(add, "self", IN_))
    setv(pin(add, "ZOrder", IN_), "10")
    compile_bp(cri)
    cf = unreal.load_asset("/Game/BackrUms/Blueprints/BP_Criatura_CF")
    compile_bp(cf)
    return cri, cf


# ------------------------------------------------------------------ 4) PlayerController: devolver el control al juego tras recargar
def fix_pc():
    pc = unreal.load_asset("/Game/FirstPerson/Blueprints/BP_FirstPersonPlayerController")
    ge = graph(pc, "EventGraph")
    seq = by_title(ge, "K2Node_ExecutionSequence_0", "Secuencia")
    if seq is None:
        return
    go = call(ge, WBL + "SetInputMode_GameOnly", seq, 250, -250)
    me = [n for n in ge.list_all_nodes() if n.get_class().get_name() == "K2Node_Self"]
    selfn = me[0] if me else None
    if selfn:
        link(pin(selfn, "self", OUT_), pin(go, "PlayerController", IN_))
    else:
        err("no hay nodo self en el PlayerController")
    c = spawn(ge, "Variables|Interfazderatón|EstablecerShowMouseCursor", seq, 550, -250)
    link(then(go), exec_in(c)); setv(pin_like(c, "MouseCursor"), "false")
    insert_after(then(seq, "then_0"), exec_in(go), then(c))
    compile_bp(pc)
    return pc


try_block("Llave -> Salida", fix_llave)
wbp = None
def _w():
    global wbp
    wbp = make_widget()
    if wbp:
        widget_graph(wbp)
try_block("WBP_Reintentar", _w)
res = {}
try_block("BP_Criatura", lambda: res.update(cri=fix_criatura()))
try_block("BP_FirstPersonPlayerController", lambda: res.update(pc=fix_pc()))

if ERRORS:
    log("HAY ERRORES -> no se guardan los Blueprints. Revisa el log.")
else:
    save(wbp)
    for a in list(res.get("cri") or []) + [res.get("pc")]:
        if a:
            save(a)
flush(OUT)
unreal.log("[YURI] fix_llave_reintentar terminado, errores=%d" % len(ERRORS))
