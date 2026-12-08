# -*- coding: utf-8 -*-
# Fase 2 (Blueprints): BP_DirectorCriaturas, BP_Kharisiri, BP_Jukumari y lo que se anade al personaje.
# Lo llama Tools/yuri_criaturas.py (--bps). Reglas en la spec, secciones 8.8, 8.9 y 8.10.
#
# Red sin eventos "Run on Server": las decisiones las toma el servidor en temporizadores (Pensar, Vigilar) y los
# clientes reaccionan en su Tick cuando cambia una variable replicada (Estado, Fase): sonidos y temblor.
import unreal
from yuri_lib import *

CRI = "/Game/BackrUms/Criaturas/"
CHARS = "/Game/BackrUms/Characters/"
AUD = "/Game/BackrUms/Audio/Fase2/"
CR_C = BP + "BP_Criatura.BP_Criatura_C"
KH_P = CRI + "BP_Kharisiri"; KH_C = KH_P + ".BP_Kharisiri_C"
JU_P = CRI + "BP_Jukumari"; JU_C = JU_P + ".BP_Jukumari_C"
DI_P = CRI + "BP_DirectorCriaturas"; DI_C = DI_P + ".BP_DirectorCriaturas_C"
TE_P = CRI + "BP_TemblorJukumari"; TE_C = TE_P + ".BP_TemblorJukumari_C"
LLAVE_C = BP + "BP_Llave.BP_Llave_C"
SF_C = BP + "BP_SalidaFinal.BP_SalidaFinal_C"
GESTOR = "/Game/BackrUms/Jugador/BP_GestorFase1"
AI = "/Script/AIModule.AIBlueprintHelperLibrary:"
NAV = "/Script/NavigationSystem.NavigationSystemV1:"
AC = "/Script/Engine.AudioComponent:"
MAP_COMBINED = "/Game/BackrUms/Maps/LVL_Combined"

# ---- numeros de la spec (8.8 / 8.9)
K_VISTA = 2500.0        # "a la vista": < 25 m
K_CERCA = 600.0         # cualquiera a < 6 m -> ataca
K_SEG_VISTO = 6.0       # 6 s seguidos a la vista -> ataca
K_SEG_SIN_VER = 3.0     # 3 s sin verlo -> se va
K_SEG_VIVO = 25.0       # nadie se acerca en 25 s -> se va
K_VEL_ATAQUE = 650.0
J_VISTA = 3000.0
J_CONO = 0.819          # cos(35): cono de 70 grados
J_SEG_PERDIDO = 4.0
J_SEG_BUSCA = 6.0
J_LEJOS = 6000.0
VEL_BASE = 600.0        # caminar del jugador
ATRAPA = 150.0
OJOS = "0,0,60"

TICK_K = 0.2
TICK_J = 0.25


def vtype():
    return L.get_struct_type(unreal.Vector.static_struct())


JUG_VARS = []
for _i in (0, 1):
    JUG_VARS += [("V%d" % _i, "bool"), ("E%d" % _i, "bool"), ("P%d" % _i, "vec"), ("A%d" % _i, "vec"), ("Vel%d" % _i, "vec")]


def vars_(bp, lista):
    ya = [str(v) for v in L.list_member_variable_names(bp)]
    for n, t in lista:
        if n in ya:
            continue
        if t == "vec":
            t = vtype()
        elif isinstance(t, str) and t.startswith("obj:"):
            t = obj_type(unreal.load_class(None, t[4:]))
        add_var(bp, n, t)


def replicar(bp, var):
    try:
        cur = L.get_blueprint_variable_replication(bp, var)
        enum = type(cur)
        val = None
        for nm in ("REPLICATED", "REPLICATE", "REPLICATION_REPLICATED"):
            val = getattr(enum, nm, None)
            if val is not None:
                break
        if val is None:
            err("replicacion: valores %s" % [a for a in dir(enum) if a.isupper()]); return
        L.set_blueprint_variable_replication(bp, var, val)
    except Exception as e:
        err("replicar %s.%s: %s" % (bp.get_name(), var, e))


def nuevo(ruta, padre):
    nombre = ruta.split("/")[-1]
    if EAL.does_asset_exist(ruta):
        # reaplicar: se conserva el asset (el nivel lo referencia) y se vacia su grafo
        bp = unreal.load_asset(ruta)
        try:
            ge = graph(bp, "EventGraph")
            todos = list(ge.list_all_nodes())
            for n in todos:
                for p in L.list_all_pins(n):
                    P.break_pin_links(p)
            if todos:
                ge.remove_nodes(todos)
        except Exception as e:
            log("  %s sin EventGraph (%s)" % (nombre, e))
        return bp
    f = unreal.BlueprintFactory(); f.set_editor_property("parent_class", padre)
    bp = at.create_asset(nombre, ruta[:ruta.rfind("/")], unreal.Blueprint, f)
    if bp is None:
        err("no se pudo crear " + ruta)
    return bp


def sin_padre(ge):
    """Quita las llamadas al padre que el editor anade al sobrescribir eventos (el Tio no debe correr aqui)."""
    ps = [n for n in ge.list_all_nodes() if n.get_class().get_name() == "K2Node_CallParentFunction"]
    for n in ps:
        for p in L.list_all_pins(n):
            P.break_pin_links(p)
    if ps:
        ge.remove_nodes(ps)


def evento(bp, ge, nombre, y):
    n = ge.find_event_node(nombre)
    if n is None:
        n = L.add_event_override(bp, nombre, unreal.IntPoint(0, y))
        if n is None:
            n = ge.find_event_node(nombre)
    return n


def leer_obj(ge, ref, dx, dy, clase_cat, var, obj):
    """Lee una variable de otro Blueprint (pin de salida)."""
    n = spawn_find(ge, ref, dx, dy, clase_cat, "Obtener" + var, last="Obtener" + var)
    if n is None:
        return None
    if obj is not None:
        link(obj, pin(n, "self", IN_))
    return pin_like(n, var, OUT_)


def poner_obj(ge, ref, dx, dy, clase_cat, var, obj, valor):
    n = spawn_find(ge, ref, dx, dy, clase_cat, "Establecer" + var, last="Establecer" + var)
    if n is None:
        return None
    link(obj, pin(n, "self", IN_))
    p = pin_like(n, var)
    if es_pin(valor):
        link(valor, p)
    else:
        setv(p, str(valor))
    return n


def cast_n(ge, ref, dx, dy, clase, obj):
    c = spawn_find(ge, ref, dx, dy, "casting", "castto", clase, last="CastTo" + clase)
    if c is not None and obj is not None:
        link(obj, pin_like(c, "Object"))
    return c


def vel_max(ge, ref, dx, dy, valor):
    """Set MaxWalkSpeed del propio movimiento."""
    s = ext_set(ge, ref, dx, dy, "MaxWalkSpeed", "CharacterMovementComponent", getv(ge, "CharacterMovement", ref, dx - 100, dy + 200))
    conecta_pin(pin_like(s, "MaxWalkSpeed"), valor)
    return s


def ext_set(ge, ref, dx, dy, var, clase, obj):
    n = spawn_find(ge, ref, dx, dy, clase, "Establecer" + var, last="Establecer" + var)
    if n is not None and obj is not None:
        link(obj, pin(n, "self", IN_))
    return n


def conecta_pin(p, v):
    if p is None:
        return
    if es_pin(v):
        link(v, p)
    else:
        setv(p, str(v))


def sonido_en(ge, ref, dx, dy, sonido, loc, vol=1.0, tono=1.0):
    n = call(ge, GS + "PlaySoundAtLocation", ref, dx, dy)
    setv(pin(n, "Sound", IN_), AUD + sonido + "." + sonido)
    link(loc, pin(n, "Location", IN_))
    conecta(n, "VolumeMultiplier", vol); conecta(n, "PitchMultiplier", tono)
    return n


def sonido_2d(ge, ref, dx, dy, sonido, vol=1.0):
    n = call(ge, GS + "PlaySound2D", ref, dx, dy)
    setv(pin(n, "Sound", IN_), AUD + sonido + "." + sonido)
    conecta(n, "VolumeMultiplier", vol)
    return n


def rama(ge, ref, dx, dy, cond, prev=None):
    b = branch(ge, ref, dx, dy)
    link(cond, pin(b, "Condition", IN_))
    if prev is not None:
        for p_ in (prev if isinstance(prev, list) else [prev]):
            link(p_, exec_in(b))
    return b


def T(b):
    return then(b, "then")


def F(b):
    return then(b, "else")


def mover_a(ge, ref, dx, dy, destino):
    X = Expr(ge, ref, dx, dy + 250)
    n = call(ge, AI + "SimpleMoveToLocation", ref, dx, dy)
    link(X.r(PAWN + "GetController"), pin(n, "Controller", IN_))
    link(destino, pin(n, "Goal", IN_))
    return n


def los(ge, ref, dx, dy, desde, hasta, prev=None):
    """Traza de visibilidad; devuelve (nodo, pin 'despejado'). Despejado = no choca o choca junto al destino."""
    tr = call(ge, KS + "LineTraceSingle", ref, dx, dy)
    link(desde, pin(tr, "Start", IN_)); link(hasta, pin(tr, "End", IN_))
    setv(pin(tr, "TraceChannel", IN_), "TraceTypeQuery1"); setv(pin(tr, "bIgnoreSelf", IN_), "true")
    if prev is not None:
        for p_ in (prev if isinstance(prev, list) else [prev]):
            link(p_, exec_in(tr))
    X = Expr(ge, ref, dx, dy + 350)
    bh = X.f(GS + "BreakHitResult", Hit=pin(tr, "OutHit", OUT_))
    libre = X.or_(X.not_(ret(tr)), X.lt(X.dist(pin(bh, "ImpactPoint", OUT_), hasta), 80.0))
    return tr, libre


