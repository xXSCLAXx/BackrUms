# -*- coding: utf-8 -*-
# Fase 1 (Yuri): jugador y mandos.
#   - Acciones de entrada nuevas (correr, linterna, interactuar, pausa) con teclado y mando.
#     El DualSense se lee con el plugin RawInput (Config/DefaultInput.ini); el mando de Xbox por XInput.
#     (GameInput se probo y soltaba el DualSense por Bluetooth a los 0.3 s.)
#   - Correr con energia, linterna con bateria (y pilas repartidas por el mapa), escondites en los casilleros.
#   - HUD por jugador (energia, bateria, aviso de interaccion) y vista desde dentro del casillero.
#   - Dificultad (FACIL / NORMAL / DIFICIL): contador final, pilas, gasto de bateria, velocidad de las criaturas.
#   - Menus: dificultad en JUGAR, "MANDO 1 PARA" en OPCIONES, controles con mando, foco para navegar con mando.
# Diseno: docs/superpowers/specs/2026-12-08-terror-jugabilidad-contenido-design.md (8.2-8.7)
#
# Requiere el editor completo (importa una textura y usa la navegacion):  py "<proyecto>/Tools/yuri_fase1.py" --quit
# Solo se aplica una vez (si /Game/BackrUms/Jugador/BP_Pila ya existe, no hace nada).
import os, sys, importlib, traceback
import unreal
_T = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()), "Tools")
sys.path.append(_T)
import mp_lib; importlib.reload(mp_lib)
import yuri_lib; importlib.reload(yuri_lib)
from yuri_lib import *

OUT = os.path.join(LOGDIR, "fase1_log.txt")
QUIT = "--quit" in sys.argv
JUG = "/Game/BackrUms/Jugador/"
IA = "/Game/Input/Actions/"
MAP_COMBINED = "/Game/BackrUms/Maps/LVL_Combined"
REC = os.path.join(TOOLS, "recursos_fase1")
ESC_C = JUG + "BP_Escondite.BP_Escondite_C"
PILA_C = JUG + "BP_Pila.BP_Pila_C"
HUD_C = UI + "WBP_HUD.WBP_HUD_C"
ESCW_C = UI + "WBP_Escondido.WBP_Escondido_C"
OPC_C = UI + "WBP_Opciones.WBP_Opciones_C"
PC_C = FPC + "BP_FirstPersonPlayerController.BP_FirstPersonPlayerController_C"

# valores del diseno (8.3, 8.4, 8.7)
VEL_CORRER = 1.6
GASTO_ENERGIA = 2.0        # por 0.1 s (20/s)
RECARGA_ENERGIA = 1.2      # por 0.1 s (12/s) tras 1 s sin correr
UMBRAL_AGOTADO = 25.0
RUIDO_CORRER, RUIDO_CAMINAR = 1500.0, 400.0
GASTO_BATERIA = 0.1        # por 0.1 s (1/s) x factor de dificultad
PILA_SUMA = 40.0
INTENSIDAD = 60.0          # candelas
DIST_ESCONDITE = 170.0
TXT_MANDO = "MANDO: X / CUADRADO"

les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
ues = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
TEX = {}


def nuevo_bp(nombre, padre, carpeta=JUG):
    f = unreal.BlueprintFactory(); f.set_editor_property("parent_class", padre)
    return at.create_asset(nombre, carpeta[:-1], unreal.Blueprint, f)


def ext(ge, ref, dx, dy, var, accion, clase, obj_pin):
    """Get/Set de una variable de otro Blueprint (accion 'Obtener' o 'Establecer')."""
    n = spawn_find(ge, ref, dx, dy, clase, accion + var, last=accion + var)
    if n is not None and obj_pin is not None:
        link(obj_pin, pin(n, "self", IN_))
    return n


def cast(ge, ref, dx, dy, clase, obj_pin):
    c = spawn_find(ge, ref, dx, dy, "casting", "castto", clase, last="CastTo" + clase)
    if c is not None and obj_pin is not None:
        link(obj_pin, pin_like(c, "Object"))
    return c


# ======================================================================= 1) entrada
def entrada():
    acc = {}
    for nombre, pausa in (("IA_Correr", False), ("IA_Linterna", False), ("IA_Interactuar", False), ("IA_Pausa", True)):
        ia = at.create_asset(nombre, IA[:-1], unreal.InputAction, unreal.InputAction_Factory())
        ia.set_editor_property("value_type", unreal.InputActionValueType.BOOLEAN)
        if pausa:
            ia.set_editor_property("trigger_when_paused", True)
        acc[nombre] = ia
        save(ia)
    imc = unreal.load_asset("/Game/Input/IMC_Default")
    def k(n):
        x = unreal.Key(); x.set_editor_property("key_name", n); return x
    for ia, teclas in (("IA_Correr", ["LeftShift", "Gamepad_LeftThumbstick"]), ("IA_Linterna", ["F", "Gamepad_RightShoulder"]),
                       ("IA_Interactuar", ["Gamepad_FaceButton_Left"]), ("IA_Pausa", ["Gamepad_Special_Right"])):
        for t in teclas:
            imc.map_key(acc[ia], k(t))
    save(imc)
    # La configuracion del DualSense (RawInput) esta en Config/DefaultInput.ini
    return imc


# ======================================================================= 2) ajustes, escondite y pila
def ajustes():
    bp = unreal.load_asset(UI + "BP_Ajustes")
    add_var(bp, "Dificultad", "int"); add_var(bp, "MandoParaJ2", "bool")
    compile_bp(bp)
    set_cdo(bp, {"Dificultad": 1, "MandoParaJ2": True})
    return bp


def bp_escondite():
    bp = nuevo_bp("BP_Escondite", unreal.Actor)
    L.add_member_variable(bp, "Ocupante", obj_type(unreal.Pawn.static_class()))
    add_component(bp, unreal.ArrowComponent, "Mira")
    compile_bp(bp)
    return bp


def textura_rendijas():
    TEX["T_Rendijas"] = textura_ui(os.path.join(REC, "T_Rendijas.png"))


# ======================================================================= 3) personaje
VARS_PJ = [("Energia", "real", 100.0), ("Agotado", "bool", False), ("QuiereCorrer", "bool", False), ("Corriendo", "bool", False),
           ("VelBase", "real", 600.0), ("SinCorrer", "real", 0.0), ("Bateria", "real", 100.0), ("LinternaOn", "bool", False),
           ("FactorBateria", "real", 1.0), ("Escondido", "bool", False), ("Ruido", "real", 0.0), ("Pista", "string", ""),
           ("Dif", "int", 1)]


def personaje_vars():
    ch = unreal.load_asset(CH_PATH)
    for n, t, d in VARS_PJ:
        add_var(ch, n, t)
    L.add_member_variable(ch, "Escondite", obj_type(unreal.load_class(None, ESC_C)))
    L.add_member_variable(ch, "WidgetEscondido", obj_type(unreal.UserWidget.static_class()))
    luz = add_component(ch, unreal.SpotLightComponent, "Linterna", "FirstPersonCamera")
    if luz is not None:
        luz.set_editor_property("intensity_units", unreal.LightUnits.CANDELAS)
        luz.set_editor_property("intensity", INTENSIDAD)
        luz.set_editor_property("attenuation_radius", 2400.0)
        luz.set_editor_property("outer_cone_angle", 26.0)
        luz.set_editor_property("inner_cone_angle", 13.0)
        luz.set_editor_property("light_color", unreal.Color(255, 236, 214, 255))
        luz.set_editor_property("visible", False)
        luz.set_editor_property("relative_location", unreal.Vector(10, 18, -12))
    compile_bp(ch)
    set_cdo(ch, {n: d for n, t, d in VARS_PJ if t != "string"})
    return ch


