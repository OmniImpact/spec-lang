#! Package base:fabric
#! Radial gradient fill style with centerpoint, blend width, reflected mode, and color effects.

Class of FillStyle, FillStyleBase is RadialFill{
	replace [String] is namespace: ['base', 'fabric'];

	merge [[String]] is using: [
		['base', 'sys', as Cpu()],
		['base', 'sys', as Mem()],
		['base', 'sys', as Simd()],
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
	Float is blendWidth: 0.5;
	Boolean is reflected: false;
	Float is smooth: 0.5;
	Float is brightness: 0.0;
	Float is tintShiftDeg: 0.0;
	Float is saturationShift: 0.0;

	## Initializes a new [RadialFill] instance with [bounds], [colorA].
	replace Function is init(
		GradientBounds is bounds: GradientBounds:INSCRIBE,
		Color is colorA: Color(r: 40, g: 44, b: 56),
		Color is colorB: Color(r: 90, g: 150, b: 235),
		Float is centerX: 0.5,
		Float is centerY: 0.5,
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
		:blendWidth: Color:clamp01(v: blendWidth);
		:reflected: reflected;
		:smooth: Color:clamp01(v: smooth);
		:brightness: brightness;
		:tintShiftDeg: tintShiftDeg;
		:saturationShift: saturationShift;
	}

	## Computes/returns fill mode (`FillMode`).
	replace Function of FillMode is fillMode(){ return FillMode:RADIAL; }
	## Returns `true` when is solid.
	replace Function of Boolean is isSolid(){ return false; }
	## Returns `true` when is screen space.
	replace Function of Boolean is isScreenSpace(){ return false; }
	## Computes/returns cache key (`String`).
	replace Function of String is cacheKey(){
		return "radial|{{bounds:ordinal()}}|{{colorA:toArgb()}}|{{colorB:toArgb()}}|{{centerX}}|{{centerY}}|{{blendWidth}}|{{reflected}}|{{smooth}}|{{brightness}}|{{tintShiftDeg}}|{{saturationShift}}";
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
		local Float is dx: u - centerX;
		local Float is dy: v - centerY;
		local Float is radMaxD: 0.5;
		if { bounds == GradientBounds:CIRCUMSCRIBE } then {
			local Float is mx: if({ centerX > 1.0 - centerX }, { centerX }, { 1.0 - centerX });
			local Float is my: if({ centerY > 1.0 - centerY }, { centerY }, { 1.0 - centerY });
			radMaxD: sqrt(value: mx * mx + my * my);
			if { radMaxD < 0.001 } then { radMaxD: 0.001; }
		}
		local Float is dist: sqrt(value: dx * dx + dy * dy) / radMaxD;
		if { b <= 0.001 } then {
			t: if({ dist <= 0.001 }, { 0.0 }, { 1.0 });
		} else { if { b >= 0.999 } then {
			t: 0.0;
		} else {
			local Float is lo: if({ b > 0.5 }, { (b - 0.5) * 2.0 }, { 0.0 });
			local Float is hi: if({ b > 0.5 }, { 1.0 }, { b * 2.0 });
			local Float is span: if({ hi - lo < 0.001 }, { 0.001 }, { hi - lo });
			t: Color:clamp01(v: (dist - lo) / span);
		} }
		if { reflected } then { t: 1.0 - t; }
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
		return RadialFill(
			bounds: bounds,
			colorA: colorA,
			colorB: colorB,
			centerX: centerX,
			centerY: centerY,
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
		m:set(key: 'mode', value: 'radial');
		m:set(key: 'bounds', value: boundsStr);
		m:set(key: 'colorA', value: colorToJsonMap(c: colorA));
		m:set(key: 'colorB', value: colorToJsonMap(c: colorB));
		m:set(key: 'centerX', value: JsonNumber(rawText: centerX as String, isFloating: true));
		m:set(key: 'centerY', value: JsonNumber(rawText: centerY as String, isFloating: true));
		m:set(key: 'blendWidth', value: JsonNumber(rawText: blendWidth as String, isFloating: true));
		m:set(key: 'reflected', value: JsonBool(value: reflected));
		m:set(key: 'smooth', value: JsonNumber(rawText: smooth as String, isFloating: true));
		m:set(key: 'brightness', value: JsonNumber(rawText: brightness as String, isFloating: true));
		m:set(key: 'tintShiftDeg', value: JsonNumber(rawText: tintShiftDeg as String, isFloating: true));
		m:set(key: 'saturationShift', value: JsonNumber(rawText: saturationShift as String, isFloating: true));
		return m;
	}

	local Function is renderScalarPixel(
		Int is pixelsPtr, Int is strideW, Int is px, Int is py, Int is cX0, Int is cY0, Int is cX1, Int is cY1,
		Float is u, Float is v, Float is cov, Boolean is fastFx, Float is radMaxD, Float is b, Float is lo, Float is spanR,
		Boolean is reflected, Boolean is useQuant, Float is qMaxIdx,
		Int is aR, Int is aG, Int is aB, Int is aA, Int is bR, Int is bG, Int is bB, Int is bA
	){
		if { !fastFx } then {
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
			return;
		}
		local Float is dx: u - centerX;
		local Float is dy: v - centerY;
		local Float is dist: sqrt(value: dx * dx + dy * dy) / radMaxD;
		local Float is t: 0.0;
		if { b <= 0.001 } then {
			t: if({ dist <= 0.001 }, { 0.0 }, { 1.0 });
		} else { if { b >= 0.999 } then {
			t: 0.0;
		} else {
			t: Color:clamp01(v: (dist - lo) / spanR);
		} }
		if { reflected } then { t: 1.0 - t; }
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
	}

	local Function is renderSimdRow4(
		Int is pixelsPtr, Int is strideW, Int is px, Int is py, Int is cX0, Int is cY0, Int is cX1, Int is cY1,
		Float is invWf, Float is centerX, Float is invRadMaxD, Float is invSpanR,
		Int is sDx, Int is sDist, Int is sDy2, Int is sT, Int is sLo,
		Boolean is reflected, Boolean is useQuant, Float is qMaxIdx,
		Int is aR, Int is aG, Int is aB, Int is aA, Int is bR, Int is bG, Int is bB, Int is bA, Int is x, Float is wf
	){
		local Float is dx0: ((px - x) as Float + 0.5) * invWf - centerX;
		Mem:storeF64(ptr: sDx, byteOffset: 0, val: dx0);
		Mem:storeF64(ptr: sDx, byteOffset: 8, val: dx0 + invWf);
		Mem:storeF64(ptr: sDx, byteOffset: 16, val: dx0 + invWf * 2.0);
		Mem:storeF64(ptr: sDx, byteOffset: 24, val: dx0 + invWf * 3.0);
		Simd:mul4(dst: sDist, a: sDx, b: sDx);
		Simd:add4(dst: sDist, a: sDist, b: sDy2);
		Simd:sqrt4(dst: sDist, a: sDist);
		Simd:scale4(dst: sDist, a: sDist, scalar: invRadMaxD);
		Simd:sub4(dst: sT, a: sDist, b: sLo);
		Simd:scale4(dst: sT, a: sT, scalar: invSpanR);
		Simd:clamp4(dst: sT, a: sT, lo: 0.0, hi: 1.0);
		local Int is lane: 0;
		while { lane < 4 } {
			local Float is tl: Mem:loadF64(ptr: sT, byteOffset: lane * 8);
			if { reflected } then { tl: 1.0 - tl; }
			if { useQuant } then {
				local Int is qi: ((tl * qMaxIdx) + 0.5) as Int;
				tl: (qi as Float) / qMaxIdx;
			}
			blendFastFxPixel(
				pixelsPtr: pixelsPtr,
				strideW: strideW,
				px: px + lane,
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
				t: tl,
				cov: 1.0
			);
			lane: lane + 1;
		}
	}

	## Executes render rows with [pixelsPtr], [strideW], [x], [y], ....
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
		local Float is radMaxD: 0.5;
		if { bounds == GradientBounds:CIRCUMSCRIBE } then {
			local Float is mx: if({ centerX > 1.0 - centerX }, { centerX }, { 1.0 - centerX });
			local Float is my: if({ centerY > 1.0 - centerY }, { centerY }, { 1.0 - centerY });
			radMaxD: sqrt(value: mx * mx + my * my);
			if { radMaxD < 0.001 } then { radMaxD: 0.001; }
		}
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

		local Boolean is useRadialSimd: Cpu:hasSimd() && fastFx && b > 0.001 && b < 0.999 && (cX1 - cX0) >= 4;
		local Int is simdScratch: 0;
		local Int is sDx: 0;
		local Int is sDy2: 0;
		local Int is sDist: 0;
		local Int is sLo: 0;
		local Int is sT: 0;
		local Float is invWf: 1.0 / wf;
		local Float is invRadMaxD: 1.0 / radMaxD;
		local Float is invSpanR: 1.0 / spanR;
		if { useRadialSimd } then {
			simdScratch: Mem:alloc(bytes: 160);
			sDx: simdScratch;
			sDy2: simdScratch + 32;
			sDist: simdScratch + 64;
			sLo: simdScratch + 96;
			sT: simdScratch + 128;
			Simd:fill4(dst: sLo, val: lo);
		}

		local Int is py: yStart;
		while { py < yEnd } {
			local Float is v: ((py - y) as Float + 0.5) / hf;
			local Int is inX0: cX0;
			local Int is inX1: cX1;
			if { r > 0 && (py < y + r || py >= y + h - r) } then {
				if { x + r > inX0 } then { inX0: x + r; }
				if { x + w - r < inX1 } then { inX1: x + w - r; }
			}
			if { useRadialSimd } then {
				local Float is dyRow: v - centerY;
				Simd:fill4(dst: sDy2, val: dyRow * dyRow);
			}
			local Int is px: cX0;
			while { px < cX1 } {
				if { useRadialSimd && px >= inX0 && px + 4 <= inX1 } then {
					renderSimdRow4(
						pixelsPtr: pixelsPtr, strideW: strideW, px: px, py: py, cX0: cX0, cY0: cY0, cX1: cX1, cY1: cY1,
						invWf: invWf, centerX: centerX, invRadMaxD: invRadMaxD, invSpanR: invSpanR,
						sDx: sDx, sDist: sDist, sDy2: sDy2, sT: sT, sLo: sLo,
						reflected: reflected, useQuant: useQuant, qMaxIdx: qMaxIdx,
						aR: aR, aG: aG, aB: aB, aA: aA, bR: bR, bG: bG, bB: bB, bA: bA, x: x, wf: wf
					);
					px: px + 4;
				} else {
					local Float is cov: 1.0;
					if { r > 0 } then {
						local Float is sd: roundBoxSd(px: (px as Float) + 0.5, py: (py as Float) + 0.5, cx: cx, cy: cy, halfW: halfW, halfH: halfH, r: rf);
						cov: Math:clamp01(val: 0.5 - sd);
					}
					if { cov > 0.0 } then {
						local Float is u: ((px - x) as Float + 0.5) / wf;
						renderScalarPixel(
							pixelsPtr: pixelsPtr, strideW: strideW, px: px, py: py, cX0: cX0, cY0: cY0, cX1: cX1, cY1: cY1,
							u: u, v: v, cov: cov, fastFx: fastFx, radMaxD: radMaxD, b: b, lo: lo, spanR: spanR,
							reflected: reflected, useQuant: useQuant, qMaxIdx: qMaxIdx,
							aR: aR, aG: aG, aB: aB, aA: aA, bR: bR, bG: bG, bB: bB, bA: bA
						);
					}
					px: px + 1;
				}
			}
			py: py + 1;
		}
		if { simdScratch != 0 } then {
			Mem:free(ptr: simdScratch);
		}
	}
}
