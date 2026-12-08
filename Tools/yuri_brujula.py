# -*- coding: utf-8 -*-
# Brujula del HUD (Yuri): flecha + objetivo + metros en vivo, en la pantalla de cada jugador.
#   Objetivo segun la fase de la partida (zona = X del jugador; la U esta desplazada +150000):
#     llave sin coger y jugador en la U        -> PORTAL (TP_A_Test, etiqueta TPAleatorio)
#     llave sin coger y jugador en el edificio -> LLAVE
#     llave cogida y jugador en el edificio    -> SALIDA
#     llave cogida y jugador en la U           -> SALIDA FINAL
#   "SUBE UN PISO" / "BAJA UN PISO" si el objetivo esta 1.5 m por encima o por debajo.
#   Sustituye al aviso periodico "Sientes la llave..." del jugador 2 (se quita su temporizador).
#
# Requiere el editor completo:  py "<proyecto>/Tools/yuri_brujula.py" --quit
# Solo se aplica una vez (si /Game/BackrUms/UI/WBP_Brujula ya existe, no hace nada).
import os, sys, importlib, traceback
import unreal
_T = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()), "Tools")
sys.path.append(_T)
import mp_lib; importlib.reload(mp_lib)
import yuri_lib; importlib.reload(yuri_lib)
from yuri_lib import *

OUT = os.path.join(LOGDIR, "brujula_log.txt")
QUIT = "--quit" in sys.argv
REC = os.path.join(TOOLS, "recursos_fase1")
BRU = UI + "WBP_Brujula"
BRU_C = BRU + ".WBP_Brujula_C"
ZONA_U_X = 75000.0          # X a partir de la cual el jugador esta en la U
PISO_Z = 150.0              # diferencia de altura para avisar de otro piso


def boton_imagen(btn, tex, color):
    """Boton sin interaccion que solo dibuja una textura (la flecha)."""
    b = unreal.SlateBrush()
    b.set_editor_property("resource_object", tex)
    b.set_editor_property("draw_as", unreal.SlateBrushDrawType.IMAGE)
    b.set_editor_property("tint_color", unreal.SlateColor(color))
    st = btn.get_editor_property("widget_style")
    for k in ("normal", "hovered", "pressed", "disabled"):
        st.set_editor_property(k, b)
    st.set_editor_property("normal_padding", unreal.Margin(0, 0, 0, 0))
    st.set_editor_property("pressed_padding", unreal.Margin(0, 0, 0, 0))
    btn.set_editor_property("widget_style", st)
    btn.set_editor_property("visibility", unreal.SlateVisibility.HIT_TEST_INVISIBLE)
    btn.set_editor_property("render_transform_pivot", unreal.Vector2D(0.5, 0.5))


