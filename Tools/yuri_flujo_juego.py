# -*- coding: utf-8 -*-
# Flujo de juego (Yuri):
#   1) Llave aleatoria: BP_Llave elige al azar un TargetPoint con tag "PuntoLlave" (y lleva consigo la zona
#      que despierta a la criatura que la guarda).
#   2) TP aleatorio: el BP_TeleportTest con tag "TPAleatorio" (TP_A_Test, en la U) elige un TargetPoint "PuntoTP".
#   3) Final: llave + los dos en la salida de los backrooms -> vuelven a la U (TargetPoints "LlegadaU") y tienen
#      40 s para llegar a BP_SalidaFinal (sala de inicio). Exito -> WBP_Final. Tiempo agotado -> WBP_TiempoAgotado.
#   4) Jugador 2 (IndicePersonaje = 1): cada 60 s ve en su mitad de pantalla hacia donde y a cuantos metros esta la llave.
# Los puntos se pueden mover/anadir en el editor: son TargetPoints con su tag.
#
# Requiere el editor completo (usa navegacion):  py "<proyecto>/Tools/yuri_flujo_juego.py"
# Solo se puede aplicar una vez (si BP_SalidaFinal ya existe, no hace nada).
import os, sys, math, importlib, traceback
import unreal
TOOLS = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()), "Tools")
sys.path.append(TOOLS)
import mp_lib; importlib.reload(mp_lib)
from mp_lib import *

LOGDIR = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir()), "YuriTools")
os.makedirs(LOGDIR, exist_ok=True)
OUT = os.path.join(LOGDIR, "flujo_juego_log.txt")
QUIT = "--quit" in sys.argv

BP = "/Game/BackrUms/Blueprints/"
UI = "/Game/BackrUms/UI/"
MAP_COMBINED = "/Game/BackrUms/Maps/LVL_Combined"
MAP_U = "/Game/BackrUms/Maps/LVL1_University_Danner"
MAP_BACK = "/Game/BackrUms/Maps/LVL_Test_Danner"
U_OFFSET_X = 150000.0          # LVL1_University_Danner esta desplazado +150000 en X dentro de LVL_Combined
TIEMPO_FINAL = 40.0
AVISO_FINAL = 25.0             # a los 25 s: "Quedan 15 segundos"
KS = "/Script/Engine.KismetSystemLibrary:"
KM = "/Script/Engine.KismetMathLibrary:"
KSTR = "/Script/Engine.KismetStringLibrary:"
KA = "/Script/Engine.KismetArrayLibrary:"
GS = "/Script/Engine.GameplayStatics:"
ACT = "/Script/Engine.Actor:"

les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
ues = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)


def try_block(name, fn):
    log("== " + name)
    try:
        return fn()
    except Exception as e:
        err("%s: %s\n%s" % (name, e, traceback.format_exc()))


def spawn_node(ge, menu_name, ref=None, dx=0, dy=0):
    n = ge.create_node_from_name(menu_name, unreal.Vector2D(0, 0), [])
    if n is None:
        err("no se pudo crear nodo '%s'" % menu_name)
        return None
    if ref is not None:
        place(n, ref, dx, dy)
    return n


def pin_like(n, sub, direction=IN_):
    if n is None:
        err("pin_like %s en None" % sub); return None
    for p in L.list_all_pins(n):
        if sub.lower() in str(P.get_pin_name(p)).lower() and P.get_pin_direction(p) == direction:
            return p
    err("pin ~%s no encontrado en %s: %s" % (sub, L.get_node_title(n), [str(P.get_pin_name(p)) for p in L.list_all_pins(n)]))
    return None


_SELF_NAME = []


def self_pin(ge, ref, dx=0, dy=0):
    """Nodo 'Referencia a si mismo' (K2Node_Self). Devuelve su pin de salida."""
    if not _SELF_NAME:
        names = ge.list_available_nodes([])
        c = [x for x in names if "referenciaas" in x.lower().replace(" ", "") or x.lower().replace(" ", "").endswith("getareferencetoself")]
        log("  spawner self: %s" % c[:3])
        _SELF_NAME.extend(c[:1])
    if not _SELF_NAME:
        err("no hay spawner de self"); return None
    n = spawn_node(ge, _SELF_NAME[0], ref, dx, dy)
    return pin(n, "self", OUT_) if n else None


def timer(ge, fn_name, ref, dx, dy, clear=False, time=None, obj=None):
    t = call(ge, KS + ("K2_ClearTimer" if clear else "K2_SetTimer"), ref, dx, dy)
    setv(pin(t, "FunctionName", IN_), fn_name)
    if time is not None:
        setv(pin(t, "Time", IN_), str(time))
    link(obj if obj is not None else self_pin(ge, ref, dx - 150, dy + 200), pin(t, "Object", IN_))
    return t


def ret(n):
    return pin(n, "ReturnValue", OUT_)


def txt(s):
    return 'NSLOCTEXT("BackrUms", "%s", "%s")' % (abs(hash(s)) % 10 ** 10, s)


