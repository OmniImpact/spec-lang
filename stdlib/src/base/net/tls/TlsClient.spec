#! Package base:net:tls
#! Pure-Spec TLS 1.3 client (RFC 8446) over base:net:Socket.
#! Negotiates TLS_AES_128_GCM_SHA256 (0x1301) or TLS_CHACHA20_POLY1305_SHA256 (0x1303)
#! with X25519 key exchange, OS CSPRNG, and X.509 certificate chain verification.

Class of ITransport is TlsClient{
	replace [String] is namespace: ['base', 'net', 'tls'];

	merge [[String]] is using: [
		['base', 'core', [Result, SpecError]],
		['base', 'net', [ITransport, NetError, Socket]],
		['base', 'net', 'tls', TlsError],
		['base', 'net', 'tls', as TlsVerifier()],
		['base', 'math', 'crypto', as Sha256()],
		['base', 'math', 'crypto', as X25519()],
		['base', 'math', 'crypto', as ChaCha20Poly1305()],
		['base', 'math', 'crypto', as Aes128Gcm()],
		['base', 'struct', Array],
		['base', 'struct', List],
		['base', 'sys', as Mem()]
	];

	local Socket is sock: ();
	local Boolean is connected: false;
	local String is lastErr: '';
	local TlsError is lastKind: TlsError:CONNECT_FAILED;

	## Private plumbing: the failure sites deep in the handshake set
	## the message and its phase kind; the public face delivers the
	## currency at the call boundary. The state never outlives the call.
	local Function is setFail(TlsError is kind, String is msg){
		lastErr: msg;
		lastKind: kind;
	}
	local Int is cipherSuite: 0;

	local List of Byte is rxBuf;
	local Int is rxPos: 0;
	local List of Byte is plainBuf;
	local Int is plainPos: 0;

	## Initializes a new [TlsClient] instance.
	replace Function is init(){
		local [Byte] is emptyRx;
		rxBuf: emptyRx;
		local [Byte] is emptyPlain;
		plainBuf: emptyPlain;
	}

	local Array of Int is cAppKey: Array();
	local Array of Int is cAppIv: Array();
	local Int is cAppSeq: 0;

	local Array of Int is sAppKey: Array();
	local Array of Int is sAppIv: Array();
	local Int is sAppSeq: 0;

	## Returns `true` when is connected.
	Function of Boolean is isConnected(){
		return connected;
	}

	local Function is appendBytes(Array of Int is dst, Array of Int is src){
		local Int is i: 0;
		while { i < src:length() } {
			dst:add(item: src:get(index: i, default: 0) & 255);
			i: i + 1;
		}
	}

	local Function is appendStrBytes(Array of Int is dst, String is s){
		local Int is i: 0;
		while { i < s:byteLength() } {
			dst:add(item: s:byteAt(index: i, default: 0));
			i: i + 1;
		}
	}

	local Function of Array of Int is sliceBytes(Array of Int is src, Int is start, Int is count){
		local Array of Int is out: Array();
		local Int is i: 0;
		while { i < count && (start + i) < src:length() } {
			out:add(item: src:get(index: start + i, default: 0) & 255);
			i: i + 1;
		}
		return out;
	}

	local Function of Array of Int is makeRandom32(){
		local Int is buf: Mem:alloc(bytes: 32);
		local Int is rc: Mem:randomBytes(dstAddr: buf, len: 32);
		local Array of Int is out: Array();
		local Int is i: 0;
		while { i < 32 } {
			local Int is bVal: if({ rc == 0 }, { Mem:loadByte(ptr: buf, byteOffset: i) }, { 0 });
			out:add(item: bVal);
			i: i + 1;
		}
		Mem:free(ptr: buf);
		return out;
	}

	local Function of Array of Int is makeNonce(Array of Int is iv, Int is seq){
		local Array of Int is nonce: Array();
		local Int is i: 0;
		while { i < 12 } {
			nonce:add(item: iv:get(index: i, default: 0) & 255);
			i: i + 1;
		}
		local Int is k: 0;
		while { k < 8 } {
			local Int is shift: (7 - k) * 8;
			local Int is sb: (seq >> shift) & 255;
			nonce:set(index: 4 + k, item: nonce:get(index: 4 + k, default: 0) ^ sb);
			k: k + 1;
		}
		return nonce;
	}

	local Function of Boolean is sendRawBytes(Array of Int is data){
		local [Byte] is buf;
		local Int is i: 0;
		while { i < data:length() } {
			buf:push((data:get(index: i, default: 0) & 255) as Byte);
			i: i + 1;
		}
		local Int is sent: -1;
		local String is errMsg: '';
		match sock:sendResult(data: buf) when [
			Result:Ok: local Function(Int is n){ sent: n; },
			Result:Err: local Function(SpecError of NetError is e){ errMsg: e:description; }
		];
		if { sent < 0 } then {
			local String is failMsg: if({ errMsg != '' }, { errMsg }, { 'socket send failed' });
			setFail(kind: TlsError:SEND_FAILED, msg: failMsg);
			return false;
		}
		return true;
	}

	local Function of Boolean is ensureRxBytes(Int is needed){
		while { (rxBuf:length() - rxPos) < needed } local Function of Boolean(){
			if { rxPos >= 4096 && rxPos * 2 >= rxBuf:length() } then {
				rxBuf: rxBuf:slice(rxPos, rxBuf:length());
				rxPos: 0;
			}
			local [Byte] is chunk;
			local String is errMsg: '';
			match sock:receiveResult(maxBytes: 16384) when [
				Result:Ok: local Function(List of Byte is data){ chunk: data; },
				Result:Err: local Function(SpecError of NetError is e){ errMsg: e:description; }
			];
			if { errMsg != '' } then {
				setFail(kind: TlsError:RECV_FAILED, msg: errMsg);
				return false;
			}
			if { chunk:length() == 0 } then {
				return false;
			}
			rxBuf:appendBytes(chunk);
			return true;
		}
		return (rxBuf:length() - rxPos) >= needed;
	}

	local Function of Array of Int is readRecord(Array of Int is headerOut){
		if { !ensureRxBytes(needed: 5) } then {
			return Array();
		}
		local Int is h0: (:rxBuf:get(index: :rxPos, default: 0 as Byte) as Int) & 255;
		local Int is h1: (:rxBuf:get(index: :rxPos + 1, default: 0 as Byte) as Int) & 255;
		local Int is h2: (:rxBuf:get(index: :rxPos + 2, default: 0 as Byte) as Int) & 255;
		local Int is h3: (:rxBuf:get(index: :rxPos + 3, default: 0 as Byte) as Int) & 255;
		local Int is h4: (:rxBuf:get(index: :rxPos + 4, default: 0 as Byte) as Int) & 255;
		local Int is recLen: rxBuf:readU16BE(rxPos + 3);
		rxPos: rxPos + 5;

		if { !ensureRxBytes(needed: recLen) } then {
			return Array();
		}
		headerOut:add(item: h0);
		headerOut:add(item: h1);
		headerOut:add(item: h2);
		headerOut:add(item: h3);
		headerOut:add(item: h4);

		local Array of Int is payload: Array();
		local Int is pi: 0;
		while { pi < recLen } {
			payload:add(item: (:rxBuf:get(index: :rxPos + pi, default: 0 as Byte) as Int) & 255);
			pi: pi + 1;
		}
		rxPos: rxPos + recLen;
		return payload;
	}

	local Function of Array of Int is aeadSeal(Array of Int is key, Array of Int is nonce, Array of Int is aad, Array of Int is plaintext){
		if { cipherSuite == 4865 } then {
			return Aes128Gcm:seal(key: key, nonce: nonce, aad: aad, plaintext: plaintext);
		}
		return ChaCha20Poly1305:seal(key: key, nonce: nonce, aad: aad, plaintext: plaintext);
	}

	local Function of Array of Int is aeadOpen(
		Array of Int is key,
		Array of Int is nonce,
		Array of Int is aad,
		Array of Int is ctWithTag,
		Array of Boolean is okOut
	){
		if { cipherSuite == 4865 } then {
			return Aes128Gcm:open(key: key, nonce: nonce, aad: aad, ctWithTag: ctWithTag, okOut: okOut);
		}
		return ChaCha20Poly1305:open(key: key, nonce: nonce, aad: aad, ctWithTag: ctWithTag, okOut: okOut);
	}

	local Function of Boolean is sendEncryptedRecord(Array of Int is key, Array of Int is iv, Int is seq, Int is innerType, Array of Int is plaintext){
		local Array of Int is inner: Array();
		appendBytes(dst: inner, src: plaintext);
		inner:add(item: innerType & 255);

		local Int is encLen: inner:length() + 16;
		local Array of Int is aad: Array([23, 3, 3, (encLen >> 8) & 255, encLen & 255]);
		local Array of Int is nonce: makeNonce(iv: iv, seq: seq);
		local Array of Int is ctTag: aeadSeal(key: key, nonce: nonce, aad: aad, plaintext: inner);

		local Array of Int is rec: Array();
		appendBytes(dst: rec, src: aad);
		appendBytes(dst: rec, src: ctTag);
		return sendRawBytes(data: rec);
	}

	local Function of Array of Int is buildClientHello(String is host, Array of Int is clientPub){
		local Array of Int is body: Array();
		# legacy_version = TLS 1.2 (0x0303)
		body:add(item: 3);
		body:add(item: 3);
		# random (32 bytes)
		appendBytes(dst: body, src: makeRandom32());
		# legacy_session_id (32 bytes for middlebox compat)
		body:add(item: 32);
		appendBytes(dst: body, src: makeRandom32());
		# cipher_suites: TLS_AES_128_GCM_SHA256 (0x1301), TLS_CHACHA20_POLY1305_SHA256 (0x1303)
		body:add(item: 0);
		body:add(item: 4);
		body:add(item: 19);
		body:add(item: 1);
		body:add(item: 19);
		body:add(item: 3);
		# legacy_compression_methods: [null]
		body:add(item: 1);
		body:add(item: 0);

		# Extensions
		local Array of Int is exts: Array();

		# 1. server_name (SNI, 0x0000)
		local Int is hostLen: host:byteLength();
		local Int is sniEntryLen: hostLen + 3;
		local Int is sniExtLen: sniEntryLen + 2;
		exts:add(item: 0);
		exts:add(item: 0);
		exts:add(item: (sniExtLen >> 8) & 255);
		exts:add(item: sniExtLen & 255);
		exts:add(item: (sniEntryLen >> 8) & 255);
		exts:add(item: sniEntryLen & 255);
		exts:add(item: 0);
		exts:add(item: (hostLen >> 8) & 255);
		exts:add(item: hostLen & 255);
		appendStrBytes(dst: exts, s: host);

		# 2. supported_versions (0x002b): TLS 1.3 (0x0304)
		exts:add(item: 0); exts:add(item: 43);
		exts:add(item: 0); exts:add(item: 3);
		exts:add(item: 2); exts:add(item: 3); exts:add(item: 4);

		# 3. supported_groups (0x000a): x25519 (0x001d)
		exts:add(item: 0); exts:add(item: 10);
		exts:add(item: 0); exts:add(item: 4);
		exts:add(item: 0); exts:add(item: 2);
		exts:add(item: 0); exts:add(item: 29);

		# 4. signature_algorithms (0x000d)
		exts:add(item: 0); exts:add(item: 13);
		exts:add(item: 0); exts:add(item: 10);
		exts:add(item: 0); exts:add(item: 8);
		exts:add(item: 4); exts:add(item: 3);  # ecdsa_secp256r1_sha256
		exts:add(item: 8); exts:add(item: 4);  # rsa_pss_rsae_sha256
		exts:add(item: 4); exts:add(item: 1);  # rsa_pkcs1_sha256
		exts:add(item: 8); exts:add(item: 7);  # ed25519

		# 5. key_share (0x0033): x25519 (0x001d) + 32-byte clientPub
		exts:add(item: 0); exts:add(item: 51);
		exts:add(item: 0); exts:add(item: 38);
		exts:add(item: 0); exts:add(item: 36);
		exts:add(item: 0); exts:add(item: 29);
		exts:add(item: 0); exts:add(item: 32);
		appendBytes(dst: exts, src: clientPub);

		body:add(item: (exts:length() >> 8) & 255);
		body:add(item: exts:length() & 255);
		appendBytes(dst: body, src: exts);

		# Handshake message header: type=1 (ClientHello), 24-bit length
		local Array of Int is hsMsg: Array([1, (body:length() >> 16) & 255, (body:length() >> 8) & 255, body:length() & 255]);
		appendBytes(dst: hsMsg, src: body);
		return hsMsg;
	}

	local Function is parseCertificateMessage(Array of Int is fullMsg, Array of Array of Int is outChain){
		if { fullMsg:length() < 8 } then { return; }
		local Int is ctxLen: fullMsg:get(index: 4, default: 0) & 255;
		local Int is pos: 5 + ctxLen;
		if { pos + 3 > fullMsg:length() } then { return; }
		local Int is listLen: (fullMsg:get(index: pos, default: 0) << 16) | (fullMsg:get(index: pos + 1, default: 0) << 8) | fullMsg:get(index: pos + 2, default: 0);
		pos: pos + 3;
		local Int is listEnd: pos + listLen;
		if { listEnd > fullMsg:length() } then { listEnd: fullMsg:length(); }
		while { pos + 3 <= listEnd } local Function of Boolean(){
			local Int is cLen: (fullMsg:get(index: pos, default: 0) << 16) | (fullMsg:get(index: pos + 1, default: 0) << 8) | fullMsg:get(index: pos + 2, default: 0);
			pos: pos + 3;
			if { pos + cLen > listEnd } then { return false; }
			outChain:add(item: sliceBytes(src: fullMsg, start: pos, count: cLen));
			pos: pos + cLen;
			if { pos + 2 > listEnd } then { return false; }
			local Int is extLen: (fullMsg:get(index: pos, default: 0) << 8) | fullMsg:get(index: pos + 1, default: 0);
			pos: pos + 2 + extLen;
			return true;
		}
	}

	## Connects to [host]:[port] over TCP and performs the TLS 1.3 handshake.
	## Internal handshake implementation: sets the failure plumbing;
	## the public face delivers the currency at the call boundary.
	local Function of Array of Int is readServerHello(){
		local Array of Int is shMsg: Array();
		local Boolean is gotSh: false;
		while { !gotSh } {
			local Array of Int is hdr: Array();
			local Array of Int is payload: readRecord(headerOut: hdr);
			if { hdr:length() < 5 } then {
				local String is failMsg: if({ lastErr != '' }, { lastErr }, { 'EOF waiting for ServerHello' });
				setFail(kind: TlsError:HANDSHAKE_FAILED, msg: failMsg);
				close();
				return Array();
			}
			local Int is rType: hdr:get(index: 0, default: 0);
			if { rType == 21 } then {
				local Int is alertDesc: payload:get(index: 1, default: 0);
				setFail(kind: TlsError:HANDSHAKE_FAILED, msg: "TLS alert during handshake (desc={{alertDesc}})");
				close();
				return Array();
			}
			if { rType == 22 && payload:length() >= 4 && payload:get(index: 0, default: 0) == 2 } then {
				local Int is mLen: (payload:get(index: 1, default: 0) << 16) | (payload:get(index: 2, default: 0) << 8) | payload:get(index: 3, default: 0);
				shMsg: sliceBytes(src: payload, start: 0, count: 4 + mLen);
				gotSh: true;
			}
		}
		return shMsg;
	}

	local Function of Boolean is readServerHandshakeFlight(
		Array of Int is sHsKey,
		Array of Int is sHsIv,
		Array of Int is sHsTraffic,
		Array of Int is transcript,
		Array of Array of Int is serverCertChain
	){
		local Int is sHsSeq: 0;
		local Array of Int is hsStream: Array();
		local Int is hsPos: 0;
		local Boolean is gotFinished: false;

		while { !gotFinished } {
			local Array of Int is hdr: Array();
			local Array of Int is payload: readRecord(headerOut: hdr);
			if { hdr:length() < 5 } then {
				setFail(kind: TlsError:HANDSHAKE_FAILED, msg: 'EOF during encrypted server handshake');
				close();
				return false;
			}
			local Int is rType: hdr:get(index: 0, default: 0);
			if { rType == 21 } then {
				setFail(kind: TlsError:HANDSHAKE_FAILED, msg: "Plaintext TLS alert during handshake (desc={{payload:get(index: 1, default: 0)}})");
				close();
				return false;
			}
			if { rType == 23 } then {
				local Array of Int is nonce: makeNonce(iv: sHsIv, seq: sHsSeq);
				sHsSeq: sHsSeq + 1;
				local Array of Boolean is okOut: Array();
				local Array of Int is inner: aeadOpen(key: sHsKey, nonce: nonce, aad: hdr, ctWithTag: payload, okOut: okOut);
				if { !okOut:get(index: 0, default: false) } then {
					setFail(kind: TlsError:HANDSHAKE_FAILED, msg: 'AEAD authentication failed on server handshake record');
					close();
					return false;
				}
				local Int is endIdx: inner:length() - 1;
				while { endIdx >= 0 && inner:get(index: endIdx, default: 0) == 0 } {
					endIdx: endIdx - 1;
				}
				if { endIdx < 0 } then {
					setFail(kind: TlsError:HANDSHAKE_FAILED, msg: 'Malformed empty TLS inner plaintext');
					close();
					return false;
				}
				local Int is innerType: inner:get(index: endIdx, default: 0);
				if { innerType == 21 } then {
					setFail(kind: TlsError:HANDSHAKE_FAILED, msg: "Encrypted TLS alert during handshake (desc={{inner:get(index: 1, default: 0)}})");
					close();
					return false;
				}
				if { innerType == 22 } then {
					local Int is pi: 0;
					while { pi < endIdx } {
						hsStream:add(item: inner:get(index: pi, default: 0));
						pi: pi + 1;
					}
					local Array of Int is hsPosRef: Array([hsPos]);
					local Array of Boolean is gotFinOut: Array([gotFinished]);
					local Boolean is okHs: processHandshakeStream(
						hsStream: hsStream, hsPosRef: hsPosRef, sHsTraffic: sHsTraffic,
						transcript: transcript, serverCertChain: serverCertChain, gotFinOut: gotFinOut
					);
					hsPos: hsPosRef:get(index: 0, default: hsPos);
					gotFinished: gotFinOut:get(index: 0, default: gotFinished);
					if { !okHs } then { return false; }
				}
			}
		}
		return true;
	}

	local Function of Boolean is processHandshakeStream(
		Array of Int is hsStream, Array of Int is hsPosRef, Array of Int is sHsTraffic,
		Array of Int is transcript, Array of Array of Int is serverCertChain, Array of Boolean is gotFinOut
	){
		local Int is hsPos: hsPosRef:get(index: 0, default: 0);
		local Boolean is gotFinished: gotFinOut:get(index: 0, default: false);
		while { !gotFinished && (hsStream:length() - hsPos) >= 4 } local Function of Boolean(){
			local Int is mType: hsStream:get(index: hsPos, default: 0);
			local Int is mLen: (hsStream:get(index: hsPos + 1, default: 0) << 16) | (hsStream:get(index: hsPos + 2, default: 0) << 8) | hsStream:get(
				index: hsPos + 3,
				default: 0
			);
			if { (hsStream:length() - hsPos) < (4 + mLen) } then {
				return false;
			}
			local Array of Int is fullMsg: sliceBytes(src: hsStream, start: hsPos, count: 4 + mLen);
			hsPos: hsPos + 4 + mLen;
			if { mType == 20 } then {
				local Array of Int is sFinKey: Sha256:hkdfExpandLabel(secret: sHsTraffic, label: 'finished', context: Array(), length: 32);
				local Array of Int is expMac: Sha256:hmac(key: sFinKey, msg: Sha256:digest(data: transcript));
				local Int is diff: 0;
				local Int is fi: 0;
				while { fi < 32 } {
					diff: diff | (expMac:get(index: fi, default: 0) ^ fullMsg:get(index: 4 + fi, default: 0));
					fi: fi + 1;
				}
				if { mLen != 32 || diff != 0 } then {
					setFail(kind: TlsError:HANDSHAKE_FAILED, msg: 'Server Finished MAC verification failed');
					close();
					return false;
				}
				appendBytes(dst: transcript, src: fullMsg);
				gotFinished: true;
				return false;
			}
			if { mType == 11 } then {
				parseCertificateMessage(fullMsg: fullMsg, outChain: serverCertChain);
			}
			appendBytes(dst: transcript, src: fullMsg);
			return true;
		}
		hsPosRef:set(index: 0, item: hsPos);
		gotFinOut:set(index: 0, item: gotFinished);
		return lastErr == '';
	}

	local Function of Array of Int is extractServerHelloKey(Array of Int is shMsg){
		local Int is pos: 4 + 2 + 32;
		local Int is sidLen: shMsg:get(index: pos, default: 0);
		pos: pos + 1 + sidLen;
		local Int is csHi: shMsg:get(index: pos, default: 0);
		local Int is csLo: shMsg:get(index: pos + 1, default: 0);
		if { csHi != 19 || (csLo != 1 && csLo != 3) } then {
			setFail(kind: TlsError:HANDSHAKE_FAILED, msg: "Server selected unsupported cipher suite ({{csHi}},{{csLo}})");
			close();
			return Array();
		}
		cipherSuite: (csHi << 8) | csLo;
		pos: pos + 3;
		local Int is extsLen: (shMsg:get(index: pos, default: 0) << 8) | shMsg:get(index: pos + 1, default: 0);
		pos: pos + 2;
		local Int is extsEnd: pos + extsLen;
		local Array of Int is serverPub: Array();
		while { pos + 4 <= extsEnd } {
			local Int is eType: (shMsg:get(index: pos, default: 0) << 8) | shMsg:get(index: pos + 1, default: 0);
			local Int is eLen: (shMsg:get(index: pos + 2, default: 0) << 8) | shMsg:get(index: pos + 3, default: 0);
			pos: pos + 4;
			if { eType == 51 && eLen >= 36 } then {
				local Int is grp: (shMsg:get(index: pos, default: 0) << 8) | shMsg:get(index: pos + 1, default: 0);
				local Int is kLen: (shMsg:get(index: pos + 2, default: 0) << 8) | shMsg:get(index: pos + 3, default: 0);
				if { grp == 29 && kLen == 32 } then {
					serverPub: sliceBytes(src: shMsg, start: pos + 4, count: 32);
				}
			}
			pos: pos + eLen;
		}
		if { serverPub:length() != 32 } then {
			setFail(kind: TlsError:HANDSHAKE_FAILED, msg: 'ServerHello missing X25519 key_share');
			close();
			return Array();
		}
		return serverPub;
	}

	Function of Boolean is connectImpl(String is host, Int is port: 443, Int is timeoutMs: 15000, Boolean is verifyCert: true){
		local String is errMsg: '';
		sock: Socket();
		match Socket():connectResult(host: host, port: port, timeoutMs: timeoutMs) when [
			Result:Ok: local Function(Socket is s){ sock: s; },
			Result:Err: local Function(SpecError of NetError is e){ errMsg: e:description; }
		];
		if { !sock:isOpen() } then {
			local String is failMsg: if({ errMsg != '' }, { errMsg }, { 'TCP connect failed to ' . host });
			setFail(kind: TlsError:CONNECT_FAILED, msg: failMsg);
			return false;
		}
		sock:setTimeout(timeoutMs: timeoutMs);

		local Array of Int is clientPriv: makeRandom32();
		local Array of Int is clientPub: X25519:publicKey(privateKey: clientPriv);
		local Array of Int is chMsg: buildClientHello(host: host, clientPub: clientPub);

		# Send ClientHello record (type 22, legacy version 0x0301)
		local Array of Int is chRec: Array([22, 3, 1, (chMsg:length() >> 8) & 255, chMsg:length() & 255]);
		appendBytes(dst: chRec, src: chMsg);
		if { !sendRawBytes(data: chRec) } then {
			close();
			return false;
		}

		local Array of Int is transcript: Array();
		appendBytes(dst: transcript, src: chMsg);

		# Read ServerHello
		local Array of Int is shMsg: readServerHello();
		if { shMsg:length() == 0 } then { return false; }

		appendBytes(dst: transcript, src: shMsg);

		local Array of Int is serverPub: extractServerHelloKey(shMsg: shMsg);
		if { serverPub:length() != 32 } then { return false; }
		local Int is keyLen: if({ cipherSuite == 4865 }, { 16 }, { 32 });

		# TLS 1.3 Handshake Key Schedule (RFC 8446 §7.1)
		local Array of Int is zeros32: Array();
		local Int is zi: 0;
		while { zi < 32 } { zeros32:add(item: 0); zi: zi + 1; }
		local Array of Int is emptyHash: Sha256:digest(data: Array());
		local Array of Int is earlySecret: Sha256:hkdfExtract(salt: zeros32, ikm: zeros32);
		local Array of Int is derived1: Sha256:deriveSecret(secret: earlySecret, label: 'derived', transcriptHash: emptyHash);
		local Array of Int is sharedSecret: X25519:scalarMult(scalar: clientPriv, uCoord: serverPub);
		local Array of Int is hsSecret: Sha256:hkdfExtract(salt: derived1, ikm: sharedSecret);

		local Array of Int is chShHash: Sha256:digest(data: transcript);
		local Array of Int is cHsTraffic: Sha256:deriveSecret(secret: hsSecret, label: 'c hs traffic', transcriptHash: chShHash);
		local Array of Int is sHsTraffic: Sha256:deriveSecret(secret: hsSecret, label: 's hs traffic', transcriptHash: chShHash);

		local Array of Int is sHsKey: Sha256:hkdfExpandLabel(secret: sHsTraffic, label: 'key', context: Array(), length: keyLen);
		local Array of Int is sHsIv: Sha256:hkdfExpandLabel(secret: sHsTraffic, label: 'iv', context: Array(), length: 12);
		local Array of Int is cHsKey: Sha256:hkdfExpandLabel(secret: cHsTraffic, label: 'key', context: Array(), length: keyLen);
		local Array of Int is cHsIv: Sha256:hkdfExpandLabel(secret: cHsTraffic, label: 'iv', context: Array(), length: 12);

		# Decrypt server encrypted handshake flight until server Finished (type 20)
		local Array of Array of Int is serverCertChain: Array();
		if { !readServerHandshakeFlight(sHsKey: sHsKey, sHsIv: sHsIv, sHsTraffic: sHsTraffic, transcript: transcript, serverCertChain: serverCertChain) } then {
			return false;
		}

		if { verifyCert } then {
			local Array of String is certErr: Array();
			if { !TlsVerifier:verifyServerChain(certChain: serverCertChain, host: host, errOut: certErr) } then {
				local String is failMsg: if({ certErr:length() > 0 }, { certErr:get(index: 0, default: 'X.509 verification failed') }, { 'X.509 verification failed' });
				setFail(kind: TlsError:CERT_VERIFY_FAILED, msg: failMsg);
				close();
				return false;
			}
		}

		# Application Traffic Key Schedule
		local Array of Int is sFinHash: Sha256:digest(data: transcript);
		local Array of Int is derived2: Sha256:deriveSecret(secret: hsSecret, label: 'derived', transcriptHash: emptyHash);
		local Array of Int is masterSecret: Sha256:hkdfExtract(salt: derived2, ikm: zeros32);
		local Array of Int is cAppTraffic: Sha256:deriveSecret(secret: masterSecret, label: 'c ap traffic', transcriptHash: sFinHash);
		local Array of Int is sAppTraffic: Sha256:deriveSecret(secret: masterSecret, label: 's ap traffic', transcriptHash: sFinHash);

		cAppKey: Sha256:hkdfExpandLabel(secret: cAppTraffic, label: 'key', context: Array(), length: keyLen);
		cAppIv: Sha256:hkdfExpandLabel(secret: cAppTraffic, label: 'iv', context: Array(), length: 12);
		cAppSeq: 0;

		sAppKey: Sha256:hkdfExpandLabel(secret: sAppTraffic, label: 'key', context: Array(), length: keyLen);
		sAppIv: Sha256:hkdfExpandLabel(secret: sAppTraffic, label: 'iv', context: Array(), length: 12);
		sAppSeq: 0;

		# Send Client Finished (encrypted with client handshake key, seq = 0)
		local Array of Int is cFinKey: Sha256:hkdfExpandLabel(secret: cHsTraffic, label: 'finished', context: Array(), length: 32);
		local Array of Int is cVerify: Sha256:hmac(key: cFinKey, msg: sFinHash);
		local Array of Int is cFinMsg: Array([20, 0, 0, 32]);
		appendBytes(dst: cFinMsg, src: cVerify);
		if { !sendEncryptedRecord(key: cHsKey, iv: cHsIv, seq: 0, innerType: 22, plaintext: cFinMsg) } then {
			close();
			return false;
		}

		connected: true;
		return true;
	}

	## Establishes the TLS session to [host], returning `Result[Boolean, TlsError]`.
	Function of Result[Boolean, TlsError] is connectResult(
		String is host,
		Int is port: 443,
		Int is timeoutMs: 15000,
		Boolean is verifyCert: true
	){
		local Boolean is ok: connectImpl(host: host, port: port, timeoutMs: timeoutMs, verifyCert: verifyCert);
		if { !ok } then {
			local String is msg: if({ lastErr != '' }, { lastErr }, { 'TLS connect failed' });
			return Result:Err(error: SpecError(kind: lastKind, description: msg));
		}
		return Result:Ok(value: true);
	}

	## Establishes the TLS session to [host], returning `true` on success.
	Function of Boolean is connect(
		String is host,
		Int is port: 443,
		Int is timeoutMs: 15000,
		Boolean is verifyCert: true
	){
		return connectResult(host: host, port: port, timeoutMs: timeoutMs, verifyCert: verifyCert):isOk();
	}

	## Sends [text] over the established TLS session, returning `Result[Boolean, TlsError]`.
	Function of Result[Boolean, TlsError] is sendStringResult(String is text){
		local Boolean is ok: sendStringImpl(text: text);
		if { !ok } then {
			local String is msg: if({ lastErr != '' }, { lastErr }, { 'TLS send failed' });
			return Result:Err(error: SpecError(kind: lastKind, description: msg));
		}
		return Result:Ok(value: true);
	}

	## Sends [text] over the established TLS session, returning `true` on success.
	Function of Boolean is sendString(String is text){
		return sendStringResult(text: text):isOk();
	}

	## Performs send string impl ([text]), returning `true` on success.
	Function of Boolean is sendStringImpl(String is text){
		if { !connected } then {
			setFail(kind: TlsError:NOT_CONNECTED, msg: 'TLS client not connected');
			return false;
		}
		local Int is totalLen: text:byteLength();
		local Int is off: 0;
		while { off < totalLen } {
			local Int is chunkLen: if({ (totalLen - off) > 16000 }, { 16000 }, { totalLen - off });
			local Array of Int is chunk: Array();
			local Int is i: 0;
			while { i < chunkLen } {
				chunk:add(item: text:byteAt(index: off + i, default: 0));
				i: i + 1;
			}
			local Boolean is ok: sendEncryptedRecord(key: cAppKey, iv: cAppIv, seq: cAppSeq, innerType: 23, plaintext: chunk);
			cAppSeq: cAppSeq + 1;
			if { !ok } then {
				return false;
			}
			off: off + chunkLen;
		}
		return true;
	}

	## Reads and decrypts all application data until close_notify or EOF.
	Function of String is recvAllString(){
		local [Byte] is out;
		if { !connected } then {
			return '';
		}
		while { true } local Function of Boolean(){
			local Array of Int is hdr: Array();
			local Array of Int is payload: readRecord(headerOut: hdr);
			if { hdr:length() < 5 } then {
				return false;
			}
			local Int is rType: hdr:get(index: 0, default: 0);
			if { rType == 21 } then {
				return false;
			}
			if { rType != 23 } then {
				return true;
			}
			local Array of Int is nonce: makeNonce(iv: sAppIv, seq: sAppSeq);
			sAppSeq: sAppSeq + 1;
			local Array of Boolean is okOut: Array();
			local Array of Int is inner: aeadOpen(key: sAppKey, nonce: nonce, aad: hdr, ctWithTag: payload, okOut: okOut);
			if { !okOut:get(index: 0, default: false) } then {
				setFail(kind: TlsError:SEND_FAILED, msg: 'AEAD authentication failed on application data');
				return false;
			}
			local Int is endIdx: inner:length() - 1;
			while { endIdx >= 0 && inner:get(index: endIdx, default: 0) == 0 } {
				endIdx: endIdx - 1;
			}
			if { endIdx < 0 } then {
				return true;
			}
			local Int is innerType: inner:get(index: endIdx, default: 0);
			if { innerType == 21 } then {
				return false;
			}
			if { innerType == 23 } then {
				local Int is i: 0;
				while { i < endIdx } {
					out:push((inner:get(index: i, default: 0) & 255) as Byte);
					i: i + 1;
				}
			}
			return true;
		}
		return out:toString();
	}

	## Sends raw bytes from [data] over the TLS session (`ITransport`), returning bytes written or `-1`.
	replace Function of Int is sendBytes(List of Byte is data){
		if { !connected } then {
			setFail(kind: TlsError:NOT_CONNECTED, msg: 'TLS client not connected');
			return -1;
		}
		local Int is totalLen: data:length();
		local Int is off: 0;
		while { off < totalLen } {
			local Int is chunkLen: if({ (totalLen - off) > 16000 }, { 16000 }, { totalLen - off });
			local Array of Int is chunk: Array();
			local Int is i: 0;
			while { i < chunkLen } {
				chunk:add(item: (data:get(index: off + i, default: 0 as Byte) as Int) & 255);
				i: i + 1;
			}
			local Boolean is ok: sendEncryptedRecord(key: cAppKey, iv: cAppIv, seq: cAppSeq, innerType: 23, plaintext: chunk);
			cAppSeq: cAppSeq + 1;
			if { !ok } then { return -1; }
			off: off + chunkLen;
		}
		return totalLen;
	}

	## Sends UTF-8 [text] over the TLS session (`ITransport`), returning bytes written or `-1`.
	replace Function of Int is sendText(String is text){
		if { !sendStringImpl(text: text) } then { return -1; }
		return text:byteLength();
	}

	local Function of Boolean is refillPlaintext(){
		if { !connected } then { return false; }
		while { true } local Function of Boolean(){
			local Array of Int is hdr: Array();
			local Array of Int is payload: readRecord(headerOut: hdr);
			if { hdr:length() < 5 } then {
				connected: false;
				return false;
			}
			local Int is rType: hdr:get(index: 0, default: 0);
			if { rType == 21 } then {
				connected: false;
				return false;
			}
			if { rType != 23 } then {
				return true;
			}
			local Array of Int is nonce: makeNonce(iv: sAppIv, seq: sAppSeq);
			sAppSeq: sAppSeq + 1;
			local Array of Boolean is okOut: Array();
			local Array of Int is inner: aeadOpen(key: sAppKey, nonce: nonce, aad: hdr, ctWithTag: payload, okOut: okOut);
			if { !okOut:get(index: 0, default: false) } then {
				setFail(kind: TlsError:RECV_FAILED, msg: 'AEAD authentication failed on application data');
				connected: false;
				return false;
			}
			local Int is endIdx: inner:length() - 1;
			while { endIdx >= 0 && inner:get(index: endIdx, default: 0) == 0 } {
				endIdx: endIdx - 1;
			}
			if { endIdx < 0 } then { return true; }
			local Int is innerType: inner:get(index: endIdx, default: 0);
			if { innerType == 21 } then {
				connected: false;
				return false;
			}
			if { innerType == 23 && endIdx > 0 } then {
				local Int is i: 0;
				while { i < endIdx } {
					plainBuf:push((inner:get(index: i, default: 0) & 255) as Byte);
					i: i + 1;
				}
				return false;
			}
			return true;
		}
		return (plainBuf:length() - plainPos) > 0;
	}

	## Receives up to [maxBytes] of decrypted application data (`ITransport`).
	replace Function of List of Byte is recvBytes(Int is maxBytes){
		local [Byte] is out;
		if { maxBytes <= 0 } then { return out; }
		if { (plainBuf:length() - plainPos) == 0 } then {
			if { !refillPlaintext() } then { return out; }
		}
		local Int is avail: plainBuf:length() - plainPos;
		local Int is take: if({ avail < maxBytes }, { avail }, { maxBytes });
		local Int is i: 0;
		while { i < take } {
			out:push(plainBuf:get(index: plainPos + i, default: 0 as Byte));
			i: i + 1;
		}
		plainPos: plainPos + take;
		if { plainPos >= plainBuf:length() } then {
			local [Byte] is emptyP;
			plainBuf: emptyP;
			plainPos: 0;
		} else {
			if { plainPos >= 4096 && plainPos * 2 >= plainBuf:length() } then {
				plainBuf: plainBuf:slice(plainPos, plainBuf:length());
				plainPos: 0;
			}
		}
		return out;
	}

	## Returns `true` if decrypted or encrypted bytes are ready to read (`ITransport`).
	replace Function of Boolean is pollRead(Int is timeoutMs){
		if { (plainBuf:length() - plainPos) > 0 || (rxBuf:length() - rxPos) > 0 } then {
			return true;
		}
		if { !connected } then { return false; }
		return sock:poll(mode: 1, timeoutMs: timeoutMs);
	}

	## Configures the underlying socket I/O timeout (`ITransport`).
	replace Function of Boolean is setReadTimeout(Int is timeoutMs){
		return sock:setTimeout(timeoutMs: timeoutMs);
	}

	## Returns `true` while the TLS session is open (`ITransport`).
	replace Function of Boolean is isOpen(){
		return connected && sock:isOpen();
	}

	## Executes close.
	replace Function is close(){
		connected: false;
		sock:close();
	}
}
