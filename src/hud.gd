class_name HUD
extends CanvasLayer
## HUD façon Syndicate : barre basse (portraits 48x48 + PV + arme + sélection),
## boutons de capacité, vitesses, zoom ; minimap en haut à droite ; panneau de sélection.

class Minimap extends Control:
	var hud: HUD
	func _init(p_hud: HUD) -> void:
		hud = p_hud
		custom_minimum_size = Vector2(200, 152)
	func _draw() -> void:
		var w: World = hud.main.world
		draw_rect(Rect2(Vector2.ZERO, size), Color(0.05, 0.04, 0.03, 1))
		draw_rect(Rect2(Vector2.ZERO, size), Color(0.55, 0.42, 0.22, 1), false, 2.0)
		var s := 3.0
		var cols := {0: Color(0.34, 0.45, 0.23), 1: Color(0.5, 0.46, 0.26), 2: Color(0.48, 0.38, 0.26),
			3: Color(0.46, 0.45, 0.43), 5: Color(0.24, 0.42, 0.62), 6: Color(0.24, 0.42, 0.62),
			7: Color(0.59, 0.52, 0.36), 8: Color(0.74, 0.62, 0.29), 14: Color(0.53, 0.42, 0.29),
			15: Color(0.5, 0.44, 0.36), 13: Color(0.55, 0.4, 0.24)}
		for y in range(w.map["h"]):
			for x in range(w.map["w"]):
				var k := World.key(Vector2i(x, y))
				if not w.explored.has(k):
					continue
				var id: int = w.map["tiles"][y * w.map["w"] + x]
				draw_rect(Rect2(4 + x * s, 4 + y * s, s, s), cols.get(id, Color(0.3, 0.3, 0.3)))
		var o: Dictionary = w.map["objective"]
		draw_rect(Rect2(4 + o["x"] * s - 1, 4 + o["y"] * s - 1, 7, 7), Color(1, 0.85, 0.3))
		for u in hud.main.squad.units:
			if u.alive():
				draw_circle(Vector2(4 + u.tile.x * s + 1.5, 4 + u.tile.y * s + 1.5), 2.5, Color(0.3, 0.9, 0.3))
		for e in hud.main.enemies:
			if e.alive() and w.visible_tiles.has(World.key(e.tile)):
				draw_circle(Vector2(4 + e.tile.x * s + 1.5, 4 + e.tile.y * s + 1.5), 2.5, Color(0.95, 0.25, 0.2))

var main: Node2D
var unit_cards: Array = []
var banner_label: Label
var banner_t := 0.0
var sel_panel: PanelContainer
var sel_title: Label
var sel_stats: Label
var minimap: Minimap
var zoom_label: Label

func setup(p_main: Node2D) -> void:
	main = p_main
	layer = 10
	_build_bottom_bar()
	_build_minimap()
	_build_banner()
	_build_selection_panel()

func _style() -> StyleBoxFlat:
	var sb := StyleBoxFlat.new()
	sb.bg_color = Color(0.12, 0.09, 0.06, 0.92)
	sb.border_color = Color(0.55, 0.42, 0.22, 1)
	sb.set_border_width_all(2)
	sb.set_corner_radius_all(4)
	sb.content_margin_left = 8
	sb.content_margin_right = 8
	sb.content_margin_top = 6
	sb.content_margin_bottom = 6
	return sb

