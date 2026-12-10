#! Package base:cli:cleo
#! Unified terminal color value supporting default, 256-color, and 24-bit RGB.

Enum is CleoColorSpec {
	replace [String] is namespace: ['base', 'cli', 'cleo'];

	Default,
	Ansi(Int is code),
	Rgb(Int is r, Int is g, Int is b)
}

Class is CleoColor{
	replace [String] is namespace: ['base', 'cli', 'cleo'];

	merge [[String]] is using: [
		['base', 'cli', 'cleo', CleoColorSpec],
		['base', 'sys', as Ansi()]
	];

	CleoColorSpec is spec: CleoColorSpec:Default;

	## Returns the default (unset) terminal color.
	Function of CleoColor is default(){
		return CleoColor(spec: CleoColorSpec:Default);
	}

	## Returns an ANSI 256-color palette entry [code] (0-255).
	Function of CleoColor is ansi(Int is code){
		return CleoColor(spec: CleoColorSpec:Ansi(code: code));
	}

	## Returns a 24-bit TrueColor RGB color.
	Function of CleoColor is rgb(Int is r, Int is g, Int is b){
		return CleoColor(spec: CleoColorSpec:Rgb(r: r, g: g, b: b));
	}

	## Returns `true` when an explicit color is configured.
	Function of Boolean is isSet(){
		return match(on: spec, when: [
			CleoColorSpec:Default: { false },
			else: { true }
		]);
	}

	## Returns the ANSI foreground escape sequence for this color, or `''` if unset.
	Function of String is fgSeq(){
		return match(on: spec, when: [
			CleoColorSpec:Ansi: local Function of String(Int is code){ return Ansi:fg256(code: code); },
			CleoColorSpec:Rgb: local Function of String(Int is r, Int is g, Int is b){ return Ansi:fgRgb(r: r, g: g, b: b); },
			else: { '' }
		]);
	}

	## Returns the ANSI background escape sequence for this color, or `''` if unset.
	Function of String is bgSeq(){
		return match(on: spec, when: [
			CleoColorSpec:Ansi: local Function of String(Int is code){ return Ansi:bg256(code: code); },
			CleoColorSpec:Rgb: local Function of String(Int is r, Int is g, Int is b){ return Ansi:bgRgb(r: r, g: g, b: b); },
			else: { '' }
		]);
	}
}
