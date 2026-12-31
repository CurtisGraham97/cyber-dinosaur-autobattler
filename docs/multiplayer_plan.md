# Multiplayer plan: one player hosts, one joins

Written 29 December 2026 for Godot 4.7.1, against `scripts/match.gd` as it stood that day.

> **What was built instead (29 December 2026).** The owner chose to connect over the internet with only a join code, which a direct connection can't do reliably. So the ENet, DTLS, certificate, LAN discovery, firewall and VPN parts below were **not** built. In their place:
>
> - Both players connect out to a small relay (`relay/`), so the host opens no port at all.
> - The join code is 120 random bits. It picks the meeting place and is the secret behind the encryption (AES-256 with HMAC-SHA256, new keys for every connection). See `scripts/net/secure_link.gd`.
> - The rules, validation, dice, timer, reconnect and army measures follow the plan, in `match.gd`, `wire.gd`, `host_game.gd` and `net_session.gd`. `lobby.gd` is the screen.
> - Not built: banning a player (host again for a new code instead), kicking after repeated illegal commands (they are ignored and rate limited), preset chat phrases, and logging.
> - Since 30 December 2026 battles are for 2 to 6 players, in teams or free for all. Each guest has an encrypted link of their own to the host; the relay only knows them by number. The host lets each of them in by name and starts the battle from the lobby. Someone who leaves hands their dinos to a team mate, or if they have none, takes them off the field. Co-op campaigns are still for two.
> - Still to do before sharing a build widely: an independent security review, and a test between two PCs on different connections.

## 1. Summary for the owner

