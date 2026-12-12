#! Package specdraw:model
#! Standard 256-color + transparent basic palette and drag-payload codec.

## Generates the basic 256-color + transparent palette and encodes/decodes color drag payloads.
Class is ColorPalette{
	replace [String] is namespace: ['specdraw', 'model'];

	merge [[String]] is using: [
		['base', 'struct', Array]
	];

	## Returns the `"basic"` palette: transparent (`0x00000000`) followed by the standard 256 colors (16 + 216 cube + 24 grays).
	held Function of Array of Int is basicColors(){
		local Array of Int is out: Array();
		# 1. Transparent
		out:add(item: 0);
		# 2. Standard 16 VGA colors
		out:add(item: 0xFF000000);
		out:add(item: 0xFF800000);
		out:add(item: 0xFF008000);
		out:add(item: 0xFF808000);
		out:add(item: 0xFF000080);
		out:add(item: 0xFF800080);
		out:add(item: 0xFF008080);
		out:add(item: 0xFFC0C0C0);
		out:add(item: 0xFF808080);
		out:add(item: 0xFFFF0000);
		out:add(item: 0xFF00FF00);
		out:add(item: 0xFFFFFF00);
		out:add(item: 0xFF0000FF);
		out:add(item: 0xFFFF00FF);
		out:add(item: 0xFF00FFFF);
		out:add(item: 0xFFFFFFFF);
		# 3. 6x6x6 RGB cube (216 colors)
		local Int is ri: 0;
		while { ri < 6 } {
			local Int is r: ri * 51;
			local Int is gi: 0;
			while { gi < 6 } {
				local Int is g: gi * 51;
				local Int is bi: 0;
				while { bi < 6 } {
					local Int is b: bi * 51;
					out:add(item: (255 << 24) | (r << 16) | (g << 8) | b);
					bi: bi + 1;
				}
				gi: gi + 1;
			}
			ri: ri + 1;
		}
		# 4. 24-step grayscale ramp
		local Int is k: 0;
		while { k < 24 } {
			local Int is v: 8 + k * 10;
			out:add(item: (255 << 24) | (v << 16) | (v << 8) | v);
			k: k + 1;
		}
		return out;
	}

	## Encodes an ARGB color integer into a drag-and-drop payload string.
	held Function of String is encodePayload(Int is argb){
		return "color:{{argb}}";
	}

	## Parses a drag-and-drop color [payload] string, returning [fallback] if invalid.
	held Function of Int is decodePayload(String is payload, Int is fallback){
		if { !payload:startsWith(prefix: 'color:') } then { return fallback; }
		local String is raw: payload:substring(start: 6, end: payload:length()):trim();
		if { raw:length() == 0 } then { return fallback; }
		local Boolean is neg: false;
		local Int is idx: 0;
		if { raw:charAt(index: 0) == '-' } then {
			neg: true;
			idx: 1;
		}
		if { idx >= raw:length() } then { return fallback; }
		local Int is acc: 0;
		while { idx < raw:length() } {
			local Int is code: raw:charCodeAt(index: idx);
			if { code < 48 || code > 57 } then { return fallback; }
			acc: acc * 10 + (code - 48);
			idx: idx + 1;
		}
		return if({ neg }, { -acc }, { acc });
	}
}
