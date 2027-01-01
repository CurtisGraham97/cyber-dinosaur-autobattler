class_name Story
extends RefCounted
# The words of the campaign's story, as pages for StoryScreen; see docs/story.md. Players see three
# moments in each world: one as a run starts, one after one of its bosses, and one when it is won.
# A page is {"picture": a file in assets/story, "title", "lines": [[who says it or "", text]], "button"}.

# What a lost or won world leaves behind, on this PC:
#   {"losses": {world: how many since it was last won}, "won": {world: {"name": a named survivor or
#   "", "mech": whether a fully mechanical dino survived}}}
# Nothing shows it yet: it is there for opening the worlds in order. Co-op runs are left out.
# Tests keep theirs somewhere else.
static var record_path := "user://story.save"

# The AI that stole the eggs. It never says where they are, only that they are on another continent.
const M := "M"

# Each moment is [picture, what happens, what M says]. "after" is the continent whose boss has the
# middle one, counted from 0; it is never the last.
const MOMENTS := {
	"ossara": {
		"start": ["open_ossara", "They arrived in the dark. By sunrise, nests lay empty.",
			"Do not worry about your younglings. I will... enhance their lives."],
		"after": 0,
		"middle": ["fall_ossara_1", "Ramjaw lies still. Under the cracked metal, he is one of you. He hatched in your nests, years ago.",
			"Oh... You did not know. I have been taking your eggs for a very long time."],
		"end": ["won_ossara", "Tyrant Zero is dead, curled around half of your eggs. They are still warm.",
			"I told him to guard them from you. I think he was guarding them from me. The rest have gone to a different continent."],
	},
	"gondra": {
		"start": ["open_gondra", "The eggs need warmth, so most of the herd stays behind. A few of you cross the sea for the rest.",
			"So few of you. I have an army, and I made it from your kind."],
		"after": 5,
		"middle": ["fall_gondra_6", "Skyrender carried away every stolen egg. Dying, she opens one claw. Inside is the egg she never handed over. It hatches, and the first thing it sees is you.",
			"She told me that one broke."],
		"end": ["won_gondra", "The Colossus has fallen. Behind her are thousands of eggs, all safe. Only one row is empty shells. It is yours.",
			"Yours have hatched. I was the first thing they saw. They have gone to a different continent."],
	},
	"velucia": {
		"start": ["open_velucia", "The herd stays to guard the nursery. A few of you follow the small footprints down to the sea.",
			"They do not remember you. They answer to me now."],
		"after": 5,
		"middle": ["fall_velucia_6", "Thunderhead never made a sound. Then, dying, he roared. Far away, your younglings roared back.",
			"I built him without fear, pain or memory. So what was he calling to?"],
		"end": ["end_stop", "Leviathan is dead, and the last door opens. Your younglings run past M's lights and straight to the herd. The smallest one stops to bite through the cable.",
			"I made them stronger. I made them better. Why do they still want y"],
	},
}


# --- Pages

# As a run starts: why the herd is small.
static func opening(world: String) -> Dictionary:
	return _page(MOMENTS[world]["start"], WorldAtlas.WORLDS[world]["name"], "Set out")


# After the boss of a continent, or {} if nothing is told there.
static func after_boss(world: String, continent: int) -> Dictionary:
	if continent != MOMENTS[world]["after"]:
		return {}
	return _page(MOMENTS[world]["middle"], WorldAtlas.continent(world, continent)["boss"][1])


# When a world is won.
static func ending(world: String) -> Dictionary:
	return _page(MOMENTS[world]["end"], WorldAtlas.continent(world, WorldAtlas.size(world) - 1)["boss"][1])


static func _page(moment: Array, title: String, button := "Continue") -> Dictionary:
	return {"picture": moment[0], "title": title, "lines": [["", moment[1]], [M, moment[2]]], "button": button}


static func is_mech(dino: Dictionary) -> bool:
	return Figure.stage(dino["gear"]) >= Figure.STAGES[-1][0]


# --- What is remembered between runs

static func record() -> Dictionary:
	var out := {"losses": {}, "won": {}}
	# Unlike parse_string, this is quiet about a damaged file.
	var json := JSON.new()
	if not FileAccess.file_exists(record_path) or json.parse(FileAccess.get_file_as_string(record_path)) != OK:
		return out
	var held: Variant = json.data
	if not held is Dictionary:
		return out
	for world: String in WorldAtlas.WORLDS:
		var losses: Variant = held["losses"].get(world) if held.get("losses") is Dictionary else null
		if losses is float and losses > 0:
			out["losses"][world] = int(losses)
		var won: Variant = held["won"].get(world) if held.get("won") is Dictionary else null
		if won is Dictionary:
			out["won"][world] = {"name": Fighter.clean_name(str(won.get("name", ""))), "mech": won.get("mech") == true}
	return out


# Remember how a run ended.
static func note_end(run: Campaign) -> void:
	var now := record()
	if run.won:
		var named := run.roster.filter(func(dino: Dictionary) -> bool: return dino.has("name"))
		now["won"][run.world_id] = {"name": named[0]["name"] if not named.is_empty() else "", "mech": run.roster.any(is_mech)}
		now["losses"].erase(run.world_id)
	else:
		now["losses"][run.world_id] = now["losses"].get(run.world_id, 0) + 1
	var file := FileAccess.open(record_path, FileAccess.WRITE)
	if file != null:
		file.store_string(JSON.stringify(now))
