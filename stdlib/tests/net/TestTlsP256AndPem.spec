#! specunit: suite

Class of SpecUnitTest is TestTlsP256AndPem{
	merge [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope]],
		['specunit', as Assert()],
		['base', 'core', SpecError],
		['base', 'math', 'crypto', as CryptoRandom()],
		['base', 'math', 'crypto', as P256()],
		['base', 'math', 'crypto', as Pem()],
		['base', 'math', 'crypto', as Sha256()],
		['base', 'net', [HttpRequest, HttpResponse, HttpServer]],
		['base', 'net', 'tls', TlsClient],
		['base', 'struct', Array],
		['base', 'sys', 'thread', ThreadScope]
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

	## Verifies P-256 generator multiplication (d=1 -> G), ECDSA raw/DER sign & verify, and tamper rejection.
	Function is testP256KeyGenSignAndVerify(){
		local Array of Int is d1: Array([
			0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0,
			0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1
		]);
		local Array of Int is pub1: P256:publicKey(privKey: d1);
		Assert:areEqualInt(65, pub1:length());
		Assert:areEqualInt(4, pub1:get(index: 0, default: 0));
		local String is pubHex: Sha256:toHex(bytes: pub1);
		Assert:isTrue(pubHex:startsWith(prefix: '046b17d1f2e12c4247f8bce6e563a440f277037d812deb33a0f4a13945d898c296'));
		Assert:isTrue(pubHex:endsWith(suffix: '4fe342e2fe1a7f9b8ee7eb4a7c0f9e162bce33576b315ececbb6406837bf51f5'));

		local Array of Int is priv: CryptoRandom:bytes(count: 32);
		local Array of Int is pub: P256:publicKey(privKey: priv);
		local Array of Int is msg: strBytes(s: 'TLS 1.3 P-256 CertificateVerify payload');

		local Array of Int is derSig: P256:signDer(privKey: priv, msg: msg);
		Assert:isTrue(derSig:length() >= 68);
		Assert:isTrue(P256:verifyDer(pubKey: pub, msg: msg, derSig: derSig));

		local Array of Int is badMsg: strBytes(s: 'TLS 1.3 P-256 CertificateVerify TAMPERED');
		Assert:isTrue(!P256:verifyDer(pubKey: pub, msg: badMsg, derSig: derSig));
	}

	## Verifies SEC1 EC PRIVATE KEY PEM parsing and end-to-end HTTPS TLS 1.3 with ECDSA P-256.
	Function is testHttpsServerWithP256Pem(){
		local Array of Int is privKey: Array([
			21, 32, 43, 54, 65, 76, 87, 98, 109, 110, 121, 132, 143, 154, 165, 176,
			187, 198, 209, 220, 231, 242, 13, 24, 35, 46, 57, 68, 79, 90, 101, 112
		]);
		# Build minimal SEC1 ECPrivateKey DER: SEQUENCE { INTEGER 1, OCTET STRING (32 bytes) }
		local Array of Int is sec1Der: Array([48, 39, 2, 1, 1, 4, 32]);
		local Int is i: 0;
		while { i < 32 } {
			sec1Der:add(item: privKey:get(index: i, default: 0));
			i: i + 1;
		}
		local Array of Int is extracted: Pem:extractP256PrivateKey(der: sec1Der);
		Assert:areEqualInt(32, extracted:length());
		Assert:areEqualInt(21, extracted:get(index: 0, default: 0));
		Assert:areEqualInt(112, extracted:get(index: 31, default: 0));

		local String is certB64: Pem:base64Encode(data: Array([48, 3, 2, 1, 1]));
		local String is keyB64: Pem:base64Encode(data: sec1Der);
		local String is certPem: "-----BEGIN CERTIFICATE-----\n{{certB64}}\n-----END CERTIFICATE-----\n";
		local String is keyPem: "-----BEGIN EC PRIVATE KEY-----\n{{keyB64}}\n-----END EC PRIVATE KEY-----\n";

		local HttpServer is srv: (timeoutMs: 10000);
		srv:get(path: '/p256', handler: local Function of HttpResponse(HttpRequest is _req){
			return HttpResponse:ok(body: 'p256-tls-ok');
		});
		Assert:isTrue(srv:listenTlsPem(host: '127.0.0.1', port: 0, certPem: certPem, keyPem: keyPem));
		local Int is port: srv:localPort();

		local >>String<< is gotQ: ();
		local >>HttpServer<< is srvQ: ();
		srvQ:push(item: srv);

		ThreadScope:open(
			onError: local Function of Boolean(SpecError is _e){ return false; },
			body: local Function(ThreadScope is scope){
				scope:spawn(task: local Function(){
					srvQ:pop(default: HttpServer()):serveOne();
				});
				scope:spawn(task: local Function(){
					local TlsClient is cli: ();
					if { cli:connect(host: '127.0.0.1', port: port, timeoutMs: 10000, verifyCert: false) } then {
						cli:sendString(text: "GET /p256 HTTP/1.1\r\nHost: localhost\r\nConnection: close\r\n\r\n");
						gotQ:push(item: cli:recvAllString());
						cli:close();
					}
				});
			}
		);
		srv:stop();

		Assert:isTrue(gotQ:pop(default: ''):contains(needle: 'p256-tls-ok'));
	}
}