def personaje_logica():
    ch = unreal.load_asset(CH_PATH)
    ge = graph(ch, "EventGraph")
    reset_spawners()
    bpl = ge.find_event_node("ReceiveBeginPlay")
    base = bpl
    C = CH_C + ":"
    E = eventos(ge, ch, ["CorrerSi", "CorrerNo", "AlternarLinterna", "Interactuar", "ProbarEscondite", "EntrarEscondite",
                         "SalirEscondite", "TicJugador", "IniciarHUD"], base, 2000)
    ge = graph(ch, "EventGraph")
    reset_spawners()

    # --- BeginPlay: dificultad, velocidad base, factor de bateria, temporizadores
    ld, outs = leer_dificultad(ge, base, 300, -1500)
    X = Expr(ge, base, 1500, -1200)
    cmv = getv(ge, "CharacterMovement", base, 1100, -1300)
    mws = ext(ge, base, 1250, -1300, "MaxWalkSpeed", "Obtener", "CharacterMovementComponent", cmv)
    s_vb = setvar(ge, "VelBase", base, 1300, -1500, src=out_obj(mws))
    s_fb = setvar(ge, "FactorBateria", base, 1550, -1500, src=X.por_dif(X.var("Dif"), 0.6, 1.0, 1.4))
    t1 = timer(ge, "TicJugador", base, 1800, -1500, 0.1, True)
    t2 = timer(ge, "IniciarHUD", base, 2100, -1500, 0.6)
    seq(outs, [s_vb, s_fb, t1, t2])
    insert_after(then(bpl), exec_in(ld), then(t2))

    # --- correr
    for nombre, valor, dy in (("CorrerSi", "true", 0), ("CorrerNo", "false", 200)):
        ev = E[nombre]
        link(then(ev), exec_in(setvar(ge, "QuiereCorrer", ev, 250, 0, value=valor)))

    # --- linterna
    ev = E["AlternarLinterna"]
    X = Expr(ge, ev, 200, 250)
    b = branch(ge, ev, 250, 0); link(X.var("Escondido"), pin(b, "Condition", IN_)); link(then(ev), exec_in(b))
    s = setvar(ge, "LinternaOn", ev, 500, 0, src=X.and_(X.not_(X.var("LinternaOn")), X.gt(X.var("Bateria"), 0.0)))
    vis = call(ge, "/Script/Engine.SceneComponent:SetVisibility", ev, 800, 0)
    link(getv(ge, "Linterna", ev, 650, 200), pin(vis, "self", IN_)); link(getv(ge, "LinternaOn", ev, 650, 300), pin(vis, "bNewVisibility", IN_))
    link(then(b, "else"), exec_in(s)); link(then(s), exec_in(vis))

    # --- interactuar (igual que la tecla E: agacharse un instante avisa al servidor; OnStartCrouch decide)
    ev = E["Interactuar"]
    cr = call(ge, "/Script/Engine.Character:Crouch", ev, 250, 0)
    dl = call(ge, KS + "Delay", ev, 500, 0); setv(pin(dl, "Duration", IN_), "0.2")
    uc = call(ge, "/Script/Engine.Character:UnCrouch", ev, 750, 0)
    seq(then(ev), [cr, dl, uc])

    # --- entradas mejoradas (teclado y mando)
    for ia, inicio, fin, dy in (("IA_Correr", "CorrerSi", "CorrerNo", 0), ("IA_Linterna", "AlternarLinterna", None, 300),
                                ("IA_Interactuar", "Interactuar", None, 600)):
        n = spawn_find(ge, base, -600, 2000 + dy, "EnhancedActionEvents", ia, last=ia)
        if n is None:
            continue
        c1 = call(ge, C + inicio, base, -250, 2000 + dy); link(pin(n, "Started", OUT_), exec_in(c1))
        if fin:
            c2 = call(ge, C + fin, base, -250, 2100 + dy); link(pin(n, "Completed", OUT_), exec_in(c2))

    # --- saltar no saca del escondite
    jumps = [n for n in ge.list_all_nodes() if L.get_node_title(n).replace(" ", "") == "Jump"]
    if jumps:
        j = jumps[0]
        X = Expr(ge, j, -300, 200)
        bj = branch(ge, j, -250, 0); link(X.not_(X.var("Escondido")), pin(bj, "Condition", IN_))
        srcs = list(P.list_connected_pins(exec_in(j)))
        P.break_pin_links(exec_in(j))
        for s_ in srcs:
            link(s_, exec_in(bj))
        link(then(bj, "then"), exec_in(j))
    else:
        err("nodo Jump no encontrado")

    # --- OnStartCrouch: ademas de las puertas, probar escondite
    oc = ge.find_event_node("K2_OnStartCrouch") or ge.find_event_node("OnStartCrouch")
    if oc is None:
        err("OnStartCrouch no encontrado")
    else:
        pe = call(ge, C + "ProbarEscondite", oc, 200, -200)
        insert_after(then(oc), exec_in(pe), then(pe))

    # --- ProbarEscondite (servidor)
    ev = E["ProbarEscondite"]
    ba = auth_branch(ge, ev, 200, 0); link(then(ev), exec_in(ba))
    be = branch(ge, ev, 450, 0); link(getv(ge, "Escondido", ev, 350, 200), pin(be, "Condition", IN_)); link(then(ba, "then"), exec_in(be))
    link(then(be, "then"), exec_in(call(ge, C + "SalirEscondite", ev, 700, -150)))
    ga = call(ge, GS + "GetAllActorsOfClass", ev, 700, 100); setv(pin(ga, "ActorClass", IN_), ESC_C)
    link(then(be, "else"), exec_in(ga))
    fn = call(ge, GS + "FindNearestActor", ev, 950, 300)
    link(ret(call(ge, ACT + "K2_GetActorLocation", ev, 800, 450)), pin(fn, "Origin", IN_)); link(pin(ga, "OutActors", OUT_), pin(fn, "ActorsToCheck", IN_))
    ce = cast(ge, ev, 1000, 100, "BP_Escondite", ret(fn)); link(then(ga), exec_in(ce))
    X = Expr(ge, ev, 1100, 400)
    ocup = ext(ge, ev, 1150, 550, "Ocupante", "Obtener", "BPEscondite", out_obj(ce))
    ok = X.and_(X.lt(pin(fn, "Distance", OUT_), DIST_ESCONDITE), X.not_(X.valid(out_obj(ocup))))
    bo = branch(ge, ev, 1300, 100); link(ok, pin(bo, "Condition", IN_)); link(then(ce), exec_in(bo))
    se = setvar(ge, "Escondite", ev, 1550, 100, src=out_obj(ce))
    en = call(ge, C + "EntrarEscondite", ev, 1800, 100)
    link(then(bo, "then"), exec_in(se)); link(then(se), exec_in(en))

    # --- EntrarEscondite
    ev = E["EntrarEscondite"]
    esc = lambda dx, dy: getv(ge, "Escondite", ev, dx, dy)
    s1 = setvar(ge, "Escondido", ev, 250, 0, value="true")
    so = ext(ge, ev, 500, 0, "Ocupante", "Establecer", "BPEscondite", esc(400, 200))
    link(self_pin(ge, ev, 400, 300), pin_like(so, "Ocupante"))
    s2 = setvar(ge, "LinternaOn", ev, 750, 0, value="false")
    vis = call(ge, "/Script/Engine.SceneComponent:SetVisibility", ev, 1000, 0)
    link(getv(ge, "Linterna", ev, 900, 200), pin(vis, "self", IN_)); setv(pin(vis, "bNewVisibility", IN_), "false")
    X = Expr(ge, ev, 1100, 350)
    loc = X.r("Add_VectorVector", A=X.r(ACT + "K2_GetActorLocation", self=esc(1100, 500)), B="0,0,96")
    sl = call(ge, ACT + "K2_SetActorLocation", ev, 1250, 0); link(loc, pin(sl, "NewLocation", IN_)); setv(pin(sl, "bTeleport", IN_), "true")
    ctl = ret(call(ge, PAWN + "GetController", ev, 1350, 250))
    scr = call(ge, CTRL + "SetControlRotation", ev, 1500, 0); link(ctl, pin(scr, "self", IN_))
    link(X.r(ACT + "K2_GetActorRotation", self=esc(1350, 550)), pin(scr, "NewRotation", IN_))
    sim = call(ge, CTRL + "SetIgnoreMoveInput", ev, 1750, 0); link(ctl, pin(sim, "self", IN_)); setv(pin(sim, "bNewMoveInput", IN_), "true")
    seq(then(ev), [s1, so, s2, vis, sl, scr, sim])
    # vista desde dentro (solo en la pantalla de ese jugador)
    lc = branch(ge, ev, 2000, 0); link(ret(call(ge, PAWN + "IsLocallyControlled", ev, 1900, 200)), pin(lc, "Condition", IN_))
    link(then(sim), exec_in(lc))
    cpc = cast(ge, ev, 2250, 0, "PlayerController", ctl); link(then(lc, "then"), exec_in(cpc))
    cw = create_widget(ge, ESCW_C, out_obj(cpc), ev, 2550, 0)
    sw = setvar(ge, "WidgetEscondido", ev, 2850, 0, src=ret(cw))
    ap = call(ge, UW + "AddToPlayerScreen", ev, 3100, 0); link(ret(cw), pin(ap, "self", IN_)); setv(pin(ap, "ZOrder", IN_), "2")
    seq(then(cpc), [cw, sw, ap])

    # --- SalirEscondite
    ev = E["SalirEscondite"]
    s1 = setvar(ge, "Escondido", ev, 250, 0, value="false")
    so = ext(ge, ev, 500, 0, "Ocupante", "Establecer", "BPEscondite", getv(ge, "Escondite", ev, 400, 200))
    ctl = ret(call(ge, PAWN + "GetController", ev, 650, 250))
    rim = call(ge, CTRL + "ResetIgnoreMoveInput", ev, 750, 0); link(ctl, pin(rim, "self", IN_))
    X = Expr(ge, ev, 900, 300)
    wv = getv(ge, "WidgetEscondido", ev, 950, 450)
    bw = branch(ge, ev, 1000, 0); link(X.valid(wv), pin(bw, "Condition", IN_))
    rf = call(ge, WG + "RemoveFromParent", ev, 1250, 0); link(wv, pin(rf, "self", IN_))
    seq(then(ev), [s1, so, rim, bw]); link(then(bw, "then"), exec_in(rf))

    # --- TicJugador (cada 0.1 s, solo el jugador local): energia, velocidad, ruido, bateria, aviso
    ev = E["TicJugador"]
    lc = branch(ge, ev, 200, 0); link(ret(call(ge, PAWN + "IsLocallyControlled", ev, 100, 200)), pin(lc, "Condition", IN_))
    link(then(ev), exec_in(lc))
    X = Expr(ge, ev, 200, 500)
    mov = X.gt(X.vsize(X.r(ACT + "GetVelocity")), 10.0)
    corr = X.and_(X.and_(X.var("QuiereCorrer"), X.not_(X.var("Agotado"))), X.and_(mov, X.not_(X.var("Escondido"))))
    n = []
    n.append(setvar(ge, "Corriendo", ev, 400, 0, src=corr))
    smw = ext(ge, ev, 650, 0, "MaxWalkSpeed", "Establecer", "CharacterMovementComponent", getv(ge, "CharacterMovement", ev, 550, 200))
    link(X.sel(X.mul(X.var("VelBase"), VEL_CORRER), X.var("VelBase"), X.var("Corriendo")), pin_like(smw, "MaxWalkSpeed"))
    n.append(smw)
    n.append(setvar(ge, "SinCorrer", ev, 900, 0, src=X.sel(0.0, X.add(X.var("SinCorrer"), 0.1), X.var("Corriendo"))))
    delta = X.sel(-GASTO_ENERGIA, X.sel(RECARGA_ENERGIA, 0.0, X.ge_(X.var("SinCorrer"), 1.0)), X.var("Corriendo"))
    n.append(setvar(ge, "Energia", ev, 1150, 0, src=X.clamp(X.add(X.var("Energia"), delta), 0.0, 100.0)))
    n.append(setvar(ge, "Agotado", ev, 1400, 0, src=X.or_(X.le(X.var("Energia"), 0.0), X.and_(X.var("Agotado"), X.lt(X.var("Energia"), UMBRAL_AGOTADO)))))
    n.append(setvar(ge, "Ruido", ev, 1650, 0, src=X.sel(0.0, X.sel(X.sel(RUIDO_CORRER, RUIDO_CAMINAR, X.var("Corriendo")), 0.0, mov), X.var("Escondido"))))
    n.append(setvar(ge, "Bateria", ev, 1900, 0, src=X.sel(X.fmax(X.sub(X.var("Bateria"), X.mul(X.var("FactorBateria"), GASTO_BATERIA)), 0.0),
                                                         X.var("Bateria"), X.var("LinternaOn"))))
    n.append(setvar(ge, "LinternaOn", ev, 2150, 0, src=X.and_(X.var("LinternaOn"), X.gt(X.var("Bateria"), 0.0))))
    vis = call(ge, "/Script/Engine.SceneComponent:SetVisibility", ev, 2400, 0)
    link(getv(ge, "Linterna", ev, 2300, 200), pin(vis, "self", IN_)); link(X.var("LinternaOn"), pin(vis, "bNewVisibility", IN_))
    n.append(vis)
    si = call(ge, "/Script/Engine.LightComponent:SetIntensity", ev, 2650, 0)
    link(getv(ge, "Linterna", ev, 2550, 200), pin(si, "self", IN_))
    parp = X.and_(X.lt(X.var("Bateria"), 20.0), X.lt(X.rand(), 0.3))
    link(X.sel(INTENSIDAD * 0.12, INTENSIDAD, parp), pin(si, "NewIntensity", IN_))
    n.append(si)
    ga = call(ge, GS + "GetAllActorsOfClass", ev, 2900, 0); setv(pin(ga, "ActorClass", IN_), ESC_C)
    n.append(ga)
    fn = call(ge, GS + "FindNearestActor", ev, 3100, 300)
    link(X.r(ACT + "K2_GetActorLocation"), pin(fn, "Origin", IN_)); link(pin(ga, "OutActors", OUT_), pin(fn, "ActorsToCheck", IN_))
    cerca = X.and_(X.valid(ret(fn)), X.lt(pin(fn, "Distance", OUT_), DIST_ESCONDITE))
    tecla = X.sels("I", "E", X.eqi(X.var("IndicePersonaje"), 1))
    accion = X.sels("SALIR DEL ESCONDITE", "ESCONDERSE", X.var("Escondido"))
    texto = X.cat("[", tecla, "]  ", accion, "   ·   " + TXT_MANDO)
    n.append(setvar(ge, "Pista", ev, 3350, 0, src=X.sels(texto, "", cerca)))
    seq(then(lc, "then"), n)

    # --- IniciarHUD: HUD en la pantalla de cada jugador local
    ev = E["IniciarHUD"]
    lc = branch(ge, ev, 200, 0); link(ret(call(ge, PAWN + "IsLocallyControlled", ev, 100, 200)), pin(lc, "Condition", IN_))
    cpc = cast(ge, ev, 450, 0, "PlayerController", ret(call(ge, PAWN + "GetController", ev, 300, 250)))
    cw = create_widget(ge, HUD_C, out_obj(cpc), ev, 750, 0)
    ap = call(ge, UW + "AddToPlayerScreen", ev, 1050, 0); link(ret(cw), pin(ap, "self", IN_)); setv(pin(ap, "ZOrder", IN_), "1")
    link(then(ev), exec_in(lc)); link(then(lc, "then"), exec_in(cpc)); seq(then(cpc), [cw, ap])
    compile_bp(ch)
    return ch


