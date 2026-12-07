#! Package base:theo
#! Color descriptor for Theo widgets and cell buffers (none, 256-color, or 24-bit RGB).

Class is TheoColor{
	replace [String] is namespace: ['base', 'theo'];

	merge [[String]] is using: [
		['base', 'sys', as Ansi()]
	];

	Int is kind: 0;
	Int is c1: 0;
	Int is c2: 0;
	Int is c3: 0;

	## Initializes a new [TheoColor] instance.
	replace Function is init(){
		kind: 0;
	}

	## Computes/returns none (`TheoColor`).
	held Function of TheoColor is none(){ TheoColor() }

	## Computes/returns ansi (`TheoColor`) from [code].
	held Function of TheoColor is ansi(Int is code){
		local TheoColor is c: TheoColor();
		c:kind: 1;
		c:c1: code;
		return c;
	}

	## Computes/returns rgb (`TheoColor`) from [r], [g], [b].
	held Function of TheoColor is rgb(Int is r, Int is g, Int is b){
		local TheoColor is c: TheoColor();
		c:kind: 2;
		c:c1: r;
		c:c2: g;
		c:c3: b;
		return c;
	}

	## Returns `true` when is set.
	Function of Boolean is isSet(){ kind != 0 }

	## Performs equals ([other]), returning `true` on success.
	Function of Boolean is equals(TheoColor is other){ kind == other:kind && c1 == other:c1 && c2 == other:c2 && c3 == other:c3 }

	## Computes/returns fg seq (`String`).
	Function of String is fgSeq(){
		if { kind == 1 } then { return fg256(code: c1); }
		if { kind == 2 } then { return fgRgb(r: c1, g: c2, b: c3); }
		return '';
	}

	## Computes/returns bg seq (`String`).
	Function of String is bgSeq(){
		if { kind == 1 } then { return bg256(code: c1); }
		if { kind == 2 } then { return bgRgb(r: c1, g: c2, b: c3); }
		return '';
	}
}