func _build_bottom_bar() -> void:
	var bar := PanelContainer.new()
	bar.name = "BottomBar"
	bar.set_anchors_preset(Control.PRESET_BOTTOM_WIDE)
	bar.custom_minimum_size = Vector2(0, 96)
	bar.add_theme_stylebox_override("panel", _style())
	add_child(bar)
	var hb := HBoxContainer.new()
	hb.add_theme_constant_override("separation", 12)
	bar.add_child(hb)
	for u in main.squad.units:
		var card := VBoxContainer.new()
		card.add_theme_constant_override("separation", 2)
		var pr := TextureRect.new()
		pr.texture = load("res://assets/ui/portrait_%s.png" % u.cdef["id"])
		pr.custom_minimum_size = Vector2(48, 48)
		pr.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT
		card.add_child(pr)
		var hp := ProgressBar.new()
		hp.min_value = 0
		hp.max_value = u.max_hp
		hp.value = u.hp
		hp.custom_minimum_size = Vector2(96, 8)
		hp.show_percentage = false
		card.add_child(hp)
		var nm := Label.new()
		nm.text = u.cdef["name"]
		nm.add_theme_font_size_override("font_size", 11)
		card.add_child(nm)
		var wp := Label.new()
		wp.text = u.weapon.get("name", "")
		wp.add_theme_font_size_override("font_size", 10)
		card.add_child(wp)
		var sel_btn := Button.new()
		sel_btn.text = "Select"
		var uu := u
		sel_btn.pressed.connect(func(): main.squad.select_only(uu))
		card.add_child(sel_btn)
		hb.add_child(card)
		unit_cards.append({"hp": hp, "unit": u})
	# capacités
	var abox := VBoxContainer.new()
	var alab := Label.new()
	alab.text = "Capacites (1-4)"
	alab.add_theme_font_size_override("font_size", 10)
	abox.add_child(alab)
	for i in range(main.squad.units.size()):
		var h: Dictionary = main.squad.units[i].cdef
		var b := Button.new()
		b.text = h["ability_name"]
		b.tooltip_text = h["ability_desc"]
		var ii := i
		b.pressed.connect(func(): main.squad.cast_ability(ii))
		abox.add_child(b)
	hb.add_child(abox)
	# vitesses + zoom
	var sbox := VBoxContainer.new()
	var slab := Label.new()
	slab.text = "Vitesse"
	slab.add_theme_font_size_override("font_size", 10)
	sbox.add_child(slab)
	var shb := HBoxContainer.new()
	var speeds := [0.0, 1.0, 2.0, 4.0]
	var names := ["||", "1x", "2x", "4x"]
	for i in range(4):
		var b := Button.new()
		b.text = names[i]
		var s: float = speeds[i]
		b.pressed.connect(func(): Engine.time_scale = s)
		shb.add_child(b)
	sbox.add_child(shb)
	zoom_label = Label.new()
	zoom_label.text = "Zoom Z1 (Z/X)"
	zoom_label.add_theme_font_size_override("font_size", 10)
	sbox.add_child(zoom_label)
	hb.add_child(sbox)

func _build_minimap() -> void:
	minimap = Minimap.new(self)
	minimap.set_anchors_preset(Control.PRESET_TOP_RIGHT)
	minimap.offset_left = -208
	minimap.offset_right = -8
	minimap.offset_top = 8
	minimap.offset_bottom = 160
	add_child(minimap)

func _build_banner() -> void:
	banner_label = Label.new()
	banner_label.set_anchors_preset(Control.PRESET_CENTER_TOP)
	banner_label.offset_top = 12
	banner_label.add_theme_font_size_override("font_size", 22)
	banner_label.add_theme_color_override("font_color", Color(1, 0.85, 0.4))
	banner_label.visible = false
	add_child(banner_label)

func _build_selection_panel() -> void:
	sel_panel = PanelContainer.new()
	sel_panel.set_anchors_preset(Control.PRESET_CENTER_RIGHT)
	sel_panel.offset_left = -250
	sel_panel.offset_right = -10
	sel_panel.custom_minimum_size = Vector2(240, 0)
	sel_panel.add_theme_stylebox_override("panel", _style())
	sel_panel.visible = false
	add_child(sel_panel)
	var vb := VBoxContainer.new()
	sel_panel.add_child(vb)
	sel_title = Label.new()
	sel_title.add_theme_font_size_override("font_size", 14)
	vb.add_child(sel_title)
	sel_stats = Label.new()
	sel_stats.add_theme_font_size_override("font_size", 12)
	vb.add_child(sel_stats)

func refresh_selection() -> void:
	if main.squad.selected.size() == 1:
		var u: Unit = main.squad.selected[0]
		var st: Dictionary = u.cdef["stats"]
		sel_title.text = "%s — %s" % [u.cdef["name"], u.cdef["role"]]
		sel_stats.text = "PV %d/%d   VIT %d  PREC %d\nPERC %d  DEF %d  CHG %d\nArme : %s\nCapacite : %s" % [
			u.hp, u.max_hp, st["vit"], st["prec"], st["perc"], st["def"], st["chg"],
			u.weapon.get("name", ""), u.cdef.get("ability_name", "")]
		sel_panel.visible = true
	else:
		sel_panel.visible = false

func banner(text: String) -> void:
	banner_label.text = text
	banner_label.visible = true
	banner_t = 3.0

func _process(delta: float) -> void:
	for c in unit_cards:
		c["hp"].value = c["unit"].hp
	if banner_t > 0.0:
		banner_t -= delta
		if banner_t <= 0.0:
			banner_label.visible = false
	zoom_label.text = "Zoom %s (Z/X)" % main.cam.zoom_name()
	minimap.queue_redraw()
