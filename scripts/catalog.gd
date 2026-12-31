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
#   swarm, titan, plated  which of GROUPS it is in, if any
#   skirmisher  its class on the screens; it has no matchups or rules of its own
#   bristle  can raise its guard against melee instead of attacking; see Match
# What else each can do is in Ability.
const TYPES := {
	"compy": {"name": "Compy", "tags": ["small", "pack", "swarm"], "hp": 11.0, "attack": 5.0, "range": 1, "move": 6, "accuracy": 80, "evasion": 15, "armour": 0.0, "cost": 10, "size": 6.3, "color": Color(0.7, 1.0, 0.3), "info": "Cheap and weak. Hits more often in a pack. Enemies beside it aim worse."},
	"raptor": {"name": "Raptor", "tags": ["small", "pack", "swarm"], "hp": 26.0, "attack": 10.5, "range": 1, "move": 6, "accuracy": 80, "evasion": 10, "armour": 0.0, "cost": 20, "size": 14.9, "color": Color(0.2, 0.9, 1.0), "info": "Fast. Hits more often in a pack, and can Pounce over anything."},
	"ankylo": {"name": "Ankylo", "tags": ["plated"], "hp": 72.0, "attack": 9.0, "range": 1, "move": 3, "accuracy": 80, "evasion": 0, "armour": 20.0, "cost": 30, "size": 16.7, "color": Color(0.3, 1.0, 0.7), "info": "Slow, armoured tank. Its tail sweeps 3 hexes at once."},
	"stego": {"name": "Stego", "tags": ["bristle", "plated"], "hp": 31.0, "attack": 12.0, "range": 1, "move": 4, "accuracy": 80, "evasion": 0, "armour": 0.0, "cost": 30, "size": 19.2, "color": Color(1.0, 0.3, 0.9), "info": "Its tail sweeps 3 hexes. Can Bristle: hard to hurt in melee, and melee misses hurt the attacker."},
	"ptera": {"name": "Ptera", "tags": ["flying", "skirmisher"], "hp": 31.0, "attack": 17.0, "range": 1, "move": 7, "accuracy": 80, "evasion": 15, "armour": 0.0, "cost": 30, "size": 15.5, "color": Color(0.75, 0.75, 1.0), "info": "Flies over anything. Hits harder the further it flew first."},
	"dilo": {"name": "Dilo", "tags": ["small", "skirmisher"], "hp": 30.0, "attack": 11.0, "range": 1, "move": 5, "accuracy": 80, "shot": {"attack": 20.0, "range": 2, "accuracy": 70, "vs": {"armour": 2.0}}, "evasion": 5, "armour": 0.0, "cost": 30, "size": 15.8, "color": Color(0.6, 0.8, 0.1), "info": "Acid spit does double damage to armour, or can blind instead."},
	"pachy": {"name": "Pachy", "tags": ["charge"], "hp": 42.0, "attack": 13.5, "range": 1, "move": 5, "accuracy": 80, "evasion": 5, "armour": 0.0, "cost": 30, "size": 13.4, "color": Color(1.0, 0.6, 0.4), "info": "Charges in. Its first hit stuns for a turn."},
	"trike": {"name": "Trike", "tags": ["plated"], "hp": 50.0, "attack": 25.0, "range": 1, "move": 5, "accuracy": 80, "evasion": 0, "armour": 0.0, "cost": 40, "size": 19.5, "color": Color(1.0, 0.9, 0.2), "info": "Strong fighter. Friends beside it are harder to hit."},
	"spino": {"name": "Spino", "tags": ["aquatic", "titan"], "hp": 75.0, "attack": 26.0, "range": 1, "move": 4, "accuracy": 80, "evasion": -5, "armour": 0.0, "cost": 50, "size": 24.1, "color": Color(0.3, 0.5, 1.0), "info": "Powerful. At home in water, and hits harder from it."},
	"brachio": {"name": "Brachio", "tags": ["titan"], "hp": 150.0, "attack": 14.5, "range": 1, "move": 3, "accuracy": 75, "evasion": -10, "armour": 0.0, "cost": 50, "size": 29.7, "color": Color(0.8, 0.65, 0.5), "info": "Huge and very slow. Its tail sweeps 3 hexes, and its Herdsong heals friends nearby."},
	"trex": {"name": "T-rex", "tags": ["titan"], "hp": 92.0, "attack": 36.0, "range": 1, "move": 4, "accuracy": 75, "evasion": -5, "armour": 0.0, "cost": 60, "size": 21.9, "color": Color(1.0, 0.45, 0.15), "info": "Elite. Hits very hard, and eats the dead to heal."},
}

