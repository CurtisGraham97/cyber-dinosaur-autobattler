class_name Mystery
extends RefCounted
# What can be waiting at a mystery stop, besides a fight or a shop: a scene with a few
# choices. Campaign deals them out, checks the choices and carries out the effects.

# "star" is the dino in the picture. A choice can have a "cost" in gold and a "chance" of
# going well; without one it always does. "good" and "bad" are what then happens:
#   {"gold": n, "wound": how many dinos, "heal": true, "dino": the most it can be worth,
#    "gear": how many attachments, "strip": true, "lose": true, "tech": true, "condition": id}
# with what to say in "good_text" and "bad_text". Every scene needs one choice that is
# always open; test_campaign checks.
const EVENTS := {
	"wreck": {
		"name": "Downed Transport", "star": "raptor",
		"text": "A cargo flyer has come down across the track. The hold is still locked, and something is moving inside.",
		"options": [
			{"text": "Force the hold", "chance": 0.65, "good": {"gear": 2}, "good_text": "The noise was a loose winch. The crates are full.",
					"bad": {"wound": 2}, "bad_text": "The noise was not a winch."},
			{"text": "Strip the hull for scrap", "good": {"gold": 40}, "good_text": "Honest work, and nobody gets bitten."},
		],
	},
	"clinic": {
		"name": "The Gene Clinic", "star": "dilo",
		"text": "A travelling lab has set up in the ruins. The surgeon wants a test subject, and pays well for one.",
		"options": [
			{"text": "Hand over a dino", "good": {"lose": true, "tech": true}, "good_text": "The surgeon keeps the dino. You keep the research."},
			{"text": "Buy stimulants", "cost": 30, "good": {"condition": "adrenaline"}, "good_text": "Everyone's pupils are enormous."},
			{"text": "Walk on", "good": {}, "good_text": "The surgeon waves you off with a dripping glove."},
		],
	},
	"stray": {
		"name": "The Stray", "star": "compy",
		"text": "A lone dino with an old army collar has followed you for two days. It looks hungry.",
		"options": [
			{"text": "Feed it", "cost": 20, "good": {"dino": 40}, "good_text": "It eats everything, then falls in line."},
			{"text": "Sell it to a passing rancher", "good": {"gold": 30}, "good_text": "It looks back at you the whole way down the road."},
		],
	},
	"storm": {
		"name": "Ion Storm", "star": "ptera",
		"text": "The sky turns violet and every screen fills with static. There is a shelter here, but its owner wants paying.",
		"options": [
			{"text": "Pay for shelter", "cost": 30, "good": {}, "good_text": "You sit it out and play cards by torchlight."},
			{"text": "Push on through", "chance": 0.5, "good": {"condition": "tailwind"}, "good_text": "The storm is behind you now, and it is pushing.",
					"bad": {"condition": "jammed"}, "bad_text": "Lightning finds the antennas, one after another."},
		],
	},
	"tar": {
		"name": "The Tar Fields", "star": "brachio",
		"text": "Black pools stretch to the horizon. Old war machines stick out of them, along with the bones of whoever came to fetch them.",
		"options": [
			{"text": "Cross, and salvage on the way", "chance": 0.55, "good": {"gold": 70}, "good_text": "The crust holds, and the wrecks are rich.",
					"bad": {"wound": 2}, "bad_text": "The crust does not hold."},
			{"text": "March the long way round", "good": {"condition": "weary"}, "good_text": "It takes four days. Everyone's feet hurt."},
		],
	},
	"oracle": {
		"name": "The Oracle", "star": "stego",
		"text": "A targeting computer from the old war still hums in its bunker. It offers to link with your army. It says please.",
		"options": [
			{"text": "Accept the link", "chance": 0.6, "good": {"condition": "focus"}, "good_text": "For a moment, everyone sees through everyone's eyes.",
					"bad": {"condition": "jammed"}, "bad_text": "It has been alone too long. It will not stop talking."},
			{"text": "Pull out its chips", "good": {"gold": 30}, "good_text": "It says thank you, which is worse."},
		],
	},
	"springs": {
		"name": "Hot Springs", "star": "trike",
		"text": "Steam rises between the rocks. The water is warm and clean, and there is a market for it in the next town.",
		"options": [
			{"text": "Let everyone soak", "good": {"heal": true}, "good_text": "Nobody wants to get out."},
			{"text": "Bottle it and sell it", "good": {"gold": 40}, "good_text": "The label says it cures everything."},
		],
	},
	"toll": {
		"name": "The Scrap Gang", "star": "pachy",
		"text": "A barricade of welded plates blocks the pass. The gang behind it calls this a toll road.",
		"options": [
			{"text": "Pay the toll", "cost": 40, "good": {}, "good_text": "They even wave."},
			{"text": "Give them some gear", "good": {"strip": true}, "good_text": "They take it apart before you are out of sight."},
			{"text": "Charge the barricade", "chance": 0.5, "good": {"gold": 60}, "good_text": "It was mostly paint. So was the gang.",
					"bad": {"wound": 2}, "bad_text": "It was not mostly paint."},
		],
	},
	"races": {
		"name": "Raptor Races", "star": "raptor",
		"text": "A dirt track, a roaring crowd and a man with a very thick roll of notes. The next race is about to start.",
		"options": [
			{"text": "Bet on the favourite", "cost": 30, "chance": 0.65, "good": {"gold": 60}, "good_text": "Never in doubt.",
					"bad": {}, "bad_text": "The favourite stops to eat a flag."},
			{"text": "Bet on the outsider", "cost": 30, "chance": 0.3, "good": {"gold": 130}, "good_text": "The crowd goes silent. You do not.",
					"bad": {}, "bad_text": "It is still running when you leave."},
			{"text": "Keep your gold", "good": {}, "good_text": "You watch one race. It is a good one."},
		],
	},
	"spores": {
		"name": "Spore Valley", "star": "spino",
		"text": "Glowing dust hangs over the valley floor. The locals wear masks. Their dinos do not, and look either magnificent or dead.",
		"options": [
			{"text": "Buy masks", "cost": 20, "good": {}, "good_text": "They itch, but they work."},
			{"text": "Breathe it in", "chance": 0.5, "good": {"condition": "adrenaline"}, "good_text": "Magnificent.",
					"bad": {"condition": "sickness"}, "bad_text": "Not magnificent."},
		],
	},
	"deserters": {
		"name": "Deserters", "star": "ankylo",
		"text": "Soldiers from the other side step out with their hands up. They want to join you. They keep looking at your strongbox.",
		"options": [
			{"text": "Take them in", "chance": 0.7, "good": {"dino": 50}, "good_text": "They meant it.",
					"bad": {"gold": -50}, "bad_text": "In the morning they are gone, and so is the strongbox."},
			{"text": "Send them away", "good": {}, "good_text": "They shrug and walk into the trees."},
		],
	},
	"bunker": {
		"name": "The Sealed Bunker", "star": "trex",
		"text": "A blast door, untouched since the war. The warning on it has worn away, except for the word DO.",
		"options": [
			{"text": "Blow it open", "chance": 0.45, "good": {"tech": true}, "good_text": "Do come in, apparently.",
					"bad": {"wound": 3}, "bad_text": "Do not, it said."},
			{"text": "Cut through slowly", "cost": 30, "good": {"gear": 1}, "good_text": "It takes all night, but nothing explodes."},
			{"text": "Leave it shut", "good": {}, "good_text": "Some doors are shut for a reason."},
		],
	},
}


