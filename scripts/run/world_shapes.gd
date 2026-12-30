class_name WorldShapes
extends Resource
# One world's land and stops, made by tools/build_worlds.gd. All of it is in map units, and
# every list has one entry per continent, in the order of WorldAtlas.

# Land, as an Array of PackedVector2Array for each continent.
@export var land: Array = []
# Outlines of the provinces inside it, in the same form.
@export var provinces: Array = []
# Where stops can be: for each continent, rows of places. The last row is the boss.
@export var stops: Array = []
# The part of the map each continent fills, as Rect2s.
@export var views: Array = []
