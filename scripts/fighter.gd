class_name Fighter
extends RefCounted
# One dino's stats and state, with no graphics. Match changes it; Unit draws it.

const LAYERS := ["shield", "armour", "flesh"]
# The longest name a player can give a dino.
const MAX_NAME := 14

var index := 0
var type_id := ""
var display_name := ""
# The boss it looks like, for those with a part of their own (see GearRig.BOSS_PARTS), or "".
var look := ""
var tags := []
var side := 0
var hex := Vector2i.ZERO

var max_hp := 1.0
var hp := 1.0
var max_shield := 0.0
var shield := 0.0
var max_armour := 0.0
var armour := 0.0

# Its melee attack: damage, how far it reaches and how often it hits.
var attack := 1.0
var reach := 1
var accuracy := 80
# Its ranged attack, from a weapon or its own: how far it goes, or 0 for none, its damage as a
# multiple of melee, how much more accurate it is, and its multipliers against each layer.
var shot_range := 0
var shot_power := 1.0
var shot_aim := 0
var shot_vs := {"shield": 1.0, "armour": 1.0, "flesh": 1.0}
# The further of the two.
var attack_range: int:
	get:
		return maxi(reach, shot_range)
var evasion := 0
var move := 4
var weapon := ""
var weapon_tier := 0
# Attachments, item id -> tier, for drawing them.
var gear := {}

# Share of a ranged hit that enemies next to the target take too.
var splash := 0.0
# What its bomb does, and whether it still has one to use.
var bomb := 0.0
var armed := false

# Turn state: still to be activated this turn, how much of its move it has used and whether
# it has used its ranged and its melee attack in this activation, and whether it misses its
# next one. Most other actions take the place of both attacks.
var ready := true
var used := 0
var shot := false
var struck := false
var acted: bool:
	get:
		return shot or struck
var stunned := false
# Moves further, and stuns on its first hit.
var charging := false
# Plates up and spikes out: harder to hurt up close, and melee attacks that miss hurt the attacker.
var bristling := false
# These wear off at the end of its next activation: a shorter move, and how much less likely it
# is to hit, in percent.
var slowed := false
var blinded := 0
# Turns until it can use a tiring ability again.
var rest := 0
# Once dead: nothing is left of its body, so it can't be devoured.
var eaten := false
# The army upgrades with rules in battle that it has, by id; see Tech.apply. What follows is for them.
var perks := []
# Extra hexes it can still move this activation, for a kill.
var extra := 0
# How often packs have hit it this turn, and whether a titan has trampled it.
var hounded := 0
var trampled := false
# Until its next go: harder to hit, after a hit and run; or ready to shoot at whoever comes into range.
var elusive := false
var watching := false
# The next hit does half damage.
var plates := false
# Less likely to hit until the end of its next activation, for fear of a titan.
var scared := false
# A shot has marked it for the next melee attack.
var marked := false
# The leader in a boss fight.
var boss := false
# Which player commands it in co-op; ANYONE for the convoy.
const ANYONE := -1
var owner := 0
# Computer only: waits for the player to come close.
var guard := false


