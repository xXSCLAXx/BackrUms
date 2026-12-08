# -*- coding: utf-8 -*-
# Ayudantes compartidos por los scripts yuri_fase*.py (grafos de Blueprint, UMG con el estilo de la landing).
# Se copian de yuri_menus.py (que se aplica una sola vez y no se importa) y se amplian con un pequeno
# "constructor de expresiones" para escribir la logica de juego sin repetir nodos a mano.
import os, traceback
import unreal
from mp_lib import *

TOOLS = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()), "Tools")
LOGDIR = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir()), "YuriTools")
os.makedirs(LOGDIR, exist_ok=True)

UI = "/Game/BackrUms/UI/"
UIT = UI + "Texturas"
NET = "/Game/BackrUms/Network/"
BP = "/Game/BackrUms/Blueprints/"
FPC = "/Game/FirstPerson/Blueprints/"
KS = "/Script/Engine.KismetSystemLibrary:"
KM = "/Script/Engine.KismetMathLibrary:"
KT = "/Script/Engine.KismetTextLibrary:"
KSTR = "/Script/Engine.KismetStringLibrary:"
KA = "/Script/Engine.KismetArrayLibrary:"
GS = "/Script/Engine.GameplayStatics:"
WBL = "/Script/UMG.WidgetBlueprintLibrary:"
UW = "/Script/UMG.UserWidget:"
WG = "/Script/UMG.Widget:"
ACT = "/Script/Engine.Actor:"
PAWN = "/Script/Engine.Pawn:"
CTRL = "/Script/Engine.Controller:"
SLOT = "Ajustes"
CH_PATH = FPC + "BP_FirstPersonCharacter"
CH_C = CH_PATH + ".BP_FirstPersonCharacter_C"
AJ_C = UI + "BP_Ajustes.BP_Ajustes_C"

at = unreal.AssetToolsHelpers.get_asset_tools()


# ----------------------------------------------------------------------------------------------- colores
def srgb(h, a=1.0):
    h = h.lstrip("#")
    def lin(c):
        c = int(c, 16) / 255.0
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    return unreal.LinearColor(lin(h[0:2]), lin(h[2:4]), lin(h[4:6]), a)


NEGRO = unreal.LinearColor(0, 0, 0, 1)
HUESO = srgb("efe9df")
CENIZA = srgb("a59e96")
CARMESI = srgb("d21f2b")
VINO = srgb("5a0b13")
TRANSP = unreal.LinearColor(0, 0, 0, 0)


# ----------------------------------------------------------------------------------------------- grafos
def try_block(name, fn):
    log("== " + name)
    try:
        return fn()
    except Exception as e:
        err("%s: %s\n%s" % (name, e, traceback.format_exc()))


def spawn_node(ge, menu_name, ref=None, dx=0, dy=0):
    n = ge.create_node_from_name(menu_name, unreal.Vector2D(0, 0), [])
    if n is None:
        err("no se pudo crear nodo '%s'" % menu_name)
        return None
    if ref is not None:
        place(n, ref, dx, dy)
    return n


_SPAWNERS = {}


def find_spawner(ge, *parts, last=None):
    """Nodo de la paleta cuyo nombre contenga todas las partes (sin mayusculas ni espacios)."""
    key = id(ge.get_graph()) if hasattr(ge, "get_graph") else id(ge)
    if key not in _SPAWNERS:
        _SPAWNERS[key] = list(ge.list_available_nodes([]))
    want = [p.lower().replace(" ", "") for p in parts]
    c = [x for x in _SPAWNERS[key] if all(w in x.lower().replace(" ", "") for w in want)]
    if last is not None:
        c = [x for x in c if x.split("|")[-1].lower().replace(" ", "") == last.lower()]
    if not c:
        err("spawner %s no encontrado" % (parts,))
        return None
    if len(c) > 1:
        log("  spawner %s -> %s (de %s)" % (parts, c[0], c[:4]))
    return c[0]


def reset_spawners():
    _SPAWNERS.clear()


def spawn_find(ge, ref, dx, dy, *parts, last=None):
    name = find_spawner(ge, *parts, last=last)
    return spawn_node(ge, name, ref, dx, dy) if name else None


