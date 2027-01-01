# The campaign

A run crosses one of three made-up continents, alone or with a friend. Each continent has seven provinces, and each province is a floor: seven rows of stops to pick a path through, then a sub-boss. Beating the last boss wins the run.

The code keeps its older names: what players see as a continent is a `world` there, and a province is a `continent`.

| File in `scripts/run/` | Job |
|---|---|
| `campaign.gd` | The run: map generation, gold, army, shops, enemy strength, saving. **Most balance numbers are constants at the top** |
| `world_atlas.gd` | The continents: provinces, their layout, order and bosses |
| `objective.gd` | The five objectives and the boss fight: text, turn limits, rewards |
| `mission.gd` | Rules of a battle with an objective. Extends `Match` |
| `skirmish.gd` | Rules of an online battle: deathmatch, uplink, capture the egg and sabotage, for 2 to 6 players. Extends `Match`. `skirmish_view.gd` shows its objectives |
| `tech.gd` | Army-wide upgrades and their numbers, and conditions that last until the next boss falls |
| `mystery.gd` | The scenes at mystery stops: text, choices, odds and effects |
| `campaign_screen.gd`, `world_map.gd`, `map_icons.gd`, `portraits.gd` | Screens between battles |
| `mission_view.gd` | Objectives on the board |

`battle.gd` runs every kind of battle. `mission` and `run` are null in an online battle.

## Rules worth knowing

- Every path across a province has seven stops. Two rows are a ranch beside a tech shop, open to every path: one after two or three stops, one just before the boss. The other five stops are fights or mysteries.
- One in five of those is a mystery, at most one in a row and never in the first. It turns out to be a scene with choices (60%), a fight that pays 20 gold extra (30%) or a shop (10%). The chances are constants in `campaign.gd`.
- A scene shows the odds of each choice. What comes of it is settled by the run's seed, so reloading doesn't change it. In co-op each player chooses for their own army.
- A dino that falls comes back wounded (half flesh). If it falls again while wounded it is gone. Ranches heal for 10 gold; beating a boss heals everyone.
- Winning an egg rescue also gives each player a random dino, or its price in gold if their army is full. It costs at most 30 gold on the first province, 40 on the second and 50 on the third (`HATCH_MOST` in `campaign.gd`), and can be any kind after that.
- Losing a fight costs one of three lives and pays 30 gold. You move on, except from a boss, which has to be beaten.
- Killing every enemy wins any fight. All of them are there from the start, except when defending, where more land in waves and have to be killed too.
- Defending puts you around a command post in the middle of the map. The enemy lands four or five steps outside your camp, on one side or two, and more come on turns 2 to 5, each time from another side. A red marker shows where and when the next group lands. The numbers are constants in `mission.gd`.
- A rocket that hits does half its damage to enemies next to the target too (`splash` in `gear.gd`).
- A bomb goes with any other attachments. Once a battle it hits every enemy next to its dino, without a roll. Flyers drop it and fly on. Anything else goes up with it, for twice the damage, and counts as fallen. Bombs and splash never hurt your own side.
- Every kind of dino has an ability of its own, and a Primal Implant that improves it, always in stock at tech shops. `scripts/ability.gd` lists them all with their numbers; the rules are in `match.gd`. In a dino's gear the implant is `implant`, with a single tier.
- Three groups beat each other in a circle, in melee only: packs (raptor, compy) beat titans (T-rex, spino, brachio), titans beat plated dinos (stego, ankylo, trike), and those beat packs. Pteras and dilos are skirmishers, a class with no matchups, and pachies have no class. Pack tactics count every other pack dino next to the target: +10% to hit for a raptor, +5% for a compy. The groups are `GROUPS` in `catalog.gd` and the numbers `SWARM`, `CRUSH` and `SPIKED_HIDE` in `match.gd`. Small changes to them swing battles a lot.
- Army upgrades (`TYPES` in `tech.gd`) can be for one group, or for dinos that can shoot. Those with rules in battle are the dino's `perks`: `match.gd` looks for them by id, and their numbers are `NUMBERS` in `tech.gd`. Only the players' dinos have any. The first upgrade a boss offers is made for a group in the army, if there is one left.
- To add an upgrade, list it in `tech.gd` and give it a model in `assets/models/gear/source/build_gear.py`. `tests/test_upgrades.gd` tries them all.
- Standing at least 2 m above a target (`HIGH_GROUND`) gives +5% to hit, in melee too, and every full 5 m another 5% (`HEIGHT_BONUS`, both in `match.gd`). Every full 5 m also carries shots a hex further.
- Players can name their dinos. A name is `name` in the dino's roster entry; without one it goes by its kind. `Fighter.clean_name` says what a name can be, `Fighter.name_of` what to call a dino, and `Campaign.rename` names one. In co-op it is the action `rename`, at the map or a stop, for a player's own dinos only. Army entries for online battles can have a name too, which the host cleans.
- With a Hatchery, an egg gives a choice of two dinos, which has to be made before going on. With the Black Market, tech shops have one more attachment, at tier II for 40 gold.
- Sides take turns to activate a dino. A side with none left waits while the other finishes; nobody starts again until every dino on every side has been activated. Then a new turn starts and the next side goes first. It is the same in the campaign and in online battles (`_go_on` in `match.gd`).
- A boss acts every time its side has a go, before the escort whose go it is, and goes on when its escorts are done. A stun costs it one of those goes. Each of its blows does only part of its damage to make up for that (`BOSS_BLOW` in `campaign.gd`).
- The run saves after every step on the map. Quitting during a fight restarts that fight.

