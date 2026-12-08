# -*- coding: utf-8 -*-
# Menus con el estilo de la landing (Yuri):
#   - Pantalla de inicio (WBP_MenuConexion rehecho): titulo BACKRUMS con la U roja parpadeando, fondo del corredor,
#     JUGAR (local / crear partida / unirse por IP), CONTROLES, OPCIONES, CREDITOS, SALIR.
#   - Menu de pausa (WBP_Pausa) con Esc o P: continuar, reiniciar, controles, opciones, menu principal, salir.
#   - WBP_Controles, WBP_Opciones (sensibilidad, volumen, brillo; se guardan en el slot "Ajustes"), WBP_Creditos.
#   - WBP_Contador: cuenta atras de la huida a la U.
#   - Reestiliza WBP_Reintentar, WBP_Final, WBP_TiempoAgotado y WBP_Mensaje.
# Colores y letras de la landing: negro, hueso #efe9df, carmesi #d21f2b, ceniza #a59e96;
# Big Shoulders Display (titulos) y Archivo (texto), ambas con licencia SIL OFL (Tools/recursos_menus/fuentes).
#
# Requiere el editor completo (importa fuentes):  py "<proyecto>/Tools/yuri_menus.py" --quit
# Solo se aplica una vez (si WBP_Pausa ya existe, no hace nada).
import os, sys, importlib, traceback
import unreal
TOOLS = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()), "Tools")
sys.path.append(TOOLS)
import mp_lib; importlib.reload(mp_lib)
from mp_lib import *

REC = os.path.join(TOOLS, "recursos_menus")
LOGDIR = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir()), "YuriTools")
os.makedirs(LOGDIR, exist_ok=True)
OUT = os.path.join(LOGDIR, "menus_log.txt")
QUIT = "--quit" in sys.argv

UI = "/Game/BackrUms/UI/"
UIF = UI + "Fuentes"
UIT = UI + "Texturas"
NET = "/Game/BackrUms/Network/"
BP = "/Game/BackrUms/Blueprints/"
FPC = "/Game/FirstPerson/Blueprints/"
KS = "/Script/Engine.KismetSystemLibrary:"
KM = "/Script/Engine.KismetMathLibrary:"
KT = "/Script/Engine.KismetTextLibrary:"
KSTR = "/Script/Engine.KismetStringLibrary:"
GS = "/Script/Engine.GameplayStatics:"
WBL = "/Script/UMG.WidgetBlueprintLibrary:"
UW = "/Script/UMG.UserWidget:"
SLOT = "Ajustes"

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


# ----------------------------------------------------------------------------------------------- utilidades de grafo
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
    """Busca un nodo de la paleta cuyo nombre contenga todas las partes (sin mayusculas ni espacios)."""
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
    """Primer pin de salida de datos (para casts / getters externos)."""
    for p in L.list_all_pins(n):
        if P.get_pin_direction(p) == OUT_ and str(P.get_pin_name(p)) not in ("then", "CastFailed", "execute"):
            return p
    err("sin salida de objeto en %s" % L.get_node_title(n))


def has_pin(n, name):
    return any(str(P.get_pin_name(p)) == name for p in L.list_all_pins(n))


def fill_size(v):
    c = unreal.SlateChildSize()
    c.set_editor_property("value", v)
    c.set_editor_property("size_rule", unreal.SlateSizeRule.FILL)
    return c


def ret(n):
    return pin(n, "ReturnValue", OUT_)


def entry_of(ge):
    return [n for n in ge.list_all_nodes() if n.get_class().get_name() == "K2Node_FunctionEntry"][0]


def self_pin(ge, ref, dx=0, dy=0):
    n = spawn_find(ge, ref, dx, dy, "referenciaasímismo")
    return pin(n, "self", OUT_) if n else None


def getv(ge, var, ref, dx, dy):
    g = ge.add_get_member_variable_node(var); place(g, ref, dx, dy)
    return pin(g, var, OUT_)


def setvar(ge, var, ref, dx, dy, value=None, src=None):
    s = ge.add_set_member_variable_node(var); place(s, ref, dx, dy)
    if value is not None:
        setv(pin(s, var, IN_), value)
    if src is not None:
        link(src, pin(s, var, IN_))
    return s


def seq(first_out, nodes):
    """first_out (pin) -> nodes[0] -> nodes[1] ...; devuelve el ultimo nodo."""
    prev = first_out
    for n in nodes:
        link(prev, exec_in(n))
        prev = then(n)
    return nodes[-1] if nodes else None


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


def bind_click(ge, prev_out, btn, ev, ref, i):
    """Bind OnClicked(btn) -> evento personalizado ev. Devuelve (salida exec, nodo evento)."""
    g = ge.add_get_member_variable_node(btn); place(g, ref, 250 + i * 330, 220)
    b = spawn_node(ge, "Botón|Evento|BindEventtoOnClicked", ref, 250 + i * 330, 0)
    link(prev_out, exec_in(b)); link(pin(g, btn, OUT_), pin(b, "self", IN_))
    ce = ge.add_custom_event_node(ev); place(ce, ref, 0, 600 + i * 420)
    link(pin(ce, "OutputDelegate", OUT_), pin(b, "Delegate", IN_))
    return then(b), ce


def free_then_of_binds(ge):
    """Salida exec libre al final de la cadena de binds del Construct."""
    for n in ge.list_all_nodes():
        if n.get_class().get_name() == "K2Node_AddDelegate":
            t = then(n)
            if t is not None and not P.list_connected_pins(t):
                return t
    return None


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


def create_widget(ge, cls_path, owner_pin, ref, dx, dy):
    cw = spawn_node(ge, "InterfazDeUsuario|Crearwidget", ref, dx, dy)
    setv(pin(cw, "Class", IN_), cls_path)
    if owner_pin is not None:
        link(owner_pin, pin(cw, "OwningPlayer", IN_))
    return cw


def owning_player(ge, ref, dx, dy):
    return ret(call(ge, "/Script/UMG.Widget:GetOwningPlayer", ref, dx, dy))


def abrir_encima(ge, ce, cls_path, z=30):
    """Evento -> CreateWidget(cls) -> AddToViewport(z)."""
    cw = create_widget(ge, cls_path, owning_player(ge, ce, 150, 200), ce, 300, 0)
    add = call(ge, UW + "AddToViewport", ce, 600, 0); setv(pin(add, "ZOrder", IN_), str(z))
    link(then(ce), exec_in(cw)); link(then(cw), exec_in(add)); link(ret(cw), pin(add, "self", IN_))
    return add


def quitar_self(ge, after_out, ref, dx, dy):
    rf = call(ge, "/Script/UMG.Widget:RemoveFromParent", ref, dx, dy)
    link(after_out, exec_in(rf))
    return rf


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


FONTS = {}


def crear_fuentes():
    caras = {}
    for f in ("BigShouldersDisplay-Black", "BigShouldersDisplay-Bold", "Archivo-Regular", "Archivo-Medium", "Archivo-SemiBold"):
        o = importar(os.path.join(REC, "fuentes", f + ".ttf"), UIF)
        face = [x for x in o if isinstance(x, unreal.FontFace)]
        if face:
            caras[f] = face[0].get_path_name()
    for nombre, lista in (("F_BigShoulders", [("Black", "BigShouldersDisplay-Black"), ("Bold", "BigShouldersDisplay-Bold")]),
                          ("F_Archivo", [("Regular", "Archivo-Regular"), ("Medium", "Archivo-Medium"), ("SemiBold", "Archivo-SemiBold")])):
        font = at.create_asset(nombre, UIF, unreal.Font, unreal.FontFactory())
        font.set_editor_property("font_cache_type", unreal.FontCacheType.RUNTIME)
        cf = unreal.CompositeFont()
        entries = ",".join('(Name="%s",Font=(FontFaceAsset="/Script/Engine.FontFace\'%s\'"))' % (n, caras[f]) for n, f in lista)
        cf.import_text("(DefaultTypeface=(Fonts=(%s)))" % entries)
        font.set_editor_property("composite_font", cf)
        got = font.get_editor_property("composite_font").export_text()
        if "FontFaceAsset" not in got:
            err("fuente %s sin caras: %s" % (nombre, got))
        FONTS[nombre] = font
        log("  fuente %s ok" % nombre)


TEX = {}