def pin_like(n, sub, direction=IN_):
    if n is None:
        err("pin_like %s en None" % sub); return None
    for p in L.list_all_pins(n):
        if sub.lower() in str(P.get_pin_name(p)).lower() and P.get_pin_direction(p) == direction:
            return p
    err("pin ~%s no encontrado en %s: %s" % (sub, L.get_node_title(n), [str(P.get_pin_name(p)) for p in L.list_all_pins(n)]))
    return None


def out_obj(n):
    """Primer pin de salida de datos (casts / getters externos)."""
    for p in L.list_all_pins(n):
        if P.get_pin_direction(p) == OUT_ and str(P.get_pin_name(p)) not in ("then", "CastFailed", "execute"):
            return p
    err("sin salida de objeto en %s" % L.get_node_title(n))


def has_pin(n, name):
    return any(str(P.get_pin_name(p)) == name for p in L.list_all_pins(n))


def ret(n):
    return pin(n, "ReturnValue", OUT_)


def entry_of(ge):
    return [n for n in ge.list_all_nodes() if n.get_class().get_name() == "K2Node_FunctionEntry"][0]


def self_pin(ge, ref, dx=0, dy=0):
    n = spawn_find(ge, ref, dx, dy, "referenciaasímismo")
    return pin(n, "self", OUT_) if n else None


def getv(ge, var, ref, dx=0, dy=0):
    g = ge.add_get_member_variable_node(var); place(g, ref, dx, dy)
    return pin(g, var, OUT_)


def setvar(ge, var, ref, dx=0, dy=0, value=None, src=None):
    s = ge.add_set_member_variable_node(var); place(s, ref, dx, dy)
    if value is not None:
        setv(pin(s, var, IN_), value)
    if src is not None:
        link(src, pin(s, var, IN_))
    return s


def seq(first_out, nodes):
    """first_out (pin o lista de pines) -> nodes[0] -> nodes[1] ...; devuelve el ultimo nodo."""
    prevs = first_out if isinstance(first_out, list) else [first_out]
    for n in nodes:
        for p_ in prevs:
            link(p_, exec_in(n))
        prevs = [then(n)]
    return nodes[-1] if nodes else None


def es_pin(v):
    return not isinstance(v, (str, int, float, bool)) and v is not None


def conecta(n, nombre, v):
    """Conecta un pin (si v es pin) o pone un valor literal."""
    p = pin(n, nombre, IN_) if has_pin(n, nombre) else pin_like(n, nombre)
    if p is None:
        return
    if es_pin(v):
        link(v, p)
    else:
        if isinstance(v, bool):
            v = "true" if v else "false"
        setv(p, str(v))