def entry_of(ge):
    return [n for n in ge.list_all_nodes() if n.get_class().get_name() == "K2Node_FunctionEntry"][0]


def clear_graph_except_entry(ge):
    e = entry_of(ge)
    others = [n for n in ge.list_all_nodes() if n != e]
    for n in others + [e]:
        for p in L.list_all_pins(n):
            P.break_pin_links(p)
    if others:
        ge.remove_nodes(others)
    return e


def not_bool(ge, var_name, ref, dx, dy):
    g = ge.add_get_member_variable_node(var_name); place(g, ref, dx, dy)
    n = call(ge, KM + "Not_PreBool", ref, dx + 150, dy)
    link(pin(g, var_name, OUT_), pin(n, "A", IN_))
    return ret(n)


def set_bool(ge, var_name, value, ref, dx, dy):
    s = ge.add_set_member_variable_node(var_name); place(s, ref, dx, dy)
    setv(pin(s, var_name, IN_), "true" if value else "false")
    return s


def tagged_first(ge, tag, ref, dx, dy, index=0):
    """GetAllActorsWithTag(tag) (exec) + Array_Get(index) (puro). Devuelve (nodo_exec, pin_actor)."""
    ga = call(ge, GS + "GetAllActorsWithTag", ref, dx, dy)
    setv(pin(ga, "Tag", IN_), tag)
    g = call(ge, KA + "Array_Get", ref, dx + 300, dy + 150)
    link(pin(ga, "OutActors", OUT_), pin_like(g, "TargetArray"))
    setv(pin_like(g, "Index"), str(index))
    return ga, pin_like(g, "Item", OUT_)


def show_menu(ge, widget_class, after_exec, ref, dx, dy):
    """[local: pausar] -> CreateWidget(widget_class, PC0) -> AddToViewport(10)."""
    sb = standalone_branch(ge, ref, dx, dy)
    link(after_exec, exec_in(sb))
    pa = call(ge, GS + "SetGamePaused", ref, dx + 300, dy); setv(pin(pa, "bPaused", IN_), "true")
    link(then(sb, "then"), exec_in(pa))
    cw = spawn_node(ge, "InterfazDeUsuario|Crearwidget", ref, dx + 600, dy)
    setv(pin(cw, "Class", IN_), widget_class)
    pc = call(ge, GS + "GetPlayerController", ref, dx + 450, dy + 200)
    link(ret(pc), pin(cw, "OwningPlayer", IN_))
    link(then(pa), exec_in(cw)); link(then(sb, "else"), exec_in(cw))
    add = call(ge, "/Script/UMG.UserWidget:AddToViewport", ref, dx + 900, dy)
    link(then(cw), exec_in(add)); link(ret(cw), pin(add, "self", IN_)); setv(pin(add, "ZOrder", IN_), "10")
    return add


# ======================================================================= 0) comprobaciones
if EAL.does_asset_exist(BP + "BP_SalidaFinal"):
    err("BP_SalidaFinal ya existe: este script ya se aplico. No se hace nada.")


# ======================================================================= 1) puntos en los mapas
KEY_POINTS = []


def sample_key_points():
    les.load_level(MAP_COMBINED)
    world = ues.get_editor_world()
    nav = unreal.NavigationSystemV1
    acts = eas.get_all_level_actors()
    key = [a for a in acts if a.get_class().get_name() == "BP_Llave_C"][0].get_actor_location()
    exit_ = [a for a in acts if a.get_class().get_name() == "BP_Salida_C"][0].get_actor_location()
    arrive = unreal.Vector(350, -222, -227)
    kfloor = nav.project_point_to_navigation(world, key, None, None, unreal.Vector(200, 200, 400))
    if kfloor is None:
        err("no hay navmesh bajo la llave original"); return
    zoff = key.z - kfloor.z
    log("  llave original %s, suelo nav z=%.0f, offset=%.0f" % (key, kfloor.z, zoff))
    pts = []
    for origin in (kfloor, nav.project_point_to_navigation(world, arrive, None, None, unreal.Vector(200, 200, 400))):
        if origin is None:
            continue
        for _ in range(500):
            p = nav.get_random_reachable_point_in_radius(world, origin, 3500.0)
            if p is not None:
                pts.append(p)
    log("  muestras navmesh: %d" % len(pts))
    chosen = [key]
    def far(p, q, d):
        return (p.x - q.x) ** 2 + (p.y - q.y) ** 2 >= d * d or abs(p.z - q.z) > 200
    import random
    random.seed(7)
    random.shuffle(pts)
    for p in pts:
        cand = unreal.Vector(p.x, p.y, p.z + zoff)
        if not far(cand, exit_, 1300) or not far(cand, arrive, 1300):
            continue
        if all(far(cand, c, 900) for c in chosen):
            chosen.append(cand)
        if len(chosen) >= 8:
            break
    log("  puntos de llave elegidos: %d" % len(chosen))
    for c in chosen:
        log("    (%.0f, %.0f, %.0f)" % (c.x, c.y, c.z))
    if len(chosen) < 4:
        err("muy pocos puntos de llave (%d)" % len(chosen))
    KEY_POINTS.extend(chosen)


