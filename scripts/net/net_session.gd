class_name NetSession
extends Node
# One online game, from hosting or joining until leaving. Everyone connects out to a relay,
# which passes sealed messages between the host and each guest, so nobody opens a port and no
# player sees another's address. The game itself runs on the host's PC, in a HostedGame.
#
# The relay talks in text and the players in binary: first a hello each, then sealed messages.
# relay/worker.js says how. Guests only ever talk to the host, each over a link of their own.

# A message for this player from the host's game, or about the lobby.
signal received(message: Dictionary)
signal status_changed(text: String)
# Host only: who wants to play, or "" for nobody. Answer with `answer`.
signal asked(guest_name: String)
# The session is over. It frees itself.
signal closed(reason: String)

# Where relay/ is deployed.
const RELAY := "wss://cyberdino-relay.dinosaurgames.workers.dev"

const HANDSHAKE_SECONDS := 10.0
const GOODBYE_SECONDS := 2.0
const RETRY_SECONDS := 3.0
const GIVE_UP_SECONDS := 180.0
# Messages each guest may send: a steady rate, and a burst.
const RATE := 10.0
const BURST := 20.0
# Close codes from the relay.
const NO_GAME := 4001
const FULL := 4002

# A connection to the other end: the host has one for each guest, by the number the relay gives
# it, and a guest has one for the host.
class Peer:
	var link: SecureLink
	var hello: PackedByteArray
	# Seconds left to prove it knows the code, or to go after being turned away.
	var handshake := 0.0
	var allowance := BURST
	# Who it turned out to be, or -1.
	var member := -1


var is_host := false
var code := ""

var _name := ""
var _seconds := 0
var _budget := HostGame.GOLD
var _code_bytes: PackedByteArray
# Tells the relay, and the host, that a new connection is the same player coming back.
var _id := Crypto.new().generate_random_bytes(Wire.ID_BYTES)
var _socket: WebSocketPeer
var _open := false
# The host has reached the relay, or the guest has been let in.
var _established := false
var _retry := 0.0
var _down := 0.0

# Guest only.
var _host_peer: Peer

# Host only from here on. Number on the relay -> Peer.
var _peers := {}
# The players, the host first, as {name, id, team, slot, gone}. `slot` is their number on the
# relay, or 0 while they aren't connected.
var _members: Array[Dictionary] = []
# The ids of guests who have been let in -> the team they were on.
var _known := {}
# Guests waiting for an answer, as {slot, name, id}.
var _asking: Array[Dictionary] = []
var _ffa := true
var _mode := Skirmish.DEATHMATCH
var _coop := false
var _saved: Campaign
var _game: HostedGame


static func relay_url() -> String:
	# For testing against a relay on this PC.
	if OS.is_debug_build():
		for argument in OS.get_cmdline_user_args():
			if argument.begins_with("--relay="):
				return argument.trim_prefix("--relay=")
	return RELAY


# Open a lobby for a battle. It starts with `start_battle`.
func host(player_name: String, seconds: int, budget := HostGame.GOLD) -> void:
	is_host = true
	_seconds = seconds
	_budget = budget
	_start(player_name, SecureLink.new_code())
	_members = [{"name": _name, "id": _id, "team": 0, "slot": 0, "gone": false}]


# Host a co-op campaign, carrying on from `saved` if there is one. It starts once a guest is in.
func host_coop(player_name: String, saved: Campaign = null) -> void:
	_coop = true
	_saved = saved
	host(player_name, 0)


# The code has to be a complete one; see SecureLink.parse_code.
func join(player_name: String, p_code: String) -> void:
	_start(player_name, p_code)


# Send a message to the host's game.
func send(message: Dictionary) -> void:
	if not is_host:
		_seal_and_send(message)
	elif _game != null:
		# Copied, so later changes here can't reach into the running game.
		_game.receive(0, message.duplicate(true))


# Whether the host is there. The host's own game always is.
func connected() -> bool:
	return is_host or _host_peer != null and _host_peer.link != null


# --- The lobby

# Host only: let the first waiting guest in, or not.
func answer(accept: bool) -> void:
	if _asking.is_empty():
		return
	var guest: Dictionary = _asking.pop_front()
	if accept and _has_room():
		_let_in(guest)
	else:
		_turn_away(guest["slot"], "")
	_ask_next()


# Say who is asking to join, or how things stand if nobody is.
func _ask_next() -> void:
	asked.emit("" if _asking.is_empty() else _asking[0]["name"])
	if not _asking.is_empty() or _game != null:
		return
	if _coop:
		status_changed.emit("Waiting for a friend to join.")
	else:
		_share_lobby()


# Put a player on a team. Guests can only choose for themselves.
func pick_team(player: int, team: int) -> void:
	if is_host:
		_set_team(player, team)
	else:
		send({"type": "team", "team": team})