def crear_texturas():
    for f in sorted(os.listdir(os.path.join(REC, "fondos"))):
        o = importar(os.path.join(REC, "fondos", f), UIT)
        if not o:
            continue
        t = o[0]
        t.set_editor_property("lod_group", unreal.TextureGroup.TEXTUREGROUP_UI)
        t.set_editor_property("mip_gen_settings", unreal.TextureMipGenSettings.TMGS_NO_MIPMAPS)
        t.set_editor_property("never_stream", True)
        if f.endswith(".png"):
            t.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_EDITOR_ICON)
        TEX[os.path.splitext(f)[0]] = t
    log("  texturas: %s" % sorted(TEX))


def crear_ajustes():
    f = unreal.BlueprintFactory(); f.set_editor_property("parent_class", unreal.SaveGame)
    bp = at.create_asset("BP_Ajustes", UI, unreal.Blueprint, f)
    real = L.get_basic_type_by_name("real")
    for v in ("Sensibilidad", "Volumen", "Brillo"):
        L.add_member_variable(bp, v, real)
    compile_bp(bp)
    set_cdo(bp, {"Sensibilidad": 1.0, "Volumen": 1.0, "Brillo": 1.0})
    f2 = unreal.SoundMixFactory() if hasattr(unreal, "SoundMixFactory") else None
    sm = at.create_asset("SM_Ajustes", UI, unreal.SoundMix, f2) if f2 else None
    if sm is None:
        err("no se pudo crear SM_Ajustes")
    return bp


# ----------------------------------------------------------------------------------------------- estilos UMG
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


class Arbol:
    """Acceso al WidgetTree de un WBP y creacion de widgets nuevos."""
    def __init__(self, path):
        self.path = path
        self.name = path.split("/")[-1]
        self.bp = unreal.load_asset(path)
        self.tree = unreal.find_object(None, "%s.%s:WidgetTree" % (path, self.name))

    def w(self, n):
        o = unreal.find_object(None, "%s.%s:WidgetTree.%s" % (self.path, self.name, n))
        if o is None:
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
        """Texto que cambia en juego. En UMG solo los botones son variables por defecto, asi que va dentro de un
        boton invisible y sin interaccion; el grafo lo lee con GetContent."""
        b = self.new(unreal.Button, n)
        t = self.new(unreal.TextBlock, "Txt" + n)
        b.add_child(t)
        st = b.get_editor_property("widget_style")
        for k in ("normal", "hovered", "pressed", "disabled"):
            st.set_editor_property(k, caja(TRANSP))
        st.set_editor_property("normal_padding", unreal.Margin(0, 0, 0, 0))
        st.set_editor_property("pressed_padding", unreal.Margin(0, 0, 0, 0))
        b.set_editor_property("widget_style", st)
        b.set_editor_property("visibility", unreal.SlateVisibility.HIT_TEST_INVISIBLE)
        estilo_texto(t, texto, fuente, color, 0, centro)
        sl = t.get_editor_property("slot")
        sl.set_editor_property("padding", unreal.Margin(0, 0, 0, 0))
        sl.set_editor_property("horizontal_alignment", unreal.HorizontalAlignment.H_ALIGN_CENTER)
        return b

    def espacio(self, n, alto=0, ancho=0):
        s = self.new(unreal.Spacer, n); s.set_editor_property("size", unreal.Vector2D(ancho, alto)); return s

    def sizebox(self, n, ancho=0, alto=0):
        s = self.new(unreal.SizeBox, n)
        if ancho:
            s.set_width_override(ancho)
        if alto:
            s.set_height_override(alto)
        return s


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
    """Saca widgets de su panel (siguen en el arbol al volver a anadirlos: no se pierden sus GUID)."""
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
    """Border raiz (FondoMenu): imagen o color; colocacion de CajaMenu."""
    fm = a.w("FondoMenu")
    b = unreal.SlateBrush()
    if tex is not None:
        b.set_editor_property("resource_object", TEX[tex])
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


def etiqueta(a, n, marca, texto):
    """Como los capitulos de la landing: cuadro carmesi con una marca + texto."""
    fila = a.new(unreal.HorizontalBox, n)
    cuadro = a.new(unreal.Border, n + "Marca")
    cuadro.set_editor_property("brush_color", CARMESI)
    cuadro.set_editor_property("padding", unreal.Margin(10, 2, 10, 2))
    t = a.texto(n + "Num", marca, fuente=("F_BigShoulders", "Black", 22), color=NEGRO, sombra=False)
    cuadro.add_child(t)
    hadd(fila, cuadro)
    hadd(fila, a.texto(n + "Txt", texto, fuente=("F_Archivo", "SemiBold", 16), color=HUESO, esp=150), (14, 0, 0, 0))
    return fila


def botonera(a, n, botones, ancho=440, gap=4):
    sb = a.sizebox(n + "Ancho", ancho)
    vb = a.new(unreal.VerticalBox, n)
    sb.add_child(vb)
    for b in botones:
        vadd(vb, b, (0, gap, 0, gap))
    return sb, vb


def titulo_backrums(a, tam):
    fila = a.new(unreal.HorizontalBox, "FilaTitulo")
    partes = []
    for n, s, c in (("TitBackr", "BACKR", HUESO), ("TitU", "U", CARMESI), ("TitMs", "MS", HUESO)):
        if n == "TitU":
            bu = a.valor("BtnTitU", s, ("F_BigShoulders", "Black", tam), c)
            t = a.w("TxtBtnTitU")
        else:
            t = a.texto(n, s, fuente=("F_BigShoulders", "Black", tam), color=c)
        if n == "TitU":
            t.set_editor_property("shadow_offset", unreal.Vector2D(0, 0))
            t.set_editor_property("shadow_color_and_opacity", TRANSP)
            fi = t.get_editor_property("font")
            ol = fi.get_editor_property("outline_settings")
            ol.set_editor_property("outline_size", 4)
            ol.set_editor_property("outline_color", unreal.LinearColor(CARMESI.r, CARMESI.g, CARMESI.b, 0.35))
            fi.set_editor_property("outline_settings", ol)
            t.set_editor_property("font", fi)
            t = bu
        hadd(fila, t)
        partes.append(t)
    return fila


# ----------------------------------------------------------------------------------------------- WBP base nuevos
def duplicar_base(nombre):
    """Copia de WBP_Reintentar (Border FondoMenu + VerticalBox CajaMenu + botones) con el grafo vacio."""
    dst = UI + nombre
    if EAL.does_asset_exist(dst):
        EAL.delete_asset(dst)
    w = EAL.duplicate_asset(UI + "WBP_Reintentar", dst)
    return w


