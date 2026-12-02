extends Node
## Settings kept on the device (user://settings.cfg). Read with Settings.get_value("sound", true).
const PATH: String = "user://settings.cfg"
var cfg: ConfigFile = ConfigFile.new()


func _init() -> void:
	cfg.load(PATH)


func get_value(key: String, fallback: Variant) -> Variant:
	return cfg.get_value("game", key, fallback)


func set_value(key: String, value: Variant) -> void:
	cfg.set_value("game", key, value)
	cfg.save(PATH)