def build_brujula(tex):
    duplicar_base("WBP_Brujula")
    a = Arbol(BRU)
    cm = a.w("CajaMenu")
    viejos = ["Etq", "TxtTitulo", "TxtAyuda", "TxtIP", "BtnHostear", "BtnUnirse", "BtnLocal", "BtnSalir"]   # Etq: marca "X FIN DEL CAMINO"
    desenganchar(a, viejos)
    fondo(a, color=TRANSP, align=("center", "top"), pad=(0, 18, 0, 0))
    a.w("FondoMenu").set_editor_property("visibility", unreal.SlateVisibility.HIT_TEST_INVISIBLE)
    sb = a.sizebox("AnchoFlecha", 30, 30)
    fl = a.new(unreal.Button, "BtnFlecha"); boton_imagen(fl, tex, HUESO)
    sb.add_child(fl)
    vadd(cm, sb, (0, 0, 0, 2), "center")
    vadd(cm, a.valor("BtnObjetivo", "LLAVE  ·  0 m", ("F_BigShoulders", "Bold", 22), HUESO, centro=True), (0, 0, 0, 0), "center")
    vadd(cm, a.valor("BtnPiso", "", ("F_Archivo", "SemiBold", 12), CENIZA, centro=True), (0, 0, 0, 0), "center")
    ocultar(a, viejos, cm)
    w = a.bp
    w.modify()
    actor_t = obj_type(unreal.Actor)
    for v in ("Llave", "Salida", "SalidaF", "Portal", "Objetivo"):
        add_var(w, v, actor_t)
    add_var(w, "Nombre", "string")
    compile_bp(w)

    ge = clear_event_graph(w)
    reset_spawners()
    tick = ge.find_event_node("Tick")
    if tick is None:
        L.add_event_override(w, "Tick", unreal.IntPoint(0, 600))
        tick = ge.find_event_node("Tick")
    X = Expr(ge, tick, 200, 900)
    pw = ret(call(ge, UW + "GetOwningPlayerPawn", tick, 100, 300))
    b0 = branch(ge, tick, 250, 0); link(X.valid(pw), pin(b0, "Condition", IN_)); link(then(tick), exec_in(b0))

    # referencias (se buscan cada fotograma: la llave desaparece al cogerla, el portal se mueve al empezar)
    pasos = []
    for var, clase in (("Llave", BP + "BP_Llave.BP_Llave_C"), ("Salida", BP + "BP_Salida.BP_Salida_C"),
                       ("SalidaF", BP + "BP_SalidaFinal.BP_SalidaFinal_C")):
        g = call(ge, GS + "GetActorOfClass", tick, 450 + len(pasos) * 250, -300); setv(pin(g, "ActorClass", IN_), clase)
        s = setvar(ge, var, tick, 450 + len(pasos) * 250 + 120, -150, src=ret(g))
        pasos += [g, s]
    gt = call(ge, GS + "GetAllActorsWithTag", tick, 450 + len(pasos) * 250, -300); setv(pin(gt, "Tag", IN_), "TPAleatorio")
    rnd = call(ge, KA + "Array_Random", tick, 450 + len(pasos) * 250, -100); link(pin(gt, "OutActors", OUT_), pin_like(rnd, "TargetArray"))
    sp = setvar(ge, "Portal", tick, 450 + len(pasos) * 250 + 200, -300, src=pin_like(rnd, "OutItem", OUT_))
    pasos += [gt, sp]
    seq(then(b0, "then"), pasos)

    # elegir objetivo
    me = X.r(ACT + "K2_GetActorLocation", self=pw)
    bv_me = X.f("BreakVector", InVec=me)
    en_u = X.gt(pin(bv_me, "X", OUT_), ZONA_U_X)
    x0 = 450 + len(pasos) * 250 + 300
    bl = branch(ge, tick, x0, 0); link(X.valid(X.var("Llave")), pin(bl, "Condition", IN_)); link(then(sp), exec_in(bl))
    salidas = []
    for i, (rama, nombre_u, var_u, nombre_e, var_e) in enumerate((("then", "PORTAL", "Portal", "LLAVE", "Llave"),
                                                                  ("else", "SALIDA FINAL", "SalidaF", "SALIDA", "Salida"))):
        bz = branch(ge, tick, x0 + 250, -250 + i * 500); link(en_u, pin(bz, "Condition", IN_)); link(then(bl, rama), exec_in(bz))
        for j, (nom, var) in enumerate(((nombre_u, var_u), (nombre_e, var_e))):
            s1 = setvar(ge, "Objetivo", tick, x0 + 500, -350 + i * 500 + j * 250, src=X.var(var))
            s2 = setvar(ge, "Nombre", tick, x0 + 750, -350 + i * 500 + j * 250, value=nom)
            link(then(bz, "then" if j == 0 else "else"), exec_in(s1)); link(then(s1), exec_in(s2))
            salidas.append(then(s2))

    # mostrar
    x1 = x0 + 1050
    bo = branch(ge, tick, x1, 0); link(X.valid(X.var("Objetivo")), pin(bo, "Condition", IN_))
    for o in salidas:
        link(o, exec_in(bo))
    Y = Expr(ge, tick, x1, 700)
    yo = Y.r(ACT + "K2_GetActorLocation", self=Y.var("Objetivo"))
    me2 = Y.r(ACT + "K2_GetActorLocation", self=pw)
    mira = Y.f("BreakRotator", InRot=Y.r("FindLookAtRotation", Start=me2, Target=yo))
    ctl = Y.f("BreakRotator", InRot=Y.r(PAWN + "GetControlRotation", self=pw))
    rel = Y.r("NormalizeAxis", Angle=Y.sub(pin(mira, "Yaw", OUT_), pin(ctl, "Yaw", OUT_)))
    ang = call(ge, WG + "SetRenderTransformAngle", tick, x1 + 300, 0)
    link(getv(ge, "BtnFlecha", tick, x1 + 200, 200), pin(ang, "self", IN_)); link(rel, pin(ang, "Angle", IN_))
    link(then(bo, "then"), exec_in(ang))
    d = Y.r("Subtract_VectorVector", A=yo, B=me2)
    metros = Y.r(KSTR + "Conv_IntToString", InInt=Y.r("Round", A=Y.r("Divide_DoubleDouble", A=Y.r("VSize", A=d), B=100.0)))
    texto = Y.cat(Y.var("Nombre"), "  ·  ", metros, " m")
    dz = pin(Y.f("BreakVector", InVec=d), "Z", OUT_)
    piso = Y.sels("SUBE UN PISO", Y.sels("BAJA UN PISO", "", Y.lt(dz, -PISO_Z)), Y.gt(dz, PISO_Z))
    c1, t1 = texto_de_valor(ge, "BtnObjetivo", a_texto(ge, texto, tick, x1 + 600, 300), tick, x1 + 600, 0)
    c2, t2 = texto_de_valor(ge, "BtnPiso", a_texto(ge, piso, tick, x1 + 1100, 300), tick, x1 + 1100, 0)
    op1 = call(ge, WG + "SetRenderOpacity", tick, x1 + 1600, 0); setv(pin(op1, "InOpacity", IN_), "1.0")
    link(self_pin(ge, tick, x1 + 1500, 200), pin(op1, "self", IN_))
    link(then(ang), exec_in(c1)); link(then(t1), exec_in(c2)); link(then(t2), exec_in(op1))
    op0 = call(ge, WG + "SetRenderOpacity", tick, x1 + 300, 400); setv(pin(op0, "InOpacity", IN_), "0.0")
    link(self_pin(ge, tick, x1 + 200, 600), pin(op0, "self", IN_)); link(then(bo, "else"), exec_in(op0))
    compile_bp(w)
    return w


