#! Package specdraw:model
#! Standard 256-color + transparent basic palette and drag-payload codec.

## Generates the basic 256-color + transparent palette and encodes/decodes color drag payloads.
Class is ColorPalette{
	replace [String] is namespace: ['specdraw', 'model'];

	merge [[String]] is using: [
		['base', 'core', SpecError],
		['base', 'struct', [Array, Map]],
		['base', 'data', [Json, JsonNumber]],
		['specdraw', 'model', PaletteDef]
	];

	## Returns the classic 16 VGA ARGB colors used to seed new custom palettes.
	held Function of Array of Int is classic16Colors(){
		local Array of Int is out: Array();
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
		return out;
	}

	## Returns the `"basic"` palette: transparent (`0x00000000`) followed by the standard 256 colors (16 + 216 cube + 24 grays).
	held Function of Array of Int is basicColors(){
		local Array of Int is out: Array();
		# 1. Transparent
		out:add(item: 0);
		# 2. Standard 16 VGA colors
		local Array of Int is base16: ColorPalette:classic16Colors();
		local Int is bi0: 0;
		while { bi0 < base16:length() } {
			out:add(item: base16:get(index: bi0));
			bi0: bi0 + 1;
		}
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

	## Encodes custom [palettes] (skipping read-only presets) and [activeName] to JSON.
	held Function of String is encodePalettesJson(Array of PaletteDef is palettes, String is activeName){
		local Map of Any is root: Map();
		root:set(key: 'active', value: activeName);
		local Array of Any is list: Array();
		local Int is i: 0;
		while { i < palettes:length() } {
			local PaletteDef is p: palettes:get(index: i);
			if { !p:readOnly } then {
				local Map of Any is pm: Map();
				pm:set(key: 'name', value: p:name);
				local Array of Any is cols: Array();
				local Int is ci: 0;
				while { ci < p:colors:length() } {
					cols:add(item: JsonNumber(rawText: "{{p:colors:get(index: ci)}}", isFloating: false));
					ci: ci + 1;
				}
				pm:set(key: 'colors', value: cols);
				list:add(item: pm);
			}
			i: i + 1;
		}
		root:set(key: 'palettes', value: list);
		return Json():format(value: root);
	}

	## Decodes custom [PaletteDef] entries from [jsonText].
	held Function of Array of PaletteDef is decodePalettesJson(String is jsonText){
		local Array of PaletteDef is out: Array();
		if { jsonText:trim():length() == 0 } then { return out; }
		try {
			local Any is parsed: Json():parse(text: jsonText);
			if { !(parsed is Map) } then { return out; }
			local Map of Any is root: parsed as Map;
			if { !root:has(key: 'palettes') } then { return out; }
			local Any is arrAny: root:get(key: 'palettes', default: Array());
			if { !(arrAny is Array) } then { return out; }
			local Array of Any is arr: arrAny as Array;
			local Int is i: 0;
			while { i < arr:length() } {
				local Any is elem: arr:get(index: i);
				if { elem is Map } then {
					local PaletteDef is entry: ColorPalette:decodePaletteEntry(pm: elem as Map);
					if { entry:name:length() > 0 } then { out:add(item: entry); }
				}
				i: i + 1;
			}
		} guard { (SpecError is _err) of Any
			return out;
		}
		return out;
	}

	local held Function of PaletteDef is decodePaletteEntry(Map of Any is pm){
		local String is pName: Json():getString(obj: pm, key: 'name');
		if { pName:length() == 0 } then { return PaletteDef(name: '', colors: Array()); }
		local Array of Int is cols: Array();
		local Any is colsAny: pm:get(key: 'colors', default: Array());
		if { colsAny is Array } then {
			local Array of Any is cArr: colsAny as Array;
			local Int is ci: 0;
			while { ci < cArr:length() } {
				local Any is cElem: cArr:get(index: ci);
				if { cElem is JsonNumber } then {
					cols:add(item: (cElem as JsonNumber):toInt());
				}
				ci: ci + 1;
			}
		}
		return PaletteDef(name: pName, colors: cols, readOnly: false);
	}

	## Extracts the saved active palette name from [jsonText], or `''`.
	held Function of String is decodeActivePaletteName(String is jsonText){
		if { jsonText:trim():length() == 0 } then { return ''; }
		try {
			local Any is parsed: Json():parse(text: jsonText);
			if { !(parsed is Map) } then { return ''; }
			return Json():getString(obj: parsed as Map, key: 'active');
		} guard { (SpecError is _err) of Any
			return '';
		}
	}
}