def add_point(loc, tag, label, yaw=0.0):
    a = eas.spawn_actor_from_class(unreal.TargetPoint, loc, unreal.Rotator(0, 0, yaw))
    a.set_actor_label(label)
    a.set_editor_property("tags", [unreal.Name(tag)])
    return a


def place_back_points():
    les.load_level(MAP_BACK)
    for i, p in enumerate(KEY_POINTS):
        add_point(p, "PuntoLlave", "PuntoLlave_%02d" % (i + 1))
    log("  %d PuntoLlave en LVL_Test_Danner; guardado=%s" % (len(KEY_POINTS), les.save_current_level()))


def u(x, y, z):  # coordenadas de LVL_Combined -> LVL1_University_Danner
    return unreal.Vector(x - U_OFFSET_X, y, z)


def place_u_points():
    les.load_level(MAP_U)
    acts = eas.get_all_level_actors()
    tp = [a for a in acts if a.get_class().get_name() == "BP_TeleportTest_C"]
    if len(tp) != 1:
        err("se esperaba 1 BP_TeleportTest en la U, hay %d" % len(tp)); return
    tp = tp[0]
    tp.set_editor_property("tags", [unreal.Name("TPAleatorio")])
    tz = tp.get_actor_location().z
    spots = [(149191, 8074), (149900, 7000), (149900, 7900), (148400, 7000), (148400, 7900), (149150, 5080), (149150, 3660)]
    for i, (x, y) in enumerate(spots):
        add_point(u(x, y, tz), "PuntoTP", "PuntoTP_%02d" % (i + 1))
    # llegada al volver de los backrooms (mirando hacia la entrada, -Y)
    add_point(u(149120, 7500, -218), "LlegadaU", "LlegadaU_1", -90.0)
    add_point(u(149300, 7500, -218), "LlegadaU", "LlegadaU_2", -90.0)
    # salida final en la sala de inicio (los jugadores aparecen dentro: no pasa nada hasta la fase final)
    cls = unreal.load_class(None, BP + "BP_SalidaFinal.BP_SalidaFinal_C")
    sf = eas.spawn_actor_from_class(cls, u(150157, -380, -195), unreal.Rotator(0, 0, 0))
    sf.set_actor_label("SalidaFinal")
    log("  TP tag + %d PuntoTP + 2 LlegadaU + SalidaFinal en la U; guardado=%s" % (len(spots), les.save_current_level()))


# ======================================================================= 2) widgets finales
def make_menu_widget(name, titulo, color, btn1):
    path = UI + name
    if EAL.does_asset_exist(path):
        EAL.delete_asset(path)
    w = EAL.duplicate_asset(UI + "WBP_Reintentar", path)
    def wt(n):
        return unreal.find_object(None, "%s.%s:WidgetTree.%s" % (path, name, n))
    wt("TxtTitulo").set_editor_property("text", unreal.Text(titulo))
    wt("TxtTitulo").set_editor_property("color_and_opacity", unreal.SlateColor(color))
    wt("TxtBtnHostear").set_editor_property("text", unreal.Text(btn1))
    w.modify(); compile_bp(w)
    return w


# ======================================================================= 3) BP_SalidaFinal
def limpiar_mensajes(bp, name):
    """QuitarMsg no falla si no hay mensaje, y cada mensaje nuevo quita el anterior
    (antes 'Llave obtenida' se quedaba en pantalla para siempre al pisarse la variable Msg)."""
    ge = graph(bp, "QuitarMsg")
    e = entry_of(ge); rf = node(ge, "K2Node_CallFunction_3"); gm = node(ge, "K2Node_VariableGet_3")
    ivm = call(ge, KS + "IsValid", e, 150, 200); link(pin(gm, "Msg", OUT_), pin(ivm, "Object", IN_))
    bq = branch(ge, e, 200, 0)
    P.break_pin_links(then(e)); link(then(e), exec_in(bq)); link(ret(ivm), pin(bq, "Condition", IN_)); link(then(bq, "then"), exec_in(rf))
    for fn in ("MsgInicio", "MsgEspera", "MsgFalta", "LlaveObtenida"):
        ge = graph(bp, fn)
        e = entry_of(ge)
        q = call(ge, BP + "%s.%s_C:QuitarMsg" % (name, name), e, 150, -150)
        insert_after(then(e), exec_in(q), then(q))