class Expr:
    """Constructor de expresiones puras: cada metodo crea un nodo y devuelve su pin de salida.
    Coloca los nodos en una cuadricula a partir de 'ref' para que el grafo sea legible."""
    def __init__(self, ge, ref, x=0, y=400):
        self.ge, self.ref, self.x0, self.y0, self.k = ge, ref, x, y, 0

    def _pos(self):
        self.k += 1
        return self.x0 + (self.k % 12) * 190, self.y0 + (self.k // 12) * 130

    def f(_e, path, **ins):          # '_e' y no 'self': 'self' es tambien el nombre del pin de destino
        dx, dy = _e._pos()
        n = call(_e.ge, path if ":" in path else KM + path, _e.ref, dx, dy)
        for k, v in ins.items():
            conecta(n, k, v)
        return n

    def r(_e, path, **ins):
        return ret(_e.f(path, **ins))

    def var(self, name):
        dx, dy = self._pos()
        return getv(self.ge, name, self.ref, dx, dy)

    # aritmetica (double)
    def add(self, a, b): return self.r("Add_DoubleDouble", A=a, B=b)
    def sub(self, a, b): return self.r("Subtract_DoubleDouble", A=a, B=b)
    def mul(self, a, b): return self.r("Multiply_DoubleDouble", A=a, B=b)
    def clamp(self, v, lo, hi): return self.r("FClamp", Value=v, Min=lo, Max=hi)
    def fmax(self, a, b): return self.r("FMax", A=a, B=b)
    def fmin(self, a, b): return self.r("FMin", A=a, B=b)
    def gt(self, a, b): return self.r("Greater_DoubleDouble", A=a, B=b)
    def lt(self, a, b): return self.r("Less_DoubleDouble", A=a, B=b)
    def ge_(self, a, b): return self.r("GreaterEqual_DoubleDouble", A=a, B=b)
    def le(self, a, b): return self.r("LessEqual_DoubleDouble", A=a, B=b)
    def sel(self, a, b, pick_a): return self.r("SelectFloat", A=a, B=b, bPickA=pick_a)
    def sels(self, a, b, pick_a): return self.r("SelectString", A=a, B=b, bPickA=pick_a)
    def cat(self, *partes):
        acc = partes[0]
        for p_ in partes[1:]:
            acc = self.r(KSTR + "Concat_StrStr", A=acc, B=p_)
        return acc
    def rand(self): return self.r("RandomFloat")
    def vsize(self, v): return self.r("VSize", A=v)
    def dist(self, a, b): return self.vsize(self.r("Subtract_VectorVector", A=a, B=b))
    # logica
    def and_(self, a, b): return self.r("BooleanAND", A=a, B=b)
    def or_(self, a, b): return self.r("BooleanOR", A=a, B=b)
    def not_(self, a): return self.r("Not_PreBool", A=a)
    def eqi(self, a, b): return self.r("EqualEqual_IntInt", A=a, B=b)
    def valid(self, o): return self.r(KS + "IsValid", Object=o)
    # dificultad: valor segun Dif (0 facil, 1 normal, 2 dificil)
    def por_dif(self, dif, facil, normal, dificil):
        return self.sel(facil, self.sel(dificil, normal, self.eqi(dif, 2)), self.eqi(dif, 0))


def timer(ge, fn_name, ref, dx, dy, time=0.1, loop=False, obj=None):
    t = call(ge, KS + "K2_SetTimer", ref, dx, dy)
    setv(pin(t, "FunctionName", IN_), fn_name)
    setv(pin(t, "Time", IN_), str(time))
    if loop:
        setv(pin(t, "bLooping", IN_), "true")
    link(obj if obj is not None else self_pin(ge, ref, dx - 150, dy + 200), pin(t, "Object", IN_))
    return t


def leer_dificultad(ge, ref, dx, dy, var="Dif"):
    """LoadGameFromSlot('Ajustes') -> Cast BP_Ajustes -> Set var = Dificultad (si no hay archivo: 1).
    Devuelve (primer nodo, [salidas exec]). Necesita la variable int 'var' en el Blueprint."""
    ld = call(ge, GS + "LoadGameFromSlot", ref, dx, dy); setv(pin(ld, "SlotName", IN_), SLOT); setv(pin(ld, "UserIndex", IN_), "0")
    cst = spawn_find(ge, ref, dx + 300, dy, "casting", "castto", "BP_Ajustes", last="CastToBP_Ajustes")
    link(then(ld), exec_in(cst)); link(ret(ld), pin_like(cst, "Object"))
    g = spawn_find(ge, ref, dx + 600, dy + 200, "Dificultad", "Obtener", "BPAjustes")
    link(out_obj(cst), pin(g, "self", IN_))
    s1 = setvar(ge, var, ref, dx + 800, dy, src=out_obj(g)); link(then(cst), exec_in(s1))
    s2 = setvar(ge, var, ref, dx + 800, dy + 250, value="1"); link(pin(cst, "CastFailed", OUT_), exec_in(s2))
    return ld, [then(s1), then(s2)]


def evento_custom(ge, nombre, ref, dx, dy):
    ev = ge.add_custom_event_node(nombre); place(ev, ref, dx, dy)
    return ev


def add_var(bp, name, tipo, default=None):
    if isinstance(tipo, str):
        t = {"real": L.get_basic_type_by_name("real"), "bool": L.get_basic_type_by_name("bool"),
             "int": L.get_basic_type_by_name("int"), "string": L.get_basic_type_by_name("string")}[tipo]
    else:
        t = tipo        # EdGraphPinType ya hecho (p. ej. obj_type(clase)); no se puede usar como clave de dict
    L.add_member_variable(bp, name, t)
    return default


def obj_type(cls):
    return L.get_object_reference_type(cls)


# ----------------------------------------------------------------------------------------------- componentes
SDS = None


def add_component(bp, cls, nombre, parent_name=None):
    """Anade un componente a un Blueprint (opcionalmente bajo otro componente) y devuelve su plantilla."""
    global SDS
    if SDS is None:
        SDS = unreal.get_engine_subsystem(unreal.SubobjectDataSubsystem)
    BFL = unreal.SubobjectDataBlueprintFunctionLibrary
    hs = SDS.k2_gather_subobject_data_for_blueprint(bp)
    parent = hs[0]
    if parent_name:
        for h in hs:
            d = BFL.get_data(h)
            if str(BFL.get_variable_name(d)) == parent_name:
                parent = h
                break
        else:
            err("componente padre %s no encontrado" % parent_name)
    else:
        # raiz de escena si existe
        for h in hs:
            d = BFL.get_data(h)
            if BFL.is_root_component(d):
                parent = h
                break
    params = unreal.AddNewSubobjectParams(parent_handle=parent, new_class=cls, blueprint_context=bp)
    h, fail = SDS.add_new_subobject(params)
    if not BFL.is_handle_valid(h):
        err("no se pudo anadir %s a %s: %s" % (nombre, bp.get_name(), fail)); return None
    SDS.rename_subobject_member_variable(bp, h, unreal.Name(nombre))
    return BFL.get_object(BFL.get_data(h))


# ----------------------------------------------------------------------------------------------- recursos
def importar(archivo, destino):
    t = unreal.AssetImportTask()
    t.set_editor_property("filename", archivo)
    t.set_editor_property("destination_path", destino)
    t.set_editor_property("automated", True)
    t.set_editor_property("save", False)
    t.set_editor_property("replace_existing", True)
    at.import_asset_tasks([t])
    objs = [unreal.load_asset(p) for p in t.get_editor_property("imported_object_paths")]
    if not objs:
        err("no se importo " + archivo)
    return objs


def textura_ui(archivo, destino=UIT):
    o = importar(archivo, destino)
    if not o:
        return None
    t = o[0]
    t.set_editor_property("lod_group", unreal.TextureGroup.TEXTUREGROUP_UI)
    t.set_editor_property("mip_gen_settings", unreal.TextureMipGenSettings.TMGS_NO_MIPMAPS)
    t.set_editor_property("never_stream", True)
    if archivo.endswith(".png"):
        t.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_EDITOR_ICON)
    return t


