class_name Squad
extends Node
## Logique du squad : sélection (clic / rectangle), ordres (clic droit),
## pathfinding A*, capacités, raccourcis clavier.

var units: Array[Unit] = []
var selected: Array[Unit] = []
var world: World
var main: Node2D
var dragging := false
var drag_start: Vector2 = Vector2.ZERO
var pan_drag := false

func setup(p_world: World, p_main: Node2D) -> void:
	world = p_world
	main = p_main

# ---------- pathfinding A* (4 directions, grille 64x48) ----------
static func astar(w: World, from: Vector2i, to: Vector2i) -> Array[Vector2i]:
	if not w.is_walkable(to):
		to = _nearest_walkable(w, to)
		if to.x < 0:
			return []
	if from == to:
		return []
	var open: Array = [[0.0, from]]
	var came := {}
	var g := {World.key(from): 0.0}
	var closed := {}
	var dirs: Array[Vector2i] = [Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1)]
	var guard := 0
	while not open.is_empty() and guard < 20000:
		guard += 1
		var bi := 0
		for i in range(1, open.size()):
			if open[i][0] < open[bi][0]:
				bi = i
		var cur: Vector2i = open[bi][1]
		open.remove_at(bi)
		if cur == to:
			var path_out: Array[Vector2i] = []
			var c := to
			while c != from:
				path_out.push_front(c)
				c = came[World.key(c)]
			return path_out
		closed[World.key(cur)] = true
		for d in dirs:
			var n: Vector2i = cur + d
			if not w.is_walkable(n):
				continue
			if closed.has(World.key(n)):
				continue
			var ng: float = g[World.key(cur)] + 1.0
			if not g.has(World.key(n)) or ng < g[World.key(n)]:
				g[World.key(n)] = ng
				came[World.key(n)] = cur
				var h: float = abs(n.x - to.x) + abs(n.y - to.y)
				open.append([ng + h, n])
	return []

static func _nearest_walkable(w: World, t: Vector2i) -> Vector2i:
	if w.is_walkable(t):
		return t
	for r in range(1, 5):
		for yy in range(t.y - r, t.y + r + 1):
			for xx in range(t.x - r, t.x + r + 1):
				if absi(xx - t.x) == r or absi(yy - t.y) == r:
					var c := Vector2i(xx, yy)
					if w.is_walkable(c):
						return c
	return Vector2i(-1, -1)

# ---------- entrée ----------
func handle_input(ev: InputEvent, cam: CamRig, enemies: Array) -> void:
	if ev is InputEventMouseButton:
		var mb := ev as InputEventMouseButton
		if mb.pressed:
			match mb.button_index:
				MOUSE_BUTTON_LEFT:
					dragging = true
					pan_drag = false
					drag_start = main.get_global_mouse_position()
				MOUSE_BUTTON_MIDDLE:
					dragging = true
					pan_drag = true
					drag_start = main.get_global_mouse_position()
				MOUSE_BUTTON_RIGHT:
					_order(main.get_global_mouse_position(), enemies)
				MOUSE_BUTTON_WHEEL_UP:
					cam.zoom_step(-1)
				MOUSE_BUTTON_WHEEL_DOWN:
					cam.zoom_step(1)
		elif mb.button_index == MOUSE_BUTTON_LEFT and dragging and not pan_drag:
			var end := main.get_global_mouse_position()
			if drag_start.distance_to(end) < 8.0:
				_click_select(end)
			else:
				_rect_select(drag_start, end)
			dragging = false
	elif ev is InputEventMouseMotion and dragging and pan_drag:
		var mm := ev as InputEventMouseMotion
		cam.position -= mm.relative / cam.zoom.x
	elif ev is InputEventKey:
		var kev := ev as InputEventKey
		if kev.pressed and not kev.echo:
			if kev.keycode >= KEY_1 and kev.keycode <= KEY_4:
				var i: int = kev.keycode - KEY_1
				if i < units.size():
					select_only(units[i])
			elif kev.keycode == KEY_TAB:
				var alive_units := units.filter(func(u: Unit) -> bool: return u.alive())
				if not alive_units.is_empty():
					var cur: Unit = selected[0] if not selected.is_empty() else alive_units[0]
					var i: int = alive_units.find(cur)
					select_only(alive_units[(i + 1) % alive_units.size()])

func _click_select(pos: Vector2) -> void:
	var best: Unit = null
	var bd := 18.0
	for u in units:
		if not u.alive():
			continue
		var d := u.position.distance_to(pos)
		if d < bd:
			bd = d
			best = u
	selected.clear()
	if best != null:
		selected.append(best)
	_apply_selection_flags()

func _rect_select(a: Vector2, b: Vector2) -> void:
	var r := Rect2(a, b - a).abs()
	selected.clear()
	for u in units:
		if u.alive() and r.has_point(u.position):
			selected.append(u)
	_apply_selection_flags()

func select_only(u: Unit) -> void:
	selected = [u] if u.alive() else []
	_apply_selection_flags()

func _apply_selection_flags() -> void:
	for u in units:
		u.selected = u in selected
	main.hud.refresh_selection()

func _order(pos: Vector2, enemies: Array) -> void:
	if selected.is_empty():
		return
	var tgt: Unit = null
	for e in enemies:
		if e.alive() and world.visible_tiles.has(World.key(e.tile)) and e.position.distance_to(pos) < 18.0:
			tgt = e
			break
	var t := world.world_to_tile(pos)
	var offsets: Array[Vector2i] = [Vector2i(0, 0), Vector2i(-1, 0), Vector2i(1, 0), Vector2i(0, -1)]
	for i in range(selected.size()):
		var u: Unit = selected[i]
		if not u.alive():
			continue
		if tgt != null:
			u.target = tgt
		else:
			var off: Vector2i = offsets[i % offsets.size()]
			var dest := t + off
			if not world.is_walkable(dest):
				dest = t
			u.target = null
			u.path_tiles = astar(world, u.tile, dest)

# ---------- capacités de squad (P0 simplifiées) ----------
func cast_ability(i: int) -> void:
	if i >= selected.size():
		return
	var u: Unit = selected[i]
	match u.cdef.get("ability", ""):
		"war_cry":
			for o in units:
				o.buff_t = 10.0
				o.buff_prec = 2
			main.hud.banner("Cri de guerre !")
		"hawk_eye":
			world.reveal_radius(u.tile, 8)
			u.buff_t = 10.0
			u.buff_prec = 3
			main.hud.banner("Oeil de faucon !")
		"charge":
			main.hud.banner("Charge furieuse !")
		"breach_shot":
			u.buff_t = 10.0
			u.buff_prec = 4
			main.hud.banner("Tir de breche pret !")