def build_salida_final():
    sf = EAL.duplicate_asset(BP + "BP_Salida", BP + "BP_SalidaFinal")
    # zona mas grande, sin cubo visible
    for comp, prop, val in (("Zona_GEN_VARIABLE", "box_extent", unreal.Vector(260, 220, 140)),
                            ("Malla_GEN_VARIABLE", "hidden_in_game", True)):
        o = unreal.find_object(None, BP + "BP_SalidaFinal.BP_SalidaFinal_C:" + comp)
        if o is None:
            err("componente %s no encontrado" % comp)
        else:
            o.set_editor_property(prop, val)
    L.add_member_variable(sf, "Terminado", L.get_basic_type_by_name("bool"))
    L.add_member_variable(sf, "FaseIniciada", L.get_basic_type_by_name("bool"))
    compile_bp(sf)
    limpiar_mensajes(sf, "BP_SalidaFinal")
    # BeginPlay ya no muestra "Encuentra la llave"
    ge = graph(sf, "EventGraph")
    P.break_pin_links(then(node(ge, "K2Node_Event_0")))
    # Sin fase final activa: silencio (en vez de "Falta la llave")
    ge = graph(sf, "Comprobar")
    sel = node(ge, "K2Node_CallFunction_5")
    if P.get_pin_value(pin(sel, "B", IN_)) != "MsgFalta":
        err("Comprobar: SelectString inesperado")
    setv(pin(sel, "B", IN_), "QuitarMsg")
    # Textos
    ge = graph(sf, "MsgFalta"); setv(pin(node(ge, "K2Node_CallFunction_4"), "InText", IN_), txt("Quedan 15 segundos!"))
    ge = graph(sf, "LlaveObtenida")
    setv(pin(node(ge, "K2Node_CallFunction_1"), "InText", IN_), txt("Escapen! Corran a la entrada de la U (%d s)" % TIEMPO_FINAL))
    setv(pin(node(ge, "K2Node_CallFunction_3"), "Time", IN_), "4.0")
    # IniciarFaseFinal
    ge = G.create_and_edit_function_graph(sf, "IniciarFaseFinal")
    e = entry_of(ge)
    b = branch(ge, e, 250, 0); link(then(e), exec_in(b))
    link(not_bool(ge, "FaseIniciada", e, 0, 200), pin(b, "Condition", IN_))
    s = set_bool(ge, "FaseIniciada", True, e, 500, 0); link(then(b, "then"), exec_in(s))
    ga, tp = tagged_first(ge, "TPAleatorio", e, 750, 0)
    link(then(s), exec_in(ga))
    iv = call(ge, KS + "IsValid", e, 1100, 250); link(tp, pin(iv, "Object", IN_))
    b2 = branch(ge, e, 1100, 0); link(then(ga), exec_in(b2)); link(ret(iv), pin(b2, "Condition", IN_))
    off = call(ge, ACT + "SetActorEnableCollision", e, 1400, 0)
    link(then(b2, "then"), exec_in(off)); link(tp, pin(off, "self", IN_)); setv(pin(off, "bNewActorEnableCollision", IN_), "false")
    t1 = timer(ge, "MsgFalta", e, 1700, 0, time=AVISO_FINAL)
    link(then(off), exec_in(t1)); link(then(b2, "else"), exec_in(t1))
    t2 = timer(ge, "TiempoAgotado", e, 2000, 0, time=TIEMPO_FINAL)
    link(then(t1), exec_in(t2))
    ab = auth_branch(ge, e, 2300, 0); link(then(t2), exec_in(ab))
    mk = call(ge, BP + "BP_SalidaFinal.BP_SalidaFinal_C:MarcarLlave", e, 2600, 0)
    link(then(ab, "then"), exec_in(mk))
    # TiempoAgotado
    ge = G.create_and_edit_function_graph(sf, "TiempoAgotado")
    e = entry_of(ge)
    b = branch(ge, e, 250, 0); link(then(e), exec_in(b))
    link(not_bool(ge, "Terminado", e, 0, 200), pin(b, "Condition", IN_))
    s = set_bool(ge, "Terminado", True, e, 500, 0); link(then(b, "then"), exec_in(s))
    show_menu(ge, UI + "WBP_TiempoAgotado.WBP_TiempoAgotado_C", then(s), e, 750, 0)
    # MsgVictoria (final): escaparon
    ge = graph(sf, "MsgVictoria")
    e = clear_graph_except_entry(ge)
    b = branch(ge, e, 250, 0); link(then(e), exec_in(b))
    link(not_bool(ge, "Terminado", e, 0, 200), pin(b, "Condition", IN_))
    s = set_bool(ge, "Terminado", True, e, 500, 0); link(then(b, "then"), exec_in(s))
    c1 = timer(ge, "TiempoAgotado", e, 750, 0, clear=True)
    c2 = timer(ge, "MsgFalta", e, 1000, 0, clear=True)
    link(then(s), exec_in(c1)); link(then(c1), exec_in(c2))
    show_menu(ge, UI + "WBP_Final.WBP_Final_C", then(c2), e, 1250, 0)
    compile_bp(sf)
    return sf