# ======================================================================= 4) pila y gestor de la partida
def bp_pila():
    bp = nuevo_bp("BP_Pila", unreal.Actor)
    m = add_component(bp, unreal.StaticMeshComponent, "Malla")
    if m is not None:
        m.set_editor_property("static_mesh", unreal.load_asset("/Engine/BasicShapes/Cylinder"))
        m.set_editor_property("relative_scale3d", unreal.Vector(0.12, 0.12, 0.24))
        m.set_collision_profile_name("NoCollision")
        mat = unreal.load_asset("/Game/BackrUms/Materials/M_Llave")
        if mat:
            m.set_material(0, mat)
    luz = add_component(bp, unreal.PointLightComponent, "Brillo")
    if luz is not None:
        luz.set_editor_property("intensity_units", unreal.LightUnits.CANDELAS)
        luz.set_editor_property("intensity", 6.0)
        luz.set_editor_property("attenuation_radius", 260.0)
        luz.set_editor_property("light_color", unreal.Color(255, 230, 190, 255))
        luz.set_editor_property("cast_shadows", False)
    z = add_component(bp, unreal.SphereComponent, "Zona")
    if z is not None:
        z.set_editor_property("sphere_radius", 90.0)
        z.set_collision_profile_name("OverlapAllDynamic")
    compile_bp(bp)
    ge = graph(bp, "EventGraph")
    reset_spawners()
    ov = ge.find_event_node("ReceiveActorBeginOverlap")
    if ov is None:
        ov = L.add_event_override(bp, "ReceiveActorBeginOverlap", unreal.IntPoint(0, 0)) if hasattr(L, "add_event_override") else None
        ge = graph(bp, "EventGraph")
        ov = ge.find_event_node("ReceiveActorBeginOverlap")
    if ov is None:
        err("BP_Pila: sin evento de solapamiento"); return bp
    ba = auth_branch(ge, ov, 200, 0); link(then(ov), exec_in(ba))
    cc = cast(ge, ov, 450, 0, "BP_FirstPersonCharacter", pin_like(ov, "OtherActor", OUT_)); link(then(ba, "then"), exec_in(cc))
    X = Expr(ge, ov, 500, 300)
    gb = ext(ge, ov, 600, 450, "Bateria", "Obtener", "BPFirstPersonCharacter", out_obj(cc))
    sb = ext(ge, ov, 750, 0, "Bateria", "Establecer", "BPFirstPersonCharacter", out_obj(cc))
    link(X.fmin(X.add(out_obj(gb), PILA_SUMA), 100.0), pin_like(sb, "Bateria"))
    snd = call(ge, GS + "PlaySoundAtLocation", ov, 1000, 0); setv(pin(snd, "Sound", IN_), "/Game/BackrUms/Audio/SFX_KeyPickup.SFX_KeyPickup")
    link(X.r(ACT + "K2_GetActorLocation"), pin(snd, "Location", IN_)); setv(pin_like(snd, "VolumeMultiplier"), "0.6"); setv(pin_like(snd, "PitchMultiplier"), "1.4")
    de = call(ge, ACT + "K2_DestroyActor", ov, 1300, 0)
    seq(then(cc), [sb, snd, de])
    compile_bp(bp)
    return bp


