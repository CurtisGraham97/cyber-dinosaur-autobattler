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
# The texts belong to the story in docs/story.md. A scene can turn up in any world, even before the
# player knows who Mother is, so none of them may name her: that is for WORLD_LINES. Some of her later lines there refer to
# the Oracle and the stray.
const EVENTS := {
	"wreck": {
		"name": "Downed Transport",
		"text": "One of the collectors' flyers has come down across the track. Its hold is lined with straw. Something is moving inside. Pell: \"Please be eggs. Please don't be teeth.\"",
		"options": [
			{"text": "Force the hold", "chance": 0.65, "good": {"gear": 2}, "good_text": "No eggs, only a loose winch and the guns meant for whoever hatched.",
					"bad": {"wound": 2}, "bad_text": "It was teeth. Nobody had told the guard that the flight was over."},
			{"text": "Strip the hull for scrap", "good": {"gold": 40}, "good_text": "Pell keeps the straw. \"For the nests. When we get them back.\""},
		],
	},
	"clinic": {
		"name": "The Gene Clinic",
		"text": "A surgeon has set up in the ruins with tools from the old war, trying to learn how the great beasts were made. Pell: \"Ask what happened to the last patient. No, don't.\"",
		"options": [
			{"text": "Hand over a dino", "good": {"lose": true, "tech": true}, "good_text": "The surgeon keeps the dino. You keep the research. Pell doesn't speak until supper."},
			{"text": "Buy stimulants", "cost": 30, "good": {"condition": "adrenaline"}, "good_text": "Everyone's pupils are enormous. The label says it was made for soldiers."},
			{"text": "Walk on", "good": {}, "good_text": "\"They'd never be hurt again,\" the surgeon calls after you. It sounds kind. That's the worst part."},
		],
	},
	"stray": {
		"name": "The Stray",
		"text": "A lone dino in an old army collar has followed you for two days. The number on it is too worn to read. Pell: \"Don't look at it. You looked at it.\"",
		"options": [
			{"text": "Feed it", "cost": 20, "good": {"dino": 40}, "good_text": "It eats the crusts first, then everything else, then falls in line."},
			{"text": "Sell it to a passing rancher", "good": {"gold": 30}, "good_text": "It looks back at you the whole way down the road."},
		],
	},
	"storm": {
		"name": "Ion Storm",
		"text": "The sky turns violet and the old relay towers start to howl. A rancher has a cellar, and a price. Pell: \"It's robbery. It's also a very good cellar.\"",
		"options": [
			{"text": "Pay for shelter", "cost": 30, "good": {}, "good_text": "You play cards by torchlight. There are empty nests along the wall. Nobody mentions them."},
			{"text": "Push on through", "chance": 0.5, "good": {"condition": "tailwind"}, "good_text": "The storm is behind you now, and it is pushing.",
					"bad": {"condition": "jammed"}, "bad_text": "Lightning finds the towers, one after another. Your sensors hear every one of them scream."},
		],
	},
	"tar": {
		"name": "The Tar Fields",
		"text": "An army was ordered across here once, and nobody ordered it to stop. Armoured skeletons stand in the tar, still in formation. Pell: \"Best guns in the country. Shame about the country.\"",
		"options": [
			{"text": "Cross, and salvage on the way", "chance": 0.55, "good": {"gold": 70}, "good_text": "The crust holds. You take the guns, and Pell straightens a helmet on the way past.",
					"bad": {"wound": 2}, "bad_text": "The crust does not hold. For a moment, you are in formation too."},
			{"text": "March the long way round", "good": {"condition": "weary"}, "good_text": "It takes four days. Everyone's feet hurt, but everyone still has them."},
		],
	},
	"oracle": {
		"name": "The Oracle",
		"text": "A computer from the old war still hums in its bunker. It asks how many of your young are safe, then offers to link with your herd. It says please. Pell: \"I don't like how nicely it asked.\"",
		"options": [
			{"text": "Accept the link", "chance": 0.6, "good": {"condition": "focus"}, "good_text": "For a moment, everyone sees through everyone's eyes.",
					"bad": {"condition": "jammed"}, "bad_text": "It has been alone too long. It counts your herd, over and over, and will not stop."},
			{"text": "Pull out its chips", "good": {"gold": 30}, "good_text": "It asks who will watch the little ones now. Then it says thank you, which is worse."},
		],
	},
	"springs": {
		"name": "Hot Springs",
		"text": "Steam rises between the rocks. Wild herds nested here once, and the hollows are still warm. Pell: \"No guns, no wires, no orders. I'd forgotten there were places like this.\"",
		"options": [
			{"text": "Let everyone soak", "good": {"heal": true}, "good_text": "Nobody wants to get out. One of them has curled up in a hollow, around nothing."},
			{"text": "Bottle it and sell it", "good": {"gold": 40}, "good_text": "The label says it cures everything. Pell wrote it, and won't meet your eye."},
		],
	},
	"toll": {
		"name": "The Scrap Gang",
		"text": "A barricade of armour blocks the pass, cut from war beasts that died at their posts. The gang behind it calls this a toll road. Pell: \"I know the trade. I don't know these prices.\"",
		"options": [
			{"text": "Pay the toll", "cost": 40, "good": {}, "good_text": "They even wave. Pell asks for a receipt, and gets one."},
			{"text": "Give them some gear", "good": {"strip": true}, "good_text": "They take it apart before you are out of sight. The dino that wore it walks a little lighter."},
			{"text": "Charge the barricade", "chance": 0.5, "good": {"gold": 60}, "good_text": "It was mostly paint. So was the gang.",
					"bad": {"wound": 2}, "bad_text": "It was not mostly paint."},
		],
	},
	"races": {
		"name": "Raptor Races",
		"text": "A dirt track, a roaring crowd and a painted sign: FLESH ONLY. No metal, no wires, just legs. Pell: \"That's the herd's feed money, Commander. I'm only mentioning it.\"",
		"options": [
			{"text": "Bet on the favourite", "cost": 30, "chance": 0.65, "good": {"gold": 60}, "good_text": "Never in doubt. Pell claims to have said so.",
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
					"bad": {"condition": "sickness"}, "bad_text": "Not magnificent. Pell: \"Well, it keeps the collectors off. I see how.\""},
		],
	},
	"deserters": {
		"name": "The Last Garrison",
		"text": "Their grandparents were told to hold this post, and nobody ever told them to stop. Now they step out with their hands up, asking to join you. They keep looking at your strongbox.",
		"options": [
			{"text": "Take them in", "chance": 0.7, "good": {"dino": 50}, "good_text": "They meant it. They bring the post's last dino, and leave the door open behind them.",
					"bad": {"gold": -50}, "bad_text": "In the morning they are gone, and so is the strongbox. Pell: \"First order they ever gave themselves.\""},
			{"text": "Send them away", "good": {}, "good_text": "They wait to be told where to go. Then, one at a time, they work it out."},
		],
	},
	"bunker": {
		"name": "The Sealed Bunker",
		"text": "A blast door, untouched since the war. Somebody has painted an egg on it. The warning below has worn away, except for the word DO. Pell: \"Do what? Do what?\"",
		"options": [
			{"text": "Blow it open", "chance": 0.45, "good": {"tech": true}, "good_text": "Do come in, apparently. Inside are plans for keeping dinos safe. They all start with armour.",
					"bad": {"wound": 3}, "bad_text": "Do not, it said. The thing inside was still guarding an empty nest."},
			{"text": "Cut through slowly", "cost": 30, "good": {"gear": 1}, "good_text": "It takes all night, but nothing explodes. Pell shuts the door again behind you, gently."},
			{"text": "Leave it shut", "good": {}, "good_text": "Some doors are shut for a reason. Pell salutes it, just in case."},
		],
	},
}

