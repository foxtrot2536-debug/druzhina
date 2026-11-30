class_name Entity
extends Node2D
## Sprite statique ancré au sol (bâtiment multi-tuiles ou prop).
## position = coin SUD de l'empreinte au sol ; on dessine la texture à -anchor.

var tex: Texture2D
var anchor: Vector2 = Vector2.ZERO

func setup(p_tex: Texture2D, p_anchor: Vector2, base_pos: Vector2) -> void:
	tex = p_tex
	anchor = p_anchor
	position = base_pos

func _draw() -> void:
	if tex:
		draw_texture(tex, -anchor)