# ================================================================================ 1) Controles
def build_controles():
    w = duplicar_base("WBP_Controles")
    a = Arbol(UI + "WBP_Controles")
    cm = a.w("CajaMenu")
    viejos = desenganchar(a, ["TxtTitulo", "TxtAyuda", "TxtIP", "BtnHostear", "BtnUnirse", "BtnLocal", "BtnSalir"])
    fondo(a, color=unreal.LinearColor(0, 0, 0, 0.985))
    estilo_texto(viejos["TxtTitulo"], "CONTROLES", ("F_BigShoulders", "Black", 110), HUESO, 0, True)
    vadd(cm, viejos["TxtTitulo"], (0, 0, 0, 30), "center")
    cols = a.new(unreal.HorizontalBox, "Columnas")
    vadd(cm, cols, (0, 0, 0, 30), "center")

    def columna(n, cab, filas):
        vb = a.new(unreal.VerticalBox, n)
        vadd(vb, a.texto(n + "Cab", cab, fuente=("F_BigShoulders", "Bold", 34), color=CARMESI, esp=60), (0, 0, 0, 14), "left")
        for i, (tecla, accion) in enumerate(filas):
            fila = a.new(unreal.HorizontalBox, "%sFila%d" % (n, i))
            sb = a.sizebox("%sAncho%d" % (n, i), 190)
            cuadro = a.new(unreal.Border, "%sTecla%d" % (n, i))
            cuadro.set_editor_property("brush_color", CARMESI)
            cuadro.set_editor_property("padding", unreal.Margin(10, 2, 10, 2))
            cuadro.set_editor_property("horizontal_alignment", unreal.HorizontalAlignment.H_ALIGN_CENTER)
            cuadro.add_child(a.texto("%sTeclaTxt%d" % (n, i), tecla, fuente=("F_BigShoulders", "Black", 22), color=NEGRO, sombra=False))
            sb.add_child(cuadro)
            hadd(fila, sb)
            hadd(fila, a.texto("%sAccion%d" % (n, i), accion, fuente=("F_Archivo", "Medium", 20), color=HUESO), (18, 0, 0, 0))
            vadd(vb, fila, (0, 5, 0, 5), "left")
        return vb
    hadd(cols, columna("J1", "JUGADOR 1", [("W A S D", "Moverse"), ("RATÓN", "Mirar"), ("ESPACIO", "Saltar"),
                                          ("E", "Abrir puertas / interactuar"), ("ESC / P", "Pausa")]), (0, 0, 70, 0), "top")
    hadd(cols, columna("J2", "JUGADOR 2 · PANTALLA DIVIDIDA", [("FLECHAS", "Moverse"), ("J / L", "Girar"),
                                                              ("CADA MINUTO", "Siente hacia dónde está la llave")]), v="top")
    estilo_texto(viejos["TxtAyuda"], "OBJETIVO: encuentren la llave en los backrooms, lleguen juntos a la salida y corran a la entrada "
                 "de la U antes de que se acabe el tiempo. Si la criatura te atrapa, se acabó.",
                 ("F_Archivo", "Regular", 18), CENIZA, 0, True, wrap=900)
    vadd(cm, viejos["TxtAyuda"], (0, 0, 0, 30), "center")
    sb, vb = botonera(a, "Botones", [], 320)
    vb.add_child_to_vertical_box(viejos["BtnSalir"])
    estilo_boton(viejos["BtnSalir"], a.w("TxtBtnSalir"), "VOLVER", 30, True, True)
    vadd(cm, sb, (0, 0, 0, 0), "center")
    ocultar(a, ["TxtIP", "BtnHostear", "BtnUnirse", "BtnLocal"], cm)
    w.modify()
    ge = clear_event_graph(w)
    cons = ge.find_event_node("Construct")
    o, ce = bind_click(ge, then(cons), "BtnSalir", "AlVolver", cons, 0)
    quitar_self(ge, then(ce), ce, 300, 0)
    compile_bp(w)
    return w


# ================================================================================ 2) Creditos
def build_creditos():
    w = duplicar_base("WBP_Creditos")
    a = Arbol(UI + "WBP_Creditos")
    cm = a.w("CajaMenu")
    viejos = desenganchar(a, ["TxtTitulo", "TxtAyuda", "TxtIP", "BtnHostear", "BtnUnirse", "BtnLocal", "BtnSalir"])
    fondo(a, color=unreal.LinearColor(0, 0, 0, 0.985))
    estilo_texto(viejos["TxtTitulo"], "CRÉDITOS", ("F_BigShoulders", "Black", 110), HUESO, 0, True)
    vadd(cm, viejos["TxtTitulo"], (0, 0, 0, 6), "center")
    vadd(cm, a.texto("Lema", "Una experiencia de terror y humor ambientada en la UNIFRANZ de La Paz.",
                     fuente=("F_Archivo", "Medium", 20), color=HUESO, centro=True), (0, 0, 0, 36), "center")
    cols = a.new(unreal.HorizontalBox, "Columnas")
    vadd(cm, cols, (0, 0, 0, 30), "center")
    eq = a.new(unreal.VerticalBox, "Equipo")
    vadd(eq, etiqueta(a, "EtqEquipo", "01", "EQUIPO"), (0, 0, 0, 14), "left")
    for i, n in enumerate(["Aldo Michael Figueredo Salvatierra", "Sebastian Ariel Camacho Loayza", "Jhorddy Danner Condori Mamani",
                           "Brian Sebastian Rivas Nava", "Yuri Jesus Rojas Catunta"]):
        vadd(eq, a.texto("Miembro%d" % i, n, fuente=("F_Archivo", "Medium", 21), color=HUESO), (0, 3, 0, 3), "left")
    hadd(cols, eq, (0, 0, 80, 0), "top")
    ac = a.new(unreal.VerticalBox, "Academico")
    vadd(ac, etiqueta(a, "EtqAcad", "02", "PROYECTO"), (0, 0, 0, 14), "left")
    for i, (k, v) in enumerate([("Universidad", "Universidad Privada Franz Tamayo"), ("Facultad", "Facultad de Ingeniería"),
                                ("Carrera", "Ingeniería de Sistemas"), ("Asignatura", "Programación Gráfica y Multimedia II"),
                                ("Docente", "Ing. Gabriel Alejandro Choque Callizaya")]):
        vadd(ac, a.texto("AcK%d" % i, k.upper(), fuente=("F_Archivo", "SemiBold", 13), color=CENIZA, esp=150), (0, 4, 0, 0), "left")
        vadd(ac, a.texto("AcV%d" % i, v, fuente=("F_Archivo", "Medium", 19), color=HUESO), (0, 0, 0, 4), "left")
    hadd(cols, ac, v="top")
    estilo_texto(viejos["TxtAyuda"], "Tipografías: Big Shoulders Display y Archivo (SIL Open Font License). Hecho con Unreal Engine.",
                 ("F_Archivo", "Regular", 14), CENIZA, 0, True)
    vadd(cm, viejos["TxtAyuda"], (0, 0, 0, 26), "center")
    sb, vb = botonera(a, "Botones", [], 320)
    vb.add_child_to_vertical_box(viejos["BtnSalir"])
    estilo_boton(viejos["BtnSalir"], a.w("TxtBtnSalir"), "VOLVER", 30, True, True)
    vadd(cm, sb, (0, 0, 0, 0), "center")
    ocultar(a, ["TxtIP", "BtnHostear", "BtnUnirse", "BtnLocal"], cm)
    w.modify()
    ge = clear_event_graph(w)
    cons = ge.find_event_node("Construct")
    o, ce = bind_click(ge, then(cons), "BtnSalir", "AlVolver", cons, 0)
    quitar_self(ge, then(ce), ce, 300, 0)
    compile_bp(w)
    return w


# ================================================================================ 3) Opciones
OPC = [  # (clave, etiqueta, variable, paso, min, max)
    ("Sens", "SENSIBILIDAD DEL RATÓN", "Sens", 0.1, 0.2, 3.0),
    ("Vol", "VOLUMEN", "Vol", 0.1, 0.0, 1.0),
    ("Bri", "BRILLO", "Bri", 0.1, 0.5, 1.5),
]


