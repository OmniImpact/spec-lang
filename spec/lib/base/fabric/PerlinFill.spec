#! Package base:fabric
#! Classic 2D gradient Perlin noise fill style with quintic fade, scale, rotation, contrast, and smoothing.

Class of FillStyle, FillStyleBase is PerlinFill{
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
	Float is scaleX: 0.5;
	Float is scaleY: 0.5;
	Float is angleDeg: 0.0;
	Float is contrast: 0.5;
	Float is smoothness: 0.5;
	Int is octaves: 1;
	Int is seed: 0;
	Float is brightness: 0.0;
	Float is tintShiftDeg: 0.0;
	Float is saturationShift: 0.0;

	## Initializes a new [PerlinFill] instance with [colorA].
	replace Function is init(
		Color is colorA: Color(r: 40, g: 44, b: 56),
		Color is colorB: Color(r: 90, g: 150, b: 235),
		Float is scaleX: 0.5,
		Float is scaleY: 0.5,
		Float is angleDeg: 0.0,
		Float is contrast: 0.5,
		Float is smoothness: 0.5,
		Int is octaves: 1,
		Int is seed: 0,
		Float is brightness: 0.0,
		Float is tintShiftDeg: 0.0,
		Float is saturationShift: 0.0
	){
		:colorA: colorA;
		:colorB: colorB;
		:scaleX: Color:clamp01(v: scaleX);
		:scaleY: Color:clamp01(v: scaleY);
		:angleDeg: angleDeg;
		:contrast: Color:clamp01(v: contrast);
		:smoothness: Color:clamp01(v: smoothness);
		:octaves: if({ octaves < 1 }, { 1 }, { if({ octaves > 4 }, { 4 }, { octaves }) });
		:seed: seed;
		:brightness: brightness;
		:tintShiftDeg: tintShiftDeg;
		:saturationShift: saturationShift;
	}

	## Computes/returns fill mode (`FillMode`).
	replace Function of FillMode is fillMode(){ return FillMode:PERLIN; }
	## Returns `true` when is solid.
	replace Function of Boolean is isSolid(){ return false; }
	## Returns `true` when is screen space.
	replace Function of Boolean is isScreenSpace(){ return true; }
	## Computes/returns cache key (`String`).
	replace Function of String is cacheKey(){
		return 'perlin|' . (colorA:toArgb() as String) . '|' . (colorB:toArgb() as String) . '|' . (scaleX as String) . '|' . (scaleY as String) . '|' . (angleDeg as String) . '|' . (contrast as String) . '|' . (smoothness as String) . '|' . (octaves as String) . '|' . (seed as String) . '|' . (brightness as String) . '|' . (tintShiftDeg as String) . '|' . (saturationShift as String);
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

	## Maps normalized scale control [norm] in [0, 1] to Perlin cell size in pixels (8..256).
	Function of Int is scalePx(Float is norm){
		local Float is c: Color:clamp01(v: norm);
		return 8 + (((c * c) * 248.0 + 0.5) as Int);
	}

	## Dot product of hashed 8-direction gradient at ([gx], [gy]) with offset ([dx], [dy]).
	local Function of Float is gradDot(Int is gx, Int is gy, Float is dx, Float is dy){
		local Int is h: ((gx * 374761393 + gy * 668265263 + :seed * 1442695041) ^ 1274126177) & 2147483647;
		h: ((h ^ (h >> 13)) * 1274126177) & 2147483647;
		local Int is g: (h ^ (h >> 16)) & 7;
		if({ g == 0 }, { return dx + dy; });
		if({ g == 1 }, { return dy - dx; });
		if({ g == 2 }, { return dx - dy; });
		if({ g == 3 }, { return 0.0 - dx - dy; });
		if({ g == 4 }, { return dx; });
		if({ g == 5 }, { return 0.0 - dx; });
		if({ g == 6 }, { return dy; });
		return 0.0 - dy;
	}

	local Function of Float is singlePerlinAt(Float is x, Float is y){
		local Int is ix: x as Int;
		if({ (ix as Float) > x }, { ix: ix - 1; });
		local Int is iy: y as Int;
		if({ (iy as Float) > y }, { iy: iy - 1; });
		local Float is fx: x - (ix as Float);
		local Float is fy: y - (iy as Float);
		local Float is u: fx * fx * fx * (fx * (fx * 6.0 - 15.0) + 10.0);
		local Float is v: fy * fy * fy * (fy * (fy * 6.0 - 15.0) + 10.0);

		local Float is n00: :gradDot(gx: ix, gy: iy, dx: fx, dy: fy);
		local Float is n10: :gradDot(gx: ix + 1, gy: iy, dx: fx - 1.0, dy: fy);
		local Float is n01: :gradDot(gx: ix, gy: iy + 1, dx: fx, dy: fy - 1.0);
		local Float is n11: :gradDot(gx: ix + 1, gy: iy + 1, dx: fx - 1.0, dy: fy - 1.0);

		local Float is nx0: n00 + (n10 - n00) * u;
		local Float is nx1: n01 + (n11 - n01) * u;
		return 0.5 + 0.5 * (nx0 + (nx1 - nx0) * v);
	}

	## Evaluates classic 2D Perlin gradient noise mapped to [0, 1] with octaves, contrast, and smoothness quantization.
	Function of Float is perlinAt(Float is x, Float is y){
		local Float is sum: 0.0;
		local Float is amp: 1.0;
		local Float is freq: 1.0;
		local Float is totalW: 0.0;
		local Int is oct: 0;
		while({ oct < :octaves }, {
			sum: sum + :singlePerlinAt(x: x * freq + (oct as Float) * 19.7, y: y * freq + (oct as Float) * 37.3) * amp;
			totalW: totalW + amp;
			amp: amp * 0.5;
			freq: freq * 2.03;
			oct: oct + 1;
		});
		local Float is raw: if({ totalW > 0.0 }, { sum / totalW }, { 0.5 });
		local Float is val: Color:clamp01(v: raw);
		local Float is dist: (if({ val < 0.5 }, { 0.5 - val }, { val - 0.5 })) * 2.0;

		local Float is b: Color:clamp01(v: contrast);
		local Float is t: 0.0;
		if({ b <= 0.001 }, {
			t: if({ dist <= 0.02 }, { 1.0 }, { 0.0 });
		}, {
		if({ b >= 0.999 }, {
			t: 1.0;
		}, {
			local Float is lo: if({ b > 0.5 }, { (b - 0.5) * 2.0 }, { 0.0 });
			local Float is hi: if({ b > 0.5 }, { 1.0 }, { b * 2.0 });
			local Float is span: if({ hi - lo < 0.001 }, { 0.001 }, { hi - lo });
			t: 1.0 - Color:clamp01(v: (dist - lo) / span);
		}); });
		return :quantizeSmooth(t: t, smooth: smoothness);
	}

	## Computes/returns sample at (`Color`) from [u], [v].
	replace Function of Color is sampleAt(Float is u, Float is v){
		return :sampleAtPx(lx: (Color:clamp01(v: u) * 256.0) as Int, ly: (Color:clamp01(v: v) * 256.0) as Int, w: 256, h: 256);
	}

	## Computes/returns sample at px (`Color`) from [lx], [ly], [w], [h].
	replace Function of Color is sampleAtPx(Int is lx, Int is ly, Int is w, Int is h){
		local Int is gw: :scalePx(norm: scaleX);
		local Int is gh: :scalePx(norm: scaleY);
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
		local Float is t: :perlinAt(x: rx / (gw as Float), y: ry / (gh as Float));
		return :applyEffects(c: colorA:mix(other: colorB, t: t));
	}

	## Computes/returns with effects (`FillStyle`) from [brightness], [tintShiftDeg], [saturationShift].
	replace Function of FillStyle is withEffects(Float is brightness, Float is tintShiftDeg, Float is saturationShift){
		return PerlinFill(
			colorA: colorA,
			colorB: colorB,
			scaleX: scaleX,
			scaleY: scaleY,
			angleDeg: angleDeg,
			contrast: contrast,
			smoothness: smoothness,
			octaves: octaves,
			seed: seed,
			brightness: brightness,
			tintShiftDeg: tintShiftDeg,
			saturationShift: saturationShift
		);
	}

	## Computes/returns to json map (`Map of String to Any`).
	replace Function of Map of String to Any is toJsonMap(){
		local Map of String to Any is m: Map:init();
		m:set(key: 'mode', value: 'perlin');
		m:set(key: 'colorA', value: :colorToJsonMap(c: colorA));
		m:set(key: 'colorB', value: :colorToJsonMap(c: colorB));
		m:set(key: 'scaleX', value: JsonNumber(rawText: scaleX as String, isFloating: true));
		m:set(key: 'scaleY', value: JsonNumber(rawText: scaleY as String, isFloating: true));
		m:set(key: 'angleDeg', value: JsonNumber(rawText: angleDeg as String, isFloating: true));
		m:set(key: 'contrast', value: JsonNumber(rawText: contrast as String, isFloating: true));
		m:set(key: 'smoothness', value: JsonNumber(rawText: smoothness as String, isFloating: true));
		m:set(key: 'octaves', value: JsonNumber(rawText: octaves as String, isFloating: false));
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
		local Int is gw: :scalePx(norm: scaleX);
		local Int is gh: :scalePx(norm: scaleY);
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
					local Float is t: :perlinAt(x: rx * invGw, y: ry * invGh);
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
