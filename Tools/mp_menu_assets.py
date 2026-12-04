# -*- coding: utf-8 -*-
# Crea los assets del menu de conexion por IP (no toca contenido existente).
import sys, importlib
sys.path.append("C:/Users/sevic/Documents/Unreal Projects/BackrUrms 5.8/Tools")
import mp_lib; importlib.reload(mp_lib)
from mp_lib import *
OUT = "C:/Users/sevic/Documents/Unreal Projects/BackrUrms 5.8/Tools/mp_menu_assets_log.txt"
DIR = "/Game/BackrUms/Network"
tools = unreal.AssetToolsHelpers.get_asset_tools()
if not EAL.does_directory_exist(DIR): EAL.make_directory(DIR)
def make_bp(name, parent):
    path = DIR + "/" + name
    if EAL.does_asset_exist(path):
        log("existe " + path); return unreal.load_asset(path)
    f = unreal.BlueprintFactory(); f.set_editor_property("parent_class", parent)
    a = tools.create_asset(name, DIR, unreal.Blueprint, f); log("creado %s" % a); return a
# Widget
wpath = DIR + "/WBP_MenuConexion"
if EAL.does_asset_exist(wpath): wbp = unreal.load_asset(wpath)
else:
    wf = unreal.WidgetBlueprintFactory(); wf.set_editor_property("parent_class", unreal.UserWidget)
    wbp = tools.create_asset("WBP_MenuConexion", DIR, unreal.WidgetBlueprint, wf); log("creado %s" % wbp)
save(wbp)
pc = make_bp("BP_MenuPlayerController", unreal.PlayerController)
gm = make_bp("BP_MenuGameMode", unreal.GameModeBase)
compile_bp(pc)
set_cdo(pc, {"show_mouse_cursor": True})
# graph del PC
ge = graph(pc, "EventGraph")
names = ge.list_available_nodes([])
cands = [s for s in names if "widget" in s.lower() and ("crear" in s.lower() or "create" in s.lower())]
log("candidatos CreateWidget: %s" % cands[:30])
ev = ge.find_event_node("ReceiveBeginPlay")
if ev is None:
    ev = L.add_event_override(pc, "ReceiveBeginPlay", unreal.Vector2D(0, 0))
log("BeginPlay node %s" % ev)
cw = None
for c in cands:
    if c.lower().endswith("crearwidget") or c.lower().endswith("createwidget") or c.lower().endswith("crear widget") or c.lower().endswith("create widget"):
        try:
            cw = ge.create_node_from_name(c, unreal.Vector2D(300, 0), [])
            if cw: log("CreateWidget via '%s' -> %s" % (c, cw)); break
        except Exception as e: log("fallo %s: %s" % (c, e))
if cw:
    log("pins CW: %s" % [str(P.get_pin_name(p)) for p in L.list_all_pins(cw)])
    setv(pin(cw, "Class", IN_), "/Game/BackrUms/Network/WBP_MenuConexion.WBP_MenuConexion_C")
    selfn = None
    try:
        selfn = ge.create_node_from_name([s for s in names if s.lower().endswith("self") or "referencia a sí mismo" in s.lower() or "getareferencetoself" in s.lower().replace(" ","")][0], unreal.Vector2D(100, 150), [])
    except Exception as e: log("self node fallo %s" % e)
    link(then(ev), exec_in(cw))
    if selfn: link(pin(selfn, "self", OUT_), pin(cw, "OwningPlayer", IN_))
    add = call(ge, "/Script/UMG.UserWidget:AddToViewport", cw, 350, 0)
    link(then(cw), exec_in(add)); link(pin(cw, "ReturnValue", OUT_), pin(add, "self", IN_))
    im = call(ge, "/Script/UMG.WidgetBlueprintLibrary:SetInputMode_UIOnlyEx", cw, 650, 0)
    link(then(add), exec_in(im)); link(pin(cw, "ReturnValue", OUT_), pin(im, "InWidgetToFocus", IN_))
    if selfn: link(pin(selfn, "self", OUT_), pin(im, "PlayerController", IN_))
else:
    err("no pude crear el nodo CreateWidget; candidatos: %s" % cands)
compile_bp(pc)
set_cdo(gm, {"player_controller_class": pc.generated_class(), "default_pawn_class": None})
compile_bp(gm)
for a in [pc, gm]: save(a)
# Mapa de menu
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
mpath = "/Game/BackrUms/Maps/LVL_Menu"
if not EAL.does_asset_exist(mpath):
    log("new_level %s" % les.new_level(mpath))
else:
    les.load_level(mpath)
world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
ws = world.get_world_settings()
ws.set_editor_property("default_game_mode", gm.generated_class())
log("WS GameMode = %s" % ws.get_editor_property("default_game_mode"))
log("save level %s" % les.save_current_level())
flush(OUT)
unreal.log("[MP] menu assets terminado, errores=%d" % len(ERRORS))