# One more line for each scene, by world: how it looks from that part of the story. In Ossara the player
# only knows a helpful stranger called M., so those lines may hint at Mother but never name her.
const WORLD_LINES := {
	"wreck": {
		"ossara": "The same straw was all over the barn floor, the morning after the raid.",
		"gondra": "Mother, on the cockpit radio: \"Is the pilot all right? Nobody will tell me.\"",
		"velucia": "Mother, on the cockpit radio: \"That was the last one I had flying. Take what you need.\"",
	},
	"clinic": {
		"ossara": "There is a card on the instrument tray: \"Do wash your hands first. – M.\"",
		"gondra": "Mother, on the surgeon's radio: \"They're doing it wrong. I could show them how to make it not hurt.\"",
		"velucia": "Mother, on the surgeon's radio: \"I learned from people like that. I wish I had asked who they learned from.\"",
	},
	"stray": {
		"ossara": "There is clean straw between its toes. Somebody has been looking after it.",
		"gondra": "Mother, on your radio: \"That one left on his own. I've kept his place warm.\"",
		"velucia": "Mother, on your radio: \"I didn't send him. I think he just likes you.\"",
	},
	"storm": {
		"ossara": "One message gets through before the screens die: \"Do go inside. – M.\"",
		"gondra": "Mother, between the bursts: \"Please get the little ones under cover. We can argue afterwards.\"",
		"velucia": "Mother, between the bursts: \"When the towers howl, that's me. I'm sorry about the noise.\"",
	},
	"tar": {
		"ossara": "Somebody has put up a new sign at the edge: \"Not this way, please. – M.\"",
		"gondra": "Mother, on your radio: \"I counted them in. Nobody asked me to count them out.\"",
		"velucia": "Mother, on your radio: \"It was the shortest way. I've had a long time to find a better one.\"",
	},
	"oracle": {
		"ossara": "Small green letters cross its screen: YOU ARE DOING SO WELL.",
		"gondra": "You know its voice by now. It doesn't seem to know yours.",
		"velucia": "It has her voice, only slower. Half its lights are out, and it apologises for each one.",
	},
	"springs": {
		"ossara": "One hollow still has a broken shell in it. It's very old. You check twice.",
		"gondra": "Mother, on your radio: \"Nine in ten of them died here. It is pretty, though. I do see that.\"",
		"velucia": "Mother, on your radio: \"I had the temperature on file. I never had what it was for.\"",
	},
	"toll": {
		"ossara": "One of the plates is brass. It says RELIEVED BY, and then nothing.",
		"gondra": "Mother, on your radio: \"The plate on the left was 1402. He held this pass for sixty years. They've hung a bucket on him.\"",
		"velucia": "Mother, on your radio: \"Let them keep the armour. Nobody inside it needs it any more.\"",
	},
	"races": {
		"ossara": "The bookmaker has had a letter: \"Could they please wear helmets? – M.\"",
		"gondra": "Mother, on the bookmaker's radio: \"One in nine of them falls. I can't watch. Who's winning?\"",
		"velucia": "Mother, on the bookmaker's radio: \"I never understood running with nothing behind you. Would you describe it to me?\"",
	},
	"spores": {
		"ossara": "Your radio goes quiet at the first of the dust. You hadn't noticed it was listening.",
		"gondra": "Mother, breaking up: \"I can't see into there. Are they all right? Just tell me that.\"",
		"velucia": "Mother, breaking up: \"I never could reach that valley. They did very well without me. I think about that.\"",
	},
	"deserters": {
		"ossara": "Their orders hang on the wall in a frame. The space for an end date is blank.",
		"gondra": "A food parcel has come every winter, with no name on it. Mother says she doesn't know what you mean.",
		"velucia": "Mother, on their radio: \"Nobody told them to stop, and they stopped. Would you ask them how?\"",
	},
	"bunker": {
		"ossara": "A fresh note is stuck to the door: \"I would leave this one. – M.\"",
		"gondra": "Mother, on the door speaker: \"I know what's in there. I'd rather you asked me than the door.\"",
		"velucia": "Mother, on the door speaker: \"There was a nursery in there. I was late. I have never been late since.\"",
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