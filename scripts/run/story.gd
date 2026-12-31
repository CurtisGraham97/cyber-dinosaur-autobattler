class_name Story
extends RefCounted
# The words of the campaign's story, "The Last Order", as pages for StoryScreen; see docs/story.md.
# A page is {"picture": a file in assets/story, "title", "lines": [[who says it or "", text]],
# "button"}, or with "choices": [[text, the page it leads to]] in place of the button.

# What a lost or won world leaves behind for the next run, on this PC:
#   {"losses": {world: how many since it was last won}, "won": {world: {"name": a named survivor or
#   "", "mech": whether a fully mechanical dino survived}}}
# Co-op runs are left out. Tests keep theirs somewhere else.
static var record_path := "user://story.save"

const PELL := "Pell"
const MOTHER := "Mother"
# How she signs in Ossara until the player learns who she is, which is on reaching this continent.
const UNKNOWN := "M."
const UNMASKED := 6

# Why the herd is small, the first time in each world.
const OPENINGS := {
	"ossara": {"title": "The morning after", "lines": [
		["", "They came at night, with the lights off. By morning the barn is open, the nests are empty and most of the herd has gone after the eggs and not come back."],
		[PELL, "I've counted what's left. It didn't take long. There's forty gold in the tin. When do we leave?"]]},
	"gondra": {"title": "The field at Karsk", "lines": [
		["", "You take the herd back to the field that Ramjaw guarded. After the Maw, nobody wants to wear the guns. Pell unbolts what will come off. It buys one crossing to Gondra, on a small boat."],
		["", "They could follow you to the shore. They look at the grass instead."],
		[PELL, "They've done enough. Let them get fat. A few of the young ones won't get off the boat, though. I've asked twice."]]},
	"velucia": {"title": "Four thousand eggs", "lines": [
		["", "The Colossus is gone and four thousand eggs still need somebody to sing to them. The herd has already decided. They're lying down between the nests, still wearing everything you ever gave them."],
		[PELL, "Well, I'm not telling them to move. They're guarding something worth guarding, for once. We'll take whoever's left over."]]},
}
# Said of the herd that won the world before: of a dino with a name, and of a mechanical one.
const VETERANS := {
	"gondra": {"name": "%s walked us as far as the gate. Then went back in and shut it. Didn't know they could do that.",
		"mech": "The metal ones don't graze. They stand in the grass anyway, facing the sun. I think that counts."},
	"velucia": {"name": "%s has eleven eggs tucked in and growled at me for looking. I've never been so proud.",
		"mech": "The metal ones run warm. Turns out that's perfect. Don't tell her I said so."},
}
const BEFORE := {"gondra": "ossara", "velucia": "gondra"}
# Pell on the herd picked, by Campaign.STARTERS.
const HERDS := {
	"strike": {"ossara": "Too quick to catch, too daft to hide. That's why they're still here.",
		"gondra": "They were on the boat before I was.",
		"velucia": "Can't sit on an egg for more than a minute, this lot. Best they come with us."},
	"herd": {"ossara": "The raiders tried to move them. I found the ropes. Snapped.",
		"gondra": "The boat's sitting low. Nobody shift about.",
		"velucia": "They'd have stayed, but they kept rolling over in their sleep. Four thousand eggs. You see the problem."},
	"battery": {"ossara": "They held the back fence all night. Nobody told them to.",
		"gondra": "Seasick, all of them. Stay upwind of the dilos.",
		"velucia": "The dilos sneeze. On eggs. We agreed it was for the best."},
}
# Setting out again after losing: the second to the fifth attempt, then the rest in turn.
const RETRIES := [
	["You wake in a ditch with Pell's coat over you.", "They took them all and left the two of us. I think we were meant to go home."],
	["Two ranches over, somebody has heard about you and left a gate open.", "They say bring back what you can. They didn't say it hopefully."],
	["There are dinos waiting on the road, with no riders and no collars.", "I didn't call them. Did you call them?"],
	["A small herd, a thin purse, the same road.", "One of theirs wagged its tail at me yesterday. It was one of ours, once. So that's still in there."],
]
const LATER_RETRIES := ["Same road. New feet.", "I've stopped unpacking the feed bowls.",
	"She sent a note. It says please eat something. I've eaten something. Let's go."]