# ----------------------------------------------------------------------------------------------- estilos UMG
FONTS = {}


def cargar_fuentes():
    for n in ("F_BigShoulders", "F_Archivo"):
        FONTS[n] = unreal.load_asset(UI + "Fuentes/" + n)
        if FONTS[n] is None:
            err("fuente %s no encontrada" % n)


def F(fuente, cara, tam, esp=0):
    fi = unreal.SlateFontInfo()
    fi.set_editor_property("font_object", FONTS[fuente])
    fi.set_editor_property("typeface_font_name", cara)
    fi.set_editor_property("size", tam)
    fi.set_editor_property("letter_spacing", esp)
    return fi


def estilo_texto(tb, texto=None, fuente=("F_Archivo", "Medium", 20), color=HUESO, esp=0, centro=False, wrap=0, sombra=True):
    if texto is not None:
        tb.set_editor_property("text", unreal.Text(texto))
    tb.set_editor_property("font", F(fuente[0], fuente[1], fuente[2], esp))
    tb.set_editor_property("color_and_opacity", unreal.SlateColor(color))
    tb.set_editor_property("justification", unreal.TextJustify.CENTER if centro else unreal.TextJustify.LEFT)
    if wrap:
        tb.set_editor_property("wrap_text_at", float(wrap))
        tb.set_editor_property("auto_wrap_text", False)
    if sombra:
        tb.set_editor_property("shadow_offset", unreal.Vector2D(0, 2))
        tb.set_editor_property("shadow_color_and_opacity", unreal.LinearColor(0, 0, 0, 0.75))


def caja(fill, borde=None, ancho=2.0):
    b = unreal.SlateBrush()
    b.set_editor_property("draw_as", unreal.SlateBrushDrawType.ROUNDED_BOX)
    b.set_editor_property("tint_color", unreal.SlateColor(fill))
    o = b.get_editor_property("outline_settings")
    o.set_editor_property("color", unreal.SlateColor(borde if borde is not None else TRANSP))
    o.set_editor_property("width", ancho if borde is not None else 0.0)
    o.set_editor_property("corner_radii", unreal.Vector4(0, 0, 0, 0))
    o.set_editor_property("rounding_type", unreal.SlateBrushRoundingType.FIXED_RADIUS)
    b.set_editor_property("outline_settings", o)
    return b


