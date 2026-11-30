class_name Unit
extends Node2D
## Unité (héros ou ennemi) : orientation 8 directions, animation par frames,
## déplacement le long d'un chemin A*, combat, IA de patrouille.

signal died(u: Unit)

const STATE_FRAMES := {"idle": [0, 1], "walk": [2, 3, 4, 5], "attack": [6, 7, 8], "death": [9, 10]}

var cdef: Dictionary = {}        # définition (héros ou ennemi)
var is_player := false
var weapon_id := ""
var weapon: Dictionary = {}
var hp := 10
var max_hp := 10
var tile: Vector2i = Vector2i.ZERO
var path_tiles: Array[Vector2i] = []  # renommé : 'path' est réservé par Node
var dir_idx := 0                 # 0=s 1=sw 2=w 3=nw 4=n 5=ne 6=e 7=se
var state := "idle"
var frame := 0
var anim_t := 0.0
var speed_px := 90.0
var target: Unit = null
var patrol: Array = []
var patrol_i := 0
var alert := false
var buff_t := 0.0
var buff_prec := 0
var hit_done := false
var repath_t := 0.0
var dead_t := 0.0
var world: World = null
var atlas_tex: Texture2D = null
var atlas_meta: Dictionary = {}
var atlas_row := 0
var selected := false
var squad: Squad = null

func setup(p_def: Dictionary, p_is_player: bool, p_world: World, p_atlas_tex: Texture2D,
		p_atlas_meta: Dictionary, p_atlas_row: int, spawn_tile: Vector2i, p_weapon_id: String, p_squad: Squad) -> void:
	cdef = p_def
	is_player = p_is_player
	world = p_world
	atlas_tex = p_atlas_tex
	atlas_meta = p_atlas_meta
	atlas_row = p_atlas_row
	weapon_id = p_weapon_id
	weapon = Data.item(p_weapon_id)
	squad = p_squad
	var st: Dictionary = cdef["stats"]
	max_hp = st["pv"] * 10
	hp = max_hp
	speed_px = (1.0 + st["vit"] * 0.12) * 64.0
	tile = spawn_tile
	position = world.tile_center(spawn_tile)
	dir_idx = 0

func alive() -> bool:
	return hp > 0

func prec() -> int:
	return cdef["stats"]["prec"] + buff_prec

func def_total() -> int:
	return cdef["stats"]["def"]

func _process(delta: float) -> void:
	if not alive():
		state = "death"
		dead_t += delta
		anim_t += delta * 4.0
		var fr: Array = STATE_FRAMES["death"]
		frame = fr[mini(int(anim_t), fr.size() - 1)]
		queue_redraw()
		return
	if buff_t > 0.0:
		buff_t -= delta
		if buff_t <= 0.0:
			buff_prec = 0
	if is_player:
		_process_player(delta)
	else:
		_process_ai(delta)
	var fr: Array = STATE_FRAMES[state]
	var fps: float = cdef.get("gait_fps", 6.0)
	if state == "attack":
		fps = 6.0
	anim_t += delta * fps
	if state == "attack":
		var fi := int(anim_t) % fr.size()
		if fi == 0:
			hit_done = false
		if fi == 1 and not hit_done:
			hit_done = true
			_apply_damage()
		if target == null or not _in_range(target):
			state = "idle"
	frame = fr[int(anim_t) % fr.size()]
	queue_redraw()

func _process_player(delta: float) -> void:
	if target != null and not target.alive():
		target = null
	if target != null:
		if _in_range(target) and world.has_los(tile, target.tile):
			state = "attack"
			dir_idx = _dir_to(target.tile)
			path_tiles.clear()
		else:
			repath_t -= delta
			if repath_t <= 0.0:
				repath_t = 0.5
				path_tiles = Squad.astar(world, tile, target.tile)
			_move_along(delta)
	else:
		_move_along(delta)