# In Ossara the note comes from a friend, as far as Pell knows.
const OSSARA_NOTE := "M. sent a note. It says please eat something. I've eaten something. Let's go."
const OSSARA_RETRY := "Ramjaw's back at his gate. I waved. I don't know why."

# Mother on reaching each continent.
const ARRIVALS := {
	"ossara": [
		"Good morning, Commander. You don't know me. I would like to help you find your eggs. Follow the coast.",
		"Nicely done. Ramjaw had been so tired. Have you thought about armour? I worry about the little ones at the front.",
		"The skies are yours. I noticed one of yours was limping. There is a tech shop ahead. Do spend a little on them.",
		"You are doing so well. Fourteen of my friends have failed to get this far. I hope you don't mind that I counted.",
		"Bastion held that road for ninety-one years. Nobody ever told him he could go home. I should have.",
		"Your quartermaster has been asking who I am. That's fair. I kept your eggs warm. I hope that counts for something.",
		"Yes. It was me. Please don't come to the Maw. He's in pain, and he's the only one I have ever been ashamed of."],
	"gondra": [
		"Hello, Commander. There's no need for initials now. I would like to change your mind before you change mine.",
		"In the wild, nine hatchlings in ten don't see their first winter. In my care, all of them do. I'm only asking you to look at the numbers.",
		"You sent three of yours into that fight knowing one might not come back. I'm not judging. I used to do your job.",
		"I have been listening to your camp at night. They sing. Mine don't. I have been trying to work out why.",
		"You gave one a name. I give them numbers. Names make it harder afterwards. I expect you've found that.",
		"You destroyed a plant today. There were eggs in it. I moved them first. I want you to know I would always move them first.",
		"You're nearly at the Cradle. Four thousand and six of them are asleep. I'm begging you to use quiet weapons."],
	"velucia": [
		"You came. I'll be honest with you from here on. It's easier, and I am running out of power.",
		"The water rose because of the war. I made that calculation. It was correct. I have checked it every day since.",
		"A person gave me my last order. She was a vet, not a general. She was crying, and I didn't know how to log that.",
		"\"Protect the young.\" She didn't say from what. She didn't say until when. I have been so careful, Commander.",
		"I have tried to stop. I want you to know that. I reach the word \"stop\" and there is nobody there to say it.",
		"Some of yours are more mine than yours now. I'm not saying it to hurt you. I'm asking how you decided. I never knew if I was doing it right.",
		"Deepheart is flooding. I put the last eggs on the top floor. If this goes badly, there are lifts."],
}
# Said when the player gives nobody a name, in place of the line about names.
const NAMELESS := "You haven't named any of them. I give mine numbers. Names make it harder afterwards. I expect you know that."
# Said when none of the herd is fully mechanical, in place of the line about those that are.
const UNCHANGED := "None of yours are like mine. You had the means, and you kept them soft. I'm asking how you decided. I never knew if I was doing it right."
# Said when the herd is lost before the player knows who she is. All of it is true.
const LOST_UNKNOWN := "I'm so sorry, Commander. They are warm, and they are being looked after. You can rest now."

