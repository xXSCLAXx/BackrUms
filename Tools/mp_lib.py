# -*- coding: utf-8 -*-
# Utilidades comunes para los scripts de multijugador (mp_*.py)
import unreal
L = unreal.BlueprintEditorLibrary
G = unreal.BlueprintGraphEditor
P = unreal.BlueprintGraphPinLibrary
EAL = unreal.EditorAssetLibrary
IN_ = unreal.EdGraphPinDirection.EGPD_INPUT
OUT_ = unreal.EdGraphPinDirection.EGPD_OUTPUT
LOG = []
ERRORS = []
def log(m):
    LOG.append(str(m)); unreal.log("[MP] " + str(m))
def err(m):
    ERRORS.append(str(m)); LOG.append("ERROR: " + str(m)); unreal.log_warning("[MP] ERROR " + str(m))
def flush(path):
    open(path, "w", encoding="utf-8").write("\n".join(LOG + ["", "ERRORS: %d" % len(ERRORS)] + ERRORS))

def graph(bp, name):
    for g in L.list_graphs(bp):
        if g.get_name() == name:
            return G.get_graph_editor(g)
    err("graph %s not found in %s" % (name, bp.get_name())); return None
def node(ge, name):
    for n in ge.list_all_nodes():
        if n.get_name() == name: return n
    err("node %s not found" % name); return None
def nodes_by_title(ge, sub):
    return [n for n in ge.list_all_nodes() if sub.lower() in L.get_node_title(n).lower()]
def pin(n, name, direction=None):
    if n is None:
        err("pin %s on None node" % name); return None
    for p in L.list_all_pins(n):
        if str(P.get_pin_name(p)) == name and (direction is None or P.get_pin_direction(p) == direction):
            return p
    err("pin %s not found on %s (%s)" % (name, n.get_name(), [str(P.get_pin_name(p)) for p in L.list_all_pins(n)]))
    return None
def exec_in(n): return pin(n, "execute", IN_)
def then(n, name="then"): return pin(n, name, OUT_)
def link(a, b):
    if a is None or b is None:
        err("link with None pin"); return False
    ok = P.try_create_connection(a, b)
    if not ok: err("could not link %s.%s -> %s.%s" % (P.get_owning_node(a).get_name(), P.get_pin_name(a), P.get_owning_node(b).get_name(), P.get_pin_name(b)))
    return ok
def unlink(a, b):
    if a is None or b is None: err("unlink None"); return False
    return P.break_single_pin_link(a, b)
def setv(p, v):
    if p is None: err("setv None"); return
    if not P.set_pin_value(p, v): err("set_pin_value failed %s=%s" % (P.get_pin_name(p), v))
def place(n, ref, dx, dy):
    try:
        x, y = ref.get_node_pos() if hasattr(ref, 'get_node_pos') else (0, 0)
        n.set_node_pos(int(x + dx), int(y + dy))
    except Exception:
        try:
            pos = ref.get_node_pos(); n.set_node_pos(unreal.Vector2D(pos.x + dx, pos.y + dy))
        except Exception as e:
            pass
def call(ge, path, ref=None, dx=0, dy=0):
    n = ge.add_call_function_node(path)
    if n is None: err("add_call_function_node failed: " + path); return None
    if ref is not None: place(n, ref, dx, dy)
    return n
def branch(ge, ref=None, dx=0, dy=0):
    n = ge.add_branch_node()
    if ref is not None: place(n, ref, dx, dy)
    return n
def auth_branch(ge, ref=None, dx=0, dy=0):
    """Branch con condición HasAuthority (self)."""
    b = branch(ge, ref, dx, dy)
    h = call(ge, "/Script/Engine.Actor:HasAuthority", ref, dx, dy + 140)
    link(pin(h, "ReturnValue", OUT_), pin(b, "Condition", IN_))
    return b
def standalone_branch(ge, ref=None, dx=0, dy=0):
    b = branch(ge, ref, dx, dy)
    s = call(ge, "/Script/Engine.KismetSystemLibrary:IsStandalone", ref, dx, dy + 140)
    link(pin(s, "ReturnValue", OUT_), pin(b, "Condition", IN_))
    return b
def insert_after(out_pin, first_in, last_out=None):
    """Inserta una cadena entre out_pin y lo que estaba conectado a out_pin."""
    targets = list(P.list_connected_pins(out_pin))
    P.break_pin_links(out_pin)
    link(out_pin, first_in)
    if last_out is not None:
        for t in targets: link(last_out, t)
    return targets
def set_cdo(bp, props):
    cdo = unreal.get_default_object(bp.generated_class())
    for k, v in props.items():
        try:
            cdo.set_editor_property(k, v); log("  CDO %s.%s = %s" % (bp.get_name(), k, v))
        except Exception as e: err("CDO %s.%s: %s" % (bp.get_name(), k, e))
def set_rep(bp, var, mode):
    try:
        L.set_blueprint_variable_replication(bp, var, mode); log("  rep %s.%s = %s" % (bp.get_name(), var, mode))
    except Exception as e: err("rep %s.%s: %s" % (bp.get_name(), var, e))
def compile_bp(bp):
    try: L.compile_blueprint(bp)
    except Exception as e: err("compile %s: %s" % (bp.get_name(), e))
    bad = []
    for g in L.list_graphs(bp):
        try:
            ge = G.get_graph_editor(g)
            for n in ge.list_nodes_with_errors():
                bad.append("%s/%s: %s" % (g.get_name(), L.get_node_title(n).replace('\n', ' '), getattr(n, 'error_msg', '')))
        except Exception as e:
            pass
    if bad: err("compile errors in %s: %s" % (bp.get_name(), bad))
    else: log("  compiled OK: " + bp.get_name())
def save(asset):
    if not EAL.save_loaded_asset(asset, False): err("save failed " + asset.get_name())
    else: log("  saved " + asset.get_path_name())
