class_name Main
extends Node2D
## DRUZHINA — prototype P0. Assemble monde + entités (y-sort) + squad + caméra + HUD.

var world: World
var entities: Node2D
var squad: Squad
var cam: CamRig
var hud: HUD
var enemies: Array[Unit] = []
var mission_done := false

const BUILDING_SIZE := {
	"palisade": [1, 1], "izba": [2, 2], "khorom": [3, 3], "church": [3, 3],
	"tower": [2, 2], "gate": [3, 1], "cathedral": [5, 5], "taverne": [3, 2],
}

func _ready() -> void:
	world = World.new()
	world.name = "World"
	add_child(world)
	world.load_map("res://maps/map01.json")

	entities = Node2D.new()
	entities.name = "Entities"
	entities.y_sort_enabled = true
	add_child(entities)
	_build_buildings()
	_build_props()

	squad = Squad.new()
	squad.name = "Squad"
	add_child(squad)
	squad.setup(world, self)
	world.squad_ref = squad
	_spawn_squad()
	_spawn_enemies()

	cam = CamRig.new()
	cam.name = "Cam"
	add_child(cam)
	# bornes correctes de la carte (le coin ouest a des x négatifs en iso !)
	var mw: int = world.map["w"]
	var mh: int = world.map["h"]
	var min_x := world.tile_to_world(0, mh - 1).x - 128
	var max_x := world.tile_to_world(mw - 1, 0).x + 128
	var min_y := -420  # marge pour la hauteur des bâtiments
	var max_y := world.tile_to_world(mw - 1, mh - 1).y + 128
	cam.setup(Rect2(Vector2(min_x, min_y), Vector2(max_x - min_x, max_y - min_y)))
	var sp0: Array = world.map["spawns"]["squad"][0]
	var spawn_tile := Vector2i(sp0[0], sp0[1])
	cam.position = world.tile_center(spawn_tile)
	world.reveal_radius(spawn_tile, 16)  # zone de départ visible malgré le brouillard

	hud = HUD.new()
	hud.name = "HUD"
	add_child(hud)
	hud.setup(self)

func _build_buildings() -> void:
	var bmeta: Dictionary = Data.buildings_meta()
	for b in world.map["buildings"]:
		var m: Dictionary = bmeta[b["type"]]
		var sz: Array = BUILDING_SIZE[b["type"]]
		var p0 := world.tile_to_world(b["x"], b["y"])
		var base := Vector2(p0.x + (sz[0] - sz[1]) * 32.0, p0.y + (sz[0] + sz[1]) * 16.0)
		var e := Entity.new()
		e.setup(load("res://" + m["file"]), Vector2(m["anchor_x"], m["anchor_y"]), base)
		entities.add_child(e)

func _build_props() -> void:
	var pmeta: Dictionary = Data.props_meta()
	for p in world.map["props"]:
		var m: Dictionary = pmeta[p["type"]]
		var p0 := world.tile_to_world(p["x"], p["y"])
		var e := Entity.new()
		e.setup(load("res://" + m["file"]), Vector2(m["anchor_x"], m["anchor_y"]), p0 + Vector2(0, 32))
		entities.add_child(e)

func _spawn_squad() -> void:
	var heroes := Data.heroes()
	var ameta: Dictionary = Data.hero_atlas()
	var atex: Texture2D = load("res://assets/sprites/atlas_chr_heroes.png")
	var spawns: Array = world.map["spawns"]["squad"]
	for i in range(heroes.size()):
		var h: Dictionary = heroes[i]
		var st: Vector2i = Vector2i(spawns[i % spawns.size()][0], spawns[i % spawns.size()][1])
		var u := Unit.new()
		u.setup(h, true, world, atex, ameta, h["atlas_row"], st, h["weapon_id"], squad)
		squad.units.append(u)
		entities.add_child(u)
		u.died.connect(_on_unit_died)

func _spawn_enemies() -> void:
	var ameta: Dictionary = Data.npc_atlas()
	var atex: Texture2D = load("res://assets/sprites/atlas_npc.png")
	for e in world.map["enemies"]:
		var d: Dictionary = Data.enemy_def(e["type"])
		var patrol: Array = []
		for p in e.get("patrol", []):
			patrol.append(Vector2i(p[0], p[1]))
		var u := Unit.new()
		u.setup(d, false, world, atex, ameta, d["atlas_row"], Vector2i(e["x"], e["y"]), d["weapon_id"], squad)
		u.patrol = patrol
		enemies.append(u)
		entities.add_child(u)
		u.died.connect(_on_unit_died)

func _on_unit_died(u: Unit) -> void:
	hud.banner("%s est tombe !" % u.cdef["name"])

func _unhandled_input(event: InputEvent) -> void:
	squad.handle_input(event, cam, enemies)
	if event is InputEventKey:
		var kev := event as InputEventKey
		if kev.pressed and not kev.echo:
			match kev.keycode:
				KEY_SPACE:
					Engine.time_scale = 0.0 if Engine.time_scale > 0.0 else 1.0
				KEY_Z:
					cam.zoom_step(-1)
				KEY_X:
					cam.zoom_step(1)
	_check_objective()

func _process(_delta: float) -> void:
	_check_objective()

func _check_objective() -> void:
	if mission_done:
		return
	var o: Dictionary = world.map["objective"]
	var ot := Vector2i(o["x"], o["y"])
	for u in squad.units:
		if u.alive() and u.tile.distance_to(ot) <= 1.0:
			mission_done = true
			hud.banner("Mission accomplie : %s" % o["label"])
