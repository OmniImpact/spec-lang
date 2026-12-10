#! Package base:wardrobe:terminal
#! Default light/dark terminal colors and xterm-256 / TrueColor ARGB palette helpers.

Class is TerminalPalette{
	replace [String] is namespace: ['base', 'wardrobe', 'terminal'];

	merge [[String]] is using: [
		['base', 'struct', Array]
	];

	held Int is DARK_FG: 0xFFD8DEE9;
	held Int is DARK_BG: 0xFF1A1D24;
	held Int is DARK_CURSOR_BG: 0xFF88C0D0;
	held Int is DARK_CURSOR_FG: 0xFF1A1D24;

	held Int is LIGHT_FG: 0xFF2E3440;
	held Int is LIGHT_BG: 0xFFF8F9FA;
	held Int is LIGHT_CURSOR_BG: 0xFF2563EB;
	held Int is LIGHT_CURSOR_FG: 0xFFFFFFFF;

	held Array of Int is ANSI_16: Array([
		0xFF2E3440, 0xFFBF616A, 0xFFA3BE8C, 0xFFEBCB8B,
		0xFF81A1C1, 0xFFB48EAD, 0xFF88C0D0, 0xFFE5E9F0,
		0xFF4C566A, 0xFFD06F79, 0xFFB1D196, 0xFFF0D399,
		0xFF88C0D0, 0xFFC895BF, 0xFF93CCDC, 0xFFECEFF4
	]);

	Boolean is dark: true;

	## Returns the active default foreground ARGB color.
	Function of Int is defaultFg(){
		return if({ dark }, { TerminalPalette:DARK_FG }, { TerminalPalette:LIGHT_FG });
	}

	## Returns the active default background ARGB color.
	Function of Int is defaultBg(){
		return if({ dark }, { TerminalPalette:DARK_BG }, { TerminalPalette:LIGHT_BG });
	}

	## Returns the active cursor block background ARGB color.
	Function of Int is cursorBg(){
		return if({ dark }, { TerminalPalette:DARK_CURSOR_BG }, { TerminalPalette:LIGHT_CURSOR_BG });
	}

	## Returns the active cursor glyph foreground ARGB color.
	Function of Int is cursorFg(){
		return if({ dark }, { TerminalPalette:DARK_CURSOR_FG }, { TerminalPalette:LIGHT_CURSOR_FG });
	}

	local Function of Int is clampByte(Int is v){
		return match(when: [
			{ v < 0 }: { 0 },
			{ v > 255 }: { 255 },
			else: { v }
		]);
	}

	## Packs 8-bit RGB channels into an opaque `0xFFRRGGBB` ARGB integer.
	Function of Int is packRgb(Int is r, Int is g, Int is b){
		return (0xFF << 24) | (clampByte(v: r) << 16) | (clampByte(v: g) << 8) | clampByte(v: b);
	}

	## Returns the ARGB color for a standard 16-color ANSI index (`0..15`).
	Function of Int is ansi16(Int is idx){
		if { idx >= 0 && idx < 16 } then { return TerminalPalette:ANSI_16:get(index: idx); }
		return defaultFg();
	}

	## Returns the ARGB color for an xterm-256 palette index (`0..255`).
	Function of Int is color256(Int is code){
		return match(when: [
			{ code < 0 }: { defaultFg() },
			{ code < 16 }: { ansi16(idx: code) },
			{ code < 232 }: {
				local Int is n: code - 16;
				local Int is rIdx: n / 36;
				local Int is gIdx: (n / 6) % 6;
				local Int is bIdx: n % 6;
				local Int is r: if({ rIdx == 0 }, { 0 }, { 55 + (rIdx * 40) });
				local Int is g: if({ gIdx == 0 }, { 0 }, { 55 + (gIdx * 40) });
				local Int is b: if({ bIdx == 0 }, { 0 }, { 55 + (bIdx * 40) });
				packRgb(r: r, g: g, b: b)
			},
			else: {
				local Int is gray: 8 + ((code - 232) * 10);
				packRgb(r: gray, g: gray, b: gray)
			}
		]);
	}
}
