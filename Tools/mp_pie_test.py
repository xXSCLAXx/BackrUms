import unreal
s = unreal.get_default_object(unreal.LevelEditorPlaySettings)
log = []
for p in ["play_number_of_clients", "play_net_mode", "run_under_one_process"]:
    try: log.append("%s=%s" % (p, s.get_editor_property(p)))
    except Exception as e: log.append("%s ERR %s" % (p, e))
open("C:/Users/sevic/Documents/Unreal Projects/BackrUrms 5.8/Tools/mp_pie_prev.txt", "w").write("\n".join(log))
les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
les.load_level("/Game/BackrUms/Maps/LVL_Combined")
s.set_editor_property("play_number_of_clients", 2)
s.set_editor_property("play_net_mode", unreal.PlayNetMode.PIE_LISTEN_SERVER)
les.editor_request_begin_play()
unreal.log("[MP] PIE solicitado: " + " | ".join(log))
