#! Package base:net
#! RFC 6455 WebSocket message/control frame kinds.

Enum is WsOpcode{
	replace [String] is namespace: ['base', 'net'];

	## UTF-8 text message (opcode 0x1).
	TEXT,
	## Binary payload message (opcode 0x2).
	BINARY,
	## Control Ping frame (opcode 0x9).
	PING,
	## Control Pong frame (opcode 0xA).
	PONG,
	## Connection Close frame or transport EOF (opcode 0x8).
	CLOSE
}
