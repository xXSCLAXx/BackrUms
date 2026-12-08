# -*- coding: utf-8 -*-
# Fase 2: Kharisiri y Jukumari, director de criaturas y sonido de tension.
# Editor completo:  UnrealEditor.exe BackrUrms.uproject "-ExecCmds=py Tools/yuri_criaturas.py <pasos> --quit"
# Pasos: --modelos (importa .glb y reasigna animaciones), --audio (importa sonidos), --bps (Blueprints).
# Sin pasos = todos. Se puede reaplicar.
import os, sys, importlib, traceback
import unreal
_T = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()), "Tools")
if _T not in sys.path:
    sys.path.append(_T)
import mp_lib; importlib.reload(mp_lib)
import yuri_lib; importlib.reload(yuri_lib)
from yuri_lib import *
import yuri_criaturas_bps; importlib.reload(yuri_criaturas_bps)

OUT = os.path.join(LOGDIR, "criaturas_log.txt")
QUIT = "--quit" in sys.argv
PASOS = [a[2:] for a in sys.argv if a.startswith("--") and a != "--quit"]

CHARS = "/Game/BackrUms/Characters/"
KH_DIR = CHARS + "Kharisiri"
JU_DIR = CHARS + "Jukumari"
AUD = "/Game/BackrUms/Audio/Fase2"
RTG = CHARS + "Retarget/RTG_Mannequin_a_Tripo"
MANNY = "/Game/Characters/Mannequins/Meshes/SKM_Manny_Simple"
ABP_SRC = "/Game/Characters/Mannequins/Anims/Unarmed/ABP_Unarmed"
REC = os.path.join(TOOLS, "recursos_criaturas")
REC_AUD = os.path.join(TOOLS, "recursos_audio")
EAL_ = unreal.EditorAssetLibrary
AR = unreal.AssetRegistryHelpers.get_asset_registry()


def quiere(p):
    return not PASOS or p in PASOS


def assets_en(carpeta, clase=None):
    r = []
    for a in AR.get_assets_by_path(carpeta, recursive=True):
        if clase is None or str(a.asset_class_path.asset_name) == clase:
            r.append(str(a.package_name))
    return sorted(r)


def importar_glb(archivo, destino):
    if assets_en(destino, "SkeletalMesh"):
        log("  ya importado: " + destino)
        return
    t = unreal.AssetImportTask()
    t.set_editor_property("filename", archivo)
    t.set_editor_property("destination_path", destino)
    t.set_editor_property("automated", True)
    t.set_editor_property("save", True)
    t.set_editor_property("replace_existing", True)
    at.import_asset_tasks([t])
    log("  importados (%s): %s" % (os.path.basename(archivo), list(t.get_editor_property("imported_object_paths"))))


def modelos():
    importar_glb(os.path.join(REC, "Kharisiri.glb"), KH_DIR)
    importar_glb(os.path.join(REC, "Jukumari.glb"), JU_DIR)
    for d in (KH_DIR, JU_DIR):
        for c in ("SkeletalMesh", "Skeleton", "AnimSequence", "PhysicsAsset"):
            log("  %s %s: %s" % (d.split("/")[-1], c, assets_en(d, c)))
    sk = assets_en(KH_DIR, "SkeletalMesh")
    if not sk:
        err("no hay malla del Kharisiri")
        return
    destino = KH_DIR + "/Animaciones"
    if assets_en(destino, "AnimBlueprint"):
        log("  animaciones del Kharisiri ya reasignadas")
        return
    src = [AR.get_asset_by_object_path(ABP_SRC + ".ABP_Unarmed")]
    res = unreal.IKRetargetBatchOperation.duplicate_and_retarget(
        src, unreal.load_asset(MANNY), unreal.load_asset(sk[0]), unreal.load_asset(RTG),
        search="", replace="", prefix="", suffix="_Kharisiri", target_path=destino, use_source_path=False,
        include_referenced_assets=True, overwrite_existing_files=False)
    log("  reasignadas: %s" % [str(a.package_name) for a in res])
    EAL_.save_directory(KH_DIR, only_if_is_dirty=True, recursive=True)


SONIDOS = [  # (archivo relativo a recursos_audio, nombre del asset, bucle)
    ("generados/A_Latido.wav", "A_Latido", True),
    ("generados/A_Susurro.wav", "A_Susurro", False),
    ("generados/A_Retumbe.wav", "A_Retumbe", False),
    ("generados/A_AmbienteMenu.wav", "A_AmbienteMenu", True),
    ("generados/A_ClicLinterna.wav", "A_ClicLinterna", False),
    ("generados/A_Pila.wav", "A_Pila", False),
    ("generados/A_Casillero.wav", "A_Casillero", False),
    ("generados/A_PisadaPesada.wav", "A_PisadaPesada", False),
    ("cc0/rugido_trazzz123.wav", "A_Rugido", False),
    ("cc0/persecucion_horror_cliche.mp3", "A_MusicaPersecucion", True),
    ("cc0/pasos_tinyworlds_stone01.ogg", "A_PasoPiedra", False),
    ("cc0/pasos_tinyworlds_wood01.ogg", "A_PasoMadera1", False),
    ("cc0/pasos_tinyworlds_wood02.ogg", "A_PasoMadera2", False),
    ("cc0/pasos_tinyworlds_wood03.ogg", "A_PasoMadera3", False),
]


def audio():
    for rel, nombre, bucle in SONIDOS:
        ruta = AUD + "/" + nombre
        if not EAL_.does_asset_exist(ruta):
            t = unreal.AssetImportTask()
            t.set_editor_property("filename", os.path.join(REC_AUD, rel))
            t.set_editor_property("destination_path", AUD)
            t.set_editor_property("destination_name", nombre)
            t.set_editor_property("automated", True)
            t.set_editor_property("save", False)
            t.set_editor_property("replace_existing", True)
            at.import_asset_tasks([t])
        s = unreal.load_asset(ruta)
        if s is None:
            err("no se importo " + rel)
            continue
        s.set_editor_property("looping", bucle)
        log("  sonido %s %.2f s bucle=%s" % (nombre, s.get_editor_property("duration"), bucle))
        EAL_.save_loaded_asset(s, only_if_is_dirty=False)


from yuri_criaturas_bps import construir  # noqa: E402  (logica de las criaturas, en su propio archivo)


def main():
    if quiere("modelos"):
        try_block("modelos", modelos)
    if quiere("audio"):
        try_block("audio", audio)
    if quiere("bps"):
        try_block("blueprints", construir)


try:
    main()
except Exception:
    err(traceback.format_exc())
finally:
    flush(OUT)
    if QUIT:
        unreal.SystemLibrary.execute_console_command(None, "QUIT_EDITOR")
