#! Package base:math:crypto
#! RFC 4648 Section 5 Base64URL encoder and decoder (unpadded, `-` and `_` alphabet).

Class is Base64Url{
	replace [String] is namespace: ['base', 'math', 'crypto'];

	merge [[String]] is using: [
		['base', 'struct', [Array, List]]
	];

	local Function of Int is decodeChar(Int is ch){
		if { ch >= 65 && ch <= 90 } then { return ch - 65; }
		if { ch >= 97 && ch <= 122 } then { return ch - 97 + 26; }
		if { ch >= 48 && ch <= 57 } then { return ch - 48 + 52; }
		if { ch == 45 || ch == 43 } then { return 62; }
		if { ch == 95 || ch == 47 } then { return 63; }
		return -1;
	}

	## Encodes raw bytes (`0..255`) into unpadded Base64URL text.
	Function of String is encode(Array of Int is data){
		local String is alpha: 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_';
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
			if { has2 } then {
				local String is ch2: alpha:substring(start: c2, end: c2 + 1);
				local String is ch3: alpha:substring(start: c3, end: c3 + 1);
				outParts:add(item: "{{ch0}}{{ch1}}{{ch2}}{{ch3}}");
			} else {
				if { has1 } then {
					local String is ch2: alpha:substring(start: c2, end: c2 + 1);
					outParts:add(item: "{{ch0}}{{ch1}}{{ch2}}");
				} else {
					outParts:add(item: "{{ch0}}{{ch1}}");
				}
			}
			i: i + 3;
		}
		return outParts:join(separator: '');
	}

	## Encodes UTF-8 bytes of [text] into unpadded Base64URL text.
	Function of String is encodeString(String is text){
		local Array of Int is data: Array();
		local Int is i: 0;
		while { i < text:byteLength() } {
			data:add(item: text:byteAt(index: i, default: 0) & 255);
			i: i + 1;
		}
		return encode(data: data);
	}

	## Decodes Base64URL (or standard Base64) text into raw byte values (`0..255`).
	Function of Array of Int is decode(String is text){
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
				local Int is v: decodeChar(ch: ch);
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

	## Decodes Base64URL text into a UTF-8 String.
	Function of String is decodeString(String is text){
		local Array of Int is raw: decode(text: text);
		local [Byte] is buf;
		local Int is i: 0;
		while { i < raw:length() } {
			buf:push((raw:get(index: i, default: 0) & 255) as Byte);
			i: i + 1;
		}
		return buf:toString();
	}
}