# Host only: everyone for themselves, or teams.
func set_ffa(on: bool) -> void:
	_ffa = on
	_share_lobby()


# Host only: which of Skirmish.MODES to play.
func set_mode(mode: String) -> void:
	_mode = mode
	_share_lobby()


# Host only: why the battle can't start yet, or "".
func start_problem() -> String:
	if _members.size() < 2:
		return "Waiting for friends to join."
	var teams := {}
	for member in _members:
		teams[member["team"]] = true
	return "Everyone is on the same team." if not _ffa and teams.size() < 2 else ""


# Host only.
func start_battle() -> void:
	if _game != null or start_problem() != "":
		return
	# Whoever is still waiting for an answer is too late.
	for guest in _asking:
		_turn_away(guest["slot"], "started")
	_asking.clear()
	var teams: Array = range(_members.size()) if _ffa else _members.map(func(m: Dictionary) -> int: return m["team"])
	_run_game(HostGame.new(_members.map(func(m: Dictionary) -> String: return m["name"]), teams, _seconds, _budget, _mode))


func _run_game(game: HostedGame) -> void:
	_game = game
	_game.outgoing.connect(_on_outgoing)
	# Later, so as not to drop the game in the middle of what it is doing.
	_game.disbanded.connect(_back_to_lobby, CONNECT_DEFERRED)
	_game.begin()


# The game is over, or can't go on. Keep whoever is still here together.
func _back_to_lobby(why: String) -> void:
	if _game == null or is_queued_for_deletion():
		return
	_game.outgoing.disconnect(_on_outgoing)
	_game = null
	_members = _members.filter(func(m: Dictionary) -> bool: return not m["gone"] and (m["slot"] != 0 or m["id"] == _id))
	_number_members()
	_share_lobby(why)


func _has_room() -> bool:
	return _members.size() < (Campaign.MAX_PLAYERS if _coop else Match.MAX_PLAYERS)


func _let_in(guest: Dictionary) -> void:
	# On the smaller of the first two teams, unless they have been here before.
	var sizes := [0, 0]
	for member in _members:
		if member["team"] < 2:
			sizes[member["team"]] += 1
	_known[guest["id"]] = _known.get(guest["id"], 0 if sizes[0] < sizes[1] else 1)
	_members.append({"name": guest["name"], "id": guest["id"], "team": _known[guest["id"]], "slot": guest["slot"], "gone": false})
	_number_members()
	if _coop:
		_run_game(CoopGame.new(_name, guest["name"], _saved))
	else:
		_share_lobby()


func _set_team(player: int, team: int) -> void:
	if _game == null and player >= 0 and player < _members.size() and team >= 0 and team < Match.MAX_PLAYERS:
		_members[player]["team"] = team
		_known[_members[player]["id"]] = team
		_share_lobby()


func _number_members() -> void:
	for slot in _peers:
		_peers[slot].member = -1
	for i in _members.size():
		if _peers.has(_members[i]["slot"]):
			_peers[_members[i]["slot"]].member = i


# Tell everyone how the lobby stands.
func _share_lobby(note := "") -> void:
	if _game != null or _coop:
		return
	for i in _members.size():
		_on_outgoing(i, {"type": "lobby", "names": _members.map(func(m: Dictionary) -> String: return m["name"]),
				"teams": _members.map(func(m: Dictionary) -> int: return m["team"]), "ffa": _ffa, "mode": _mode, "you": i, "budget": _budget, "seconds": _seconds, "note": note})


# --- The connection

func leave() -> void:
	_say_goodbye()
	_close("")


func _say_goodbye() -> void:
	if is_host:
		for slot in _peers:
			_seal_and_send({"type": "bye", "why": ""}, slot)
	else:
		_seal_and_send({"type": "bye"})


func _start(player_name: String, p_code: String) -> void:
	_name = Wire.clean_name(player_name)
	code = p_code
	_code_bytes = SecureLink.parse_code(p_code)
	_connect()
	status_changed.emit("Connecting...")


func _connect() -> void:
	_socket = WebSocketPeer.new()
	_socket.inbound_buffer_size = Wire.MAX_FROM_HOST * 2
	_socket.heartbeat_interval = 10.0
	_open = false
	_host_peer = null
	_peers.clear()
	var url := "%s/v2/%s/%s?id=%s" % [relay_url(), SecureLink.room(_code_bytes), "host" if is_host else "guest", _id.hex_encode()]
	if _socket.connect_to_url(url) != OK:
		_socket = null


