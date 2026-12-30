class_name RigPlate
extends StyleBox
# A metal plate with its top left and bottom right corners cut off. Used for panels and buttons.

var fill_top := Color.GRAY
var fill_bottom := Color.GRAY
var edge := Color.BLACK
# In pixels.
var border := 3.0
var cut := 12.0
# Change colour halfway down, like pressed steel, instead of shading smoothly.
var split := false


static func make(top: Color, bottom: Color, p_edge: Color, p_cut: float, margin: Vector2, p_split := false) -> RigPlate:
	var plate := RigPlate.new()
	plate.fill_top = top
	plate.fill_bottom = bottom
	plate.edge = p_edge
	plate.cut = p_cut
	plate.split = p_split
	plate.content_margin_left = margin.x
	plate.content_margin_right = margin.x
	plate.content_margin_top = margin.y
	plate.content_margin_bottom = margin.y
	return plate


func _draw(item: RID, rect: Rect2) -> void:
	if rect.size.x < cut * 2.0 or rect.size.y < cut * 2.0:
		return
	_fill(item, _outline(rect, cut), edge, edge, rect)
	var inside := rect.grow(-border)
	var inner_cut := maxf(cut - border * 0.6, 0.0)
	var shape := _outline(inside, inner_cut)
	if not split:
		_fill(item, shape, fill_top, fill_bottom, inside)
		return
	_fill(item, shape, fill_top, fill_top, inside)
	var middle := inside.get_center().y
	var end := inside.end
	_fill(item, PackedVector2Array([Vector2(inside.position.x, middle), Vector2(end.x, middle), Vector2(end.x, end.y - inner_cut),
			Vector2(end.x - inner_cut, end.y), Vector2(inside.position.x, end.y)]), fill_bottom, fill_bottom, inside)


func _outline(rect: Rect2, corner: float) -> PackedVector2Array:
	var a := rect.position
	var b := rect.end
	return PackedVector2Array([Vector2(a.x + corner, a.y), Vector2(b.x, a.y), Vector2(b.x, b.y - corner),
			Vector2(b.x - corner, b.y), Vector2(a.x, b.y), Vector2(a.x, a.y + corner)])


func _fill(item: RID, points: PackedVector2Array, top: Color, bottom: Color, rect: Rect2) -> void:
	var colors := PackedColorArray()
	for point in points:
		colors.append(top.lerp(bottom, (point.y - rect.position.y) / rect.size.y))
	RenderingServer.canvas_item_add_polygon(item, points, colors)
