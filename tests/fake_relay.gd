extends RefCounted
# A stand-in for relay/worker.js on this PC, with one room. Call `poll` every frame.

const MAX_GUESTS := 5

# The size of the biggest message so far, in bytes.
var biggest := 0

var _server := TCPServer.new()
# Connected but yet to say who they are.
var _new: Array[WebSocketPeer] = []
# Number -> WebSocketPeer. The host is 0.
var sockets := {}
var _ids := {}
var _size := MAX_GUESTS


func listen(port: int) -> void:
	_server.listen(port, "127.0.0.1")


func is_open(slot: int) -> bool:
	return sockets.has(slot) and sockets[slot].get_ready_state() == WebSocketPeer.STATE_OPEN


# Cut a player off.
func cut(slot: int) -> void:
	sockets[slot].close()


func poll() -> void:
	if _server.is_connection_available():
		var socket := WebSocketPeer.new()
		socket.inbound_buffer_size = 1 << 18
		socket.outbound_buffer_size = 1 << 18
		socket.accept_stream(_server.take_connection())
		_new.append(socket)
	for socket: WebSocketPeer in _new.duplicate():
		socket.poll()
		if socket.get_ready_state() == WebSocketPeer.STATE_OPEN:
			_new.erase(socket)
			_seat(socket)
		elif socket.get_ready_state() == WebSocketPeer.STATE_CLOSED:
			_new.erase(socket)
	for slot: int in sockets.keys():
		if not sockets.has(slot):
			continue
		var socket: WebSocketPeer = sockets[slot]
		socket.poll()
		# Even from a socket that has just closed: its last words count.
		while socket.get_available_packet_count() > 0:
			var packet := socket.get_packet()
			if socket.was_string_packet():
				_order(slot, packet.get_string_from_utf8())
				continue
			biggest = maxi(biggest, packet.size())
			if slot > 0:
				_pass(0, PackedByteArray([slot]) + packet)
			else:
				_pass(packet[0], packet.slice(1))
		if socket.get_ready_state() == WebSocketPeer.STATE_CLOSED:
			_forget(slot)


func _seat(socket: WebSocketPeer) -> void:
	var url := socket.get_requested_url()
	var id := url.get_slice("?id=", 1)
	var slot := 0
	if not "/v2/" in url:
		socket.close(4000)
		return
	if "/guest" in url:
		slot = 1
		if not is_open(0):
			socket.close(4001)
			return
		var before: Variant = _ids.find_key(id)
		if before is int and sockets.has(before):
			slot = before
		else:
			while sockets.has(slot):
				slot += 1
		if slot > _size:
			socket.close(4002)
			return
	if sockets.has(slot):
		sockets[slot].close(4004)
	sockets[slot] = socket
	_ids[slot] = id
	for guest: int in sockets.keys() if slot == 0 else [slot]:
		if guest > 0 and is_open(guest):
			sockets[0].send_text("peer %d" % guest)
			sockets[guest].send_text("peer")


func _order(slot: int, text: String) -> void:
	var number := int(text.get_slice(" ", 1))
	if slot == 0 and text.begins_with("size "):
		_size = number
	elif slot == 0 and text.begins_with("kick ") and is_open(number):
		sockets[number].close(4003)
		_forget(number)


func _pass(slot: int, packet: PackedByteArray) -> void:
	if is_open(slot):
		sockets[slot].send(packet)


func _forget(slot: int) -> void:
	sockets.erase(slot)
	if slot > 0:
		if is_open(0):
			sockets[0].send_text("left %d" % slot)
		return
	_size = MAX_GUESTS
	for guest: int in sockets:
		if is_open(guest):
			sockets[guest].send_text("left")