# ======================================================================= 4) BP_Salida (backrooms): volver a la U
def build_salida():
    sal = unreal.load_asset(BP + "BP_Salida")
    limpiar_mensajes(sal, "BP_Salida")
    ge = graph(sal, "MsgVictoria")
    e = clear_graph_except_entry(ge)
    q = call(ge, BP + "BP_Salida.BP_Salida_C:QuitarMsg", e, 150, -150)   # fuera mensajes de los backrooms
    link(then(e), exec_in(q))
    gf = call(ge, GS + "GetActorOfClass", e, 200, 250)
    setv(pin(gf, "ActorClass", IN_), BP + "BP_SalidaFinal.BP_SalidaFinal_C")
    iv = call(ge, KS + "IsValid", e, 450, 250); link(ret(gf), pin(iv, "Object", IN_))
    b = branch(ge, e, 300, 0); link(ret(iv), pin(b, "Condition", IN_))
    # en 5.8 GetActorOfClass tiene pin de ejecucion: si no se conecta, el compilador lo elimina
    link(then(q), exec_in(gf)); link(then(gf), exec_in(b))
    # GetActorOfClass devuelve Actor: se llama IniciarFaseFinal por nombre (timer de 1 frame)
    ini = timer(ge, "IniciarFaseFinal", e, 600, 0, time=0.01, obj=ret(gf))
    link(then(b, "then"), exec_in(ini))
    ab = auth_branch(ge, e, 900, 0); link(then(ini), exec_in(ab))
    prev_execs = [then(ab, "then")]
    for i in (0, 1):
        ga, pt = tagged_first(ge, "LlegadaU", e, 1200 + i * 900, 0, i)
        for p_ in prev_execs:
            link(p_, exec_in(ga))
        pc = call(ge, GS + "GetPlayerCharacter", e, 1200 + i * 900, 400); setv(pin(pc, "PlayerIndex", IN_), str(i))
        iv2 = call(ge, KS + "IsValid", e, 1450 + i * 900, 400); link(ret(pc), pin(iv2, "Object", IN_))
        b2 = branch(ge, e, 1500 + i * 900, 0); link(then(ga), exec_in(b2)); link(ret(iv2), pin(b2, "Condition", IN_))
        loc = call(ge, ACT + "K2_GetActorLocation", e, 1500 + i * 900, 250); link(pt, pin(loc, "self", IN_))
        rot = call(ge, ACT + "K2_GetActorRotation", e, 1500 + i * 900, 320); link(pt, pin(rot, "self", IN_))
        tpn = call(ge, ACT + "K2_TeleportTo", e, 1800 + i * 900, 0)
        link(then(b2, "then"), exec_in(tpn)); link(ret(pc), pin(tpn, "self", IN_))
        link(ret(loc), pin(tpn, "DestLocation", IN_)); link(ret(rot), pin(tpn, "DestRotation", IN_))
        # el control tambien mira hacia la entrada
        ctl = call(ge, "/Script/Engine.Pawn:GetController", e, 1800 + i * 900, 400); link(ret(pc), pin(ctl, "self", IN_))
        scr = call(ge, "/Script/Engine.Controller:SetControlRotation", e, 2050 + i * 900, 0)
        link(then(tpn), exec_in(scr)); link(ret(ctl), pin(scr, "self", IN_)); link(ret(rot), pin(scr, "NewRotation", IN_))
        prev_execs = [then(scr), then(b2, "else")]
    compile_bp(sal)
    return sal


# ======================================================================= 5) Llave y TP aleatorios
def build_llave():
    lla = unreal.load_asset(BP + "BP_Llave")
    set_cdo(lla, {"replicate_movement": True})
    L.add_member_variable(lla, "PuntoElegido", L.get_object_reference_type(unreal.Actor.static_class()))
    compile_bp(lla)
    ge = graph(lla, "EventGraph")
    bpl = node(ge, "K2Node_Event_0")
    ab = auth_branch(ge, bpl, 250, 0); link(then(bpl), exec_in(ab))
    ga = call(ge, GS + "GetAllActorsWithTag", bpl, 550, 0); setv(pin(ga, "Tag", IN_), "PuntoLlave")
    link(then(ab, "then"), exec_in(ga))
    rnd = call(ge, KA + "Array_Random", bpl, 850, 200); link(pin(ga, "OutActors", OUT_), pin_like(rnd, "TargetArray"))
    # Array_Random es puro (elige de nuevo en cada lectura): se guarda la eleccion en PuntoElegido
    sv = ge.add_set_member_variable_node("PuntoElegido"); place(sv, bpl, 850, 0)
    link(then(ga), exec_in(sv)); link(pin_like(rnd, "OutItem", OUT_), pin(sv, "PuntoElegido", IN_))
    gv = ge.add_get_member_variable_node("PuntoElegido"); place(gv, bpl, 1000, 300)
    item = pin(gv, "PuntoElegido", OUT_)
    iv = call(ge, KS + "IsValid", bpl, 1050, 250); link(item, pin(iv, "Object", IN_))
    b = branch(ge, bpl, 1100, 0); link(then(sv), exec_in(b)); link(ret(iv), pin(b, "Condition", IN_))
    nl = call(ge, ACT + "K2_GetActorLocation", bpl, 1100, 400); link(item, pin(nl, "self", IN_))
    # zona de la criatura guardiana mas cercana a la llave original (<400): se mueve con ella
    gz = call(ge, GS + "GetAllActorsOfClass", bpl, 1400, 0); setv(pin(gz, "ActorClass", IN_), BP + "BP_ZonaAparicion.BP_ZonaAparicion_C")
    link(then(b, "then"), exec_in(gz))
    me = call(ge, ACT + "K2_GetActorLocation", bpl, 1400, 400)
    near = call(ge, GS + "FindNearestActor", bpl, 1650, 300)
    link(ret(me), pin(near, "Origin", IN_)); link(pin(gz, "OutActors", OUT_), pin(near, "ActorsToCheck", IN_))
    lt = call(ge, KM + "Less_DoubleDouble", bpl, 1900, 300); link(pin(near, "Distance", OUT_), pin(lt, "A", IN_)); setv(pin(lt, "B", IN_), "400.0")
    b2 = branch(ge, bpl, 1900, 0); link(then(gz), exec_in(b2)); link(ret(lt), pin(b2, "Condition", IN_))
    zl = call(ge, ACT + "K2_GetActorLocation", bpl, 2000, 450); link(ret(near), pin(zl, "self", IN_))
    dz = call(ge, KM + "Subtract_VectorVector", bpl, 2150, 450); link(ret(zl), pin(dz, "A", IN_)); link(ret(me), pin(dz, "B", IN_))
    zn = call(ge, KM + "Add_VectorVector", bpl, 2300, 450); link(ret(nl), pin(zn, "A", IN_)); link(ret(dz), pin(zn, "B", IN_))
    mz = call(ge, ACT + "K2_SetActorLocation", bpl, 2200, 0)
    link(then(b2, "then"), exec_in(mz)); link(ret(near), pin(mz, "self", IN_)); link(ret(zn), pin(mz, "NewLocation", IN_))
    ms = call(ge, ACT + "K2_SetActorLocation", bpl, 2500, 0)
    link(then(mz), exec_in(ms)); link(then(b2, "else"), exec_in(ms)); link(ret(nl), pin(ms, "NewLocation", IN_))
    compile_bp(lla)
    zona = unreal.load_asset(BP + "BP_ZonaAparicion")
    set_cdo(zona, {"replicate_movement": True})
    compile_bp(zona)
    return lla, zona