# `entry` is a roster or wave entry: {id, hex, gear}, and "name" if its player gave it one. Solo fights can add a power multiplier,
# "wounded" (starts with half its flesh), and for bosses a name, "health", "might" and "blow".
func _init(entry: Dictionary, p_side: int) -> void:
	var d := Catalog.get_type(entry["id"])
	gear = entry["gear"]
	var power: float = entry.get("power", 1.0)
	type_id = entry["id"]
	hex = entry["hex"]
	side = p_side
	boss = entry.get("boss", false)
	display_name = entry["name"] if boss and entry.has("name") else name_of(entry)
	look = entry.get("look", display_name if boss else "")
	guard = entry.get("guard", false)
	owner = entry.get("owner", 0)
	tags = d["tags"]
	charging = "charge" in tags
	max_hp = (d["hp"] * entry.get("health", 1.0) + Gear.bonus(gear, "flesh")) * power
	hp = max_hp / 2.0 if entry.get("wounded", false) else max_hp
	max_shield = Gear.bonus(gear, "shield") * power
	shield = max_shield
	max_armour = (d["armour"] + Gear.bonus(gear, "armour")) * power
	armour = max_armour
	attack = d["attack"] * entry.get("might", 1.0) * power
	reach = d["range"]
	accuracy = d["accuracy"]
	evasion = d["evasion"]
	move = d["move"]
	if d.has("shot"):
		shot_range = d["shot"]["range"]
		shot_power = d["shot"]["attack"] / d["attack"]
		shot_aim = d["shot"]["accuracy"] - accuracy
		shot_vs.merge(d["shot"].get("vs", {}), true)
	if gear.has("bomb"):
		bomb = Gear.bomb_damage(gear["bomb"], tags) * power
		armed = true
	weapon = Gear.weapon(gear)
	if weapon != "":
		var w: Dictionary = Gear.ITEMS[weapon]
		weapon_tier = gear[weapon]
		shot_power = Gear.shot_damage(weapon, weapon_tier, type_id, attack) / attack
		shot_range = maxi(shot_range, w["range"])
		shot_aim = w["accuracy"] - accuracy
		splash = w.get("splash", 0.0)
		for layer in LAYERS:
			shot_vs[layer] *= w["vs"][layer]
	# After the gun, so that its shots are scaled too.
	attack *= entry.get("blow", 1.0)


# --- Names that players give their dinos. An entry holds one as "name", or has no such key.

# What someone typed, or another computer sent, made short and plain. It can come out empty.
static func clean_name(text: String) -> String:
	return Wire.plain(text, MAX_NAME)


# Name the dino of a roster entry, or with nothing left of the name, let it go by its kind again.
static func rename(entry: Dictionary, text: String) -> void:
	var clean := clean_name(text)
	if clean == "":
		entry.erase("name")
	else:
		entry["name"] = clean


# What to call the dino of a roster entry: its name, or else its kind.
static func name_of(entry: Dictionary) -> String:
	var given := clean_name(entry.get("name", ""))
	return given if given != "" else Catalog.get_type(entry["id"])["name"]


# The damage of one of its attacks before anything adds to it.
func damage(ranged: bool) -> float:
	return attack * shot_power if ranged else attack


func aim(ranged: bool) -> int:
	return accuracy + (shot_aim if ranged else 0)


# Damage multipliers of one of its attacks against each layer.
func vs(ranged: bool) -> Dictionary:
	return shot_vs if ranged else Match.BOMB_LAYERS


# Use up both attacks.
func spend() -> void:
	shot = true
	struck = true


# How far it can move in one activation, in hexes.
func move_total() -> int:
	return maxi(move + (Match.CHARGE_MOVE if charging else 0) - (Ability.SLOW if slowed else 0), 1)


# One of the numbers in Ability for this dino, or 0.
func value(key: String) -> int:
	return Ability.value(type_id, key, gear.has("implant"))


# What it can do instead of attacking, or "".
func action() -> String:
	return Ability.TYPES[type_id].get("action", "") if Ability.TYPES.has(type_id) else ""


# Whether another dino's ability has left it worse off.
func is_shaken() -> bool:
	return stunned or slowed or scared or blinded > 0


func alive() -> bool:
	return hp > 0.0


# Damage goes through shield, then armour, then flesh. What a layer doesn't absorb
# carries on to the next one, with that layer's multiplier. Returns the total lost.
func take_damage(amount: float, vs: Dictionary) -> float:
	var before := shield + armour + hp
	var absorbed := minf(shield, amount * vs["shield"])
	shield -= absorbed
	amount -= absorbed / vs["shield"]
	absorbed = minf(armour, amount * vs["armour"])
	armour -= absorbed
	amount -= absorbed / vs["armour"]
	hp = maxf(hp - amount * vs["flesh"], 0.0)
	return before - (shield + armour + hp)


# How much raw damage it would take to kill this from a given kind of attack.
func toughness(vs: Dictionary) -> float:
	return shield / vs["shield"] + armour / vs["armour"] + hp / vs["flesh"]