# What a choice can lead to, in words.
static func describe(option: Dictionary) -> String:
	if not option.has("chance"):
		return _list(option["good"])
	var percent := roundi(option["chance"] * 100.0)
	return "%d%%: %s\n%d%%: %s" % [percent, _list(option["good"]), 100 - percent, _list(option["bad"])]


static func _list(effects: Dictionary) -> String:
	var parts := []
	for key in effects:
		var n: Variant = effects[key]
		match key:
			"gold":
				parts.append("Gain %d gold." % n if n > 0 else "Lose up to %d gold." % -n)
			"wound":
				parts.append("%d dino%s wounded." % [n, " is" if n == 1 else "s are"])
			"heal":
				parts.append("Every dino is healed.")
			"dino":
				parts.append("A dino worth up to %d gold joins you." % n)
			"gear":
				parts.append("%d free attachment%s, fitted at random." % [n, "" if n == 1 else "s"])
			"strip":
				parts.append("One attachment drops a tier.")
			"lose":
				parts.append("Your cheapest dino is gone for good.")
			"tech":
				parts.append("A random army upgrade.")
			"condition":
				parts.append("%s, until the next boss falls." % Tech.CONDITIONS[n]["info"].trim_suffix("."))
	return " ".join(parts) if not parts.is_empty() else "Nothing happens."