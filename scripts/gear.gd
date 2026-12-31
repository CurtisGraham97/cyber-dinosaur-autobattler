class_name Gear
extends RefCounted
# Attachments. A dino's gear is a Dictionary of item id -> tier (1 to MAX_TIER).
# It can carry one weapon, plus every defence, a bomb and an implant.

const MAX_TIER := 3
const NUMERALS := ["", "I", "II", "III"]

# Weapons give a dino a ranged attack, or improve the one it has. "damage" is what the gun does
# at each tier, and GUN_SHARE of the dino's own attack is added to it. "vs" multiplies damage
# against each layer, "range" is in hexes. "accuracy" replaces that of its own ranged attack. "splash" is the share of a hit that
# enemies next to the target take as well. Defences: "amount" is what each tier adds in total to that layer.
# The implant has a single tier, and does something different for each kind of dino; see Ability.
# The bomb goes off once a battle and always hits, for "damage" to every enemy next to the dino.
const ITEMS := {
	"laser": {"name": "Laser", "good_vs": "shield", "costs": [20, 30, 40], "range": 3, "accuracy": 75, "damage": [9.0, 13.0, 18.0], "vs": {"shield": 1.8, "armour": 0.7, "flesh": 0.8}, "color": Color(0.3, 0.9, 1.0)},
	"rockets": {"name": "Rockets", "good_vs": "armour", "costs": [20, 30, 40], "range": 4, "accuracy": 60, "splash": 0.5, "damage": [10.0, 14.0, 20.0], "vs": {"shield": 0.7, "armour": 1.8, "flesh": 0.8}, "color": Color(1.0, 0.6, 0.2)},
	"shredder": {"name": "Shredder", "good_vs": "flesh", "costs": [20, 30, 40], "range": 2, "accuracy": 70, "damage": [9.0, 13.0, 18.0], "vs": {"shield": 0.7, "armour": 0.7, "flesh": 1.5}, "color": Color(1.0, 0.35, 0.4)},
	"plasma": {"name": "Plasma Lance", "good_vs": "all", "costs": [20, 30, 40], "range": 3, "accuracy": 70, "damage": [9.0, 13.0, 18.0], "vs": {"shield": 1.1, "armour": 1.1, "flesh": 1.1}, "color": Color(0.8, 0.5, 1.0)},
	"shield": {"name": "Shield", "costs": [20, 30, 40], "amount": [20.0, 45.0, 80.0]},
	"armour": {"name": "Armour", "costs": [20, 30, 40], "amount": [20.0, 45.0, 80.0]},
	"flesh": {"name": "Flesh", "costs": [20, 30, 40], "amount": [20.0, 45.0, 80.0]},
	"bomb": {"name": "Bomb", "costs": [20, 30, 40], "damage": [30.0, 50.0, 80.0]},
	"implant": {"name": "Primal Implant", "costs": [40]},
}
# Flyers drop their bomb and fly on. Anything else goes up with it, for this much more damage.
const KAMIKAZE := 2.0
# How much of a dino's own attack goes into its gun's shots. It fires as well as biting, so this
# is small, or big dinos would kill anything with one shot. One that can already shoot adds
# more, so that a gun is never worse than what it had.
const GUN_SHARE := 0.25
const OWN_SHOT_SHARE := 0.5


# The damage of a gun's shot, before what it is good against, from a kind of dino with this attack.
static func shot_damage(item: String, tier: int, id: String, attack: float) -> float:
	var own: Dictionary = Catalog.get_type(id).get("shot", {})
	var share: float = GUN_SHARE if own.is_empty() else OWN_SHOT_SHARE * own["attack"] / Catalog.get_type(id)["attack"]
	return ITEMS[item]["damage"][tier - 1] + attack * share


static func is_weapon(item: String) -> bool:
	return ITEMS[item].has("vs")


static func max_tier(item: String) -> int:
	return ITEMS[item]["costs"].size()


# What to call an item on a kind of dino. Implants go by what they do for it.
static func title(item: String, tier: int, id: String) -> String:
	if item == "implant":
		return Ability.TYPES[id]["upgrade"] if Ability.TYPES.has(id) else ITEMS[item]["name"]
	return "%s %s" % [ITEMS[item]["name"], NUMERALS[tier]]


static func bomb_damage(tier: int, tags: Array) -> float:
	return ITEMS["bomb"]["damage"][tier - 1] * (1.0 if "flying" in tags else KAMIKAZE)


# What a bomb would do on a kind of dino.
static func bomb_info(tier: int, tags: Array) -> String:
	return ("Dropped from the air: %d to every enemy next to it, once a battle" if "flying" in tags
			else "Kamikaze: blows itself up for %d to every enemy next to it") % roundi(bomb_damage(tier, tags))


# The equipped weapon's id, or "" for natural attacks.
static func weapon(gear: Dictionary) -> String:
	for item in gear:
		if is_weapon(item):
			return item
	return ""


# Total gold spent on one item up to a tier.
static func spent(item: String, tier: int) -> int:
	var total := 0
	for i in tier:
		total += ITEMS[item]["costs"][i]
	return total


static func value(gear: Dictionary) -> int:
	var total := 0
	for item in gear:
		total += spent(item, gear[item])
	return total


# Attachments and the upgrades made to them, all counted together: a Laser III and a Shield I are 4.
static func count(gear: Dictionary) -> int:
	var total := 0
	for item in gear:
		total += gear[item]
	return total


static func bonus(gear: Dictionary, layer: String) -> float:
	return ITEMS[layer]["amount"][gear[layer] - 1] if gear.has(layer) else 0.0


# Whether something that may come from another computer is a set of attachments.
static func is_valid(gear: Variant) -> bool:
	if not gear is Dictionary:
		return false
	var weapons := 0
	for item in gear:
		if not item is String or not ITEMS.has(item) or not gear[item] is int or gear[item] < 1 or gear[item] > max_tier(item):
			return false
		weapons += int(is_weapon(item))
	return weapons <= 1


# Gold needed for an item's next tier, or -1 if it is maxed.
static func next_cost(gear: Dictionary, item: String) -> int:
	var tier: int = gear.get(item, 0)
	return -1 if tier >= max_tier(item) else ITEMS[item]["costs"][tier]


# Gold returned for the weapon that fitting this item would replace.
static func refund(gear: Dictionary, item: String) -> int:
	var old := weapon(gear)
	return spent(old, gear[old]) if is_weapon(item) and old != "" and old != item else 0


static func fit(gear: Dictionary, item: String) -> void:
	var old := weapon(gear)
	if is_weapon(item) and old != "" and old != item:
		gear.erase(old)
	gear[item] = gear.get(item, 0) + 1
