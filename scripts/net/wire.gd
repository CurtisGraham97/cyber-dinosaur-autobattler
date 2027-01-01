class_name Wire
extends RefCounted
# The messages players send each other: dictionaries with a "type" and exactly the fields
# listed here. Everything received is checked before use, as it may come from a modified game.

const VERSION := 22
const MAX_FROM_GUEST := 4096
const MAX_FROM_HOST := 32768
const MAX_NAME := 16
const ID_BYTES := 16

const TO_HOST := {
	"join": {"name": TYPE_STRING, "id": TYPE_PACKED_BYTE_ARRAY},
	"team": {"team": TYPE_INT},
	"army": {"entries": TYPE_ARRAY},
	"command": {"seq": TYPE_INT, "command": TYPE_DICTIONARY},
	"resign": {},
	"rematch": {},
	"bye": {},
	# Co-op only; see CoopGame.
	"choose": {"starter": TYPE_STRING, "world": TYPE_STRING},
	"vote": {"choice": TYPE_INT},
	"act": {"action": TYPE_DICTIONARY},
	"done": {},
	"deploy": {"hexes": TYPE_ARRAY},
}
const TO_GUEST := {
	# Who is in the lobby, what the battle will be like and why they are there, if that is news.
	"lobby": {"names": TYPE_ARRAY, "teams": TYPE_ARRAY, "ffa": TYPE_BOOL, "mode": TYPE_STRING, "you": TYPE_INT, "budget": TYPE_INT, "seconds": TYPE_INT, "note": TYPE_STRING},
	"setup": {"names": TYPE_ARRAY, "teams": TYPE_ARRAY, "you": TYPE_INT, "terrain": TYPE_PACKED_BYTE_ARRAY,
			"biome": TYPE_STRING, "mode": TYPE_STRING, "sites": TYPE_ARRAY, "budget": TYPE_INT, "seconds": TYPE_INT},
	"start": {"armies": TYPE_ARRAY, "state": TYPE_DICTIONARY, "seq": TYPE_INT, "left": TYPE_FLOAT},
	"update": {"events": TYPE_ARRAY, "state": TYPE_DICTIONARY, "seq": TYPE_INT, "left": TYPE_FLOAT},
	"over": {"winner": TYPE_INT, "reason": TYPE_STRING},
	"notice": {"code": TYPE_STRING, "player": TYPE_INT},
	"bye": {"why": TYPE_STRING},
	# Co-op only.
	"run": {"names": TYPE_ARRAY, "stage": TYPE_STRING, "world": TYPE_STRING, "data": TYPE_DICTIONARY, "picks": TYPE_ARRAY,
			"ready": TYPE_ARRAY, "result": TYPE_DICTIONARY},
	"mission": {"terrain": TYPE_PACKED_BYTE_ARRAY},
	"begin": {"hexes": TYPE_ARRAY, "state": TYPE_DICTIONARY, "seq": TYPE_INT},
}
const EVENTS := {
	"turn": {"turn": TYPE_INT},
	"moved": {"unit": TYPE_INT, "path": TYPE_ARRAY},
	"attacked": {"unit": TYPE_INT, "target": TYPE_INT, "ranged": TYPE_BOOL, "chance": TYPE_INT, "roll": TYPE_INT, "hit": TYPE_BOOL,
			"damage": TYPE_FLOAT, "stunned": TYPE_BOOL, "killed": TYPE_BOOL, "splash": TYPE_ARRAY, "missed": TYPE_ARRAY, "reflected": TYPE_FLOAT, "fell": TYPE_BOOL},
	"bristled": {"unit": TYPE_INT},
	"healed": {"unit": TYPE_INT, "healed": TYPE_ARRAY},
	"devoured": {"unit": TYPE_INT, "target": TYPE_INT, "healed": TYPE_ARRAY},
	"pounced": {"unit": TYPE_INT, "path": TYPE_ARRAY},
	"spat": {"unit": TYPE_INT, "target": TYPE_INT, "caught": TYPE_ARRAY},
	"bombed": {"unit": TYPE_INT, "hits": TYPE_ARRAY, "lost": TYPE_BOOL},
	# From army upgrades: fires on overwatch, walks over small ones, slows or frightens those near
	# it, and blows up as it dies.
	"alert": {"unit": TYPE_INT},
	"trampled": {"unit": TYPE_INT, "hits": TYPE_ARRAY},
	"shaken": {"unit": TYPE_INT, "caught": TYPE_ARRAY},
	"cowed": {"unit": TYPE_INT, "caught": TYPE_ARRAY},
	"burst": {"unit": TYPE_INT, "hits": TYPE_ARRAY},
	"withdrew": {"player": TYPE_INT, "heir": TYPE_INT, "units": TYPE_ARRAY},
	"over": {"winner": TYPE_INT},
	"arrived": {"unit": TYPE_INT},
	"news": {"text": TYPE_STRING, "hex": TYPE_VECTOR2I},
}