def build_tp():
    tp = unreal.load_asset(BP + "BP_TeleportTest")
    set_cdo(tp, {"replicates": True, "replicate_movement": True, "always_relevant": True})
    L.add_member_variable(tp, "PuntoElegido", L.get_object_reference_type(unreal.Actor.static_class()))
    compile_bp(tp)
    ge = graph(tp, "EventGraph")
    bpl = ge.find_event_node("ReceiveBeginPlay") or L.add_event_override(tp, "ReceiveBeginPlay", unreal.IntPoint(0, 600))
    ab = auth_branch(ge, bpl, 250, 0); link(then(bpl), exec_in(ab))
    ht = call(ge, ACT + "ActorHasTag", bpl, 450, 250); setv(pin(ht, "Tag", IN_), "TPAleatorio")
    b = branch(ge, bpl, 550, 0); link(then(ab, "then"), exec_in(b)); link(ret(ht), pin(b, "Condition", IN_))
    ga = call(ge, GS + "GetAllActorsWithTag", bpl, 850, 0); setv(pin(ga, "Tag", IN_), "PuntoTP")
    link(then(b, "then"), exec_in(ga))
    rnd = call(ge, KA + "Array_Random", bpl, 1100, 200); link(pin(ga, "OutActors", OUT_), pin_like(rnd, "TargetArray"))
    sv = ge.add_set_member_variable_node("PuntoElegido"); place(sv, bpl, 1100, 0)
    link(then(ga), exec_in(sv)); link(pin_like(rnd, "OutItem", OUT_), pin(sv, "PuntoElegido", IN_))
    gv = ge.add_get_member_variable_node("PuntoElegido"); place(gv, bpl, 1250, 300)
    item = pin(gv, "PuntoElegido", OUT_)
    iv = call(ge, KS + "IsValid", bpl, 1300, 250); link(item, pin(iv, "Object", IN_))
    b2 = branch(ge, bpl, 1350, 0); link(then(sv), exec_in(b2)); link(ret(iv), pin(b2, "Condition", IN_))
    nl = call(ge, ACT + "K2_GetActorLocation", bpl, 1400, 400); link(item, pin(nl, "self", IN_))
    ms = call(ge, ACT + "K2_SetActorLocation", bpl, 1650, 0)
    link(then(b2, "then"), exec_in(ms)); link(ret(nl), pin(ms, "NewLocation", IN_))
    compile_bp(tp)
    return tp


