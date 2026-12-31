class_name Ability
extends RefCounted
# What makes each kind of dino different, and what its Primal Implant (see Gear) does for it.
# The rules are in Match, which asks a Fighter for these numbers by name with `value`. Every
# number is [normally, with the implant]; distances are in hexes and the rest in percent,
# except "heal", "soak" and "devour", which are flesh.
#
# "action" is the command for abilities that are used instead of attacking, and "aimed" ones
# need a target. The rest are always on. Numbers can be put in the texts by name.

# Turns before a tiring ability can be used again: 2 is every other turn.
const REST := 2
# How much of its move a slowed dino loses, in hexes.
const SLOW := 2

const TYPES := {
	"compy": {"name": "Underfoot", "distract": [10, 20], "pack": [5, 5],
		"info": "Enemies next to it are {distract}% less likely to hit anything.",
		"upgrade": "Frenzy Chip", "gain": "Enemies next to it are {distract}% less likely to hit."},
	"raptor": {"name": "Pounce", "action": "pounce", "aimed": true, "leap": [3, 3], "pack": [10, 15],
		"info": "Leaps up to {leap} hexes over anything, lands next to an enemy and attacks it. Every other turn.",
		"upgrade": "Pack Link", "gain": "Pack tactics give +{pack}% to hit for each pack dino."},
	"ankylo": {"name": "Tail Sweep", "sweep": [1, 1], "slow": [0, 1],
		"info": "Attacks on a neighbour also hit enemies in the hexes either side of it.",
		"upgrade": "Seismic Club", "gain": "Everything the tail hits is slowed by 2 on its next go."},
	"stego": {"name": "Bristle", "action": "bristle", "spikes": [0, 25], "sweep": [1, 1],
		"info": "Until it next acts it is harder to hit and hurt in melee, and melee misses hurt the attacker.",
		"upgrade": "Razor Plates", "gain": "While it bristles, melee attacks that hit do {spikes}% of their damage back too."},
	"ptera": {"name": "Dive", "dive": [6, 10],
		"info": "+{dive}% melee damage for every hex it flew before attacking.",
		"upgrade": "Dive Computer", "gain": "+{dive}% melee damage for every hex it flew first."},
	"dilo": {"name": "Blinding Spit", "action": "spit", "aimed": true, "reach": [3, 3], "blind": [30, 30], "spread": [0, 1],
		"info": "An enemy within {reach} hexes is {blind}% less likely to hit on its next go. Never misses.",
		"upgrade": "Venom Atomiser", "gain": "Blinding Spit also blinds enemies next to the target."},
	"pachy": {"name": "Charge", "recharge": [0, 1],
		"info": "Moves 2 further until its first hit, which stuns.",
		"upgrade": "Impact Capacitor", "gain": "Every kill readies its charge again."},
	"trike": {"name": "Shield Wall", "guard": [10, 20],
		"info": "Friends next to it are {guard}% harder to hit.",
		"upgrade": "Bulwark Frill", "gain": "Friends next to it are {guard}% harder to hit."},
	"spino": {"name": "Ambush", "ambush": [30, 30], "soak": [0, 12],
		"info": "+{ambush}% damage when attacking from water.",
		"upgrade": "Gill Graft", "gain": "Heals {soak} flesh at the start of each turn in water."},
	"brachio": {"name": "Herdsong", "action": "song", "reach": [3, 3], "heal": [20, 35], "calm": [0, 1], "sweep": [1, 1],
		"info": "Heals friends within {reach} hexes for {heal} flesh. Every other turn.",
		"upgrade": "Resonance Chamber", "gain": "Heals {heal}, and clears stuns, slowing and blindness."},
	"trex": {"name": "Devour", "action": "devour", "devour": [40, 60],
		"info": "Eats a dead dino beside it, from either side, to heal {devour} flesh. Each body feeds it once.",
		"upgrade": "Iron Gut", "gain": "Devouring a body heals {devour} flesh."},
}


# One of the numbers above for a kind of dino, or 0 if it has no such thing.
static func value(id: String, key: String, upgraded: bool) -> int:
	return TYPES[id][key][int(upgraded)] if TYPES.has(id) and TYPES[id].has(key) else 0


# What the ability does for a dino with or without the implant.
static func info(id: String, upgraded := false) -> String:
	var text := _fill(id, "info", upgraded)
	# Where the implant only changes a number, that is in the text already.
	return text if not upgraded or id in ["compy", "ptera", "trike", "trex"] else text + " " + _fill(id, "gain", true)


# Everything else it can do, that its stats don't show, as [name, what it does].
static func extras(id: String) -> Array:
	var type := Catalog.get_type(id)
	var out := []
	if value(id, "sweep", false) > 0 and id != "ankylo":
		out.append([TYPES["ankylo"]["name"], info("ankylo")])
	if "pack" in type["tags"]:
		out.append(["Pack tactics", "+%d%% to hit for each other pack dino next to its target." % value(id, "pack", false)])
	if type.has("shot"):
		var harm: float = type["shot"]["vs"]["armour"]
		out.append(["Acid Spit", "A ranged attack of its own, reaching %d hexes. Does %s damage to armour." % [type["shot"]["range"], "double" if harm == 2.0 else "%.1f times the" % harm]])
	if type["range"] > 1:
		out.append(["Long reach", "Its melee attack reaches %d hexes." % type["range"]])
	if "flying" in type["tags"]:
		out.append(["Flight", "Crosses trees, water and cliffs, but can't stop on a cliff. Drops a bomb and flies on, where others blow themselves up."])
	if "aquatic" in type["tags"]:
		out.append(["Swimmer", "Water doesn't slow it down."])
	if "small" in type["tags"]:
		out.append(["Small", "Can enter trees, where it is %d%% harder to hit." % Match.TREE_COVER])
	return out


# What the implant would do.
static func gain(id: String) -> String:
	return _fill(id, "gain", true)


static func _fill(id: String, key: String, upgraded: bool) -> String:
	var numbers := {}
	for name in TYPES[id]:
		if TYPES[id][name] is Array:
			numbers[name] = TYPES[id][name][int(upgraded)]
	return TYPES[id][key].format(numbers)
