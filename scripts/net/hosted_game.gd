class_name HostedGame
extends RefCounted
# An online game as run on the host's PC: HostGame for battles and CoopGame for the campaign.
# NetSession passes it messages and carries its replies. Players are numbered from 0, which is
# the host. It knows nothing about connections.

signal outgoing(player: int, message: Dictionary)
# It can't go on with the players it has. Whoever is still there goes back to the lobby.
signal disbanded(why: String)

# Someone it can't do without has lost connection and may come back.
var paused := false


func begin() -> void:
	pass


# Handle a message from a player. `player` is who really sent it, never what it claims.
func receive(_player: int, _message: Dictionary) -> void:
	pass


func tick(_delta: float) -> void:
	pass


# own_fault is false when the host's connection was the one that failed.
func guest_dropped(_player: int, _own_fault := true) -> void:
	pass


# Bring a returning guest up to date.
func guest_returned(_player: int) -> void:
	pass


# Someone has left for good. Games for two are closed instead.
func guest_left(_player: int) -> void:
	pass


# Tell a player some news about another one.
func _notice(to: int, code: String, about: int) -> void:
	outgoing.emit(to, {"type": "notice", "code": code, "player": about})