# ======================================================================= 6) Jugador 2: sentir la llave
def build_pista():
    ch = unreal.load_asset("/Game/FirstPerson/Blueprints/BP_FirstPersonCharacter")
    ge = graph(ch, "EventGraph")
    bpl = ge.find_event_node("ReceiveBeginPlay") or L.add_event_override(ch, "ReceiveBeginPlay", unreal.IntPoint(0, 3000))
    tm = timer(ge, "SentirLlave", bpl, 300, 0, time=60.0)
    setv(pin(tm, "bLooping", IN_), "true")
    setv(pin(tm, "InitialStartDelay", IN_), "-40.0")   # primera vez a los 20 s, luego cada 60 s
    if P.list_connected_pins(then(bpl)):
        insert_after(then(bpl), exec_in(tm), then(tm))
    else:
        link(then(bpl), exec_in(tm))
    ev = ge.add_custom_event_node("SentirLlave"); place(ev, bpl, 0, 400)
    o = ev
    # solo el jugador 2, en su maquina
    lc = call(ge, "/Script/Engine.Pawn:IsLocallyControlled", o, 100, 250)
    gi = ge.add_get_member_variable_node("IndicePersonaje"); place(gi, o, 100, 350)
    eq = call(ge, KM + "EqualEqual_IntInt", o, 300, 350); link(pin(gi, "IndicePersonaje", OUT_), pin(eq, "A", IN_)); setv(pin(eq, "B", IN_), "1")
    an = call(ge, KM + "BooleanAND", o, 500, 300); link(ret(lc), pin(an, "A", IN_)); link(ret(eq), pin(an, "B", IN_))
    gk = call(ge, GS + "GetActorOfClass", o, 500, 450); setv(pin(gk, "ActorClass", IN_), BP + "BP_Llave.BP_Llave_C")
    ivk = call(ge, KS + "IsValid", o, 700, 450); link(ret(gk), pin(ivk, "Object", IN_))
    an2 = call(ge, KM + "BooleanAND", o, 850, 350); link(ret(an), pin(an2, "A", IN_)); link(ret(ivk), pin(an2, "B", IN_))
    b = branch(ge, o, 1000, 0); link(ret(an2), pin(b, "Condition", IN_))
    link(then(ev), exec_in(gk)); link(then(gk), exec_in(b))   # GetActorOfClass es impuro en 5.8
    # calculos
    me = call(ge, ACT + "K2_GetActorLocation", o, 1000, 600)
    kl = call(ge, ACT + "K2_GetActorLocation", o, 1000, 700); link(ret(gk), pin(kl, "self", IN_))
    d = call(ge, KM + "Subtract_VectorVector", o, 1200, 650); link(ret(kl), pin(d, "A", IN_)); link(ret(me), pin(d, "B", IN_))
    vs = call(ge, KM + "VSize", o, 1400, 600); link(ret(d), pin(vs, "A", IN_))
    dm = call(ge, KM + "Divide_DoubleDouble", o, 1550, 600); link(ret(vs), pin(dm, "A", IN_)); setv(pin(dm, "B", IN_), "100.0")
    rm = call(ge, KM + "Round", o, 1700, 600); link(ret(dm), pin(rm, "A", IN_))
    sm = call(ge, KSTR + "Conv_IntToString", o, 1850, 600); link(ret(rm), pin(sm, "InInt", IN_))
    la = call(ge, KM + "FindLookAtRotation", o, 1200, 800); link(ret(me), pin(la, "Start", IN_)); link(ret(kl), pin(la, "Target", IN_))
    cr = call(ge, "/Script/Engine.Pawn:GetControlRotation", o, 1200, 950)
    br1 = call(ge, KM + "BreakRotator", o, 1400, 800); link(ret(la), pin(br1, "InRot", IN_))
    br2 = call(ge, KM + "BreakRotator", o, 1400, 950); link(ret(cr), pin(br2, "InRot", IN_))
    sy = call(ge, KM + "Subtract_DoubleDouble", o, 1600, 850); link(pin(br1, "Yaw", OUT_), pin(sy, "A", IN_)); link(pin(br2, "Yaw", OUT_), pin(sy, "B", IN_))
    na = call(ge, KM + "NormalizeAxis", o, 1750, 850); link(ret(sy), pin(na, "Angle", IN_))
    ab_ = call(ge, KM + "Abs", o, 1900, 850); link(ret(na), pin(ab_, "A", IN_))
    rg = call(ge, KM + "Round", o, 2050, 850); link(ret(ab_), pin(rg, "A", IN_))
    sg = call(ge, KSTR + "Conv_IntToString", o, 2200, 850); link(ret(rg), pin(sg, "InInt", IN_))
    gt = call(ge, KM + "Greater_DoubleDouble", o, 1900, 950); link(ret(na), pin(gt, "A", IN_)); setv(pin(gt, "B", IN_), "0.0")
    lado = call(ge, KM + "SelectString", o, 2050, 950); setv(pin(lado, "A", IN_), " grados a la derecha, ")
    setv(pin(lado, "B", IN_), " grados a la izquierda, "); link(ret(gt), pin(lado, "bPickA", IN_))
    bz = call(ge, KM + "BreakVector", o, 1400, 1100); link(ret(d), pin(bz, "InVec", IN_))
    up = call(ge, KM + "Greater_DoubleDouble", o, 1600, 1100); link(pin(bz, "Z", OUT_), pin(up, "A", IN_)); setv(pin(up, "B", IN_), "150.0")
    dn = call(ge, KM + "Less_DoubleDouble", o, 1600, 1200); link(pin(bz, "Z", OUT_), pin(dn, "A", IN_)); setv(pin(dn, "B", IN_), "-150.0")
    s_dn = call(ge, KM + "SelectString", o, 1800, 1200); setv(pin(s_dn, "A", IN_), " m (piso de abajo)"); setv(pin(s_dn, "B", IN_), " m")
    link(ret(dn), pin(s_dn, "bPickA", IN_))
    s_up = call(ge, KM + "SelectString", o, 2000, 1150); setv(pin(s_up, "A", IN_), " m (piso de arriba)")
    link(ret(s_dn), pin(s_up, "B", IN_)); link(ret(up), pin(s_up, "bPickA", IN_))
    parts = [("Sientes la llave: ", None), (None, ret(sg)), (None, ret(lado)), (None, ret(sm)), (None, ret(s_up))]
    acc = None
    x = 2400
    for lit, src in parts:
        if acc is None:
            c = call(ge, KSTR + "Concat_StrStr", o, x, 700); setv(pin(c, "A", IN_), lit)
            acc = c; continue
        c = call(ge, KSTR + "Concat_StrStr", o, x, 700)
        link(ret(acc), pin(c, "A", IN_))
        link(src, pin(c, "B", IN_))
        acc = c; x += 200
    tt = call(ge, "/Script/Engine.KismetTextLibrary:Conv_StringToText", o, x + 200, 700); link(ret(acc), pin(tt, "InString", IN_))
    # widget en la pantalla del jugador 2
    gc = call(ge, "/Script/Engine.Pawn:GetController", o, 1300, 0)
    cast = spawn_node(ge, "Utilidades|Casting|CastToPlayerController", o, 1300, 0)
    link(then(b, "then"), exec_in(cast)); link(ret(gc), pin(cast, "Object", IN_))
    asp = pin_like(cast, "AsPlayer", OUT_)
    cw = spawn_node(ge, "InterfazDeUsuario|Crearwidget", o, 1600, 0)
    setv(pin(cw, "Class", IN_), "/Game/BackrUms/UI/WBP_Mensaje.WBP_Mensaje_C")
    link(then(cast), exec_in(cw)); link(asp, pin(cw, "OwningPlayer", IN_))
    names = [s for s in ge.list_available_nodes([]) if "textomensaje" in s.lower().replace(" ", "") and ("obtener" in s.lower() or "get" in s.lower())]
    log("  getter TextoMensaje candidatos: %s" % names)
    gtm = spawn_node(ge, names[0], o, 1900, 200) if names else None
    if gtm:
        link(ret(cw), pin(gtm, "self", IN_))
    st = call(ge, "/Script/UMG.TextBlock:SetText", o, 1900, 0)
    link(then(cw), exec_in(st))
    if gtm:
        link(pin_like(gtm, "TextoMensaje", OUT_), pin(st, "self", IN_))
    link(ret(tt), pin(st, "InText", IN_))
    aps = call(ge, "/Script/UMG.UserWidget:AddToPlayerScreen", o, 2200, 0)
    link(then(st), exec_in(aps)); link(ret(cw), pin(aps, "self", IN_))
    dl = call(ge, KS + "Delay", o, 2500, 0); setv(pin(dl, "Duration", IN_), "7.0")
    link(then(aps), exec_in(dl))
    rf = call(ge, "/Script/UMG.Widget:RemoveFromParent", o, 2800, 0)
    link(then(dl), exec_in(rf)); link(ret(cw), pin(rf, "self", IN_))
    compile_bp(ch)
    return ch


