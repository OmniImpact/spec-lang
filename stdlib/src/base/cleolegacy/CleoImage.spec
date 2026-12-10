#! Package base:cleolegacy
#! Half-block 24-bit TrueColor pixel canvas (2 vertical pixels per terminal row).

Class is CleoImage{
	replace [String] is namespace: ['base', 'cleolegacy'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'sys', as Ansi()]
	];

	Int is pixelWidth: 0;
	Int is pixelHeight: 0;
	Array of Int is pixels: Array();

	## Initializes a new [CleoImage] instance with [pixelWidth], [pixelHeight].
	replace Function is init(Int is pixelWidth, Int is pixelHeight){
		:pixelWidth: pixelWidth;
		:pixelHeight: pixelHeight;
		pixels: Array();
		local Int is total: pixelWidth * pixelHeight * 3;
		local Int is i: 0;
		while { i < total } {
			pixels:add(item: 0);
			i: i + 1;
		}
	}

	## Sets pixel using [x], [y], [r], [g], ....
	Function is setPixel(Int is x, Int is y, Int is r, Int is g, Int is b){
		if { x < 0 || x >= pixelWidth || y < 0 || y >= pixelHeight } then {
			return;
		}
		local Int is base: ((y * pixelWidth) + x) * 3;
		pixels:set(index: base, item: r);
		pixels:set(index: base + 1, item: g);
		pixels:set(index: base + 2, item: b);
	}

	## Computes/returns render lines (`Array of String`).
	Function of Array of String is renderLines(){
		local Array of String is rows: Array();
		local Int is y: 0;
		while { y < pixelHeight } {
			local Array of String is rowParts: Array();
			local Int is x: 0;
			while { x < pixelWidth } {
				local Int is topBase: ((y * pixelWidth) + x) * 3;
				local Int is tr: pixels:get(index: topBase, default: 0);
				local Int is tg: pixels:get(index: topBase + 1, default: 0);
				local Int is tb: pixels:get(index: topBase + 2, default: 0);
				local Int is br: 0;
				local Int is bg: 0;
				local Int is bb: 0;
				if { (y + 1) < pixelHeight } then {
					local Int is botBase: (((y + 1) * pixelWidth) + x) * 3;
					br: pixels:get(index: botBase, default: 0);
					bg: pixels:get(index: botBase + 1, default: 0);
					bb: pixels:get(index: botBase + 2, default: 0);
				}
				rowParts:add(item: "{{Ansi:fgRgb(r: tr, g: tg, b: tb)}}{{Ansi:bgRgb(r: br, g: bg, b: bb)}}▀");
				x: x + 1;
			}
			rowParts:add(item: Ansi:reset());
			rows:add(item: rowParts:join(separator: ''));
			y: y + 2;
		}
		return rows;
	}
}
