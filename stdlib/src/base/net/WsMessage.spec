#! Package base:net
#! Value object representing a received or outbound RFC 6455 WebSocket message.

Class is WsMessage{
	replace [String] is namespace: ['base', 'net'];

	merge [[String]] is using: [
		['base', 'net', WsOpcode],
		['base', 'struct', List]
	];

	WsOpcode is kind: WsOpcode:TEXT;
	String is text: '';
	List of Byte is binary;
	Int is closeCode: 1000;
	String is closeReason: '';

	## Initializes a new [WsMessage] instance.
	replace Function is init(
		WsOpcode is kind: WsOpcode:TEXT,
		String is text: '',
		Int is closeCode: 1000,
		String is closeReason: ''
	){
		:kind: kind;
		:text: text;
		local [Byte] is emptyBin;
		binary: emptyBin;
		:closeCode: closeCode;
		:closeReason: closeReason;
	}

	## Returns `true` when this message is a UTF-8 text message.
	Function of Boolean is isText(){
		return kind == WsOpcode:TEXT;
	}

	## Returns `true` when this message is a binary message.
	Function of Boolean is isBinary(){
		return kind == WsOpcode:BINARY;
	}

	## Returns `true` when this message signals connection close or EOF.
	Function of Boolean is isClose(){
		return kind == WsOpcode:CLOSE;
	}

	## Constructs a text [WsMessage].
	held Function of WsMessage is fromText(String is text){
		return WsMessage(kind: WsOpcode:TEXT, text: text);
	}

	## Constructs a binary [WsMessage].
	held Function of WsMessage is fromBinary(List of Byte is data){
		local WsMessage is m: (kind: WsOpcode:BINARY);
		m:binary: data;
		return m;
	}

	## Constructs a close [WsMessage] with [code] and [reason].
	held Function of WsMessage is fromClose(Int is code: 1000, String is reason: ''){
		return WsMessage(kind: WsOpcode:CLOSE, closeCode: code, closeReason: reason);
	}
}
