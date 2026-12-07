#! Package base:cleo
#! Target width specification for Cleo surfaces (percent, pixels, or columns).

Class is CleoWidth{
	replace [String] is namespace: ['base', 'cleo'];

	merge [[String]] is using: [
		['base', 'math', as Math()]
	];

	Int is kind: 0;
	Int is value: 100;
	Int is cellPxFallback: 8;

	## Initializes a new [CleoWidth] instance.
	replace Function is init(){
	}

	## Computes/returns percent (`CleoWidth`) from [pct].
	Function of CleoWidth is percent(Int is pct){
		local CleoWidth is w: CleoWidth:init();
		w:kind: 0;
		w:value: pct;
		return w;
	}

	## Computes/returns px (`CleoWidth`) from [pixels], [cellPx].
	Function of CleoWidth is px(Int is pixels, Int is cellPx: 8){
		local CleoWidth is w: CleoWidth:init();
		w:kind: 1;
		w:value: pixels;
		w:cellPxFallback: if({ cellPx > 0 }, { cellPx }, { 8 });
		return w;
	}

	## Computes/returns cols (`CleoWidth`) from [count].
	Function of CleoWidth is cols(Int is count){
		local CleoWidth is w: CleoWidth:init();
		w:kind: 2;
		w:value: count;
		return w;
	}

	## Computes/returns resolve (`Int`) from [termWidth], [minCols], [maxCols].
	Function of Int is resolve(Int is termWidth, Int is minCols: 20, Int is maxCols: 0){
		local Int is tw: if({ termWidth > 0 }, { termWidth }, { 78 });
		local Int is target: tw;
		if { kind == 0 } then {
			local Int is pct: Math:clamp(val: value, minVal: 1, maxVal: 100);
			target: (tw * pct) / 100;
		}
		if { kind == 1 } then {
			target: value / cellPxFallback;
		}
		if { kind == 2 } then {
			target: value;
		}
		if { maxCols > 0 } then { target: Math:min(a: target, b: maxCols); }
		return Math:clamp(val: target, minVal: Math:min(a: tw, b: minCols), maxVal: tw);
	}
}
