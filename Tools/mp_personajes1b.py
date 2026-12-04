import sys, importlib, uuid
sys.path.append("C:/Users/sevic/Documents/Unreal Projects/BackrUrms 5.8/Tools")
import mp_lib; importlib.reload(mp_lib)
from mp_lib import *
OUT = "C:/Users/sevic/Documents/Unreal Projects/BackrUrms 5.8/Tools/mp_personajes1b_log.txt"
fpc = unreal.load_asset("/Game/FirstPerson/Blueprints/BP_FirstPersonCharacter")
ge = graph(fpc, "EventGraph")
for n in ge.list_all_nodes():
    t = L.get_node_title(n).split("\n")[0]
    if t in ("E", "Crouch", "Delay", "UnCrouch"):
        log("%s: %s" % (t, [(str(P.get_pin_name(p)), [L.get_node_title(P.get_owning_node(c)).split("\n")[0] for c in P.list_connected_pins(p)]) for p in L.list_all_pins(n)]))
compile_bp(fpc); save(fpc)
for p in ["/Game/BackrUms/Characters/Retarget/ABP_Anakin_Retarget", "/Game/BackrUms/Characters/Retarget/ABP_Richard_Retarget"]:
    a = unreal.load_asset(p); compile_bp(a); save(a)
cls = unreal.AnimGraphNode_RetargetPoseFromMesh.static_class().get_path_name()
log("class path %s" % cls)
st = unreal.AnimNode_RetargetPoseFromMesh()
log("struct props: %s" % [x for x in dir(st) if not x.startswith('_')])
RTG = "/Game/BackrUms/Characters/Retarget/RTG_Mannequin_a_Tripo.RTG_Mannequin_a_Tripo"
t = ('Begin Object Class=%s Name="AnimGraphNode_RetargetPoseFromMesh_0"\r\n'
     '   Node=(bUseAttachedParent=True,IKRetargeterAsset="/Script/IKRig.IKRetargeter\'%s\'")\r\n'
     '   NodePosX=-450\r\n   NodePosY=0\r\n   NodeGuid=%s\r\n'
     'End Object\r\n') % (cls, RTG, uuid.uuid4().hex.upper())
open("C:/Users/sevic/Documents/Unreal Projects/BackrUrms 5.8/Tools/mp_retarget_node.t3d", "w", encoding="ascii", newline="").write(t)
flush(OUT)
unreal.log("[MP] personajes1b terminado, errores=%d" % len(ERRORS))
