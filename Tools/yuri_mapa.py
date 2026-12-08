# -*- coding: utf-8 -*-
# Fase 1.5 (Yuri): biblioteca y cafeteria nuevas, unidas al edificio de pruebas por ascensores.
#   - Subnivel propio LVL_Ala_Yuri (siempre cargado dentro de LVL_Combined). No toca los mapas de Danner.
#   - Biblioteca (x ~ -30000) y cafeteria (x ~ -30000, y ~ 6000), inspiradas en las fotos de Unifranz La Paz.
#   - Una cabina de ascensor en cada piso (planta baja = sala vacia del piso de arriba del edificio de pruebas).
#     Dentro, un panel con un boton por piso (BP_BotonAscensor). La logica de viajar esta en el personaje.
# Diseno: docs/superpowers/specs/2026-12-08-terror-jugabilidad-contenido-design.md (8.16)
#
# Requiere el editor completo:  py "<proyecto>/Tools/yuri_mapa.py" --quit
# Se puede reaplicar: vacia LVL_Ala_Yuri y lo vuelve a llenar (los muebles del kit solo se rehacen con --kit o si
# faltan). La logica del ascensor en el personaje se aplica una sola vez.
import os, sys, math, random, importlib, traceback
import unreal
_T = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()), "Tools")
sys.path.append(_T)
import mp_lib; importlib.reload(mp_lib)
import yuri_lib; importlib.reload(yuri_lib)
from yuri_lib import *

OUT = os.path.join(LOGDIR, "mapa_log.txt")
QUIT = "--quit" in sys.argv
MAPA = "/Game/BackrUms/Mapa/"
MATS = MAPA + "Materiales/"
KIT = MAPA + "Kit/"
MAP_COMBINED = "/Game/BackrUms/Maps/LVL_Combined"
MAP_ALA = "/Game/BackrUms/Maps/LVL_Ala_Yuri"
BOTON = MAPA + "BP_BotonAscensor"
BOTON_C = BOTON + ".BP_BotonAscensor_C"

CUBO = "/Engine/BasicShapes/Cube.Cube"
CIL = "/Engine/BasicShapes/Cylinder.Cylinder"
PLANO = "/Engine/BasicShapes/Plane.Plane"
FAB = "/Game/Fab/"
ASC = FAB + "Elevator_with_Animation_LOWPOLY/elevator_with_animation_lowpoly/StaticMeshes/ButtonsPanel_ElevatorMetal_0"
PARQUET = FAB + "PARQUET_FLOOR_LOW_POLY/theappxr_ParquetFloor_NODRACO_standard/StaticMeshes/theappxr_ParquetFloor_NODRACO_standard"
PLANTA = FAB + "Mall_Plant/mall_plant/StaticMeshes/mall_plant"
MAQ1 = FAB + "Vending_Machine_1_LOWPOLY/vending_machine_1_lowpoly/StaticMeshes/vending_machine_1_lowpoly"
MAQ2 = FAB + "Drink_vending_machine/drink_vending_machine/StaticMeshes/drink_vending_machine"
TELE = FAB + "Modern_plasma_TV/tv/StaticMeshes/tv"
CASILLERO = FAB + "Rusty_School_Locker_with_Key/rusty_school_locker_with_key/StaticMeshes/rusty_school_locker_with_key"
BASURERO = FAB + "Trash_can"
LUZ_P = BP + "BP_LuzParpadeante.BP_LuzParpadeante_C"

# pisos: (indice, nombre, origen de la cabina (pivote), suelo z)
#   cabina: malla del ascensor de Fab girada 90 (puerta hacia -X). Centro interior = pivote + (10, -87).
PISOS = [
    (0, "PLANTA BAJA", (2339.0, -413.0), 35.0),          # sala vacia del piso de arriba del edificio de pruebas
    (1, "BIBLIOTECA", (-28661.0, -413.0), 0.0),
    (2, "CAFETERÍA", (-28911.0, 12087.0), 0.0),
]
ASC_BAJO_SUELO = 40.0     # el pivote de la malla queda 40 cm por debajo del suelo (como el ascensor de Danner)

les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
ues = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
MEL = unreal.MaterialEditingLibrary
M = {}          # materiales por nombre
CUENTA = {"actores": 0}
random.seed(7)


