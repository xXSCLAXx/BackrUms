# Genera el texto de portapapeles de un Custom Event "Run on Server" + "Reliable" para BP_FirstPersonCharacter
import uuid, os, sys
NAME = sys.argv[1] if len(sys.argv) > 1 else "Srv_InteractuarPuerta"
BPC = "/Game/FirstPerson/Blueprints/BP_FirstPersonCharacter.BP_FirstPersonCharacter_C"
# FUNC_Public|BlueprintCallable|BlueprintEvent (por defecto) + FUNC_Net|FUNC_NetReliable|FUNC_NetServer
FLAGS = 0x00020000 | 0x04000000 | 0x08000000 | 0x40 | 0x80 | 0x00200000
g = lambda: uuid.uuid4().hex.upper()
ng = g()
common = 'PinType.PinValueType=(),PinType.ContainerType=None,PinType.bIsReference=False,PinType.bIsConst=False,PinType.bIsWeakPointer=False,PinType.bIsUObjectWrapper=False,PinType.bSerializeAsSinglePrecisionFloat=False,PersistentGuid=00000000000000000000000000000000,bHidden=False,bNotConnectable=False,bDefaultValueIsReadOnly=False,bDefaultValueIsIgnored=False,bAdvancedView=False,bOrphanedPin=False,'
t = (f'Begin Object Class=/Script/BlueprintGraph.K2Node_CustomEvent Name="K2Node_CustomEvent_0" ExportPath="/Script/BlueprintGraph.K2Node_CustomEvent\'/Game/FirstPerson/Blueprints/BP_FirstPersonCharacter.BP_FirstPersonCharacter:EventGraph.K2Node_CustomEvent_0\'"\r\n'
     f'   CustomFunctionName="{NAME}"\r\n'
     f'   FunctionFlags={FLAGS}\r\n'
     f'   NodePosX=0\r\n   NodePosY=1600\r\n'
     f'   NodeGuid={ng}\r\n'
     f'   CustomProperties Pin (PinId={g()},PinName="OutputDelegate",Direction="EGPD_Output",PinType.PinCategory="delegate",PinType.PinSubCategory="",PinType.PinSubCategoryObject=None,PinType.PinSubCategoryMemberReference=(MemberParent="/Script/Engine.BlueprintGeneratedClass\'{BPC}\'",MemberName="{NAME}",MemberGuid={ng}),{common})\r\n'
     f'   CustomProperties Pin (PinId={g()},PinName="then",Direction="EGPD_Output",PinType.PinCategory="exec",PinType.PinSubCategory="",PinType.PinSubCategoryObject=None,PinType.PinSubCategoryMemberReference=(),{common})\r\n'
     'End Object\r\n')
open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "mp_srv_event.t3d"), "w", encoding="ascii", newline="").write(t)
print(FLAGS)