def estilo_boton(btn, label, texto, tam=30, centro=False, marco=False):
    st = btn.get_editor_property("widget_style")
    st.set_editor_property("normal", caja(unreal.LinearColor(0, 0, 0, 0.35) if marco else TRANSP, CENIZA if marco else None, 1.0))
    st.set_editor_property("hovered", caja(unreal.LinearColor(VINO.r, VINO.g, VINO.b, 0.8), CARMESI, 2.0))
    st.set_editor_property("pressed", caja(unreal.LinearColor(CARMESI.r, CARMESI.g, CARMESI.b, 0.9), CARMESI, 2.0))
    st.set_editor_property("disabled", caja(TRANSP))
    st.set_editor_property("normal_padding", unreal.Margin(0, 0, 0, 0))
    st.set_editor_property("pressed_padding", unreal.Margin(0, 0, 0, 0))
    btn.set_editor_property("widget_style", st)
    btn.set_editor_property("background_color", unreal.LinearColor(1, 1, 1, 1))
    if label is not None:
        estilo_texto(label, texto, ("F_BigShoulders", "Bold", tam), HUESO, 70, centro, sombra=False)
        s = label.get_editor_property("slot")
        if s:
            s.set_editor_property("padding", unreal.Margin(22, 6, 22, 6))
            s.set_editor_property("horizontal_alignment", unreal.HorizontalAlignment.H_ALIGN_CENTER if centro else unreal.HorizontalAlignment.H_ALIGN_LEFT)


def boton_bloque(btn, color):
    """Boton usado como rectangulo de color (barras del HUD): sin interaccion."""
    st = btn.get_editor_property("widget_style")
    for k in ("normal", "hovered", "pressed", "disabled"):
        st.set_editor_property(k, caja(color))
    st.set_editor_property("normal_padding", unreal.Margin(0, 0, 0, 0))
    st.set_editor_property("pressed_padding", unreal.Margin(0, 0, 0, 0))
    btn.set_editor_property("widget_style", st)
    btn.set_editor_property("visibility", unreal.SlateVisibility.HIT_TEST_INVISIBLE)


class Arbol:
    """Acceso al WidgetTree de un WBP y creacion de widgets nuevos."""
    def __init__(self, path):
        self.path = path
        self.name = path.split("/")[-1]
        self.bp = unreal.load_asset(path)
        self.tree = unreal.find_object(None, "%s.%s:WidgetTree" % (path, self.name))

    def w(self, n, quiet=False):
        o = unreal.find_object(None, "%s.%s:WidgetTree.%s" % (self.path, self.name, n))
        if o is None and not quiet:
            err("widget %s no encontrado en %s" % (n, self.name))
        return o

    def new(self, cls, n):
        return unreal.new_object(cls, self.tree, n)

    def texto(self, n, texto, **kw):
        t = self.new(unreal.TextBlock, n); estilo_texto(t, texto, **kw); return t

    def boton(self, n, texto, tam=30, centro=False, marco=False):
        b = self.new(unreal.Button, n)
        t = self.new(unreal.TextBlock, "Txt" + n)
        b.add_child(t)
        estilo_boton(b, t, texto, tam, centro, marco)
        return b

    def valor(self, n, texto, fuente, color, centro=True):
        """Texto que cambia en juego: va dentro de un boton invisible y sin interaccion (los botones son variables)."""
        b = self.new(unreal.Button, n)
        t = self.new(unreal.TextBlock, "Txt" + n)
        b.add_child(t)
        boton_bloque(b, TRANSP)
        estilo_texto(t, texto, fuente, color, 0, centro)
        sl = t.get_editor_property("slot")
        sl.set_editor_property("padding", unreal.Margin(0, 0, 0, 0))
        sl.set_editor_property("horizontal_alignment", unreal.HorizontalAlignment.H_ALIGN_CENTER if centro else unreal.HorizontalAlignment.H_ALIGN_LEFT)
        return b

    def bloque(self, n, color):
        b = self.new(unreal.Button, n); boton_bloque(b, color); return b

    def espacio(self, n, alto=0, ancho=0):
        s = self.new(unreal.Spacer, n); s.set_editor_property("size", unreal.Vector2D(ancho, alto)); return s

    def sizebox(self, n, ancho=0, alto=0):
        s = self.new(unreal.SizeBox, n)
        if ancho:
            s.set_width_override(ancho)
        if alto:
            s.set_height_override(alto)
        return s