def bp_gestor():
    bp = nuevo_bp("BP_GestorFase1", unreal.Actor)
    add_var(bp, "Dif", "int"); add_var(bp, "Restantes", "int")
    compile_bp(bp)
    set_cdo(bp, {"Dif": 1})
    ge = graph(bp, "EventGraph")
    reset_spawners()
    bpl = ge.find_event_node("ReceiveBeginPlay")
    C = JUG + "BP_GestorFase1.BP_GestorFase1_C:"
    E = eventos(ge, bp, ["SpawnPila", "VelocidadCriaturas"], bpl, 900, 800)
    ge = graph(bp, "EventGraph")
    reset_spawners()
    ba = auth_branch(ge, bpl, 200, 0); link(then(bpl), exec_in(ba))
    dl = call(ge, KS + "Delay", bpl, 450, 0); setv(pin(dl, "Duration", IN_), "1.5"); link(then(ba, "then"), exec_in(dl))
    ld, outs = leer_dificultad(ge, bpl, 700, 0)
    link(then(dl), exec_in(ld))
    X = Expr(ge, bpl, 1500, 300)
    sr = setvar(ge, "Restantes", bpl, 1700, 0, src=X.r("FTrunc", A=X.por_dif(X.var("Dif"), 10.0, 8.0, 5.0)))
    sp = call(ge, C + "SpawnPila", bpl, 1950, 0)
    vel = call(ge, C + "VelocidadCriaturas", bpl, 2200, 0)
    seq(outs, [sr, sp, vel])

    # SpawnPila: una pila cerca de un punto de llave al azar; se llama a si mismo hasta que no quedan
    ev = E["SpawnPila"]
    X = Expr(ge, ev, 200, 300)
    b = branch(ge, ev, 200, 0); link(X.r("Greater_IntInt", A=X.var("Restantes"), B=0), pin(b, "Condition", IN_)); link(then(ev), exec_in(b))
    ga = call(ge, GS + "GetAllActorsWithTag", ev, 450, 0); setv(pin(ga, "Tag", IN_), "PuntoLlave"); link(then(b, "then"), exec_in(ga))
    rnd = call(ge, KA + "Array_Random", ev, 650, 250); link(pin(ga, "OutActors", OUT_), pin_like(rnd, "TargetArray"))
    origen = X.r(ACT + "K2_GetActorLocation", self=pin_like(rnd, "OutItem", OUT_))
    rp = call(ge, "/Script/NavigationSystem.NavigationSystemV1:K2_GetRandomReachablePointInRadius", ev, 700, 0)
    link(origen, pin(rp, "Origin", IN_)); setv(pin(rp, "Radius", IN_), "1800.0")
    loc = X.r("Add_VectorVector", A=pin(rp, "RandomLocation", OUT_), B="0,0,45")
    tr = X.r("MakeTransform", Location=loc, Scale="1,1,1")
    sa = spawn_find(ge, ev, 1000, 0, "Juego|Generaractordesdeclase")
    if sa is not None:
        setv(pin(sa, "Class", IN_), PILA_C)
        link(tr, pin(sa, "SpawnTransform", IN_))
        try:
            setv(pin_like(sa, "CollisionHandlingOverride"), "AlwaysSpawn")
        except Exception:
            pass
    dec = setvar(ge, "Restantes", ev, 1300, 0, src=X.r("Subtract_IntInt", A=X.var("Restantes"), B=1))
    again = call(ge, C + "SpawnPila", ev, 1550, 0)
    if sa is not None:
        link(then(ga), exec_in(sa)); seq(then(sa), [dec, again])

    # VelocidadCriaturas: la velocidad del Tio y de Coaquira x dificultad (sin tocar sus Blueprints)
    ev = E["VelocidadCriaturas"]
    ga = call(ge, GS + "GetAllActorsOfClass", ev, 200, 0); setv(pin(ga, "ActorClass", IN_), BP + "BP_Criatura.BP_Criatura_C")
    link(then(ev), exec_in(ga))
    prev = [then(ga)]
    X = Expr(ge, ev, 300, 400)
    fac = X.por_dif(X.var("Dif"), 0.8, 1.0, 1.15)
    for i in range(4):
        it = call(ge, KA + "Array_Get", ev, 400 + i * 700, 250); link(pin(ga, "OutActors", OUT_), pin_like(it, "TargetArray")); setv(pin_like(it, "Index"), str(i))
        cc = cast(ge, ev, 500 + i * 700, 0, "BP_Criatura", pin_like(it, "Item", OUT_))
        gv = ext(ge, ev, 600 + i * 700, 300, "Velocidad", "Obtener", "BPCriatura", out_obj(cc))
        mc = X.r(PAWN + "GetMovementComponent", self=out_obj(cc))
        cm = cast(ge, ev, 750 + i * 700, 0, "CharacterMovementComponent", mc)
        sm = ext(ge, ev, 1000 + i * 700, 0, "MaxWalkSpeed", "Establecer", "CharacterMovementComponent", out_obj(cm))
        link(X.mul(out_obj(gv), fac), pin_like(sm, "MaxWalkSpeed"))
        for p_ in prev:
            link(p_, exec_in(cc))
        link(then(cc), exec_in(cm)); link(then(cm), exec_in(sm))
        prev = [then(sm), pin(cc, "CastFailed", OUT_), pin(cm, "CastFailed", OUT_)]
    compile_bp(bp)
    return bp


