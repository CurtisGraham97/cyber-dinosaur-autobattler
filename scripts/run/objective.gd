class_name Objective
extends RefCounted
# The kinds of fight on the world map. How each one plays out is in Mission.

# "turns" is the limit; running out loses the fight, except when defending. "gold" is added
# to the reward for the harder ones. "late" is the share of the enemy that lands in waves after
# the start; without it they are all there from the beginning. "dino" is for those that also give
# each player a random dino. "icon" is drawn by WorldMap.
const TYPES := {
	"demolition": {
		"name": "Demolition", "color": Color(1.0, 0.5, 0.2), "turns": 10, "gold": 10,
		"goal": "Plant explosives on both reactors.",
		"how": "Move a dino next to a reactor and press Plant charge. Guards wait beside each one.",
	},
	"defend": {
		"name": "Defend", "color": Color(0.3, 0.7, 1.0), "turns": 6, "gold": 0, "late": 0.6,
		"goal": "Hold the command post for 6 turns.",
		"how": "You are surrounded: more of them land every turn or two, where the red marker is. They breach the post by having more dinos in the ring than you at the end of a turn. Three breaches and it falls.",
	},
	"escort": {
		"name": "Escort", "color": Color(1.0, 0.85, 0.3), "turns": 13, "gold": 10,
		"goal": "Get the convoy to the far side.",
		"how": "You drive the convoy like a dino, but it can't fight. Lose it and you lose the fight.",
	},
	"uplink": {
		"name": "Uplink", "color": Color(0.8, 0.5, 1.0), "turns": 12, "gold": 0,
		"goal": "Hold the uplinks. First to 10 points wins.",
		"how": "Stand on an uplink to take it. It stays yours until an enemy stands there, and scores a point every turn.",
	},
	"rescue": {
		"name": "Egg rescue", "color": Color(0.4, 1.0, 0.6), "turns": 13, "gold": 20, "dino": true,
		"goal": "Grab the stolen egg and bring it home.",
		"how": "Move next to the egg and press Pick up. The carrier is slowed, and drops the egg if it falls.",
	},
	"boss": {
		"name": "Boss", "color": Color(1.0, 0.25, 0.3), "turns": 16, "gold": 0,
		"goal": "Take down the boss.",
		"how": "Only the boss has to fall. It acts every time the enemy has a go.",
	},
}
# Those that ordinary fights are picked from.
const FIGHTS := ["demolition", "defend", "escort", "uplink", "rescue"]


static func get_type(id: String) -> Dictionary:
	return TYPES[id]
