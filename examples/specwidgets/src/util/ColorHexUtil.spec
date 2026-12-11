#! Package specwidgets:util
#! Stateless helper for formatting and parsing ARGB8888 hex color strings.

## Converts between packed ARGB8888 integers and `#AARRGGBB` / `#RRGGBB` hex strings.
Class is ColorHexUtil{
	replace [String] is namespace: ['specwidgets', 'util'];

	## Formats [argb] as `#AARRGGBB` (or `#RRGGBB` when alpha is 255).
	Function of String is toHex(Int is argb){
		local Int is a: (argb >> 24) & 255;
		local Int is r: (argb >> 16) & 255;
		local Int is g: (argb >> 8) & 255;
		local Int is b: argb & 255;
		local String is rh: byteToHex(v: r);
		local String is gh: byteToHex(v: g);
		local String is bh: byteToHex(v: b);
		if { a == 255 } then {
			return "#{{rh}}{{gh}}{{bh}}";
		}
		local String is ah: byteToHex(v: a);
		return "#{{ah}}{{rh}}{{gh}}{{bh}}";
	}

	## Parses `#RRGGBB` or `#AARRGGBB` (leading `#` optional), returning [fallback] if invalid.
	Function of Int is parseHex(String is hex, Int is fallback){
		local String is s: hex:trim();
		if { s:startsWith(prefix: '#') } then {
			s: s:substring(start: 1, end: s:length());
		}
		if { s:length() == 6 } then {
			local Int is rgb: s:parseInt(base: 16, default: -1);
			if { rgb < 0 } then { return fallback; }
			return (255 << 24) | rgb;
		}
		if { s:length() == 8 } then {
			local Int is hi: s:substring(start: 0, end: 2):parseInt(base: 16, default: -1);
			local Int is lo: s:substring(start: 2, end: 8):parseInt(base: 16, default: -1);
			if { hi < 0 || lo < 0 } then { return fallback; }
			return (hi << 24) | lo;
		}
		return fallback;
	}

	local Function of String is byteToHex(Int is v){
		local String is digits: '0123456789ABCDEF';
		local Int is hi: (v >> 4) & 15;
		local Int is lo: v & 15;
		return digits:substring(start: hi, end: hi + 1) . digits:substring(start: lo, end: lo + 1);
	}
}
