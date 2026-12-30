class_name NetSession
extends Node
# One online game, from hosting or joining until leaving. Both players connect out to a
# relay, which passes sealed messages between them, so nobody opens a port and neither
# player sees the other's address. The game itself runs on the host's PC, in a HostedGame.
#
# The relay talks in text ("peer" when both players are connected, "left" when the other
# goes) and the players in binary: first a hello each, then sealed messages.

# A message for this player from the host's game.
signal received(message: Dictionary)
signal status_changed(text: String)
# Host only: a guest wants to play. Answer with `answer`.
signal asked(guest_name: String)
# The session is over. It frees itself.
signal closed(reason: String)

# Where relay/ is deployed.
const RELAY := "wss://cyberdino-relay.dinosaurgames.workers.dev"

const HANDSHAKE_SECONDS := 10.0
const GOODBYE_SECONDS := 2.0
const RETRY_SECONDS := 3.0
const GIVE_UP_SECONDS := 180.0
# Messages a guest may send: a steady rate, and a burst.
const RATE := 10.0
const BURST := 20.0
# Close codes from the relay.
const NO_GAME := 4001
const FULL := 4002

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

var _link: SecureLink
var _hello: PackedByteArray
# Seconds left for the other player to prove it knows the code.
var _handshake := 0.0
var _allowance := BURST

var _coop := false
var _saved: Campaign
var _game: HostedGame
# The guest in the game, and one waiting for an answer.
var _guest_id: PackedByteArray
var _asking: Dictionary = {}


static func relay_url() -> String:
	# For testing against a relay on this PC.
	if OS.is_debug_build():
		for argument in OS.get_cmdline_user_args():
			if argument.begins_with("--relay="):
				return argument.trim_prefix("--relay=")
	return RELAY


func host(player_name: String, seconds: int, budget := HostGame.GOLD) -> void:
	is_host = true
	_seconds = seconds
	_budget = budget
	_start(player_name, SecureLink.new_code())


# Host a co-op campaign, carrying on from `saved` if there is one.
func host_coop(player_name: String, saved: Campaign = null) -> void:
	_coop = true
	_saved = saved
	host(player_name, 0)


# The code has to be a complete one; see SecureLink.parse_code.
func join(player_name: String, p_code: String) -> void:
	_start(player_name, p_code)


func side() -> int:
	return 0 if is_host else 1


# Send a message to the host's game.
func send(message: Dictionary) -> void:
	if is_host:
		if _game != null:
			# Copied, so later changes here can't reach into the running game.
			_game.receive(0, message.duplicate(true))
	else:
		_send_sealed(message)


# Whether the other player is there.
func connected() -> bool:
	return _link != null


# Host only: let the waiting guest in, or not.
func answer(accept: bool) -> void:
	if _asking.is_empty():
		return
	var guest := _asking
	_asking = {}
	if not accept:
		_send_sealed({"type": "bye"})
		# Ignore them from here, and cut them off if they don't go by themselves.
		_link = null
		_hello = PackedByteArray()
		_handshake = GOODBYE_SECONDS
		status_changed.emit("Waiting for a friend to join.")
		return
	_guest_id = guest["id"]
	_game = CoopGame.new(_name, guest["name"], _saved) if _coop else HostGame.new(_name, guest["name"], _seconds, _budget)
	_game.outgoing.connect(_on_outgoing)
	_game.begin()


func leave() -> void:
	_send_sealed({"type": "bye"})
	_close("")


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
	_link = null
	_hello = PackedByteArray()
	var url := "%s/%s/%s?id=%s" % [relay_url(), SecureLink.room(_code_bytes), "host" if is_host else "guest", _id.hex_encode()]
	if _socket.connect_to_url(url) != OK:
		_socket = null


func _process(delta: float) -> void:
	_allowance = minf(_allowance + RATE * delta, BURST)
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
		_established = _established or is_host
		if is_host and _game == null:
			status_changed.emit("Waiting for a friend to join.")
	while _socket != null and _socket.get_ready_state() != WebSocketPeer.STATE_CONNECTING and _socket.get_available_packet_count() > 0:
		var packet := _socket.get_packet()
		if _socket.was_string_packet():
			_on_relay(packet.get_string_from_utf8())
		else:
			_on_packet(packet)
		if is_queued_for_deletion():
			return
	if state == WebSocketPeer.STATE_CLOSED:
		_on_disconnected(_socket.get_close_code())
	elif _handshake > 0.0:
		_handshake -= delta
		if _handshake <= 0.0:
			_drop_guest()