def build_opciones():
    w = duplicar_base("WBP_Opciones")
    a = Arbol(UI + "WBP_Opciones")
    cm = a.w("CajaMenu")
    viejos = desenganchar(a, ["TxtTitulo", "TxtAyuda", "TxtIP", "BtnHostear", "BtnUnirse", "BtnLocal", "BtnSalir"])
    fondo(a, color=unreal.LinearColor(0, 0, 0, 0.985))
    estilo_texto(viejos["TxtTitulo"], "OPCIONES", ("F_BigShoulders", "Black", 110), HUESO, 0, True)
    vadd(cm, viejos["TxtTitulo"], (0, 0, 0, 36), "center")
    filas = a.new(unreal.VerticalBox, "Filas")
    vadd(cm, filas, (0, 0, 0, 20), "center")
    for k, lab, var, paso, mn, mx in OPC:
        f = a.new(unreal.HorizontalBox, "Fila" + k)
        sb = a.sizebox("Ancho" + k, 480)
        sb.add_child(a.texto("Etq" + k, lab, fuente=("F_Archivo", "SemiBold", 20), color=HUESO, esp=120))
        hadd(f, sb)
        hadd(f, a.boton("BtnMenos" + k, "-", 34, True, True))
        sv = a.sizebox("AnchoValor" + k, 150)
        sv.add_child(a.valor("BtnValor" + k, "100 %", ("F_BigShoulders", "Bold", 36), CARMESI))
        hadd(f, sv)
        hadd(f, a.boton("BtnMas" + k, "+", 34, True, True))
        vadd(filas, f, (0, 8, 0, 8), "left")
    estilo_texto(viejos["TxtAyuda"], "El brillo y el volumen se aplican al momento. Los cambios se guardan al volver.",
                 ("F_Archivo", "Regular", 15), CENIZA, 0, True)
    vadd(cm, viejos["TxtAyuda"], (0, 0, 0, 26), "center")
    fila_b = a.new(unreal.HorizontalBox, "FilaBotones")
    sr = a.sizebox("AnchoRestablecer", 300); sr.add_child(a.boton("BtnRestablecer", "RESTABLECER", 28, True, True))
    hadd(fila_b, sr, (0, 0, 16, 0))
    sv2 = a.sizebox("AnchoVolver", 300); sv2.add_child(viejos["BtnSalir"])
    estilo_boton(viejos["BtnSalir"], a.w("TxtBtnSalir"), "GUARDAR Y VOLVER", 28, True, True)
    hadd(fila_b, sv2)
    vadd(cm, fila_b, (0, 0, 0, 0), "center")
    ocultar(a, ["TxtIP", "BtnHostear", "BtnUnirse", "BtnLocal"], cm)
    w.modify()
    real = L.get_basic_type_by_name("real")
    for k, lab, var, paso, mn, mx in OPC:
        L.add_member_variable(w, var, real)
    compile_bp(w)
    set_cdo(w, {"Sens": 1.0, "Vol": 1.0, "Bri": 1.0})
    ajustes_c = UI + "BP_Ajustes.BP_Ajustes_C"
    W_C = UI + "WBP_Opciones.WBP_Opciones_C:"

    # --- funcion Mostrar: textos de los valores
    ge = G.create_and_edit_function_graph(w, "Mostrar"); e = entry_of(ge)
    prev = then(e); x = 300
    for k, lab, var, paso, mn, mx in OPC:
        v = getv(ge, var, e, x - 300, 350)
        if k == "Sens":
            ft = call(ge, KT + "Conv_DoubleToText", e, x - 150, 400)
            link(v, pin_like(ft, "Value")); setv(pin_like(ft, "MinimumFractionalDigits"), "1"); setv(pin_like(ft, "MaximumFractionalDigits"), "1")
            tp_ = ret(ft)
        else:
            mul = call(ge, KM + "Multiply_DoubleDouble", e, x - 250, 400); link(v, pin(mul, "A", IN_)); setv(pin(mul, "B", IN_), "100.0")
            rd = call(ge, KM + "Round", e, x - 150, 400); link(ret(mul), pin(rd, "A", IN_))
            si = call(ge, KSTR + "Conv_IntToString", e, x - 50, 400); link(ret(rd), pin(si, "InInt", IN_))
            cc = call(ge, KSTR + "Concat_StrStr", e, x + 50, 400); link(ret(si), pin(cc, "A", IN_)); setv(pin(cc, "B", IN_), " %")
            tt = call(ge, KT + "Conv_StringToText", e, x + 150, 400); link(ret(cc), pin(tt, "InString", IN_))
            tp_ = ret(tt)
        cst, stx = texto_de_valor(ge, "BtnValor" + k, tp_, e, x, 0)
        link(prev, exec_in(cst)); prev = then(stx); x += 600

    # --- funcion Aplicar: brillo (gamma), volumen (SoundMix sobre Master) y sensibilidad de los personajes locales
    ge = G.create_and_edit_function_graph(w, "Aplicar"); e = entry_of(ge)
    mul = call(ge, KM + "Multiply_DoubleDouble", e, 100, 300); link(getv(ge, "Bri", e, 0, 300), pin(mul, "A", IN_)); setv(pin(mul, "B", IN_), "2.2")
    fs = call(ge, KSTR + "Conv_DoubleToString", e, 250, 300); link(ret(mul), pin_like(fs, "In"))
    cc = call(ge, KSTR + "Concat_StrStr", e, 400, 300); setv(pin(cc, "A", IN_), "gamma "); link(ret(fs), pin(cc, "B", IN_))
    ec = call(ge, KS + "ExecuteConsoleCommand", e, 500, 0); link(ret(cc), pin(ec, "Command", IN_))
    so = call(ge, GS + "SetSoundMixClassOverride", e, 800, 0)
    setv(pin_like(so, "InSoundMixModifier"), UI + "SM_Ajustes.SM_Ajustes")
    setv(pin_like(so, "InSoundClass"), "/Engine/EngineSounds/Master.Master")
    link(getv(ge, "Vol", e, 650, 300), pin_like(so, "Volume")); setv(pin_like(so, "Pitch"), "1.0"); setv(pin_like(so, "FadeInTime"), "0.0")
    pu = call(ge, GS + "PushSoundMixModifier", e, 1100, 0); setv(pin_like(pu, "InSoundMixModifier"), UI + "SM_Ajustes.SM_Ajustes")
    seq(then(e), [ec, so, pu])
    prev_outs = [then(pu)]
    for i in (0, 1):
        gp = call(ge, GS + "GetPlayerCharacter", e, 1300 + i * 700, 300); setv(pin(gp, "PlayerIndex", IN_), str(i))
        cst = spawn_find(ge, e, 1400 + i * 700, 0, "casting", "castto", "BP_FirstPersonCharacter", last="CastToBP_FirstPersonCharacter")
        link(ret(gp), pin_like(cst, "Object"))
        sset = spawn_find(ge, e, 1700 + i * 700, 0, "Sensibilidad", "Establecer", "BPFirstPersonCharacter")
        link(out_obj(cst), pin(sset, "self", IN_))
        link(getv(ge, "Sens", e, 1600 + i * 700, 300), pin_like(sset, "Sensibilidad"))
        for p_ in prev_outs:
            link(p_, exec_in(cst))
        link(then(cst), exec_in(sset))
        prev_outs = [then(sset), pin(cst, "CastFailed", OUT_)]

    # --- funcion Cargar
    ge = G.create_and_edit_function_graph(w, "Cargar"); e = entry_of(ge)
    ex_ = call(ge, GS + "DoesSaveGameExist", e, 100, 250); setv(pin(ex_, "SlotName", IN_), SLOT); setv(pin(ex_, "UserIndex", IN_), "0")
    b = branch(ge, e, 300, 0); link(ret(ex_), pin(b, "Condition", IN_))
    link(then(e), exec_in(ex_)); link(then(ex_), exec_in(b))   # en 5.8 DoesSaveGameExist tiene pin de ejecucion
    ld = call(ge, GS + "LoadGameFromSlot", e, 550, -100); setv(pin(ld, "SlotName", IN_), SLOT); setv(pin(ld, "UserIndex", IN_), "0")
    link(then(b, "then"), exec_in(ld))
    cst = spawn_find(ge, e, 850, -100, "casting", "castto", "BP_Ajustes", last="CastToBP_Ajustes")
    link(then(ld), exec_in(cst)); link(ret(ld), pin_like(cst, "Object"))
    prev = then(cst); x = 1150
    for k, src in (("Sens", "Sensibilidad"), ("Vol", "Volumen"), ("Bri", "Brillo")):
        g = spawn_find(ge, e, x, 200, src, "Obtener", "BPAjustes")
        link(out_obj(cst), pin(g, "self", IN_))
        s = setvar(ge, k, e, x, -100, src=out_obj(g))
        link(prev, exec_in(s)); prev = then(s); x += 300
    # sin archivo: valores por defecto
    prev = then(b, "else"); x = 550
    for k in ("Sens", "Vol", "Bri"):
        s = setvar(ge, k, e, x, 250, value="1.0"); link(prev, exec_in(s)); prev = then(s); x += 250

    # --- funcion Guardar
    ge = G.create_and_edit_function_graph(w, "Guardar"); e = entry_of(ge)
    cs = call(ge, GS + "CreateSaveGameObject", e, 200, 0); setv(pin_like(cs, "SaveGameClass"), ajustes_c)
    cst = spawn_find(ge, e, 500, 0, "casting", "castto", "BP_Ajustes", last="CastToBP_Ajustes")
    link(then(e), exec_in(cs)); link(then(cs), exec_in(cst)); link(ret(cs), pin_like(cst, "Object"))
    prev = then(cst); x = 800
    for k, dst in (("Sens", "Sensibilidad"), ("Vol", "Volumen"), ("Bri", "Brillo")):
        s = spawn_find(ge, e, x, 0, dst, "Establecer", "BPAjustes")
        link(out_obj(cst), pin(s, "self", IN_)); link(getv(ge, k, e, x - 100, 250), pin_like(s, dst))
        link(prev, exec_in(s)); prev = then(s); x += 300
    sv = call(ge, GS + "SaveGameToSlot", e, x, 0); setv(pin(sv, "SlotName", IN_), SLOT); setv(pin(sv, "UserIndex", IN_), "0")
    link(out_obj(cst), pin_like(sv, "SaveGameObject")); link(prev, exec_in(sv))

    compile_bp(w)
    # --- funcion CargarYAplicar (la usan el menu de inicio y el personaje sin mostrar el widget)
    ge = G.create_and_edit_function_graph(w, "CargarYAplicar"); e = entry_of(ge)
    seq(then(e), [call(ge, W_C + "Cargar", e, 250, 0), call(ge, W_C + "Aplicar", e, 500, 0)])

    # --- EventGraph: botones
    ge = clear_event_graph(w)
    cons = ge.find_event_node("Construct")
    prev = then(cons); i = 0
    for k, lab, var, paso, mn, mx in OPC:
        for signo, nombre in ((-1, "Menos"), (1, "Mas")):
            prev, ce = bind_click(ge, prev, "Btn%s%s" % (nombre, k), "Al%s%s" % (nombre, k), cons, i)
            ad = call(ge, KM + "Add_DoubleDouble", ce, 150, 200); link(getv(ge, var, ce, 0, 200), pin(ad, "A", IN_))
            setv(pin(ad, "B", IN_), str(signo * paso))
            cl = call(ge, KM + "FClamp", ce, 300, 200); link(ret(ad), pin_like(cl, "Value")); setv(pin_like(cl, "Min"), str(mn)); setv(pin_like(cl, "Max"), str(mx))
            s = setvar(ge, var, ce, 450, 0, src=ret(cl))
            seq(then(ce), [s, call(ge, W_C + "Aplicar", ce, 700, 0), call(ge, W_C + "Mostrar", ce, 950, 0)])
            i += 1
    prev, ce = bind_click(ge, prev, "BtnRestablecer", "AlRestablecer", cons, i); i += 1
    nodes = [setvar(ge, v, ce, 250 + j * 220, 0, value="1.0") for j, v in enumerate(("Sens", "Vol", "Bri"))]
    seq(then(ce), nodes + [call(ge, W_C + "Aplicar", ce, 1000, 0), call(ge, W_C + "Mostrar", ce, 1250, 0)])
    prev, ce = bind_click(ge, prev, "BtnSalir", "AlGuardarYVolver", cons, i); i += 1
    g = call(ge, W_C + "Guardar", ce, 250, 0); link(then(ce), exec_in(g)); quitar_self(ge, then(g), ce, 500, 0)
    # al abrir: cargar y mostrar
    seq(prev, [call(ge, W_C + "Cargar", cons, 250 + i * 330, 0), call(ge, W_C + "Mostrar", cons, 500 + i * 330, 0)])
    compile_bp(w)
    return w