# ======================================================================= 5) widgets: HUD y escondido
def build_hud():
    duplicar_base("WBP_HUD")
    a = Arbol(UI + "WBP_HUD")
    cm = a.w("CajaMenu")
    desenganchar(a, ["TxtTitulo", "TxtAyuda", "TxtIP", "BtnHostear", "BtnUnirse", "BtnLocal", "BtnSalir"])
    fondo(a, color=TRANSP, align=("left", "bottom"), pad=(44, 0, 0, 34))
    a.w("FondoMenu").set_editor_property("visibility", unreal.SlateVisibility.HIT_TEST_INVISIBLE)
    vadd(cm, a.valor("BtnPista", "", ("F_Archivo", "SemiBold", 17), HUESO, centro=False), (0, 0, 0, 12), "left")
    fe = a.new(unreal.HorizontalBox, "FilaEnergia")
    hadd(fe, a.texto("EtqEnergia", "ENERGÍA", fuente=("F_Archivo", "SemiBold", 11), color=CENIZA, esp=220), (0, 0, 12, 0))
    sb = a.sizebox("AnchoEnergia", 200, 5)
    be = a.bloque("BtnEnergia", CARMESI)
    be.set_editor_property("render_transform_pivot", unreal.Vector2D(0.0, 0.5))
    sb.add_child(be)
    hadd(fe, sb)
    vadd(cm, fe, (0, 0, 0, 10), "left")
    fb = a.new(unreal.HorizontalBox, "FilaBateria")
    hadd(fb, a.texto("EtqBateria", "LINTERNA", fuente=("F_Archivo", "SemiBold", 11), color=CENIZA, esp=220), (0, 0, 12, 0))
    for i in range(1, 5):
        s = a.sizebox("AnchoBat%d" % i, 22, 10)
        s.add_child(a.bloque("BtnBat%d" % i, HUESO))
        hadd(fb, s, (0 if i == 1 else 4, 0, 0, 0))
    vadd(cm, fb, (0, 0, 0, 0), "left")
    ocultar(a, ["TxtTitulo", "TxtAyuda", "TxtIP", "BtnHostear", "BtnUnirse", "BtnLocal", "BtnSalir"], cm)
    w = a.bp
    w.modify()
    compile_bp(w)
    ge = clear_event_graph(w)
    reset_spawners()
    tick = ge.find_event_node("Tick") or L.add_event_override(w, "Tick", unreal.IntPoint(0, 600))
    if not hasattr(tick, "get_node_pos"):
        tick = ge.find_event_node("Tick")
    pw = call(ge, UW + "GetOwningPlayerPawn", tick, 100, 250)
    cc = cast(ge, tick, 300, 0, "BP_FirstPersonCharacter", ret(pw)); link(then(tick), exec_in(cc))
    o = out_obj(cc)
    X = Expr(ge, tick, 400, 500)
    g = lambda v: out_obj(ext(ge, tick, 400, 400, v, "Obtener", "BPFirstPersonCharacter", o))
    en = g("Energia"); bt = g("Bateria")
    n = []
    rs = call(ge, WG + "SetRenderScale", tick, 600, 0); link(getv(ge, "BtnEnergia", tick, 500, 200), pin(rs, "self", IN_))
    link(X.r("MakeVector2D", X=X.mul(en, 0.01), Y=1.0), pin(rs, "Scale", IN_)); n.append(rs)
    for i in range(1, 5):
        so = call(ge, WG + "SetRenderOpacity", tick, 600 + i * 250, 0); link(getv(ge, "BtnBat%d" % i, tick, 500 + i * 250, 200), pin(so, "self", IN_))
        link(X.sel(1.0, 0.15, X.gt(bt, (i - 1) * 25.0 + 0.01)), pin(so, "InOpacity", IN_)); n.append(so)
    seq(then(cc), n)
    cst, stx = texto_de_valor(ge, "BtnPista", a_texto(ge, g("Pista"), tick, 1900, 300), tick, 1900, 0)
    link(then(n[-1]), exec_in(cst))
    compile_bp(w)
    return w


def build_escondido():
    duplicar_base("WBP_Escondido")
    a = Arbol(UI + "WBP_Escondido")
    cm = a.w("CajaMenu")
    viejos = desenganchar(a, ["TxtTitulo", "TxtAyuda", "TxtIP", "BtnHostear", "BtnUnirse", "BtnLocal", "BtnSalir"])
    fondo(a, TEX.get("T_Rendijas"), align=("center", "bottom"), pad=(0, 0, 0, 70))
    a.w("FondoMenu").set_editor_property("visibility", unreal.SlateVisibility.HIT_TEST_INVISIBLE)
    estilo_texto(viejos["TxtTitulo"], "ESCONDIDO", ("F_BigShoulders", "Black", 40), HUESO, 300, True)
    vadd(cm, viejos["TxtTitulo"], (0, 0, 0, 4), "center")
    estilo_texto(viejos["TxtAyuda"], "Interactúa otra vez para salir  ·  E (J1)  ·  I (J2)  ·  " + TXT_MANDO,
                 ("F_Archivo", "Medium", 15), CENIZA, 0, True)
    vadd(cm, viejos["TxtAyuda"], (0, 0, 0, 0), "center")
    ocultar(a, ["TxtIP", "BtnHostear", "BtnUnirse", "BtnLocal", "BtnSalir"], cm)
    a.bp.modify()
    compile_bp(a.bp)
    clear_event_graph(a.bp)
    compile_bp(a.bp)
    return a.bp


# ======================================================================= 6) PlayerController: pausa con mando, teclas del J2
def build_pc():
    pc = unreal.load_asset(FPC + "BP_FirstPersonPlayerController")
    ge = graph(pc, "EventGraph")
    reset_spawners()
    ref = [n for n in ge.list_all_nodes() if n.get_class().get_name() == "K2Node_CustomEvent"][0]
    n = spawn_find(ge, ref, -500, 900, "EnhancedActionEvents", "IA_Pausa", last="IA_Pausa")
    if n is not None:
        link(pin(n, "Started", OUT_), exec_in(call(ge, PC_C + ":AlternarPausa", ref, -200, 900)))
    # teclas extra del J2 (el teclado entero llega al J1: se reenvian al personaje del J2)
    for i, (tecla, pres, solt) in enumerate((("Ctrlderecho", "CorrerSi", "CorrerNo"), ("K", "AlternarLinterna", None), ("I", "Interactuar", None))):
        k = spawn_node(ge, "Entrada|KeyboardEvents|" + tecla, ref, -500, 1300 + i * 400)
        if k is None:
            continue
        for salida, fn, dy in (("Pressed", pres, 0), ("Released", solt, 150)):
            if fn is None:
                continue
            gp = call(ge, GS + "GetPlayerCharacter", ref, -300, 1450 + i * 400 + dy); setv(pin(gp, "PlayerIndex", IN_), "1")
            cc = cast(ge, ref, -100, 1300 + i * 400 + dy, "BP_FirstPersonCharacter", ret(gp))
            c = call(ge, CH_C + ":" + fn, ref, 200, 1300 + i * 400 + dy); link(out_obj(cc), pin(c, "self", IN_))
            link(pin(k, salida, OUT_), exec_in(cc)); link(then(cc), exec_in(c))
    compile_bp(pc)
    return pc


