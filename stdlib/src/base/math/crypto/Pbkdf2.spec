#! Package base:math:crypto
#! RFC 2898 PBKDF2-HMAC-SHA256 key derivation and password hashing.

Class is Pbkdf2{
	replace [String] is namespace: ['base', 'math', 'crypto'];

	merge [[String]] is using: [
		['base', 'math', 'crypto', as Base64Url()],
		['base', 'math', 'crypto', as CryptoRandom()],
		['base', 'math', 'crypto', as Sha256()],
		['base', 'struct', Array]
	];

	local Function of Array of Int is strToBytes(String is text){
		local Array of Int is out: Array();
		local Int is i: 0;
		while { i < text:byteLength() } {
			out:add(item: text:byteAt(index: i, default: 0) & 255);
			i: i + 1;
		}
		return out;
	}

	## Derives [dkLen] key bytes using PBKDF2-HMAC-SHA256 from [password] and [salt].
	Function of Array of Int is derive(Array of Int is password, Array of Int is salt, Int is iterations, Int is dkLen){
		local Array of Int is out: Array();
		if { iterations <= 0 || dkLen <= 0 } then { return out; }
		local Int is hLen: 32;
		local Int is blocks: (dkLen + hLen - 1) / hLen;
		local Int is blk: 1;
		while { blk <= blocks } {
			local Array of Int is saltBlk: Array();
			local Int is si: 0;
			while { si < salt:length() } {
				saltBlk:add(item: salt:get(index: si, default: 0) & 255);
				si: si + 1;
			}
			saltBlk:add(item: (blk >> 24) & 255);
			saltBlk:add(item: (blk >> 16) & 255);
			saltBlk:add(item: (blk >> 8) & 255);
			saltBlk:add(item: blk & 255);

			local Array of Int is u: Sha256:hmac(key: password, msg: saltBlk);
			local Array of Int is t: Array();
			local Int is k: 0;
			while { k < hLen } {
				t:add(item: u:get(index: k, default: 0) & 255);
				k: k + 1;
			}

			local Int is iter: 2;
			while { iter <= iterations } {
				u: Sha256:hmac(key: password, msg: u);
				k: 0;
				while { k < hLen } {
					t:set(index: k, item: t:get(index: k, default: 0) ^ (u:get(index: k, default: 0) & 255));
					k: k + 1;
				}
				iter: iter + 1;
			}

			k: 0;
			while { k < hLen && out:length() < dkLen } {
				out:add(item: t:get(index: k, default: 0));
				k: k + 1;
			}
			blk: blk + 1;
		}
		return out;
	}

	## Derives [dkLen] key bytes using PBKDF2-HMAC-SHA256 from UTF-8 [password] string and [salt].
	Function of Array of Int is deriveString(String is password, Array of Int is salt, Int is iterations, Int is dkLen){
		return derive(password: strToBytes(text: password), salt: salt, iterations: iterations, dkLen: dkLen);
	}

	## Hashes [password] with a random 16-byte CSPRNG salt into a self-describing string:
	## `pbkdf2_sha256$<iterations>$<salt_b64url>$<hash_b64url>`.
	Function of String is hashPassword(String is password, Int is iterations: 100000){
		local Array of Int is salt: CryptoRandom:bytes(count: 16);
		local Array of Int is dk: deriveString(password: password, salt: salt, iterations: iterations, dkLen: 32);
		local String is saltB64: Base64Url:encode(data: salt);
		local String is dkB64: Base64Url:encode(data: dk);
		return "pbkdf2_sha256${{iterations}}${{saltB64}}${{dkB64}}";
	}

	## Verifies [password] against an [encoded] string produced by [hashPassword] in constant time.
	Function of Boolean is verifyPassword(String is password, String is encoded){
		local Array of String is parts: encoded:split(delimiter: '$');
		if { parts:length() != 4 } then { return false; }
		if { parts:get(index: 0, default: '') != 'pbkdf2_sha256' } then { return false; }
		local Int is iters: parts:get(index: 1, default: '0'):parseInt(default: 0);
		if { iters <= 0 } then { return false; }
		local Array of Int is salt: Base64Url:decode(text: parts:get(index: 2, default: ''));
		local Array of Int is expected: Base64Url:decode(text: parts:get(index: 3, default: ''));
		if { salt:length() == 0 || expected:length() == 0 } then { return false; }
		local Array of Int is actual: deriveString(password: password, salt: salt, iterations: iters, dkLen: expected:length());
		return CryptoRandom:constantTimeEquals(a: actual, b: expected);
	}
}