# ================================================================================ 4) Pausa
def build_pausa():
    w = duplicar_base("WBP_Pausa")       # conserva AlReintentar / AlMenuPrincipal / AlSalirDelJuego
    a = Arbol(UI + "WBP_Pausa")
    cm = a.w("CajaMenu")
    viejos = desenganchar(a, ["TxtTitulo", "TxtAyuda", "TxtIP", "BtnHostear", "BtnUnirse", "BtnLocal", "BtnSalir"])
    fondo(a, "T_Degradado_Pausa", align=("left", "center"), pad=(140, 0, 0, 0))
    vadd(cm, etiqueta(a, "Etq", "II", "EN PAUSA"), (0, 0, 0, 10), "left")
    estilo_texto(viejos["TxtTitulo"], "PAUSA", ("F_BigShoulders", "Black", 150), HUESO)
    vadd(cm, viejos["TxtTitulo"], (0, 0, 0, 0), "left")
    estilo_texto(viejos["TxtAyuda"], "En partida por red el juego sigue corriendo.", ("F_Archivo", "Regular", 16), CENIZA)
    vadd(cm, viejos["TxtAyuda"], (0, 0, 0, 26), "left")
    cont = a.boton("BtnContinuar", "CONTINUAR"); ctl = a.boton("BtnControles", "CONTROLES"); opc = a.boton("BtnOpciones", "OPCIONES")
    estilo_boton(viejos["BtnHostear"], a.w("TxtBtnHostear"), "REINICIAR")
    estilo_boton(viejos["BtnLocal"], a.w("TxtBtnLocal"), "MENÚ PRINCIPAL")
    estilo_boton(viejos["BtnSalir"], a.w("TxtBtnSalir"), "SALIR DEL JUEGO")
    sb, vb = botonera(a, "Botones", [cont, viejos["BtnHostear"], ctl, opc, viejos["BtnLocal"], viejos["BtnSalir"]], 440, 2)
    vadd(cm, sb, (0, 0, 0, 0), "left")
    ocultar(a, ["TxtIP", "BtnUnirse"], cm)
    w.modify()
    compile_bp(w)
    ge = graph(w, "EventGraph")
    cons = ge.find_event_node("Construct")
    # entrada Juego+UI (asi Esc/P siguen llegando al PlayerController para cerrar la pausa)
    ui = [n for n in ge.list_all_nodes() if "SetInputMode_UIOnly" in L.get_node_title(n).replace(" ", "") or
          "UIOnly" in L.get_node_title(n).replace(" ", "")]
    if ui:
        old = ui[0]
        gui = call(ge, WBL + "SetInputMode_GameAndUIEx", old, 0, 200)
        ins = list(P.list_connected_pins(exec_in(old))); outs = list(P.list_connected_pins(then(old)))
        pcs = list(P.list_connected_pins(pin(old, "PlayerController", IN_)))
        ge.remove_nodes([old])
        for p_ in ins: link(p_, exec_in(gui))
        for p_ in outs: link(then(gui), p_)
        for p_ in pcs: link(p_, pin(gui, "PlayerController", IN_))
        setv(pin_like(gui, "HideCursorDuringCapture"), "false")
        last = [P.get_owning_node(p_) for p_ in outs]
    else:
        err("pausa: no se encontro SetInputMode_UIOnly")
        last = []
    # pausar en local, al final del Construct
    sbr = standalone_branch(ge, cons, 2600, 0)
    pa = call(ge, GS + "SetGamePaused", cons, 2900, 0); setv(pin(pa, "bPaused", IN_), "true")
    if last:
        link(then(last[0]), exec_in(sbr))
    else:
        err("pausa: sin nodo de cursor")
    link(then(sbr, "then"), exec_in(pa))
    # botones nuevos (se insertan justo despues del Construct)
    prev_targets = list(P.list_connected_pins(then(cons)))
    P.break_pin_links(then(cons))
    prev = then(cons)
    prev, ce1 = bind_click(ge, prev, "BtnContinuar", "AlContinuar", cons, 6)
    prev, ce2 = bind_click(ge, prev, "BtnControles", "AlControles", cons, 7)
    prev, ce3 = bind_click(ge, prev, "BtnOpciones", "AlOpciones", cons, 8)
    for t in prev_targets:
        link(prev, t)
    # Continuar: quitar pausa, volver al juego
    sb2 = standalone_branch(ge, ce1, 250, 0)
    up = call(ge, GS + "SetGamePaused", ce1, 500, 0); setv(pin(up, "bPaused", IN_), "false")
    own = owning_player(ge, ce1, 600, 250)
    go = call(ge, WBL + "SetInputMode_GameOnly", ce1, 800, 0); link(own, pin(go, "PlayerController", IN_))
    cur = spawn_node(ge, "Clase|PlayerController|EstablecerShowMouseCursor", ce1, 1100, 0)
    link(own, pin(cur, "self", IN_)); setv(pin_like(cur, "MouseCursor"), "false")
    link(then(ce1), exec_in(sb2)); link(then(sb2, "then"), exec_in(up)); link(then(up), exec_in(go)); link(then(sb2, "else"), exec_in(go))
    link(then(go), exec_in(cur))
    quitar_self(ge, then(cur), ce1, 1400, 0)
    abrir_encima(ge, ce2, UI + "WBP_Controles.WBP_Controles_C", 30)
    abrir_encima(ge, ce3, UI + "WBP_Opciones.WBP_Opciones_C", 30)
    compile_bp(w)
    return w


