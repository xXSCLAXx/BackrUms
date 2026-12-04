# Genera mp_menu_widgets.t3d (texto de portapapeles del diseñador UMG para WBP_MenuConexion)
import os
WB="/Game/BackrUms/Network/WBP_MenuConexion.WBP_MenuConexion:WidgetTree"
def obj(cls, name, body, subs=""):
    return f'Begin Object Class=/Script/UMG.{cls} Name="{name}" ExportPath="/Script/UMG.{cls}\'{WB}.{name}\'"\r\n{subs}{body}End Object\r\n'
def slots(parent_cls, parent, slot_cls, children, slot_props):
    s=""; decl=""; arr=""
    for i,(ccls,cname) in enumerate(children):
        sn=f"{slot_cls}_{i}"
        decl+=f'   Begin Object Class=/Script/UMG.{slot_cls} Name="{sn}" ExportPath="/Script/UMG.{slot_cls}\'{WB}.{parent}.{sn}\'"\r\n   End Object\r\n'
        s+=f'   Begin Object Name="{sn}" ExportPath="/Script/UMG.{slot_cls}\'{WB}.{parent}.{sn}\'"\r\n{slot_props(i)}      Parent="/Script/UMG.{parent_cls}\'{parent}\'"\r\n      Content="/Script/UMG.{ccls}\'{cname}\'"\r\n   End Object\r\n'
        arr+=f'   Slots({i})="/Script/UMG.{slot_cls}\'{sn}\'"\r\n'
    return decl+s+arr
def txt(name, key, value, size, extra=""):
    return obj("TextBlock", name, f'   Text=NSLOCTEXT("MenuConexion", "{key}", "{value}")\r\n   Font=(FontObject="/Script/Engine.Font\'/Engine/EngineFonts/Roboto.Roboto\'",TypefaceFontName="Bold",Size={size})\r\n   Justification=Center\r\n{extra}')
out=""
out+=obj("Border","FondoMenu",
  '   BrushColor=(R=0.015000,G=0.015000,B=0.020000,A=1.000000)\r\n   bExpandedInDesigner=True\r\n',
  slots("Border","FondoMenu","BorderSlot",[("VerticalBox","CajaMenu")],
        lambda i:'      Padding=(Left=40.000000,Top=40.000000,Right=40.000000,Bottom=40.000000)\r\n      HorizontalAlignment=HAlign_Center\r\n      VerticalAlignment=VAlign_Center\r\n'))
out+='Begin Object Class=/Script/UMGEditor.WidgetSlotPair Name="WidgetSlotPair_0" ExportPath="/Script/UMGEditor.WidgetSlotPair\'/Engine/Transient.WidgetSlotPair_0\'"\r\n   WidgetName="FondoMenu"\r\nEnd Object\r\n'
kids=[("TextBlock","TxtTitulo"),("TextBlock","TxtAyuda"),("EditableTextBox","TxtIP"),("Button","BtnHostear"),("Button","BtnUnirse"),("Button","BtnLocal"),("Button","BtnSalir")]
pads={0:"Top=0.000000,Bottom=20.000000",1:"Top=0.000000,Bottom=20.000000",2:"Top=0.000000,Bottom=16.000000"}
out+=obj("VerticalBox","CajaMenu","   bExpandedInDesigner=True\r\n",
  slots("VerticalBox","CajaMenu","VerticalBoxSlot",kids,
        lambda i:f'      Padding=(Left=0.000000,{pads.get(i,"Top=6.000000,Bottom=6.000000")},Right=0.000000)\r\n      HorizontalAlignment=HAlign_Fill\r\n'))
out+=txt("TxtTitulo","Titulo","BACKRUMS - MULTIJUGADOR POR IP",30)
out+=txt("TxtAyuda","Ayuda","Host: pulsa HOSTEAR y pasa tu IP local al otro jugador.\\nCliente: escribe la IP del host y pulsa UNIRSE.",13,"   AutoWrapText=True\r\n")
out+=obj("EditableTextBox","TxtIP",'   HintText=NSLOCTEXT("MenuConexion", "HintIP", "IP del host (ej. 192.168.1.10)")\r\n   MinimumDesiredWidth=420.000000\r\n   Justification=Center\r\n   bIsVariable=True\r\n')
for bname,tname,key,label in [("BtnHostear","TxtBtnHostear","BtnHost","HOSTEAR PARTIDA"),("BtnUnirse","TxtBtnUnirse","BtnJoin","UNIRSE POR IP"),("BtnLocal","TxtBtnLocal","BtnLocal","JUGAR LOCAL (PANTALLA DIVIDIDA)"),("BtnSalir","TxtBtnSalir","BtnQuit","SALIR")]:
    out+=obj("Button",bname,"   bIsVariable=True\r\n   bExpandedInDesigner=True\r\n",
             slots("Button",bname,"ButtonSlot",[("TextBlock",tname)],lambda i:'      Padding=(Left=12.000000,Top=8.000000,Right=12.000000,Bottom=8.000000)\r\n'))
    out+=obj("TextBlock",tname,f'   Text=NSLOCTEXT("MenuConexion", "{key}", "{label}")\r\n   ColorAndOpacity=(SpecifiedColor=(R=0.020000,G=0.020000,B=0.020000,A=1.000000))\r\n   Font=(FontObject="/Script/Engine.Font\'/Engine/EngineFonts/Roboto.Roboto\'",TypefaceFontName="Bold",Size=16)\r\n   Justification=Center\r\n')
open(os.path.join(os.path.dirname(os.path.abspath(__file__)),"mp_menu_widgets.t3d"),"w",encoding="ascii",newline="").write(out)