# ======================================================================= 7) dificultad en la fase final
def salida_final():
    sf = unreal.load_asset(BP + "BP_SalidaFinal")
    add_var(sf, "Dif", "int")
    compile_bp(sf)
    set_cdo(sf, {"Dif": 1})
    ge = graph(sf, "EventGraph")
    reset_spawners()
    bpl = ge.find_event_node("ReceiveBeginPlay")
    if bpl is None:
        bpl = L.add_event_override(sf, "ReceiveBeginPlay", unreal.IntPoint(0, -600)) if hasattr(L, "add_event_override") else None
        bpl = ge.find_event_node("ReceiveBeginPlay")
    ld, outs = leer_dificultad(ge, bpl, 300, -400)
    targets = list(P.list_connected_pins(then(bpl)))
    P.break_pin_links(then(bpl)); link(then(bpl), exec_in(ld))
    for o in outs:
        for t in targets:
            link(o, t)
    ge = graph(sf, "IniciarFaseFinal")
    timers = [n for n in ge.list_all_nodes() if "SetTimer" in L.get_node_title(n).replace(" ", "")]
    X = Expr(ge, entry_of(ge), 0, 900)
    dur = X.por_dif(X.var("Dif"), 55.0, 40.0, 30.0)
    hechos = 0
    for t in timers:
        v = P.get_pin_value(pin(t, "Time", IN_))
        try:
            v = float(v)
        except Exception:
            continue
        if abs(v - 40.0) < 0.01:
            link(dur, pin(t, "Time", IN_)); hechos += 1
        elif abs(v - 25.0) < 0.01:
            link(X.sub(dur, 15.0), pin(t, "Time", IN_)); hechos += 1
    log("  IniciarFaseFinal: %d temporizadores ligados a la dificultad" % hechos)
    if hechos < 2:
        err("IniciarFaseFinal: se esperaban 2 temporizadores (40 y 25 s), hay %d" % hechos)
    compile_bp(sf)
    return sf


def contador():
    w = unreal.load_asset(UI + "WBP_Contador")
    add_var(w, "Dif", "int")
    compile_bp(w)
    set_cdo(w, {"Dif": 1})
    ge = graph(w, "EventGraph")
    reset_spawners()
    cons = ge.find_event_node("Construct")
    adds = [n for n in ge.list_all_nodes() if L.get_node_title(n).replace(" ", "").startswith("+") or "Add" in n.get_name()]
    ad = None
    for n in ge.list_all_nodes():
        if has_pin(n, "B"):
            try:
                if abs(float(P.get_pin_value(pin(n, "B", IN_))) - 40.0) < 0.01:
                    ad = n
            except Exception:
                pass
    if ad is None:
        err("WBP_Contador: suma +40 no encontrada"); return w
    X = Expr(ge, cons, 0, 700)
    link(X.por_dif(X.var("Dif"), 55.0, 40.0, 30.0), pin(ad, "B", IN_))
    ld, outs = leer_dificultad(ge, cons, 200, -500)
    targets = list(P.list_connected_pins(then(cons)))
    P.break_pin_links(then(cons)); link(then(cons), exec_in(ld))
    for o in outs:
        for t in targets:
            link(o, t)
    compile_bp(w)
    return w


# ======================================================================= 8) menus
def opciones():
    path = UI + "WBP_Opciones"
    a = Arbol(path)
    w = a.bp
    filas = a.w("Filas")
    f = a.new(unreal.HorizontalBox, "FilaMando")
    sb = a.sizebox("AnchoMando", 480)
    sb.add_child(a.texto("EtqMando", "MANDO 1 PARA", fuente=("F_Archivo", "SemiBold", 20), color=HUESO, esp=120))
    hadd(f, sb)
    sv = a.sizebox("AnchoBtnMando", 300)
    sv.add_child(a.boton("BtnMando", "JUGADOR 2", 30, True, True))
    hadd(f, sv)
    vadd(filas, f, (0, 8, 0, 8), "left")
    ay = a.w("TxtAyuda")
    estilo_texto(ay, "El brillo y el volumen se aplican al momento. Con un solo mando, lo normal es dárselo al jugador 2 "
                     "(el jugador 1 sigue con teclado y ratón). Los cambios se guardan al volver.",
                 ("F_Archivo", "Regular", 15), CENIZA, 0, True, wrap=900)
    w.modify()
    add_var(w, "MandoJ2", "bool"); add_var(w, "Dif", "int")
    compile_bp(w)
    set_cdo(w, {"MandoJ2": True, "Dif": 1})
    reset_spawners()
    W = OPC_C + ":"
    # Mostrar: texto del mando
    ge = graph(w, "Mostrar")
    tails = cola_libre(ge)
    X = Expr(ge, entry_of(ge), 0, 900)
    cst, stx = texto_de_valor(ge, "BtnMando", a_texto(ge, X.sels("JUGADOR 2", "JUGADOR 1", X.var("MandoJ2")), entry_of(ge), 2000, 900), entry_of(ge), 2200, 700)
    for t in tails:
        link(t, exec_in(cst))
    # Aplicar: mando 1 -> J2 solo si hay dos jugadores locales
    ge = graph(w, "Aplicar")
    tails = cola_libre(ge, excluir=())
    X = Expr(ge, entry_of(ge), 0, 900)
    gms = X.r("/Script/EngineSettings.GameMapsSettings:GetGameMapsSettings")
    sk = call(ge, "/Script/EngineSettings.GameMapsSettings:SetSkipAssigningGamepadToPlayer1", entry_of(ge), 3000, 700)
    link(gms, pin(sk, "self", IN_))
    dos = X.r("GreaterEqual_IntInt", A=X.r(GS + "GetNumLocalPlayerControllers"), B=2)
    link(X.and_(X.var("MandoJ2"), dos), pin_like(sk, "bSkipFirstPlayer"))
    for t in tails:
        link(t, exec_in(sk))
    # Cargar: Dif y MandoJ2
    ge = graph(w, "Cargar")
    castn = [n for n in ge.list_all_nodes() if n.get_class().get_name() == "K2Node_DynamicCast"][0]
    for t in cola_libre(ge):
        nodo = P.get_owning_node(t)
        exito = has_pin(nodo, "Bri") and bool(P.list_connected_pins(pin(nodo, "Bri", IN_)))
        if exito:
            gd = ext(ge, nodo, 300, 200, "Dificultad", "Obtener", "BPAjustes", out_obj(castn))
            gm = ext(ge, nodo, 300, 350, "MandoParaJ2", "Obtener", "BPAjustes", out_obj(castn))
            s1 = setvar(ge, "Dif", nodo, 300, 0, src=out_obj(gd)); s2 = setvar(ge, "MandoJ2", nodo, 550, 0, src=out_obj(gm))
        else:
            s1 = setvar(ge, "Dif", nodo, 300, 0, value="1"); s2 = setvar(ge, "MandoJ2", nodo, 550, 0, value="true")
        link(t, exec_in(s1)); link(then(s1), exec_in(s2))
    # Guardar: escribir Dif y MandoJ2 antes de SaveGameToSlot
    ge = graph(w, "Guardar")
    castn = [n for n in ge.list_all_nodes() if n.get_class().get_name() == "K2Node_DynamicCast"][0]
    svn = [n for n in ge.list_all_nodes() if "SaveGameToSlot" in L.get_node_title(n).replace(" ", "")][0]
    s1 = ext(ge, svn, -300, 300, "Dificultad", "Establecer", "BPAjustes", out_obj(castn)); link(getv(ge, "Dif", svn, -450, 450), pin_like(s1, "Dificultad"))
    s2 = ext(ge, svn, -100, 300, "MandoParaJ2", "Establecer", "BPAjustes", out_obj(castn)); link(getv(ge, "MandoJ2", svn, -250, 450), pin_like(s2, "MandoParaJ2"))
    srcs = list(P.list_connected_pins(exec_in(svn))); P.break_pin_links(exec_in(svn))
    for s_ in srcs:
        link(s_, exec_in(s1))
    link(then(s1), exec_in(s2)); link(then(s2), exec_in(svn))
    compile_bp(w)
    # CambiarDificultad (la usa el menu de inicio)
    ge = G.create_and_edit_function_graph(w, "CambiarDificultad"); e = entry_of(ge)
    X = Expr(ge, e, 200, 300)
    sd = setvar(ge, "Dif", e, 500, 0, src=X.r("Percent_IntInt", A=X.r("Add_IntInt", A=X.var("Dif"), B=1), B=3))
    seq(then(e), [call(ge, W + "Cargar", e, 250, 0), sd, call(ge, W + "Guardar", e, 750, 0)])
    # EventGraph: boton del mando + foco inicial
    ge = graph(w, "EventGraph")
    cons = ge.find_event_node("Construct")
    prev = fin_cadena(cons)
    if prev is None:
        err("opciones: final del Construct no encontrado")
    else:
        prev, ce = bind_click(ge, prev, "BtnMando", "AlMando", cons, 12)
        X = Expr(ge, ce, 200, 300)
        sm = setvar(ge, "MandoJ2", ce, 300, 0, src=X.not_(X.var("MandoJ2")))
        seq(then(ce), [sm, call(ge, W + "Aplicar", ce, 550, 0), call(ge, W + "Mostrar", ce, 800, 0)])
        foco(ge, "BtnMenosSens", prev, cons, 300 + 13 * 330, 0)
    compile_bp(w)
    return w


