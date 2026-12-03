#! Package base:fabric
#! Simple, fast fractal Brownian motion (fBm) cloud noise fill style.

Class of FillStyle, FillStyleBase is CloudsFill{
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
	Color is colorB: Color(r: 90, g: 150, b: 235);
	Float is cloudWidth: 0.5;
	Float is cloudHeight: 0.5;
	Float is angleDeg: 0.0;
	Float is contrast: 0.5;
	Float is smoothness: 0.5;
	Int is octaves: 3;
	Float is persistence: 0.5;
	Float is lacunarity: 2.03;
	Int is seed: 0;
	Float is brightness: 0.0;
	Float is tintShiftDeg: 0.0;
	Float is saturationShift: 0.0;

	## Initializes a new [CloudsFill] instance with [colorA].
	replace Function is init(
		Color is colorA: Color(r: 40, g: 44, b: 56),
		Color is colorB: Color(r: 90, g: 150, b: 235),
		Float is cloudWidth: 0.5,
		Float is cloudHeight: 0.5,
		Float is angleDeg: 0.0,
		Float is contrast: 0.5,
		Float is smoothness: 0.5,
		Int is octaves: 3,
		Float is persistence: 0.5,
		Float is lacunarity: 2.03,
		Int is seed: 0,
		Float is brightness: 0.0,
		Float is tintShiftDeg: 0.0,
		Float is saturationShift: 0.0
	){
		:colorA: colorA;
		:colorB: colorB;
		:cloudWidth: Color:clamp01(v: cloudWidth);
		:cloudHeight: Color:clamp01(v: cloudHeight);
		:angleDeg: angleDeg;
		:contrast: Color:clamp01(v: contrast);
		:smoothness: Color:clamp01(v: smoothness);
		:octaves: if({ octaves < 1 }, { 1 }, { if({ octaves > 6 }, { 6 }, { octaves }) });
		:persistence: Math:clamp(val: persistence, minVal: 0.1, maxVal: 0.9);
		:lacunarity: Math:clamp(val: lacunarity, minVal: 1.2, maxVal: 3.5);
		:seed: seed;
		:brightness: brightness;
		:tintShiftDeg: tintShiftDeg;
		:saturationShift: saturationShift;
	}

	## Computes/returns fill mode (`FillMode`).
	replace Function of FillMode is fillMode(){ return FillMode:CLOUDS; }
	## Returns `true` when is solid.
	replace Function of Boolean is isSolid(){ return false; }
	## Returns `true` when is screen space.
	replace Function of Boolean is isScreenSpace(){ return true; }
	## Computes/returns cache key (`String`).
	replace Function of String is cacheKey(){
		return 'clouds|' . (colorA:toArgb() as String) . '|' . (colorB:toArgb() as String) . '|' . (cloudWidth as String) . '|' . (cloudHeight as String) . '|' . (angleDeg as String) . '|' . (contrast as String) . '|' . (smoothness as String) . '|' . (octaves as String) . '|' . (persistence as String) . '|' . (lacunarity as String) . '|' . (seed as String) . '|' . (brightness as String) . '|' . (tintShiftDeg as String) . '|' . (saturationShift as String);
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
	replace Function of Float is effectSmooth(){ return smoothness; }

	## Computes/returns apply effects (`Color`) from [c].
	replace Function of Color is applyEffects(Color is c){
		return :applyColorEffects(c: c, effTintDeg: tintShiftDeg, effSat: saturationShift, effBri: brightness);
	}

	## Maps normalized scale control [norm] in [0, 1] to base cloud period in pixels (8..256).
	Function of Int is scalePx(Float is norm){
		local Float is c: Color:clamp01(v: norm);
		return 8 + (((c * c) * 248.0 + 0.5) as Int);
	}

	## Fast deterministic hash in [0, 1] for integer lattice point ([gx], [gy]).
	local Function of Float is latticeVal(Int is gx, Int is gy){
		local Int is h: ((gx * 374761393 + gy * 668265263 + :seed * 1442695041) ^ 1274126177) & 2147483647;
		h: ((h ^ (h >> 13)) * 1274126177) & 2147483647;
		h: (h ^ (h >> 16)) & 2147483647;
		return ((h & 65535) as Float) / 65535.0;
	}

	## Smooth 2D value noise in [0, 1].
	local Function of Float is vnoise(Float is x, Float is y){
		local Int is ix: x as Int;
		if({ (ix as Float) > x }, { ix: ix - 1; });
		local Int is iy: y as Int;
		if({ (iy as Float) > y }, { iy: iy - 1; });
		local Float is fx: x - (ix as Float);
		local Float is fy: y - (iy as Float);
		local Float is sx: fx * fx * (3.0 - 2.0 * fx);
		local Float is sy: fy * fy * (3.0 - 2.0 * fy);
		local Float is v00: :latticeVal(gx: ix, gy: iy);
		local Float is v10: :latticeVal(gx: ix + 1, gy: iy);
		local Float is v01: :latticeVal(gx: ix, gy: iy + 1);
		local Float is v11: :latticeVal(gx: ix + 1, gy: iy + 1);
		local Float is vx0: v00 + (v10 - v00) * sx;
		local Float is vx1: v01 + (v11 - v01) * sx;
		return vx0 + (vx1 - vx0) * sy;
	}

	## Evaluates fractal Brownian motion noise in [0, 1] at lattice coordinates ([cx], [cy]).
	Function of Float is fractalFbm(Float is cx, Float is cy){
		local Float is sum: 0.0;
		local Float is amp: 1.0;
		local Float is freq: 1.0;
		local Float is totalW: 0.0;
		local Int is oct: 0;
		while({ oct < :octaves }, {
			sum: sum + :vnoise(x: cx * freq + (oct as Float) * 17.3, y: cy * freq + (oct as Float) * 31.7) * amp;
			totalW: totalW + amp;
			amp: amp * :persistence;
			freq: freq * :lacunarity;
			oct: oct + 1;
		});
		local Float is v: if({ totalW > 0.0 }, { sum / totalW }, { 0.5 });
		local Float is b: Color:clamp01(v: contrast);
		if({ b <= 0.001 }, {
			v: if({ v >= 0.5 }, { 1.0 }, { 0.0 });
		}, {
			local Float is halfB: b * 0.5;
			v: Color:clamp01(v: (v - (0.5 - halfB)) / b);
		});
		return :quantizeSmooth(t: v, smooth: smoothness);
	}

	## Computes/returns sample at (`Color`) from [u], [v].
	replace Function of Color is sampleAt(Float is u, Float is v){
		return :sampleAtPx(lx: (Color:clamp01(v: u) * 256.0) as Int, ly: (Color:clamp01(v: v) * 256.0) as Int, w: 256, h: 256);
	}

	## Computes/returns sample at px (`Color`) from [lx], [ly], [w], [h].
	replace Function of Color is sampleAtPx(Int is lx, Int is ly, Int is w, Int is h){
		local Int is gw: :scalePx(norm: cloudWidth);
		local Int is gh: :scalePx(norm: cloudHeight);
		local Float is lxf: lx as Float;
		local Float is lyf: ly as Float;
		local Float is rx: lxf;
		local Float is ry: lyf;
		if({ angleDeg != 0.0 }, {
			local Float is rad: ((0.0 - angleDeg) * pi()) / 180.0;
			local Float is ca: cos(value: rad);
			local Float is sa: sin(value: rad);
			rx: lxf * ca - lyf * sa;
			ry: lxf * sa + lyf * ca;
		});
		local Float is t: :fractalFbm(cx: rx / (gw as Float), cy: ry / (gh as Float));
		return :applyEffects(c: colorA:mix(other: colorB, t: t));
	}

	## Computes/returns with effects (`FillStyle`) from [brightness], [tintShiftDeg], [saturationShift].
	replace Function of FillStyle is withEffects(Float is brightness, Float is tintShiftDeg, Float is saturationShift){
		return CloudsFill(
			colorA: colorA,
			colorB: colorB,
			cloudWidth: cloudWidth,
			cloudHeight: cloudHeight,
			angleDeg: angleDeg,
			contrast: contrast,
			smoothness: smoothness,
			octaves: octaves,
			persistence: persistence,
			lacunarity: lacunarity,
			seed: seed,
			brightness: brightness,
			tintShiftDeg: tintShiftDeg,
			saturationShift: saturationShift
		);
	}

	## Computes/returns to json map (`Map of String to Any`).
	replace Function of Map of String to Any is toJsonMap(){
		local Map of String to Any is m: Map:init();
		m:set(key: 'mode', value: 'clouds');
		m:set(key: 'colorA', value: :colorToJsonMap(c: colorA));
		m:set(key: 'colorB', value: :colorToJsonMap(c: colorB));
		m:set(key: 'cloudWidth', value: JsonNumber(rawText: cloudWidth as String, isFloating: true));
		m:set(key: 'cloudHeight', value: JsonNumber(rawText: cloudHeight as String, isFloating: true));
		m:set(key: 'angleDeg', value: JsonNumber(rawText: angleDeg as String, isFloating: true));
		m:set(key: 'contrast', value: JsonNumber(rawText: contrast as String, isFloating: true));
		m:set(key: 'smoothness', value: JsonNumber(rawText: smoothness as String, isFloating: true));
		m:set(key: 'octaves', value: JsonNumber(rawText: octaves as String, isFloating: false));
		m:set(key: 'persistence', value: JsonNumber(rawText: persistence as String, isFloating: true));
		m:set(key: 'lacunarity', value: JsonNumber(rawText: lacunarity as String, isFloating: true));
		m:set(key: 'seed', value: JsonNumber(rawText: seed as String, isFloating: false));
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
		local Float is halfW: (w as Float) * 0.5;
		local Float is halfH: (h as Float) * 0.5;
		local Float is cx: (x as Float) + halfW;
		local Float is cy: (y as Float) + halfH;
		local Float is rf: r as Float;
		local Int is gw: :scalePx(norm: cloudWidth);
		local Int is gh: :scalePx(norm: cloudHeight);
		local Float is invGw: 1.0 / (gw as Float);
		local Float is invGh: 1.0 / (gh as Float);
		local Float is rad: (angleDeg * pi()) / 180.0;
		local Float is ux: cos(value: rad);
		local Float is uy: sin(value: rad);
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
		while({ py < yEnd }, {
			local Float is lyf: (py - y) as Float;
			local Int is px: cX0;
			while({ px < cX1 }, {
				local Float is cov: 1.0;
				if({ r > 0 }, {
					local Float is sd: :roundBoxSd(px: (px as Float) + 0.5, py: (py as Float) + 0.5, cx: cx, cy: cy, halfW: halfW, halfH: halfH, r: rf);
					cov: Math:clamp01(val: 0.5 - sd);
				});
				if({ cov > 0.0 }, {
					local Float is lxf: (px - x) as Float;
					local Float is rx: if({ angleDeg == 0.0 }, { lxf }, { lxf * ux + lyf * uy });
					local Float is ry: if({ angleDeg == 0.0 }, { lyf }, { (0.0 - lxf) * uy + lyf * ux });
					local Float is t: :fractalFbm(cx: rx * invGw, cy: ry * invGh);
					if({ fastFx }, {
						:blendFastFxPixel(pixelsPtr: pixelsPtr, strideW: strideW, px: px, py: py, cX0: cX0, cY0: cY0, cX1: cX1, cY1: cY1, aR: aR, aG: aG, aB: aB, aA: aA, bR: bR, bG: bG, bB: bB, bA: bA, bri: brightness, t: t, cov: cov);
					}, {
						local Color is c: :applyEffects(c: colorA:mix(other: colorB, t: t));
						local Int is ab: (((c:alpha() as Float) * cov) + 0.5) as Int;
						:blendDirect(pixelsPtr: pixelsPtr, strideW: strideW, px: px, py: py, cX0: cX0, cY0: cY0, cX1: cX1, cY1: cY1, srcR: c:red(), srcG: c:green(), srcB: c:blue(), srcA: ab);
					});
				});
				px: px + 1;
			});
			py: py + 1;
		});
	}
}
