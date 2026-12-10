#! Package base:net:tls
#! TLS 1.3 TCP server listener accepting [TlsServerSession] connections.

Class is TlsServer{
	replace [String] is namespace: ['base', 'net', 'tls'];

	merge [[String]] is using: [
		['base', 'net', Socket],
		['base', 'net', 'tls', TlsServerSession],
		['base', 'math', 'crypto', as Pem()],
		['base', 'struct', Array],
		['base', 'sys', as File()]
	];

	local Socket is listener: ();
	local Array of Array of Int is certChain: Array();
	local Array of Int is ed25519Seed: Array();
	local String is keyAlg: 'ed25519';
	local Boolean is running: false;

	## Initializes a new [TlsServer] instance.
	replace Function is init(){
		listener: Socket();
		certChain: Array();
		ed25519Seed: Array();
		keyAlg: 'ed25519';
		running: false;
	}

	## Configures the server certificate chain (DER bytes) and 32-byte Ed25519 private seed.
	Function is setCredentials(Array of Array of Int is certChain, Array of Int is ed25519Seed){
		:certChain: certChain;
		:ed25519Seed: ed25519Seed;
		keyAlg: 'ed25519';
	}

	## Configures the server certificate chain (DER bytes) and 32-byte ECDSA P-256 private scalar.
	Function is setP256Credentials(Array of Array of Int is certChain, Array of Int is p256PrivKey){
		:certChain: certChain;
		ed25519Seed: p256PrivKey;
		keyAlg: 'p256';
	}

	## Configures credentials from PEM-encoded certificate chain and PKCS#8 Ed25519 or SEC1/PKCS#8 ECDSA P-256 private key.
	Function of Boolean is loadPemCredentials(String is certPem, String is keyPem){
		local Array of Array of Int is certs: Pem:decodeBlocks(pemText: certPem, label: 'CERTIFICATE');
		if { certs:length() == 0 } then { return false; }

		local Array of Array of Int is ecKeys: Pem:decodeBlocks(pemText: keyPem, label: 'EC PRIVATE KEY');
		if { ecKeys:length() > 0 } then {
			local Array of Int is p256Key: Pem:extractP256PrivateKey(der: ecKeys:get(index: 0));
			if { p256Key:length() == 32 } then {
				certChain: certs;
				ed25519Seed: p256Key;
				keyAlg: 'p256';
				return true;
			}
		}

		local Array of Array of Int is keys: Pem:decodeBlocks(pemText: keyPem, label: 'PRIVATE KEY');
		if { keys:length() == 0 } then { return false; }
		local Array of Int is pkcs8Der: keys:get(index: 0);

		local Array of Int is p256Pkcs8: Pem:extractP256PrivateKey(der: pkcs8Der);
		if { p256Pkcs8:length() == 32 } then {
			certChain: certs;
			ed25519Seed: p256Pkcs8;
			keyAlg: 'p256';
			return true;
		}

		local Array of Int is seed: Pem:extractEd25519Seed(der: pkcs8Der);
		if { seed:length() != 32 } then { return false; }
		certChain: certs;
		ed25519Seed: seed;
		keyAlg: 'ed25519';
		return true;
	}

	## Loads PEM certificate chain from [certPath] and private key from [keyPath].
	Function of Boolean is loadPemFiles(String is certPath, String is keyPath){
		if { !File:fileExists(path: certPath) || !File:fileExists(path: keyPath) } then { return false; }
		local String is certPem: File:fileReadResult(path: certPath):unwrapOr(default: '');
		local String is keyPem: File:fileReadResult(path: keyPath):unwrapOr(default: '');
		return loadPemCredentials(certPem: certPem, keyPem: keyPem);
	}

	## Binds and listens on [host]:[port] (`port: 0` selects an ephemeral OS port).
	Function of Boolean is listen(String is host: '0.0.0.0', Int is port: 443, Int is backlog: 128){
		listener: Socket():listen(host: host, port: port, backlog: backlog);
		if { !listener:isOpen() } then { return false; }
		running: true;
		return true;
	}

	## Computes/returns local port (`Int`).
	Function of Int is localPort(){
		return listener:localPort();
	}

	## Performs poll ([timeoutMs]), returning `true` on success.
	Function of Boolean is poll(Int is timeoutMs: 0){
		return listener:poll(mode: 1, timeoutMs: timeoutMs);
	}

	## Accepts one TCP client and performs the TLS 1.3 server handshake.
	Function of TlsServerSession is accept(Int is timeoutMs: 15000){
		local TlsServerSession is sess: ();
		if { !running } then { return sess; }
		local Socket is client: listener:accept();
		if { !client:isOpen() } then { return sess; }
		sess:acceptHandshake(clientSocket: client, certChain: certChain, ed25519Seed: ed25519Seed, timeoutMs: timeoutMs, keyAlg: keyAlg);
		return sess;
	}

	## Executes close.
	Function is close(){
		running: false;
		listener:close();
	}

	## Returns `true` when is open.
	Function of Boolean is isOpen(){
		return running && listener:isOpen();
	}
}
