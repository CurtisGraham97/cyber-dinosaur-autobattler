class_name Catalog
extends RefCounted

const TYPES := {
	"raptor": {"name": "Raptor", "hp": 30.0, "attack": 6.0, "interval": 0.8, "range": 30.0, "speed": 90.0, "shield": 0.0, "cost": 2, "color": Color(0.2, 0.9, 1.0)},
	"ankylo": {"name": "Ankylo", "hp": 70.0, "attack": 4.0, "interval": 1.2, "range": 35.0, "speed": 50.0, "shield": 20.0, "cost": 3, "color": Color(0.3, 1.0, 0.7)},
	"stego": {"name": "Stego", "hp": 25.0, "attack": 8.0, "interval": 1.5, "range": 150.0, "speed": 60.0, "shield": 0.0, "cost": 3, "color": Color(1.0, 0.3, 0.9)},
	"trike": {"name": "Trike", "hp": 45.0, "attack": 10.0, "interval": 1.0, "range": 40.0, "speed": 70.0, "shield": 0.0, "cost": 4, "color": Color(1.0, 0.9, 0.2)},
}


static func get_type(id: String) -> Dictionary:
	return TYPES[id]


static func cost(id: String) -> int:
	return TYPES[id]["cost"]


static func random_type() -> String:
	var ids := TYPES.keys()
	return ids[randi() % ids.size()]