static func encode(message: Dictionary) -> PackedByteArray:
	return var_to_bytes(message)


# The message, or an empty dictionary if it isn't one the receiver should accept.
static func decode(bytes: PackedByteArray, for_host: bool) -> Dictionary:
	if bytes.is_empty() or bytes.size() > (MAX_FROM_GUEST if for_host else MAX_FROM_HOST):
		return {}
	# Unlike bytes_to_var_with_objects, this can't create objects or run code.
	var message: Variant = bytes_to_var(bytes)
	return message if _matches(message, TO_HOST if for_host else TO_GUEST) else {}


# Whether events from the host can safely be played on this map with this many dinos.
static func valid_events(events: Array, terrain: Terrain, count: int) -> bool:
	for event in events:
		if not _matches(event, EVENTS):
			return false
		for key in ["unit", "target"]:
			if event.has(key) and (event[key] < 0 or event[key] >= count):
				return false
		if event.has("hex") and not terrain.cells.has(event["hex"]):
			return false
		if event.has("reflected") and not is_finite(event["reflected"]):
			return false
		# Who else was hurt, as [index, damage, killed].
		for hit in event.get("splash", []) + event.get("hits", []):
			if not hit is Array or hit.size() != 3 or not hit[0] is int or hit[0] < 0 or hit[0] >= count \
					or not hit[1] is float or not is_finite(hit[1]) or not hit[2] is bool:
				return false
		for index in event.get("missed", []) + event.get("caught", []) + event.get("units", []):
			if not index is int or index < 0 or index >= count:
				return false
		# Who was healed, as [index, amount].
		for heal in event.get("healed", []):
			if not heal is Array or heal.size() != 2 or not heal[0] is int or heal[0] < 0 or heal[0] >= count or not heal[1] is float or not is_finite(heal[1]):
				return false
		if event["type"] == "pounced" and event["path"].size() != 2:
			return false
		if event["type"] in ["moved", "pounced"]:
			if event["path"].is_empty() or event["path"].size() > terrain.cells.size():
				return false
			for hex in event["path"]:
				if not hex is Vector2i or not terrain.cells.has(hex):
					return false
	return true


# Names come from strangers, so keep them short and plain.
static func clean_name(player_name: String) -> String:
	var clean := plain(player_name, MAX_NAME)
	return clean if clean != "" else "Guest"


# A name with nothing in it but letters, digits, spaces, hyphens and underscores, and no longer
# than `most`. It can come out empty.
static func plain(text: String, most: int) -> String:
	var clean := ""
	for c in text.left(100):
		if c in "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789 -_":
			clean += c
	return clean.strip_edges().left(most).strip_edges()


# Identifies the messages and the game's numbers, so different versions refuse to play.
static func rules_hash() -> PackedByteArray:
	var worlds := WorldAtlas.WORLDS.keys().map(func(id: String) -> Array: return WorldAtlas.shapes(id).stops)
	var rules := [VERSION, Skirmish.MODES, Skirmish.CARRY_MOVE, Skirmish.HOME_RADIUS, Skirmish.UPLINK_POINTS, Skirmish.FUSE, Biome.TYPES.keys(), Tech.TYPES, Tech.NUMBERS, Tech.CONDITIONS, Mystery.EVENTS, Objective.TYPES, Campaign.STARTERS, WorldAtlas.WORLDS, worlds, Catalog.TYPES, Gear.ITEMS, Ability.TYPES, Ability.REST, Ability.SLOW, Gear.KAMIKAZE, Gear.GUN_SHARE, Gear.OWN_SHOT_SHARE, Match.BLAST_RADIUS, Match.MAX_TURNS, Match.MAX_ARMY, Match.CHARGE_MOVE, Match.MIN_CHANCE,
			Match.MAX_CHANCE, Match.DISTANCE_PENALTY, Match.HEIGHT_BONUS, Match.HIGH_GROUND, Fighter.MAX_NAME, Match.TREE_COVER, Match.CROWDED, Match.BRISTLE_COVER, Match.BRISTLE_REFLECT, Match.SWARM, Match.CRUSH, Match.SPIKED_HIDE, Match.BRISTLE_DAMAGE, Terrain.HEIGHT_PER_RANGE, Terrain.COLS, Terrain.ROWS, Terrain.DUEL, Terrain.MAX_CLIMB, Terrain.RINGS, Terrain.ZONE, Match.ARMY_LIMITS]
	return var_to_str(rules).sha256_buffer()


static func _matches(message: Variant, kinds: Dictionary) -> bool:
	if not message is Dictionary or not message.get("type") is String or not kinds.has(message["type"]):
		return false
	var fields: Dictionary = kinds[message["type"]]
	if message.size() != fields.size() + 1:
		return false
	for key in fields:
		if not message.has(key) or typeof(message[key]) != fields[key]:
			return false
	return true
