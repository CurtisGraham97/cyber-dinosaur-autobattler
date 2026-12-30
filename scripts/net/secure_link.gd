class_name SecureLink
extends RefCounted
# End-to-end encryption between two players who share a join code. The relay that carries
# the messages can't read, change, repeat or reorder them.
#
# The code is 120 random bits. Each side sends a hello holding fresh random bytes, and the
# keys come from the code and both hellos, so every connection has new keys. Opening the
# other side's first message proves that it knows the code too.

# Crockford's base 32: no I, L, O or U.
const ALPHABET := "0123456789ABCDEFGHJKMNPQRSTVWXYZ"
const CODE_LENGTH := 24
const CODE_BYTES := 15
const HELLO_BYTES := 32
const IV_BYTES := 16
const MAC_BYTES := 32

var _send_key: PackedByteArray
var _send_mac: PackedByteArray
var _open_key: PackedByteArray
var _open_mac: PackedByteArray
var _sent := 0
var _opened := 0


static func new_code() -> String:
	var bytes := Crypto.new().generate_random_bytes(CODE_BYTES)
	var code := ""
	for i in CODE_LENGTH:
		if i > 0 and i % 4 == 0:
			code += "-"
		var value := 0
		for bit in 5:
			var at := i * 5 + bit
			value = value * 2 + (bytes[at / 8] >> (7 - at % 8) & 1)
		code += ALPHABET[value]
	return code


# The code's bytes, or empty if it isn't a complete code. Forgives case, spacing and lookalikes.
static func parse_code(code: String) -> PackedByteArray:
	# Far longer than any code, so don't bother reading it.
	if code.length() > 100:
		return PackedByteArray()
	var clean := code.to_upper().replace("-", "").replace(" ", "").strip_edges().replace("O", "0").replace("I", "1").replace("L", "1")
	if clean.length() != CODE_LENGTH:
		return PackedByteArray()
	var bytes := PackedByteArray()
	bytes.resize(CODE_BYTES)
	for i in CODE_LENGTH:
		var value := ALPHABET.find(clean[i])
		if value == -1:
			return PackedByteArray()
		for bit in 5:
			var at := i * 5 + bit
			bytes[at / 8] |= (value >> (4 - bit) & 1) << (7 - at % 8)
	return bytes


# Where the two players meet on the relay. It gives nothing away about the code.
static func room(code: PackedByteArray) -> String:
	return _derive(code, "cyberdino room").slice(0, 16).hex_encode()


func _init(code: PackedByteArray, is_host: bool, host_hello: PackedByteArray, guest_hello: PackedByteArray) -> void:
	var session := _hmac(_derive(code, "cyberdino session"), host_hello + guest_hello)
	var mine := "host" if is_host else "guest"
	var theirs := "guest" if is_host else "host"
	_send_key = _derive(session, mine + " key")
	_send_mac = _derive(session, mine + " mac")
	_open_key = _derive(session, theirs + " key")
	_open_mac = _derive(session, theirs + " mac")


func seal(plain: PackedByteArray) -> PackedByteArray:
	var padding := 16 - plain.size() % 16
	var padded := plain.duplicate()
	for i in padding:
		padded.append(padding)
	var iv := Crypto.new().generate_random_bytes(IV_BYTES)
	var aes := AESContext.new()
	aes.start(AESContext.MODE_CBC_ENCRYPT, _send_key, iv)
	var body := iv + aes.update(padded)
	aes.finish()
	var sealed := body + _sign(_send_mac, _sent, body)
	_sent += 1
	return sealed


# The message inside, or empty if it isn't genuine and next in order. Drop the
# connection in that case.
func open(sealed: PackedByteArray) -> PackedByteArray:
	var size := sealed.size() - MAC_BYTES
	if size < IV_BYTES + 16 or size % 16 != 0:
		return PackedByteArray()
	var body := sealed.slice(0, size)
	if not Crypto.new().constant_time_compare(_sign(_open_mac, _opened, body), sealed.slice(size)):
		return PackedByteArray()
	_opened += 1
	var aes := AESContext.new()
	aes.start(AESContext.MODE_CBC_DECRYPT, _open_key, body.slice(0, IV_BYTES))
	var padded := aes.update(body.slice(IV_BYTES))
	aes.finish()
	return padded.slice(0, padded.size() - padded[-1])


# Signing the message's number as well stops messages being repeated or reordered.
static func _sign(key: PackedByteArray, number: int, body: PackedByteArray) -> PackedByteArray:
	var counter := PackedByteArray()
	counter.resize(8)
	counter.encode_u64(0, number)
	return _hmac(key, counter + body)


static func _derive(key: PackedByteArray, label: String) -> PackedByteArray:
	return _hmac(key, label.to_utf8_buffer())


static func _hmac(key: PackedByteArray, data: PackedByteArray) -> PackedByteArray:
	return Crypto.new().hmac_digest(HashingContext.HASH_SHA256, key, data)
