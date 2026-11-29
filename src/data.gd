class_name Data
extends RefCounted
## Chargement paresseux de toutes les données JSON + meta des atlas.

static func load_json(path: String) -> Variant:
	var f := FileAccess.open(path, FileAccess.READ)
	if f == null:
		push_error("Data: fichier introuvable: " + path)
		return null
	return JSON.parse_string(f.get_as_text())

static var _heroes: Array = []
static var _enemies: Array = []
static var _items: Array = []
static var _item_by_id: Dictionary = {}
static var _hero_atlas: Dictionary = {}
static var _npc_atlas: Dictionary = {}
static var _tiles_meta: Dictionary = {}
static var _buildings_meta: Dictionary = {}
static var _props_meta: Dictionary = {}
static var _fx_meta: Dictionary = {}

static func heroes() -> Array:
	if _heroes.is_empty():
		_heroes = load_json("res://data/heroes.json")["heroes"]
	return _heroes

static func hero(id: String) -> Dictionary:
	for h in heroes():
		if h["id"] == id:
			return h
	return {}

static func enemies() -> Array:
	if _enemies.is_empty():
		_enemies = load_json("res://data/enemies.json")["enemies"]
	return _enemies

static func enemy_def(id: String) -> Dictionary:
	for e in enemies():
		if e["id"] == id:
			return e
	return {}

static func items() -> Array:
	if _items.is_empty():
		_items = load_json("res://data/equipment.json")["items"]
		for it in _items:
			_item_by_id[it["id"]] = it
	return _items

static func item(id: String) -> Dictionary:
	items()
	return _item_by_id.get(id, {})

static func hero_atlas() -> Dictionary:
	if _hero_atlas.is_empty():
		_hero_atlas = load_json("res://assets/sprites/atlas_chr_heroes.json")
	return _hero_atlas

static func npc_atlas() -> Dictionary:
	if _npc_atlas.is_empty():
		_npc_atlas = load_json("res://assets/sprites/atlas_npc.json")
	return _npc_atlas

static func tiles_meta() -> Dictionary:
	if _tiles_meta.is_empty():
		_tiles_meta = load_json("res://assets/tiles/atlas_tiles.json")
	return _tiles_meta

static func buildings_meta() -> Dictionary:
	if _buildings_meta.is_empty():
		_buildings_meta = load_json("res://assets/buildings/buildings_meta.json")
	return _buildings_meta

static func props_meta() -> Dictionary:
	if _props_meta.is_empty():
		_props_meta = load_json("res://assets/props/props_meta.json")
	return _props_meta

static func fx_meta() -> Dictionary:
	if _fx_meta.is_empty():
		_fx_meta = load_json("res://assets/fx/fx_meta.json")
	return _fx_meta