func _process(delta: float) -> void:
	if _game != null:
		_game.tick(delta)
	if _socket == null:
		_wait_to_retry(delta)
		return
	_socket.poll()
	var state := _socket.get_ready_state()
	if state == WebSocketPeer.STATE_OPEN and not _open:
		_open = true
		_down = 0.0
		if is_host:
			_established = true
			_socket.send_text("size %d" % ((Campaign.MAX_PLAYERS if _coop else Match.MAX_PLAYERS) - 1))
			# Guests have to find their way back too, but not for ever.
			for i in range(1, _members.size()):
				if _game != null and not _members[i]["gone"]:
					_game.guest_dropped(i)
			if _game == null:
				status_changed.emit("Waiting for friends to join." if not _coop else "Waiting for a friend to join.")
				_share_lobby()
	while _socket != null and _socket.get_ready_state() != WebSocketPeer.STATE_CONNECTING and _socket.get_available_packet_count() > 0:
		var packet := _socket.get_packet()
		if _socket.was_string_packet():
			_on_relay(packet.get_string_from_utf8())
		elif not is_host:
			_on_host_packet(packet)
		elif not packet.is_empty() and _peers.has(packet[0]):
			_on_guest_packet(packet[0], packet.slice(1))
		if is_queued_for_deletion():
			return
	if state == WebSocketPeer.STATE_CLOSED:
		_on_disconnected(_socket.get_close_code())
		return
	for slot: int in _peers.keys():
		var peer: Peer = _peers[slot]
		peer.allowance = minf(peer.allowance + RATE * delta, BURST)
		if peer.handshake > 0.0:
			peer.handshake -= delta
			if peer.handshake <= 0.0:
				_drop(slot)


func _on_disconnected(close_code: int) -> void:
	_socket = null
	if not is_host and not _established and close_code == NO_GAME:
		_close("There is no game with that code. Check it, and that your friend is still hosting.")
	elif not is_host and not _established and close_code == FULL:
		_close("That game is full.")
	elif not _established:
		_close("The connection was lost." if _open else "Couldn't reach the online service. Check your internet connection.")
	else:
		_retry = RETRY_SECONDS
		_host_peer = null
		for slot: int in _peers.keys():
			_lose(slot, false)
		status_changed.emit("Connection lost. Reconnecting...")


func _wait_to_retry(delta: float) -> void:
	_down += delta
	_retry -= delta
	if _down > GIVE_UP_SECONDS:
		_close("The connection was lost.")
	elif _retry <= 0.0:
		_retry = RETRY_SECONDS
		_connect()


func _on_relay(text: String) -> void:
	if not is_host:
		match text:
			"peer":
				_host_peer = _greet()
			"left":
				_host_peer = null
				status_changed.emit("The host lost connection. Waiting for them to return...")
		return
	var words := text.split(" ")
	if words.size() != 2 or not words[1].is_valid_int():
		return
	var slot := int(words[1])
	# Either way, whoever was there has gone. If it is the same guest, they will say so.
	if _peers.has(slot):
		_lose(slot, true)
	if words[0] == "peer":
		_peers[slot] = _greet(slot)
		_peers[slot].handshake = HANDSHAKE_SECONDS


# Someone is at the other end: swap hellos.
func _greet(slot := 0) -> Peer:
	var peer := Peer.new()
	peer.hello = Crypto.new().generate_random_bytes(SecureLink.HELLO_BYTES)
	_send_bytes(PackedByteArray([Wire.VERSION]) + Wire.rules_hash() + peer.hello, slot)
	return peer


# Take in the other end's hello. Returns false if it isn't one this version can play with.
func _finish_greeting(peer: Peer, packet: PackedByteArray) -> bool:
	var expected := PackedByteArray([Wire.VERSION]) + Wire.rules_hash()
	if packet.size() != expected.size() + SecureLink.HELLO_BYTES or packet.slice(0, expected.size()) != expected:
		return false
	var theirs := packet.slice(expected.size())
	peer.link = SecureLink.new(_code_bytes, is_host, peer.hello if is_host else theirs, theirs if is_host else peer.hello)
	return true


# --- For guests

func _on_host_packet(packet: PackedByteArray) -> void:
	if _host_peer == null:
		return
	if _host_peer.link == null:
		if _finish_greeting(_host_peer, packet):
			_seal_and_send({"type": "join", "name": _name, "id": _id})
			if not _established:
				status_changed.emit("Waiting for the host to let you in.")
		else:
			_close("Your friend has a different version of the game.")
		return
	var message := Wire.decode(_host_peer.link.open(packet), false)
	if message.is_empty():
		# Something went wrong on the way, so start again.
		_socket.close()
	elif message["type"] == "bye":
		_close("The battle has already started." if message["why"] == "started" else "The host ended the game." if _established else "The host didn't let you join.")
	else:
		_established = true
		received.emit(message)


# --- For the host

