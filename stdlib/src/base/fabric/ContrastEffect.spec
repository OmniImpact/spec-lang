#! Package base:fabric
#! Contrast [ImageEffect] (`0..100%`, default `50%` = neutral `1.0x`, `0%` = flat gray, `100%` = `3.0x`).

Class of ImageEffect is ContrastEffect{
	replace [String] is namespace: ['base', 'fabric'];

	merge [[String]] is using: [
		['base', 'fabric', [ImageEffect, ImageLutHelper, PixelCanvas]],
		['base', 'math', as Math()]
	];

	local Float is contrastPctVal: 50.0;
	local [Int] is lut: [];

	replace Function is init(){
		rebuildLut();
	}

	local Function of Float is contrastFactor(){
		if { contrastPctVal <= 50.0 } then {
			return contrastPctVal / 50.0;
		}
		return 1.0 + ((contrastPctVal - 50.0) / 50.0) * 2.0;
	}

	local Function is rebuildLut(){
		lut: [];
		local Float is factor: contrastFactor();
		local Int is v: 0;
		while { v < 256 } {
			local Float is shifted: ((v as Float) - 128.0) * factor + 128.0;
			local Int is outV: Math:toInt(value: shifted + 0.5);
			if { outV < 0 } then { outV: 0; }
			if { outV > 255 } then { outV: 255; }
			lut:push(item: outV);
			v++;
		}
	}

	## Sets contrast percentage in `0.0..100.0` (`50.0` = neutral `1.0x`).
	Function is setContrastPercent(Float is pct){
		local Float is clamped: pct;
		if { clamped < 0.0 } then { clamped: 0.0; }
		if { clamped > 100.0 } then { clamped: 100.0; }
		contrastPctVal: clamped;
		rebuildLut();
	}

	## Returns current contrast percentage (`0.0..100.0`).
	Function of Float is contrastPercent(){
		return contrastPctVal;
	}

	replace Function of String is effectName(){
		return 'contrast';
	}

	replace Function of Boolean is isBypassed(){
		local Float is diff: contrastPctVal - 50.0;
		if { diff < 0.0 } then { diff: -diff; }
		return diff < 0.25;
	}

	replace Function is apply(PixelCanvas is canvas){
		if { isBypassed() } then { return; }
		ImageLutHelper:applyRgbLut(canvas: canvas, lut: lut);
	}
}