func _process_ai(delta: float) -> void:
	if not alert:
		for u in squad.units:
			if u.alive() and world.visible_tiles.has(World.key(u.tile)):
				if _dist_tiles(u) <= cdef["stats"]["perc"] and world.has_los(tile, u.tile):
					alert = true
					break
	if alert:
		var best: Unit = null
		var bd := 9999.0
		for u in squad.units:
			if not u.alive() or not world.visible_tiles.has(World.key(u.tile)):
				continue
			var d := _dist_tiles(u)
			if d < bd and world.has_los(tile, u.tile):
				bd = d
				best = u
		if best == null:
			alert = false
		else:
			target = best
			if _in_range(best) and world.has_los(tile, best.tile):
				state = "attack"
				path_tiles.clear()
				dir_idx = _dir_to(best.tile)
			else:
				repath_t -= delta
				if repath_t <= 0.0:
					repath_t = 0.6
					path_tiles = Squad.astar(world, tile, best.tile)
				_move_along(delta)
	else:
		if patrol.size() > 0:
			if path_tiles.is_empty():
				var pt: Vector2i = patrol[patrol_i % patrol.size()]
				if pt != tile:
					path_tiles = Squad.astar(world, tile, pt)
				else:
					patrol_i += 1
			_move_along(delta)
		else:
			state = "idle"

func _move_along(delta: float) -> void:
	if path_tiles.is_empty():
		if state != "attack":
			state = "idle"
		return
	state = "walk"
	var next: Vector2i = path_tiles[0]
	var tp := world.tile_center(next)
	var d := tp - position
	var dist := d.length()
	dir_idx = _dir_to(next)
	var step := speed_px * delta
	if dist <= step:
		position = tp
		tile = next
		path_tiles.pop_front()
		if path_tiles.is_empty() and state != "attack":
			state = "idle"
	else:
		position += d / dist * step

func _dist_tiles(u: Unit) -> float:
	return Vector2(tile).distance_to(Vector2(u.tile))

func _in_range(u: Unit) -> bool:
	return _dist_tiles(u) <= weapon.get("range", 1) + 0.5

func _dir_to(t: Vector2i) -> int:
	var dx := t.x - tile.x
	var dy := t.y - tile.y
	if dx == 0 and dy == 0:
		return dir_idx
	# vecteur écran (iso) : e->0°, s->90° (horaire)
	var sd := Vector2((dx - dy) * 32.0, (dx + dy) * 16.0)
	var deg := rad_to_deg(atan2(sd.y, sd.x))
	return (int(roundi(deg / 45.0)) + 6) % 8

func _apply_damage() -> void:
	if target == null or not target.alive():
		return
	var dmg: float = weapon.get("dmg", 3) + prec() * 0.5 - target.def_total() * 0.5
	dmg = maxi(1, int(dmg))
	target.hp -= dmg
	if target.hp <= 0:
		target.hp = 0
		died.emit(target)

func _draw() -> void:
	var sx: int = frame * atlas_meta["stride_x"]
	var sy: int = (atlas_row + dir_idx) * atlas_meta["stride_y"]
	var mod := Color(1, 1, 1, 1)
	if not is_player:
		var k := World.key(tile)
		if world.visible_tiles.has(k):
			mod = Color(1, 1, 1, 1)
		elif world.explored.has(k):
			mod = Color(1, 1, 1, 0.25)
		else:
			return  # hors de vue : non dessiné
	draw_texture_rect_region(atlas_tex, Rect2(-12, -32, 24, 32), Rect2(sx, sy, 24, 32), mod)
	if selected and is_player:
		var c: Array = cdef["color"]
		var ring := PackedVector2Array()
		for i in range(33):
			var a := TAU * float(i) / 32.0
			ring.append(Vector2(0, -2) + Vector2(cos(a), sin(a)) * 13.0)
		draw_polyline(ring, Color(c[0] / 255.0, c[1] / 255.0, c[2] / 255.0, 1), 2.0)
	if hp < max_hp or selected:
		draw_rect(Rect2(-12, -42, 24, 4), Color(0, 0, 0, 0.7))
		draw_rect(Rect2(-11, -41, 22.0 * float(hp) / float(max_hp), 2), Color(0.3, 0.9, 0.3, 1))