def vadd(X, a, b):
    return X.r("Add_VectorVector", A=a, B=b)


def sel_v(X, a, b, pick_a):
    return X.r("SelectVector", A=a, B=b, bPickA=pick_a)


def sel_i(X, a, b, pick_a):
    return X.r("SelectInt", A=a, B=b, bPickA=pick_a)


def eqi(X, a, b):
    return X.eqi(a, b)


def neqi(X, a, b):
    return X.not_(X.eqi(a, b))


def dist2d(X, a, b):
    return X.r("Vector_Distance2D", v1=a, v2=b)


def bloque_jugadores(ge, bp_c, ev):
    """LeerJugadores: llena V/E/P/A/Vel de los jugadores 0 y 1 (GetPlayerCharacter, sin avisos de indice)."""
    prev = [then(ev)]
    for i in (0, 1):
        x = 250 + i * 2200
        X = Expr(ge, ev, x, 450)
        pc = X.r(GS + "GetPlayerCharacter", PlayerIndex=i)
        c = cast_n(ge, ev, x, 0, "BP_FirstPersonCharacter", pc)
        for p_ in prev:
            link(p_, exec_in(c))
        o = out_obj(c)
        Y = Expr(ge, ev, x + 300, 700)
        esc = leer_obj(ge, ev, x + 300, 300, "BPFirstPersonCharacter", "Escondido", o)
        ns = [setvar(ge, "V%d" % i, ev, x + 300, 0, value="true"),
              setvar(ge, "E%d" % i, ev, x + 550, 0, src=esc),
              setvar(ge, "P%d" % i, ev, x + 800, 0, src=Y.r(ACT + "K2_GetActorLocation", self=o)),
              setvar(ge, "A%d" % i, ev, x + 1050, 0, src=Y.r("GetForwardVector", InRot=Y.r(PAWN + "GetBaseAimRotation", self=o))),
              setvar(ge, "Vel%d" % i, ev, x + 1300, 0, src=Y.r(ACT + "GetVelocity", self=o))]
        seq(then(c), ns)
        f1 = setvar(ge, "V%d" % i, ev, x + 300, 250, value="false")
        f2 = setvar(ge, "E%d" % i, ev, x + 550, 250, value="true")
        seq(pin(c, "CastFailed", OUT_), [f1, f2])
        prev = [then(ns[-1]), then(f2)]


def pos_jug(X, idx_es_0):
    return sel_v(X, X.var("P0"), X.var("P1"), idx_es_0)


def valido_y_visible(X, i):
    return X.and_(X.var("V%d" % i), X.not_(X.var("E%d" % i)))


# =============================================================================== recursos: atenuacion y temblor
def recursos():
    for nombre, cerca, lejos in (("ATT_Criatura", 300.0, 3500.0), ("ATT_Pasos", 150.0, 1800.0)):
        ruta = CRI + nombre
        a = unreal.load_asset(ruta) if EAL.does_asset_exist(ruta) else at.create_asset(nombre, CRI[:-1], unreal.SoundAttenuation, unreal.SoundAttenuationFactory())
        s = a.get_editor_property("attenuation")
        s.set_editor_property("attenuation_shape_extents", unreal.Vector(cerca, 0, 0))
        s.set_editor_property("falloff_distance", lejos)
        a.set_editor_property("attenuation", s)
        save(a)
    for snd, att in (("A_Susurro", "ATT_Criatura"), ("A_Rugido", "ATT_Criatura"), ("A_PisadaPesada", "ATT_Criatura"),
                     ("A_PasoPiedra", "ATT_Criatura"), ("A_PasoMadera1", "ATT_Pasos"), ("A_PasoMadera2", "ATT_Pasos"),
                     ("A_PasoMadera3", "ATT_Pasos")):
        w = unreal.load_asset(AUD + snd)
        if w is None:
            err("falta sonido " + snd); continue
        w.set_editor_property("attenuation_settings", unreal.load_asset(CRI + att))
        save(w)
    # temblor de camara del retumbe
    tb = nuevo(TE_P, unreal.LegacyCameraShake)
    if tb is not None:
        compile_bp(tb)
        cdo = unreal.get_default_object(tb.generated_class())
        try:
            cdo.set_editor_property("oscillation_duration", 3.2)
            cdo.set_editor_property("oscillation_blend_in_time", 0.8)
            cdo.set_editor_property("oscillation_blend_out_time", 0.6)
            ro = cdo.get_editor_property("rot_oscillation")
            for eje, amp, fr in (("pitch", 0.9, 11.0), ("roll", 0.6, 9.0)):
                o = ro.get_editor_property(eje)
                o.set_editor_property("amplitude", amp); o.set_editor_property("frequency", fr)
                ro.set_editor_property(eje, o)
            cdo.set_editor_property("rot_oscillation", ro)
            lo = cdo.get_editor_property("loc_oscillation")
            o = lo.get_editor_property("z"); o.set_editor_property("amplitude", 2.5); o.set_editor_property("frequency", 16.0)
            lo.set_editor_property("z", o); cdo.set_editor_property("loc_oscillation", lo)
        except Exception as e:
            err("temblor: %s" % e)
        compile_bp(tb); save(tb)


# =============================================================================== crear assets (vars + eventos)
def config_criatura(bp, malla, escala, z, mitad, radio, abp=None, anim=None):
    compile_bp(bp)
    cdo = unreal.get_default_object(bp.generated_class())
    m = cdo.get_components_by_class(unreal.SkeletalMeshComponent)[0]
    m.set_editor_property("skeletal_mesh_asset", unreal.load_asset(malla))
    if abp:
        m.set_editor_property("animation_mode", unreal.AnimationMode.ANIMATION_BLUEPRINT)
        m.set_editor_property("anim_class", unreal.load_asset(abp).generated_class())
    else:
        m.set_editor_property("animation_mode", unreal.AnimationMode.ANIMATION_SINGLE_NODE)
        ad = m.get_editor_property("animation_data")
        ad.set_editor_property("anim_to_play", unreal.load_asset(anim))
        ad.set_editor_property("saved_looping", True)
        ad.set_editor_property("saved_playing", True)
        m.set_editor_property("animation_data", ad)
    m.set_editor_property("relative_location", unreal.Vector(0, 0, -z))
    m.set_editor_property("relative_rotation", unreal.Rotator(0, -90, 0))
    m.set_editor_property("relative_scale3d", unreal.Vector(escala, escala, escala))
    c = cdo.get_components_by_class(unreal.CapsuleComponent)[0]
    c.set_editor_property("capsule_half_height", mitad)
    c.set_editor_property("capsule_radius", radio)
    mv = cdo.get_components_by_class(unreal.CharacterMovementComponent)[0]
    mv.set_editor_property("orient_rotation_to_movement", True)
    try:
        nm = mv.get_editor_property("nav_movement_properties")
        nm.set_editor_property("use_acceleration_for_paths", True)
        mv.set_editor_property("nav_movement_properties", nm)
    except Exception as e:
        err("nav_movement_properties: %s" % e)
    cdo.set_editor_property("use_controller_rotation_yaw", False)
    cdo.set_editor_property("auto_possess_ai", unreal.AutoPossessAI.PLACED_IN_WORLD_OR_SPAWNED)
    for k, v in (("OcultaAlInicio", False), ("Velocidad", VEL_BASE)):
        try:
            cdo.set_editor_property(k, v)
        except Exception as e:
            err("CDO %s: %s" % (k, e))


def crear_assets():
    padre = unreal.load_class(None, CR_C)
    di = nuevo(DI_P, unreal.Actor)
    kh = nuevo(KH_P, padre)
    ju = nuevo(JU_P, padre)
    # variables
    vars_(di, [("Dif", "int"), ("Fase", "int"), ("FaseVista", "int"), ("LlaveVista", "bool"), ("Intentos", "int"),
               ("Centro", "vec"), ("Dir", "vec"), ("DMin", "real"), ("DMax", "real"), ("Cono", "real"), ("Adelante", "real"),
               ("Punto", "vec"), ("PuntoOk", "bool"), ("Hallado", "bool"), ("Elegido", "int")] + JUG_VARS)
    vars_(kh, [("Estado", "int"), ("EstadoVisto", "int"), ("Obj", "int"), ("TVisto", "real"), ("TSinVer", "real"),
               ("TVivo", "real"), ("Visto", "bool"), ("Cerca0", "bool"), ("Cerca1", "bool")] + JUG_VARS)
    vars_(ju, [("Estado", "int"), ("EstadoVisto", "int"), ("Obj", "int"), ("Ultimo", "vec"), ("TSinVer", "real"),
               ("TBusca", "real"), ("TLejos", "real"), ("Dif", "int"), ("Vis0", "bool"), ("Vis1", "bool"),
               ("DistPaso", "real"), ("PrevLoc", "vec")] + JUG_VARS)
    compile_bp(kh); compile_bp(ju)
    vars_(di, [("Kh", "obj:" + KH_C), ("Ju", "obj:" + JU_C)])
    replicar(di, "Fase"); replicar(kh, "Estado"); replicar(ju, "Estado")
    for b in (kh, ju):
        replicar(b, "Obj")
    set_cdo(di, {"replicates": True, "always_relevant": True})
    # eventos (se crean antes de los grafos para poder llamarse entre Blueprints)
    ev = {}
    for bp, nombres in ((di, ["LeerJugadores", "ProgramarKharisiri", "IntentarKharisiri", "BuscarPunto", "Vigilar",
                              "LanzarJukumari", "ReubicarJukumari"]),
                        (kh, ["LeerJugadores", "Pensar", "Desaparecer"]),
                        (ju, ["LeerJugadores", "Pensar"])):
        ge = graph(bp, "EventGraph")
        reset_spawners()
        bpl = evento(bp, ge, "ReceiveBeginPlay", 0)
        tick = evento(bp, ge, "ReceiveTick", 1200)
        sin_padre(ge)
        d = eventos(ge, bp, nombres, bpl, 3000, 1600)
        d["BeginPlay"] = bpl; d["Tick"] = tick
        ev[bp.get_name()] = d
    # mallas
    sk_k = CHARS + "Kharisiri/Kharisiri/SkeletalMeshes/Kharisiri"
    abp_k = CHARS + "Kharisiri/Animaciones/ABP_Unarmed_Kharisiri"
    config_criatura(kh, sk_k, 2.0, 100.0, 100.0, 34.0, abp=abp_k)
    sk_j = CHARS + "Jukumari/Jukumari/SkeletalMeshes/Jukumari"
    an_j = CHARS + "Jukumari/Jukumari/SkeletalMeshes/Jukumari_Anim"
    config_criatura(ju, sk_j, 2.0, 70.0, 70.0, 55.0, anim=an_j)
    for b in (kh, ju, di):      # el director al final: sus variables Kh/Ju apuntan a las clases recien compiladas
        compile_bp(b)
    return di, kh, ju, ev