# ================================================================================ 5) Contador de la huida
def build_contador():
    w = duplicar_base("WBP_Contador")
    a = Arbol(UI + "WBP_Contador")
    cm = a.w("CajaMenu")
    viejos = desenganchar(a, ["TxtTitulo", "TxtAyuda", "TxtIP", "BtnHostear", "BtnUnirse", "BtnLocal", "BtnSalir"])
    fondo(a, color=TRANSP, align=("center", "top"), pad=(0, 34, 0, 0))
    a.w("FondoMenu").set_editor_property("visibility", unreal.SlateVisibility.HIT_TEST_INVISIBLE)
    estilo_texto(viejos["TxtAyuda"], "CORRE A LA ENTRADA DE LA U", ("F_Archivo", "SemiBold", 15), HUESO, 250, True)
    vadd(cm, viejos["TxtAyuda"], (0, 0, 0, 0), "center")
    vadd(cm, a.valor("BtnNumero", "40", ("F_BigShoulders", "Black", 96), CARMESI), (0, -10, 0, 0), "center")
    ocultar(a, ["TxtTitulo", "TxtIP", "BtnHostear", "BtnUnirse", "BtnLocal", "BtnSalir"], cm)
    w.modify()
    L.add_member_variable(w, "Fin", L.get_basic_type_by_name("real"))
    compile_bp(w)
    ge = clear_event_graph(w)
    cons = ge.find_event_node("Construct")
    tg = call(ge, GS + "GetTimeSeconds", cons, 100, 200)
    ad = call(ge, KM + "Add_DoubleDouble", cons, 300, 200); link(ret(tg), pin(ad, "A", IN_)); setv(pin(ad, "B", IN_), "40.0")
    s = setvar(ge, "Fin", cons, 450, 0, src=ret(ad)); link(then(cons), exec_in(s))
    tick = ge.find_event_node("Tick") or L.add_event_override(w, "Tick", unreal.IntPoint(0, 600))
    tg2 = call(ge, GS + "GetTimeSeconds", tick, 100, 250)
    sb = call(ge, KM + "Subtract_DoubleDouble", tick, 300, 250); link(getv(ge, "Fin", tick, 150, 350), pin(sb, "A", IN_)); link(ret(tg2), pin(sb, "B", IN_))
    ce = call(ge, KM + "FCeil", tick, 450, 250); link(ret(sb), pin(ce, "A", IN_))
    mx = call(ge, KM + "Max", tick, 600, 250); link(ret(ce), pin(mx, "A", IN_)); setv(pin(mx, "B", IN_), "0")
    si = call(ge, KSTR + "Conv_IntToString", tick, 750, 250); link(ret(mx), pin(si, "InInt", IN_))
    tt = call(ge, KT + "Conv_StringToText", tick, 900, 250); link(ret(si), pin(tt, "InString", IN_))
    cst, stx = texto_de_valor(ge, "BtnNumero", ret(tt), tick, 1050, 0)
    link(then(tick), exec_in(cst))
    compile_bp(w)
    return w


# ================================================================================ 6) Pantallas de fin (reestilo)
def estilo_pantalla_fin(nombre, tex, titulo, color_tit, ayuda, marca, etq, b1, b2="MENÚ PRINCIPAL", b3="SALIR DEL JUEGO"):
    a = Arbol(UI + nombre)
    cm = a.w("CajaMenu")
    viejos = desenganchar(a, ["TxtTitulo", "TxtAyuda", "TxtIP", "BtnHostear", "BtnUnirse", "BtnLocal", "BtnSalir"])
    fondo(a, tex, align=("left", "center"), pad=(140, 0, 0, 0))
    vadd(cm, etiqueta(a, "Etq", marca, etq), (0, 0, 0, 10), "left")
    estilo_texto(viejos["TxtTitulo"], titulo, ("F_BigShoulders", "Black", 150), color_tit)
    vadd(cm, viejos["TxtTitulo"], (0, 0, 0, 0), "left")
    estilo_texto(viejos["TxtAyuda"], ayuda, ("F_Archivo", "Medium", 19), HUESO, wrap=620)
    vadd(cm, viejos["TxtAyuda"], (0, 0, 0, 30), "left")
    estilo_boton(viejos["BtnHostear"], a.w("TxtBtnHostear"), b1)
    estilo_boton(viejos["BtnLocal"], a.w("TxtBtnLocal"), b2)
    estilo_boton(viejos["BtnSalir"], a.w("TxtBtnSalir"), b3)
    sb, vb = botonera(a, "Botones", [viejos["BtnHostear"], viejos["BtnLocal"], viejos["BtnSalir"]], 440, 2)
    vadd(cm, sb, (0, 0, 0, 0), "left")
    ocultar(a, ["TxtIP", "BtnUnirse"], cm)
    a.bp.modify()
    compile_bp(a.bp)
    return a.bp


def build_fines():
    r = [estilo_pantalla_fin("WBP_Reintentar", "T_Fondo_Atrapado", "TE ATRAPARON", CARMESI,
                             "La criatura te alcanzó. En partida por red solo el anfitrión puede reintentar.", "X", "FIN DEL CAMINO", "REINTENTAR"),
         estilo_pantalla_fin("WBP_TiempoAgotado", "T_Fondo_Tiempo", "SE ACABÓ EL TIEMPO", CARMESI,
                             "La universidad no piensa dejarte ir. Esta vez llega antes a la entrada.", "0", "SIN TIEMPO", "REINTENTAR"),
         estilo_pantalla_fin("WBP_Final", "T_Fondo_Final", "ESCAPARON", HUESO,
                             "Lograron salir de la UNIFRANZ. Por ahora.", "!", "LO LOGRARON", "VOLVER A JUGAR")]
    # mensajes en partida
    o = unreal.find_object(None, UI + "WBP_Mensaje.WBP_Mensaje:WidgetTree.TextoMensaje")
    if o is None:
        err("TextoMensaje no encontrado")
    else:
        par = o.get_parent()
        log("  WBP_Mensaje: TextoMensaje en %s" % (par.get_class().get_name() if par else None))
        estilo_texto(o, None, ("F_Archivo", "SemiBold", 26), HUESO, 20, True)
        if isinstance(par, unreal.Border):
            par.set_editor_property("brush_color", unreal.LinearColor(0, 0, 0, 0.6))
            par.set_editor_property("padding", unreal.Margin(28, 12, 28, 12))
        m = unreal.load_asset(UI + "WBP_Mensaje"); m.modify(); compile_bp(m); r.append(m)
    return r