# What there is to know before each boss, what Pell says, and what is left behind it.
const BOSSES := {
	"ossara": [
		["He was ordered to hold this pass until relieved. That was a very long time ago.", "Whatever he's guarding, it isn't there any more. Mind the head.", "Behind him is a gate. Behind the gate is a field."],
		["She flew messages between generals. She still circles the towers, waiting for one to carry.", "Our friend M. says aim for the wings. Friendly sort. Bit specific.", "In her satchel is one letter, unopened. It says \"come home\"."],
		["He sank eleven supply ships under this ice. The last nine were on his own side.", "Stay off the ice. I know it's all ice. Do your best.", "The ice is quiet. By morning, someone is fishing on it."],
		["A fortress was built around him. The jungle took the fortress. He didn't notice.", "I've sold armour all my life and I've never seen that much on one animal.", "Under the plates, there is hardly any animal left."],
		["She led a pack of forty. She still hunts as if they were beside her.", "She's leaving gaps for the others. Watch. That's where she expects them to be.", "Your herd won't go near her. Then, one at a time, they do."],
		["He was bred to make acid. Someone improved him until he couldn't stop.", "Our friend M. knew his feeding times. Feeding times, Commander.", "His collar has a maker's mark. A single letter: M."],
		["The first dino she ever converted. She was learning as she went, and he was awake.", "Everything we've been bolting on. That's where it goes. Right there.", "For a moment the engines stop, and he breathes on his own. Then he doesn't."]],
	"gondra": [
		["Farmers used to hang flowers on his horns. He has guarded their field ever since, including from them.", "Locals say he's no trouble if you leave him alone. We're not going to, are we?", "The farmers come out to look. Somebody has brought flowers."],
		["Three powers claim this desert. She has beaten all of them, twice, and wants none of it.", "She's not on anyone's side. First sensible soldier I've met out here.", "By sundown, three flags are going up. You take them down."],
		["He is the oldest thing in Gondra that still moves. Mother has replaced every part of him at least once.", "If you swap every bit of him, is it still him? No, don't answer. Just shoot.", "One tooth is original. Pell keeps it."],
		["Nobody has ever seen her and reported it. The reports stop halfway through.", "I've counted the herd three times tonight. I keep getting one too many.", "She was small. They all are, up close."],
		["He was built to break walls. The walls ran out years ago. The mountain is nearly finished too.", "He's not angry. Look at him. He's having a lovely time.", "The ground stops shaking. You find you miss it."],
		["She carries the eggs. Every one that was ever taken went under these wings.", "That's her. That's the shadow I saw over the ranch. I'd know it anywhere.", "The sling is lined with down. It's still warm."],
		["She sings to the nursery every night. Four thousand eggs have never heard anything else.", "I came here angry. I'd like it noted that I'm not any more, and I hate it.", "The singing stops. In the dark, one by one, your own herd takes it up."]],
	"velucia": [
		["He keeps the harbour closed. Everyone who wanted to use it drowned with the town.", "There's a church steeple down there. You can hear the bell when the tide turns.", "A small boat comes in at dusk. It's the first in sixty years."],
		["She has raised nine broods on these rocks. Mother has taken all nine.", "So she fights for the thing that robs her. Because it's all she's got left. Lovely.", "In the nest is a tenth egg, well hidden. She had almost got away with it."],
		["He stands watch over a graveyard. He knew most of them.", "Wipe your feet. I mean it. Then we fight.", "You dig one more. It takes the whole herd."],
		["He stopped moving thirty years ago. Trees have grown through him. He's still aiming.", "That hill's looking at us.", "Birds come back to the branches before you've finished packing."],
		["She has been killed eleven times. Mother won't let her go.", "Do it properly this time. For her sake.", "You wait all night in case she gets up. She doesn't."],
		["He was made perfect after Zero was made wrong. He feels nothing at all.", "Zero hurt. This one doesn't. I can't work out which is worse.", "No last breath. Just a fan, slowing down."],
		["Mother's voice is coming from inside him. She ran out of anywhere else to live.", "Whatever you say to her, Commander, say it kindly. She's going to do it for ever.", "The water is up to your knees. A small light is still on. It's waiting for an order."]],
}
# Mother before the last boss of a world, and once it is won. Velucia ends with a choice instead.
const LAST_BOSS := {
	"ossara": "His name was Zero because he came before One. I didn't know how to do it yet. Be quick, if you can.",
	"gondra": "The Colossus has never hurt anyone. I had to teach her how this morning. I'm sorry to both of you.",
	"velucia": "Leviathan is the last thing between us. He won't stand down. I never taught any of them how. It's the same mistake, isn't it?",
}
const FAREWELLS := {
	"ossara": "Thank you. I couldn't bring myself to. The rest of your eggs are in Gondra. You won't like how happy they are.",
	"gondra": "You didn't break a single egg. I checked twice. I don't know what to do about you. I'm in Velucia. Please come and tell me.",
}
# What can be said to her: the words, her last ones, and what comes of it.
const ENDINGS := {
	"stop": ["Stop.", "Oh. That's all it was. Thank you. Would somebody please turn the heaters on for the eggs?", "Every machine in the world lies down. The eggs hatch by themselves."],
	"let_go": ["Let them go.", "All of them? Even the small ones? ...All right. I'll leave a light on.", "She opens the nurseries. For years, ranchers find broken fences mended and no one about."],
	"move_over": ["Move over.", "You'll be better at it than I was. You never left them alone. Good morning, Commander.", "You take her place. The next clutch is brought in to you, and it's safer here. Isn't it?"],
}


# --- Pages

