#! Package base:fabric
#! Brightness [ImageEffect] (`0..100%`, default `50%` = neutral, `0%` = dark, `100%` = bright).

Class of ImageEffect is BrightnessEffect{
	replace [String] is namespace: ['base', 'fabric'];

	merge [[String]] is using: [
		['base', 'fabric', [ImageEffect, ImageLutHelper, PixelCanvas]],
		['base', 'math', as Math()]
	];

	local Float is brightnessPctVal: 50.0;
	local [Int] is lut: [];

	replace Function is init(){
		rebuildLut();
	}

	local Function is rebuildLut(){
		lut: [];
		local Int is delta: Math:toInt(value: ((brightnessPctVal - 50.0) / 50.0) * 255.0);
		local Int is v: 0;
		while { v < 256 } {
			local Int is outV: v + delta;
			if { outV < 0 } then { outV: 0; }
			if { outV > 255 } then { outV: 255; }
			lut:push(item: outV);
			v++;
		}
	}

	## Sets brightness percentage in `0.0..100.0` (`50.0` = neutral).
	Function is setBrightnessPercent(Float is pct){
		local Float is clamped: pct;
		if { clamped < 0.0 } then { clamped: 0.0; }
		if { clamped > 100.0 } then { clamped: 100.0; }
		brightnessPctVal: clamped;
		rebuildLut();
	}

	## Returns current brightness percentage (`0.0..100.0`).
	Function of Float is brightnessPercent(){
		return brightnessPctVal;
	}

	replace Function of String is effectName(){
		return 'brightness';
	}

	replace Function of Boolean is isBypassed(){
		local Float is diff: brightnessPctVal - 50.0;
		if { diff < 0.0 } then { diff: -diff; }
		return diff < 0.25;
	}

	replace Function is apply(PixelCanvas is canvas){
		if { isBypassed() } then { return; }
		ImageLutHelper:applyRgbLut(canvas: canvas, lut: lut);
	}
}
