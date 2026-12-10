#! Package base:math:crypto
#! Base64 and PEM block decoder for X.509 certificates and PKCS#8 Ed25519 private keys.

Class is Pem{
	replace [String] is namespace: ['base', 'math', 'crypto'];

	merge [[String]] is using: [
		['base', 'struct', Array]
	];

	local Function of Int is b64Val(Int is ch){
		if { ch >= 65 && ch <= 90 } then { return ch - 65; }
		if { ch >= 97 && ch <= 122 } then { return ch - 97 + 26; }
		if { ch >= 48 && ch <= 57 } then { return ch - 48 + 52; }
		if { ch == 43 } then { return 62; }
		if { ch == 47 } then { return 63; }
		return -1;
	}

	## Encodes raw bytes (`0..255`) into standard Base64 text.
	Function of String is base64Encode(Array of Int is data){
		local String is alpha: 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/';
		local Array of String is outParts: Array();
		local Int is n: data:length();
		local Int is i: 0;
		while { i < n } {
			local Int is b0: data:get(index: i, default: 0) & 255;
			local Boolean is has1: (i + 1) < n;
			local Boolean is has2: (i + 2) < n;
			local Int is b1: if({ has1 }, { data:get(index: i + 1, default: 0) & 255 }, { 0 });
			local Int is b2: if({ has2 }, { data:get(index: i + 2, default: 0) & 255 }, { 0 });
			local Int is triple: (b0 << 16) | (b1 << 8) | b2;
			local Int is c0: (triple >> 18) & 63;
			local Int is c1: (triple >> 12) & 63;
			local Int is c2: (triple >> 6) & 63;
			local Int is c3: triple & 63;
			local String is ch0: alpha:substring(start: c0, end: c0 + 1);
			local String is ch1: alpha:substring(start: c1, end: c1 + 1);
			local String is ch2: if({ has1 }, { alpha:substring(start: c2, end: c2 + 1) }, { '=' });
			local String is ch3: if({ has2 }, { alpha:substring(start: c3, end: c3 + 1) }, { '=' });
			outParts:add(item: "{{ch0}}{{ch1}}{{ch2}}{{ch3}}");
			i: i + 3;
		}
		return outParts:join(separator: '');
	}

	## Decodes standard Base64 text (ignoring whitespace) into raw byte values (`0..255`).
	Function of Array of Int is base64Decode(String is text){
		local Array of Int is out: Array();
		local Int is n: text:byteLength();
		local Int is acc: 0;
		local Int is bits: 0;
		local Int is i: 0;
		while { i < n } {
			local Int is ch: text:byteAt(index: i, default: 0);
			if { ch == 61 } then {
				i: n;
			} else {
				local Int is v: b64Val(ch: ch);
				if { v >= 0 } then {
					acc: (acc << 6) | v;
					bits: bits + 6;
					if { bits >= 8 } then {
						bits: bits - 8;
						out:add(item: (acc >> bits) & 255);
					}
				}
				i: i + 1;
			}
		}
		return out;
	}

	## Extracts all PEM blocks matching `-----BEGIN [label]-----` ... `-----END [label]-----`
	## and returns each block's decoded DER bytes.
	Function of Array of Array of Int is decodeBlocks(String is pemText, String is label){
		local Array of Array of Int is blocks: Array();
		local String is beginMark: "-----BEGIN {{label}}-----";
		local String is endMark: "-----END {{label}}-----";
		local Int is pos: 0;
		local Int is n: pemText:length();
		while { pos < n } {
			local Int is bIdx: pemText:indexOfFrom(search: beginMark, from: pos, default: -1);
			if { bIdx < 0 } then { return blocks; }
			local Int is bodyStart: bIdx + beginMark:length();
			local Int is eIdx: pemText:indexOfFrom(search: endMark, from: bodyStart, default: -1);
			if { eIdx < 0 } then { return blocks; }
			local String is b64: pemText:substring(start: bodyStart, end: eIdx);
			blocks:add(item: base64Decode(text: b64));
			pos: eIdx + endMark:length();
		}
		return blocks;
	}

	## Extracts a 32-byte Ed25519 private key seed from a PKCS#8 DER or PEM key
	## (OID 1.3.101.112 -> ends with 0x04 0x20 <32-byte seed>). Returns empty Array on error.
	Function of Array of Int is extractEd25519Seed(Array of Int is der){
		local Int is n: der:length();
		if { n == 32 } then { return der; }
		if { n < 34 } then { return Array(); }
		# Scan for inner OCTET STRING header 0x04 0x20 followed by 32 bytes at the end
		local Int is start: n - 34;
		if { der:get(index: start, default: 0) == 4 && der:get(index: start + 1, default: 0) == 32 } then {
			local Array of Int is seed: Array();
			local Int is i: 0;
			while { i < 32 } {
				seed:add(item: der:get(index: start + 2 + i, default: 0) & 255);
				i: i + 1;
			}
			return seed;
		}
		return Array();
	}

	## Extracts a 32-byte ECDSA P-256 private scalar from a SEC1 (`EC PRIVATE KEY`) or
	## PKCS#8 (`PRIVATE KEY`) DER structure. Returns empty Array on error.
	Function of Array of Int is extractP256PrivateKey(Array of Int is der){
		local Int is n: der:length();
		if { n == 32 } then { return der; }
		if { n < 36 } then { return Array(); }
		# Scan for SEC1 ECPrivateKey pattern: INTEGER 1 (0x02 0x01 0x01) followed by OCTET STRING len 32 (0x04 0x20)
		local Int is i: 0;
		while { i + 37 <= n } {
			if { der:get(index: i, default: 0) == 2 &&
				der:get(index: i + 1, default: 0) == 1 &&
				der:get(index: i + 2, default: 0) == 1 &&
				der:get(index: i + 3, default: 0) == 4 &&
				der:get(index: i + 4, default: 0) == 32 } then {
				local Array of Int is priv: Array();
				local Int is j: 0;
				while { j < 32 } {
					priv:add(item: der:get(index: i + 5 + j, default: 0) & 255);
					j: j + 1;
				}
				return priv;
			}
			i: i + 1;
		}
		return Array();
	}
}
