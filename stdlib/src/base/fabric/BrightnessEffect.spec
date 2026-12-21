#! Package base:fabric
#! Brightness [ImageEffect] (`0..100%`, default `50%` = neutral, `0%` = dark, `100%` = bright).

Class of ImageEffect is BrightnessEffect{
	replace [String] is namespace: ['base', 'fabric'];

	merge [[String]] is using: [
		['base', 'fabric', [ImageEffect, ImageLutHelper, PixelCanvas]],
		['base', 'math', as Math()],
		['base', 'sys', 'thread', Mutex]
	];

	local Mutex is mtx: ();
	local Float is brightnessPctVal: 50.0;
	local [Int] is lut: [];

	replace Function is init(){
		lut: buildLut(pct: brightnessPctVal);
	}

	local Function of [Int] is buildLut(Float is pct){
		local [Int] is next: [];
		local Int is delta: Math:toInt(value: ((pct - 50.0) / 50.0) * 255.0);
		local Int is v: 0;
		while { v < 256 } {
			local Int is outV: v + delta;
			if { outV < 0 } then { outV: 0; }
			if { outV > 255 } then { outV: 255; }
			next:push(item: outV);
			v++;
		}
		return next;
	}

	## Sets brightness percentage in `0.0..100.0` (`50.0` = neutral).
	Function is setBrightnessPercent(Float is pct){
		local Float is clamped: pct;
		if { clamped < 0.0 } then { clamped: 0.0; }
		if { clamped > 100.0 } then { clamped: 100.0; }
		local [Int] is nextLut: buildLut(pct: clamped);
		mtx:withLock(body: local Function(){
			brightnessPctVal: clamped;
			lut: nextLut;
		});
	}

	## Returns current brightness percentage (`0.0..100.0`).
	Function of Float is brightnessPercent(){
		local Float is v: 50.0;
		mtx:withLock(body: local Function(){ v: brightnessPctVal; });
		return v;
	}

	replace Function of String is effectName(){
		return 'brightness';
	}

	replace Function of Boolean is isBypassed(){
		local Float is diff: brightnessPercent() - 50.0;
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
			pct: brightnessPctVal;
			curLut: lut;
		});
		local Float is diff: pct - 50.0;
		if { diff < 0.0 } then { diff: -diff; }
		if { diff < 0.25 } then { return; }
		ImageLutHelper:applyRgbLut(canvas: canvas, lut: curLut);
	}
}