def fill_size(v):
    c = unreal.SlateChildSize()
    c.set_editor_property("value", v)
    c.set_editor_property("size_rule", unreal.SlateSizeRule.FILL)
    return c


def vadd(vbox, w, pad=(0, 0, 0, 0), h="fill", fill=0.0):
    s = vbox.add_child_to_vertical_box(w)
    s.set_padding(unreal.Margin(*pad))
    s.set_horizontal_alignment({"fill": unreal.HorizontalAlignment.H_ALIGN_FILL, "center": unreal.HorizontalAlignment.H_ALIGN_CENTER,
                                "left": unreal.HorizontalAlignment.H_ALIGN_LEFT}[h])
    if fill:
        s.set_size(fill_size(fill))
    return s


def hadd(hbox, w, pad=(0, 0, 0, 0), v="center", fill=0.0):
    s = hbox.add_child_to_horizontal_box(w)
    s.set_padding(unreal.Margin(*pad))
    s.set_vertical_alignment({"center": unreal.VerticalAlignment.V_ALIGN_CENTER, "fill": unreal.VerticalAlignment.V_ALIGN_FILL,
                              "top": unreal.VerticalAlignment.V_ALIGN_TOP, "bottom": unreal.VerticalAlignment.V_ALIGN_BOTTOM}[v])
    if fill:
        s.set_size(fill_size(fill))
    return s


def desenganchar(a, nombres):
    out = {}
    for n in nombres:
        o = a.w(n)
        if o is None:
            continue
        par = o.get_parent()
        if par is not None:
            par.remove_child(o)
        out[n] = o
    return out


def ocultar(a, nombres, donde):
    for n in nombres:
        o = a.w(n)
        if o is None:
            continue
        if o.get_parent() is None:
            donde.add_child_to_vertical_box(o)
        o.set_editor_property("visibility", unreal.SlateVisibility.COLLAPSED)


def fondo(a, tex=None, color=None, align=("center", "center"), pad=(0, 0, 0, 0)):
    fm = a.w("FondoMenu")
    b = unreal.SlateBrush()
    if tex is not None:
        b.set_editor_property("resource_object", tex)
        b.set_editor_property("draw_as", unreal.SlateBrushDrawType.IMAGE)
        fm.set_editor_property("brush_color", unreal.LinearColor(1, 1, 1, 1))
    else:
        b.set_editor_property("draw_as", unreal.SlateBrushDrawType.BOX)
        fm.set_editor_property("brush_color", color if color is not None else unreal.LinearColor(0, 0, 0, 0.94))
    fm.set_editor_property("background", b)
    fm.set_editor_property("padding", unreal.Margin(0, 0, 0, 0))
    s = a.w("CajaMenu").get_editor_property("slot")
    s.set_editor_property("padding", unreal.Margin(*pad))
    s.set_editor_property("horizontal_alignment", {"center": unreal.HorizontalAlignment.H_ALIGN_CENTER, "left": unreal.HorizontalAlignment.H_ALIGN_LEFT,
                                                   "fill": unreal.HorizontalAlignment.H_ALIGN_FILL}[align[0]])
    s.set_editor_property("vertical_alignment", {"center": unreal.VerticalAlignment.V_ALIGN_CENTER, "top": unreal.VerticalAlignment.V_ALIGN_TOP,
                                                 "fill": unreal.VerticalAlignment.V_ALIGN_FILL, "bottom": unreal.VerticalAlignment.V_ALIGN_BOTTOM}[align[1]])


def duplicar_base(nombre, dst_dir=UI):
    """Copia de WBP_Reintentar (Border FondoMenu + VerticalBox CajaMenu + botones)."""
    dst = dst_dir + nombre
    if EAL.does_asset_exist(dst):
        EAL.delete_asset(dst)
    return EAL.duplicate_asset(UI + "WBP_Reintentar", dst)


def clear_event_graph(w):
    ge = graph(w, "EventGraph")
    keep = [n for n in ge.list_all_nodes() if n.get_class().get_name() == "K2Node_Event"]
    extra = [n for n in ge.list_all_nodes() if n not in keep]
    for n in extra + keep:
        for p in L.list_all_pins(n):
            P.break_pin_links(p)
    if extra:
        ge.remove_nodes(extra)
    return ge