func _on_disconnected(close_code: int) -> void:
	_socket = null
	_handshake = 0.0
	if not is_host and not _established and close_code == NO_GAME:
		_close("There is no game with that code. Check it, and that your friend is still hosting.")
	elif not is_host and not _established and close_code == FULL:
		_close("Someone else has already joined that game.")
	elif not _established:
		_close("The connection was lost." if _open else "Couldn't reach the online service. Check your internet connection.")
	else:
		_retry = RETRY_SECONDS
		_asking = {}
		if _game != null:
			_game.guest_dropped(false)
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
	match text:
		"peer":
			# Both players are here: swap hellos.
			_link = null
			_hello = Crypto.new().generate_random_bytes(SecureLink.HELLO_BYTES)
			_socket.send(PackedByteArray([Wire.VERSION]) + Wire.rules_hash() + _hello)
			_handshake = HANDSHAKE_SECONDS if is_host else 0.0
			_asking = {}
			# Send nothing more until this is known to be the same guest.
			if _game != null:
				_game.guest_dropped(false)
		"left":
			_link = null
			_hello = PackedByteArray()
			_handshake = 0.0
			_asking = {}
			if _game != null:
				_game.guest_dropped()
			elif is_host:
				status_changed.emit("Waiting for a friend to join.")
			else:
				status_changed.emit("Your friend lost connection. Waiting for them to return...")


func _on_packet(packet: PackedByteArray) -> void:
	if is_host:
		_allowance -= 1.0
		if _allowance < 0.0 or packet.size() > Wire.MAX_FROM_GUEST:
			_drop_guest()
			return
	if _link == null:
		_on_hello(packet)
		return
	var plain := _link.open(packet)
	var message := Wire.decode(plain, is_host)
	if message.is_empty():
		_drop_guest()
	elif is_host:
		_on_guest_message(message)
	elif message["type"] == "bye":
		_close("The host ended the game." if _established else "The host didn't let you join.")
	else:
		_established = true
		received.emit(message)


func _on_hello(packet: PackedByteArray) -> void:
	# Left over from a connection that has already been cut off.
	if _hello.is_empty():
		return
	var expected := PackedByteArray([Wire.VERSION]) + Wire.rules_hash()
	if packet.size() != expected.size() + SecureLink.HELLO_BYTES:
		_drop_guest()
		return
	if packet.slice(0, expected.size()) != expected:
		if is_host:
			_drop_guest()
			status_changed.emit("A friend tried to join with a different version of the game.")
		else:
			_close("Your friend has a different version of the game.")
		return
	var theirs := packet.slice(expected.size())
	_link = SecureLink.new(_code_bytes, is_host, _hello if is_host else theirs, theirs if is_host else _hello)
	if not is_host:
		_send_sealed({"type": "join", "name": _name, "id": _id})
		if not _established:
			status_changed.emit("Waiting for the host to let you in.")


# Everything here has been sealed with the code and checked for shape.
func _on_guest_message(message: Dictionary) -> void:
	if message["type"] == "bye":
		if _game != null and _handshake <= 0.0:
			_close("Your friend left the game.")
	elif message["type"] == "join":
		if _handshake <= 0.0 or message["id"].size() != Wire.ID_BYTES:
			_drop_guest()
			return
		_handshake = 0.0
		if _game == null:
			_asking = {"name": Wire.clean_name(message["name"]), "id": message["id"]}
			asked.emit(_asking["name"])
		elif message["id"] == _guest_id:
			_game.guest_returned()
		else:
			_drop_guest()
	elif _game != null and _handshake <= 0.0:
		_game.receive(1, message)


func _on_outgoing(p_side: int, message: Dictionary) -> void:
	if p_side == 0:
		received.emit(message.duplicate(true))
	elif not _game.paused:
		_send_sealed(message)


func _send_sealed(message: Dictionary) -> void:
	if _link != null and _socket != null and _socket.get_ready_state() == WebSocketPeer.STATE_OPEN:
		_socket.send(_link.seal(Wire.encode(message)))


# The other player sent something wrong. The host has the relay cut the guest off; a
# guest reconnects.
func _drop_guest() -> void:
	_link = null
	_hello = PackedByteArray()
	_handshake = 0.0
	if is_host:
		if _socket.get_ready_state() == WebSocketPeer.STATE_OPEN:
			_socket.send_text("kick")
		if _game != null:
			_game.guest_dropped()
	else:
		_socket.close()


func _close(reason: String) -> void:
	if is_queued_for_deletion():
		return
	if _socket != null:
		_socket.close()
		_socket.poll()
	queue_free()
	closed.emit(reason)
