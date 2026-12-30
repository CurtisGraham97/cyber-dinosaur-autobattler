class_name Catalog
extends RefCounted

# Range and move are in hexes, accuracy and evasion in percent. Size sets how big it is drawn:
# 6.33 times the square root of its true length in metres (wingspan for flyers), which keeps
# the order of sizes without making a compy a speck beside a brachio.
# "attack", "range" and "accuracy" are its melee attack. "shot" (optional) is a ranged attack of
# its own, where "vs" multiplies damage against a layer; a weapon builds on it. Tags:
#   small    can enter trees
#   aquatic  isn't slowed by water
#   flying   ignores trees, water and cliffs, but can't stop on a cliff
#   charge   moves further until its first hit, which stuns
#   pack     hits more often for each other one of these next to its target
#   herd     takes less from melee attacks, unless they sweep
#   bristle  can raise its guard instead of attacking; see Match
# What else each can do is in Ability.
const TYPES := {
	"compy": {"name": "Compy", "tags": ["small", "herd"], "hp": 11.0, "attack": 5.0, "range": 1, "move": 6, "accuracy": 80, "evasion": 15, "armour": 0.0, "cost": 1, "size": 6.3, "color": Color(0.7, 1.0, 0.3), "info": "Cheap and weak. Hides in trees. Enemies beside it aim worse."},
	"raptor": {"name": "Raptor", "tags": ["small", "pack", "herd"], "hp": 26.0, "attack": 10.5, "range": 1, "move": 6, "accuracy": 80, "evasion": 10, "armour": 0.0, "cost": 2, "size": 14.9, "color": Color(0.2, 0.9, 1.0), "info": "Fast. Hits more often in a pack, and can Pounce over anything."},
	"ankylo": {"name": "Ankylo", "tags": [], "hp": 72.0, "attack": 9.0, "range": 1, "move": 3, "accuracy": 80, "evasion": 0, "armour": 20.0, "cost": 3, "size": 16.7, "color": Color(0.3, 1.0, 0.7), "info": "Slow, armoured tank. Its tail sweeps 3 hexes at once."},
	"stego": {"name": "Stego", "tags": ["bristle"], "hp": 31.0, "attack": 12.0, "range": 1, "move": 4, "accuracy": 80, "evasion": 0, "armour": 0.0, "cost": 3, "size": 19.2, "color": Color(1.0, 0.3, 0.9), "info": "Its tail sweeps 3 hexes at once. Can Bristle: hard to hurt, and misses hurt the attacker."},
	"ptera": {"name": "Ptera", "tags": ["flying"], "hp": 31.0, "attack": 17.0, "range": 1, "move": 7, "accuracy": 80, "evasion": 15, "armour": 0.0, "cost": 3, "size": 15.5, "color": Color(0.75, 0.75, 1.0), "info": "Flies over anything. Hits harder the further it flew first."},
	"dilo": {"name": "Dilo", "tags": ["small"], "hp": 30.0, "attack": 11.0, "range": 1, "move": 5, "accuracy": 80, "shot": {"attack": 20.0, "range": 2, "accuracy": 70, "vs": {"armour": 2.0}}, "evasion": 5, "armour": 0.0, "cost": 3, "size": 15.8, "color": Color(0.6, 0.8, 0.1), "info": "Acid spit does double damage to armour, or can blind instead."},
	"pachy": {"name": "Pachy", "tags": ["charge"], "hp": 42.0, "attack": 13.5, "range": 1, "move": 5, "accuracy": 80, "evasion": 5, "armour": 0.0, "cost": 3, "size": 13.4, "color": Color(1.0, 0.6, 0.4), "info": "Charges in. Its first hit stuns for a turn."},
	"trike": {"name": "Trike", "tags": [], "hp": 50.0, "attack": 25.0, "range": 1, "move": 5, "accuracy": 80, "evasion": 0, "armour": 0.0, "cost": 4, "size": 19.5, "color": Color(1.0, 0.9, 0.2), "info": "Strong fighter. Friends beside it are harder to hit."},
	"spino": {"name": "Spino", "tags": ["aquatic"], "hp": 75.0, "attack": 26.0, "range": 1, "move": 4, "accuracy": 80, "evasion": -5, "armour": 0.0, "cost": 5, "size": 24.1, "color": Color(0.3, 0.5, 1.0), "info": "Powerful. At home in water, and hits harder from it."},
	"brachio": {"name": "Brachio", "tags": [], "hp": 150.0, "attack": 14.5, "range": 2, "move": 3, "accuracy": 75, "evasion": -10, "armour": 0.0, "cost": 5, "size": 29.7, "color": Color(0.8, 0.65, 0.5), "info": "Huge and very slow. Its Herdsong heals friends nearby."},
	"trex": {"name": "T-rex", "tags": [], "hp": 92.0, "attack": 36.0, "range": 1, "move": 4, "accuracy": 75, "evasion": -5, "armour": 0.0, "cost": 6, "size": 21.9, "color": Color(1.0, 0.45, 0.15), "info": "Elite. Hits very hard, and eats the dead to heal."},
}

# Things that fight or can be fought over but are never for sale. "unarmed" can't attack.
const SPECIAL := {
	"convoy": {"name": "Convoy", "tags": ["unarmed"], "hp": 60.0, "attack": 0.0, "range": 0, "move": 3, "accuracy": 0, "evasion": 0, "armour": 20.0, "cost": 5, "size": 17.0, "color": Color(1.0, 0.85, 0.3), "info": "Get it to the far side. It can't fight."},
}


static func get_type(id: String) -> Dictionary:
	return TYPES[id] if TYPES.has(id) else SPECIAL[id]


static func cost(id: String) -> int:
	return get_type(id)["cost"]


# The damage of its best attack.
static func best_attack(id: String) -> float:
	return maxf(get_type(id)["attack"], get_type(id).get("shot", {}).get("attack", 0.0))


static func tags(id: String) -> Array:
	return get_type(id)["tags"]
