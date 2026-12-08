# -*- coding: utf-8 -*-
# Restaura las mallas de Anakin (J1 / host) y Richard (J2 / cliente) en BP_FirstPersonCharacter.
# Las dos mallas pesan >100 MB y estan en .gitignore: si un PC las tiene ausentes y guarda el personaje, el editor
# borra las referencias y los jugadores se vuelven invisibles entre si. Este script las vuelve a poner.
#
# Requisito: Content/BackrUms/Characters/{Anakin,Richard}/.../SkeletalMeshes/*.uasset en disco (zip de Sebas).
# Editor completo:  UnrealEditor.exe BackrUrms.uproject "-ExecCmds=py Tools/yuri_cuerpos.py --quit"
import os, sys, importlib, traceback
import unreal
_T = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()), "Tools")
if _T not in sys.path:
    sys.path.append(_T)
import mp_lib; importlib.reload(mp_lib)
import yuri_lib; importlib.reload(yuri_lib)
from yuri_lib import *

OUT = os.path.join(LOGDIR, "cuerpos_log.txt")
QUIT = "--quit" in sys.argv

ANAKIN = "/Game/BackrUms/Characters/Anakin/Richard+choque__1_/SkeletalMeshes/Richard+choque__1_"
RICHARD = "/Game/BackrUms/Characters/Richard/richard+choque/SkeletalMeshes/richard+choque"
CH = "/Game/FirstPerson/Blueprints/BP_FirstPersonCharacter"


def main():
    for p in (ANAKIN, RICHARD):
        if not EAL.does_asset_exist(p) or unreal.load_asset(p) is None:
            err("falta la malla %s: no se guarda nada (extrae el zip de Anakin y Richard)" % p)
            return
    ch = unreal.load_asset(CH)
    sds = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
    BFL = unreal.SubobjectDataBlueprintFunctionLibrary
    comp = None
    for h in sds.k2_gather_subobject_data_for_blueprint(ch):
        d = BFL.get_data(h)
        if str(BFL.get_variable_name(d)) == "CuerpoTripo":
            comp = BFL.get_object(d)
    if comp is None:
        err("BP_FirstPersonCharacter no tiene CuerpoTripo"); return
    comp.set_editor_property("skeletal_mesh_asset", unreal.load_asset(ANAKIN))
    log("  CuerpoTripo por defecto = Anakin")
    # OnRep_IndicePersonaje: cada SetSkeletalMeshAsset va seguido del Set Anim Instance Class de su personaje
    g = graph(ch, "OnRep_IndicePersonaje")
    n_ok = 0
    for n in g.list_all_nodes():
        if "SetSkeletalMeshAsset" not in str(L.get_node_title(n)) and "SetSkeletalMeshAsset" not in n.get_name():
            continue
        sig = [P.get_owning_node(q) for q in P.list_connected_pins(then(n))]
        clase = " ".join(str(P.get_pin_value(q)) for s_ in sig for q in L.list_all_pins(s_))
        malla = ANAKIN if "Anakin" in clase else RICHARD if "Richard" in clase else None
        if malla is None:
            err("SetSkeletalMeshAsset sin personaje reconocible: %s" % clase); continue
        setv(pin(n, "NewMesh", IN_), malla + "." + malla.split("/")[-1])
        log("  %s -> %s" % (n.get_name(), malla.split("/")[-1])); n_ok += 1
    if n_ok != 2:
        err("se esperaban 2 SetSkeletalMeshAsset, hay %d" % n_ok)
    compile_bp(ch)
    save(ch)


try:
    try_block("cuerpos", main)
except Exception:
    err(traceback.format_exc())
finally:
    flush(OUT)
    if QUIT:
        unreal.SystemLibrary.execute_console_command(None, "QUIT_EDITOR")