**How it will work.** One player clicks **Host**. Their PC runs the real game and shows a join code. The other player clicks **Join**, picks the game from a list (or types the host's address), and enters the code. Both pick armies, then take turns. The joiner's PC only sends requests such as "move dino 3 here". The host's PC checks each one, rolls the dice and sends back what happened.

**Where it works.** Version 1 covers two PCs on the same home network. For a friend elsewhere, I recommend both players install a private-network app (a VPN such as Tailscale). The game then works almost as if you shared a network, and nothing on your router is opened. If the game is ever sold on Steam, use Steam's own connection service instead. I advise against opening a port on your router; section 6 explains why.

**How the host is protected.**

- Nothing the joiner sends is trusted. Each message must be small, well-formed and a legal move, or it is refused.
- The joiner can never send code or files, and never rolls dice.
- Traffic is encrypted. The join code also proves that the joiner reached the real host, not an impostor.
- By default the game ignores connections from outside your home network.
- The host must accept the joiner by name, and can kick or ban them.
- Hosting is off until you click Host, and stops when you leave.

**What cannot be prevented.**

- **The host can cheat.** Their PC holds the whole game and rolls the dice, so a modified copy could lie. Only a neutral server fixes that. Play with people you trust.
- **The host's PC knows everything**, including the joiner's army before it is revealed.
- **The two players can learn each other's network address** when they connect directly. Only a relay such as Steam's hides it.
- **Someone already on your network could flood the game** and spoil a match. They could not take over your PC by any route we know of, but no networked program can promise there are no undiscovered bugs.
- If the host quits or crashes, the match is lost.

**What you will notice as host.** Windows will ask whether to allow the game through its firewall. Allow **Private networks** only. If you dismiss the question, Windows quietly blocks the game until the block rules are deleted.

**Your decisions** are in section 9. There are four, each with a recommendation.

---

## 2. Architecture

### Choices

| Topic | Choice | Reason |
|---|---|---|
| Model | Listen server: the host's game holds the only authoritative `Match` | No server to run. The rules engine already accepts commands and returns events |
| Transport | `ENetMultiplayerPeer` with DTLS encryption | Built in, reliable and ordered, one UDP port. WebSocket's advantage is browser support and WebRTC needs a signalling service; neither helps here |
| Messages | `SceneMultiplayer.send_bytes()` and the `peer_packet` signal. **No `@rpc` functions, `MultiplayerSpawner` or `MultiplayerSynchronizer`** | Our code sees raw bytes and checks size before decoding. With no `@rpc` functions, a peer has none to call |
| State sync | Each update carries the events **and** the full changing state | The game is turn-based and the state is a few KB. The two sides cannot drift apart, and resync is the same message |
| Map | Host sends the terrain and height arrays, not only the seed | It is 264 hexes. This avoids relying on floating-point noise matching across PCs |

Solo play keeps using `Match` directly. The view must not care whether events came from a local `Match` or the network.

### Files to add

| File | Job |
|---|---|
| `scripts/net/net_config.gd` | Ports, limits, protocol version, rules hash |
| `scripts/net/wire.gd` | Encode, decode and check the shape of every message. No nodes |
| `scripts/net/join_code.gd` | Create and parse codes; certificate, fingerprint and proof |
| `scripts/net/net_session.gd` | Node that owns the peer: connect, authenticate, limit, kick, ban |
| `scripts/net/host_game.gd` | Host only: lobby, authoritative `Match`, timer, reconnect |
| `scripts/net/client_game.gd` | Joiner only: sends commands, loads state into a read-only `Match` |
| `scripts/net/lan_discovery.gd` | Finds games on the local network |
| `scripts/net/lobby_ui.gd` | Host, join, accept, waiting and error screens |
| `tests/net/*.gd` | Tests (section 7) |

Create `NetSession` when the player clicks Host or Join, and free it on leaving. Don't make it an autoload: no socket should exist during solo play.

### Changes to existing files

**`match.gd`.** The current file already does the hardest part: `check(command, side)` type-checks and rejects illegal commands. It still needs:

1. **Dice the joiner can't predict.** Accept an injected `roll: Callable` returning 1 to 100. Multiplayer hosts pass one built on `Crypto.generate_random_bytes`, using rejection sampling to avoid bias. Tests pass a scripted one. Today `battle.gd` seeds the dice with `randi()`, from the same generator that picks the map seed, so a modified client might work out future rolls. Never send the dice seed or generator state.
2. **State out and in:** `to_state() -> Dictionary` and `load_state(state)`. Include `side`, `turn`, `active`, `winner`, `_first_side`, and for each fighter `hex`, `hp`, `shield`, `armour`, `ready`, `moved`, `stunned` and `charging`. Exclude dice.
3. **Army check:** `static check_army(entries, side, terrain, budget) -> String`. See measure 3 in section 5.
4. **`forfeit(side) -> Array[Dictionary]`**, called by the host for a resignation or abandoned match. It is not a client command, because `check` only allows commands on your own turn.
5. **`timeout_command() -> Dictionary`**: returns `end` for the active dino, or for the first ready dino if none is active.
6. Keep `check` and `apply` free of side effects on failure, and keep events to plain data: numbers, strings, `Vector2i`, arrays and dictionaries. No objects.

**`battle.gd`** currently assumes the local player is side 0, and side 1 is the computer. Add `my_side`, and route commands through one function that calls either the local `Match` or `ClientGame`. The joiner is side 1 and deploys in `Terrain.ENEMY_COLS`.

**`terrain.gd`** needs `to_bytes()` and `load_bytes()`, which checks length, terrain types and height range.

---

## 3. Connection and match flow

### The join code

The code is 24 characters, for example `7KQ2-M9XD-4TRW-H3BN-Z8CV-P5JA`. It holds two values in Crockford base32, which leaves out easily confused letters:

- **80 bits: fingerprint** of the host's certificate (the start of its SHA-256). This lets the joiner recognise the real host.
- **40 bits: random secret.** This proves the joiner was invited. It is never sent.

Each hosting session creates a new key, certificate and code. The private key stays in memory and is never saved.

### Why the joiner connects twice

Godot's DTLS client can only verify a self-signed certificate it already has. Its unsafe mode, `TLSOptions.client_unsafe()`, encrypts without checking who is at the other end. So:

1. **Fetch.** The joiner connects with `client_unsafe()`. The host sends `hello`, which contains its certificate. The joiner compares the certificate's hash with the code, then disconnects. **It sends nothing on this connection.** On a mismatch it stops with "This isn't the game that code belongs to."
2. **Join.** The joiner reconnects with `TLSOptions.client(host_certificate, "cyberdino-host")`. Only the holder of the matching private key can complete this. The joiner then sends its proof.

I tested this sequence on this PC with 4.7.1 over loopback (section 8). Each connection took about half a second.

### Sequence

| Step | Host | Joiner |
|---|---|---|
| 1. Host | Creates key, certificate, code and server; shows code (hidden until clicked) | |
| 2. Find | Answers discovery probes | Picks a game or types an address |
| 3. Fetch | Sends `hello` through `send_auth` | Checks protocol version, rules hash and fingerprint; disconnects |
| 4. Join | Sends `hello` with a fresh 32-byte nonce | Sends `proof`: HMAC-SHA256 of the nonce and fingerprint, keyed by the secret, plus player name |
| 5. Accept | Checks proof with `constant_time_compare`, calls `complete_auth`, shows "Accept / Decline" | Calls `complete_auth`, waits |
| 6. Setup | Sends `map`; collects both armies; reveals them together | Picks army, sends `army` |
| 7. Play | Tosses for first turn; sends `update` after every command | Sends `cmd`; plays events; shows state |
| 8. End | Sends `over` | Either offers `rematch`; both must agree; back to step 6 with a new map |

Protocol version is an integer raised whenever messages change. The rules hash covers `Catalog.TYPES`, `Gear.ITEMS` and the `Match` constants, so two builds with different stats refuse to play and say why.

Host approval happens after authentication because `auth_timeout` would otherwise cut the host's decision short. Until accepted, the only message allowed from the joiner is `bye`.

### Messages

Each message is `var_to_bytes([type, payload])`, sent reliably on channel 0. `wire.gd` holds one table of types, required keys, value types and limits.

| Joiner to host | Payload |
|---|---|
| `army` | List of `{id, hex, gear}` |
| `cmd` | `{seq, command}`, where `command` is the `Match` dictionary |
| `resync`, `resign`, `rematch`, `bye` | None |

| Host to joiner | Payload |
|---|---|
| `lobby` | Status and names |
| `map` | Terrain bytes, budget, timer length |
| `start` | Both armies, first state, `seq`, resume token |
| `update` | `{seq, events, state, ms_left}` |
| `reject` | Reason code and current `seq` |
| `over`, `bye` | Result or reason code |

`seq` rises by one with each update. The host refuses a `cmd` whose `seq` isn't current, which makes double-clicks and late commands harmless.

### Turn timer

The host owns the clock, using `Time.get_ticks_msec()`. The joiner only displays `ms_left`. At zero the host applies `timeout_command()`. Three timeouts in a row by one side forfeits the match. The clock starts after an allowance for the previous animation.

### Disconnect and reconnect

- Set `ENetPacketPeer.set_timeout(32, 5000, 10000)` on both sides so a dropped connection shows within about 10 seconds.
- If the joiner drops, the host pauses the clock and holds the seat for 3 minutes. After that the host chooses to keep waiting or claim the win. Allow three pauses per match, so dropping can't be used to stall.
- To return, the joiner repeats steps 3 and 4 and includes the resume token, a random 128-bit value from `start`. The host skips the accept prompt and sends `map` and `start` with the current state.
- If the joiner's game restarted and lost the token, the code still works, but the host must accept again.
- Hold the seat by player, not by peer ID, because the ID changes on reconnect.
- If the host drops, the match ends. Saving and resuming a hosted match could come later through `to_state()`.
- **Resync:** the joiner sends `resync` if `seq` skips or a message fails its checks. The host replies with an `update` that has no events.

---

## 4. Threat model

**Protecting:** the host's PC and files, the host's network privacy, and a fair, uninterrupted match.

| Who | What they might try | Outcome with this plan |
|---|---|---|
| Joiner with a modified game | Illegal moves, forged armies, crafted messages, floods | Refused or kicked; the host stays authoritative |
| Someone else on the network | Join uninvited, guess the code, impersonate the host, eavesdrop | Blocked by code, certificate check and encryption |
| Someone else on the network | Flood the port | Can disrupt a match; not fully preventable |
| Someone on the internet | Reach the port | Not reachable by default |
| Dishonest host | Fake dice, peek at army | **Not preventable** in this design |

---

## 5. Protecting the host: measures

Limits live in `net_config.gd`. "Hostile" means `tests/net/hostile_client.gd`.

| # | Measure | Where | Test |
|---|---|---|---|
| 1 | **Validate every message.** Order: sender is the seated player; size; rate; decode; known type; allowed in this phase; exact keys and types; then `Match.check`. Any failure means no state change | `net_session.gd`, `wire.gd`, `host_game.gd` | Hostile sends each bad form. State is identical before and after |
| 2 | **Host sets the side.** Call `Match.apply(cmd, 1)` for the joiner; never read a side from the message | `host_game.gd` | Hostile commands host's dinos and plays out of turn |
| 3 | **Validate armies.** Allow only the keys `id`, `hex` and `gear`. **Reject `power`:** `Fighter` applies it as a stat multiplier. Check known IDs, tiers 1 to 3, at most one weapon, total cost, roster size, own columns, enterable hexes, no duplicates | `Match.check_army` | One test per rule, including `power: 999` |
| 4 | **Host-only dice** from a cryptographic source | `host_game.gd`, `match.gd` | No dice data in any message; hits match the stated chance over 100,000 rolls |
| 5 | **No objects or code.** Decode with `bytes_to_var`, never `bytes_to_var_with_objects`. Leave `allow_object_decoding` false. Never pass network text to `load`, `Expression`, `call`, `str_to_var` or file paths | `wire.gd` | Send an encoded object, get nothing. A test searches `scripts/net` for the banned calls |
| 6 | **No remote calls.** Zero `@rpc` functions. If one is ever added: host-to-joiner uses `"authority"`; joiner-to-host uses `"any_peer"` and checks `get_remote_sender_id()` first | Whole project | A test fails if `@rpc` appears in `scripts/` |
| 7 | **`server_relay = false`**, so peers can't see or message each other through the host. Set before connecting | `net_session.gd` | Second client learns nothing of the first |
| 8 | **Size limits:** 4 KB from joiner, 1 KB before authentication, 64 KB from host. Oversize means disconnect | `net_session.gd` | Send 4,097 bytes and 5 MB |
| 9 | **Rate limits:** 10 messages a second, burst 20; one `resync` per 2 seconds; 10 rejected commands in a minute means kick. During authentication, one `proof` per connection | `net_session.gd` | Flood; host stays responsive and kicks |
| 10 | **Connection limits:** `max_clients` 8, one seat. Set `auth_timeout` to 5 seconds. At most 10 connections per address per minute. While both seats are filled, set `refuse_new_connections`; lift it if the joiner drops | `net_session.gd` | Eight silent clients are dropped and a real one then joins |
| 11 | **Code never sent.** Only the HMAC proof is, and only on the verified connection. Five wrong proofs bans an address for the session; 20 in total stops new joins until the host makes a new code | `join_code.gd`, `net_session.gd` | Wrong code; replayed proof; capture shows no code |
| 12 | **DTLS always on.** There is no unencrypted fallback | `net_session.gd` | Plain ENet client can't connect; wrong certificate fails |
| 13 | **Home network only by default.** Bind to the chosen private address, never `*`, and drop peers whose address isn't private. The second check matters because a router forwarding rule could still deliver outside traffic | `net_session.gd` | Unit-test address ranges; check the bound address with `netstat` |
| 14 | **Kick and ban.** Ban by address, in memory, for the session. An address can change, so making a new code is the stronger tool; offer both | `net_session.gd`, `lobby_ui.gd` | Banned client is refused; old code fails |
| 15 | **Names:** at most 16 characters from letters, digits, space, `-` and `_`; otherwise "Guest". Show in a `Label`, never BBCode. Never pre-fill the Windows user name. **No free chat**; use preset phrases sent as numbers if wanted | `wire.gd`, `lobby_ui.gd` | BBCode, control and right-to-left characters, 10,000-character name |
| 16 | **Address privacy.** Never show the other player's address, and hide the host's own address and code until clicked, for streamers | `lobby_ui.gd` | Check each screen |
| 17 | **Logs:** event, time, reason code and "guest" only. No names, addresses, codes, tokens or message contents. Limit repeats so a flood can't fill the disk | `net_session.gd` | Search the log after the hostile run |
| 18 | **Joiner protection.** The joiner treats the host's messages as untrusted too: same decoding, size, shape, ID and index checks | `client_game.gd`, `terrain.gd` | Hostile host sends bad map, IDs and indexes |

### Limits that remain

- **Encryption is only as good as the code exchange.** If someone reads the code from a stream or chat, they can try to join. The accept prompt is the backstop.
- **Self-signed certificates** aren't vouched for by any authority. Here the fingerprint in the code does that job. Without it, the encryption would stop passive listening but not an impostor.
- **Large messages reach memory before our size check.** ENet's built-in limit is 32 MB per packet and Godot doesn't expose it. A 5 MB test message arrived whole. Disconnecting on the first oversize message and capping connections limits the damage, but someone on the network can still waste memory.
- **DTLS handshakes cost the host CPU** before any of our code runs.

### Two Godot 4.7.1 traps

- **Leave `max_channels` and `in_bandwidth` at 0 in `create_server`.** In the 4.7.1 source, the channel count is passed on in the bandwidth position, so a small number would throttle the host. `in_bandwidth` is ignored. (Read in source, not measured.)
- **`X509Certificate.save_to_string()` returned a stray NUL character at the end.** Trim after `-----END CERTIFICATE-----` before hashing or sending.

### Windows Firewall

Only the host needs to accept incoming connections. Microsoft documents that cancelling the prompt creates block rules, and that for a non-administrator block rules are created whichever button is pressed. Windows doesn't ask again until they are deleted.

- Before the first host, show: "Windows will ask about network access. Tick **Private networks** only."
- If nobody connects, offer help covering three things: the network must be set to Private, any block rules must be deleted, and a non-administrator needs an administrator's help.
- Never change the firewall from the game or ask to run as administrator.
- The Godot editor and the exported game need separate permission, because rules apply per program.

### LAN discovery

- The joiner broadcasts a 128-byte probe on UDP 47778 when the Join screen opens or refreshes. The host replies directly with protocol version, game port (47777) and a random label such as "Amber Raptor". It never includes the PC or user name.
- Replies are smaller than probes, limited to five a second, and sent only to private addresses, so the host can't be used to flood others.
- **Discovery can be faked**, so treat replies as hints. A fake host fails the certificate check. Show at most 20 games and clean the labels.
- Stop answering once the seat is filled. Offer "Hide my game from the list".
- Always offer manual address entry. Guest Wi-Fi and some routers block broadcast.
- PCs with several adapters may broadcast on the wrong one. Send from a socket bound to each private address in `IP.get_local_addresses()`.

---

## 6. Playing over the internet

Home routers block incoming connections, so internet play needs one of these:

| Option | What it takes | Verdict |
|---|---|---|
| **VPN app** (Tailscale or similar) | Both install it and share access. The host picks "Friend over VPN" and the joiner types the host's VPN address. Discovery probably won't work across it | **Recommended now.** Little code, no public port |
| **Steam** | $100 per app, a Steam integration add-on and a second transport. Valve's relay hides both addresses | **Recommended if you release on Steam** |
| **Port forwarding** | Host edits router settings. Fails if the provider shares addresses between customers (CGNAT) | Avoid. Exposes the PC's port to the whole internet |
| **UPnP** | The game asks the router to open the port. Many routers refuse; also fails under CGNAT | Don't build. Same exposure, less visible |
| **Own relay server** | Rent, secure and maintain a server | Not worth it for two players |

**VPN mode** is an explicit choice on the Host screen. It binds to the PC's VPN address and accepts only that VPN's range, which is `100.64.0.0/10` for Tailscale. All other measures still apply.

If you later want direct internet hosting, put it behind a separate warning screen, off by default and never remembered. If it uses UPnP, run it in a thread, request a time-limited mapping, and delete the mapping on exit. Get an independent security review first.

---

## 7. Build phases

Each phase ends with its tests passing. Finish the single-player turn-based game first.

| Phase | Work | Done when |
|---|---|---|
| **1. Rules ready** | The `match.gd` and `terrain.gd` changes; `my_side` in `battle.gd` | A match saved with `to_state()`, encoded, decoded and loaded gives identical `check` results for every possible command. Army tests pass. Solo play still works |
| **2. Messages** | `net_config.gd`, `wire.gd` | Every message survives a round trip. 100,000 random and altered inputs cause no crash and no accepted bad message |
| **3. Secure connection** | `join_code.gd`, `net_session.gd` | Right code joins. Wrong code, wrong certificate, plain ENet, silence and wrong version are each refused with a clear message. Measures 5 to 14 pass |
| **4. Playable match** | `host_game.gd`, `client_game.gd`, basic `lobby_ui.gd` with typed address | Two headless games finish 100 AI-against-AI matches with identical final states. A person finishes a match using two windows |
| **5. Resilience** | Timer, reconnect, resync, resign, rematch | Killing the joiner mid-turn and rejoining restores the exact state. Timeouts and forfeits work |
| **6. LAN polish** | `lan_discovery.gd`, firewall help, kick and ban, hidden code | Works between **two real PCs**, on Wi-Fi and cable, starting with no firewall rule |
| **7. Hardening** | Full hostile suite, log check, `/security-review` of `scripts/net` | Host keeps running and its state is unchanged after a 10-minute hostile run |
| **8. VPN mode** | Address choice and range check | Two PCs on different internet connections finish a match |

Don't give a build to anyone else before phase 7.

### Testing on one PC

**Two windows from the editor:** Debug > Customize Run Instances, enable two instances, and give them these launch arguments:

```
-- --net-host --net-bind=127.0.0.1 --net-code-file=user://test_code.txt
-- --net-join=127.0.0.1 --net-code-file=user://test_code.txt
```

**Headless:** the same arguments after `--headless --path <project>`. Read them with `OS.get_cmdline_user_args()`, and only when `OS.is_debug_build()` is true. Loopback binding should avoid the firewall prompt.

**One process:** a test can create two `SceneMultiplayer` objects, give each a peer and a `root_path`, and call `poll()` on both. This is quick and suits phases 3 to 5. Start after the first frame: in my test, `client_unsafe()` failed when called from a `--script` file's `_init()`.

**Hostile client:** `tests/net/hostile_client.gd` uses the real connection code to get past authentication, then sends raw bytes. Cover at least:

- random bytes, truncated messages, encoded objects, deep nesting and huge declared array lengths
- wrong types, extra keys, negative and out-of-range indexes, off-map hexes
- out-of-turn, stale `seq`, repeated and wrong-phase messages
- forged armies, forged `@rpc` and relay packets, oversize messages and floods
- raw data before authentication, repeated proofs and a replayed proof

Loopback can't test the firewall, broadcast or real Wi-Fi. Phase 6 needs two PCs.

---

## 8. What was checked

**Run on this PC with Godot 4.7.1, headless, over loopback:**

- The two-step certificate connection works.
- A wrong certificate and an unencrypted client are both refused.
- The peer's address can be read during authentication, so measure 13 can act early.
- A silent client is dropped by `auth_timeout`, and game data sent before authentication is rejected.
- `bytes_to_var` returned nothing for an encoded object and for a huge false array length, and survived 20,000 random inputs.

**Not confirmed:**

- Broadcast behaviour on Windows with several network adapters, and when bound to one address. Test in phase 6.
- Whether Tailscale carries broadcast. Third-party reports say not, so the plan uses typed addresses.
- Whether a Steam add-on supports Godot 4.7.1. Check before choosing Steam.
- That loopback never triggers the firewall prompt on every Windows setup.

**Sources.** Godot 4.7 documentation, with details checked in the 4.7.1 source:

- [SceneMultiplayer](https://docs.godotengine.org/en/4.7/classes/class_scenemultiplayer.html): `auth_callback`, `auth_timeout`, `server_relay`, `allow_object_decoding`, `send_bytes`
- [ENetMultiplayerPeer](https://docs.godotengine.org/en/4.7/classes/class_enetmultiplayerpeer.html), [ENetConnection](https://docs.godotengine.org/en/4.7/classes/class_enetconnection.html) (DTLS setup) and [ENetPacketPeer](https://docs.godotengine.org/en/4.7/classes/class_enetpacketpeer.html) (timeouts)
- [TLSOptions](https://docs.godotengine.org/en/4.7/classes/class_tlsoptions.html) and [TLS certificates](https://docs.godotengine.org/en/4.7/tutorials/networking/ssl_certificates.html)
- [Crypto](https://docs.godotengine.org/en/stable/classes/class_crypto.html) and [high-level multiplayer](https://docs.godotengine.org/en/stable/tutorials/networking/high_level_multiplayer.html) (read in the "stable" edition, now 4.8)
- [PacketPeerUDP](https://docs.godotengine.org/en/4.7/classes/class_packetpeerudp.html) and [UPNP](https://docs.godotengine.org/en/4.7/classes/class_upnp.html)
- [Command line](https://docs.godotengine.org/en/4.7/tutorials/editor/command_line_tutorial.html) and [running several instances](https://docs.godotengine.org/en/stable/tutorials/scripting/debug/overview_of_debugging_tools.html)
- Source: [scene_multiplayer.cpp](https://github.com/godotengine/godot/blob/4.7.1-stable/modules/multiplayer/scene_multiplayer.cpp), [enet_multiplayer_peer.cpp](https://github.com/godotengine/godot/blob/4.7.1-stable/modules/enet/enet_multiplayer_peer.cpp), [enet_godot.cpp](https://github.com/godotengine/godot/blob/4.7.1-stable/thirdparty/enet/enet_godot.cpp)

Other: [Windows Firewall rules](https://learn.microsoft.com/en-us/windows/security/operating-system-security/network-security/windows-firewall/rules), [Steam relay](https://partner.steamgames.com/doc/features/multiplayer/steamdatagramrelay), [Steam fee](https://partner.steamgames.com/doc/gettingstarted/appfee), [Tailscale addresses](https://tailscale.com/docs/reference/reserved-ip-addresses).

---

## 9. Decisions for the owner

1. **How should friends outside your home connect?** Recommend: a VPN app now, and Steam only if you release there.
2. **Is a 24-character join code acceptable?** Recommend: yes, with a Copy button. A 6 to 8 character code is easier to type, but could not prove the joiner reached the real host.
3. **How are armies chosen?** Recommend: both players get the same fixed gold, with no shop or rerolls, pick privately, and see both armies revealed together. The amount needs playtesting.
4. **How long is the turn timer?** Recommend: 60 seconds per dino, with the host able to choose 30, 60, 120 or off.
