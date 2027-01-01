class_name Mystery
extends RefCounted
# What can be waiting at a mystery stop, besides a fight or a shop: a scene with a few
# choices. Campaign deals them out, checks the choices and carries out the effects.

# Each has a picture, assets/story/mystery_<id>.webp. A choice can have a "cost" in gold and a "chance" of
# going well; without one it always does. "good" and "bad" are what then happens:
#   {"gold": n, "wound": how many dinos, "heal": true, "dino": the most it can be worth,
#    "gear": how many attachments, "strip": true, "lose": true, "tech": true, "condition": id}
# with what to say in "good_text" and "bad_text". Every scene needs one choice that is
# always open; test_campaign checks.
# A scene can turn up in any world.
const EVENTS := {
	"wreck": {
		"name": "Downed Transport",
		"text": "One of the collectors' flyers has come down across the track. Its hold is lined with straw. Something is moving inside.",
		"options": [
			{"text": "Force the hold", "chance": 0.65, "good": {"gear": 2}, "good_text": "No eggs, only a loose winch and the guns meant for whoever hatched.",
					"bad": {"wound": 2}, "bad_text": "It was teeth. Nobody had told the guard that the flight was over."},
			{"text": "Strip the hull for scrap", "good": {"gold": 40}, "good_text": "You keep the straw, for the nests."},
		],
	},
	"clinic": {
		"name": "The Gene Clinic",
		"text": "A surgeon has set up in the ruins with tools from the old war, trying to learn how the great beasts were made.",
		"options": [
			{"text": "Hand over a dino", "good": {"lose": true, "tech": true}, "good_text": "The surgeon keeps the dino. You keep the research."},
			{"text": "Buy stimulants", "cost": 30, "good": {"condition": "adrenaline"}, "good_text": "Everyone's pupils are enormous. The label says it was made for soldiers."},
			{"text": "Walk on", "good": {}, "good_text": "\"They'd never be hurt again,\" the surgeon calls after you. It sounds kind. That's the worst part."},
		],
	},
	"stray": {
		"name": "The Stray",
		"text": "A lone dino in an old army collar has followed you for two days. The number on it is too worn to read.",
		"options": [
			{"text": "Feed it", "cost": 20, "good": {"dino": 40}, "good_text": "It eats the crusts first, then everything else, then falls in line."},
			{"text": "Sell it to a passing rancher", "good": {"gold": 30}, "good_text": "It looks back at you the whole way down the road."},
		],
	},
	"storm": {
		"name": "Ion Storm",
		"text": "The sky turns violet and the old relay towers start to howl. A rancher has a cellar, and a price.",
		"options": [
			{"text": "Pay for shelter", "cost": 30, "good": {}, "good_text": "You play cards by torchlight. There are empty nests along the wall. Nobody mentions them."},
			{"text": "Push on through", "chance": 0.5, "good": {"condition": "tailwind"}, "good_text": "The storm is behind you now, and it is pushing.",
					"bad": {"condition": "jammed"}, "bad_text": "Lightning finds the towers, one after another. Your sensors hear every one of them scream."},
		],
	},
	"tar": {
		"name": "The Tar Fields",
		"text": "An army was ordered across here once, and nobody ordered it to stop. Armoured skeletons stand in the tar, still in formation.",
		"options": [
			{"text": "Cross, and salvage on the way", "chance": 0.55, "good": {"gold": 70}, "good_text": "The crust holds. You take the guns.",
					"bad": {"wound": 2}, "bad_text": "The crust does not hold. For a moment, you are in formation too."},
			{"text": "March the long way round", "good": {"condition": "weary"}, "good_text": "It takes four days. Everyone's feet hurt, but everyone still has them."},
		],
	},
	"oracle": {
		"name": "The Oracle",
		"text": "A computer from the old war still hums in its bunker. It asks how many of your young are safe, then offers to link with your herd. It says please.",
		"options": [
			{"text": "Accept the link", "chance": 0.6, "good": {"condition": "focus"}, "good_text": "For a moment, everyone sees through everyone's eyes.",
					"bad": {"condition": "jammed"}, "bad_text": "It has been alone too long. It counts your herd, over and over, and will not stop."},
			{"text": "Pull out its chips", "good": {"gold": 30}, "good_text": "It asks who will watch the little ones now. Then it says thank you, which is worse."},
		],
	},
	"springs": {
		"name": "Hot Springs",
		"text": "Steam rises between the rocks. Wild herds nested here once, and the hollows are still warm.",
		"options": [
			{"text": "Let everyone soak", "good": {"heal": true}, "good_text": "Nobody wants to get out. One of them has curled up in a hollow, around nothing."},
			{"text": "Bottle it and sell it", "good": {"gold": 40}, "good_text": "The label says it cures everything."},
		],
	},
	"toll": {
		"name": "The Scrap Gang",
		"text": "A barricade of armour blocks the pass, cut from war beasts that died at their posts. The gang behind it calls this a toll road.",
		"options": [
			{"text": "Pay the toll", "cost": 40, "good": {}, "good_text": "They even wave."},
			{"text": "Give them some gear", "good": {"strip": true}, "good_text": "They take it apart before you are out of sight. The dino that wore it walks a little lighter."},
			{"text": "Charge the barricade", "chance": 0.5, "good": {"gold": 60}, "good_text": "It was mostly paint. So was the gang.",
					"bad": {"wound": 2}, "bad_text": "It was not mostly paint."},
		],
	},
	"races": {
		"name": "Raptor Races",
		"text": "A dirt track, a roaring crowd and a painted sign: FLESH ONLY. No metal, no wires, just legs.",
		"options": [
			{"text": "Bet on the favourite", "cost": 30, "chance": 0.65, "good": {"gold": 60}, "good_text": "Never in doubt.",
					"bad": {}, "bad_text": "The favourite stops to eat a flag."},
			{"text": "Bet on the outsider", "cost": 30, "chance": 0.3, "good": {"gold": 130}, "good_text": "The crowd goes silent. You do not.",
					"bad": {}, "bad_text": "It is still running when you leave."},
			{"text": "Keep your gold", "good": {}, "good_text": "You watch one race. They run because they like it. You had almost forgotten they do."},
		],
	},
	"spores": {
		"name": "Spore Valley",
		"text": "Glowing dust hangs over the valley. It clogs machines, so the collectors never come here, and the locals still have their eggs. Their dinos look either magnificent or dead.",
		"options": [
			{"text": "Buy masks", "cost": 20, "good": {}, "good_text": "They itch, but they work. A child shows you a nest, and makes you promise not to tell."},
			{"text": "Breathe it in", "chance": 0.5, "good": {"condition": "adrenaline"}, "good_text": "Magnificent.",
					"bad": {"condition": "sickness"}, "bad_text": "Not magnificent."},
		],
	},
	"deserters": {
		"name": "The Last Garrison",
		"text": "Their grandparents were told to hold this post, and nobody ever told them to stop. Now they step out with their hands up, asking to join you. They keep looking at your strongbox.",
		"options": [
			{"text": "Take them in", "chance": 0.7, "good": {"dino": 50}, "good_text": "They meant it. They bring the post's last dino, and leave the door open behind them.",
					"bad": {"gold": -50}, "bad_text": "In the morning they are gone, and so is the strongbox."},
			{"text": "Send them away", "good": {}, "good_text": "They wait to be told where to go. Then, one at a time, they work it out."},
		],
	},
	"bunker": {
		"name": "The Sealed Bunker",
		"text": "A blast door, untouched since the war. Somebody has painted an egg on it. The warning below has worn away, except for the word DO.",
		"options": [
			{"text": "Blow it open", "chance": 0.45, "good": {"tech": true}, "good_text": "Do come in, apparently. Inside are plans for keeping dinos safe. They all start with armour.",
					"bad": {"wound": 3}, "bad_text": "Do not, it said. The thing inside was still guarding an empty nest."},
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