def texto_de_valor(ge, btn_var, text_pin, ref, dx, dy):
    """GetContent(btn) -> Cast a TextBlock -> SetText. Devuelve (nodo cast, nodo SetText)."""
    gc = call(ge, "/Script/UMG.ContentWidget:GetContent", ref, dx, dy + 220)
    link(getv(ge, btn_var, ref, dx - 150, dy + 220), pin(gc, "self", IN_))
    cst = spawn_find(ge, ref, dx, dy, "casting", "casttotextblock", last="CastToTextBlock")
    link(ret(gc), pin_like(cst, "Object"))
    st = call(ge, "/Script/UMG.TextBlock:SetText", ref, dx + 300, dy)
    link(out_obj(cst), pin(st, "self", IN_)); link(text_pin, pin(st, "InText", IN_))
    link(then(cst), exec_in(st))
    return cst, st


def a_texto(ge, str_pin, ref, dx, dy):
    tt = call(ge, KT + "Conv_StringToText", ref, dx, dy); link(str_pin, pin(tt, "InString", IN_))
    return ret(tt)


def create_widget(ge, cls_path, owner_pin, ref, dx, dy):
    cw = spawn_node(ge, "InterfazDeUsuario|Crearwidget", ref, dx, dy)
    setv(pin(cw, "Class", IN_), cls_path)
    if owner_pin is not None:
        link(owner_pin, pin(cw, "OwningPlayer", IN_))
    return cw


def owning_player(ge, ref, dx, dy):
    return ret(call(ge, WG + "GetOwningPlayer", ref, dx, dy))


def foco(ge, btn_var, after_out, ref, dx, dy):
    """SetUserFocus(boton, jugador duenno del widget): para navegar los menus con mando."""
    sf = call(ge, WG + "SetUserFocus", ref, dx, dy)
    link(getv(ge, btn_var, ref, dx - 150, dy + 200), pin(sf, "self", IN_))
    link(owning_player(ge, ref, dx - 150, dy + 300), pin_like(sf, "PlayerController"))
    if after_out is not None:
        link(after_out, exec_in(sf))
    return sf


def bind_click(ge, prev_out, btn, ev, ref, i):
    g = ge.add_get_member_variable_node(btn); place(g, ref, 250 + i * 330, 220)
    b = spawn_node(ge, "Botón|Evento|BindEventtoOnClicked", ref, 250 + i * 330, 0)
    link(prev_out, exec_in(b)); link(pin(g, btn, OUT_), pin(b, "self", IN_))
    ce = ge.add_custom_event_node(ev); place(ce, ref, 0, 600 + i * 420)
    link(pin(ce, "OutputDelegate", OUT_), pin(b, "Delegate", IN_))
    return then(b), ce


def fin_cadena(n):
    """Sigue los pines 'then' desde un nodo hasta el ultimo de la cadena; devuelve su 'then' libre."""
    vistos = set()
    while True:
        outs = [p for p in L.list_all_pins(n) if P.get_pin_direction(p) == OUT_ and str(P.get_pin_name(p)) == "then"]
        if not outs:
            return None
        nxt = P.list_connected_pins(outs[0])
        if not nxt:
            return outs[0]
        n = P.get_owning_node(nxt[0])
        if n.get_name() in vistos:
            return None
        vistos.add(n.get_name())


def eventos(ge, bp, nombres, ref, y0=0, paso=700):
    """Crea varios eventos personalizados y compila (asi ya se pueden llamar entre si)."""
    d = {}
    for i, nm in enumerate(nombres):
        d[nm] = evento_custom(ge, nm, ref, 0, y0 + i * paso)
    compile_bp(bp)
    return d


_EXEC_NOMBRES = ("then", "else", "CastFailed", "Completed", "LoopBody", "Loop Body")


def _es_exec(p):
    """En 5.8 Python no ve pin_category; el texto del tipo si ('exec'). Respaldo por nombre."""
    try:
        if "exec" in str(P.get_pin_type_display_string(p)).lower():
            return True
    except Exception:
        pass
    return str(P.get_pin_name(p)) in _EXEC_NOMBRES


def cola_libre(ge, excluir=("CastFailed",)):
    """Salidas exec sin conectar (final de cadenas) en un grafo."""
    out = []
    for n in ge.list_all_nodes():
        for p in L.list_all_pins(n):
            if P.get_pin_direction(p) != OUT_ or str(P.get_pin_name(p)) in excluir:
                continue
            if _es_exec(p) and not P.list_connected_pins(p):
                out.append(p)
    return out