# =============================================================================== director
def grafo_director(di, E):
    ge = graph(di, "EventGraph")
    reset_spawners()
    C = DI_C + ":"
    bloque_jugadores(ge, DI_C, E["LeerJugadores"])

    # BeginPlay (servidor): dificultad, vigilar la llave, primer Kharisiri
    b = E["BeginPlay"]
    ab = auth_branch(ge, b, 250, 0); link(then(b), exec_in(ab))
    dl = call(ge, KS + "Delay", b, 450, 0); setv(pin(dl, "Duration", IN_), "2.0"); link(T(ab), exec_in(dl))
    ld, outs = leer_dificultad(ge, b, 700, 0)
    link(then(dl), exec_in(ld))
    t = timer(ge, "Vigilar", b, 1700, 0, 0.5, True)
    pk = call(ge, C + "ProgramarKharisiri", b, 2000, 0)
    seq(outs, [t, pk])

    # ProgramarKharisiri: espera segun dificultad
    e = E["ProgramarKharisiri"]
    X = Expr(ge, e, 300, 300)
    s0 = setvar(ge, "Intentos", e, 250, 0, value="0")
    espera = X.r("RandomFloatInRange", Min=X.por_dif(X.var("Dif"), 90.0, 50.0, 30.0), Max=X.por_dif(X.var("Dif"), 120.0, 80.0, 50.0))
    t = timer(ge, "IntentarKharisiri", e, 500, 0)
    link(espera, pin(t, "Time", IN_))
    seq(then(e), [s0, t])

    # IntentarKharisiri: elegir objetivo no escondido y un punto delante, fuera de su vista
    e = E["IntentarKharisiri"]
    X = Expr(ge, e, 250, 400)
    b0 = rama(ge, e, 250, 0, X.and_(eqi(X, X.var("Fase"), 0), X.not_(X.valid(X.var("Kh")))), then(e))
    lj = call(ge, C + "LeerJugadores", e, 500, 0); link(T(b0), exec_in(lj))
    Y = Expr(ge, e, 700, 400)
    ok0, ok1 = valido_y_visible(Y, 0), valido_y_visible(Y, 1)
    b1 = rama(ge, e, 750, 0, Y.or_(ok0, ok1), then(lj))
    rnd = Y.r("RandomBool")
    eleg = sel_i(Y, sel_i(Y, 0, 1, rnd), sel_i(Y, 0, 1, ok0), Y.and_(ok0, ok1))
    s_el = setvar(ge, "Elegido", e, 1000, 0, src=eleg); link(T(b1), exec_in(s_el))
    Z = Expr(ge, e, 1200, 500)
    es0 = eqi(Z, Z.var("Elegido"), 0)
    vel = sel_v(Z, Z.var("Vel0"), Z.var("Vel1"), es0)
    aim = sel_v(Z, Z.var("A0"), Z.var("A1"), es0)
    dirv = Z.r("Vector_Normal2D", A=sel_v(Z, vel, aim, Z.gt(Z.vsize(vel), 60.0)))
    ns = [setvar(ge, "Centro", e, 1250, 0, src=sel_v(Z, Z.var("P0"), Z.var("P1"), es0)),
          setvar(ge, "Dir", e, 1500, 0, src=dirv),
          setvar(ge, "DMin", e, 1750, 0, value="1200.0"), setvar(ge, "DMax", e, 2000, 0, value="2500.0"),
          # tras 20 intentos (~5 s) acepta cualquier lado: en salas pequenas "delante" puede no tener sitio
          setvar(ge, "Cono", e, 2250, 0, value="0.5"),
          setvar(ge, "Adelante", e, 2500, 0, src=Z.sel(-2.0, 0.25, Z.r("Greater_IntInt", A=Z.var("Intentos"), B=20))),
          call(ge, C + "BuscarPunto", e, 2750, 0)]
    seq(then(s_el), ns)
    W = Expr(ge, e, 3000, 500)
    b2 = rama(ge, e, 3000, 0, W.var("PuntoOk"), then(ns[-1]))
    # exito: aparece mirando al jugador
    sa = spawn_find(ge, e, 3300, 0, "Juego|Generaractordesdeclase")
    setv(pin(sa, "Class", IN_), KH_C)
    try:
        setv(pin_like(sa, "CollisionHandlingOverride"), "AdjustIfPossibleButAlwaysSpawn")
    except Exception:
        pass
    loc = vadd(W, W.var("Punto"), "0,0,105")
    yaw = pin(W.f("BreakRotator", InRot=W.r("FindLookAtRotation", Start=W.var("Punto"), Target=W.var("Centro"))), "Yaw", OUT_)
    link(W.r("MakeTransform", Location=loc, Rotation=W.r("MakeRotator", Roll=0.0, Pitch=0.0, Yaw=yaw), Scale="1,1,1"), pin(sa, "SpawnTransform", IN_))
    link(T(b2), exec_in(sa))
    ck = cast_n(ge, e, 3650, 0, "BP_Kharisiri", ret(sa)); link(then(sa), exec_in(ck))
    k = out_obj(ck)
    seq(then(ck), [setvar(ge, "Kh", e, 3950, 0, src=k),
                   poner_obj(ge, e, 4200, 0, "BPKharisiri", "Obj", k, W.var("Elegido")),
                   poner_obj(ge, e, 4450, 0, "BPKharisiri", "Estado", k, 1)])
    # fallo: reintentar enseguida (hasta ~10 s) y luego esperar 10 s
    si = setvar(ge, "Intentos", e, 3300, 400, src=W.r("Add_IntInt", A=W.var("Intentos"), B=1)); link(F(b2), exec_in(si))
    b3 = rama(ge, e, 3550, 400, W.r("Less_IntInt", A=W.var("Intentos"), B=40), then(si))
    t1 = timer(ge, "IntentarKharisiri", e, 3800, 400, 0.25); link(T(b3), exec_in(t1))
    s00 = setvar(ge, "Intentos", e, 3800, 650, value="0"); link(F(b3), exec_in(s00))
    t2 = timer(ge, "IntentarKharisiri", e, 4050, 650, 10.0); link(then(s00), exec_in(t2))
    # sin jugadores disponibles (escondidos): reintentar en 2 s
    t3 = timer(ge, "IntentarKharisiri", e, 1000, 300, 2.0); link(F(b1), exec_in(t3))

    # BuscarPunto: punto alcanzable alrededor de Centro que cumpla distancia, piso, direccion y que nadie lo vea
    e = E["BuscarPunto"]
    X = Expr(ge, e, 250, 400)
    # el nodo es puro: se lee UNA vez (si no hay punto, centinela muy abajo)
    rp = X.f(NAV + "K2_GetRandomReachablePointInRadius", Origin=X.var("Centro"), Radius=X.var("DMax"))
    s_pt = setvar(ge, "Punto", e, 250, 0, src=sel_v(X, pin(rp, "RandomLocation", OUT_), "0,0,-1000000", ret(rp)))
    link(then(e), exec_in(s_pt))
    pt = getv(ge, "Punto", e, 400, 250)
    alto = vadd(X, pt, "0,0,60")
    prev = then(s_pt)
    vistos = []
    for i in (0, 1):
        Y = Expr(ge, e, 600 + i * 700, 700)
        ojo = vadd(Y, Y.var("P%d" % i), "0,0,40")
        tr, libre = los(ge, e, 600 + i * 700, 0, ojo, alto, prev)
        prev = then(tr)
        dirp = Y.r("Normal", A=Y.r("Subtract_VectorVector", A=alto, B=ojo))
        mira = Y.gt(Y.r("Dot_VectorVector", A=dirp, B=Y.var("A%d" % i)), Y.var("Cono"))
        vistos.append(Y.and_(Y.var("V%d" % i), Y.and_(libre, mira)))
    Z = Expr(ge, e, 2000, 500)
    bz = Z.f("BreakVector", InVec=pt)
    hay = Z.gt(pin(bz, "Z", OUT_), -900000.0)
    d2 = dist2d(Z, pt, Z.var("Centro"))
    dz = Z.r("Abs", A=Z.sub(pin(bz, "Z", OUT_), Z.sub(pin(Z.f("BreakVector", InVec=Z.var("Centro")), "Z", OUT_), 90.0)))
    hacia = Z.r("Dot_VectorVector", A=Z.r("Vector_Normal2D", A=Z.r("Subtract_VectorVector", A=pt, B=Z.var("Centro"))), B=Z.var("Dir"))
    base_ok = Z.and_(hay, Z.and_(Z.ge_(d2, Z.var("DMin")), Z.and_(Z.le(d2, Z.var("DMax")), Z.lt(dz, 200.0))))
    ok = Z.and_(base_ok, Z.and_(Z.ge_(hacia, Z.var("Adelante")), Z.not_(Z.or_(vistos[0], vistos[1]))))
    seq(prev, [setvar(ge, "PuntoOk", e, 2250, 0, src=ok),
               setvar(ge, "Hallado", e, 2500, 0, src=Z.and_(hay, Z.ge_(d2, 1000.0)))])

    # Vigilar (0.5 s): al tomar la llave empieza el retumbe; el Kharisiri se va
    e = E["Vigilar"]
    gl = call(ge, GS + "GetActorOfClass", e, 250, 0); setv(pin(gl, "ActorClass", IN_), LLAVE_C); link(then(e), exec_in(gl))
    X = Expr(ge, e, 250, 400)
    hay = X.valid(ret(gl))
    s1 = setvar(ge, "LlaveVista", e, 500, 0, src=X.or_(X.var("LlaveVista"), hay)); link(then(gl), exec_in(s1))
    Y = Expr(ge, e, 750, 400)
    b1 = rama(ge, e, 750, 0, Y.and_(Y.var("LlaveVista"), Y.and_(Y.not_(Y.valid(ret(gl))), eqi(Y, Y.var("Fase"), 0))), then(s1))
    s2 = setvar(ge, "Fase", e, 1000, 0, value="1"); link(T(b1), exec_in(s2))
    b2 = rama(ge, e, 1250, 0, Y.valid(Y.var("Kh")), then(s2))
    dk = call(ge, KH_C + ":Desaparecer", e, 1500, 0); link(getv(ge, "Kh", e, 1400, 250), pin(dk, "self", IN_)); link(T(b2), exec_in(dk))
    t = timer(ge, "LanzarJukumari", e, 1750, 0, 3.0); link(then(dk), exec_in(t)); link(F(b2), exec_in(t))

    # LanzarJukumari: lejos (25-40 m) del jugador 0 (o 1) y sin que nadie lo vea; si ya existe, se teletransporta
    e = E["LanzarJukumari"]
    lj = call(ge, C + "LeerJugadores", e, 250, 0); link(then(e), exec_in(lj))
    X = Expr(ge, e, 400, 500)
    es0 = valido_y_visible(X, 0)
    ns = [setvar(ge, "Centro", e, 500, 0, src=sel_v(X, X.var("P0"), X.var("P1"), X.or_(es0, X.not_(X.var("V1"))))),
          setvar(ge, "Dir", e, 750, 0, value="1,0,0"),
          setvar(ge, "DMin", e, 1000, 0, value="2500.0"), setvar(ge, "DMax", e, 1250, 0, value="4000.0"),
          setvar(ge, "Cono", e, 1500, 0, value="-2.0"), setvar(ge, "Adelante", e, 1750, 0, value="-2.0"),
          call(ge, C + "BuscarPunto", e, 2000, 0)]
    seq(then(lj), ns)
    W = Expr(ge, e, 2250, 500)
    listo = W.or_(W.var("PuntoOk"), W.and_(W.var("Hallado"), W.r("Greater_IntInt", A=W.var("Intentos"), B=8)))
    b1 = rama(ge, e, 2250, 0, listo, then(ns[-1]))
    b2 = rama(ge, e, 2500, 0, W.valid(W.var("Ju")), T(b1))
    lugar = vadd(W, W.var("Punto"), "0,0,75")
    cju = cast_n(ge, e, 2750, -450, "BP_Jukumari", getv(ge, "Ju", e, 2650, -300)); link(T(b2), exec_in(cju))
    tp = call(ge, ACT + "K2_TeleportTo", e, 3000, -250)
    link(out_obj(cju), pin(tp, "self", IN_)); link(lugar, pin(tp, "DestLocation", IN_))
    link(then(cju), exec_in(tp))
    sa = spawn_find(ge, e, 2750, 0, "Juego|Generaractordesdeclase")
    setv(pin(sa, "Class", IN_), JU_C)
    try:
        setv(pin_like(sa, "CollisionHandlingOverride"), "AdjustIfPossibleButAlwaysSpawn")
    except Exception:
        pass
    link(W.r("MakeTransform", Location=lugar, Scale="1,1,1"), pin(sa, "SpawnTransform", IN_))
    link(F(b2), exec_in(sa))
    cj = cast_n(ge, e, 3050, 0, "BP_Jukumari", ret(sa)); link(then(sa), exec_in(cj))
    sj = setvar(ge, "Ju", e, 3300, 0, src=out_obj(cj)); link(then(cj), exec_in(sj))
    fin = [setvar(ge, "Fase", e, 3550, 0, value="2"), setvar(ge, "Intentos", e, 3800, 0, value="0")]
    seq([then(sj), then(tp)], fin)
    si = setvar(ge, "Intentos", e, 2500, 400, src=W.r("Add_IntInt", A=W.var("Intentos"), B=1)); link(F(b1), exec_in(si))
    t1 = timer(ge, "LanzarJukumari", e, 2750, 400, 0.25); link(then(si), exec_in(t1))

    # ReubicarJukumari: los jugadores se alejaron (ascensor, vuelta a la U): retumbe y reaparece cerca
    e = E["ReubicarJukumari"]
    X = Expr(ge, e, 250, 300)
    b1 = rama(ge, e, 250, 0, eqi(X, X.var("Fase"), 2), then(e))
    s1 = setvar(ge, "Fase", e, 500, 0, value="1"); link(T(b1), exec_in(s1))
    t = timer(ge, "LanzarJukumari", e, 750, 0, 3.0); link(then(s1), exec_in(t))

    # Tick (todas las maquinas): al cambiar Fase a 1 -> retumbe y temblor en los jugadores locales
    e = E["Tick"]
    X = Expr(ge, e, 250, 400)
    b1 = rama(ge, e, 250, 0, neqi(X, X.var("Fase"), X.var("FaseVista")), then(e))
    s1 = setvar(ge, "FaseVista", e, 500, 0, src=X.var("Fase")); link(T(b1), exec_in(s1))
    b2 = rama(ge, e, 750, 0, eqi(X, X.var("Fase"), 1), then(s1))
    snd = sonido_2d(ge, e, 1000, 0, "A_Retumbe", 1.0); link(T(b2), exec_in(snd))
    prev = [then(snd)]
    for i in (0, 1):
        Y = Expr(ge, e, 1250 + i * 600, 400)
        pc = Y.r(GS + "GetPlayerController", PlayerIndex=i)
        bv = rama(ge, e, 1250 + i * 600, 0, Y.valid(pc), prev)
        sh = call(ge, "/Script/Engine.PlayerController:ClientStartCameraShake", e, 1500 + i * 600, 0)
        link(pc, pin(sh, "self", IN_)); setv(pin(sh, "Shake", IN_), TE_C)
        link(T(bv), exec_in(sh))
        prev = [then(sh), F(bv)]
    compile_bp(di)