def foco_por_tick(ge, w, var_sub, botones, ref):
    """En cada Tick: si nada del menu tiene el foco y no hay un submenu encima, darselo al boton indicado.
    botones: [(condicion_pin_o_None, nombre_boton)] (el primero cuya condicion sea cierta)."""
    tick = ge.find_event_node("Tick")
    if tick is None:
        L.add_event_override(w, "Tick", unreal.IntPoint(0, 4000))
        tick = ge.find_event_node("Tick")
    X = Expr(ge, tick, 200, 400)
    libre = X.not_(X.r(WG + "HasFocusedDescendants"))
    if var_sub:
        # El AND de Blueprint evalua los dos lados: IsInViewport sobre un Sub vacio da "Accessed None".
        # Por eso se separa con una rama: Sub valido -> comprobar si esta en pantalla; si no, solo el foco.
        sub = X.var(var_sub)
        bv = branch(ge, tick, 250, 0); link(X.valid(sub), pin(bv, "Condition", IN_)); link(then(tick), exec_in(bv))
        b = branch(ge, tick, 450, -150); link(then(bv, "then"), exec_in(b))
        link(X.and_(libre, X.not_(X.r(WG + "IsInViewport", self=X.var(var_sub)))), pin(b, "Condition", IN_))
        ba = branch(ge, tick, 450, 150); link(then(bv, "else"), exec_in(ba)); link(libre, pin(ba, "Condition", IN_))
        salidas = [then(b, "then"), then(ba, "then")]
    else:
        b = branch(ge, tick, 300, 0); link(libre, pin(b, "Condition", IN_)); link(then(tick), exec_in(b))
        salidas = [then(b, "then")]
    if len(botones) == 1:
        f = foco(ge, botones[0][1], salidas[0], tick, 700, 0)
        for o in salidas[1:]:
            link(o, exec_in(f))
    else:
        b2 = branch(ge, tick, 650, 0); link(botones[0][0](X), pin(b2, "Condition", IN_))
        for o in salidas:
            link(o, exec_in(b2))
        foco(ge, botones[0][1], then(b2, "then"), tick, 900, -100)
        foco(ge, botones[1][1], then(b2, "else"), tick, 900, 200)


def guardar_sub(ge, w, var_sub, clases):
    """Guarda en var_sub el submenu creado (CreateWidget de las clases dadas) para no robarle el foco."""
    n = 0
    for cw in [x for x in ge.list_all_nodes() if x.get_class().get_name() == "K2Node_CreateWidget"]:
        v = str(P.get_pin_value(pin(cw, "Class", IN_)))
        if not any(c in v for c in clases):
            continue
        src = [P.get_owning_node(p_) for p_ in P.list_connected_pins(exec_in(cw))]
        if not src or src[0].get_class().get_name() != "K2Node_CustomEvent":
            continue
        s = setvar(ge, var_sub, cw, 0, 300, src=ret(cw))
        insert_after(then(cw), exec_in(s), then(s)); n += 1
    log("  %s: %d submenus registrados" % (w.get_name(), n))


def inicio():
    path = NET + "WBP_MenuConexion"
    a = Arbol(path)
    w = a.bp
    p1 = a.w("PanelJugar")
    hijos = list(p1.get_all_children())
    for h in hijos:
        p1.remove_child(h)
    bd = a.boton("BtnDificultad", "DIFICULTAD · NORMAL", 28, True, True)
    orden = [(a.w("EtqJugar"), (0, 0, 0, 12), "center"), (bd, (0, 2, 0, 12), "fill"), (a.w("BtnLocal"), (0, 2, 0, 2), "fill"),
             (a.w("BtnHostear"), (0, 2, 0, 2), "fill"), (a.w("TxtIP"), (22, 14, 22, 4), "fill"), (a.w("BtnUnirse"), (0, 2, 0, 2), "fill"),
             (a.w("TxtAyuda"), (0, 8, 0, 10), "center"), (a.w("BtnVolver"), (0, 2, 0, 2), "fill")]
    for wd, pad, h in orden:
        if wd is not None:
            vadd(p1, wd, pad, h)
    w.modify()
    L.add_member_variable(w, "Opc", obj_type(unreal.load_class(None, OPC_C)))
    L.add_member_variable(w, "Sub", obj_type(unreal.UserWidget.static_class()))
    compile_bp(w)
    ge = graph(w, "EventGraph")
    reset_spawners()
    cons = ge.find_event_node("Construct")
    # el WBP_Opciones oculto que aplica los ajustes queda guardado en Opc
    E = eventos(ge, w, ["MostrarDificultad"], cons, 7000)
    ge = graph(w, "EventGraph")
    reset_spawners()
    cons = ge.find_event_node("Construct")
    def _src(x):
        c = P.list_connected_pins(exec_in(x))
        return P.get_owning_node(c[0]).get_class().get_name() if c else ""
    cwo = [x for x in ge.list_all_nodes() if x.get_class().get_name() == "K2Node_CreateWidget" and "WBP_Opciones" in str(P.get_pin_value(pin(x, "Class", IN_)))
           and _src(x) not in ("K2Node_CustomEvent", "")]
    if not cwo:
        err("inicio: CreateWidget de opciones no encontrado"); return w
    cwo = cwo[0]
    so = setvar(ge, "Opc", cwo, 0, 300, src=ret(cwo)); insert_after(then(cwo), exec_in(so), then(so))
    cy = [P.get_owning_node(p_) for p_ in P.list_connected_pins(then(so))][0]
    guardar_sub(ge, w, "Sub", ["WBP_Controles", "WBP_Creditos", "WBP_Opciones"])
    prev, ce = bind_click(ge, then(cy), "BtnDificultad", "AlDificultad", cons, 14)
    ev = E["MostrarDificultad"]
    X = Expr(ge, ev, 200, 300)
    d = out_obj(ext(ge, ev, 150, 200, "Dif", "Obtener", "WBPOpciones", getv(ge, "Opc", ev, 0, 200)))
    nombre = X.sels("FÁCIL", X.sels("DIFÍCIL", "NORMAL", X.eqi(d, 2)), X.eqi(d, 0))
    cst, stx = texto_de_valor(ge, "BtnDificultad", a_texto(ge, X.cat("DIFICULTAD · ", nombre), ev, 900, 300), ev, 1000, 0)
    link(then(ev), exec_in(cst))
    C = NET + "WBP_MenuConexion.WBP_MenuConexion_C:"
    cd = call(ge, OPC_C + ":CambiarDificultad", ce, 300, 0); link(getv(ge, "Opc", ce, 150, 200), pin(cd, "self", IN_))
    seq(then(ce), [cd, call(ge, C + "MostrarDificultad", ce, 600, 0)])
    link(prev, exec_in(call(ge, C + "MostrarDificultad", cons, 300 + 15 * 330, 0)))
    # foco: panel principal -> JUGAR, panel jugar -> LOCAL
    foco_por_tick(ge, w, "Sub", [(lambda X: X.r("EqualEqual_IntInt", A=X.r("/Script/UMG.WidgetSwitcher:GetActiveWidgetIndex", self=X.var("Paneles")), B=0), "BtnJugar"),
                                 (None, "BtnLocal")], cons)
    compile_bp(w)
    return w


