#! Package base:fabric
#! Contrast [ImageEffect] (`0..100%`, default `50%` = neutral `1.0x`, `0%` = flat gray, `100%` = `3.0x`).

Class of ImageEffect is ContrastEffect{
	replace [String] is namespace: ['base', 'fabric'];

	merge [[String]] is using: [
		['base', 'fabric', [ImageEffect, ImageLutHelper, PixelCanvas]],
		['base', 'math', as Math()],
		['base', 'sys', 'thread', Mutex]
	];

	local Mutex is mtx: ();
	local Float is contrastPctVal: 50.0;
	local [Int] is lut: [];

	replace Function is init(){
		lut: buildLut(pct: contrastPctVal);
	}

	local Function of Float is contrastFactorFor(Float is pct){
		if { pct <= 50.0 } then {
			return pct / 50.0;
		}
		return 1.0 + ((pct - 50.0) / 50.0) * 2.0;
	}

	local Function of [Int] is buildLut(Float is pct){
		local [Int] is next: [];
		local Float is factor: contrastFactorFor(pct: pct);
		local Int is v: 0;
		while { v < 256 } {
			local Float is shifted: ((v as Float) - 128.0) * factor + 128.0;
			local Int is outV: Math:toInt(value: shifted + 0.5);
			if { outV < 0 } then { outV: 0; }
			if { outV > 255 } then { outV: 255; }
			next:push(item: outV);
			v++;
		}
		return next;
	}

	## Sets contrast percentage in `0.0..100.0` (`50.0` = neutral `1.0x`).
	Function is setContrastPercent(Float is pct){
		local Float is clamped: pct;
		if { clamped < 0.0 } then { clamped: 0.0; }
		if { clamped > 100.0 } then { clamped: 100.0; }
		local [Int] is nextLut: buildLut(pct: clamped);
		mtx:withLock(body: local Function(){
			contrastPctVal: clamped;
			lut: nextLut;
		});
	}

	## Returns current contrast percentage (`0.0..100.0`).
	Function of Float is contrastPercent(){
		local Float is v: 50.0;
		mtx:withLock(body: local Function(){ v: contrastPctVal; });
		return v;
	}

	replace Function of String is effectName(){
		return 'contrast';
	}

	replace Function of Boolean is isBypassed(){
		local Float is diff: contrastPercent() - 50.0;
		if { diff < 0.0 } then { diff: -diff; }
		return diff < 0.25;
	}

	replace Function of Boolean is preferDedicatedThread(){
		return false;
	}

	replace Function is apply(PixelCanvas is canvas){
		local Float is pct: 50.0;
		local [Int] is curLut: [];
		mtx:withLock(body: local Function(){
			pct: contrastPctVal;
			curLut: lut;
		});
		local Float is diff: pct - 50.0;
		if { diff < 0.0 } then { diff: -diff; }
		if { diff < 0.25 } then { return; }
		ImageLutHelper:applyRgbLut(canvas: canvas, lut: curLut);
	}
}
