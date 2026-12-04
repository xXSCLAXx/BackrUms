import unreal
OUT = "C:/Users/sevic/Documents/Unreal Projects/BackrUrms 5.8/Tools/mp_probe.txt"
lines=[]
def w(s): lines.append(str(s))
E=unreal.EditorUtilityLibrary
for f in ["add_source_widget","find_source_widget_by_name","cast_to_widget_blueprint"]:
    w("%s: %s" % (f, getattr(E,f).__doc__))
G=unreal.BlueprintGraphEditor
for f in ["add_macro_node","create_node_from_name","add_component_bound_event_node","list_component_events","add_custom_event_node","add_get_member_variable_node","add_set_member_variable_node"]:
    w("%s: %s" % (f, getattr(G,f).__doc__))
L=unreal.BlueprintEditorLibrary
for f in ["add_member_variable","get_basic_type_by_name","get_class_reference_type","get_object_reference_type","add_function_graph","rename_graph","find_graph","remove_unused_nodes"]:
    w("%s: %s" % (f, getattr(L,f).__doc__))
eal=unreal.EditorAssetLibrary
if eal.does_asset_exist("/Game/ZZ_Tmp/BP_TmpProbe"): w("del %s" % eal.delete_asset("/Game/ZZ_Tmp/BP_TmpProbe"))
try: w("del dir %s" % eal.delete_directory("/Game/ZZ_Tmp"))
except Exception as e: w(e)
open(OUT,"w",encoding="utf-8").write("\n".join(lines))