def pausa_y_fines():
    r = []
    for nombre, boton, subs in (("WBP_Pausa", "BtnContinuar", ["WBP_Controles", "WBP_Opciones"]), ("WBP_Reintentar", "BtnHostear", None),
                                ("WBP_TiempoAgotado", "BtnHostear", None), ("WBP_Final", "BtnHostear", None),
                                ("WBP_Controles", "BtnSalir", None), ("WBP_Creditos", "BtnSalir", None),
                                ("WBP_Opciones", "BtnMenosSens", None)):
        w = unreal.load_asset(UI + nombre)
        if subs:
            L.add_member_variable(w, "Sub", obj_type(unreal.UserWidget.static_class()))
            compile_bp(w)
        ge = graph(w, "EventGraph")
        reset_spawners()
        if subs:
            guardar_sub(ge, w, "Sub", subs)
        foco_por_tick(ge, w, "Sub" if subs else None, [(None, boton)], None)
        compile_bp(w)
        r.append(w)
    return r


def controles():
    a = Arbol(UI + "WBP_Controles")
    cols = a.w("Columnas")
    def fila(col, n, i, tecla, accion, ancho=190):
        vb = a.w(col)
        f = a.new(unreal.HorizontalBox, "%sFila%d" % (n, i))
        sb = a.sizebox("%sAncho%d" % (n, i), ancho)
        cuadro = a.new(unreal.Border, "%sTecla%d" % (n, i))
        cuadro.set_editor_property("brush_color", CARMESI)
        cuadro.set_editor_property("padding", unreal.Margin(10, 2, 10, 2))
        cuadro.set_editor_property("horizontal_alignment", unreal.HorizontalAlignment.H_ALIGN_CENTER)
        cuadro.add_child(a.texto("%sTeclaTxt%d" % (n, i), tecla, fuente=("F_BigShoulders", "Black", 22), color=NEGRO, sombra=False))
        sb.add_child(cuadro)
        hadd(f, sb)
        hadd(f, a.texto("%sAccion%d" % (n, i), accion, fuente=("F_Archivo", "Medium", 20), color=HUESO), (18, 0, 0, 0))
        vadd(vb, f, (0, 5, 0, 5), "left")
    t = a.w("J1Accion3")
    if t:
        t.set_editor_property("text", unreal.Text("Puertas / esconderse"))
    fila("J1", "J1", 5, "SHIFT", "Correr"); fila("J1", "J1", 6, "F", "Linterna")
    fila("J2", "J2", 3, "CTRL DER.", "Correr"); fila("J2", "J2", 4, "K", "Linterna"); fila("J2", "J2", 5, "I", "Puertas / esconderse")
    vb = a.new(unreal.VerticalBox, "JM")
    vadd(vb, a.texto("JMCab", "MANDO · XBOX / PLAYSTATION", fuente=("F_BigShoulders", "Bold", 34), color=CARMESI, esp=60), (0, 0, 0, 14), "left")
    hadd(cols, vb, (70, 0, 0, 0), "top")
    for i, (tk, ac) in enumerate((("STICK IZQ.", "Moverse"), ("STICK DER.", "Mirar"), ("A / CRUZ", "Saltar"), ("X / CUADRADO", "Puertas / esconderse"),
                                  ("L3", "Correr (pulsar el stick)"), ("RB / R1", "Linterna"), ("START / OPTIONS", "Pausa"))):
        fila("JM", "JM", i, tk, ac, 210)
    a.bp.modify()
    compile_bp(a.bp)
    return a.bp


# ======================================================================= 9) mapa: escondites y gestor
def mapa():
    les.load_level(MAP_COMBINED)
    world = ues.get_editor_world()
    nav = unreal.NavigationSystemV1
    acts = eas.get_all_level_actors()
    lockers = []
    for x in acts:
        if isinstance(x, unreal.StaticMeshActor):
            m = x.static_mesh_component.static_mesh
            if m and "rusty_school_locker" in m.get_path_name() and x.get_actor_location().x < 100000:
                lockers.append(x)
    esc_cls = unreal.load_class(None, ESC_C)
    n = 0
    for lk in lockers:
        o, e = lk.get_actor_bounds(False)
        mejor, mejor_k = None, 0
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            ext_ = e.x if dx else e.y
            k = 0
            primero = None
            for d in (50, 110, 170, 230):
                p = unreal.Vector(o.x + dx * (ext_ + d), o.y + dy * (ext_ + d), o.z)
                q = nav.project_point_to_navigation(world, p, None, None, unreal.Vector(25, 25, 300))
                if q is None:
                    break
                k += 1
                if primero is None:
                    primero = q
            if k > mejor_k:
                mejor, mejor_k = (primero, dx, dy), k
        if mejor is None or mejor_k < 2:
            log("  casillero %s sin espacio delante, se omite" % lk.get_actor_label()); continue
        q, dx, dy = mejor
        yaw = {(1, 0): 0.0, (-1, 0): 180.0, (0, 1): 90.0, (0, -1): -90.0}[(dx, dy)]
        a = eas.spawn_actor_from_class(esc_cls, q, unreal.Rotator(0, 0, yaw))
        n += 1
        a.set_actor_label("Escondite_%02d" % n)
    log("  %d escondites en %d casilleros" % (n, len(lockers)))
    if n < 6:
        err("pocos escondites (%d)" % n)
    g = eas.spawn_actor_from_class(unreal.load_class(None, JUG + "BP_GestorFase1.BP_GestorFase1_C"), unreal.Vector(0, 0, 0), unreal.Rotator(0, 0, 0))
    g.set_actor_label("GestorFase1")
    log("  mapa guardado=%s" % les.save_current_level())


# ======================================================================================== main
def main():
    if EAL.does_asset_exist(JUG + "BP_Pila"):
        err("BP_Pila ya existe: este script ya se aplico. No se hace nada.")
        return
    cargar_fuentes()
    built = []
    try_block("entrada", entrada)
    built.append(try_block("ajustes", ajustes))
    built.append(try_block("escondite", bp_escondite))
    try_block("textura rendijas", textura_rendijas)
    built.append(try_block("personaje: variables", personaje_vars))
    built.append(try_block("HUD", build_hud))
    built.append(try_block("escondido", build_escondido))
    built.append(try_block("personaje: logica", personaje_logica))
    built.append(try_block("pila", bp_pila))
    built.append(try_block("gestor", bp_gestor))
    built.append(try_block("PlayerController", build_pc))
    built.append(try_block("salida final", salida_final))
    built.append(try_block("contador", contador))
    built.append(try_block("opciones", opciones))
    built.append(try_block("inicio", inicio))
    r = try_block("pausa y fines (foco)", pausa_y_fines)
    built += (r or [])
    built.append(try_block("controles", controles))
    # recompilar el personaje y el PC al final (usan widgets y clases nuevas)
    for p_ in (CH_PATH, FPC + "BP_FirstPersonPlayerController"):
        compile_bp(unreal.load_asset(p_))
    for b in built:
        if b is not None and hasattr(b, "get_path_name"):
            save(b)
    for p_ in (CH_PATH, FPC + "BP_FirstPersonPlayerController", UI + "WBP_HUD", UI + "WBP_Escondido"):
        save(unreal.load_asset(p_))
    if TEX.get("T_Rendijas"):
        save(TEX["T_Rendijas"])
    try_block("mapa", mapa)


try:
    main()
except Exception:
    err(traceback.format_exc())
finally:
    flush(OUT)
    if QUIT:
        unreal.SystemLibrary.execute_console_command(None, "QUIT_EDITOR")