# =============================================================================== Kharisiri
def grafo_kharisiri(kh, E):
    ge = graph(kh, "EventGraph")
    reset_spawners()
    C = KH_C + ":"
    bloque_jugadores(ge, KH_C, E["LeerJugadores"])

    b = E["BeginPlay"]
    ab = auth_branch(ge, b, 250, 0); link(then(b), exec_in(ab))
    sv = vel_max(ge, b, 500, 0, 0.0); link(T(ab), exec_in(sv))
    t = timer(ge, "Pensar", b, 750, 0, TICK_K, True); link(then(sv), exec_in(t))

    # Tick: susurro al aparecer, chillido al lanzarse
    e = E["Tick"]
    X = Expr(ge, e, 250, 400)
    b1 = rama(ge, e, 250, 0, neqi(X, X.var("Estado"), X.var("EstadoVisto")), then(e))
    s1 = setvar(ge, "EstadoVisto", e, 500, 0, src=X.var("Estado")); link(T(b1), exec_in(s1))
    aqui = X.r(ACT + "K2_GetActorLocation")
    b2 = rama(ge, e, 750, 0, eqi(X, X.var("Estado"), 1), then(s1))
    link(T(b2), exec_in(sonido_en(ge, e, 1000, -200, "A_Susurro", aqui, 1.0, 1.0)))
    b3 = rama(ge, e, 1000, 150, eqi(X, X.var("Estado"), 2), F(b2))
    link(T(b3), exec_in(sonido_en(ge, e, 1250, 150, "A_Rugido", aqui, 0.8, 1.6)))

    # Pensar (servidor)
    e = E["Pensar"]
    X = Expr(ge, e, 200, 500)
    b0 = rama(ge, e, 200, 0, X.and_(neqi(X, X.var("Estado"), 0), X.not_(X.var("Atrapado"))), then(e))
    lj = call(ge, C + "LeerJugadores", e, 450, 0); link(T(b0), exec_in(lj))
    Y = Expr(ge, e, 700, 600)
    es0 = eqi(Y, Y.var("Obj"), 0)
    tp = pos_jug(Y, es0)
    t_ok = Y.or_(Y.and_(es0, valido_y_visible(Y, 0)), Y.and_(Y.not_(es0), valido_y_visible(Y, 1)))
    yo = Y.r(ACT + "K2_GetActorLocation")
    dist = Y.dist(yo, tp)
    tr, libre = los(ge, e, 700, 0, vadd(Y, yo, "0,0,70"), vadd(Y, tp, OJOS), then(lj))
    Z = Expr(ge, e, 1000, 900)
    visto = Z.and_(t_ok, Z.and_(Z.lt(dist, K_VISTA), libre))
    cerca = [Z.and_(valido_y_visible(Z, i), Z.lt(Z.dist(yo, Z.var("P%d" % i)), K_CERCA)) for i in (0, 1)]
    ns = [setvar(ge, "Visto", e, 1000, 0, src=visto),
          setvar(ge, "Cerca0", e, 1250, 0, src=cerca[0]), setvar(ge, "Cerca1", e, 1500, 0, src=cerca[1]),
          setvar(ge, "TVivo", e, 1750, 0, src=Z.add(Z.var("TVivo"), TICK_K)),
          setvar(ge, "TVisto", e, 2000, 0, src=Z.sel(Z.add(Z.var("TVisto"), TICK_K), 0.0, Z.var("Visto"))),
          setvar(ge, "TSinVer", e, 2250, 0, src=Z.sel(0.0, Z.add(Z.var("TSinVer"), TICK_K), Z.var("Visto")))]
    seq(then(tr), ns)
    W = Expr(ge, e, 2500, 600)
    b1 = rama(ge, e, 2500, 0, eqi(W, W.var("Estado"), 1), then(ns[-1]))
    # observar: girado hacia el objetivo
    yaw = pin(W.f("BreakRotator", InRot=W.r("FindLookAtRotation", Start=yo, Target=tp)), "Yaw", OUT_)
    rot = call(ge, ACT + "K2_SetActorRotation", e, 2750, -300)
    link(W.r("MakeRotator", Roll=0.0, Pitch=0.0, Yaw=yaw), pin(rot, "NewRotation", IN_)); link(T(b1), exec_in(rot))
    ataca = W.or_(W.or_(W.var("Cerca0"), W.var("Cerca1")), W.gt(W.var("TVisto"), K_SEG_VISTO))
    b2 = rama(ge, e, 3000, -300, ataca, then(rot))
    nuevo_obj = sel_i(W, 0, sel_i(W, 1, W.var("Obj"), W.var("Cerca1")), W.var("Cerca0"))
    ns2 = [setvar(ge, "Obj", e, 3250, -300, src=nuevo_obj), setvar(ge, "Estado", e, 3500, -300, value="2"),
           setvar(ge, "TVivo", e, 3750, -300, value="0.0"), vel_max(ge, e, 4000, -300, K_VEL_ATAQUE)]
    seq(T(b2), ns2)
    se_va = W.or_(W.gt(W.var("TSinVer"), K_SEG_SIN_VER), W.gt(W.var("TVivo"), K_SEG_VIVO))
    b3 = rama(ge, e, 3250, 0, se_va, F(b2))
    link(T(b3), exec_in(call(ge, C + "Desaparecer", e, 3500, 0)))
    # atacar
    abandona = W.or_(W.not_(t_ok), W.gt(W.var("TVivo"), 12.0))
    b4 = rama(ge, e, 2750, 400, abandona, F(b1))
    link(T(b4), exec_in(call(ge, C + "Desaparecer", e, 3000, 300)))
    mv = mover_a(ge, e, 3000, 550, tp); link(F(b4), exec_in(mv))
    b5 = rama(ge, e, 3300, 550, W.lt(dist, ATRAPA), then(mv))
    sat = setvar(ge, "Atrapado", e, 3550, 550, value="true"); link(T(b5), exec_in(sat))
    ct = call(ge, KS + "K2_ClearTimer", e, 3800, 550); setv(pin(ct, "FunctionName", IN_), "Pensar")
    link(self_pin(ge, e, 3700, 750), pin(ct, "Object", IN_)); link(then(sat), exec_in(ct))

    # Desaparecer: avisa al director (programa el siguiente) y se destruye
    e = E["Desaparecer"]
    s0 = setvar(ge, "Estado", e, 250, 0, value="0"); link(then(e), exec_in(s0))
    gd = call(ge, GS + "GetActorOfClass", e, 500, 0); setv(pin(gd, "ActorClass", IN_), DI_C); link(then(s0), exec_in(gd))
    cd = cast_n(ge, e, 750, 0, "BP_DirectorCriaturas", ret(gd)); link(then(gd), exec_in(cd))
    pk = call(ge, DI_C + ":ProgramarKharisiri", e, 1050, 0); link(out_obj(cd), pin(pk, "self", IN_)); link(then(cd), exec_in(pk))
    de = call(ge, ACT + "K2_DestroyActor", e, 1350, 0)
    link(then(pk), exec_in(de)); link(pin(cd, "CastFailed", OUT_), exec_in(de))
    compile_bp(kh)


