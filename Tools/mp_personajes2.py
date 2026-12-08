# -*- coding: utf-8 -*-
# Paso 2: retarget por lotes del ABP del template (ABP_Unarmed + anims) a Anakin y Richard,
# y asignacion por jugador en BP_FirstPersonCharacter (host = Anakin, cliente = Richard).
import sys, importlib
sys.path.append("C:/Users/sevic/Documents/Unreal Projects/BackrUrms 5.8/Tools")
import mp_lib; importlib.reload(mp_lib)
from mp_lib import *
OUT = "C:/Users/sevic/Documents/Unreal Projects/BackrUrms 5.8/Tools/mp_personajes2_log.txt"
MANNY = "/Game/Characters/Mannequins/Meshes/SKM_Manny_Simple"
ANAKIN = "/Game/BackrUms/Characters/Anakin/Richard+choque__1_/SkeletalMeshes/Richard+choque__1_"
RICHARD = "/Game/BackrUms/Characters/Richard/richard+choque/SkeletalMeshes/richard+choque"
RTG = "/Game/BackrUms/Characters/Retarget/RTG_Mannequin_a_Tripo"
ABP_SRC = "/Game/Characters/Mannequins/Anims/Unarmed/ABP_Unarmed"
STEP = sys.argv[1] if len(sys.argv) > 1 else "all"
def try_block(name, fn):
    log("== " + name)
    try: return fn()
    except Exception as e:
        import traceback; err("%s: %s\n%s" % (name, e, traceback.format_exc()))
BO = unreal.IKRetargetBatchOperation
log("DOC duplicate_and_retarget: %s" % BO.duplicate_and_retarget.__doc__)
ar = unreal.AssetRegistryHelpers.get_asset_registry()
def retarget(suffix, target):
    folder = "/Game/BackrUms/Characters/Retarget/" + suffix.strip("_")
    expected = folder + "/ABP_Unarmed" + suffix
    if EAL.does_asset_exist(expected):
        log("  ya existe " + expected); return expected
    src = [ar.get_asset_by_object_path(ABP_SRC + ".ABP_Unarmed")]
    res = BO.duplicate_and_retarget(src, unreal.load_asset(MANNY), unreal.load_asset(target), unreal.load_asset(RTG), search="", replace="", prefix="", suffix=suffix, target_path=folder, use_source_path=False, include_referenced_assets=True, overwrite_existing_files=False)
    names = [str(a.package_name) for a in res]
    log("  creados (%d): %s" % (len(names), names))
    abp = [n for n in names if "ABP_Unarmed" in n]
    return abp[0] if abp else None
abp_paths = {}
if STEP in ("all", "retarget"):
    abp_paths["A"] = try_block("retarget Anakin", lambda: retarget("_Anakin", ANAKIN))
    abp_paths["R"] = try_block("retarget Richard", lambda: retarget("_Richard", RICHARD))
    log("ABPs: %s" % abp_paths)
    EAL.save_directory("/Game/BackrUms/Characters/Retarget", only_if_is_dirty=True, recursive=True)
flush(OUT)
unreal.log("[MP] personajes2 terminado, errores=%d" % len(ERRORS))
