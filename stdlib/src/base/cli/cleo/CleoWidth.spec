#! Package base:cli:cleo
#! Target width specification for Cleo surfaces (percent, pixels, or columns).

Enum is CleoWidthSpec {
	replace [String] is namespace: ['base', 'cli', 'cleo'];

	Percent(Int is pct),
	Px(Int is pixels, Int is cellPx),
	Cols(Int is count)
}

Class is CleoWidth{
	replace [String] is namespace: ['base', 'cli', 'cleo'];

	merge [[String]] is using: [
		['base', 'cli', 'cleo', CleoWidthSpec],
		['base', 'math', as Math()]
	];

	CleoWidthSpec is spec: CleoWidthSpec:Percent(pct: 100);

	## Initializes a width specification (defaults to 100% of terminal width).
	replace Function is init(CleoWidthSpec is spec: CleoWidthSpec:Percent(pct: 100)){
		:spec: spec;
	}

	## Width as a percentage [pct] (1-100) of the terminal width.
	Function of CleoWidth is percent(Int is pct){
		return CleoWidth(spec: CleoWidthSpec:Percent(pct: pct));
	}

	## Width from pixel count [pixels] divided by cell width [cellPx].
	Function of CleoWidth is px(Int is pixels, Int is cellPx: 8){
		return CleoWidth(spec: CleoWidthSpec:Px(pixels: pixels, cellPx: cellPx));
	}

	## Fixed column count [count].
	Function of CleoWidth is cols(Int is count){
		return CleoWidth(spec: CleoWidthSpec:Cols(count: count));
	}

	## Resolves this width specification to a clamped terminal column count.
	Function of Int is resolve(Int is termWidth, Int is minCols: 20, Int is maxCols: 0){
		local Int is tw: if({ termWidth > 0 }, { termWidth }, { 78 });
		local Int is target: match(on: spec, when: [
			CleoWidthSpec:Percent: local Function of Int(Int is pct){
				local Int is clampedPct: Math:clamp(val: pct, minVal: 1, maxVal: 100);
				return (tw * clampedPct) / 100;
			},
			CleoWidthSpec:Px: local Function of Int(Int is pixels, Int is cellPx){
				local Int is cp: if({ cellPx > 0 }, { cellPx }, { 8 });
				return pixels / cp;
			},
			CleoWidthSpec:Cols: local Function of Int(Int is count){
				return count;
			}
		]);
		if { maxCols > 0 } then { target: Math:min(a: target, b: maxCols); }
		return Math:clamp(val: target, minVal: Math:min(a: tw, b: minCols), maxVal: tw);
	}
}
