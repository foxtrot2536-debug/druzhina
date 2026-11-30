class_name World
extends Node2D
## Couche sol : tuiles isométriques 64x32, brouillard de guerre, blocage, visibilité.

const TW := 64
const TH := 32
const WATER_IDS := [5, 6]

var map: Dictionary = {}
var tiles_tex: Texture2D
var blocked: Dictionary = {}      # "x,y" -> true
var explored: Dictionary = {}     # mémoire du joueur
var visible_tiles: Dictionary = {}  # actuellement vu (renommé : 'visible' est réservé par Node2D)
var water_frame := 0
var squad_ref: Squad = null
var _water_timer: Timer
var _vis_timer: Timer

static func key(t: Vector2i) -> String:
	return str(t.x, ",", t.y)

func load_map(path: String) -> void:
	map = Data.load_json(path)
	tiles_tex = load("res://assets/tiles/atlas_tiles.png")
	blocked.clear()
	for b in map.get("blocked_extra", []):
		blocked[key(Vector2i(b[0], b[1]))] = true
	for y in range(map["h"]):
		for x in range(map["w"]):
			if map["tiles"][y * map["w"] + x] in WATER_IDS:
				blocked[key(Vector2i(x, y))] = true
	_water_timer = Timer.new()
	_water_timer.wait_time = 0.45
	_water_timer.timeout.connect(func(): water_frame = 1 - water_frame; queue_redraw())
	add_child(_water_timer)
	_water_timer.start()
	_vis_timer = Timer.new()
	_vis_timer.wait_time = 0.25
	_vis_timer.timeout.connect(update_visibility)
	add_child(_vis_timer)
	_vis_timer.start()
	queue_redraw()

func tile_to_world(tx: int, ty: int) -> Vector2:
	# coin NORD de la tuile
	return Vector2((tx - ty) * 32.0, (tx + ty) * 16.0)

func tile_center(t: Vector2i) -> Vector2:
	return tile_to_world(t.x, t.y) + Vector2(32, 16)

func world_to_tile(p: Vector2) -> Vector2i:
	var tx := p.y / 32.0 + p.x / 64.0
	var ty := p.y / 32.0 - p.x / 64.0
	return Vector2i(roundi(tx), roundi(ty))

func in_bounds(t: Vector2i) -> bool:
	return t.x >= 0 and t.y >= 0 and t.x < map["w"] and t.y < map["h"]

func tile_id(t: Vector2i) -> int:
	if not in_bounds(t):
		return -1
	return map["tiles"][t.y * map["w"] + t.x]

func is_walkable(t: Vector2i) -> bool:
	return in_bounds(t) and not blocked.has(key(t)) and tile_id(t) not in WATER_IDS

func has_los(a: Vector2i, b: Vector2i) -> bool:
	# Bresenham sur la grille : bloqué si une case intermédiaire est bloquée
	var x0 := a.x
	var y0 := a.y
	var x1 := b.x
	var y1 := b.y
	var dx := absi(x1 - x0)
	var dy := -absi(y1 - y0)
	var sx := 1 if x0 < x1 else -1
	var sy := 1 if y0 < y1 else -1
	var err := dx + dy
	while true:
		if x0 == x1 and y0 == y1:
			return true
		if not (x0 == a.x and y0 == a.y) and blocked.has(key(Vector2i(x0, y0))):
			return false
		var e2 := 2 * err
		if e2 >= dy:
			err += dy
			x0 += sx
		if e2 <= dx:
			err += dx
			y0 += sy
	return true  # inaccessible (boucle infinie ci-dessus), requis par l'analyseur Godot

func reveal_radius(c: Vector2i, r: int) -> void:
	for yy in range(c.y - r, c.y + r + 1):
		for xx in range(c.x - r, c.x + r + 1):
			var t := Vector2i(xx, yy)
			if in_bounds(t) and Vector2(t).distance_to(Vector2(c)) <= r and has_los(c, t):
				visible_tiles[key(t)] = true
				explored[key(t)] = true
	queue_redraw()

func update_visibility() -> void:
	visible_tiles.clear()
	if squad_ref == null:
		return
	for u in squad_ref.units:
		if not u.alive():
			continue
		reveal_radius(u.tile, u.cdef["stats"]["perc"])
	queue_redraw()

func _draw() -> void:
	if map.is_empty():
		return
	var w: int = map["w"]
	var h: int = map["h"]
	for y in range(h):
		for x in range(w):
			var id: int = map["tiles"][y * w + x]
			if id in WATER_IDS:
				id = 5 if ((x + y + water_frame) % 2 == 0) else 6
			var sx := (id % 8) * TW
			var sy := (id / 8) * TH
			var p := tile_to_world(x, y)
			draw_texture_rect_region(tiles_tex, Rect2(p, Vector2(TW, TH)), Rect2(sx, sy, TW, TH))
	# brouillard de guerre (3 états)
	for y in range(h):
		for x in range(w):
			var k := key(Vector2i(x, y))
			var alpha := 0.0
			if not explored.has(k):
				alpha = 0.93
			elif not visible_tiles.has(k):
				alpha = 0.45
			if alpha > 0.0:
				var p := tile_to_world(x, y)
				var pts := PackedVector2Array([
					p + Vector2(32, 0), p + Vector2(64, 16), p + Vector2(32, 32), p + Vector2(0, 16)])
				draw_colored_polygon(pts, Color(0.02, 0.02, 0.03, alpha))