# =============================================================================== Jukumari
def grafo_jukumari(ju, E):
    ge = graph(ju, "EventGraph")
    reset_spawners()
    C = JU_C + ":"
    bloque_jugadores(ge, JU_C, E["LeerJugadores"])

    def vel(X, factor):
        return X.mul(X.por_dif(X.var("Dif"), 0.8, 1.0, 1.15), VEL_BASE * factor)

    b = E["BeginPlay"]
    X = Expr(ge, b, 250, 400)
    sp = setvar(ge, "PrevLoc", b, 250, 0, src=X.r(ACT + "K2_GetActorLocation")); link(then(b), exec_in(sp))
    ab = auth_branch(ge, b, 500, 0); link(then(sp), exec_in(ab))
    ld, outs = leer_dificultad(ge, b, 750, 0)
    link(T(ab), exec_in(ld))
    Y = Expr(ge, b, 1700, 400)
    lj = call(ge, C + "LeerJugadores", b, 1700, 0)
    ns = [lj, setvar(ge, "Ultimo", b, 1950, 0, src=sel_v(Y, Y.var("P0"), Y.var("P1"), Y.var("V0"))),
          setvar(ge, "Estado", b, 2200, 0, value="2"), vel_max(ge, b, 2450, 0, vel(Y, 0.9)),
          timer(ge, "Pensar", b, 2700, 0, TICK_J, True)]
    seq(outs, ns)

    # Tick: pisadas pesadas, ritmo de la animacion, rugido al empezar a perseguir
    e = E["Tick"]
    X = Expr(ge, e, 250, 450)
    aqui = X.r(ACT + "K2_GetActorLocation")
    s1 = setvar(ge, "DistPaso", e, 250, 0, src=X.add(X.var("DistPaso"), dist2d(X, aqui, X.var("PrevLoc")))); link(then(e), exec_in(s1))
    s2 = setvar(ge, "PrevLoc", e, 500, 0, src=aqui); link(then(s1), exec_in(s2))
    rate = call(ge, "/Script/Engine.SkeletalMeshComponent:SetPlayRate", e, 750, 0)
    link(getv(ge, "Mesh", e, 650, 200), pin(rate, "self", IN_))
    link(X.clamp(X.r(KM + "Divide_DoubleDouble", A=X.vsize(X.r(ACT + "GetVelocity")), B=420.0), 0.25, 1.9), pin(rate, "Rate", IN_))
    link(then(s2), exec_in(rate))
    b1 = rama(ge, e, 1000, 0, X.gt(X.var("DistPaso"), 170.0), then(rate))
    s3 = setvar(ge, "DistPaso", e, 1250, 0, value="0.0"); link(T(b1), exec_in(s3))
    pie = vadd(X, aqui, "0,0,-65")
    p1 = sonido_en(ge, e, 1500, 0, "A_PisadaPesada", pie, 1.0, 1.0); link(then(s3), exec_in(p1))
    p2 = sonido_en(ge, e, 1750, 0, "A_PasoPiedra", pie, 1.3, 0.5); link(then(p1), exec_in(p2))
    b2 = rama(ge, e, 2000, 0, neqi(X, X.var("Estado"), X.var("EstadoVisto")), [then(p2), F(b1)])
    s4 = setvar(ge, "EstadoVisto", e, 2250, 0, src=X.var("Estado")); link(T(b2), exec_in(s4))
    b3 = rama(ge, e, 2500, 0, eqi(X, X.var("Estado"), 1), then(s4))
    link(T(b3), exec_in(sonido_en(ge, e, 2750, 0, "A_Rugido", aqui, 1.2, 1.0)))

    # Pensar (servidor)
    e = E["Pensar"]
    gs = call(ge, GS + "GetActorOfClass", e, 200, 0); setv(pin(gs, "ActorClass", IN_), SF_C); link(then(e), exec_in(gs))
    cs = cast_n(ge, e, 450, 0, "BP_SalidaFinal", ret(gs)); link(then(gs), exec_in(cs))
    X = Expr(ge, e, 450, 400)
    term = leer_obj(ge, e, 700, 250, "BPSalidaFinal", "Terminado", out_obj(cs))
    # partida ganada o tiempo agotado: desaparece. Atrapado: se queda quieto (sigue existiendo para replicarlo)
    bt = rama(ge, e, 750, 0, term, then(cs))
    de = call(ge, ACT + "K2_DestroyActor", e, 1000, -250); link(T(bt), exec_in(de))
    bt2 = rama(ge, e, 750, 350, X.var("Atrapado"), [F(bt), pin(cs, "CastFailed", OUT_)])
    lj = call(ge, C + "LeerJugadores", e, 1000, 0)
    link(F(bt2), exec_in(lj))
    yo = X.r(ACT + "K2_GetActorLocation")
    fwd = X.r(ACT + "GetActorForwardVector")
    prev = then(lj)
    libres = []
    for i in (0, 1):
        Y = Expr(ge, e, 1250 + i * 700, 700)
        tr, libre = los(ge, e, 1250 + i * 700, 0, vadd(Y, yo, "0,0,50"), vadd(Y, Y.var("P%d" % i), OJOS), prev)
        prev = then(tr)
        libres.append(libre)
    Z = Expr(ge, e, 2700, 800)
    d = [Z.dist(yo, Z.var("P%d" % i)) for i in (0, 1)]
    vis = []
    for i in (0, 1):
        dirp = Z.r("Normal", A=Z.r("Subtract_VectorVector", A=Z.var("P%d" % i), B=yo))
        en_cono = Z.or_(eqi(Z, Z.var("Estado"), 1), Z.gt(Z.r("Dot_VectorVector", A=dirp, B=fwd), J_CONO))
        vis.append(Z.and_(valido_y_visible(Z, i), Z.and_(Z.lt(d[i], J_VISTA), Z.and_(libres[i], en_cono))))
    ns = [setvar(ge, "Vis0", e, 2700, 0, src=vis[0]), setvar(ge, "Vis1", e, 2950, 0, src=vis[1])]
    lejos = Z.and_(Z.or_(Z.not_(Z.var("V0")), Z.gt(d[0], J_LEJOS)), Z.or_(Z.not_(Z.var("V1")), Z.gt(d[1], J_LEJOS)))
    ns.append(setvar(ge, "TLejos", e, 3200, 0, src=Z.sel(Z.add(Z.var("TLejos"), TICK_J), 0.0, lejos)))
    seq(prev, ns)
    W = Expr(ge, e, 3450, 700)
    bl = rama(ge, e, 3450, 0, W.gt(W.var("TLejos"), 5.0), then(ns[-1]))
    s0 = setvar(ge, "TLejos", e, 3700, -300, value="0.0"); link(T(bl), exec_in(s0))
    gd = call(ge, GS + "GetActorOfClass", e, 3950, -300); setv(pin(gd, "ActorClass", IN_), DI_C); link(then(s0), exec_in(gd))
    cd = cast_n(ge, e, 4200, -300, "BP_DirectorCriaturas", ret(gd)); link(then(gd), exec_in(cd))
    rb = call(ge, DI_C + ":ReubicarJukumari", e, 4450, -300); link(out_obj(cd), pin(rb, "self", IN_)); link(then(cd), exec_in(rb))
    # alguien a la vista -> perseguir
    hay = W.or_(W.var("Vis0"), W.var("Vis1"))
    b1 = rama(ge, e, 3700, 0, hay, F(bl))
    elige = sel_i(W, 0, 1, W.and_(W.var("Vis0"), W.or_(W.not_(W.var("Vis1")), W.le(d[0], d[1]))))
    so = setvar(ge, "Obj", e, 3950, 0, src=elige)
    U = Expr(ge, e, 4200, 1300)
    ns = [so, setvar(ge, "Ultimo", e, 4200, 0, src=pos_jug(U, eqi(U, U.var("Obj"), 0))),
          setvar(ge, "TSinVer", e, 4450, 0, value="0.0"), setvar(ge, "Estado", e, 4700, 0, value="1"),
          vel_max(ge, e, 4950, 0, vel(U, 1.45))]
    seq(T(b1), ns)
    mv = mover_a(ge, e, 5200, 0, U.var("Ultimo")); link(then(ns[-1]), exec_in(mv))
    dobj = U.sel(d[0], d[1], eqi(U, U.var("Obj"), 0))
    b2 = rama(ge, e, 5450, 0, U.lt(dobj, ATRAPA), then(mv))
    sat = setvar(ge, "Atrapado", e, 5700, 0, value="true"); link(T(b2), exec_in(sat))
    # nadie a la vista
    V = Expr(ge, e, 3950, 1800)
    b3 = rama(ge, e, 3950, 500, eqi(V, V.var("Estado"), 1), F(b1))
    # perdido hace poco: sigue al ultimo punto; a los 4 s pasa a buscar
    s1 = setvar(ge, "TSinVer", e, 4200, 500, src=V.add(V.var("TSinVer"), TICK_J)); link(T(b3), exec_in(s1))
    mv2 = mover_a(ge, e, 4450, 500, V.var("Ultimo")); link(then(s1), exec_in(mv2))
    b4 = rama(ge, e, 4700, 500, V.gt(V.var("TSinVer"), J_SEG_PERDIDO), then(mv2))
    seq(T(b4), [setvar(ge, "Estado", e, 4950, 500, value="2"), setvar(ge, "TBusca", e, 5200, 500, value="0.0"),
                vel_max(ge, e, 5450, 500, vel(V, 0.9))])
    # oye a alguien correr / caminar cerca -> va al ruido
    oye = []
    for i in (0, 1):
        rap = V.vsize(V.var("Vel%d" % i))
        radio = V.sel(1500.0, V.sel(400.0, 0.0, V.gt(rap, 50.0)), V.gt(rap, 750.0))
        oye.append(V.and_(valido_y_visible(V, i), V.lt(d[i], radio)))
    b5 = rama(ge, e, 4200, 900, V.or_(oye[0], oye[1]), F(b3))
    seq(T(b5), [setvar(ge, "Ultimo", e, 4450, 900, src=pos_jug(V, oye[0])), setvar(ge, "Estado", e, 4700, 900, value="2"),
                setvar(ge, "TBusca", e, 4950, 900, value="0.0"), vel_max(ge, e, 5200, 900, vel(V, 0.9)),
                mover_a(ge, e, 5450, 900, V.var("Ultimo"))])
    # buscar: ir al ultimo punto y mirar alrededor 6 s; luego rondar
    R = Expr(ge, e, 4450, 2400)
    b6 = rama(ge, e, 4450, 1300, eqi(R, R.var("Estado"), 2), F(b5))
    mv3 = mover_a(ge, e, 4700, 1300, R.var("Ultimo")); link(T(b6), exec_in(mv3))
    llego = R.lt(dist2d(R, yo, R.var("Ultimo")), 250.0)
    b7 = rama(ge, e, 4950, 1300, llego, then(mv3))
    sb = setvar(ge, "TBusca", e, 5200, 1300, src=R.add(R.var("TBusca"), TICK_J)); link(T(b7), exec_in(sb))
    gira = call(ge, ACT + "K2_AddActorWorldRotation", e, 5450, 1300)
    link(R.r("MakeRotator", Roll=0.0, Pitch=0.0, Yaw=25.0), pin(gira, "DeltaRotation", IN_)); link(then(sb), exec_in(gira))
    b8 = rama(ge, e, 5700, 1300, R.gt(R.var("TBusca"), J_SEG_BUSCA), then(gira))
    seq(T(b8), [setvar(ge, "Estado", e, 5950, 1300, value="3"), setvar(ge, "TBusca", e, 6200, 1300, value="99.0")])
    # rondar: punto al azar cada 10 s o al llegar
    sr = setvar(ge, "TBusca", e, 4700, 1700, src=R.add(R.var("TBusca"), TICK_J)); link(F(b6), exec_in(sr))
    b9 = rama(ge, e, 4950, 1700, R.or_(R.gt(R.var("TBusca"), 10.0), llego), then(sr))
    rp = R.f(NAV + "K2_GetRandomReachablePointInRadius", Origin=yo, Radius=2500.0)
    seq(T(b9), [setvar(ge, "Ultimo", e, 5450, 1700, src=sel_v(R, pin(rp, "RandomLocation", OUT_), yo, ret(rp))),
                   setvar(ge, "TBusca", e, 5700, 1700, value="0.0"), vel_max(ge, e, 5950, 1700, vel(R, 0.8)),
                   mover_a(ge, e, 6200, 1700, R.var("Ultimo"))])
    compile_bp(ju)


