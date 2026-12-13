#! Package base:scrap
#! Shared word-navigation, UTF-8 rune-stepping, clipboard, and selection helpers for `base:suit` text widgets.

Class is TextEditUtil{
	replace [String] is namespace: ['base', 'scrap'];

	merge [[String]] is using: [
		['base', 'suit', SuitClipboard]
	];

	held TextEditUtil is shared: ();

	String is clipboard: '';
	Function is osWriteClipboard: local Function(String is _text){};
	Function of String is osReadClipboard: local Function of String(){ return ''; };

	## Executes write clipboard with [text].
	Function is writeClipboard(String is text){
		clipboard: text;
		local Function is wcb: osWriteClipboard;
		wcb(text);
		local Function is swcb: SuitClipboard:shared:osWrite;
		swcb(text);
	}

	## Computes/returns read clipboard (`String`).
	Function of String is readClipboard(){
		local Function of String is rcb: osReadClipboard;
		local String is osText: rcb();
		if { osText != '' } then { return osText; }
		local Function of String is srcb: SuitClipboard:shared:osRead;
		local String is suitText: srcb();
		if { suitText != '' } then { return suitText; }
		return clipboard;
	}

	## Returns the UTF-8 byte offset of the previous code point before [bytePos],
	## clamping to `0` and skipping UTF-8 continuation bytes (`0x80..0xBF`).
	Function of Int is prevRuneBytePos(String is text, Int is bytePos){
		local Int is n: text:length();
		local Int is p: bytePos;
		if { p <= 0 } then { return 0; }
		if { p > n } then { p: n; }
		p: p - 1;
		while { p > 0 && (text:charCodeAt(index: p) & 192) == 128 } {
			p: p - 1;
		}
		return p;
	}

	## Returns the UTF-8 byte offset immediately after the code point starting at
	## [bytePos], clamping to `text:length()`.
	Function of Int is nextRuneBytePos(String is text, Int is bytePos){
		local Int is n: text:length();
		local Int is p: bytePos;
		if { p < 0 } then { return 0; }
		if { p >= n } then { return n; }
		local Int is step: text:codePointByteLen(byteIndex: p);
		if { step <= 0 } then { step: 1; }
		local Int is next: p + step;
		return if({ next > n }, { n }, { next });
	}

	## Snaps [bytePos] backward to the start of the UTF-8 code point containing it.
	Function of Int is snapToRuneStart(String is text, Int is bytePos){
		local Int is n: text:length();
		local Int is p: bytePos;
		if { p <= 0 } then { return 0; }
		if { p >= n } then { return n; }
		while { p > 0 && (text:charCodeAt(index: p) & 192) == 128 } {
			p: p - 1;
		}
		return p;
	}

	## Returns `true` when [cp] is an ASCII word character (`[A-Za-z0-9_]`).
	Function of Boolean is isWordCode(Int is cp){
		return (cp >= 48 && cp <= 57) || (cp >= 65 && cp <= 90) || (cp >= 97 && cp <= 122) || cp == 95;
	}

	## Computes/returns word left UTF-8 byte offset (`Int`) from [text], [pos].
	Function of Int is wordLeftPos(String is text, Int is pos){
		local Int is p: snapToRuneStart(text: text, bytePos: pos);
		if { p <= 0 } then { return 0; }
		local Int is prev: prevRuneBytePos(text: text, bytePos: p);
		while { p > 0 && !isWordCode(cp: text:codePointAt(byteIndex: prev, default: 0)) } {
			p: prev;
			prev: prevRuneBytePos(text: text, bytePos: p);
		}
		while { p > 0 && isWordCode(cp: text:codePointAt(byteIndex: prev, default: 0)) } {
			p: prev;
			prev: prevRuneBytePos(text: text, bytePos: p);
		}
		return p;
	}

	## Computes/returns word right UTF-8 byte offset (`Int`) from [text], [pos].
	Function of Int is wordRightPos(String is text, Int is pos){
		local Int is n: text:length();
		local Int is p: snapToRuneStart(text: text, bytePos: pos);
		if { p >= n } then { return n; }
		while { p < n && !isWordCode(cp: text:codePointAt(byteIndex: p, default: 0)) } {
			p: nextRuneBytePos(text: text, bytePos: p);
		}
		while { p < n && isWordCode(cp: text:codePointAt(byteIndex: p, default: 0)) } {
			p: nextRuneBytePos(text: text, bytePos: p);
		}
		return p;
	}

	## Computes/returns word start UTF-8 byte offset (`Int`) at [pos] in [text].
	Function of Int is wordStartAt(String is text, Int is pos){
		local Int is n: text:length();
		if { n == 0 } then { return 0; }
		local Int is p: snapToRuneStart(text: text, bytePos: pos);
		if { p >= n } then { p: prevRuneBytePos(text: text, bytePos: n); }
		local Int is cp: text:codePointAt(byteIndex: p, default: 0);
		if { !isWordCode(cp: cp) && p > 0 } then {
			local Int is prev: prevRuneBytePos(text: text, bytePos: p);
			local Int is prevCp: text:codePointAt(byteIndex: prev, default: 0);
			if { isWordCode(cp: prevCp) } then {
				p: prev;
				cp: prevCp;
			}
		}
		local Int is start: p;
		if { isWordCode(cp: cp) } then {
			local Int is prev: prevRuneBytePos(text: text, bytePos: start);
			while { start > 0 && isWordCode(cp: text:codePointAt(byteIndex: prev, default: 0)) } {
				start: prev;
				prev: prevRuneBytePos(text: text, bytePos: start);
			}
		}
		return start;
	}

	## Computes/returns word end UTF-8 byte offset (`Int`) at [pos] in [text].
	Function of Int is wordEndAt(String is text, Int is pos){
		local Int is n: text:length();
		if { n == 0 } then { return 0; }
		local Int is p: snapToRuneStart(text: text, bytePos: pos);
		if { p >= n } then { p: prevRuneBytePos(text: text, bytePos: n); }
		local Int is cp: text:codePointAt(byteIndex: p, default: 0);
		if { !isWordCode(cp: cp) && p > 0 } then {
			local Int is prev: prevRuneBytePos(text: text, bytePos: p);
			local Int is prevCp: text:codePointAt(byteIndex: prev, default: 0);
			if { isWordCode(cp: prevCp) } then {
				p: prev;
				cp: prevCp;
			}
		}
		local Int is end: nextRuneBytePos(text: text, bytePos: p);
		if { isWordCode(cp: cp) } then {
			while { end < n && isWordCode(cp: text:codePointAt(byteIndex: end, default: 0)) } {
				end: nextRuneBytePos(text: text, bytePos: end);
			}
		}
		return end;
	}
}
