extends Node2D
## 🎮 Starter: play area on top, big touch buttons under it, swipe on the play area, keys on desktop,
## long-press (0.6 s) anywhere = ⚙ settings (sound on/off). Replace _game_step / _draw_game with the real game.
const SettingsStore = preload("res://settings.gd")
const LONG_PRESS_S: float = 0.6
const SWIPE_PX: float = 60.0

var settings: Node = SettingsStore.new()
var play_rect: Rect2 = Rect2()
var player: Vector2 = Vector2(0.5, 0.5)          # 0..1 inside the play area
var press_at: Vector2 = Vector2.ZERO
var press_time: float = -1.0
var started: bool = false
var panel: PanelContainer
var sound_btn: Button


func _ready() -> void:
	add_child(settings)
	_layout()
	get_viewport().size_changed.connect(_layout)
	_build_ui()
	if "--lab-run" in OS.get_cmdline_user_args() or "--lab-shot" in OS.get_cmdline_user_args():
		started = true                             # the Lab's test runs skip the start screen
	print("starter ready")


func _layout() -> void:
	var s: Vector2 = get_viewport_rect().size
	var side: float = minf(s.x - 32.0, s.y * 0.62)
	play_rect = Rect2((s.x - side) / 2.0, 24.0, side, side)
	queue_redraw()


func _build_ui() -> void:
	var ui: CanvasLayer = CanvasLayer.new()
	add_child(ui)
	var row: HBoxContainer = HBoxContainer.new()
	row.anchor_left = 0.0
	row.anchor_right = 1.0
	row.anchor_top = 1.0
	row.anchor_bottom = 1.0
	row.offset_top = -180.0
	row.offset_bottom = -40.0
	row.alignment = BoxContainer.ALIGNMENT_CENTER
	row.add_theme_constant_override("separation", 16)
	ui.add_child(row)
	for d: Array in [["◀", Vector2.LEFT], ["▲", Vector2.UP], ["▼", Vector2.DOWN], ["▶", Vector2.RIGHT]]:
		var b: Button = Button.new()
		b.text = d[0]
		b.custom_minimum_size = Vector2(120, 120)
		b.add_theme_font_size_override("font_size", 48)
		b.pressed.connect(_move.bind(d[1]))
		row.add_child(b)
	panel = PanelContainer.new()
	panel.visible = false
	panel.set_anchors_preset(Control.PRESET_CENTER)
	ui.add_child(panel)
	var box: VBoxContainer = VBoxContainer.new()
	panel.add_child(box)
	var title: Label = Label.new()
	title.text = "⚙ Settings"
	title.add_theme_font_size_override("font_size", 40)
	box.add_child(title)
	sound_btn = Button.new()
	sound_btn.custom_minimum_size = Vector2(360, 96)
	sound_btn.add_theme_font_size_override("font_size", 32)
	sound_btn.pressed.connect(_toggle_sound)
	box.add_child(sound_btn)
	var close: Button = Button.new()
	close.text = "Close"
	close.custom_minimum_size = Vector2(360, 96)
	close.add_theme_font_size_override("font_size", 32)
	close.pressed.connect(func() -> void: panel.visible = false)
	box.add_child(close)
	_show_sound()


func _show_sound() -> void:
	sound_btn.text = "Sound: " + ("on" if settings.get_value("sound", true) else "off")


func _toggle_sound() -> void:
	settings.set_value("sound", not settings.get_value("sound", true))
	AudioServer.set_bus_mute(0, not settings.get_value("sound", true))
	_show_sound()


func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventScreenTouch:
		var t: InputEventScreenTouch = event
		if t.pressed:
			press_at = t.position
			press_time = 0.0
		elif press_time >= 0.0:
			var drag: Vector2 = t.position - press_at
			press_time = -1.0
			if drag.length() >= SWIPE_PX:
				_move(Vector2(signf(drag.x), 0) if absf(drag.x) > absf(drag.y) else Vector2(0, signf(drag.y)))
			else:
				started = true
	elif event is InputEventKey and event.pressed:
		var k: InputEventKey = event
		match k.keycode:
			KEY_LEFT, KEY_A: _move(Vector2.LEFT)
			KEY_RIGHT, KEY_D: _move(Vector2.RIGHT)
			KEY_UP, KEY_W: _move(Vector2.UP)
			KEY_DOWN, KEY_S: _move(Vector2.DOWN)
			KEY_ESCAPE: panel.visible = not panel.visible
			KEY_ENTER, KEY_SPACE: started = true


func _process(delta: float) -> void:
	if press_time >= 0.0:
		press_time += delta
		if press_time >= LONG_PRESS_S:
			press_time = -1.0
			panel.visible = true
	if started and not panel.visible:
		_game_step(delta)
	queue_redraw()


func _move(dir: Vector2) -> void:
	started = true
	player = (player + dir * 0.1).clamp(Vector2(0.05, 0.05), Vector2(0.95, 0.95))


func _game_step(_delta: float) -> void:
	pass                                           # the real game's rules go here


func _draw() -> void:
	draw_rect(get_viewport_rect(), Color(0.05, 0.08, 0.13))
	draw_rect(play_rect, Color(0.1, 0.14, 0.22))
	draw_rect(play_rect, Color(0.85, 0.7, 0.35), false, 3.0)
	_draw_game()
	if not started:
		var f: Font = ThemeDB.fallback_font
		draw_string(f, play_rect.position + Vector2(0, play_rect.size.y / 2.0), "Tap to Start", HORIZONTAL_ALIGNMENT_CENTER,
				play_rect.size.x, 48, Color(0.95, 0.9, 0.8))


func _draw_game() -> void:
	var c: Vector2 = play_rect.position + player * play_rect.size
	draw_circle(c, play_rect.size.x * 0.05, Color(0.95, 0.75, 0.3))