# =============================================================================== personaje: tension y sonido
def camara_y_audio(ch):
    """Componentes Latido y Musica; postproceso de amenaza en la camara (peso 0 hasta que haya amenaza)."""
    BFL = unreal.SubobjectDataBlueprintFunctionLibrary
    SDS = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
    nombres = {}
    for h in SDS.k2_gather_subobject_data_for_blueprint(ch):
        d = BFL.get_data(h)
        nombres[str(BFL.get_variable_name(d))] = BFL.get_object(d)
    for nombre, snd in (("Latido", "A_Latido"), ("Musica", "A_MusicaPersecucion")):
        comp = nombres.get(nombre) or add_component(ch, unreal.AudioComponent, nombre)
        if comp is None:
            continue
        comp.set_editor_property("sound", unreal.load_asset(AUD + snd))
        comp.set_editor_property("auto_activate", False)
    cam = nombres.get("FirstPersonCamera")
    if cam is None:
        err("no hay FirstPersonCamera: %s" % list(nombres)); return
    pp = cam.get_editor_property("post_process_settings")
    for k, v in (("override_vignette_intensity", True), ("vignette_intensity", 1.15),
                 ("override_film_grain_intensity", True), ("film_grain_intensity", 0.75),
                 ("override_color_saturation", True), ("color_saturation", unreal.Vector4(0.55, 0.55, 0.55, 1.0)),
                 ("override_scene_fringe_intensity", True), ("scene_fringe_intensity", 2.5)):
        try:
            pp.set_editor_property(k, v)
        except Exception as e:
            err("postproceso %s: %s" % (k, e))
    cam.set_editor_property("post_process_settings", pp)
    cam.set_editor_property("post_process_blend_weight", 0.0)