func _on_guest_packet(slot: int, packet: PackedByteArray) -> void:
	var peer: Peer = _peers[slot]
	peer.allowance -= 1.0
	if peer.allowance < 0.0 or packet.size() > Wire.MAX_FROM_GUEST:
		_drop(slot)
	elif peer.link == null:
		# With no hello left, this is from someone who has been turned away.
		if not peer.hello.is_empty() and not _finish_greeting(peer, packet):
			_drop(slot)
			status_changed.emit("A friend tried to join with a different version of the game.")
	else:
		var message := Wire.decode(peer.link.open(packet), true)
		if message.is_empty():
			_drop(slot)
		else:
			_on_guest_message(slot, peer, message)


# Everything here has been sealed with the code and checked for shape.
func _on_guest_message(slot: int, peer: Peer, message: Dictionary) -> void:
	if message["type"] == "join":
		if peer.handshake <= 0.0 or message["id"].size() != Wire.ID_BYTES:
			_drop(slot)
			return
		peer.handshake = 0.0
		_on_join(slot, peer, {"slot": slot, "name": Wire.clean_name(message["name"]), "id": message["id"]})
	elif message["type"] == "bye":
		_on_bye(slot, peer.member)
	elif peer.member == -1:
		return
	elif message["type"] == "team":
		_set_team(peer.member, message["team"])
	elif _game != null:
		_game.receive(peer.member, message)


func _on_join(slot: int, peer: Peer, guest: Dictionary) -> void:
	for i in _members.size():
		if _members[i]["id"] == guest["id"] and i > 0 and not _members[i]["gone"]:
			# The relay only lets one connection have an id, but a guest could claim another's.
			if _members[i]["slot"] != 0:
				_drop(slot)
				return
			_members[i]["slot"] = slot
			peer.member = i
			_game.guest_returned(i)
			return
	if _game != null:
		_turn_away(slot, "started")
	elif _known.has(guest["id"]) and _has_room():
		_let_in(guest)
	else:
		_asking.append(guest)
		_ask_next()


# A guest is leaving for good.
func _on_bye(slot: int, member: int) -> void:
	if member != -1 and _game != null:
		if _members.size() == 2:
			_close("Your friend left the game.")
			return
		_members[member]["gone"] = true
		_members[member]["slot"] = 0
		_peers[slot].member = -1
		_game.guest_left(member)
	_drop(slot)


func _turn_away(slot: int, why: String) -> void:
	if not _peers.has(slot):
		return
	_seal_and_send({"type": "bye", "why": why}, slot)
	# Ignore them from here, and cut them off if they don't go by themselves.
	_peers[slot].link = null
	_peers[slot].hello = PackedByteArray()
	_peers[slot].handshake = GOODBYE_SECONDS


# Have the relay cut a guest off.
func _drop(slot: int) -> void:
	if _socket != null and _socket.get_ready_state() == WebSocketPeer.STATE_OPEN:
		_socket.send_text("kick %d" % slot)
	_lose(slot, true)


# A guest's connection has gone. own_fault is false when it was the host's own.
func _lose(slot: int, own_fault: bool) -> void:
	if not _peers.has(slot):
		return
	var member: int = _peers[slot].member
	_peers.erase(slot)
	if _asking.any(func(guest: Dictionary) -> bool: return guest["slot"] == slot):
		_asking = _asking.filter(func(guest: Dictionary) -> bool: return guest["slot"] != slot)
		_ask_next()
	if member == -1:
		return
	_members[member]["slot"] = 0
	if _game != null:
		_game.guest_dropped(member, own_fault)
	else:
		# They come straight back in if they reconnect.
		_members.remove_at(member)
		_number_members()
		_share_lobby()


func _on_outgoing(player: int, message: Dictionary) -> void:
	if player == 0:
		received.emit(message.duplicate(true))
	elif _members[player]["slot"] != 0:
		_seal_and_send(message, _members[player]["slot"])


func _seal_and_send(message: Dictionary, slot := 0) -> void:
	var peer: Peer = _peers.get(slot) if is_host else _host_peer
	if peer != null and peer.link != null:
		_send_bytes(peer.link.seal(Wire.encode(message)), slot)


# To a guest, or to the host. The relay needs to know which guest.
func _send_bytes(bytes: PackedByteArray, slot: int) -> void:
	if _socket != null and _socket.get_ready_state() == WebSocketPeer.STATE_OPEN:
		_socket.send(PackedByteArray([slot]) + bytes if is_host else bytes)


func _close(reason: String) -> void:
	if is_queued_for_deletion():
		return
	if is_host and reason != "":
		_say_goodbye()
	if _socket != null:
		_socket.close()
		_socket.poll()
	queue_free()
	closed.emit(reason)
