#! Package base:cleo
#! Unified terminal color value supporting default, 256-color, and 24-bit RGB.

Class is CleoColor{
	replace [String] is namespace: ['base', 'cleo'];

	merge [[String]] is using: [
		['base', 'sys', as Ansi()]
	];

	Int is kind: 0;
	Int is code: 0;
	Int is r: 0;
	Int is g: 0;
	Int is b: 0;

	## Initializes a new [CleoColor] instance.
	replace Function is init(){
	}

	## Computes/returns default (`CleoColor`).
	Function of CleoColor is default(){
		local CleoColor is c: CleoColor:init();
		c:kind: 0;
		return c;
	}

	## Computes/returns ansi (`CleoColor`) from [code].
	Function of CleoColor is ansi(Int is code){
		local CleoColor is c: CleoColor:init();
		c:kind: 1;
		c:code: code;
		return c;
	}

	## Computes/returns rgb (`CleoColor`) from [r], [g], [b].
	Function of CleoColor is rgb(Int is r, Int is g, Int is b){
		local CleoColor is c: CleoColor:init();
		c:kind: 2;
		c:r: r;
		c:g: g;
		c:b: b;
		return c;
	}

	## Returns `true` when is set.
	Function of Boolean is isSet(){
		return :kind != 0;
	}

	## Computes/returns fg seq (`String`).
	Function of String is fgSeq(){
		if({ :kind == 1 }, {
			return Ansi:fg256(code: :code);
		});
		if({ :kind == 2 }, {
			return Ansi:fgRgb(r: :r, g: :g, b: :b);
		});
		return '';
	}

	## Computes/returns bg seq (`String`).
	Function of String is bgSeq(){
		if({ :kind == 1 }, {
			return Ansi:bg256(code: :code);
		});
		if({ :kind == 2 }, {
			return Ansi:bgRgb(r: :r, g: :g, b: :b);
		});
		return '';
	}
}