# =============================================================================== materiales
def _mi(nombre, padre, vec=None, esc=None):
    ruta = MATS + nombre
    mi = unreal.load_asset(ruta) if EAL.does_asset_exist(ruta) else \
        at.create_asset(nombre, MATS[:-1], unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    mi.set_editor_property("parent", padre)
    for k, v in (vec or {}).items():
        MEL.set_material_instance_vector_parameter_value(mi, k, unreal.LinearColor(*v))
    for k, v in (esc or {}).items():
        MEL.set_material_instance_scalar_parameter_value(mi, k, v)
    MEL.update_material_instance(mi)
    save(mi)
    M[nombre] = mi
    return mi


def m_emisivo():
    ruta = MATS + "M_Emisivo"
    if EAL.does_asset_exist(ruta):
        return unreal.load_asset(ruta)
    m = at.create_asset("M_Emisivo", MATS[:-1], unreal.Material, unreal.MaterialFactoryNew())
    col = MEL.create_material_expression(m, unreal.MaterialExpressionVectorParameter, -500, 0)
    col.set_editor_property("parameter_name", "Color"); col.set_editor_property("default_value", unreal.LinearColor(1, 1, 1, 1))
    br = MEL.create_material_expression(m, unreal.MaterialExpressionScalarParameter, -500, 200)
    br.set_editor_property("parameter_name", "Brillo"); br.set_editor_property("default_value", 1.0)
    mul = MEL.create_material_expression(m, unreal.MaterialExpressionMultiply, -250, 100)
    MEL.connect_material_expressions(col, "", mul, "A"); MEL.connect_material_expressions(br, "", mul, "B")
    MEL.connect_material_property(mul, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    MEL.connect_material_property(col, "", unreal.MaterialProperty.MP_BASE_COLOR)
    MEL.recompile_material(m); save(m)
    return m


def materiales():
    flat = unreal.load_asset("/Game/LevelPrototyping/Materials/M_FlatCol")
    emi = m_emisivo()
    for n, c, r, met in (("MI_Pared", (0.62, 0.6, 0.56), 0.8, 0.0), ("MI_Blanco", (0.8, 0.8, 0.78), 0.45, 0.0),
                         ("MI_Plastico", (0.86, 0.86, 0.84), 0.3, 0.0), ("MI_Madera", (0.36, 0.2, 0.09), 0.55, 0.0),
                         ("MI_MaderaClara", (0.55, 0.38, 0.2), 0.6, 0.0), ("MI_Metal", (0.04, 0.04, 0.045), 0.35, 1.0),
                         ("MI_Gris", (0.22, 0.22, 0.23), 0.7, 0.0), ("MI_PisoClaro", (0.62, 0.62, 0.6), 0.12, 0.0),
                         ("MI_Verde", (0.05, 0.16, 0.04), 0.95, 0.0), ("MI_Verde2", (0.1, 0.28, 0.05), 0.9, 0.0), ("MI_Negro", (0.015, 0.015, 0.017), 0.6, 0.0),
                         ("MI_Techo", (0.07, 0.07, 0.075), 0.8, 0.0), ("MI_Naranja", (0.85, 0.3, 0.04), 0.4, 0.0),
                         ("MI_Magenta", (0.6, 0.04, 0.32), 0.4, 0.0),
                         ("MI_Libro1", (0.3, 0.04, 0.03), 0.7, 0.0), ("MI_Libro2", (0.04, 0.08, 0.25), 0.7, 0.0),
                         ("MI_Libro3", (0.05, 0.16, 0.07), 0.7, 0.0), ("MI_Libro4", (0.45, 0.3, 0.08), 0.7, 0.0),
                         ("MI_Libro5", (0.55, 0.5, 0.42), 0.7, 0.0), ("MI_Libro6", (0.12, 0.1, 0.1), 0.7, 0.0)):
        _mi(n, flat, {"Base Color": (c[0], c[1], c[2], 1)}, {"Roughness": r, "Metallic": met})
    for n, c, b in (("MI_LuzCiudad", (1.0, 0.75, 0.45), 6.0), ("MI_Cielo", (0.012, 0.016, 0.03), 1.0),
                    ("MI_LuzBoton", (0.9, 0.9, 0.85), 3.0), ("MI_LuzBotonAqui", (0.1, 1.0, 0.3), 4.0),
                    ("MI_Pantalla", (0.15, 0.25, 0.5), 2.0), ("MI_Foco", (1.0, 0.95, 0.85), 8.0),
                    ("MI_Rojo", (1.0, 0.05, 0.02), 5.0)):
        _mi(n, emi, {"Color": (c[0], c[1], c[2], 1)}, {"Brillo": b})


# =============================================================================== piezas sueltas
def malla(ruta):
    return unreal.load_asset(ruta) if "." in ruta or EAL.does_asset_exist(ruta) else None


def pieza(ruta, loc, rot=(0, 0, 0), esc=(1, 1, 1), mat=None, nombre=None, carpeta=None, sombra=True):
    """StaticMeshActor. rot = (pitch, yaw, roll) en grados."""
    sm = unreal.load_asset(ruta)
    if sm is None:
        err("malla no encontrada " + ruta); return None
    a = eas.spawn_actor_from_object(sm, unreal.Vector(*loc), unreal.Rotator(roll=rot[2], pitch=rot[0], yaw=rot[1]))
    a.set_actor_scale3d(unreal.Vector(*esc))
    c = a.static_mesh_component
    if mat is not None:
        for i in range(max(1, len(sm.static_materials))):
            c.set_material(i, M[mat] if isinstance(mat, str) else mat)
    if not sombra:
        c.set_editor_property("cast_shadow", False)
    if nombre:
        a.set_actor_label(nombre)
    if carpeta:
        a.set_folder_path(carpeta)
    CUENTA["actores"] += 1
    return a


def pieza_alto(ruta, loc, rot, alto, **kw):
    """Malla de Fab escalada (uniforme) a 'alto' cm: varias vienen a escala enorme (el casillero mide 48 m)."""
    b = unreal.load_asset(ruta).get_bounding_box()
    k = alto / max(1.0, b.max.z - b.min.z)
    return pieza(ruta, loc, rot, (k, k, k), **kw)


def caja(centro, tam, mat, rot=(0, 0, 0), **kw):
    """Cubo de 'tam' cm (x, y, z) centrado en 'centro'."""
    return pieza(CUBO, centro, rot, (tam[0] / 100.0, tam[1] / 100.0, tam[2] / 100.0), mat, **kw)


def cil(base, diam, alto, mat, rot=(0, 0, 0), **kw):
    """Cilindro con la base en 'base' (eje Z)."""
    return pieza(CIL, (base[0], base[1], base[2] + alto / 2.0), rot, (diam / 100.0, diam / 100.0, alto / 100.0), mat, **kw)


def texto(loc, yaw, txt, alto, color, nombre=None, carpeta=None, centro=True):
    a = eas.spawn_actor_from_class(unreal.TextRenderActor, unreal.Vector(*loc), unreal.Rotator(roll=0, pitch=0, yaw=yaw))
    t = a.text_render
    t.set_editor_property("text", txt)
    t.set_editor_property("world_size", alto)
    t.set_editor_property("text_render_color", unreal.Color(*color))
    t.set_editor_property("horizontal_alignment", unreal.HorizTextAligment.EHTA_CENTER if centro else unreal.HorizTextAligment.EHTA_LEFT)
    t.set_editor_property("vertical_alignment", unreal.VerticalTextAligment.EVRTA_TEXT_CENTER)
    if nombre:
        a.set_actor_label(nombre)
    if carpeta:
        a.set_folder_path(carpeta)
    CUENTA["actores"] += 1
    return a


def luz(loc, intensidad, color=(1.0, 0.85, 0.65), radio=1200.0, parpadea=False, nombre=None, carpeta=None):
    if parpadea:
        a = eas.spawn_actor_from_class(unreal.load_class(None, LUZ_P), unreal.Vector(*loc), unreal.Rotator(0, 0, 0))
    else:
        a = eas.spawn_actor_from_class(unreal.PointLight, unreal.Vector(*loc), unreal.Rotator(0, 0, 0))
        c = a.point_light_component
        c.set_editor_property("intensity", intensidad)
        c.set_editor_property("light_color", unreal.Color(int(color[2] * 255), int(color[1] * 255), int(color[0] * 255), 255))
        c.set_editor_property("attenuation_radius", radio)
        c.set_editor_property("mobility", unreal.ComponentMobility.MOVABLE)
    if nombre:
        a.set_actor_label(nombre)
    if carpeta:
        a.set_folder_path(carpeta)
    CUENTA["actores"] += 1
    return a


def posproceso(centro, tam, nombre, carpeta, sesgo=-2.6):
    """Exposicion como la cueva de Danner (PPV_Cueva_Backroom): oscuro y sin que el ojo se adapte del todo."""
    a = eas.spawn_actor_from_class(unreal.PostProcessVolume, unreal.Vector(*centro), unreal.Rotator(0, 0, 0))
    a.set_actor_scale3d(unreal.Vector(tam[0] / 200.0, tam[1] / 200.0, tam[2] / 200.0))
    a.set_editor_property("priority", 50.0)
    st = a.get_editor_property("settings")
    for k, v in (("auto_exposure_bias", sesgo), ("auto_exposure_min_brightness", -1.0), ("auto_exposure_max_brightness", 1.0),
                 ("vignette_intensity", 0.65), ("film_grain_intensity", 0.25),
                 ("color_saturation", unreal.Vector4(0.8, 0.8, 0.8, 1.0))):
        st.set_editor_property("override_" + k, True)
        st.set_editor_property(k, v)
    a.set_editor_property("settings", st)
    a.set_actor_label(nombre); a.set_folder_path(carpeta)
    return a


def bloqueo(centro, tam, nombre="Bloqueo", carpeta=None):
    """Pared invisible (ventanales sin cristal)."""
    a = caja(centro, tam, "MI_Negro", nombre=nombre, carpeta=carpeta)
    a.set_actor_hidden_in_game(True)
    a.static_mesh_component.set_editor_property("cast_shadow", False)
    return a


# =============================================================================== kit (mallas fusionadas)
def fusionar(nombre, actores):
    ruta = KIT + nombre
    if EAL.does_asset_exist(ruta):
        EAL.delete_asset(ruta)
    op = unreal.MergeStaticMeshActorsOptions()
    op.set_editor_property("base_package_name", KIT + nombre[3:])      # el motor antepone "SM_"
    op.set_editor_property("destroy_source_actors", True)
    op.set_editor_property("spawn_merged_actor", False)
    ms = op.get_editor_property("mesh_merging_settings")
    ms.set_editor_property("pivot_type", unreal.MeshMergePivotType.WORLD_ORIGIN)
    ms.set_editor_property("merge_materials", False)
    op.set_editor_property("mesh_merging_settings", ms)
    unreal.EditorLevelLibrary.merge_static_mesh_actors([a for a in actores if a], op)
    sm = unreal.load_asset(ruta)
    if sm is None:
        err("no se pudo fusionar " + nombre)
    else:
        save(sm)
    CUENTA["actores"] -= len(actores)
    return sm


def kit():
    """Muebles que no existen en el proyecto, armados con cubos y cilindros y fusionados en una malla.
    Todos con el origen en el suelo; el frente mira a +X."""
    # silla blanca de plastico
    p = [caja((0, 0, 45), (44, 44, 4), "MI_Plastico"), caja((-20, 0, 70), (4, 44, 46), "MI_Plastico", rot=(-8, 0, 0))]
    for x, y in ((17, 17), (17, -17), (-17, 17), (-17, -17)):
        p.append(caja((x, y, 22), (4, 4, 44), "MI_Plastico"))
    fusionar("SM_Silla", p)
    # mesa larga de madera (biblioteca)
    p = [caja((0, 0, 74), (240, 90, 5), "MI_Madera")]
    for x, y in ((110, 38), (110, -38), (-110, 38), (-110, -38)):
        p.append(caja((x, y, 36), (6, 6, 72), "MI_Metal"))
    fusionar("SM_MesaLarga", p)
    # mesa pequena (cafeteria)
    fusionar("SM_MesaCafe", [caja((0, 0, 74), (80, 80, 3), "MI_Blanco"), cil((0, 0, 0), 8, 72, "MI_Metal"),
                             cil((0, 0, 0), 50, 2, "MI_Metal")])
    # taburete alto (barra del altillo)
    fusionar("SM_Taburete", [cil((0, 0, 72), 38, 5, "MI_Plastico"), cil((0, 0, 0), 5, 72, "MI_Metal"),
                             cil((0, 0, 0), 40, 2, "MI_Metal"), cil((0, 0, 28), 32, 2, "MI_Metal")])
    # estantes con libros (una cara, y doble para el centro de la sala)
    for nombre, caras, semilla in (("SM_Estante_A", (1,), 3), ("SM_Estante_B", (1,), 11), ("SM_EstanteDoble", (1, -1), 5)):
        rnd = random.Random(semilla)
        fondo_ = 35.0 * len(caras)
        p = [caja((0, 99, 110), (fondo_, 2, 220), "MI_MaderaClara"), caja((0, -99, 110), (fondo_, 2, 220), "MI_MaderaClara")]
        if len(caras) == 1:
            p.append(caja((-17, 0, 110), (2, 200, 220), "MI_MaderaClara"))
        else:
            p.append(caja((0, 0, 110), (2, 196, 220), "MI_MaderaClara"))
        for z in (2, 44, 86, 128, 170, 212):
            p.append(caja((0, 0, z), (fondo_, 196, 3), "MI_MaderaClara"))
        for cara in caras:
            for z in (3.5, 45.5, 87.5, 129.5, 171.5):
                y = -97.0
                while y < 95:
                    if rnd.random() < 0.06:          # hueco
                        y += rnd.uniform(8, 20); continue
                    ancho = rnd.uniform(10, 26)      # bloque de 3-7 libros del mismo color
                    ancho = min(ancho, 97.0 - y)
                    if ancho < 4:
                        break
                    alto = rnd.uniform(24, 34); hondo = rnd.uniform(18, 26)
                    x = (-16 + hondo / 2.0) if len(caras) == 1 else cara * (1.5 + hondo / 2.0)
                    mat = "MI_Libro%d" % rnd.randint(1, 6)
                    p.append(caja((x, y + ancho / 2.0, z + alto / 2.0), (hondo, ancho - 0.6, alto), mat))
                    y += ancho
        fusionar(nombre, p)
    # pared verde de plantas (cafeteria): 400 x 330, frente a +X
    rnd = random.Random(21)
    p = [caja((-6, 0, 165), (12, 400, 330), "MI_Verde")]
    for iy in range(16):
        for iz in range(13):
            t = rnd.uniform(18, 34)
            p.append(caja((rnd.uniform(0, 8), -190 + iy * 25.3 + rnd.uniform(-5, 5), 12 + iz * 25 + rnd.uniform(-5, 5)),
                          (rnd.uniform(6, 14), t, t * rnd.uniform(0.7, 1.1)), rnd.choice(("MI_Verde", "MI_Verde2", "MI_Verde2")),
                          rot=(rnd.uniform(-20, 20), rnd.uniform(-20, 20), rnd.uniform(0, 45))))
    fusionar("SM_ParedVerde", p)
    # ciudad de noche: edificios oscuros con ventanas encendidas, frente a -Y, de x -15000 a 15000
    rnd = random.Random(33)
    p = []
    for i in range(34):
        bx = -15000 + i * 900 + rnd.uniform(-200, 200)
        by = rnd.uniform(1500, 5000)
        an, fo = rnd.uniform(500, 1300), rnd.uniform(500, 1200)
        techo = rnd.uniform(-1500, 2200) + (by - 1500) * 0.3
        p.append(caja((bx, by + fo / 2.0, (techo - 6000) / 2.0), (an, fo, techo + 6000), "MI_Negro"))
        y0 = by - 3
        z = techo - 150
        while z > -4000:
            x = bx - an / 2.0 + 90
            while x < bx + an / 2.0 - 90:
                if rnd.random() < 0.22:
                    p.append(caja((x, y0, z), (70, 6, 90), "MI_LuzCiudad"))
                x += 160
            z -= 220
    fusionar("SM_Ciudad", p)


# =============================================================================== boton del ascensor
def tipo_vector():
    for f in ("get_struct_type", "get_struct_reference_type"):
        if hasattr(L, f):
            return getattr(L, f)(unreal.Vector.static_struct())
    t = L.get_basic_type_by_name("struct")
    log("  tipos disponibles: %s" % [a for a in dir(L) if "type" in a])
    return t


def bp_boton():
    if EAL.does_asset_exist(BOTON):
        return unreal.load_asset(BOTON)
    f = unreal.BlueprintFactory(); f.set_editor_property("parent_class", unreal.Actor)
    bp = at.create_asset("BP_BotonAscensor", MAPA[:-1], unreal.Blueprint, f)
    m = add_component(bp, unreal.StaticMeshComponent, "Boton")
    m.set_editor_property("static_mesh", unreal.load_asset(CIL))
    m.set_editor_property("relative_scale3d", unreal.Vector(0.09, 0.09, 0.03))
    m.set_editor_property("relative_rotation", unreal.Rotator(roll=0, pitch=90, yaw=0))
    m.set_collision_profile_name("BlockAll")
    for v, t in (("Piso", "int"), ("PisoActual", "int"), ("Nombre", "string")):
        add_var(bp, v, t)
    add_var(bp, "Destino", tipo_vector())
    for v in ("Piso", "PisoActual", "Nombre", "Destino"):
        L.set_blueprint_variable_instance_editable(bp, v, True)
    compile_bp(bp); save(bp)
    return bp


# =============================================================================== nivel
def abrir_subnivel():
    les.load_level(MAP_COMBINED)
    world = ues.get_editor_world()
    nombres = [lv.get_outer().get_name() for lv in unreal.EditorLevelUtils.get_levels(world)]
    if not EAL.does_asset_exist(MAP_ALA):
        unreal.EditorLevelUtils.create_new_streaming_level(unreal.LevelStreamingAlwaysLoaded, MAP_ALA, False)
        log("  subnivel creado")
    elif not any("LVL_Ala_Yuri" in n for n in nombres):
        unreal.EditorLevelUtils.add_level_to_world(world, MAP_ALA, unreal.LevelStreamingAlwaysLoaded)
        log("  subnivel anadido a LVL_Combined")
    if not les.set_current_level_by_name("LVL_Ala_Yuri"):
        raise RuntimeError("no se pudo hacer actual LVL_Ala_Yuri")
    nivel = les.get_current_level()
    borrados = 0
    for a in eas.get_all_level_actors():
        if a.get_level() == nivel and not isinstance(a, (unreal.WorldSettings, unreal.Brush)):
            a.destroy_actor(); borrados += 1
    log("  subnivel vaciado (%d actores)" % borrados)
    return nivel


def C(px, py, lx, ly, lz):
    """Punto local de la cabina (girada 90) a mundo."""
    return (px - ly, py + lx, lz)


def cabina(indice, nombre, piv, suelo):
    """Malla del ascensor de Fab sin colision (su colision simple es un bloque macizo) + paredes invisibles.
    Medidas del interior tomadas con trazas complejas (pivote px, py):
      fondo x = px+137, frente x = px-118, lados y = py-288 / py+114, techo = suelo+263,
      puerta y = py-70 .. py+90 hasta suelo+230."""
    px, py = piv
    car = "Ascensores/" + nombre
    a = pieza(ASC, (px, py, suelo - ASC_BAJO_SUELO), (0, 90, 0), nombre="Ascensor_%d" % indice, carpeta=car)
    a.static_mesh_component.set_collision_profile_name("NoCollision")
    for c_, t_ in ((((px + 147), py - 87, suelo + 150), (20, 440, 300)),
                   ((px + 10, py - 298, suelo + 150), (290, 20, 300)), ((px + 10, py + 124, suelo + 150), (290, 20, 300)),
                   ((px - 128, py - 179, suelo + 150), (20, 218, 300)), ((px - 128, py + 102, suelo + 150), (20, 24, 300)),
                   ((px - 128, py + 10, suelo + 265), (20, 160, 70)), ((px + 10, py - 87, suelo + 273), (290, 440, 20))):
        bloqueo(c_, t_, "ParedCabina_%d" % indice, car)
    # panel de pisos en la pared del fondo, frente a la puerta (mirando hacia -X)
    fx = px + 133.0
    cy = py + 10.0
    pan = caja((fx + 3, cy, suelo + 135), (4, 46, 90), "MI_Metal", nombre="PanelPisos_%d" % indice, carpeta=car)
    pan.tags = [unreal.Name("AscensorPiso%d" % indice)]          # la brujula apunta aqui si el objetivo esta en otra zona
    texto((fx, cy, suelo + 192), 180, "¿A QUÉ PISO?", 7, (230, 225, 210, 255), carpeta=car)
    cls = unreal.load_class(None, BOTON_C)
    for j, (k, nom, piv2, suelo2) in enumerate(PISOS):
        z = suelo + 160 - j * 25
        b = eas.spawn_actor_from_class(cls, unreal.Vector(fx, cy - 14, z), unreal.Rotator(0, 0, 0))
        b.set_actor_label("Boton_%d_a_%d" % (indice, k)); b.set_folder_path(car)
        b.set_editor_property("Piso", k)
        b.set_editor_property("PisoActual", indice)
        b.set_editor_property("Nombre", nom)
        b.set_editor_property("Destino", unreal.Vector(piv2[0] - 25.0, piv2[1] + 10.0, suelo2 + 100.0))
        comp = b.get_components_by_class(unreal.StaticMeshComponent)[0]
        comp.set_material(0, M["MI_LuzBotonAqui" if k == indice else "MI_LuzBoton"])
        etiqueta = ("PB" if k == 0 else str(k)) + "   " + nom + ("   ·" if k == indice else "")
        texto((fx - 1, cy + 4, z), 180, etiqueta, 5.5, (235, 230, 215, 255), centro=False, carpeta=car)
    luz((px + 10, py - 40, suelo + 230), 1500.0, (1.0, 0.9, 0.75), 500.0, nombre="LuzCabina_%d" % indice, carpeta=car)
    luz((fx - 45, cy, suelo + 150), 120.0, (0.9, 0.95, 1.0), 140.0, nombre="LuzPanel_%d" % indice, carpeta=car)


def ascensores():
    for k, nom, piv, suelo in PISOS:
        cabina(k, nom, piv, suelo)


# =============================================================================== salas
def suelo_parquet(x0, x1, y0, y1, car):
    x = x0 + 200
    while x < x1:
        y = y0 + 200
        while y < y1:
            pieza(PARQUET, (x, y, 0.5), carpeta=car)
            y += 400
        x += 400


def ventanal(x0, x1, y, alto, cortes, car, paso=300.0):
    """Pared de ventanales en 'y' (de x0 a x1): franjas macizas en 'cortes' [(z0, z1)], postes cada 'paso'."""
    for z0, z1 in cortes:
        caja(((x0 + x1) / 2.0, y, (z0 + z1) / 2.0), (x1 - x0, 20, z1 - z0), "MI_Pared", carpeta=car)
    x = x0
    while x <= x1 + 1:
        caja((x, y, alto / 2.0), (18, 22, alto), "MI_Metal", carpeta=car)
        x += paso
    bloqueo(((x0 + x1) / 2.0, y, alto / 2.0), (x1 - x0, 10, alto), "BloqueoVentanal", car)


def paredes(x0, x1, y0, y1, alto, mat, car, sin=()):
    """Cuatro paredes (salvo las de 'sin': 'N' y=y1, 'S' y=y0, 'E' x=x1, 'O' x=x0) y suelo/techo no incluidos."""
    if "S" not in sin:
        caja(((x0 + x1) / 2.0, y0 - 10, alto / 2.0), (x1 - x0 + 40, 20, alto), mat, carpeta=car)
    if "N" not in sin:
        caja(((x0 + x1) / 2.0, y1 + 10, alto / 2.0), (x1 - x0 + 40, 20, alto), mat, carpeta=car)
    if "O" not in sin:
        caja((x0 - 10, (y0 + y1) / 2.0, alto / 2.0), (20, y1 - y0, alto), mat, carpeta=car)
    if "E" not in sin:
        caja((x1 + 10, (y0 + y1) / 2.0, alto / 2.0), (20, y1 - y0, alto), mat, carpeta=car)


def silla(x, y, yaw, car, rnd):
    if rnd.random() < 0.08:       # alguna tirada
        return pieza(KIT + "SM_Silla", (x, y, 22), (0, yaw + rnd.uniform(-30, 30), 90), carpeta=car)
    return pieza(KIT + "SM_Silla", (x, y, 0), (0, yaw + rnd.uniform(-12, 12), 0), carpeta=car)


def biblioteca():
    car = "Biblioteca"
    rnd = random.Random(101)
    X0, X1, Y0, Y1, H = -31500.0, -28500.0, -1000.0, 1000.0, 750.0
    suelo_parquet(X0, X1, Y0, Y1, car)
    caja(((X0 + X1) / 2, 0, -10), (X1 - X0, Y1 - Y0, 20), "MI_Gris", carpeta=car)
    paredes(X0, X1, Y0, Y1, H, "MI_Pared", car, sin=("N",))
    ventanal(X0, X1, Y1 + 10, H, [(0, 90), (360, 430), (650, H)], car)
    # techo con vigas y lamparas colgantes
    caja(((X0 + X1) / 2, 0, H + 10), (X1 - X0 + 40, Y1 - Y0 + 40, 20), "MI_Techo", carpeta=car)
    x = X0 + 150
    while x < X1:
        caja((x, 0, H - 25), (22, Y1 - Y0, 40), "MI_Metal", carpeta=car)
        x += 300
    for lx in (-30300, -29700, -29100):
        for ly in (-500, 150):
            caja((lx, ly, 640), (2, 2, 220), "MI_Metal", carpeta=car, sombra=False)
            cil((lx, ly, 520), 45, 8, "MI_Foco", carpeta=car, sombra=False)
    # altillo (x -31500..-29500, y 300..1000) con columnas, barandilla y escalera
    AX1, AY0, AZ = -29500.0, 300.0, 380.0
    caja(((X0 + AX1) / 2, (AY0 + Y1) / 2, AZ - 10), (AX1 - X0, Y1 - AY0, 20), "MI_Metal", carpeta=car)
    for xx in (-31300, -30900, -30500, -30100, -29700):
        for yy in (475, 825):
            pieza(PARQUET, (xx, yy, AZ + 0.5), (0, 0, 0), (1, 0.875, 1), carpeta=car)
    for cx in (-31000, -30000, -29500):
        cil((cx, AY0, 0), 26, AZ - 20, "MI_Metal", carpeta=car)
    # barandilla
    for (ax, ay, bx, by) in ((X0, AY0, AX1, AY0), (AX1, AY0, AX1, 820.0)):
        lx, ly = bx - ax, by - ay
        largo = max(abs(lx), abs(ly))
        cx, cy = (ax + bx) / 2, (ay + by) / 2
        for zz in (AZ + 50, AZ + 100):
            caja((cx, cy, zz), (abs(lx) + 4, abs(ly) + 4, 5) if lx else (5, abs(ly) + 4, 5), "MI_Metal", carpeta=car)
        n = int(largo // 100)
        for i in range(n + 1):
            caja((ax + lx * i / max(n, 1), ay + ly * i / max(n, 1), AZ + 50), (4, 4, 100), "MI_Metal", carpeta=car)
    # escalera metalica junto al ventanal: sube hacia -X y llega al borde del altillo
    for i in range(19):
        top = 20.0 * (i + 1)
        xs = AX1 + 30 * (19 - i) - 15
        caja((xs, 900, top / 2.0), (30, 160, top), "MI_Metal" if i % 2 else "MI_Gris", carpeta=car)
    caja((AX1 + 285, 818, 200), (600, 6, 30), "MI_Metal", rot=(-33.7, 0, 0), carpeta=car)
    # barra del altillo frente al ventanal, con taburetes
    caja(((X0 + AX1) / 2 - 100, 965, AZ + 103), (1800, 50, 5), "MI_Madera", carpeta=car)
    caja(((X0 + AX1) / 2 - 100, 985, AZ + 50), (1800, 8, 100), "MI_Metal", carpeta=car)
    for i in range(13):
        pieza(KIT + "SM_Taburete", (X0 + 200 + i * 135, 900, AZ), (0, rnd.uniform(0, 90), 0), carpeta=car)
    for i in range(3):
        pieza(KIT + ("SM_Estante_A" if i % 2 else "SM_Estante_B"), (X0 + 20, 420 + i * 200, AZ), (0, 0, 0), carpeta=car)
    # pasillos de estantes (planta baja, lado oeste)
    for ex in (-31150, -30750, -30350):
        for ey in (-800, -600, -400, -150, 50):
            pieza(KIT + "SM_EstanteDoble", (ex, ey, 0), carpeta=car)
    for i in range(5):
        pieza(KIT + ("SM_Estante_A" if i % 2 else "SM_Estante_B"), (-30100 + i * 200, Y0 + 20, 0), (0, 90, 0), carpeta=car)
    # mesas largas con sillas blancas (perpendiculares al ventanal)
    for tx in (-29950, -29500, -29050):
        for ty in (-300, 150):
            if tx == -29050 and ty == -300:
                continue             # deja libre la salida del ascensor
            pieza(KIT + "SM_MesaLarga", (tx, ty, 0), (0, 90, 0), carpeta=car)
            for oy in (-80, 0, 80):
                silla(tx - 70, ty + oy, 0, car, rnd)
                silla(tx + 70, ty + oy, 180, car, rnd)
    # mostrador BIBLIOTECA (junto a la salida del ascensor)
    MX, MY = -29200.0, -850.0
    caja((MX, MY, 55), (320, 60, 110), "MI_Blanco", carpeta=car, nombre="Mostrador")
    caja((MX, MY - 10, 112), (330, 80, 5), "MI_Madera", carpeta=car)
    caja((MX - 40, MY + 31, 58), (200, 2, 60), "MI_Blanco", carpeta=car)
    texto((MX - 60, MY + 33, 62), 90, "BIBLIOTECA", 26, (25, 25, 30, 255), carpeta=car, nombre="Cartel_Biblioteca")
    caja((MX + 95, MY + 32, 62), (36, 2, 36), "MI_Naranja", carpeta=car)
    caja((MX + 105, MY + 33, 56), (20, 2, 20), "MI_Magenta", carpeta=car)
    pieza(KIT + "SM_Silla", (MX, MY - 60, 0), (0, 90, 0), carpeta=car)
    # ciudad de noche
    pieza(KIT + "SM_Ciudad", (-30000, Y1 + 600, -600), carpeta=car, nombre="Ciudad_Biblioteca", sombra=False)
    caja((-30000, Y1 + 7000, 1000), (60000, 20, 14000), "MI_Cielo", carpeta=car, sombra=False)
    # luces: frias desde el ventanal, calidas en las mesas (algunas parpadean), roja junto a la escalera
    for lx in (-31000, -30000, -29000):
        luz((lx, 850, 300), 350.0, (0.55, 0.65, 1.0), 1600.0, carpeta=car)
    luz((-29700, 150, 480), 1800.0, (1.0, 0.82, 0.6), 1100.0, carpeta=car)
    luz((-29100, 150, 480), 1500.0, (1.0, 0.82, 0.6), 1100.0, carpeta=car)
    luz((-30300, -500, 480), 0, parpadea=True, carpeta=car)
    luz((-29700, -500, 480), 0, parpadea=True, carpeta=car)
    luz((-30750, -300, 280), 400.0, (1.0, 0.8, 0.6), 700.0, carpeta=car)
    luz((-29100, 880, 120), 300.0, (1.0, 0.08, 0.05), 500.0, carpeta=car)
    luz((-30500, 650, AZ + 250), 600.0, (1.0, 0.82, 0.6), 900.0, carpeta=car)
    posproceso(((X0 + X1) / 2, 0, H / 2), (X1 - X0 + 200, Y1 - Y0 + 200, H + 200), "PPV_Biblioteca", car)


def cafeteria():
    car = "Cafeteria"
    rnd = random.Random(202)
    X0, X1, Y0, Y1, H = -31250.0, -28750.0, 11250.0, 12750.0, 350.0
    caja(((X0 + X1) / 2, (Y0 + Y1) / 2, -10), (X1 - X0, Y1 - Y0, 20), "MI_PisoClaro", carpeta=car)
    paredes(X0, X1, Y0, Y1, H, "MI_Blanco", car, sin=("N",))
    ventanal(X0, X1, Y1 + 10, H, [(0, 80), (290, H)], car, paso=250.0)
    caja(((X0 + X1) / 2, (Y0 + Y1) / 2, H + 10), (X1 - X0 + 40, Y1 - Y0 + 40, 20), "MI_Blanco", carpeta=car)
    x = X0 + 250
    while x < X1:
        y = Y0 + 250
        while y < Y1:
            cil((x, y, H - 1), 16, 1, "MI_Foco" if rnd.random() < 0.6 else "MI_Gris", carpeta=car, sombra=False)
            y += 250
        x += 250
    # pared verde (oeste) y mostrador con maquinas
    for i in range(3):
        pieza(KIT + "SM_ParedVerde", (X0 + 2, Y0 + 400 + i * 400, 0), carpeta=car)
    MX, MY = -30750.0, 11330.0
    caja((MX, MY + 40, 55), (500, 70, 110), "MI_Blanco", carpeta=car, nombre="Mostrador_Cafe")
    caja((MX, MY + 40, 112), (510, 80, 5), "MI_MaderaClara", carpeta=car)
    texto((MX, MY + 76, 70), 90, "CAFETERÍA", 22, (25, 25, 30, 255), carpeta=car)
    caja((MX + 180, MY + 76, 70), (30, 2, 30), "MI_Magenta", carpeta=car)
    for i, m in enumerate((MAQ1, MAQ1)):
        pieza_alto(m, (-30250 + i * 160, Y0 + 60, 0), (0, 90, 0), 190.0, carpeta=car)
    pieza(TELE, (X0 + 15, 12500, 190), (0, 0, 0), (1.3, 1.3, 1.3), carpeta=car)
    # mesas pequenas con sillas
    for tx in (-30350, -29950, -29550, -29150):
        for ty in (11650, 12050, 12450):
            if tx == -29150 and ty == 12050:
                continue
            pieza(KIT + "SM_MesaCafe", (tx + rnd.uniform(-20, 20), ty + rnd.uniform(-20, 20), 0), (0, rnd.uniform(0, 20), 0), carpeta=car)
            for ang in rnd.sample((0, 90, 180, 270), rnd.choice((2, 3, 4))):
                r = math.radians(ang)
                silla(tx - 70 * math.cos(r), ty - 70 * math.sin(r), ang, car, rnd)
    pieza(KIT + "SM_Ciudad", (-30000, Y1 + 600, -600), carpeta=car, nombre="Ciudad_Cafeteria", sombra=False)
    caja((-30000, Y1 + 7000, 1000), (60000, 20, 14000), "MI_Cielo", carpeta=car, sombra=False)
    for lx, ly, it in ((-30600, 11700, 900.0), (-29600, 12300, 700.0)):
        luz((lx, ly, 300), it, (0.85, 0.9, 1.0), 1100.0, carpeta=car)
    luz((-30100, 12000, 300), 0, parpadea=True, carpeta=car)
    luz((-29400, 11600, 300), 0, parpadea=True, carpeta=car)
    luz((-30000, 12650, 200), 300.0, (0.55, 0.65, 1.0), 1500.0, carpeta=car)
    posproceso(((X0 + X1) / 2, (Y0 + Y1) / 2, H / 2), (X1 - X0 + 200, Y1 - Y0 + 200, H + 200), "PPV_Cafeteria", car, -2.9)


# =============================================================================== juego: llaves, escondites, navegacion
ESC_C = "/Game/BackrUms/Jugador/BP_Escondite.BP_Escondite_C"
# (x, y, z) de los TargetPoint con tag PuntoLlave (las pilas tambien salen cerca de ellos)
PUNTOS_LLAVE = [(-30950, -600, 46), (-31300, 520, 426), (-29200, -935, 46),          # biblioteca: pasillo, altillo, mostrador
                (-31100, 11500, 46), (-31150, 12650, 46)]                            # cafeteria: pared verde
# casilleros (x, y, yaw de la malla) con su escondite delante (x, y, yaw mirando fuera)
CASILLEROS = [((-28560, 450, 90), (-28700, 450, 180)), ((-28560, 650, 90), (-28700, 650, 180)),
              ((-28810, 12500, 90), (-28950, 12500, 180)), ((-28810, 12650, 90), (-28950, 12650, 180))]
ESCONDITES_SUELTOS = [(-29200, -935, -90), (-30750, 11292, -90)]   # detras de los mostradores


def juego():
    car = "Juego"
    for i, (x, y, z) in enumerate(PUNTOS_LLAVE):
        a = eas.spawn_actor_from_class(unreal.TargetPoint, unreal.Vector(x, y, z), unreal.Rotator(0, 0, 0))
        a.tags = [unreal.Name("PuntoLlave")]; a.set_actor_label("PuntoLlave_Ala_%02d" % (i + 1)); a.set_folder_path(car)
    esc = unreal.load_class(None, ESC_C)
    n = 0
    for (lx, ly, lyaw), (ex, ey, eyaw) in CASILLEROS:
        pieza_alto(CASILLERO, (lx, ly, 0), (0, lyaw, 0), 266.0, carpeta=car)
        a = eas.spawn_actor_from_class(esc, unreal.Vector(ex, ey, 0), unreal.Rotator(roll=0, pitch=0, yaw=eyaw))
        n += 1; a.set_actor_label("Escondite_Ala_%02d" % n); a.set_folder_path(car)
    for ex, ey, eyaw in ESCONDITES_SUELTOS:
        a = eas.spawn_actor_from_class(esc, unreal.Vector(ex, ey, 0), unreal.Rotator(roll=0, pitch=0, yaw=eyaw))
        n += 1; a.set_actor_label("Escondite_Ala_%02d" % n); a.set_folder_path(car)
    # navegacion (la del proyecto es dinamica: se genera sola dentro de estos volumenes)
    for nom, c_, t_ in (("Nav_Biblioteca", (-30000, 0, 350), (3300, 2300, 1000)), ("Nav_Cafeteria", (-30000, 12000, 200), (2800, 1800, 600)),
                        ("Nav_AscensorPB", (2350, -450, 150), (400, 700, 400))):
        v = eas.spawn_actor_from_class(unreal.NavMeshBoundsVolume, unreal.Vector(*c_), unreal.Rotator(0, 0, 0))
        v.set_actor_scale3d(unreal.Vector(t_[0] / 200.0, t_[1] / 200.0, t_[2] / 200.0))
        v.set_actor_label(nom); v.set_folder_path(car)
    # director de criaturas (fase 2, lo crea yuri_criaturas.py): vive en este subnivel
    di = "/Game/BackrUms/Criaturas/BP_DirectorCriaturas"
    if EAL.does_asset_exist(di):
        a = eas.spawn_actor_from_class(unreal.load_class(None, di + ".BP_DirectorCriaturas_C"), unreal.Vector(-30000, 3000, 200), unreal.Rotator(0, 0, 0))
        a.set_actor_label("DirectorCriaturas"); a.set_folder_path(car)
    log("  %d puntos de llave, %d escondites" % (len(PUNTOS_LLAVE), n))


# =============================================================================== brujula: pasar por el ascensor
ZONA_U_X, ZONA_ALA_X, ZONA_CAFE_Y = 75000.0, -10000.0, 6000.0


def brujula():
    """Si el objetivo esta en otra zona (edificio / biblioteca / cafeteria), la brujula apunta al ascensor de la
    zona del jugador. En la U no cambia nada."""
    w = unreal.load_asset(UI + "WBP_Brujula")
    if "ViaAscensor" in [str(v) for v in L.list_member_variable_names(w)]:
        log("  brujula ya ajustada"); return w
    add_var(w, "ViaAscensor", "bool")
    compile_bp(w)
    ge = graph(w, "EventGraph")
    reset_spawners()
    tick = ge.find_event_node("Tick")
    # rama "mostrar": la que recibe los 4 caminos de eleccion de objetivo
    bo = None
    for n in ge.list_all_nodes():
        if n.get_class().get_name() == "K2Node_IfThenElse" and len(P.list_connected_pins(exec_in(n))) == 4:
            bo = n
    if bo is None:
        err("rama de mostrar no encontrada en WBP_Brujula"); return w
    entradas = list(P.list_connected_pins(exec_in(bo)))
    P.break_pin_links(exec_in(bo))
    X = Expr(ge, bo, -600, 900)
    pw = ret(call(ge, UW + "GetOwningPlayerPawn", bo, -700, 700))

    def zona(loc):
        bv = X.f("BreakVector", InVec=loc)
        en_ala = X.lt(pin(bv, "X", OUT_), ZONA_ALA_X)
        cafe = X.r("SelectInt", A=2, B=1, bPickA=X.gt(pin(bv, "Y", OUT_), ZONA_CAFE_Y))
        return X.r("SelectInt", A=9, B=X.r("SelectInt", A=cafe, B=0, bPickA=en_ala), bPickA=X.gt(pin(bv, "X", OUT_), ZONA_U_X))

    zy = zona(X.r(ACT + "K2_GetActorLocation", self=pw))
    obj = X.var("Objetivo")
    zo = zona(X.r(ACT + "K2_GetActorLocation", self=obj))
    distinta = X.and_(X.not_(X.eqi(zy, zo)), X.and_(X.not_(X.eqi(zy, 9)), X.not_(X.eqi(zo, 9))))
    bv0 = branch(ge, bo, -1100, 0); link(X.valid(X.var("Objetivo")), pin(bv0, "Condition", IN_))   # sin 'Accessed None'
    for e_ in entradas:
        link(e_, exec_in(bv0))
    link(then(bv0, "else"), exec_in(bo))
    b = branch(ge, bo, -900, 0); link(distinta, pin(b, "Condition", IN_)); link(then(bv0, "then"), exec_in(b))
    ga = call(ge, GS + "GetAllActorsWithTag", bo, -650, -250)
    link(X.r(KSTR + "Conv_StringToName", InString=X.cat("AscensorPiso", X.r(KSTR + "Conv_IntToString", InInt=zy))), pin(ga, "Tag", IN_))
    rnd = call(ge, KA + "Array_Random", bo, -500, -100); link(pin(ga, "OutActors", OUT_), pin_like(rnd, "TargetArray"))
    so = setvar(ge, "Objetivo", bo, -400, -250, src=pin_like(rnd, "OutItem", OUT_))
    sn = setvar(ge, "Nombre", bo, -200, -250, value="ASCENSOR")
    link(then(b, "then"), exec_in(ga)); link(then(ga), exec_in(so)); link(then(so), exec_in(sn)); link(then(sn), exec_in(bo))
    link(then(b, "else"), exec_in(bo))
    compile_bp(w)
    return w


# =============================================================================== logica del ascensor (personaje)
OJOS = 160.0        # altura de los ojos de pie, desde los pies (96 de media capsula + 64 de BaseEyeHeight)
ALCANCE = 260.0
TXT_MANDO = "MANDO: X / CUADRADO"


def cast_a(ge, ref, dx, dy, clase, obj_pin):
    c = spawn_find(ge, ref, dx, dy, "casting", "castto", clase, last="CastTo" + clase)
    if c is not None and obj_pin is not None:
        link(obj_pin, pin_like(c, "Object"))
    return c


def leer(ge, ref, dx, dy, var, obj_pin):
    n = spawn_find(ge, ref, dx, dy, "BPBotonAscensor", "Obtener" + var, last="Obtener" + var)
    if n is not None and obj_pin is not None:
        link(obj_pin, pin(n, "self", IN_))
    return pin_like(n, var, OUT_)


def traza(ge, ref, dx, dy):
    """Traza esferica desde los ojos 'de pie' (aunque este agachado: interactuar agacha un instante) hacia donde
    mira el jugador. Igual en el servidor y en el cliente. Devuelve (nodo de la traza, pin del actor golpeado)."""
    X = Expr(ge, ref, dx, dy + 300)
    bv = X.f("BreakVector", InVec=X.r(ACT + "K2_GetActorLocation"))
    caps = getv(ge, "CapsuleComponent", ref, dx, dy + 250)
    half = X.r("/Script/Engine.CapsuleComponent:GetScaledCapsuleHalfHeight", self=caps)
    ori = X.r("MakeVector", X=pin(bv, "X", OUT_), Y=pin(bv, "Y", OUT_), Z=X.add(X.sub(pin(bv, "Z", OUT_), half), OJOS))
    fwd = X.r("GetForwardVector", InRot=X.r(PAWN + "GetBaseAimRotation"))
    # (el multiplicar del motor se vuelve "vector x vector": el alcance va como vector (260, 260, 260))
    fin = X.r("Add_VectorVector", A=ori, B=X.r("Multiply_VectorFloat", A=fwd, B=X.r("Conv_DoubleToVector", InDouble=ALCANCE)))
    tr = call(ge, KS + "SphereTraceSingle", ref, dx, dy)
    conecta(tr, "Start", ori); conecta(tr, "End", fin); conecta(tr, "Radius", 7.0)
    setv(pin(tr, "TraceChannel", IN_), "TraceTypeQuery1"); setv(pin(tr, "bIgnoreSelf", IN_), "true")
    bh = X.f(GS + "BreakHitResult", Hit=pin(tr, "OutHit", OUT_))
    return tr, pin(bh, "HitActor", OUT_)


def arreglar_alcance(ch):
    """Version anterior: el alcance (260) quedaba en un 'vector x vector' como (260, 0, 0). Se conecta un vector."""
    ge = graph(ch, "EventGraph")
    n_ = 0
    for n in ge.list_all_nodes():
        if "PromotableOperator" not in n.get_class().get_name() or not has_pin(n, "A") or not has_pin(n, "B"):
            continue
        a_src = [P.get_owning_node(q) for q in P.list_connected_pins(pin(n, "A", IN_))]
        if not a_src or "GetForwardVector" not in L.get_node_title(a_src[0]).replace(" ", ""):
            continue
        if P.list_connected_pins(pin(n, "B", IN_)):
            continue
        cv = call(ge, KM + "Conv_DoubleToVector", n, -150, 150); setv(pin_like(cv, "InDouble"), str(ALCANCE))
        link(ret(cv), pin(n, "B", IN_)); n_ += 1
    log("  alcance arreglado en %d trazas" % n_)
    if n_:
        compile_bp(ch)


def logica():
    ch = unreal.load_asset(CH_PATH)
    if "BotonMirado" in [str(v) for v in L.list_member_variable_names(ch)]:
        log("  logica del ascensor ya aplicada")
        arreglar_alcance(ch)
        return ch
    add_var(ch, "BotonMirado", obj_type(unreal.load_class(None, BOTON_C)))
    compile_bp(ch)
    ge = graph(ch, "EventGraph")
    reset_spawners()
    oc = ge.find_event_node("K2_OnStartCrouch") or ge.find_event_node("OnStartCrouch")
    tic = [n for n in ge.list_all_nodes() if n.get_class().get_name() == "K2Node_CustomEvent" and L.get_node_title(n).split(chr(10))[0].strip() == "TicJugador"]
    if oc is None or not tic:
        err("OnStartCrouch o TicJugador no encontrados"); return ch
    tic = tic[0]
    E = eventos(ge, ch, ["ProbarAscensor"], oc, 3200)
    ge = graph(ch, "EventGraph")
    reset_spawners()
    C_ = CH_C + ":"
    # OnStartCrouch -> ProbarAscensor (antes que los escondites)
    pa = call(ge, C_ + "ProbarAscensor", oc, 200, -400)
    insert_after(then(oc), exec_in(pa), then(pa))

    # --- ProbarAscensor (servidor): boton mirado -> viajar a su piso
    ev = E["ProbarAscensor"]
    ab = auth_branch(ge, ev, 200, 0); link(then(ev), exec_in(ab))
    X = Expr(ge, ev, 300, 450)
    be = branch(ge, ev, 450, 0); link(X.not_(X.var("Escondido")), pin(be, "Condition", IN_)); link(then(ab, "then"), exec_in(be))
    tr, hit = traza(ge, ev, 700, 0); link(then(be, "then"), exec_in(tr))
    cb = cast_a(ge, ev, 1000, 0, "BP_BotonAscensor", hit); link(then(tr), exec_in(cb))
    Y = Expr(ge, ev, 1100, 600)
    otro = Y.not_(Y.eqi(leer(ge, ev, 1100, 300, "Piso", out_obj(cb)), leer(ge, ev, 1100, 400, "PisoActual", out_obj(cb))))
    bp_ = branch(ge, ev, 1300, 0); link(otro, pin(bp_, "Condition", IN_)); link(then(cb), exec_in(bp_))
    tp = call(ge, ACT + "K2_TeleportTo", ev, 1550, 0)
    link(leer(ge, ev, 1400, 250, "Destino", out_obj(cb)), pin(tp, "DestLocation", IN_))
    link(Y.r(ACT + "K2_GetActorRotation"), pin(tp, "DestRotation", IN_))
    link(then(bp_, "then"), exec_in(tp))

    # --- TicJugador (local): boton mirado y aviso en el HUD
    cola = fin_cadena(tic)
    if cola is None:
        err("fin de TicJugador no encontrado"); return ch
    ref = P.get_owning_node(cola)
    tr, hit = traza(ge, ref, 300, 0); link(cola, exec_in(tr))
    cb = cast_a(ge, ref, 600, 0, "BP_BotonAscensor", hit); link(then(tr), exec_in(cb))
    s1 = setvar(ge, "BotonMirado", ref, 900, 0, src=out_obj(cb)); link(then(cb), exec_in(s1))
    s0 = setvar(ge, "BotonMirado", ref, 900, 250); link(then(cb, "CastFailed"), exec_in(s0))
    Z = Expr(ge, ref, 900, 600)
    bm = out_obj(cb)
    nom = leer(ge, ref, 1000, 400, "Nombre", bm)
    tecla = Z.sels("I", "E", Z.eqi(Z.var("IndicePersonaje"), 1))
    ir = Z.cat("[", tecla, "]  IR A ", nom, "   ·   " + TXT_MANDO)
    aqui = Z.cat("ESTÁS EN ", nom)
    distinto = Z.not_(Z.eqi(leer(ge, ref, 1000, 500, "Piso", bm), leer(ge, ref, 1000, 550, "PisoActual", bm)))
    sp = setvar(ge, "Pista", ref, 1150, 0, src=Z.sels(ir, aqui, distinto)); link(then(s1), exec_in(sp))
    compile_bp(ch)
    return ch


def main():
    materiales()
    abrir_subnivel()
    if "--kit" in sys.argv or not EAL.does_asset_exist(KIT + "SM_Ciudad"):
        kit()
    bp_boton()
    ascensores()
    biblioteca()
    cafeteria()
    try_block("juego", juego)
    w = try_block("brujula", brujula)
    if w is not None:
        save(w)
    ch = try_block("logica del ascensor", logica)
    if ch is not None:
        save(ch)
    log("  actores: %d" % CUENTA["actores"])
    log("  guardado=%s" % les.save_all_dirty_levels())


try:
    main()
except Exception:
    err(traceback.format_exc())
finally:
    flush(OUT)
    if QUIT:
        unreal.SystemLibrary.execute_console_command(None, "QUIT_EDITOR")
