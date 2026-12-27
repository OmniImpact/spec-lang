#! specunit: suite

Class of SpecUnitTest is TestCryptoAndTransport{
	merge [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope]],
		['specunit', as Assert()],
		['base', 'core', Result],
		['base', 'data', as Json()],
		['base', 'math', 'crypto', CryptoError],
		['base', 'math', 'crypto', as Aes256Gcm()],
		['base', 'math', 'crypto', as Base64Url()],
		['base', 'math', 'crypto', as CryptoRandom()],
		['base', 'math', 'crypto', as Ed25519()],
		['base', 'math', 'crypto', as Jwt()],
		['base', 'math', 'crypto', as Pbkdf2()],
		['base', 'math', 'crypto', as Sha512()],
		['base', 'net', [ITransport, Socket, Url]],
		['base', 'struct', [Array, List]]
	];

	replace [Str] is testGroup: ['stdlib', 'net'];
	replace TestScope is testScope: TestScope:BEHAVIOR;

	local Function of Array of Int is strBytes(String is s){
		local Array of Int is out: Array();
		local Int is i: 0;
		while { i < s:byteLength() } {
			out:add(item: s:byteAt(index: i, default: 0) & 255);
			i: i + 1;
		}
		return out;
	}

	local Function of Array of Int is repeatByte(Int is b, Int is count){
		local Array of Int is out: Array();
		local Int is i: 0;
		while { i < count } {
			out:add(item: b & 255);
			i: i + 1;
		}
		return out;
	}

	## Verifies Base64Url round-trip and URL-safe unpadded alphabet.
	Function is testBase64Url(){
		local Array of Int is raw: Array([251, 255, 254, 240]);
		local String is enc: Base64Url:encode(data: raw);
		Assert:isTrue(cond: !enc:contains(needle: '+'), msg: 'no + in Base64Url');
		Assert:isTrue(cond: !enc:contains(needle: '/'), msg: 'no / in Base64Url');
		Assert:isTrue(cond: !enc:contains(needle: '='), msg: 'no = padding in Base64Url');
		local Array of Int is dec: Base64Url:decode(text: enc);
		Assert:areEqualInt(actual: dec:length(), expected: 4);
		Assert:areEqualInt(actual: dec:get(index: 0, default: 0), expected: 251);
		Assert:areEqualInt(actual: dec:get(index: 3, default: 0), expected: 240);

		local String is msg: 'Hello, Spec WebSocket & JWT!';
		local String is encStr: Base64Url:encodeString(text: msg);
		Assert:areEqualString(actual: Base64Url:decodeString(text: encStr), expected: msg);
	}

	## Verifies CryptoRandom CSPRNG helpers, UUIDv4 format, and constant-time equality.
	Function is testCryptoRandom(){
		local Array of Int is b1: CryptoRandom:bytes(count: 32);
		local Array of Int is b2: CryptoRandom:bytes(count: 32);
		Assert:areEqualInt(actual: b1:length(), expected: 32);
		Assert:isTrue(cond: !CryptoRandom:constantTimeEquals(a: b1, b: b2), msg: 'distinct random outputs');
		Assert:isTrue(cond: CryptoRandom:constantTimeEquals(a: b1, b: b1), msg: 'equal arrays match');

		local List of Byte is bl: CryptoRandom:byteList(count: 16);
		Assert:areEqualInt(actual: bl:length(), expected: 16);

		local String is hx: CryptoRandom:hex(byteCount: 16);
		Assert:areEqualInt(actual: hx:length(), expected: 32);

		local String is tok: CryptoRandom:base64Url(byteCount: 24);
		Assert:areEqualInt(actual: tok:length(), expected: 32);

		local String is uuid: CryptoRandom:uuidV4();
		Assert:areEqualInt(actual: uuid:length(), expected: 36);
		Assert:areEqualString(actual: uuid:substring(start: 8, end: 9), expected: '-');
		Assert:areEqualString(actual: uuid:substring(start: 14, end: 15), expected: '4');

		Assert:isTrue(cond: CryptoRandom:constantTimeEqualsStr(a: 'secret-token', b: 'secret-token'), msg: 'ct str equal');
		Assert:isTrue(cond: !CryptoRandom:constantTimeEqualsStr(a: 'secret-token', b: 'secret-tokeN'), msg: 'ct str diff');
		Assert:isTrue(cond: !CryptoRandom:constantTimeEqualsStr(a: 'short', b: 'shorter'), msg: 'ct str len diff');
	}

	## Verifies HMAC-SHA512 against RFC 4231 test case 1.
	Function is testHmacSha512(){
		local Array of Int is key: repeatByte(b: 11, count: 20);
		local Array of Int is msg: strBytes(s: 'Hi There');
		local Array of Int is mac: Sha512:hmac(key: key, msg: msg);
		local String is got: Sha512:toHex(bytes: mac);
		local String is exp: '87aa7cdea5ef619d4ff0b4241a1d6cb02379f4e2ce4ec2787ad0b30545e17cdedaa833b7d6b8a702038b274eaea3f4e4be9d914eeb61f1702e696c203a126854';
		Assert:areEqualString(actual: got, expected: exp);
	}

	## Verifies PBKDF2-HMAC-SHA256 derivation and password hashing/verification.
	Function is testPbkdf2(){
		local Array of Int is dk: Pbkdf2:derive(
			password: strBytes(s: 'password'),
			salt: strBytes(s: 'salt'),
			iterations: 1,
			dkLen: 32
		);
		local String is hex: Sha512:toHex(bytes: dk);
		Assert:areEqualString(
			actual: hex,
			expected: '120fb6cffcf8b32c43e7225256c4f837a86548c92ccc35480805987cb70be17b'
		);

		local String is stored: Pbkdf2:hashPassword(password: 'correct horse battery staple', iterations: 64);
		Assert:isTrue(cond: stored:startsWith(prefix: 'pbkdf2_sha256$64$'), msg: 'formatted hash prefix');
		Assert:isTrue(cond: Pbkdf2:verifyPassword(password: 'correct horse battery staple', encoded: stored), msg: 'valid password verifies');
		Assert:isTrue(cond: !Pbkdf2:verifyPassword(password: 'wrong password', encoded: stored), msg: 'wrong password rejected');
	}

	## Verifies AES-256-GCM against NIST SP 800-38D empty-plaintext vector and round-trip tamper check.
	Function is testAes256Gcm(){
		local Array of Int is zeroKey: repeatByte(b: 0, count: 32);
		local Array of Int is zeroIv: repeatByte(b: 0, count: 12);
		local Array of Int is ctTag: Aes256Gcm:seal(key: zeroKey, nonce: zeroIv, aad: Array(), plaintext: Array());
		Assert:areEqualString(actual: Sha512:toHex(bytes: ctTag), expected: '530f8afbc74536b9a963b4f1c4cb738b');

		local Array of Int is key: CryptoRandom:bytes(count: 32);
		local Array of Int is iv: CryptoRandom:bytes(count: 12);
		local Array of Int is aad: strBytes(s: 'header-meta');
		local Array of Int is pt: strBytes(s: 'Confidential Spec payload 1234567890');
		local Result[Array of Int, CryptoError] is sealedRes: Aes256Gcm:sealResult(key: key, nonce: iv, aad: aad, plaintext: pt);
		Assert:isTrue(cond: sealedRes:isOk(), msg: 'sealResult ok');
		local Array of Int is sealed: sealedRes:unwrapOr(default: Array());

		local Result[Array of Int, CryptoError] is openedRes: Aes256Gcm:openResult(key: key, nonce: iv, aad: aad, ctWithTag: sealed);
		Assert:isTrue(cond: openedRes:isOk(), msg: 'openResult ok');
		Assert:isTrue(cond: CryptoRandom:constantTimeEquals(a: openedRes:unwrapOr(default: Array()), b: pt), msg: 'decrypted matches plaintext');

		# Tamper with one ciphertext byte
		sealed:set(index: 0, item: sealed:get(index: 0, default: 0) ^ 1);
		local Result[Array of Int, CryptoError] is badRes: Aes256Gcm:openResult(key: key, nonce: iv, aad: aad, ctWithTag: sealed);
		Assert:isTrue(cond: badRes:isErr(), msg: 'tampered ciphertext rejected');
	}

	## Verifies JWT HS256 and EdDSA signing, verification, and exp/nbf checks.
	Function is testJwt(){
		local Map of Any is claims: (table: ['sub': 'user-42', 'role': 'admin', 'exp': Json:number(n: 2000), 'nbf': Json:number(n: 1000)]);
		local String is tok: Jwt:signHs256(claims: claims, secret: 'super-secret');

		local Result[Map of Any, CryptoError] is okRes: Jwt:verifyHs256(token: tok, secret: 'super-secret', nowEpochSec: 1500);
		Assert:isTrue(cond: okRes:isOk(), msg: 'HS256 valid token');
		local Map of Any is payload: okRes:unwrapOr(default: Map());
		Assert:areEqualString(actual: Json:getString(obj: payload, key: 'sub'), expected: 'user-42');

		local Result[Map of Any, CryptoError] is badSig: Jwt:verifyHs256(token: tok, secret: 'wrong-secret', nowEpochSec: 1500);
		Assert:isTrue(cond: badSig:isErr(), msg: 'HS256 wrong secret rejected');

		local Result[Map of Any, CryptoError] is expired: Jwt:verifyHs256(token: tok, secret: 'super-secret', nowEpochSec: 2500);
		Assert:isTrue(cond: expired:isErr(), msg: 'expired token rejected');

		local Result[Map of Any, CryptoError] is tooEarly: Jwt:verifyHs256(token: tok, secret: 'super-secret', nowEpochSec: 500);
		Assert:isTrue(cond: tooEarly:isErr(), msg: 'not-yet-valid token rejected');

		local Array of Int is seed: CryptoRandom:bytes(count: 32);
		local Array of Int is pubKey: Ed25519:publicKey(seed: seed);
		local String is edTok: Jwt:signEdDsa(claims: claims, ed25519Seed: seed);
		local Result[Map of Any, CryptoError] is edOk: Jwt:verifyEdDsa(token: edTok, ed25519PubKey: pubKey, nowEpochSec: 1500);
		Assert:isTrue(cond: edOk:isOk(), msg: 'EdDSA valid token');
		Assert:areEqualString(actual: Json:getString(obj: edOk:unwrapOr(default: Map()), key: 'role'), expected: 'admin');
	}

	## Verifies URL WS/WSS parsing, percent-encoding/decoding, and query string parsing.
	Function is testUrlUtilities(){
		local Url is u: Url:parse(raw: 'wss://chat.example.com/rooms/42?token=a%20b&lang=en+US');
		Assert:areEqualString(actual: u:scheme, expected: 'wss');
		Assert:areEqualInt(actual: u:port, expected: 443);
		Assert:isTrue(cond: u:isSecure(), msg: 'wss isSecure');
		Assert:isTrue(cond: u:isWebSocket(), msg: 'wss isWebSocket');
		Assert:areEqualString(actual: u:hostHeader(), expected: 'chat.example.com');

		local Map of String is q: u:queryParams();
		Assert:areEqualString(actual: q:get(key: 'token', default: ''), expected: 'a b');
		Assert:areEqualString(actual: q:get(key: 'lang', default: ''), expected: 'en US');

		local String is enc: Url:percentEncode(s: 'hello world/a?b=1');
		Assert:areEqualString(actual: enc, expected: 'hello%20world%2Fa%3Fb%3D1');
		Assert:areEqualString(actual: Url:percentDecode(s: enc), expected: 'hello world/a?b=1');
	}

	## Verifies ITransport polymorphism over TCP Socket loopback.
	Function is testSocketTransport(){
		local Socket is srv: Socket():listen(host: '127.0.0.1', port: 0, backlog: 4);
		Assert:isTrue(cond: srv:isOpen(), msg: 'listener open');
		local Int is port: srv:localPort();

		local Socket is cliSock: Socket():connect(host: '127.0.0.1', port: port, timeoutMs: 2000);
		Assert:isTrue(cond: cliSock:isOpen(), msg: 'client connected');
		local Socket is accSock: srv:accept();
		Assert:isTrue(cond: accSock:isOpen(), msg: 'server accepted');

		local ITransport is clientTr: cliSock;
		local ITransport is serverTr: accSock;
		Assert:isTrue(cond: clientTr:isOpen(), msg: 'clientTr open');
		Assert:areEqualInt(actual: clientTr:sendText(text: 'ping-transport'), expected: 14);
		Assert:isTrue(cond: serverTr:pollRead(timeoutMs: 1000), msg: 'serverTr readable');
		local List of Byte is got: serverTr:recvBytes(maxBytes: 64);
		Assert:areEqualString(actual: got:toString(), expected: 'ping-transport');

		clientTr:close();
		serverTr:close();
		srv:close();
	}
}
