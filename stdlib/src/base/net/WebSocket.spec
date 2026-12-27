#! Package base:net
#! Full RFC 6455 WebSocket client/server over [ITransport] (`ws://` and `wss://`)
#! with CSPRNG key/mask generation, fragmented message reassembly, automatic
#! Ping/Pong heartbeats, Close status codes, custom headers/subprotocols,
#! and [HttpServer] upgrade handoff.

Class is WebSocket{
	replace [String] is namespace: ['base', 'net'];

	merge [[String]] is using: [
		['base', 'math', 'crypto', as CryptoRandom()],
		['base', 'math', 'crypto', as Pem()],
		['base', 'math', 'crypto', as Sha1()],
		['base', 'net', [HttpRequest, ITransport, Socket, Url, WsMessage]],
		['base', 'net', 'tls', TlsClient],
		['base', 'struct', [Array, List]],
		['base', 'sys', as Defer()],
		['base', 'sys', SpinLock]
	];

	local ITransport is transport: Socket();
	local Boolean is isClient: true;
	local Boolean is open: false;
	local Boolean is closeSent: false;
	local Int is lastCloseCode: 1000;
	local String is lastCloseReason: '';
	local String is selectedSubprotocol: '';
	local Map of String is responseHeaders: Map();
	local List of Byte is rxBuf;
	local Int is rxPos: 0;
	local SpinLock is sendLock: ();

	## Initializes a new [WebSocket] instance.
	replace Function is init(){
		transport: Socket();
		isClient: true;
		open: false;
		closeSent: false;
		lastCloseCode: 1000;
		lastCloseReason: '';
		selectedSubprotocol: '';
		responseHeaders: Map();
		local [Byte] is emptyRx;
		rxBuf: emptyRx;
		rxPos: 0;
		sendLock: SpinLock();
	}

	## Computes the RFC 6455 `Sec-WebSocket-Accept` header value for [clientKey].
	Function of String is computeAcceptKey(String is clientKey){
		local Array of Int is hash: Sha1:digestString(text: clientKey:trim() . '258EAFA5-E914-47DA-95CA-C5AB0DC85B11');
		return Pem:base64Encode(data: hash);
	}

	## Returns the negotiated `Sec-WebSocket-Protocol` value (empty if none).
	Function of String is subprotocol(){
		return selectedSubprotocol;
	}

	## Returns the HTTP response headers received during client upgrade.
	Function of Map of String is upgradeHeaders(){
		return responseHeaders;
	}

	## Returns the RFC 6455 close status code received or sent (default `1000`).
	Function of Int is closeCode(){
		return lastCloseCode;
	}

	## Returns the UTF-8 close reason string received or sent.
	Function of String is closeReason(){
		return lastCloseReason;
	}

	local Function of Boolean is ensureRx(Int is needed){
		while { (rxBuf:length() - rxPos) < needed } {
			if { rxPos >= 4096 && rxPos * 2 >= rxBuf:length() } then {
				rxBuf: rxBuf:slice(rxPos, rxBuf:length());
				rxPos: 0;
			}
			local List of Byte is chunk: transport:recvBytes(maxBytes: 16384);
			if { chunk:length() == 0 } then {
				return false;
			}
			rxBuf:appendBytes(chunk);
		}
		return true;
	}

	local Function of Int is readByte(){
		local Int is b: (rxBuf:get(index: rxPos, default: 0 as Byte) as Int) & 255;
		rxPos: rxPos + 1;
		return b;
	}

	local Function of Boolean is performClientHandshake(
		ITransport is tr,
		String is hostHeader,
		String is requestTarget,
		Map of String is extraHeaders,
		String is subprotocol,
		Int is timeoutMs
	){
		transport: tr;
		transport:setReadTimeout(timeoutMs: timeoutMs);
		local String is wsKey: Pem:base64Encode(data: CryptoRandom:bytes(count: 16));
		local Array of String is lines: Array([
			"GET {{requestTarget}} HTTP/1.1\r\n",
			"Host: {{hostHeader}}\r\n",
			"Upgrade: websocket\r\n",
			"Connection: Upgrade\r\n",
			"Sec-WebSocket-Key: {{wsKey}}\r\n",
			"Sec-WebSocket-Version: 13\r\n"
		]);
		if { subprotocol != '' } then {
			lines:add(item: "Sec-WebSocket-Protocol: {{subprotocol}}\r\n");
		}
		local Array of String is hKeys: extraHeaders:keys();
		local Int is hi: 0;
		while { hi < hKeys:length() } {
			local String is hk: hKeys:get(index: hi, default: '');
			local String is hv: extraHeaders:get(key: hk, default: '');
			lines:add(item: "{{hk}}: {{hv}}\r\n");
			hi: hi + 1;
		}
		lines:add(item: "\r\n");

		if { transport:sendText(text: lines:join(separator: '')) < 0 } then {
			transport:close();
			return false;
		}

		local String is headRaw: '';
		local Int is sep: -1;
		local Boolean is reading: true;
		while { reading } {
			local List of Byte is chunk: transport:recvBytes(maxBytes: 4096);
			if { chunk:length() == 0 } then {
				reading: false;
			} else {
				headRaw: headRaw . chunk:toString();
				sep: headRaw:indexOf(search: "\r\n\r\n", default: -1);
				if { sep >= 0 || headRaw:byteLength() > 16384 } then {
					reading: false;
				}
			}
		}
		if { sep < 0 } then {
			transport:close();
			return false;
		}

		local String is headerBlock: headRaw:substring(start: 0, end: sep);
		local Int is extraStart: sep + 4;
		if { extraStart < headRaw:byteLength() } then {
			local Int is ei: extraStart;
			while { ei < headRaw:byteLength() } {
				rxBuf:push((headRaw:byteAt(index: ei, default: 0) & 255) as Byte);
				ei: ei + 1;
			}
		}

		local String is expectedAccept: computeAcceptKey(clientKey: wsKey);
		if { !headerBlock:contains(needle: ' 101 ') } then {
			transport:close();
			return false;
		}

		responseHeaders: Map();
		local Array of String is respLines: headerBlock:split(delimiter: "\r\n");
		local Int is ri: 1;
		while { ri < respLines:length() } {
			local String is rl: respLines:get(index: ri, default: '');
			local Int is colon: rl:indexOf(search: ':', default: -1);
			if { colon > 0 } then {
				local String is rk: rl:substring(start: 0, end: colon):trim():toLower();
				local String is rv: rl:substring(start: colon + 1, end: rl:length()):trim();
				responseHeaders:set(key: rk, value: rv);
			}
			ri: ri + 1;
		}

		local String is gotAccept: responseHeaders:get(key: 'sec-websocket-accept', default: '');
		if { gotAccept != expectedAccept } then {
			transport:close();
			return false;
		}
		selectedSubprotocol: responseHeaders:get(key: 'sec-websocket-protocol', default: '');
		isClient: true;
		open: true;
		closeSent: false;
		return true;
	}

	## Connects as a WebSocket client to a `ws://` or `wss://` [url], with optional
	## custom [headers], [subprotocol], and TLS certificate verification ([verifyTls]).
	Function of Boolean is connectUrl(
		String is url,
		Map of String is headers: Map(),
		String is subprotocol: '',
		Int is timeoutMs: 10000,
		Boolean is verifyTls: true
	){
		local Url is parsed: Url:parse(raw: url);
		if { parsed:isSecure() } then {
			local TlsClient is tls: ();
			if { !tls:connect(host: parsed:host, port: parsed:port, timeoutMs: timeoutMs, verifyCert: verifyTls) } then {
				return false;
			}
			return performClientHandshake(
				tr: tls,
				hostHeader: parsed:hostHeader(),
				requestTarget: parsed:requestTarget(),
				extraHeaders: headers,
				subprotocol: subprotocol,
				timeoutMs: timeoutMs
			);
		}
		local Socket is sock: Socket():connect(host: parsed:host, port: parsed:port, timeoutMs: timeoutMs);
		if { !sock:isOpen() } then { return false; }
		return performClientHandshake(
			tr: sock,
			hostHeader: parsed:hostHeader(),
			requestTarget: parsed:requestTarget(),
			extraHeaders: headers,
			subprotocol: subprotocol,
			timeoutMs: timeoutMs
		);
	}

	## Connects as a plain WebSocket client to `ws://[host]:[port][path]`.
	Function of Boolean is connect(String is host, Int is port: 80, String is path: '/', Int is timeoutMs: 10000){
		local Socket is sock: Socket():connect(host: host, port: port, timeoutMs: timeoutMs);
		if { !sock:isOpen() } then { return false; }
		local Map of String is emptyHdrs: Map();
		return performClientHandshake(
			tr: sock,
			hostHeader: "{{host}}:{{port}}",
			requestTarget: path,
			extraHeaders: emptyHdrs,
			subprotocol: '',
			timeoutMs: timeoutMs
		);
	}

	## Upgrades an already-parsed HTTP [req] on [transport] to a server-side WebSocket.
	Function of Boolean is upgradeFromHttp(
		ITransport is transport,
		HttpRequest is req,
		String is subprotocol: ''
	){
		:transport: transport;
		local String is clientKey: req:headers:getString(key: 'sec-websocket-key');
		if { clientKey == '' } then { return false; }
		local String is acceptVal: computeAcceptKey(clientKey: clientKey);
		local String is protoHdr: if({ subprotocol != '' }, { "Sec-WebSocket-Protocol: {{subprotocol}}\r\n" }, { '' });
		local String is resp: "HTTP/1.1 101 Switching Protocols\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Accept: {{acceptVal}}\r\n{{protoHdr}}\r\n";
		if { transport:sendText(text: resp) < 0 } then { return false; }
		selectedSubprotocol: subprotocol;
		isClient: false;
		open: true;
		closeSent: false;
		return true;
	}

	## Accepts an incoming [transport] (TCP or TLS) and performs the RFC 6455 server upgrade handshake.
	Function of Boolean is acceptTransport(ITransport is transport, Int is timeoutMs: 10000, String is subprotocol: ''){
		:transport: transport;
		transport:setReadTimeout(timeoutMs: timeoutMs);
		local List of Byte is reqBytes: transport:recvBytes(maxBytes: 4096);
		if { reqBytes:length() == 0 } then { transport:close(); return false; }
		local String is req: reqBytes:toString();
		local String is low: req:toLower();
		local Int is kIdx: low:indexOf(search: 'sec-websocket-key:', default: -1);
		if { kIdx < 0 } then { transport:close(); return false; }
		local Int is vStart: kIdx + 18;
		local Int is vEnd: req:indexOfFrom(search: "\r\n", from: vStart, default: req:length());
		local String is clientKey: req:substring(start: vStart, end: vEnd):trim();
		local String is acceptVal: computeAcceptKey(clientKey: clientKey);
		local String is protoHdr: if({ subprotocol != '' }, { "Sec-WebSocket-Protocol: {{subprotocol}}\r\n" }, { '' });
		local String is resp: "HTTP/1.1 101 Switching Protocols\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Accept: {{acceptVal}}\r\n{{protoHdr}}\r\n";
		if { transport:sendText(text: resp) < 0 } then { transport:close(); return false; }
		selectedSubprotocol: subprotocol;
		isClient: false;
		open: true;
		closeSent: false;
		return true;
	}

	## Accepts an incoming TCP [clientSocket] and performs the RFC 6455 server upgrade handshake.
	Function of Boolean is acceptHandshake(Socket is clientSocket, Int is timeoutMs: 10000){
		return acceptTransport(transport: clientSocket, timeoutMs: timeoutMs);
	}

	local Function of Boolean is sendRawFrame(Int is opcode, List of Byte is payload, Boolean is fin: true){
		sendLock:lock();
		Defer:push(action: local Function(){ sendLock:unlock(); });
		if { !open } then {
			return false;
		}
		local [Byte] is frame;
		local Int is finBit: if({ fin }, { 128 }, { 0 });
		frame:push(((finBit | (opcode & 15)) & 255) as Byte);
		local Int is pLen: payload:length();
		local Int is maskBit: if({ isClient }, { 128 }, { 0 });
		if { pLen <= 125 } then {
			frame:push(((maskBit | pLen) & 255) as Byte);
		} else {
			if { pLen <= 65535 } then {
				frame:push(((maskBit | 126) & 255) as Byte);
				frame:push(((pLen >> 8) & 255) as Byte);
				frame:push((pLen & 255) as Byte);
			} else {
				frame:push(((maskBit | 127) & 255) as Byte);
				local Int is sh: 56;
				while { sh >= 0 } {
					frame:push(((pLen >> sh) & 255) as Byte);
					sh: sh - 8;
				}
			}
		}
		if { isClient } then {
			local Array of Int is mask: CryptoRandom:bytes(count: 4);
			local Int is mi: 0;
			while { mi < 4 } {
				frame:push((mask:get(index: mi, default: 0) & 255) as Byte);
				mi: mi + 1;
			}
			local Int is i: 0;
			while { i < pLen } {
				local Int is pb: (payload:get(index: i, default: 0 as Byte) as Int) & 255;
				frame:push(((pb ^ mask:get(index: i % 4, default: 0)) & 255) as Byte);
				i: i + 1;
			}
		} else {
			frame:appendBytes(payload);
		}
		return transport:sendBytes(data: frame) >= 0;
	}

	local Function of List of Byte is strToByteList(String is text){
		local [Byte] is out;
		local Int is i: 0;
		while { i < text:byteLength() } {
			out:push((text:byteAt(index: i, default: 0) & 255) as Byte);
			i: i + 1;
		}
		return out;
	}

	## Sends a UTF-8 text WebSocket frame (opcode 0x1).
	Function of Boolean is sendText(String is text){
		return sendRawFrame(opcode: 1, payload: strToByteList(text: text));
	}

	## Sends a binary WebSocket frame (opcode 0x2).
	Function of Boolean is sendBinary(List of Byte is data){
		return sendRawFrame(opcode: 2, payload: data);
	}

	## Sends a Ping control frame (opcode 0x9) with optional [payload].
	Function of Boolean is sendPing(String is payload: ''){
		return sendRawFrame(opcode: 9, payload: strToByteList(text: payload));
	}

	## Sends a Pong control frame (opcode 0xA) with optional [payload].
	Function of Boolean is sendPong(String is payload: ''){
		return sendRawFrame(opcode: 10, payload: strToByteList(text: payload));
	}

	## Sends a Close control frame (opcode 0x8) with RFC 6455 [code] and [reason].
	Function of Boolean is sendClose(Int is code: 1000, String is reason: ''){
		if { !open || closeSent } then { return false; }
		local [Byte] is payload;
		payload:push(((code >> 8) & 255) as Byte);
		payload:push((code & 255) as Byte);
		payload:appendBytes(strToByteList(text: reason));
		lastCloseCode: code;
		lastCloseReason: reason;
		closeSent: true;
		return sendRawFrame(opcode: 8, payload: payload);
	}

	## Receives the next complete WebSocket message, transparently handling Ping/Pong
	## heartbeats, fragmented continuation frames (`FIN=0`), and Close status codes.
	Function of WsMessage is receiveMessage(){
		if { !open } then {
			return WsMessage:fromClose(code: lastCloseCode, reason: lastCloseReason);
		}
		local Int is msgOpcode: -1;
		local [Byte] is assembled;
		while { open } {
			if { !ensureRx(needed: 2) } then {
				open: false;
				return WsMessage:fromClose(code: 1006, reason: 'EOF');
			}
			local Int is b0: readByte();
			local Int is b1: readByte();
			local Boolean is fin: (b0 & 128) != 0;
			local Int is opcode: b0 & 15;
			local Boolean is masked: (b1 & 128) != 0;
			local Int is pLen: b1 & 127;
			if { pLen == 126 } then {
				if { !ensureRx(needed: 2) } then {
					open: false;
					return WsMessage:fromClose(code: 1006, reason: 'EOF');
				}
				local Int is h0: readByte();
				local Int is h1: readByte();
				pLen: (h0 << 8) | h1;
			} else {
				if { pLen == 127 } then {
					if { !ensureRx(needed: 8) } then {
						open: false;
						return WsMessage:fromClose(code: 1006, reason: 'EOF');
					}
					pLen: 0;
					local Int is ei: 0;
					while { ei < 8 } {
						pLen: (pLen << 8) | readByte();
						ei: ei + 1;
					}
				}
			}

			local Array of Int is mask: Array([0, 0, 0, 0]);
			if { masked } then {
				if { !ensureRx(needed: 4) } then {
					open: false;
					return WsMessage:fromClose(code: 1006, reason: 'EOF');
				}
				local Int is mi: 0;
				while { mi < 4 } {
					mask:set(index: mi, item: readByte());
					mi: mi + 1;
				}
			}

			if { pLen > 0 && !ensureRx(needed: pLen) } then {
				open: false;
				return WsMessage:fromClose(code: 1006, reason: 'EOF');
			}
			local [Byte] is payload;
			local Int is pi: 0;
			while { pi < pLen } {
				local Int is rawB: readByte();
				local Int is val: if({ masked }, { rawB ^ mask:get(index: pi % 4, default: 0) }, { rawB });
				payload:push((val & 255) as Byte);
				pi: pi + 1;
			}

			# Control frames (may be interleaved inside fragmented messages)
			if { opcode == 9 } then {
				sendRawFrame(opcode: 10, payload: payload);
			} else {
				if { opcode == 10 } then {
					# Unsolicited or heartbeat Pong: ignore and continue waiting.
					local Int is _pongIgnored: 0;
				} else {
					if { opcode == 8 } then {
						local Int is cCode: 1005;
						local String is cReason: '';
						if { payload:length() >= 2 } then {
							cCode: (((payload:get(index: 0, default: 0 as Byte) as Int) & 255) << 8) |
								((payload:get(index: 1, default: 0 as Byte) as Int) & 255);
							if { payload:length() > 2 } then {
								cReason: payload:slice(2, payload:length()):toString();
							}
						}
						lastCloseCode: cCode;
						lastCloseReason: cReason;
						if { !closeSent } then {
							sendClose(code: cCode, reason: cReason);
						}
						open: false;
						return WsMessage:fromClose(code: cCode, reason: cReason);
					} else {
						if { opcode != 0 } then {
							msgOpcode: opcode;
						}
						assembled:appendBytes(payload);
						if { fin } then {
							if { msgOpcode == 2 } then {
								return WsMessage:fromBinary(data: assembled);
							}
							return WsMessage:fromText(text: assembled:toString());
						}
					}
				}
			}
		}
		return WsMessage:fromClose(code: lastCloseCode, reason: lastCloseReason);
	}

	## Receives one WebSocket text/binary message as a String (returns `''` on close/EOF).
	Function of String is receiveText(){
		local WsMessage is msg: receiveMessage();
		if { msg:isClose() } then { return ''; }
		if { msg:isBinary() } then { return msg:binary:toString(); }
		return msg:text;
	}

	## Receives one WebSocket message as raw bytes (returns empty list on close/EOF).
	Function of List of Byte is receiveBinary(){
		local WsMessage is msg: receiveMessage();
		if { msg:isClose() } then {
			local [Byte] is empty;
			return empty;
		}
		if { msg:isBinary() } then { return msg:binary; }
		return strToByteList(text: msg:text);
	}

	## Polls the underlying transport for readable data within [timeoutMs] milliseconds.
	Function of Boolean is poll(Int is timeoutMs: 0){
		if { (rxBuf:length() - rxPos) > 0 } then { return true; }
		if { !open } then { return false; }
		return transport:pollRead(timeoutMs: timeoutMs);
	}

	## Sends a Close frame (if not already sent) and closes the underlying transport.
	Function is close(Int is code: 1000, String is reason: ''){
		if { open } then {
			if { !closeSent } then {
				sendClose(code: code, reason: reason);
			}
			open: false;
		}
		transport:close();
	}

	## Returns `true` when this WebSocket connection is open.
	Function of Boolean is isOpen(){
		return open && transport:isOpen();
	}
}