def personaje():
    """IniciarHUD crea tambien la brujula; se quita el temporizador del aviso 'Sientes la llave'."""
    ch = unreal.load_asset(CH_PATH)
    ge = graph(ch, "EventGraph")
    nodos = ge.list_all_nodes()
    # brujula despues del HUD
    hud_cw = [n for n in nodos if n.get_class().get_name() == "K2Node_CreateWidget"
              and "WBP_HUD" in str(P.get_pin_value(pin(n, "Class", IN_)))]
    if len(hud_cw) != 1:
        err("CreateWidget de WBP_HUD: %d encontrados" % len(hud_cw)); return ch
    cw0 = hud_cw[0]
    owner = list(P.list_connected_pins(pin(cw0, "OwningPlayer", IN_)))[0]
    aps = [P.get_owning_node(p_) for p_ in P.list_connected_pins(ret(cw0)) if "AddToPlayerScreen" in L.get_node_title(P.get_owning_node(p_)).replace(" ", "")]
    if not aps:
        err("AddToPlayerScreen del HUD no encontrado"); return ch
    ap0 = aps[0]
    cw = create_widget(ge, BRU_C, owner, ap0, 300, 0)
    ap = call(ge, UW + "AddToPlayerScreen", ap0, 600, 0); link(ret(cw), pin(ap, "self", IN_)); setv(pin(ap, "ZOrder", IN_), "1")
    link(then(cw), exec_in(ap))
    insert_after(then(ap0), exec_in(cw), then(ap))
    # quitar el temporizador de SentirLlave
    tms = [n for n in nodos if "SetTimer" in L.get_node_title(n).replace(" ", "") and has_pin(n, "FunctionName")
           and str(P.get_pin_value(pin(n, "FunctionName", IN_))) == "SentirLlave"]
    for tm in tms:
        srcs = list(P.list_connected_pins(exec_in(tm))); dst = list(P.list_connected_pins(then(tm)))
        for p_ in L.list_all_pins(tm):
            P.break_pin_links(p_)
        for s_ in srcs:
            for d_ in dst:
                link(s_, d_)
        ge.remove_nodes([tm])
    log("  temporizadores SentirLlave quitados: %d" % len(tms))
    compile_bp(ch)
    return ch


def main():
    if EAL.does_asset_exist(BRU):
        err("WBP_Brujula ya existe: este script ya se aplico. No se hace nada.")
        return
    cargar_fuentes()
    tex = try_block("textura flecha", lambda: textura_ui(os.path.join(REC, "T_Flecha.png")))
    w = try_block("brujula", lambda: build_brujula(tex))
    ch = try_block("personaje", personaje)
    for x in (tex, w, ch):
        if x is not None:
            save(x)


try:
    main()
except Exception:
    err(traceback.format_exc())
finally:
    flush(OUT)
    if QUIT:
        unreal.SystemLibrary.execute_console_command(None, "QUIT_EDITOR")