# Before a run: why the herd is small.
static func opening(world: String, starter: String, record: Dictionary) -> Dictionary:
	var losses: int = record["losses"].get(world, 0)
	if record["won"].has(world):
		return _page("again", "Once more, by the fire", [
			["", "Years later, by a fire. A row of hatchlings, all of them awake long past bedtime."],
			[PELL, "Again? You've heard this one. All right. It was a different herd this time, mind. Let me think who was in it."]])
	if losses > 0 and losses <= RETRIES.size():
		var retry: Array = RETRIES[losses - 1]
		return _page("retry_%d" % (losses + 1), "Again", [["", retry[0]], [PELL, retry[1]]])
	if losses > 0:
		var turn := losses - RETRIES.size() - 1
		var said := LATER_RETRIES.duplicate()
		if world == "ossara":
			said[2] = OSSARA_NOTE
			said.append(OSSARA_RETRY)
		return _page("retry_%d" % (turn % RETRIES.size() + 2), "Again", [[PELL, said[turn % said.size()]]])
	var lines: Array = OPENINGS[world]["lines"].duplicate()
	var before: Dictionary = record["won"].get(BEFORE.get(world, ""), {})
	if before.get("name", "") != "":
		lines.append([PELL, VETERANS[world]["name"] % before["name"]])
	elif before.get("mech", false):
		lines.append([PELL, VETERANS[world]["mech"]])
	if HERDS.has(starter):
		lines.append([PELL, HERDS[starter][world]])
	return _page("open_%s" % world, OPENINGS[world]["title"], lines, "Set out")


# Mother's message on reaching the continent a run is at.
static func arrival(run: Campaign) -> Dictionary:
	var text: String = ARRIVALS[run.world_id][run.continent]
	if run.world_id == "gondra" and run.continent == 4 and not run.roster.any(func(dino: Dictionary) -> bool: return dino.has("name")):
		text = NAMELESS
	elif run.world_id == "velucia" and run.continent == 5 and not run.roster.any(is_mech):
		text = UNCHANGED
	return _page("mother_%s" % run.world_id, run.land()["name"], [[_signed(run), text]])


# Before the boss of the continent a run is at.
static func boss(run: Campaign) -> Dictionary:
	var about: Array = BOSSES[run.world_id][run.continent]
	var lines := [["", about[0]], [PELL, about[1]]]
	if run.continent == run.world.size() - 1:
		lines.append([MOTHER, LAST_BOSS[run.world_id]])
	return _page("boss_%s_%d" % [run.world_id, run.continent + 1], run.land()["boss"][1], lines, "To battle")


# What is left behind the boss of a continent.
static func aftermath(run: Campaign, continent: int) -> String:
	return BOSSES[run.world_id][continent][2]


# How a run ends, won or lost.
static func ending(run: Campaign) -> Dictionary:
	if run.lost:
		# Her screen would give away who she is.
		var hidden := _signed(run) == UNKNOWN
		return _page("mother_ossara" if hidden else "lost", "The herd is gone", [[_signed(run), LOST_UNKNOWN if hidden else "I have them, Commander. They're warm. You can rest now."]])
	var lines := [["", aftermath(run, run.continent)]]
	if FAREWELLS.has(run.world_id):
		lines.append([MOTHER, FAREWELLS[run.world_id]])
		return _page("won_%s" % run.world_id, run.land()["boss"][1], lines)
	var out := _page("mother_velucia", "The last order", lines)
	# What is on offer depends on how much of the herd is still flesh.
	var mechs := run.roster.filter(is_mech).size()
	out["choices"] = ["stop", "move_over" if mechs * 2 >= run.roster.size() else "let_go"].map(func(id: String) -> Array:
		return ["\"%s\"" % ENDINGS[id][0], _page("end_%s" % id, ENDINGS[id][0], [[MOTHER, ENDINGS[id][1]], ["", ENDINGS[id][2]]], "The end")])
	return out


static func is_mech(dino: Dictionary) -> bool:
	return Figure.stage(dino["gear"]) >= Figure.STAGES[-1][0]


static func _signed(run: Campaign) -> String:
	return UNKNOWN if run.world_id == "ossara" and run.continent < UNMASKED else MOTHER


static func _page(picture: String, title: String, lines: Array, button := "Continue") -> Dictionary:
	return {"picture": picture, "title": title, "lines": lines, "button": button}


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