# ================================================================================ 7) Pantalla de inicio
def build_inicio():
    path = NET + "WBP_MenuConexion"
    a = Arbol(path)
    cm = a.w("CajaMenu")
    viejos = desenganchar(a, ["TxtTitulo", "TxtAyuda", "TxtIP", "BtnHostear", "BtnUnirse", "BtnLocal", "BtnSalir"])
    fondo(a, "T_Fondo_Inicio", align=("fill", "fill"), pad=(0, 0, 0, 0))
    vadd(cm, a.espacio("EspArriba", 10), fill=1.0)
    fila = titulo_backrums(a, 190)
    vadd(cm, fila, (0, 0, 0, 0), "center")
    # TxtTitulo pasa a ser el lema (asi conserva su GUID)
    estilo_texto(viejos["TxtTitulo"], "Las clases terminaron. La salida debería estar ahí.", ("F_Archivo", "Medium", 22), HUESO, 0, True)
    vadd(cm, viejos["TxtTitulo"], (0, 0, 0, 40), "center")
    sw = a.new(unreal.WidgetSwitcher, "Paneles")
    sbw = a.sizebox("AnchoPaneles", 520)
    sbw.add_child(sw)
    vadd(cm, sbw, (0, 0, 0, 0), "center")
    # panel principal
    p0 = a.new(unreal.VerticalBox, "PanelPrincipal")
    sw.add_child(p0)
    for b in (a.boton("BtnJugar", "JUGAR", 34, True), a.boton("BtnControles", "CONTROLES", 30, True),
              a.boton("BtnOpciones", "OPCIONES", 30, True), a.boton("BtnCreditos", "CRÉDITOS", 30, True)):
        vadd(p0, b, (0, 2, 0, 2))
    estilo_boton(viejos["BtnSalir"], a.w("TxtBtnSalir"), "SALIR", 30, True)
    vadd(p0, viejos["BtnSalir"], (0, 2, 0, 2))
    # panel jugar
    p1 = a.new(unreal.VerticalBox, "PanelJugar")
    sw.add_child(p1)
    vadd(p1, etiqueta(a, "EtqJugar", "01", "ELIGE CÓMO JUGAR"), (0, 0, 0, 12), "center")
    estilo_boton(viejos["BtnLocal"], a.w("TxtBtnLocal"), "LOCAL · PANTALLA DIVIDIDA", 30, True)
    estilo_boton(viejos["BtnHostear"], a.w("TxtBtnHostear"), "CREAR PARTIDA EN RED", 30, True)
    vadd(p1, viejos["BtnLocal"], (0, 2, 0, 2)); vadd(p1, viejos["BtnHostear"], (0, 2, 0, 2))
    ip = viejos["TxtIP"]
    try:
        st = ip.get_editor_property("widget_style")
        for k in ("background_image_normal", "background_image_hovered", "background_image_focused", "background_image_read_only"):
            st.set_editor_property(k, caja(unreal.LinearColor(0, 0, 0, 0.7), CARMESI if k.endswith("focused") or k.endswith("hovered") else CENIZA, 1.5))
        ts = st.get_editor_property("text_style")
        ts.set_editor_property("font", F("F_Archivo", "Medium", 20))
        ts.set_editor_property("color_and_opacity", unreal.SlateColor(HUESO))
        st.set_editor_property("text_style", ts)
        st.set_editor_property("foreground_color", unreal.SlateColor(HUESO))
        st.set_editor_property("padding", unreal.Margin(14, 10, 14, 10))
        ip.set_editor_property("widget_style", st)
    except Exception as ex:
        err("estilo TxtIP: %s" % ex)
    ip.set_editor_property("hint_text", unreal.Text("IP del anfitrión (ej. 192.168.1.10)"))
    vadd(p1, ip, (22, 14, 22, 4))
    estilo_boton(viejos["BtnUnirse"], a.w("TxtBtnUnirse"), "UNIRSE POR IP", 30, True)
    vadd(p1, viejos["BtnUnirse"], (0, 2, 0, 2))
    estilo_texto(viejos["TxtAyuda"], "En red, el anfitrión crea la partida y le pasa su IP local al otro jugador.",
                 ("F_Archivo", "Regular", 15), CENIZA, 0, True, wrap=480)
    vadd(p1, viejos["TxtAyuda"], (0, 8, 0, 10), "center")
    vadd(p1, a.boton("BtnVolver", "VOLVER", 28, True), (0, 2, 0, 2))
    vadd(cm, a.espacio("EspAbajo", 10), fill=1.0)
    vadd(cm, a.texto("Pie", "UNIFRANZ · INGENIERÍA DE SISTEMAS · PROGRAMACIÓN GRÁFICA Y MULTIMEDIA II",
                     fuente=("F_Archivo", "Medium", 13), color=CENIZA, esp=150, centro=True), (0, 0, 0, 30), "center")
    a.bp.modify()
    compile_bp(a.bp)
    ge = graph(a.bp, "EventGraph")
    cons = ge.find_event_node("Construct")
    prev = free_then_of_binds(ge)
    if prev is None:
        err("inicio: no se encontro el final de los binds")
        return a.bp
    idx = 4
    evs = {}
    for btn, ev in (("BtnJugar", "AlJugar"), ("BtnVolver", "AlVolver"), ("BtnControles", "AlControles"),
                    ("BtnOpciones", "AlOpciones"), ("BtnCreditos", "AlCreditos")):
        prev, evs[ev] = bind_click(ge, prev, btn, ev, cons, idx); idx += 1
    for ev, i in (("AlJugar", 1), ("AlVolver", 0)):
        ce = evs[ev]
        s = call(ge, "/Script/UMG.WidgetSwitcher:SetActiveWidgetIndex", ce, 300, 0)
        link(getv(ge, "Paneles", ce, 150, 200), pin(s, "self", IN_)); setv(pin(s, "Index", IN_), str(i)); link(then(ce), exec_in(s))
    abrir_encima(ge, evs["AlControles"], UI + "WBP_Controles.WBP_Controles_C", 10)
    abrir_encima(ge, evs["AlOpciones"], UI + "WBP_Opciones.WBP_Opciones_C", 10)
    abrir_encima(ge, evs["AlCreditos"], UI + "WBP_Creditos.WBP_Creditos_C", 10)
    # parpadeo de la U (como el tubo de la landing)
    tm = call(ge, KS + "K2_SetTimer", cons, 300 + idx * 330, 0)
    setv(pin(tm, "FunctionName", IN_), "Parpadeo"); setv(pin(tm, "Time", IN_), "0.08"); setv(pin(tm, "bLooping", IN_), "true")
    link(self_pin(ge, cons, 150 + idx * 330, 200), pin(tm, "Object", IN_))
    link(prev, exec_in(tm))
    # aplicar los ajustes guardados (brillo, volumen) al abrir el juego
    cw = create_widget(ge, UI + "WBP_Opciones.WBP_Opciones_C", owning_player(ge, cons, 450 + idx * 330, 250), cons, 600 + idx * 330, 0)
    cy = call(ge, UI + "WBP_Opciones.WBP_Opciones_C:CargarYAplicar", cons, 900 + idx * 330, 0)
    link(then(tm), exec_in(cw)); link(then(cw), exec_in(cy)); link(ret(cw), pin(cy, "self", IN_))
    pe = ge.add_custom_event_node("Parpadeo"); place(pe, cons, 0, 3200)
    rf = call(ge, KM + "RandomFloat", pe, 100, 250)
    ls = call(ge, KM + "Less_DoubleDouble", pe, 250, 250); link(ret(rf), pin(ls, "A", IN_)); setv(pin(ls, "B", IN_), "0.07")
    rr = call(ge, KM + "RandomFloatInRange", pe, 250, 400); setv(pin(rr, "Min", IN_), "0.12"); setv(pin(rr, "Max", IN_), "0.5")
    sel = call(ge, KM + "SelectFloat", pe, 450, 300); link(ret(rr), pin(sel, "A", IN_)); setv(pin(sel, "B", IN_), "1.0"); link(ret(ls), pin(sel, "bPickA", IN_))
    so = call(ge, "/Script/UMG.Widget:SetRenderOpacity", pe, 650, 0)
    link(getv(ge, "BtnTitU", pe, 500, 150), pin(so, "self", IN_)); link(ret(sel), pin(so, "InOpacity", IN_)); link(then(pe), exec_in(so))
    compile_bp(a.bp)
    return a.bp