# ======================================================================= ejecutar
saved = []
try:
    if not ERRORS:
        w1 = try_block("WBP_Final", lambda: make_menu_widget("WBP_Final", "ESCAPARON!", unreal.LinearColor(0.35, 0.9, 0.45, 1.0), "VOLVER A JUGAR"))
        w2 = try_block("WBP_TiempoAgotado", lambda: make_menu_widget("WBP_TiempoAgotado", "SE ACABO EL TIEMPO", unreal.LinearColor(0.82, 0.12, 0.17, 1.0), "REINTENTAR"))
        sf = try_block("BP_SalidaFinal", build_salida_final)
        sal = try_block("BP_Salida", build_salida)
        lz = try_block("BP_Llave + Zona", build_llave)
        tp = try_block("BP_TeleportTest", build_tp)
        ch = try_block("BP_FirstPersonCharacter", build_pista)
        if not ERRORS:
            for a in [w1, w2, sf, sal, tp, ch] + list(lz or []):
                save(a)
            try_block("puntos llave (navmesh)", sample_key_points)
            if not ERRORS:
                try_block("puntos backrooms", place_back_points)
                try_block("puntos U", place_u_points)
        else:
            log("HAY ERRORES -> no se guarda nada.")
except Exception as e:
    err("general: %s\n%s" % (e, traceback.format_exc()))
finally:
    flush(OUT)
    unreal.log("[YURI] flujo_juego terminado, errores=%d" % len(ERRORS))
    if QUIT:
        unreal.SystemLibrary.execute_console_command(None, "QUIT_EDITOR")
