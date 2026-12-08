# -*- coding: utf-8 -*-
# Rendimiento: reduce las mallas de Anakin y Richard (~1 millon de vertices cada una, exportadas de Tripo)
# a ~50 mil, como las criaturas. Las mallas estan en .gitignore: cada PC tiene que correr esto una vez
# despues de extraer el zip (o usar el zip reducido).
# Con el editor de Unreal CERRADO:
#   UnrealEditor.exe BackrUrms.uproject -EnablePlugins=GeometryScripting "-ExecCmds=py C:/backrums/Tools/yuri_optimizar.py --quit"
import os, sys, importlib, traceback
import unreal
_T = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()), "Tools")
if _T not in sys.path:
    sys.path.append(_T)
import mp_lib; importlib.reload(mp_lib)
import yuri_lib; importlib.reload(yuri_lib)
from yuri_lib import *

OUT = os.path.join(LOGDIR, "optimizar_log.txt")
QUIT = "--quit" in sys.argv
SONDEO = "--sondeo" in sys.argv
OBJETIVO = 40000          # vertices de la malla simplificada (los de render salen algo mas por las costuras UV)
MALLAS = ["/Game/BackrUms/Characters/Anakin/Richard+choque__1_/SkeletalMeshes/Richard+choque__1_",
          "/Game/BackrUms/Characters/Richard/richard+choque/SkeletalMeshes/richard+choque"]
SME = unreal.get_editor_subsystem(unreal.SkeletalMeshEditorSubsystem)


def sondeo():
    for cv in ("r.RayTracing", "r.RayTracing.Enable", "r.RayTracing.Geometry.SkeletalMeshes", "r.Lumen.HardwareRayTracing",
               "r.Streaming.PoolSize", "r.Shadow.Virtual.Enable"):
        try:
            log("  %s = %s" % (cv, unreal.SystemLibrary.get_console_variable_int_value(cv)))
        except Exception as e:
            log("  %s: %s" % (cv, e))
    m = unreal.load_asset(MALLAS[0])
    log("  SME: %s" % [x for x in dir(SME) if not x.startswith("_")])
    log("  malla: %s" % [x for x in dir(m) if "lod" in x.lower() or "reduc" in x.lower()])
    log("  opt settings: %s" % [x for x in dir(unreal.SkeletalMeshOptimizationSettings()) if not x.startswith("_")][:60])


def reducir(ruta):
    """Geometry Scripting: copia LOD0 a una DynamicMesh, la simplifica (conserva pesos de hueso y UV) y la escribe de
    vuelta. Necesita el plugin GeometryScripting (se activa solo para esta corrida con -EnablePlugins)."""
    GS = getattr(unreal, "GeometryScript_AssetUtils", None)
    if GS is None:
        err("falta el plugin GeometryScripting: correr con -EnablePlugins=GeometryScripting"); return
    m = unreal.load_asset(ruta)
    if m is None:
        err("falta %s" % ruta); return
    nombre = ruta.split("/")[-1]
    antes = SME.get_num_verts(m, 0)
    if antes <= OBJETIVO * 2:
        log("  %s ya reducida (%d vertices)" % (nombre, antes)); return
    dm = unreal.new_object(unreal.DynamicMesh)
    rl = unreal.GeometryScriptMeshReadLOD()
    rl.set_editor_property("lod_type", unreal.GeometryScriptLODType.SOURCE_MODEL)
    rl.set_editor_property("lod_index", 0)
    dm, oc = GS.copy_mesh_from_skeletal_mesh(m, dm, unreal.GeometryScriptCopyMeshFromAssetOptions(), rl)
    if oc != unreal.GeometryScriptOutcomePins.SUCCESS:
        err("%s: no se pudo leer la malla" % nombre); return
    log("  %s: %d vertices de origen, pesos de hueso=%s" % (nombre, dm.get_vertex_count(), dm.mesh_has_bone_weights()))
    dm.apply_simplify_to_vertex_count(OBJETIVO, unreal.GeometryScriptSimplifyMeshOptions())
    log("  %s: simplificada a %d vertices / %d triangulos" % (nombre, dm.get_vertex_count(), dm.get_triangle_count()))
    wl = unreal.GeometryScriptMeshWriteLOD()
    wl.set_editor_property("lod_index", 0)
    dm, oc = GS.copy_mesh_to_skeletal_mesh(dm, m, unreal.GeometryScriptCopyMeshToAssetOptions(), wl)
    if oc != unreal.GeometryScriptOutcomePins.SUCCESS:
        err("%s: no se pudo escribir la malla" % nombre); return
    despues = SME.get_num_verts(m, 0)
    log("  %s: %d -> %d vertices de render" % (nombre, antes, despues))
    if not 0 < despues < antes:
        err("%s: la reduccion no cambio la malla" % nombre); return
    save(m)


COMPA = "/Game/BackrUms/Companion/BP_Companion"


def companero():
    """El companero que te seguia era de antes del multijugador: ahora siempre hay 2 jugadores. Se destruye al empezar
    (en cada maquina), sin tocar los mapas donde esta colocado."""
    bp = unreal.load_asset(COMPA)
    ge = graph(bp, "EventGraph")
    reset_spawners()
    bpl = ge.find_event_node("ReceiveBeginPlay")
    if bpl is None:
        bpl = L.add_event_override(bp, "ReceiveBeginPlay", unreal.IntPoint(0, -600))
    sig = [P.get_owning_node(q) for q in P.list_connected_pins(then(bpl))]
    if any("DestroyActor" in n.get_name() or "DestroyActor" in str(L.get_node_title(n)) for n in sig):
        log("  el companero ya se destruye al empezar"); return
    de = call(ge, ACT + "K2_DestroyActor", bpl, 250, -200)
    insert_after(then(bpl), exec_in(de), then(de))
    compile_bp(bp); save(bp)
    log("  BP_Companion: DestroyActor al empezar")


def main():
    if SONDEO:
        try_block("sondeo", sondeo); return
    if "--companero" in sys.argv or "--todo" in sys.argv:
        try_block("companero", companero)
    if "--companero" not in sys.argv:
        for r in MALLAS:
            try_block("reducir " + r.split("/")[-1], lambda r=r: reducir(r))


def terminar():
    flush(OUT)
    if QUIT:
        unreal.SystemLibrary.execute_console_command(None, "QUIT_EDITOR")


try:
    main()
except Exception:
    err(traceback.format_exc())
terminar()
