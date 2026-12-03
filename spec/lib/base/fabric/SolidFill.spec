#! Package base:fabric
#! Uniform solid-color fill style with optional brightness, tint, and saturation effects.

Class of FillStyle, FillStyleBase is SolidFill{
	replace [String] is namespace: ['base', 'fabric'];

	merge [[String]] is using: [
		['base', 'math', as Math()],
		['base', 'struct', Map],
		['base', 'data', [JsonNumber]],
		['base', 'fabric', Color],
		['base', 'fabric', FillMode],
		['base', 'fabric', FillStyle],
		['base', 'fabric', FillStyleBase]
	];

	Color is colorA: Color(r: 40, g: 44, b: 56);
	Float is brightness: 0.0;
	Float is tintShiftDeg: 0.0;
	Float is saturationShift: 0.0;

	## Initializes a new [SolidFill] instance with [colorA].
	replace Function is init(
		Color is colorA: Color(r: 40, g: 44, b: 56),
		Float is brightness: 0.0,
		Float is tintShiftDeg: 0.0,
		Float is saturationShift: 0.0
	){
		:colorA: colorA;
		:brightness: brightness;
		:tintShiftDeg: tintShiftDeg;
		:saturationShift: saturationShift;
	}

	## Computes/returns fill mode (`FillMode`).
	replace Function of FillMode is fillMode(){ return FillMode:SOLID; }
	## Returns `true` when is solid.
	replace Function of Boolean is isSolid(){ return true; }
	## Returns `true` when is screen space.
	replace Function of Boolean is isScreenSpace(){ return false; }
	## Computes/returns cache key (`String`).
	replace Function of String is cacheKey(){
		return 'solid|' . (colorA:toArgb() as String) . '|' . (brightness as String) . '|' . (tintShiftDeg as String) . '|' . (saturationShift as String);
	}
	## Computes/returns base color a (`Color`).
	replace Function of Color is baseColorA(){ return colorA; }
	## Computes/returns base color b (`Color`).
	replace Function of Color is baseColorB(){ return colorA; }
	## Computes/returns effect brightness (`Float`).
	replace Function of Float is effectBrightness(){ return brightness; }
	## Computes/returns effect tint shift deg (`Float`).
	replace Function of Float is effectTintShiftDeg(){ return tintShiftDeg; }
	## Computes/returns effect saturation shift (`Float`).
	replace Function of Float is effectSaturationShift(){ return saturationShift; }
	## Computes/returns effect smooth (`Float`).
	replace Function of Float is effectSmooth(){ return 1.0; }

	## Computes/returns apply effects (`Color`) from [c].
	replace Function of Color is applyEffects(Color is c){
		return :applyColorEffects(c: c, effTintDeg: tintShiftDeg, effSat: saturationShift, effBri: brightness);
	}

	## Computes/returns sample at (`Color`) from [u], [v].
	replace Function of Color is sampleAt(Float is u, Float is v){
		return :applyEffects(c: colorA);
	}

	## Computes/returns sample at px (`Color`) from [lx], [ly], [w], [h].
	replace Function of Color is sampleAtPx(Int is lx, Int is ly, Int is w, Int is h){
		return :applyEffects(c: colorA);
	}

	## Computes/returns with effects (`FillStyle`) from [brightness], [tintShiftDeg], [saturationShift].
	replace Function of FillStyle is withEffects(Float is brightness, Float is tintShiftDeg, Float is saturationShift){
		return SolidFill(
			colorA: colorA,
			brightness: brightness,
			tintShiftDeg: tintShiftDeg,
			saturationShift: saturationShift
		);
	}

	## Computes/returns to json map (`Map of String to Any`).
	replace Function of Map of String to Any is toJsonMap(){
		local Map of String to Any is m: Map:init();
		m:set(key: 'mode', value: 'solid');
		m:set(key: 'colorA', value: :colorToJsonMap(c: colorA));
		m:set(key: 'brightness', value: JsonNumber(rawText: brightness as String, isFloating: true));
		m:set(key: 'tintShiftDeg', value: JsonNumber(rawText: tintShiftDeg as String, isFloating: true));
		m:set(key: 'saturationShift', value: JsonNumber(rawText: saturationShift as String, isFloating: true));
		return m;
	}

	## Executes render rows with [pixelsPtr], [strideW], [x], [y], ....
	replace Function is renderRows(
		Int is pixelsPtr, Int is strideW,
		Int is x, Int is y, Int is w, Int is h,
		Int is yStart, Int is yEnd,
		Int is cX0, Int is cY0, Int is cX1, Int is cY1,
		Int is r
	){
		local Color is c: :applyEffects(c: colorA);
		local Int is cr: c:red();
		local Int is cg: c:green();
		local Int is cb: c:blue();
		local Int is ca: c:alpha();
		local Float is halfW: (w as Float) * 0.5;
		local Float is halfH: (h as Float) * 0.5;
		local Float is cx: (x as Float) + halfW;
		local Float is cy: (y as Float) + halfH;
		local Float is rf: r as Float;
		local Int is py: yStart;
		while({ py < yEnd }, {
			local Int is px: cX0;
			while({ px < cX1 }, {
				local Float is cov: 1.0;
				if({ r > 0 }, {
					local Float is sd: :roundBoxSd(px: (px as Float) + 0.5, py: (py as Float) + 0.5, cx: cx, cy: cy, halfW: halfW, halfH: halfH, r: rf);
					cov: Math:clamp01(val: 0.5 - sd);
				});
				if({ cov > 0.0 }, {
					local Int is ab: (((ca as Float) * cov) + 0.5) as Int;
					:blendDirect(pixelsPtr: pixelsPtr, strideW: strideW, px: px, py: py, cX0: cX0, cY0: cY0, cX1: cX1, cY1: cY1, srcR: cr, srcG: cg, srcB: cb, srcA: ab);
				});
				px: px + 1;
			});
			py: py + 1;
		});
	}
}
