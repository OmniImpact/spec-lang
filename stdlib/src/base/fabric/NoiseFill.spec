#! Package base:fabric
#! Procedural Noise fill style using a fast tileable Diamond-Square heightfield.

Class of FillStyle, FillStyleBase is NoiseFill{
	replace [String] is namespace: ['base', 'fabric'];

	merge [[String]] is using: [
		['base', 'sys', as Mem()],
		['base', 'math', as Math()],
		['base', 'struct', Map],
		['base', 'data', [JsonNumber]],
		['base', 'fabric', [Color, FillMode, FillStyle, FillStyleBase]]
	];

	Color is colorA: Color(r: 40, g: 44, b: 56);
	Color is colorB: Color(r: 90, g: 150, b: 235);
	Float is tileWidth: 0.5;
	Float is tileHeight: 0.5;
	Float is angleDeg: 0.0;
	Float is colorVariation: 0.5;
	Float is smoothness: 0.5;
	Float is roughness: 0.65;
	Int is seed: 0;
	Float is brightness: 0.0;
	Float is tintShiftDeg: 0.0;
	Float is saturationShift: 0.0;

	## Initializes a new [NoiseFill] instance with [colorA].
	replace Function is init(
		Color is colorA: Color(r: 40, g: 44, b: 56),
		Color is colorB: Color(r: 90, g: 150, b: 235),
		Float is tileWidth: 0.5,
		Float is tileHeight: 0.5,
		Float is angleDeg: 0.0,
		Float is colorVariation: 0.5,
		Float is smoothness: 0.5,
		Float is roughness: 0.65,
		Int is seed: 0,
		Float is brightness: 0.0,
		Float is tintShiftDeg: 0.0,
		Float is saturationShift: 0.0
	){
		:colorA: colorA;
		:colorB: colorB;
		:tileWidth: Color:clamp01(v: tileWidth);
		:tileHeight: Color:clamp01(v: tileHeight);
		:angleDeg: angleDeg;
		:colorVariation: Color:clamp01(v: colorVariation);
		:smoothness: Color:clamp01(v: smoothness);
		:roughness: Math:clamp(val: roughness, minVal: 0.1, maxVal: 1.5);
		:seed: seed;
		:brightness: brightness;
		:tintShiftDeg: tintShiftDeg;
		:saturationShift: saturationShift;
	}

	## Computes/returns fill mode (`FillMode`).
	replace Function of FillMode is fillMode(){ return FillMode:NOISE; }
	## Returns `true` when is solid.
	replace Function of Boolean is isSolid(){ return false; }
	## Returns `true` when is screen space.
	replace Function of Boolean is isScreenSpace(){ return true; }
	## Computes/returns cache key (`String`).
	replace Function of String is cacheKey(){
		return "noise|{{colorA:toArgb()}}|{{colorB:toArgb()}}|{{tileWidth}}|{{tileHeight}}|{{angleDeg}}|{{colorVariation}}|{{smoothness}}|{{roughness}}|{{seed}}|{{brightness}}|{{tintShiftDeg}}|{{saturationShift}}";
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
		return applyColorEffects(c: c, effTintDeg: tintShiftDeg, effSat: saturationShift, effBri: brightness);
	}

	## Maps normalized scale control [norm] in [0, 1] to Diamond-Square tile size in pixels (32..1024).
	Function of Int is tileSizePx(Float is norm){
		local Float is c: Color:clamp01(v: norm);
		return 32 + (((c * c) * 992.0 + 0.5) as Int);
	}

	## Deterministic signed random value in [-1, 1] for Diamond-Square step.
	local Function of Float is dsRand(Int is x, Int is y, Int is salt){
		local Int is h: ((x * 374761393 + y * 668265263 + (salt + seed * 131) * 1442695041) ^ 1274126177) & 2147483647;
		h: ((h ^ (h >> 13)) * 1274126177) & 2147483647;
		h: (h ^ (h >> 16)) & 2147483647;
		return (((h & 65535) as Float) / 32767.5) - 1.0;
	}

	## Generates a 128x128 wrapping Diamond-Square heightfield normalized to [0, 1].
	## Caller must free the returned pointer with [Mem:free].
	local Function of Int is buildDiamondSquareTile(){
		local Int is n: 128;
		local Int is mask: 127;
		local Int is count: n * n;
		local Int is buf: Mem:alloc(bytes: count * 8);
		Mem:storeF64(ptr: buf, byteOffset: 0, val: 0.5);

		local Float is sm: Color:clamp01(v: smoothness);
		local Float is decay: 0.75 - sm * 0.30;
		local Float is amp: roughness;
		local Int is step: n;
		while { step >= 2 } {
			local Int is half: step / 2;
			# Diamond step
			local Int is y: 0;
			while { y < n } {
				local Int is y2: (y + step) & mask;
				local Int is x: 0;
				while { x < n } {
					local Int is x2: (x + step) & mask;
					local Float is c00: Mem:loadF64(ptr: buf, byteOffset: (y * n + x) * 8);
					local Float is c10: Mem:loadF64(ptr: buf, byteOffset: (y * n + x2) * 8);
					local Float is c01: Mem:loadF64(ptr: buf, byteOffset: (y2 * n + x) * 8);
					local Float is c11: Mem:loadF64(ptr: buf, byteOffset: (y2 * n + x2) * 8);
					local Float is avg: (c00 + c10 + c01 + c11) * 0.25;
					local Int is mx: x + half;
					local Int is my: y + half;
					Mem:storeF64(ptr: buf, byteOffset: (my * n + mx) * 8, val: avg + dsRand(x: mx, y: my, salt: step) * amp);
					x: x + step;
				}
				y: y + step;
			}

			# Square step
			y: 0;
			while { y < n } {
				local Int is ym: (y - half) & mask;
				local Int is yp: (y + half) & mask;
				local Int is xStart: if({ (y & half) == 0 }, { half }, { 0 });
				local Int is x: xStart;
				while { x < n } {
					local Int is xm: (x - half) & mask;
					local Int is xp: (x + half) & mask;
					local Float is l: Mem:loadF64(ptr: buf, byteOffset: (y * n + xm) * 8);
					local Float is rVal: Mem:loadF64(ptr: buf, byteOffset: (y * n + xp) * 8);
					local Float is u: Mem:loadF64(ptr: buf, byteOffset: (ym * n + x) * 8);
					local Float is d: Mem:loadF64(ptr: buf, byteOffset: (yp * n + x) * 8);
					local Float is avg: (l + rVal + u + d) * 0.25;
					Mem:storeF64(ptr: buf, byteOffset: (y * n + x) * 8, val: avg + dsRand(x: x, y: y, salt: step + 7) * amp);
					x: x + step;
				}
				y: y + half;
			}

			step: half;
			amp: amp * decay;
		}

		# Normalize to [0, 1]
		local Float is minV: 1000000.0;
		local Float is maxV: -1000000.0;
		local Int is i: 0;
		while { i < count } {
			local Float is v: Mem:loadF64(ptr: buf, byteOffset: i * 8);
			if { v < minV } then { minV: v; }
			if { v > maxV } then { maxV: v; }
			i: i + 1;
		}
		local Float is span: maxV - minV;
		local Float is invSpan: if({ span > 0.0001 }, { 1.0 / span }, { 1.0 });
		i: 0;
		while { i < count } {
			local Float is v: (Mem:loadF64(ptr: buf, byteOffset: i * 8) - minV) * invSpan;
			Mem:storeF64(ptr: buf, byteOffset: i * 8, val: v);
			i: i + 1;
		}
		return buf;
	}

	local Function of Int is floorToInt(Float is v){
		local Int is i: toInt(value: v);
		if { (i as Float) > v } then { return i - 1; }
		return i;
	}

	local Function of Float is sampleTile(Int is buf, Float is tx, Float is ty){
		local Int is ix0: floorToInt(v: tx);
		local Int is iy0: floorToInt(v: ty);
		local Int is x0: ix0 & 127;
		local Int is y0: iy0 & 127;
		local Float is v00: Mem:loadF64(ptr: buf, byteOffset: ((y0 << 7) | x0) * 8);
		local Int is x1: (x0 + 1) & 127;
		local Int is y1: (y0 + 1) & 127;
		local Float is fx: tx - (ix0 as Float);
		local Float is fy: ty - (iy0 as Float);
		local Float is sx: fx * fx * (3.0 - 2.0 * fx);
		local Float is sy: fy * fy * (3.0 - 2.0 * fy);
		local Float is v10: Mem:loadF64(ptr: buf, byteOffset: ((y0 << 7) | x1) * 8);
		local Float is v01: Mem:loadF64(ptr: buf, byteOffset: ((y1 << 7) | x0) * 8);
		local Float is v11: Mem:loadF64(ptr: buf, byteOffset: ((y1 << 7) | x1) * 8);
		local Float is vx0: v00 + (v10 - v00) * sx;
		local Float is vx1: v01 + (v11 - v01) * sx;
		return vx0 + (vx1 - vx0) * sy;
	}

	local Function of Color is evalCragColor(Float is t){
		local Float is b: Color:clamp01(v: colorVariation);
		local Float is briAmt: Color:clamp01(v: b * 2.0);
		local Float is hueAmt: Color:clamp01(v: (b - 0.5) * 2.0);
		local Float is nVar: (t - 0.5) * 2.0;
		local Color is base: colorA:mix(other: colorB, t: t);
		if { hueAmt > 0.001 } then {
			base: base:saturate(amount: hueAmt * 0.35);
		}
		return applyColorEffects(
			c: base,
			effTintDeg: tintShiftDeg + nVar * hueAmt * 120.0,
			effSat: saturationShift,
			effBri: brightness + nVar * briAmt * 0.28
		);
	}

	## Computes/returns sample at (`Color`) from [u], [v].
	replace Function of Color is sampleAt(Float is u, Float is v){
		return sampleAtPx(lx: (Color:clamp01(v: u) * 256.0) as Int, ly: (Color:clamp01(v: v) * 256.0) as Int, w: 256, h: 256);
	}

	## Computes/returns sample at px (`Color`) from [lx], [ly], [w], [h].
	replace Function of Color is sampleAtPx(Int is lx, Int is ly, Int is w, Int is h){
		local Int is buf: buildDiamondSquareTile();
		local Float is txScale: 128.0 / (:tileSizePx(norm: tileWidth) as Float);
		local Float is tyScale: 128.0 / (:tileSizePx(norm: tileHeight) as Float);
		local Float is lxf: lx as Float;
		local Float is lyf: ly as Float;
		local Float is rx: lxf;
		local Float is ry: lyf;
		if { angleDeg != 0.0 } then {
			local Float is rad: ((0.0 - angleDeg) * pi()) / 180.0;
			local Float is ca: cos(value: rad);
			local Float is sa: sin(value: rad);
			rx: lxf * ca - lyf * sa;
			ry: lxf * sa + lyf * ca;
		}
		local Float is t: sampleTile(buf: buf, tx: rx * txScale, ty: ry * tyScale);
		Mem:free(ptr: buf);
		return evalCragColor(t: t);
	}

	local Function is blendHueShiftedNoisePixel(
		Int is pixelsPtr, Int is strideW, Int is px, Int is py, Int is cX0, Int is cY0, Int is cX1, Int is cY1,
		Int is aR, Int is aG, Int is aB, Int is aA, Int is bR, Int is bG, Int is bB, Int is bA,
		Float is t, Float is nVar, Float is hueAmt, Float is effBri, Float is cov
	){
		local Float is rr: (aR as Float) + ((bR - aR) as Float) * t;
		local Float is gg: (aG as Float) + ((bG - aG) as Float) * t;
		local Float is bb: (aB as Float) + ((bB - aB) as Float) * t;
		local Float is aa: (aA as Float) + ((bA - aA) as Float) * t;
		local Float is avg: (rr + gg + bb) * 0.3333333;
		local Float is dr: rr - avg;
		local Float is dg: gg - avg;
		local Float is db: bb - avg;
		local Float is adSum: (if({ dr < 0.0 }, { 0.0 - dr }, { dr })) + (if({ dg < 0.0 }, { 0.0 - dg }, { dg })) + (if({ db < 0.0 }, { 0.0 - db }, { db }));
		if { adSum < 24.0 } then {
			dr: dr + hueAmt * 42.0;
			dg: dg - hueAmt * 21.0;
			db: db - hueAmt * 21.0;
		}
		local Float is theta: nVar * hueAmt * 2.1;
		local Float is ct: cos(value: theta);
		local Float is st: sin(value: theta) * 0.577350269;
		rr: avg + dr * ct + st * (db - dg);
		gg: avg + dg * ct + st * (dr - db);
		bb: avg + db * ct + st * (dg - dr);
		if { effBri > 0.0 } then {
			local Float is amt: if({ effBri > 1.0 }, { 1.0 }, { effBri });
			rr: rr + (255.0 - rr) * amt;
			gg: gg + (255.0 - gg) * amt;
			bb: bb + (255.0 - bb) * amt;
		} else { if { effBri < 0.0 } then {
			local Float is amt: if({ effBri < -1.0 }, { 1.0 }, { 0.0 - effBri });
			local Float is keep: 1.0 - amt;
			rr: rr * keep;
			gg: gg * keep;
			bb: bb * keep;
		} }
		local Int is ir: (rr + 0.5) as Int;
		local Int is ig: (gg + 0.5) as Int;
		local Int is ib: (bb + 0.5) as Int;
		local Int is ia: ((aa * cov) + 0.5) as Int;
		if { ir < 0 } then { ir: 0; } if { ir > 255 } then { ir: 255; }
		if { ig < 0 } then { ig: 0; } if { ig > 255 } then { ig: 255; }
		if { ib < 0 } then { ib: 0; } if { ib > 255 } then { ib: 255; }
		if { ia < 0 } then { ia: 0; } if { ia > 255 } then { ia: 255; }
		blendDirect(pixelsPtr: pixelsPtr, strideW: strideW, px: px, py: py, cX0: cX0, cY0: cY0, cX1: cX1, cY1: cY1, srcR: ir, srcG: ig, srcB: ib, srcA: ia);
	}

	## Computes/returns with effects (`FillStyle`) from [brightness], [tintShiftDeg], [saturationShift].
	replace Function of FillStyle is withEffects(Float is brightness, Float is tintShiftDeg, Float is saturationShift){
		return NoiseFill(
			colorA: colorA,
			colorB: colorB,
			tileWidth: tileWidth,
			tileHeight: tileHeight,
			angleDeg: angleDeg,
			colorVariation: colorVariation,
			smoothness: smoothness,
			roughness: roughness,
			seed: seed,
			brightness: brightness,
			tintShiftDeg: tintShiftDeg,
			saturationShift: saturationShift
		);
	}

	## Computes/returns to json map (`Map of String to Any`).
	replace Function of Map of Any is toJsonMap(){
		local Map of Any is m: Map();
		m:set(key: 'mode', value: 'noise');
		m:set(key: 'colorA', value: colorToJsonMap(c: colorA));
		m:set(key: 'colorB', value: colorToJsonMap(c: colorB));
		m:set(key: 'tileWidth', value: JsonNumber(rawText: tileWidth as String, isFloating: true));
		m:set(key: 'tileHeight', value: JsonNumber(rawText: tileHeight as String, isFloating: true));
		m:set(key: 'angleDeg', value: JsonNumber(rawText: angleDeg as String, isFloating: true));
		m:set(key: 'colorVariation', value: JsonNumber(rawText: colorVariation as String, isFloating: true));
		m:set(key: 'smoothness', value: JsonNumber(rawText: smoothness as String, isFloating: true));
		m:set(key: 'roughness', value: JsonNumber(rawText: roughness as String, isFloating: true));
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
		local Int is buf: buildDiamondSquareTile();
		local Float is halfW: (w as Float) * 0.5;
		local Float is halfH: (h as Float) * 0.5;
		local Float is cx: (x as Float) + halfW;
		local Float is cy: (y as Float) + halfH;
		local Float is rf: r as Float;
		local Float is txScale: 128.0 / (:tileSizePx(norm: tileWidth) as Float);
		local Float is tyScale: 128.0 / (:tileSizePx(norm: tileHeight) as Float);
		local Float is b: Color:clamp01(v: colorVariation);
		local Float is briAmt: Color:clamp01(v: b * 2.0);
		local Float is hueAmt: Color:clamp01(v: (b - 0.5) * 2.0);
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
		while { py < yEnd } {
			local Float is lyf: (py - y) as Float;
			local Int is px: cX0;
			while { px < cX1 } {
				local Float is cov: 1.0;
				if { r > 0 } then {
					local Float is sd: roundBoxSd(px: (px as Float) + 0.5, py: (py as Float) + 0.5, cx: cx, cy: cy, halfW: halfW, halfH: halfH, r: rf);
					cov: Math:clamp01(val: 0.5 - sd);
				}
				if { cov > 0.0 } then {
					local Float is lxf: (px - x) as Float;
					local Float is rx: if({ angleDeg == 0.0 }, { lxf }, { lxf * ux + lyf * uy });
					local Float is ry: if({ angleDeg == 0.0 }, { lyf }, { (0.0 - lxf) * uy + lyf * ux });
					local Float is t: sampleTile(buf: buf, tx: rx * txScale, ty: ry * tyScale);
					if { fastFx } then {
						local Float is nVar: (t - 0.5) * 2.0;
						local Float is effBri: brightness + nVar * briAmt * 0.28;
						if { hueAmt <= 0.001 } then {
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
								bri: effBri,
								t: t,
								cov: cov
							);
						} else {
							blendHueShiftedNoisePixel(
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
								t: t,
								nVar: nVar,
								hueAmt: hueAmt,
								effBri: effBri,
								cov: cov
							);
						}
					} else {
						local Color is c: evalCragColor(t: t);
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
		Mem:free(ptr: buf);
	}
}
