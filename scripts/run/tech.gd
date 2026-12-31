class_name Tech
extends RefCounted
# Upgrades for the whole army, from tech shops and sub-bosses. A run can own one of each.
# Those that change a dino's stats do so in `apply`. Those with rules in battle become the dino's
# `perks`, which Match looks at. The rest are used by Campaign.
# Conditions come from mystery stops, good and bad. They sit in the same list, but wear off
# when the next boss falls.

# "for" is who an upgrade is for, if not everyone: one of Catalog.GROUPS, or "shot" for dinos that
# can shoot. "perk" marks those with rules in battle.
const TYPES := {
	"servos": {"name": "Servo Legs", "cost": 110, "info": "All dinos: +1 move."},
	"claws": {"name": "Monofilament Claws", "cost": 110, "info": "All dinos: +15% damage."},
	"hide": {"name": "Nanoweave Hide", "cost": 100, "info": "All dinos: +20% flesh."},
	"barrier": {"name": "Barrier Projector", "cost": 110, "info": "All dinos: +10 shield."},

	"blood_scent": {"name": "Blood Scent", "cost": 90, "for": "swarm", "perk": true, "info": "Packs: after a kill, the killer can move 2 more hexes."},
	"frenzy": {"name": "Feeding Frenzy", "cost": 100, "for": "swarm", "perk": true, "info": "Packs: each hit on an enemy makes their next one on it this turn do 10% more."},
	"hit_and_run": {"name": "Hit and Run", "cost": 90, "for": "swarm", "perk": true, "info": "Packs: run past anyone after attacking. 15% harder to hit if they get clear."},
	"roar": {"name": "Challenge Roar", "cost": 90, "for": "plated", "perk": true, "info": "Enemies beside a plated dino are 15% less likely to hit anyone else."},
	"reactive": {"name": "Reactive Plates", "cost": 90, "for": "plated", "perk": true, "info": "The first hit each plated dino takes in a battle does half damage."},
	"shield_line": {"name": "Shield Line", "cost": 100, "for": "plated", "perk": true, "info": "Plated dinos standing side by side share the damage they take."},
	"earthshaker": {"name": "Earthshaker", "cost": 90, "for": "titan", "perk": true, "info": "Titans: enemies beside one when it stops moving are slowed."},
	"trample": {"name": "Trample", "cost": 90, "for": "titan", "perk": true, "info": "Titans walk through small enemies, for half their melee damage."},
	"apex": {"name": "Apex Predator", "cost": 80, "for": "titan", "perk": true, "info": "Titans: a kill makes enemies within 3 hexes 15% less likely to hit next go."},

	"high_ground": {"name": "High Ground Doctrine", "cost": 80, "for": "shot", "perk": true, "info": "Shots from higher ground also do 20% more damage."},
	"overwatch": {"name": "Overwatch", "cost": 110, "for": "shot", "perk": true, "info": "Dinos that end their go without shooting fire at the next enemy to move in range."},
	"marked": {"name": "Marked Target", "cost": 80, "for": "shot", "perk": true, "info": "A shot that hits makes the next melee attack on that enemy 15% more accurate."},

	"overclock": {"name": "Overclocked Reactors", "cost": 100, "perk": true, "info": "+25% damage, but your dead explode: 20 damage to anyone beside them."},
	"glass": {"name": "Glass Fangs", "cost": 90, "info": "+2 move and +10% accuracy, but no armour at all."},
	"blood_money": {"name": "Blood Money", "cost": 70, "info": "Victories pay double, but dinos that fall are lost at once."},

	"medbay": {"name": "Field Medbay", "cost": 80, "info": "Wounded dinos recover after every victory."},
	"bonds": {"name": "War Bonds", "cost": 70, "info": "+20 gold for every victory."},
	"hatchery": {"name": "Hatchery", "cost": 60, "info": "Rescued eggs give you a choice of two dinos."},
	"salvage": {"name": "Salvage Crew", "cost": 70, "info": "+5 gold for each enemy with attachments you destroy."},
	"black_market": {"name": "Black Market", "cost": 60, "info": "Tech shops sell one more attachment, already at tier II."},
}

# How much the perks do: extra hexes, percentages, shares of damage and damage. The texts above
# have to say the same.
const NUMBERS := {
	"scent": 2, "frenzy": 10, "elusive": 15, "roar": 15, "reactive": 0.5, "trample": 0.5, "apex": 15, "apex_reach": 3,
	"high_ground": 20, "marked": 15, "burst": 20.0,
}

const CONDITIONS := {
	"adrenaline": {"name": "Adrenaline", "info": "All dinos: +10% damage.", "good": true},
	"tailwind": {"name": "Tailwind", "info": "All dinos: +1 move.", "good": true},
	"focus": {"name": "Neural Link", "info": "All dinos: +8% accuracy.", "good": true},
	"jammed": {"name": "Jammed Sensors", "info": "All dinos: -8% accuracy.", "good": false},
	"weary": {"name": "Weary Legs", "info": "All dinos: -1 move.", "good": false},
	"sickness": {"name": "Spore Sickness", "info": "All dinos: -10% flesh.", "good": false},
}


# About an upgrade or a condition.
static func about(id: String) -> Dictionary:
	return TYPES[id] if TYPES.has(id) else CONDITIONS[id]


# Whether an upgrade does anything for a dino, given as {id, gear}.
static func suits(id: String, dino: Dictionary) -> bool:
	match TYPES[id].get("for", ""):
		"":
			return true
		"shot":
			return Catalog.get_type(dino["id"]).has("shot") or Gear.weapon(dino["gear"]) != ""
	return TYPES[id]["for"] in Catalog.tags(dino["id"])


static func apply(owned: Array, f: Fighter) -> void:
	f.perks = owned.filter(func(id: String) -> bool: return TYPES.has(id) and TYPES[id].has("perk") and suits(id, {"id": f.type_id, "gear": f.gear}))
	f.plates = "reactive" in f.perks
	if "servos" in owned:
		f.move += 1
	if "claws" in owned:
		f.attack *= 1.15
	if "hide" in owned:
		f.max_hp *= 1.2
		f.hp *= 1.2
	if "barrier" in owned:
		f.max_shield += 10.0
		f.shield += 10.0
	if "overclock" in owned:
		f.attack *= 1.25
	if "glass" in owned:
		f.move += 2
		f.accuracy += 10
		f.max_armour = 0.0
		f.armour = 0.0
	if "adrenaline" in owned:
		f.attack *= 1.1
	if "tailwind" in owned:
		f.move += 1
	if "focus" in owned:
		f.accuracy += 8
	if "jammed" in owned:
		f.accuracy -= 8
	if "weary" in owned:
		f.move = maxi(f.move - 1, 1)
	if "sickness" in owned:
		f.max_hp *= 0.9
		f.hp *= 0.9