# Each group is strong against the next, and weak to the one before; see Match.edge_share and
# Match.thorns. Dinos in none of them have no such matchups.
const GROUPS := {
	"swarm": {"name": "Pack", "strong": "titans", "weak": "plated", "how": "Does %d%% more melee damage to titans for each other pack dino touching them.", "fear": "Their spikes throw back %d%% of the damage it does up close."},
	"titan": {"name": "Titan", "strong": "plated", "weak": "packs", "how": "Crushes plated dinos: %d%% more melee damage, and Bristle doesn't stop it.", "fear": "Packs do %d%% more melee damage to it for each other pack dino touching it."},
	"plated": {"name": "Plated", "strong": "packs", "weak": "titans", "how": "Spiked hide: pack dinos that attack it up close take %d%% of their own damage.", "fear": "Titans crush it for %d%% more melee damage, and Bristle doesn't stop them."},
}

# The same for dinos in none of them, for their cards. Nothing in the rules says so: these are
# what came out of battles between armies of equal cost, so look again after changing stats.
const EDGES := {
	"ptera": {
		"strong": {"ids": ["trike", "pachy"], "why": "Picks its moment, dives in at full strength and is hard to hit back."},
		"weak": {"ids": ["raptor", "ankylo"], "why": "Raptors catch it and surround it. An Ankylo's armour soaks up its dives."}},
	"dilo": {
		"strong": {"ids": ["brachio", "trike", "pachy"], "why": "Spits before they can reach it, then bites as well."},
		"weak": {"ids": ["raptor"], "why": "Raptors close in at once, and its spit rarely hits with an enemy right beside it."}},
	"pachy": {
		"strong": {"ids": ["trex", "stego", "compy"], "why": "One stun costs a big hitter its whole go. It simply outlasts Compies."},
		"weak": {"ids": ["raptor", "ankylo", "dilo"], "why": "Packs surround it, armour outlasts its charge and spit outranges it."}},
}

# Prices are whole tens of gold. Rules that weigh dinos and attachments by what they cost count in
# points of this much, so that prices can be made bigger or smaller without changing battles.
const GOLD_PER_POINT := 10

# Things that fight or can be fought over but are never for sale. "unarmed" can't attack.
const SPECIAL := {
	"convoy": {"name": "Convoy", "tags": ["unarmed"], "hp": 60.0, "attack": 0.0, "range": 0, "move": 3, "accuracy": 0, "evasion": 0, "armour": 20.0, "cost": 50, "size": 17.0, "color": Color(1.0, 0.85, 0.3), "info": "Get it to the far side. It can't fight."},
}


static func get_type(id: String) -> Dictionary:
	return TYPES[id] if TYPES.has(id) else SPECIAL[id]


static func cost(id: String) -> int:
	return get_type(id)["cost"]


# What a dino counts for when the computer weighs its choices or an enemy army is put together.
static func worth(id: String) -> int:
	return cost(id) / GOLD_PER_POINT


# The damage of its best attack.
static func best_attack(id: String) -> float:
	return maxf(get_type(id)["attack"], get_type(id).get("shot", {}).get("attack", 0.0))


static func tags(id: String) -> Array:
	return get_type(id)["tags"]


# Which of GROUPS a dino is in, or "".
static func group(id: String) -> String:
	for tag in tags(id):
		if GROUPS.has(tag):
			return tag
	return ""


# Its group and what that is good and bad against, or "".
static func matchup(id: String) -> String:
	if group(id) == "":
		return ""
	var info: Dictionary = GROUPS[group(id)]
	return "%s: beats %s, weak to %s" % [info["name"], info["strong"], info["weak"]]


# What class of dino it is, in a line for the screens; or "".
static func class_line(id: String) -> String:
	if "skirmisher" in tags(id):
		return "Flying skirmisher: goes over trees, water, cliffs and other dinos" if "flying" in tags(id) else "Skirmisher: fights from a distance"
	return matchup(id)


# What a dino is good against, as {ids, why}, for its card.
static func strong_against(id: String) -> Dictionary:
	if group(id) == "":
		return EDGES[id]["strong"]
	return {"ids": _members(_after(group(id))), "why": matchup_how(id)}


static func weak_against(id: String) -> Dictionary:
	if group(id) == "":
		return EDGES[id]["weak"]
	var foe := _after(_after(group(id)))
	return {"ids": _members(foe), "why": GROUPS[group(id)]["fear"] % _edge_percent(foe)}


# The group that one is strong against.
static func _after(name: String) -> String:
	return GROUPS.keys()[(GROUPS.keys().find(name) + 1) % GROUPS.size()]


static func _members(name: String) -> Array:
	return TYPES.keys().filter(func(id: String) -> bool: return name in tags(id))


# How much a group's advantage comes to, in percent.
static func _edge_percent(name: String) -> int:
	return roundi({"swarm": Match.SWARM, "titan": Match.CRUSH, "plated": Match.SPIKED_HIDE}[name] * 100.0)


static func matchup_how(id: String) -> String:
	return "" if group(id) == "" else GROUPS[group(id)]["how"] % _edge_percent(group(id))