## The battle map

`terrain.gd` generates it from a seed; its shape and lanes are constants at the top.

- Every map has its own outline, up to 27 hexes long and 27 rows across: broad, pinched, tapered or with bays bitten out of the edges. The top and bottom lanes never get narrower than 4 rows. The right half mirrors the left, so neither side has better ground. That is for the campaign; a skirmish for two uses the same rules on a map of 25 by 25 (`DUEL`), and bigger skirmishes have their own sizes (`RINGS`).
- Three lanes join the two sides. Between them are two walls, each made of cliffs, forest or water, with one or two gaps to cross at. Every map has both a forest and a water stretch and two of cliffs.
- Only small dinos and flyers can go through forest, and water slows everything but aquatic dinos and flyers, so some walls are shortcuts for the right dino.
- A step of more than 4 m (`MAX_CLIMB`) can't be walked, up or down. Flyers cross cliffs but can't stop on them. 
- A cliff on the straight line between two dinos blocks shots, both ways and for flyers too. Forest and hills don't.
- Every lane is checked to be open to the biggest dinos without getting wet. A map that isn't is thrown away and another is made.

W, A, S and D move the view and the scroll wheel zooms towards the mouse. If a dino acts out of view, the view goes to it.

## Biomes

Each province's `biome` in `world_atlas.gd` chooses how its battlefields look. It changes nothing else: every biome has the same five kinds of ground, with the same rules. Provinces without one use the meadow. Online battles get one at random for every map. Every continent has them in the same order: meadow, desert, frozen, jungle, volcano, mushroom, scrap.

| Biome | Ossara | Gondra | Velucia | Trees are |
|---|---|---|---|---|
| 1. Meadow | Karsk | Lowmarch | Saltfangs | conifers |
| 2. Desert | Sunmere | Ironsteppe | The Drift | cacti |
| 3. Frozen | Thornreach | Palewater | Gull Reach | snowy conifers |
| 4. Jungle | Veldrane | Highspire | Stormcrags | broadleaf trees |
| 5. Volcano | Ashkar | Cindral | Emberlings | charred trees |
| 6. Mushroom | Mirefall | Duskwold | Coral Veil | giant mushrooms |
| 7. Scrap (machine graveyard) | The Maw | The Cradle | Deepheart | pylons and antennas |

