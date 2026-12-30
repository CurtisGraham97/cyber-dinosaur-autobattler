class_name HostedGame
extends RefCounted
# An online game as run on the host's PC: HostGame for 1v1 battles and CoopGame for the
# campaign. NetSession passes it messages and carries its replies. Side 0 is the host and
# side 1 the guest. It knows nothing about connections.

signal outgoing(side: int, message: Dictionary)

# The guest has lost connection and may come back.
var paused := false


func begin() -> void:
	pass


# Handle a message from a player. `side` is who really sent it, never what it claims.
func receive(_side: int, _message: Dictionary) -> void:
	pass


func tick(_delta: float) -> void:
	pass


# own_fault is false when the host's connection was the one that failed.
func guest_dropped(_own_fault := true) -> void:
	pass


# Bring a returning guest up to date.
func guest_returned() -> void:
	pass


func _notice(side: int, code: String) -> void:
	outgoing.emit(side, {"type": "notice", "code": code})
