class_name CamRig
extends Camera2D
## Caméra : 3 niveaux de zoom (Z1 éloigné par défaut, façon Syndicate),
## panoramique bords d'écran, clamp sur la carte.

const ZOOMS := [0.45, 0.9, 1.8]   # Z1 / Z2 / Z3 (perso ~12-16 px à Z1 sur 1280x720)
var zi := 0
var map_rect: Rect2 = Rect2()  # Rect2 n'a pas de constante ZERO en Godot 4

func setup(bounds: Rect2) -> void:
	map_rect = bounds
	zoom = Vector2.ONE * ZOOMS[zi]
	position_smoothing_enabled = true
	position_smoothing_speed = 8.0
	make_current()

func zoom_step(dir: int) -> void:
	zi = clampi(zi + dir, 0, ZOOMS.size() - 1)
	zoom = Vector2.ONE * ZOOMS[zi]
	if get_parent().has_method("hud"):
		pass

func zoom_name() -> String:
	return "Z%d" % (zi + 1)

func _process(delta: float) -> void:
	var m := get_viewport().get_mouse_position()
	var vp := get_viewport().get_visible_rect().size
	var sp := 900.0 * delta / zoom.x
	if m.x < 24:
		position.x -= sp
	if m.x > vp.x - 24:
		position.x += sp
	if m.y < 24:
		position.y -= sp
	if m.y > vp.y - 24:
		position.y += sp
	position.x = clampf(position.x, map_rect.position.x, map_rect.end.x)
	position.y = clampf(position.y, map_rect.position.y, map_rect.end.y)