Coolant counts as water, and pylons as trees; the label under the mouse says so. The volcano has lava where others have water (`"lava"` in `scripts/biome.gd`, `LAVA` in `terrain.gd`): only flyers can cross it or stop over it, and it gives nothing that water does. A map there is made again if lava closes off a lane or any other ground. An egg dropped over lava lands beside it.

To add a biome, add its five tiles to `assets/models/terrain/source/build_biomes.py`, build them, and list it in `scripts/biome.gd`:

```
blender -b --factory-startup --python assets/models/terrain/source/build_biomes.py -- desert
```

## Changing a continent

Edit its entry in `world_atlas.gd`, then rebuild its coastline:

```
godot --headless --path . --script tools/build_worlds.gd -- ossara
```

Each province is a plate. Where two meet, both coasts follow the same torn line, so they fit together as if they had drifted apart. `LANDS` in the tool gives each province its peninsulas (`arms`), `gulfs` and island chains (`arcs`), in map units, and `STYLES` says how ragged the coasts and how wide the straits are. Provinces with the same `mass` share a border instead of a strait.

There is always land around the stops and every path between them. The tool prints `AT SEA` if two provinces are too close together for that. The same settings always give the same continent.

Up close, a province is turned so that its route runs across the screen, whatever its `heading`.

Rebuilding moves the stops, so runs already saved in that continent will look different.

## Story

`scripts/run/story.gd` has the words and `scripts/ui/story_screen.gd` shows them over whatever is open, each with a picture from `assets/story`. `docs/story.md` has the outline.

Three moments are told on each continent: when a run starts, after one chosen boss (`"after"` in `MOMENTS`, never the last), and when it is won. Nothing is told on reaching a province, before a boss or on losing, and every run opens the same way. How often each continent has been lost, and which are won, is still kept in `user://story.save`, ready for opening the continents in order.

## Co-op

- Each player has their own army (up to 8 dinos), gold and shop stock. The route, lives and army-wide upgrades are shared.
- Both have to agree on each stop and on a boss's upgrade, and both have to finish at a shop before you leave it.
- In battle both armies are on the same side. The players take turns to activate a dino when it is your side's go, until one of them has none left. Either can drive the convoy, which counts as their go.
- Enemies are 1.8 times as strong, and bosses have 1.7 times the health. Both players get the full reward.
- The host's PC runs the game (`scripts/net/coop_game.gd`) and keeps the save, separate from the solo one. The guest only sends requests, and everything it receives is checked before use.
- If the guest's connection drops, battles pause until they are back.

Both players need the same version of the game. `Wire.VERSION` goes up when the rules or messages change, so older copies can't join.

## Checks

```
godot --headless --path . --script tests/test_map.gd
godot --headless --path . --script tests/test_bombs.gd
godot --headless --path . --script tests/test_abilities.gd
godot --headless --path . --script tests/test_team_paint.gd
godot --headless --path . --script tests/test_fight_ui.gd
godot --headless --path . --script tests/test_campaign.gd
godot --headless --path . --script tests/test_screens.gd
godot --headless --path . --script tests/test_story.gd
godot --headless --path . --script tests/test_coop.gd -- --relay=ws://127.0.0.1:9471
godot --headless --path . --script tests/simulate_runs.gd -- strike 1 3
godot --headless --path . --script tests/simulate_runs.gd -- strike+herd 1 3
```

Always run tests muted. `--headless` already is; to run one in a window, for screenshots, swap it for `--audio-driver Dummy`.

Don't run `test_campaign.gd` and `test_screens.gd` at the same time: they share a save file. `test_coop.gd` plays both sides of a co-op run on one PC with a stand-in for the relay. `test_party.gd` does the same for battles between two to six players. The simulations play whole runs with a simple bot, for judging difficulty.