# ================================================================================ 8) PlayerController: Esc / P
def build_pc():
    pc = unreal.load_asset(FPC + "BP_FirstPersonPlayerController")
    pz_c = unreal.load_class(None, UI + "WBP_Pausa.WBP_Pausa_C")
    L.add_member_variable(pc, "MenuPausa", L.get_object_reference_type(pz_c))
    compile_bp(pc)
    ge = graph(pc, "EventGraph")
    ev = ge.add_custom_event_node("AlternarPausa"); place(ev, ge.list_all_nodes()[0], 0, 2400)
    compile_bp(pc)
    for i, key in enumerate(("Escape", "P")):
        k = spawn_node(ge, "Entrada|KeyboardEvents|" + key, ev, -500, i * 200)
        if k is None:
            continue
        ok = False
        for prop in ("execute_when_paused", "b_execute_when_paused", "bExecuteWhenPaused"):
            try:
                k.set_editor_property(prop, True); ok = True; break
            except Exception:
                pass
        if not ok:
            err("no se pudo marcar %s como 'ejecutar en pausa'" % key)
        c = call(ge, FPC + "BP_FirstPersonPlayerController.BP_FirstPersonPlayerController_C:AlternarPausa", ev, -250, i * 200)
        link(pin(k, "Pressed", OUT_), exec_in(c))
    lc = call(ge, "/Script/Engine.Controller:IsLocalPlayerController", ev, 100, 250)
    b0 = branch(ge, ev, 250, 0); link(then(ev), exec_in(b0)); link(ret(lc), pin(b0, "Condition", IN_))
    mp = getv(ge, "MenuPausa", ev, 300, 300)
    iv = call(ge, KS + "IsValid", ev, 450, 300); link(mp, pin(iv, "Object", IN_))
    b1 = branch(ge, ev, 550, 0); link(then(b0, "then"), exec_in(b1)); link(ret(iv), pin(b1, "Condition", IN_))
    ivp = call(ge, "/Script/UMG.Widget:IsInViewport", ev, 700, 300); link(mp, pin(ivp, "self", IN_))
    b2 = branch(ge, ev, 850, 0); link(then(b1, "then"), exec_in(b2)); link(ret(ivp), pin(b2, "Condition", IN_))
    cont = call(ge, UI + "WBP_Pausa.WBP_Pausa_C:AlContinuar", ev, 1100, -150); link(then(b2, "then"), exec_in(cont)); link(mp, pin(cont, "self", IN_))
    # abrir (si el juego no esta ya pausado por otro menu)
    gp = call(ge, GS + "IsGamePaused", ev, 1000, 400)
    b3 = branch(ge, ev, 1150, 150); link(then(b1, "else"), exec_in(b3)); link(then(b2, "else"), exec_in(b3)); link(ret(gp), pin(b3, "Condition", IN_))
    cw = create_widget(ge, UI + "WBP_Pausa.WBP_Pausa_C", self_pin(ge, ev, 1250, 400), ev, 1400, 150)
    s = setvar(ge, "MenuPausa", ev, 1700, 150, src=ret(cw))
    add = call(ge, UW + "AddToViewport", ev, 1950, 150); setv(pin(add, "ZOrder", IN_), "20"); link(ret(cw), pin(add, "self", IN_))
    link(then(b3, "else"), exec_in(cw)); link(then(cw), exec_in(s)); link(then(s), exec_in(add))
    compile_bp(pc)
    return pc


# ================================================================================ 9) Personaje: sensibilidad + ajustes al empezar
def var_sensibilidad():
    ch = unreal.load_asset(FPC + "BP_FirstPersonCharacter")
    L.add_member_variable(ch, "Sensibilidad", L.get_basic_type_by_name("real"))
    compile_bp(ch)
    set_cdo(ch, {"Sensibilidad": 1.0})
    return ch


def build_personaje():
    ch = unreal.load_asset(FPC + "BP_FirstPersonCharacter")
    ge = graph(ch, "Aim")
    e = entry_of(ge)
    yaw = [n for n in ge.list_all_nodes() if "AddControllerYawInput" in L.get_node_title(n).replace(" ", "")][0]
    pit = [n for n in ge.list_all_nodes() if "AddControllerPitchInput" in L.get_node_title(n).replace(" ", "")][0]
    for tgt, ref in ((yaw, -150), (pit, 150)):
        vp = pin(tgt, "Val", IN_)
        srcs = list(P.list_connected_pins(vp))
        P.break_pin_links(vp)
        m = call(ge, KM + "Multiply_DoubleDouble", tgt, -200, 150)
        for s_ in srcs:
            link(s_, pin(m, "A", IN_))
        link(getv(ge, "Sensibilidad", tgt, -350, 250), pin(m, "B", IN_))
        link(ret(m), vp)
    # BeginPlay: medio segundo despues, cargar y aplicar los ajustes guardados
    ge = graph(ch, "EventGraph")
    bpl = ge.find_event_node("ReceiveBeginPlay")
    tm = call(ge, KS + "K2_SetTimer", bpl, 300, -250)
    setv(pin(tm, "FunctionName", IN_), "AplicarAjustes"); setv(pin(tm, "Time", IN_), "0.5")
    link(self_pin(ge, bpl, 150, -100), pin(tm, "Object", IN_))
    insert_after(then(bpl), exec_in(tm), then(tm))
    ev = ge.add_custom_event_node("AplicarAjustes"); place(ev, bpl, 0, -900)
    pc0 = call(ge, GS + "GetPlayerController", ev, 150, 200)
    cw = create_widget(ge, UI + "WBP_Opciones.WBP_Opciones_C", ret(pc0), ev, 300, 0)
    cy = call(ge, UI + "WBP_Opciones.WBP_Opciones_C:CargarYAplicar", ev, 600, 0)
    link(then(ev), exec_in(cw)); link(then(cw), exec_in(cy)); link(ret(cw), pin(cy, "self", IN_))
    compile_bp(ch)
    return ch


# ================================================================================ 10) Contador en la fase final
def build_salida_final():
    sf = unreal.load_asset(BP + "BP_SalidaFinal")
    L.add_member_variable(sf, "Contador", L.get_object_reference_type(unreal.UserWidget.static_class()))
    compile_bp(sf)
    ge = graph(sf, "IniciarFaseFinal")
    t2 = [n for n in ge.list_all_nodes() if "SetTimer" in L.get_node_title(n).replace(" ", "") and
          P.get_pin_value(pin(n, "FunctionName", IN_)) == "TiempoAgotado"]
    if not t2:
        err("IniciarFaseFinal: timer TiempoAgotado no encontrado")
    else:
        t2 = t2[0]
        pc0 = call(ge, GS + "GetPlayerController", t2, 150, 300)
        cw = create_widget(ge, UI + "WBP_Contador.WBP_Contador_C", ret(pc0), t2, 300, 250)
        s = setvar(ge, "Contador", t2, 600, 250, src=ret(cw))
        add = call(ge, UW + "AddToViewport", t2, 850, 250); setv(pin(add, "ZOrder", IN_), "5"); link(ret(cw), pin(add, "self", IN_))
        insert_after(then(t2), exec_in(cw), then(add))
        link(then(cw), exec_in(s)); link(then(s), exec_in(add))
    for fn in ("MsgVictoria", "TiempoAgotado"):
        ge = graph(sf, fn)
        sets = [n for n in ge.list_all_nodes() if n.get_class().get_name() == "K2Node_VariableSet" and has_pin(n, "Terminado")]
        if not sets:
            err("%s: set Terminado no encontrado" % fn); continue
        s0 = sets[0]
        gc = getv(ge, "Contador", s0, 100, 300)
        iv = call(ge, KS + "IsValid", s0, 250, 300); link(gc, pin(iv, "Object", IN_))
        b = branch(ge, s0, 300, 150); link(ret(iv), pin(b, "Condition", IN_))
        rf = call(ge, "/Script/UMG.Widget:RemoveFromParent", s0, 550, 150); link(gc, pin(rf, "self", IN_))
        targets = insert_after(then(s0), exec_in(b))
        link(then(b, "then"), exec_in(rf))
        for t in targets:
            link(then(rf), t); link(then(b, "else"), t)
    compile_bp(sf)
    return sf


# ======================================================================================== main
def main():
    if EAL.does_asset_exist(UI + "WBP_Pausa"):
        err("WBP_Pausa ya existe: este script ya se aplico. No se hace nada.")
        return
    try_block("fuentes", crear_fuentes)
    try_block("texturas", crear_texturas)
    try_block("ajustes (SaveGame + SoundMix)", crear_ajustes)
    try_block("variable Sensibilidad", var_sensibilidad)
    if "F_BigShoulders" not in FONTS:
        err("sin fuentes, se para"); return
    built = []
    # los WBP nuevos se copian de WBP_Reintentar antes de reestilizarlo
    for name, fn in (("WBP_Controles", build_controles), ("WBP_Creditos", build_creditos), ("WBP_Opciones", build_opciones),
                     ("WBP_Pausa", build_pausa), ("WBP_Contador", build_contador)):
        built.append(try_block(name, fn))
    r = try_block("pantallas de fin + mensajes", build_fines)
    built += (r or [])
    built.append(try_block("inicio (WBP_MenuConexion)", build_inicio))
    built.append(try_block("PlayerController (pausa)", build_pc))
    built.append(try_block("personaje (sensibilidad)", build_personaje))
    built.append(try_block("BP_SalidaFinal (contador)", build_salida_final))
    for d in (UIF, UIT):
        EAL.save_directory(d)
    for p in (UI + "BP_Ajustes", UI + "SM_Ajustes"):
        if EAL.does_asset_exist(p):
            save(unreal.load_asset(p))
    for b in built:
        if b is not None:
            save(b)


try:
    main()
except Exception:
    err(traceback.format_exc())
finally:
    flush(OUT)
    if QUIT:
        unreal.SystemLibrary.execute_console_command(None, "QUIT_EDITOR")