def grafo_personaje(ch):
    vars_(ch, [("Amenaza", "real"), ("AmK", "real"), ("AmJ", "real"), ("MusicaOn", "bool"), ("LinternaPrev", "bool"),
               ("BateriaPrev", "real"), ("EscondidoPrev", "bool"), ("DistPasos", "real"), ("JPers", "bool")])
    camara_y_audio(ch)
    compile_bp(ch)
    ge = graph(ch, "EventGraph")
    reset_spawners()
    C = CH_C + ":"
    if any(n.get_class().get_name() == "K2Node_CustomEvent" and L.get_node_title(n).split(chr(10))[0].strip() == "TicPasos"
           for n in ge.list_all_nodes()):
        log("  personaje: logica de la fase 2 ya aplicada")
        return ch
    bpl = ge.find_event_node("ReceiveBeginPlay")
    if bpl is None:
        err("BeginPlay no encontrado"); return ch
    E = eventos(ge, ch, ["TicPasos", "Tension"], bpl, 6000, 1400)
    ge = graph(ch, "EventGraph")
    reset_spawners()
    # BeginPlay (todas las maquinas): pasos de todos los personajes y tension (esta solo hace algo en el local)
    t = timer(ge, "TicPasos", bpl, 200, -700, 0.05, True)
    t2 = timer(ge, "Tension", bpl, 450, -700, 0.1, True)
    link(then(t), exec_in(t2))
    insert_after(then(bpl), exec_in(t), then(t2))

    # TicPasos: paso cada 160 cm (210 corriendo), audible para el otro jugador (sonido 3D)
    e = E["TicPasos"]
    X = Expr(ge, e, 250, 450)
    rap = X.r("VSizeXY", A=X.r(ACT + "GetVelocity"))
    suelo = X.r("/Script/Engine.NavMovementComponent:IsMovingOnGround", self=getv(ge, "CharacterMovement", e, 150, 300))
    corre = X.gt(rap, 750.0)
    s1 = setvar(ge, "DistPasos", e, 250, 0, src=X.add(X.var("DistPasos"), X.mul(rap, 0.05))); link(then(e), exec_in(s1))
    b1 = rama(ge, e, 500, 0, X.and_(X.and_(suelo, X.not_(X.var("Escondido"))), X.gt(X.var("DistPasos"), X.sel(210.0, 160.0, corre))), then(s1))
    s2 = setvar(ge, "DistPasos", e, 750, 0, value="0.0"); link(T(b1), exec_in(s2))
    pie = vadd(X, X.r(ACT + "K2_GetActorLocation"), "0,0,-85")
    vol = X.sel(0.9, 0.5, corre)
    tono = X.r("RandomFloatInRange", Min=0.9, Max=1.1)
    b2 = rama(ge, e, 1000, 0, X.r("RandomBool"), then(s2))
    link(T(b2), exec_in(sonido_en(ge, e, 1250, -150, "A_PasoMadera1", pie, vol, tono)))
    link(F(b2), exec_in(sonido_en(ge, e, 1250, 150, "A_PasoMadera2", pie, vol, tono)))

    # Tension (cada 0.1 s, solo el jugador local): amenaza del Kharisiri (si me ve) y del Jukumari (cerca)
    # -> latido, postproceso, musica, efectos
    e = E["Tension"]
    X = Expr(ge, e, 250, 600)
    lc = rama(ge, e, 150, -300, X.r(PAWN + "IsLocallyControlled"), then(e))
    yo = X.r(ACT + "K2_GetActorLocation")
    gk = call(ge, GS + "GetActorOfClass", e, 250, 0); setv(pin(gk, "ActorClass", IN_), KH_C); link(T(lc), exec_in(gk))
    ck = cast_n(ge, e, 500, 0, "BP_Kharisiri", ret(gk)); link(then(gk), exec_in(ck))
    k = out_obj(ck)
    kl = X.r(ACT + "K2_GetActorLocation", self=k)
    tr, libre = los(ge, e, 800, 0, vadd(X, kl, "0,0,70"), vadd(X, yo, OJOS), then(ck))
    Y = Expr(ge, e, 1100, 900)
    ke = leer_obj(ge, e, 1050, 300, "BPKharisiri", "Estado", k)
    dk = Y.dist(yo, kl)
    amk = Y.sel(1.0, Y.sel(Y.clamp(Y.r(KM + "Divide_DoubleDouble", A=Y.add(Y.mul(dk, -1.0), K_VISTA), B=1800.0), 0.25, 1.0), 0.0,
                           Y.and_(eqi(Y, ke, 1), libre)), eqi(Y, ke, 2))
    s1 = setvar(ge, "AmK", e, 1100, 0, src=amk); link(then(tr), exec_in(s1))
    s1b = setvar(ge, "AmK", e, 1100, 300, value="0.0"); link(pin(ck, "CastFailed", OUT_), exec_in(s1b))
    gj = call(ge, GS + "GetActorOfClass", e, 1400, 0); setv(pin(gj, "ActorClass", IN_), JU_C)
    link(then(s1), exec_in(gj)); link(then(s1b), exec_in(gj))
    cj = cast_n(ge, e, 1650, 0, "BP_Jukumari", ret(gj)); link(then(gj), exec_in(cj))
    j = out_obj(cj)
    Z = Expr(ge, e, 1900, 900)
    je = leer_obj(ge, e, 1900, 300, "BPJukumari", "Estado", j)
    dj = Z.dist(yo, Z.r(ACT + "K2_GetActorLocation", self=j))
    amj = Z.mul(Z.clamp(Z.r(KM + "Divide_DoubleDouble", A=Z.add(Z.mul(dj, -1.0), 3000.0), B=2400.0), 0.0, 1.0), Z.sel(1.0, 0.5, eqi(Z, je, 1)))
    s2 = setvar(ge, "AmJ", e, 1900, 0, src=amj); link(then(cj), exec_in(s2))
    s2p = setvar(ge, "JPers", e, 2050, 0, src=eqi(Z, je, 1)); link(then(s2), exec_in(s2p))
    s2b = setvar(ge, "AmJ", e, 1900, 300, value="0.0"); link(pin(cj, "CastFailed", OUT_), exec_in(s2b))
    s2c = setvar(ge, "JPers", e, 2050, 300, value="false"); link(then(s2b), exec_in(s2c))
    # la musica solo la pone el primer jugador local (en pantalla dividida sonaria dos veces)
    soy0 = Z.r("EqualEqual_ObjectObject", A=Z.r(PAWN + "GetController"), B=Z.r(GS + "GetPlayerController", PlayerIndex=0))
    persigue = Z.and_(soy0, Z.and_(Z.var("JPers"), Z.gt(Z.var("AmJ"), 0.0)))
    s3 = setvar(ge, "Amenaza", e, 2200, 0, src=Z.r("FInterpTo", Current=Z.var("Amenaza"), Target=Z.fmax(Z.var("AmK"), Z.var("AmJ")), DeltaTime=0.1, InterpSpeed=3.0))
    link(then(s2p), exec_in(s3)); link(then(s2c), exec_in(s3))
    W = Expr(ge, e, 2450, 1300)
    cam = getv(ge, "FirstPersonCamera", e, 2350, 250)
    pw = ext_set(ge, e, 2450, 0, "PostProcessBlendWeight", "CameraComponent", cam)
    link(W.var("Amenaza"), pin_like(pw, "PostProcessBlendWeight")); link(then(s3), exec_in(pw))
    lat = getv(ge, "Latido", e, 2650, 300)
    b1 = rama(ge, e, 2700, 0, W.gt(W.var("Amenaza"), 0.05), then(pw))
    b2 = rama(ge, e, 2950, -200, W.not_(W.r(AC + "IsPlaying", self=lat)), T(b1))
    pl = call(ge, AC + "Play", e, 3200, -300); link(lat, pin(pl, "self", IN_)); link(T(b2), exec_in(pl))
    sv = call(ge, AC + "SetVolumeMultiplier", e, 3450, -200); link(lat, pin(sv, "self", IN_))
    link(W.mul(W.var("Amenaza"), 1.3), pin(sv, "NewVolumeMultiplier", IN_)); link(then(pl), exec_in(sv)); link(F(b2), exec_in(sv))
    sp = call(ge, AC + "SetPitchMultiplier", e, 3700, -200); link(lat, pin(sp, "self", IN_))
    link(W.add(W.mul(W.var("Amenaza"), 0.8), 1.0), pin(sp, "NewPitchMultiplier", IN_)); link(then(sv), exec_in(sp))
    st = call(ge, AC + "Stop", e, 2950, 200); link(lat, pin(st, "self", IN_)); link(F(b1), exec_in(st))
    # musica de persecucion con fundido
    M = Expr(ge, e, 4000, 1300)
    mus = getv(ge, "Musica", e, 4100, 300)
    b3 = rama(ge, e, 4000, 0, neqi_b(M, persigue, M.var("MusicaOn")), [then(sp), then(st)])
    s4 = setvar(ge, "MusicaOn", e, 4250, 0, src=persigue); link(T(b3), exec_in(s4))
    b4 = rama(ge, e, 4500, 0, M.var("MusicaOn"), then(s4))
    fi = call(ge, AC + "FadeIn", e, 4750, -150); link(mus, pin(fi, "self", IN_)); setv(pin(fi, "FadeInDuration", IN_), "1.0")
    setv(pin(fi, "FadeVolumeLevel", IN_), "0.8"); link(T(b4), exec_in(fi))
    fo = call(ge, AC + "FadeOut", e, 4750, 150); link(mus, pin(fo, "self", IN_)); setv(pin(fo, "FadeOutDuration", IN_), "2.5")
    setv(pin(fo, "FadeVolumeLevel", IN_), "0.0"); link(F(b4), exec_in(fo))
    # efectos pequenos: clic de linterna, pila recogida, puerta del casillero
    N = Expr(ge, e, 5000, 1300)
    fin_m = [F(b3), then(fi), then(fo)]
    b5 = rama(ge, e, 5050, 0, neqi_b(N, N.var("LinternaOn"), N.var("LinternaPrev")), fin_m)
    c1 = sonido_2d(ge, e, 5300, -150, "A_ClicLinterna", 0.6); link(T(b5), exec_in(c1))
    b6 = rama(ge, e, 5550, 0, N.gt(N.var("Bateria"), N.add(N.var("BateriaPrev"), 20.0)), [then(c1), F(b5)])
    c2 = sonido_2d(ge, e, 5800, -150, "A_Pila", 0.7); link(T(b6), exec_in(c2))
    b7 = rama(ge, e, 6050, 0, neqi_b(N, N.var("Escondido"), N.var("EscondidoPrev")), [then(c2), F(b6)])
    c3 = sonido_2d(ge, e, 6300, -150, "A_Casillero", 0.8); link(T(b7), exec_in(c3))
    seq([then(c3), F(b7)], [setvar(ge, "LinternaPrev", e, 6550, 0, src=N.var("LinternaOn")),
                            setvar(ge, "BateriaPrev", e, 6800, 0, src=N.var("Bateria")),
                            setvar(ge, "EscondidoPrev", e, 7050, 0, src=N.var("Escondido"))])
    compile_bp(ch)
    return ch


