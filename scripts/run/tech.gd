class_name Tech
extends RefCounted
# Upgrades for the whole army, from tech shops and sub-bosses. A run can own one of each.
# What they do in battle is in `apply`; the rest are used by Campaign.
# Conditions come from mystery stops, good and bad. They sit in the same list, but wear off
# when the next boss falls.

const TYPES := {
	"targeting": {"name": "Targeting Array", "cost": 90, "info": "All dinos: +6% accuracy."},
	"servos": {"name": "Servo Legs", "cost": 110, "info": "All dinos: +1 move."},
	"claws": {"name": "Monofilament Claws", "cost": 110, "info": "All dinos: +15% damage."},
	"hide": {"name": "Nanoweave Hide", "cost": 100, "info": "All dinos: +20% flesh."},
	"barrier": {"name": "Barrier Projector", "cost": 110, "info": "All dinos: +10 shield."},
	"camouflage": {"name": "Active Camouflage", "cost": 90, "info": "All dinos are 6% harder to hit."},
	"medbay": {"name": "Field Medbay", "cost": 80, "info": "Wounded dinos recover after every victory."},
	"bonds": {"name": "War Bonds", "cost": 70, "info": "+20 gold for every victory."},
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


static func apply(owned: Array, f: Fighter) -> void:
	if "targeting" in owned:
		f.accuracy += 6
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
	if "camouflage" in owned:
		f.evasion += 6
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
