#! Package base:fabric
#! Linear gradient fill style with centerpoint, angle, blend width, reflected mode, and color effects.

Class of FillStyle, FillStyleBase is LinearFill{
	replace [String] is namespace: ['base', 'fabric'];

	merge [[String]] is using: [
		['base', 'math', as Math()],
		['base', 'struct', Map],
		['base', 'data', [JsonNumber, JsonBool]],
		['base', 'fabric', [Color, FillMode, GradientBounds, FillStyle, FillStyleBase]]
	];

	GradientBounds is bounds: GradientBounds:INSCRIBE;
	Color is colorA: Color(r: 40, g: 44, b: 56);
	Color is colorB: Color(r: 90, g: 150, b: 235);
	Float is centerX: 0.5;
	Float is centerY: 0.5;
	Float is angleDeg: 0.0;
	Float is blendWidth: 0.5;
	Boolean is reflected: false;
	Float is smooth: 0.5;
	Float is brightness: 0.0;
	Float is tintShiftDeg: 0.0;
	Float is saturationShift: 0.0;

	## Initializes a new [LinearFill] instance with [bounds], [colorA].
	replace Function is init(
		GradientBounds is bounds: GradientBounds:INSCRIBE,
		Color is colorA: Color(r: 40, g: 44, b: 56),
		Color is colorB: Color(r: 90, g: 150, b: 235),
		Float is centerX: 0.5,
		Float is centerY: 0.5,
		Float is angleDeg: 0.0,
		Float is blendWidth: 0.5,
		Boolean is reflected: false,
		Float is smooth: 0.5,
		Float is brightness: 0.0,
		Float is tintShiftDeg: 0.0,
		Float is saturationShift: 0.0
	){
		:bounds: bounds;
		:colorA: colorA;
		:colorB: colorB;
		:centerX: Color:clamp01(v: centerX);
		:centerY: Color:clamp01(v: centerY);
		:angleDeg: angleDeg;
		:blendWidth: Color:clamp01(v: blendWidth);
		:reflected: reflected;
		:smooth: Color:clamp01(v: smooth);
		:brightness: brightness;
		:tintShiftDeg: tintShiftDeg;
		:saturationShift: saturationShift;
	}

	## Computes/returns fill mode (`FillMode`).
	replace Function of FillMode is fillMode(){ return FillMode:LINEAR; }
	## Returns `true` when is solid.
	replace Function of Boolean is isSolid(){ return false; }
	## Returns `true` when is screen space.
	replace Function of Boolean is isScreenSpace(){ return false; }
	## Computes/returns cache key (`String`).
	replace Function of String is cacheKey(){
		return "linear|{{bounds:ordinal()}}|{{colorA:toArgb()}}|{{colorB:toArgb()}}|{{centerX}}|{{centerY}}|{{angleDeg}}|{{blendWidth}}|{{reflected}}|{{smooth}}|{{brightness}}|{{tintShiftDeg}}|{{saturationShift}}";
	}
	## Computes/returns base color a (`Color`).
	replace Function of Color is baseColorA(){ return colorA; }
	## Computes/returns base color b (`Color`).
	replace Function of Color is baseColorB(){ return colorB; }
	## Computes/returns effect brightness (`Float`).
	replace Function of Float is effectBrightness(){ return brightness; }
	## Computes/returns effect tint shift deg (`Float`).
	replace Function of Float is effectTintShiftDeg(){ return tintShiftDeg; }
	## Computes/returns effect saturation shift (`Float`).
	replace Function of Float is effectSaturationShift(){ return saturationShift; }
	## Computes/returns effect smooth (`Float`).
	replace Function of Float is effectSmooth(){ return smooth; }

	## Computes/returns apply effects (`Color`) from [c].
	replace Function of Color is applyEffects(Color is c){
		return applyColorEffects(c: c, effTintDeg: tintShiftDeg, effSat: saturationShift, effBri: brightness);
	}

	## Computes/returns sample at (`Color`) from [u], [v].
	replace Function of Color is sampleAt(Float is u, Float is v){
		local Float is b: Color:clamp01(v: blendWidth);
		local Float is t: 0.0;
		local Float is rad: (angleDeg * pi()) / 180.0;
		local Float is ux: cos(value: rad);
		local Float is uy: sin(value: rad);
		local Float is proj: (u - centerX) * ux + (v - centerY) * uy;
		local Float is halfSpan: 0.5;
		if { bounds == GradientBounds:CIRCUMSCRIBE } then {
			local Float is p00: (0.0 - centerX) * ux + (0.0 - centerY) * uy;
			local Float is p10: (1.0 - centerX) * ux + (0.0 - centerY) * uy;
			local Float is p01: (0.0 - centerX) * ux + (1.0 - centerY) * uy;
			local Float is p11: (1.0 - centerX) * ux + (1.0 - centerY) * uy;
			local Float is a00: if({ p00 < 0.0 }, { 0.0 - p00 }, { p00 });
			local Float is a10: if({ p10 < 0.0 }, { 0.0 - p10 }, { p10 });
			local Float is a01: if({ p01 < 0.0 }, { 0.0 - p01 }, { p01 });
			local Float is a11: if({ p11 < 0.0 }, { 0.0 - p11 }, { p11 });
			halfSpan: a00;
			if { a10 > halfSpan } then { halfSpan: a10; }
			if { a01 > halfSpan } then { halfSpan: a01; }
			if { a11 > halfSpan } then { halfSpan: a11; }
			if { halfSpan < 0.001 } then { halfSpan: 0.001; }
		}
		if { reflected } then {
			local Float is absP: if({ proj < 0.0 }, { 0.0 - proj }, { proj });
			local Float is dist: absP / halfSpan;
			if { b <= 0.001 } then {
				t: if({ dist <= 0.01 }, { 1.0 }, { 0.0 });
			} else { if { b >= 0.999 } then {
				t: 1.0;
			} else {
				local Float is lo: if({ b > 0.5 }, { (b - 0.5) * 2.0 }, { 0.0 });
				local Float is hi: if({ b > 0.5 }, { 1.0 }, { b * 2.0 });
				local Float is span: if({ hi - lo < 0.001 }, { 0.001 }, { hi - lo });
				t: 1.0 - Color:clamp01(v: (dist - lo) / span);
			} }
		} else {
			local Float is pos: 0.5 + proj / (2.0 * halfSpan);
			if { b <= 0.001 } then {
				t: if({ pos >= 0.5 }, { 1.0 }, { 0.0 });
			} else { if { b >= 0.999 } then {
				t: 0.5;
			} else { if { b > 0.5 } then {
				local Float is edge: 1.0 - b;
				if { pos <= edge } then {
					t: Color:clamp01(v: pos / edge) * 0.5;
				} else { if { pos >= b } then {
					t: 0.5 + Color:clamp01(v: (pos - b) / edge) * 0.5;
				} else {
					t: 0.5;
				} }
			} else {
				local Float is lo: 0.5 - b;
				local Float is hi: 0.5 + b;
				local Float is span: if({ hi - lo < 0.001 }, { 0.001 }, { hi - lo });
				t: Color:clamp01(v: (pos - lo) / span);
			} } }
		}
		return applyEffects(c: colorA:mix(other: colorB, t: quantizeSmooth(t: t, smooth: smooth)));
	}

	## Computes/returns sample at px (`Color`) from [lx], [ly], [w], [h].
	replace Function of Color is sampleAtPx(Int is lx, Int is ly, Int is w, Int is h){
		local Float is u: if({ w > 0 }, { ((lx as Float) + 0.5) / (w as Float) }, { 0.5 });
		local Float is v: if({ h > 0 }, { ((ly as Float) + 0.5) / (h as Float) }, { 0.5 });
		return sampleAt(u: u, v: v);
	}

	## Computes/returns with effects (`FillStyle`) from [brightness], [tintShiftDeg], [saturationShift].
	replace Function of FillStyle is withEffects(Float is brightness, Float is tintShiftDeg, Float is saturationShift){
		return LinearFill(
			bounds: bounds,
			colorA: colorA,
			colorB: colorB,
			centerX: centerX,
			centerY: centerY,
			angleDeg: angleDeg,
			blendWidth: blendWidth,
			reflected: reflected,
			smooth: smooth,
			brightness: brightness,
			tintShiftDeg: tintShiftDeg,
			saturationShift: saturationShift
		);
	}

	## Computes/returns to json map (`Map of String to Any`).
	replace Function of Map of Any is toJsonMap(){
		local Map of Any is m: Map();
		local String is boundsStr: if({ bounds == GradientBounds:CIRCUMSCRIBE }, { 'circumscribe' }, { 'inscribe' });
		m:set(key: 'mode', value: 'linear');
		m:set(key: 'bounds', value: boundsStr);
		m:set(key: 'colorA', value: colorToJsonMap(c: colorA));
		m:set(key: 'colorB', value: colorToJsonMap(c: colorB));
		m:set(key: 'centerX', value: JsonNumber(rawText: centerX as String, isFloating: true));
		m:set(key: 'centerY', value: JsonNumber(rawText: centerY as String, isFloating: true));
		m:set(key: 'angleDeg', value: JsonNumber(rawText: angleDeg as String, isFloating: true));
		m:set(key: 'blendWidth', value: JsonNumber(rawText: blendWidth as String, isFloating: true));
		m:set(key: 'reflected', value: JsonBool(value: reflected));
		m:set(key: 'smooth', value: JsonNumber(rawText: smooth as String, isFloating: true));
		m:set(key: 'brightness', value: JsonNumber(rawText: brightness as String, isFloating: true));
		m:set(key: 'tintShiftDeg', value: JsonNumber(rawText: tintShiftDeg as String, isFloating: true));
		m:set(key: 'saturationShift', value: JsonNumber(rawText: saturationShift as String, isFloating: true));
		return m;
	}

	## Executes render rows with [pixelsPtr], [strideW], [x], [y], ....
	local Function of Float is evalLinearFastT(
		Float is u,
		Float is v,
		Float is ux,
		Float is uy,
		Float is linHalfSpan,
		Float is linEdge,
		Float is linLo,
		Float is linSpan,
		Float is b,
		Float is lo,
		Float is spanR,
		Boolean is reflected
	){
		local Float is proj: (u - centerX) * ux + (v - centerY) * uy;
		if { reflected } then {
			local Float is absP: if({ proj < 0.0 }, { 0.0 - proj }, { proj });
			local Float is dist: absP / linHalfSpan;
			if { b <= 0.001 } then { return if { dist <= 0.01 } then { 1.0 } else { 0.0 }; }
			if { b >= 0.999 } then { return 1.0; }
			return 1.0 - Color:clamp01(v: (dist - lo) / spanR);
		}
		local Float is pos: 0.5 + proj / (2.0 * linHalfSpan);
		if { b <= 0.001 } then { return if { pos >= 0.5 } then { 1.0 } else { 0.0 }; }
		if { b >= 0.999 } then { return 0.5; }
		if { b > 0.5 } then {
			if { pos <= linEdge } then { return Color:clamp01(v: pos / linEdge) * 0.5; }
			if { pos >= b } then { return 0.5 + Color:clamp01(v: (pos - b) / linEdge) * 0.5; }
			return 0.5;
		}
		return Color:clamp01(v: (pos - linLo) / linSpan);
	}

	local Function of Float is computeLinHalfSpan(Float is ux, Float is uy){
		local Float is linHalfSpan: 0.5;
		if { bounds == GradientBounds:CIRCUMSCRIBE } then {
			local Float is p00: (0.0 - centerX) * ux + (0.0 - centerY) * uy;
			local Float is p10: (1.0 - centerX) * ux + (0.0 - centerY) * uy;
			local Float is p01: (0.0 - centerX) * ux + (1.0 - centerY) * uy;
			local Float is p11: (1.0 - centerX) * ux + (1.0 - centerY) * uy;
			local Float is a00: if({ p00 < 0.0 }, { 0.0 - p00 }, { p00 });
			local Float is a10: if({ p10 < 0.0 }, { 0.0 - p10 }, { p10 });
			local Float is a01: if({ p01 < 0.0 }, { 0.0 - p01 }, { p01 });
			local Float is a11: if({ p11 < 0.0 }, { 0.0 - p11 }, { p11 });
			linHalfSpan: a00;
			if { a10 > linHalfSpan } then { linHalfSpan: a10; }
			if { a01 > linHalfSpan } then { linHalfSpan: a01; }
			if { a11 > linHalfSpan } then { linHalfSpan: a11; }
			if { linHalfSpan < 0.001 } then { linHalfSpan: 0.001; }
		}
		return linHalfSpan;
	}

	replace Function is renderRows(
		Int is pixelsPtr, Int is strideW,
		Int is x, Int is y, Int is w, Int is h,
		Int is yStart, Int is yEnd,
		Int is cX0, Int is cY0, Int is cX1, Int is cY1,
		Int is r
	){
		local Float is halfW: (w as Float) * 0.5;
		local Float is halfH: (h as Float) * 0.5;
		local Float is cx: (x as Float) + halfW;
		local Float is cy: (y as Float) + halfH;
		local Float is rf: r as Float;
		local Float is wf: w as Float;
		local Float is hf: h as Float;
		local Float is b: Color:clamp01(v: blendWidth);
		local Float is lo: if({ b > 0.5 }, { (b - 0.5) * 2.0 }, { 0.0 });
		local Float is hi: if({ b > 0.5 }, { 1.0 }, { b * 2.0 });
		local Float is spanR: if({ hi - lo < 0.001 }, { 0.001 }, { hi - lo });
		local Float is linLo: 0.5 - b;
		local Float is linHi: 0.5 + b;
		local Float is linSpan: if({ linHi - linLo < 0.001 }, { 0.001 }, { linHi - linLo });
		local Float is linEdge: 1.0 - b;
		local Float is rad: (angleDeg * pi()) / 180.0;
		local Float is ux: cos(value: rad);
		local Float is uy: sin(value: rad);
		local Float is linHalfSpan: computeLinHalfSpan(ux: ux, uy: uy);
		local Float is sm: Color:clamp01(v: smooth);
		local Boolean is useQuant: sm < 0.99;
		local Int is qSteps: 2 + (((sm * sm) * 254.0 + 0.5) as Int);
		local Float is qMaxIdx: (qSteps - 1) as Float;
		local Boolean is fastFx: tintShiftDeg == 0.0 && saturationShift == 0.0;
		local Int is aR: colorA:red();
		local Int is aG: colorA:green();
		local Int is aB: colorA:blue();
		local Int is aA: colorA:alpha();
		local Int is bR: colorB:red();
		local Int is bG: colorB:green();
		local Int is bB: colorB:blue();
		local Int is bA: colorB:alpha();
		local Int is py: yStart;
		while { py < yEnd } {
			local Float is v: ((py - y) as Float + 0.5) / hf;
			local Int is px: cX0;
			while { px < cX1 } {
				local Float is cov: 1.0;
				if { r > 0 } then {
					local Float is sd: roundBoxSd(px: (px as Float) + 0.5, py: (py as Float) + 0.5, cx: cx, cy: cy, halfW: halfW, halfH: halfH, r: rf);
					cov: Math:clamp01(val: 0.5 - sd);
				}
				if { cov > 0.0 } then {
					local Float is u: ((px - x) as Float + 0.5) / wf;
					if { fastFx } then {
						local Float is t: evalLinearFastT(
							u: u,
							v: v,
							ux: ux,
							uy: uy,
							linHalfSpan: linHalfSpan,
							linEdge: linEdge,
							linLo: linLo,
							linSpan: linSpan,
							b: b,
							lo: lo,
							spanR: spanR,
							reflected: reflected
						);
						if { useQuant } then {
							local Int is qi: ((t * qMaxIdx) + 0.5) as Int;
							t: (qi as Float) / qMaxIdx;
						}
						blendFastFxPixel(
							pixelsPtr: pixelsPtr,
							strideW: strideW,
							px: px,
							py: py,
							cX0: cX0,
							cY0: cY0,
							cX1: cX1,
							cY1: cY1,
							aR: aR,
							aG: aG,
							aB: aB,
							aA: aA,
							bR: bR,
							bG: bG,
							bB: bB,
							bA: bA,
							bri: brightness,
							t: t,
							cov: cov
						);
					} else {
						local Color is c: sampleAt(u: u, v: v);
						local Int is ab: (((c:alpha() as Float) * cov) + 0.5) as Int;
						blendDirect(
							pixelsPtr: pixelsPtr,
							strideW: strideW,
							px: px,
							py: py,
							cX0: cX0,
							cY0: cY0,
							cX1: cX1,
							cY1: cY1,
							srcR: c:red(),
							srcG: c:green(),
							srcB: c:blue(),
							srcA: ab
						);
					}
				}
				px: px + 1;
			}
			py: py + 1;
		}
	}
}