def neqi_b(X, a, b):
    return X.r("NotEqual_BoolBool", A=a, B=b)


# =============================================================================== gestor: VelocidadCriaturas en bucle
def velocidad_en_bucle():
    g = unreal.load_asset(GESTOR)
    ge = graph(g, "EventGraph")
    reset_spawners()
    ev = [n for n in ge.list_all_nodes() if n.get_class().get_name() == "K2Node_CustomEvent"
          and L.get_node_title(n).split(chr(10))[0].strip() == "VelocidadCriaturas"]
    if not ev:
        err("VelocidadCriaturas no encontrado"); return None
    ev = ev[0]
    # borrar todo lo que cuelga del evento (nodos alcanzables por exec y sus entradas puras)
    quitar, pila = set(), [ev]
    while pila:
        n = pila.pop()
        for p in L.list_all_pins(n):
            for c in P.list_connected_pins(p):
                m = P.get_owning_node(c)
                if m != ev and m.get_name() not in quitar:
                    quitar.add(m.get_name()); pila.append(m)
    nodos = [n for n in ge.list_all_nodes() if n.get_name() in quitar]
    for n in nodos:
        for p in L.list_all_pins(n):
            P.break_pin_links(p)
    if nodos:
        ge.remove_nodes(nodos)
    log("  VelocidadCriaturas: %d nodos viejos quitados" % len(nodos))
    # sin la macro "para cada" en la paleta: lista en una variable y un evento que se llama a si mismo
    if "ListaCriaturas" not in [str(v) for v in L.list_member_variable_names(g)]:
        add_var(g, "ListaCriaturas", L.get_array_type(obj_type(unreal.Actor.static_class())))
        add_var(g, "IndiceVel", "int")
    if not [n for n in ge.list_all_nodes() if n.get_class().get_name() == "K2Node_CustomEvent"
            and L.get_node_title(n).split(chr(10))[0].strip() == "VelSiguiente"]:
        eventos(ge, g, ["VelSiguiente"], ev, 900, 0)
        ge = graph(g, "EventGraph"); reset_spawners()
    sig = [n for n in ge.list_all_nodes() if n.get_class().get_name() == "K2Node_CustomEvent"
           and L.get_node_title(n).split(chr(10))[0].strip() == "VelSiguiente"][0]
    # vaciar lo que cuelga de VelSiguiente
    quitar, pila = set(), [sig]
    while pila:
        n = pila.pop()
        for p in L.list_all_pins(n):
            for c in P.list_connected_pins(p):
                m = P.get_owning_node(c)
                if m != sig and m != ev and m.get_name() not in quitar:
                    quitar.add(m.get_name()); pila.append(m)
    nodos = [n for n in ge.list_all_nodes() if n.get_name() in quitar]
    for n in nodos:
        for p in L.list_all_pins(n):
            P.break_pin_links(p)
    if nodos:
        ge.remove_nodes(nodos)
    C = GESTOR + ".BP_GestorFase1_C:"
    ga = call(ge, GS + "GetAllActorsOfClass", ev, 250, 0); setv(pin(ga, "ActorClass", IN_), CR_C); link(then(ev), exec_in(ga))
    seq(then(ga), [setvar(ge, "ListaCriaturas", ev, 500, 0, src=pin(ga, "OutActors", OUT_)),
                   setvar(ge, "IndiceVel", ev, 750, 0, value="0"), call(ge, C + "VelSiguiente", ev, 1000, 0)])
    X = Expr(ge, sig, 250, 400)
    lista = X.var("ListaCriaturas")
    b0 = rama(ge, sig, 250, 0, X.r("Less_IntInt", A=X.var("IndiceVel"), B=X.r(KA + "Array_Length", TargetArray=lista)), then(sig))
    item = X.f(KA + "Array_Get", TargetArray=lista, Index=X.var("IndiceVel"))
    cc = cast_n(ge, sig, 500, 0, "BP_Criatura", pin_like(item, "Item", OUT_)); link(T(b0), exec_in(cc))
    o = out_obj(cc)
    vel = leer_obj(ge, sig, 750, 300, "BPCriatura", "Velocidad", o)
    mc = X.r(PAWN + "GetMovementComponent", self=o)
    cm = cast_n(ge, sig, 800, 0, "CharacterMovementComponent", mc); link(then(cc), exec_in(cm))
    sm = ext_set(ge, sig, 1100, 0, "MaxWalkSpeed", "CharacterMovementComponent", out_obj(cm))
    link(X.mul(vel, X.por_dif(X.var("Dif"), 0.8, 1.0, 1.15)), pin_like(sm, "MaxWalkSpeed")); link(then(cm), exec_in(sm))
    inc = setvar(ge, "IndiceVel", sig, 1400, 0, src=X.r("Add_IntInt", A=X.var("IndiceVel"), B=1))
    link(then(sm), exec_in(inc)); link(pin(cc, "CastFailed", OUT_), exec_in(inc)); link(pin(cm, "CastFailed", OUT_), exec_in(inc))
    otra = call(ge, C + "VelSiguiente", sig, 1650, 0); link(then(inc), exec_in(otra))
    compile_bp(g)
    return g


# =============================================================================== nivel: director en LVL_Ala_Yuri
def colocar_director():
    les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    les.load_level(MAP_COMBINED)
    if not les.set_current_level_by_name("LVL_Ala_Yuri"):
        err("no se pudo activar LVL_Ala_Yuri"); return
    cls = unreal.load_class(None, DI_C)
    for a in eas.get_all_level_actors():
        if a.get_class().get_name().startswith("BP_DirectorCriaturas"):
            eas.destroy_actor(a)
    a = eas.spawn_actor_from_class(cls, unreal.Vector(-30000, 3000, 200), unreal.Rotator(0, 0, 0))
    a.set_actor_label("DirectorCriaturas")
    a.set_folder_path("Juego")
    log("  director colocado en %s" % a.get_level().get_outermost().get_name())
    log("  guardado=%s" % les.save_all_dirty_levels())


MENU = "/Game/BackrUms/Network/WBP_MenuConexion"


def menu_ambiente():
    """Ambiente del menu: un solo sonido 2D en bucle mientras el menu esta abierto; se apaga al cerrarlo."""
    w = unreal.load_asset(MENU)
    if "AmbMenu" in [str(v) for v in L.list_member_variable_names(w)]:
        log("  menu: el ambiente ya estaba"); return w
    add_var(w, "AmbMenu", obj_type(unreal.AudioComponent.static_class()))
    compile_bp(w)
    ge = graph(w, "EventGraph"); reset_spawners()
    cons = ge.find_event_node("Construct")
    E = eventos(ge, w, ["IniciarAmbiente", "PararAmbiente"], cons, 9000)
    ge = graph(w, "EventGraph"); reset_spawners()
    cons = ge.find_event_node("Construct")
    C = MENU + ".WBP_MenuConexion_C:"
    ci = call(ge, C + "IniciarAmbiente", cons, 150, -250)
    insert_after(then(cons), exec_in(ci), then(ci))
    # IniciarAmbiente: solo si no hay uno sonando (el menu puede construirse otra vez)
    e = E["IniciarAmbiente"]
    X = Expr(ge, e, 250, 300)
    b = rama(ge, e, 250, 0, X.not_(X.valid(X.var("AmbMenu"))), then(e))
    sp = call(ge, GS + "SpawnSound2D", e, 500, 0)
    setv(pin(sp, "Sound", IN_), AUD + "A_AmbienteMenu.A_AmbienteMenu")
    conecta(sp, "VolumeMultiplier", 0.6)
    link(T(b), exec_in(sp))
    link(then(sp), exec_in(setvar(ge, "AmbMenu", e, 800, 0, src=ret(sp))))
    # PararAmbiente (Destruct): fundido y olvidar
    e = E["PararAmbiente"]
    X = Expr(ge, e, 250, 300)
    b = rama(ge, e, 250, 0, X.valid(X.var("AmbMenu")), then(e))
    fo = call(ge, AC + "FadeOut", e, 500, 0); link(getv(ge, "AmbMenu", e, 400, 200), pin(fo, "self", IN_))
    conecta(fo, "FadeOutDuration", 1.0); conecta(fo, "FadeVolumeLevel", 0.0)
    link(T(b), exec_in(fo))
    link(then(fo), exec_in(setvar(ge, "AmbMenu", e, 800, 0)))
    d = evento(w, ge, "Destruct", 10500)
    cp = call(ge, C + "PararAmbiente", d, 250, 0)
    insert_after(then(d), exec_in(cp), then(cp))
    compile_bp(w)
    return w


def construir():
    try_block("recursos", recursos)
    di, kh, ju, E = crear_assets()
    try_block("director", lambda: grafo_director(di, E["BP_DirectorCriaturas"]))
    try_block("kharisiri", lambda: grafo_kharisiri(kh, E["BP_Kharisiri"]))
    try_block("jukumari", lambda: grafo_jukumari(ju, E["BP_Jukumari"]))
    for b in (kh, ju, di):
        compile_bp(b); save(b)
    ch = try_block("personaje", lambda: grafo_personaje(unreal.load_asset(CH_PATH)))
    if ch is not None:
        save(ch)
    g = try_block("velocidad en bucle", velocidad_en_bucle)
    if g is not None:
        save(g)
    m = try_block("ambiente del menu", menu_ambiente)
    if m is not None:
        save(m)
    try_block("director en el nivel", colocar_director)
