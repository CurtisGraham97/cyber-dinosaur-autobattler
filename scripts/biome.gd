class_name Biome
extends RefCounted
# How the battlefield looks. Only looks: every biome has the same kinds of ground, with the same
# rules. A continent's biome is in world_atlas.gd; the ones without one, and online battles, use the meadow.
# The tiles are made by assets/models/terrain/source/build_biomes.py.

const DEFAULT := "meadow"
# "tiles" is how the names of its models start. Names keep the words "trees" and "water", as the
# rules use them.
const TYPES := {
	"meadow": {"tiles": "hex", "names": {}},
	"desert": {"tiles": "desert", "names": {
		Terrain.GRASS: "Hardpan", Terrain.ROCK: "Sandstone", Terrain.SAND: "Dune", Terrain.WATER: "Water (oasis)", Terrain.TREES: "Trees (cacti)"}},
	"jungle": {"tiles": "jungle", "names": {
		Terrain.GRASS: "Jungle floor", Terrain.ROCK: "Mossy rock", Terrain.SAND: "Mud", Terrain.WATER: "Water (river)", Terrain.TREES: "Trees (jungle)"}},
	"mushroom": {"tiles": "mushroom", "names": {
		Terrain.GRASS: "Mycelium", Terrain.ROCK: "Slate", Terrain.SAND: "Spore drift", Terrain.WATER: "Water (glowing)", Terrain.TREES: "Trees (giant mushrooms)"}},
	"volcano": {"tiles": "volcano", "names": {
		Terrain.GRASS: "Ash", Terrain.ROCK: "Basalt", Terrain.SAND: "Ash drift", Terrain.WATER: "Lava (counts as water)", Terrain.TREES: "Trees (charred)"}},
	"frozen": {"tiles": "frozen", "names": {
		Terrain.GRASS: "Snow", Terrain.ROCK: "Ice", Terrain.SAND: "Frozen gravel", Terrain.WATER: "Water (icy)", Terrain.TREES: "Trees (snowy)"}},
	"scrap": {"tiles": "scrap", "names": {
		Terrain.GRASS: "Deck plates", Terrain.ROCK: "Scrap heap", Terrain.SAND: "Rust dust", Terrain.WATER: "Coolant (counts as water)", Terrain.TREES: "Pylons (count as trees)"}},
}
const FILES := {Terrain.GRASS: "grass", Terrain.ROCK: "rock", Terrain.SAND: "sand", Terrain.WATER: "water", Terrain.TREES: "trees"}


# The model of a kind of ground.
static func tile(biome: String, type: int) -> String:
	return "res://assets/models/terrain/%s_%s.glb" % [TYPES[biome]["tiles"], FILES[type]]


static func ground_name(biome: String, type: int) -> String:
	return TYPES[biome]["names"].get(type, Terrain.NAMES[type])
