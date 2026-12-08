import sys, importlib
sys.path.append("C:/Users/sevic/Documents/Unreal Projects/BackrUrms 5.8/Tools")
import mp_lib; importlib.reload(mp_lib)
from mp_lib import *
OUT = "C:/Users/sevic/Documents/Unreal Projects/BackrUrms 5.8/Tools/mp_menu_probe.txt"
w = unreal.load_asset("/Game/BackrUms/Network/WBP_MenuConexion")

log("vars %s" % list(L.list_member_variable_names(w, False)))
ge = graph(w, "EventGraph")
names = ge.list_available_nodes([])
for s in names:
    sl = s.lower()
    if "onclicked" in sl or "clicked" in sl or "evento" in sl and "personaliz" in sl or "construct" in sl:
        log("AV: " + s)
flush(OUT)
