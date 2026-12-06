#! Package specterm:model
#! Default light/dark terminal colors and xterm-256 / TrueColor ARGB palette helpers.

Class is TerminalPalette{
	replace [String] is namespace: ['specterm', 'model'];

	held Int is DARK_FG: 0xFFD8DEE9;
	held Int is DARK_BG: 0xFF1A1D24;
	held Int is DARK_CURSOR_BG: 0xFF88C0D0;
	held Int is DARK_CURSOR_FG: 0xFF1A1D24;

	held Int is LIGHT_FG: 0xFF2E3440;
	held Int is LIGHT_BG: 0xFFF8F9FA;
	held Int is LIGHT_CURSOR_BG: 0xFF2563EB;
	held Int is LIGHT_CURSOR_FG: 0xFFFFFFFF;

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

	## Packs 8-bit RGB channels into an opaque `0xFFRRGGBB` ARGB integer.
	Function of Int is packRgb(Int is r, Int is g, Int is b){
		local Int is cr: if({ r < 0 }, { 0 }, { if({ r > 255 }, { 255 }, { r }) });
		local Int is cg: if({ g < 0 }, { 0 }, { if({ g > 255 }, { 255 }, { g }) });
		local Int is cb: if({ b < 0 }, { 0 }, { if({ b > 255 }, { 255 }, { b }) });
		return (0xFF << 24) | (cr << 16) | (cg << 8) | cb;
	}

	## Returns the ARGB color for a standard 16-color ANSI index (`0..15`).
	Function of Int is ansi16(Int is idx){
		if({ idx == 0 }, { return 0xFF2E3440; });
		if({ idx == 1 }, { return 0xFFBF616A; });
		if({ idx == 2 }, { return 0xFFA3BE8C; });
		if({ idx == 3 }, { return 0xFFEBCB8B; });
		if({ idx == 4 }, { return 0xFF81A1C1; });
		if({ idx == 5 }, { return 0xFFB48EAD; });
		if({ idx == 6 }, { return 0xFF88C0D0; });
		if({ idx == 7 }, { return 0xFFE5E9F0; });
		if({ idx == 8 }, { return 0xFF4C566A; });
		if({ idx == 9 }, { return 0xFFD06F79; });
		if({ idx == 10 }, { return 0xFFB1D196; });
		if({ idx == 11 }, { return 0xFFF0D399; });
		if({ idx == 12 }, { return 0xFF88C0D0; });
		if({ idx == 13 }, { return 0xFFC895BF; });
		if({ idx == 14 }, { return 0xFF93CCDC; });
		if({ idx == 15 }, { return 0xFFECEFF4; });
		return defaultFg();
	}

	## Returns the ARGB color for an xterm-256 palette index (`0..255`).
	Function of Int is color256(Int is code){
		if({ code < 0 }, { return defaultFg(); });
		if({ code < 16 }, { return ansi16(idx: code); });
		if({ code < 232 }, {
			local Int is n: code - 16;
			local Int is rIdx: n / 36;
			local Int is gIdx: (n / 6) % 6;
			local Int is bIdx: n % 6;
			local Int is r: if({ rIdx == 0 }, { 0 }, { 55 + (rIdx * 40) });
			local Int is g: if({ gIdx == 0 }, { 0 }, { 55 + (gIdx * 40) });
			local Int is b: if({ bIdx == 0 }, { 0 }, { 55 + (bIdx * 40) });
			return packRgb(r: r, g: g, b: b);
		});
		local Int is gray: 8 + ((code - 232) * 10);
		return packRgb(r: gray, g: gray, b: gray);
	}
}
