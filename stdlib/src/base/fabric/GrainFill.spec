#! Package base:fabric
#! Procedural noise grain fill style with independent X/Y grain spacing, rotation, smoothness, and brightness/hue variation.

Class of FillStyle, FillStyleBase is GrainFill{
	replace [String] is namespace: ['base', 'fabric'];

	merge [[String]] is using: [
		['base', 'math', as Math()],
		['base', 'struct', Map],
		['base', 'data', [JsonNumber]],
		['base', 'fabric', [Color, FillMode, FillStyle, FillStyleBase]]
	];

	Color is colorA: Color(r: 40, g: 44, b: 56);
	Color is colorB: Color(r: 90, g: 150, b: 235);
	Float is grainWidth: 0.5;
	Float is grainHeight: 0.5;
	Float is angleDeg: 0.0;
	Float is colorVariation: 0.5;
	Float is edgeSoftness: 0.5;
	Float is hueVariation: 0.5;
	Int is seed: 0;
	Float is brightness: 0.0;
	Float is tintShiftDeg: 0.0;
	Float is saturationShift: 0.0;

	## Initializes a new [GrainFill] instance with [colorA].
	replace Function is init(
		Color is colorA: Color(r: 40, g: 44, b: 56),
		Color is colorB: Color(r: 90, g: 150, b: 235),
		Float is grainWidth: 0.5,
		Float is grainHeight: 0.5,
		Float is angleDeg: 0.0,
		Float is colorVariation: 0.5,
		Float is edgeSoftness: 0.5,
		Float is hueVariation: 0.5,
		Int is seed: 0,
		Float is brightness: 0.0,
		Float is tintShiftDeg: 0.0,
		Float is saturationShift: 0.0
	){
		:colorA: colorA;
		:colorB: colorB;
		:grainWidth: Color:clamp01(v: grainWidth);
		:grainHeight: Color:clamp01(v: grainHeight);
		:angleDeg: angleDeg;
		:colorVariation: Color:clamp01(v: colorVariation);
		:edgeSoftness: Color:clamp01(v: edgeSoftness);
		:hueVariation: Color:clamp01(v: hueVariation);
		:seed: seed;
		:brightness: brightness;
		:tintShiftDeg: tintShiftDeg;
		:saturationShift: saturationShift;
	}

	## Computes/returns fill mode (`FillMode`).
	replace Function of FillMode is fillMode(){ return FillMode:GRAIN; }
	## Returns `true` when is solid.
	replace Function of Boolean is isSolid(){ return false; }
	## Returns `true` when is screen space.
	replace Function of Boolean is isScreenSpace(){ return true; }
	## Computes/returns cache key (`String`).
	replace Function of String is cacheKey(){
		return "grain|{{colorA:toArgb()}}|{{colorB:toArgb()}}|{{grainWidth}}|{{grainHeight}}|{{angleDeg}}|{{colorVariation}}|{{edgeSoftness}}|{{hueVariation}}|{{seed}}|{{brightness}}|{{tintShiftDeg}}|{{saturationShift}}";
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
	replace Function of Float is effectSmooth(){ return edgeSoftness; }

	## Computes/returns apply effects (`Color`) from [c].
	replace Function of Color is applyEffects(Color is c){
		return applyColorEffects(c: c, effTintDeg: tintShiftDeg, effSat: saturationShift, effBri: brightness);
	}

	## Maps normalized spacing control [norm] in [0, 1] to grain-to-grain distance in pixels (1..256).
	Function of Int is grainSizePx(Float is norm){
		local Float is c: Color:clamp01(v: norm);
		return 1 + (((c * c) * 255.0 + 0.5) as Int);
	}

	## Fast deterministic integer hash for a 2D grain cell.
	Function of Int is grainHash(Int is gx, Int is gy){
		local Int is h: ((gx * 374761393 + gy * 668265263 + seed * 1442695041) ^ 1274126177) & 2147483647;
		h: ((h ^ (h >> 13)) * 1274126177) & 2147483647;
		return (h ^ (h >> 16)) & 2147483647;
	}

	## Maps fractional position [f] in [0, 1) to a smoothstep blend factor over [s] of the cell spacing.
	Function of Float is blendAxis(Float is f, Float is s){
		if { s <= 0.001 } then { return 0.0; }
		local Float is start: 1.0 - s;
		if { f <= start } then { return 0.0; }
		local Float is t: (f - start) / s;
		if { t >= 1.0 } then { return 1.0; }
		return t * t * (3.0 - 2.0 * t);
	}

	local Function of Int is floorToInt(Float is v){
		local Int is i: toInt(value: v);
		if { (i as Float) > v } then { return i - 1; }
		return i;
	}

	local Function of Color is evalNoiseColor(Float is nMix, Float is nBri, Float is nHue){
		local Float is b: Color:clamp01(v: colorVariation);
		local Float is briAmt: Color:clamp01(v: b * 2.0);
		local Float is hueAmt: Color:clamp01(v: (b - 0.5) * 2.0) * (hueVariation * 2.0);
		local Color is base: colorA:mix(other: colorB, t: nMix);
		if { hueAmt > 0.001 } then {
			base: base:saturate(amount: hueAmt * 0.35);
		}
		return applyColorEffects(
			c: base,
			effTintDeg: tintShiftDeg + nHue * hueAmt * 120.0,
			effSat: saturationShift,
			effBri: brightness + nBri * briAmt * 0.28
		);
	}

	## Samples a single grain cell ([gx], [gy]) with colorA/colorB mix and blendWidth brightness/hue noise.
	Function of Color is sampleGrainCell(Int is gx, Int is gy){
		local Int is h: grainHash(gx: gx, gy: gy);
		local Int is h2: ((h ^ (h >> 7)) * 2246822519) & 2147483647;
		local Float is nMix: ((h & 65535) as Float) / 65535.0;
		local Float is nBri: ((((h >> 15) & 65535) as Float) / 32767.5) - 1.0;
		local Float is nHue: (((h2 & 65535) as Float) / 32767.5) - 1.0;
		return evalNoiseColor(nMix: nMix, nBri: nBri, nHue: nHue);
	}

	## Samples grain at rotated float coordinates ([rx], [ry]) in pixel space, blending between grains over [smooth].
	Function of Color is sampleAtCoord(Float is rx, Float is ry){
		local Int is gw: grainSizePx(norm: grainWidth);
		local Int is gh: grainSizePx(norm: grainHeight);
		local Float is cx: rx / (gw as Float);
		local Float is cy: ry / (gh as Float);
		local Int is gx: floorToInt(v: cx);
		local Int is gy: floorToInt(v: cy);
		if { edgeSoftness <= 0.001 } then {
			return sampleGrainCell(gx: gx, gy: gy);
		}
		local Float is sx: blendAxis(f: cx - (gx as Float), s: edgeSoftness);
		local Float is sy: blendAxis(f: cy - (gy as Float), s: edgeSoftness);
		if { sx <= 0.0001 && sy <= 0.0001 } then {
			return sampleGrainCell(gx: gx, gy: gy);
		}

		local Int is h00: grainHash(gx: gx, gy: gy);
		local Int is h10: grainHash(gx: gx + 1, gy: gy);
		local Int is h01: grainHash(gx: gx, gy: gy + 1);
		local Int is h11: grainHash(gx: gx + 1, gy: gy + 1);

		local Float is m00: ((h00 & 65535) as Float) / 65535.0;
		local Float is m10: ((h10 & 65535) as Float) / 65535.0;
		local Float is m01: ((h01 & 65535) as Float) / 65535.0;
		local Float is m11: ((h11 & 65535) as Float) / 65535.0;
		local Float is m0: m00 + (m10 - m00) * sx;
		local Float is m1: m01 + (m11 - m01) * sx;
		local Float is nMix: m0 + (m1 - m0) * sy;

		local Float is b00: ((((h00 >> 15) & 65535) as Float) / 32767.5) - 1.0;
		local Float is b10: ((((h10 >> 15) & 65535) as Float) / 32767.5) - 1.0;
		local Float is b01: ((((h01 >> 15) & 65535) as Float) / 32767.5) - 1.0;
		local Float is b11: ((((h11 >> 15) & 65535) as Float) / 32767.5) - 1.0;
		local Float is br0: b00 + (b10 - b00) * sx;
		local Float is br1: b01 + (b11 - b01) * sx;
		local Float is nBri: br0 + (br1 - br0) * sy;

		local Int is j00: ((h00 ^ (h00 >> 7)) * 2246822519) & 2147483647;
		local Int is j10: ((h10 ^ (h10 >> 7)) * 2246822519) & 2147483647;
		local Int is j01: ((h01 ^ (h01 >> 7)) * 2246822519) & 2147483647;
		local Int is j11: ((h11 ^ (h11 >> 7)) * 2246822519) & 2147483647;
		local Float is u00: (((j00 & 65535) as Float) / 32767.5) - 1.0;
		local Float is u10: (((j10 & 65535) as Float) / 32767.5) - 1.0;
		local Float is u01: (((j01 & 65535) as Float) / 32767.5) - 1.0;
		local Float is u11: (((j11 & 65535) as Float) / 32767.5) - 1.0;
		local Float is hu0: u00 + (u10 - u00) * sx;
		local Float is hu1: u01 + (u11 - u01) * sx;
		local Float is nHue: hu0 + (hu1 - hu0) * sy;

		return evalNoiseColor(nMix: nMix, nBri: nBri, nHue: nHue);
	}

	## Computes/returns sample at (`Color`) from [u], [v].
	replace Function of Color is sampleAt(Float is u, Float is v){
		return sampleAtPx(lx: (Color:clamp01(v: u) * 256.0) as Int, ly: (Color:clamp01(v: v) * 256.0) as Int, w: 256, h: 256);
	}

	## Computes/returns sample at px (`Color`) from [lx], [ly], [w], [h].
	replace Function of Color is sampleAtPx(Int is lx, Int is ly, Int is w, Int is h){
		if { angleDeg == 0.0 } then {
			return sampleAtCoord(rx: lx as Float, ry: ly as Float);
		}
		local Float is rad: ((0.0 - angleDeg) * pi()) / 180.0;
		local Float is ca: cos(value: rad);
		local Float is sa: sin(value: rad);
		local Float is lxf: lx as Float;
		local Float is lyf: ly as Float;
		return sampleAtCoord(rx: lxf * ca - lyf * sa, ry: lxf * sa + lyf * ca);
	}

	## Computes/returns with effects (`FillStyle`) from [brightness], [tintShiftDeg], [saturationShift].
	replace Function of FillStyle is withEffects(Float is brightness, Float is tintShiftDeg, Float is saturationShift){
		return GrainFill(
			colorA: colorA,
			colorB: colorB,
			grainWidth: grainWidth,
			grainHeight: grainHeight,
			angleDeg: angleDeg,
			colorVariation: colorVariation,
			edgeSoftness: edgeSoftness,
			hueVariation: hueVariation,
			seed: seed,
			brightness: brightness,
			tintShiftDeg: tintShiftDeg,
			saturationShift: saturationShift
		);
	}

	## Computes/returns to json map (`Map of String to Any`).
	replace Function of Map of Any is toJsonMap(){
		local Map of Any is m: Map();
		m:set(key: 'mode', value: 'grain');
		m:set(key: 'colorA', value: colorToJsonMap(c: colorA));
		m:set(key: 'colorB', value: colorToJsonMap(c: colorB));
		m:set(key: 'grainWidth', value: JsonNumber(rawText: grainWidth as String, isFloating: true));
		m:set(key: 'grainHeight', value: JsonNumber(rawText: grainHeight as String, isFloating: true));
		m:set(key: 'angleDeg', value: JsonNumber(rawText: angleDeg as String, isFloating: true));
		m:set(key: 'colorVariation', value: JsonNumber(rawText: colorVariation as String, isFloating: true));
		m:set(key: 'edgeSoftness', value: JsonNumber(rawText: edgeSoftness as String, isFloating: true));
		m:set(key: 'hueVariation', value: JsonNumber(rawText: hueVariation as String, isFloating: true));
		m:set(key: 'seed', value: JsonNumber(rawText: seed as String, isFloating: false));
		m:set(key: 'brightness', value: JsonNumber(rawText: brightness as String, isFloating: true));
		m:set(key: 'tintShiftDeg', value: JsonNumber(rawText: tintShiftDeg as String, isFloating: true));
		m:set(key: 'saturationShift', value: JsonNumber(rawText: saturationShift as String, isFloating: true));
		return m;
	}

	local Function is blendHueShiftedGrainPixel(
		Int is pixelsPtr, Int is strideW, Int is px, Int is py, Int is cX0, Int is cY0, Int is cX1, Int is cY1,
		Int is aR, Int is aG, Int is aB, Int is aA, Int is bR, Int is bG, Int is bB, Int is bA,
		Float is nMix, Float is nHue, Float is hueAmt, Float is effBri, Float is cov
	){
		local Float is rr: (aR as Float) + ((bR - aR) as Float) * nMix;
		local Float is gg: (aG as Float) + ((bG - aG) as Float) * nMix;
		local Float is bb: (aB as Float) + ((bB - aB) as Float) * nMix;
		local Float is aa: (aA as Float) + ((bA - aA) as Float) * nMix;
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
		local Float is theta: nHue * hueAmt * 2.1;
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
		local Int is gw: grainSizePx(norm: grainWidth);
		local Int is gh: grainSizePx(norm: grainHeight);
		local Float is invGw: 1.0 / (gw as Float);
		local Float is invGh: 1.0 / (gh as Float);
		local Float is b: Color:clamp01(v: colorVariation);
		local Float is briAmt: Color:clamp01(v: b * 2.0);
		local Float is hueAmt: Color:clamp01(v: (b - 0.5) * 2.0) * (hueVariation * 2.0);
		local Float is sm: Color:clamp01(v: edgeSoftness);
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
					paintGrainPixel(
						pixelsPtr: pixelsPtr, strideW: strideW, px: px, py: py, cX0: cX0, cY0: cY0, cX1: cX1, cY1: cY1,
						rx: rx, ry: ry, cov: cov, fastFx: fastFx, invGw: invGw, invGh: invGh, sm: sm,
						briAmt: briAmt, hueAmt: hueAmt, aR: aR, aG: aG, aB: aB, aA: aA, bR: bR, bG: bG, bB: bB, bA: bA
					);
				}
				px: px + 1;
			}
			py: py + 1;
		}
	}

	local Function is paintGrainPixel(
		Int is pixelsPtr, Int is strideW, Int is px, Int is py, Int is cX0, Int is cY0, Int is cX1, Int is cY1,
		Float is rx, Float is ry, Float is cov, Boolean is fastFx, Float is invGw, Float is invGh, Float is sm,
		Float is briAmt, Float is hueAmt, Int is aR, Int is aG, Int is aB, Int is aA, Int is bR, Int is bG, Int is bB, Int is bA
	){
		if { fastFx } then {
			local Float is gcx: rx * invGw;
			local Float is gcy: ry * invGh;
			local Int is gx: floorToInt(v: gcx);
			local Int is gyc: floorToInt(v: gcy);
			local Float is sx: blendAxis(f: gcx - (gx as Float), s: sm);
			local Float is sy: blendAxis(f: gcy - (gyc as Float), s: sm);
			local Int is h00: grainHash(gx: gx, gy: gyc);
			local Float is nMix: ((h00 & 65535) as Float) / 65535.0;
			local Float is nBri: ((((h00 >> 15) & 65535) as Float) / 32767.5) - 1.0;
			local Int is j00: ((h00 ^ (h00 >> 7)) * 2246822519) & 2147483647;
			local Float is nHue: (((j00 & 65535) as Float) / 32767.5) - 1.0;
			if { sx > 0.0001 || sy > 0.0001 } then {
				local Int is h10: grainHash(gx: gx + 1, gy: gyc);
				local Int is h01: grainHash(gx: gx, gy: gyc + 1);
				local Int is h11: grainHash(gx: gx + 1, gy: gyc + 1);
				local Float is m10: ((h10 & 65535) as Float) / 65535.0;
				local Float is m01: ((h01 & 65535) as Float) / 65535.0;
				local Float is m11: ((h11 & 65535) as Float) / 65535.0;
				local Float is m0: nMix + (m10 - nMix) * sx;
				local Float is m1: m01 + (m11 - m01) * sx;
				nMix: m0 + (m1 - m0) * sy;
				local Float is b10: ((((h10 >> 15) & 65535) as Float) / 32767.5) - 1.0;
				local Float is b01: ((((h01 >> 15) & 65535) as Float) / 32767.5) - 1.0;
				local Float is b11: ((((h11 >> 15) & 65535) as Float) / 32767.5) - 1.0;
				local Float is br0: nBri + (b10 - nBri) * sx;
				local Float is br1: b01 + (b11 - b01) * sx;
				nBri: br0 + (br1 - br0) * sy;
				if { hueAmt > 0.001 } then {
					local Int is j10: ((h10 ^ (h10 >> 7)) * 2246822519) & 2147483647;
					local Int is j01: ((h01 ^ (h01 >> 7)) * 2246822519) & 2147483647;
					local Int is j11: ((h11 ^ (h11 >> 7)) * 2246822519) & 2147483647;
					local Float is u10: (((j10 & 65535) as Float) / 32767.5) - 1.0;
					local Float is u01: (((j01 & 65535) as Float) / 32767.5) - 1.0;
					local Float is u11: (((j11 & 65535) as Float) / 32767.5) - 1.0;
					local Float is hu0: nHue + (u10 - nHue) * sx;
					local Float is hu1: u01 + (u11 - u01) * sx;
					nHue: hu0 + (hu1 - hu0) * sy;
				}
			}
			local Float is effBri: brightness + nBri * briAmt * 0.28;
			if { hueAmt <= 0.001 } then {
				blendFastFxPixel(
					pixelsPtr: pixelsPtr, strideW: strideW, px: px, py: py,
					cX0: cX0, cY0: cY0, cX1: cX1, cY1: cY1,
					aR: aR, aG: aG, aB: aB, aA: aA,
					bR: bR, bG: bG, bB: bB, bA: bA,
					bri: effBri, t: nMix, cov: cov
				);
			} else {
				blendHueShiftedGrainPixel(
					pixelsPtr: pixelsPtr, strideW: strideW, px: px, py: py,
					cX0: cX0, cY0: cY0, cX1: cX1, cY1: cY1,
					aR: aR, aG: aG, aB: aB, aA: aA,
					bR: bR, bG: bG, bB: bB, bA: bA,
					nMix: nMix, nHue: nHue, hueAmt: hueAmt, effBri: effBri, cov: cov
				);
			}
		} else {
			local Color is gc: sampleAtCoord(rx: rx, ry: ry);
			local Int is ab: (((gc:alpha() as Float) * cov) + 0.5) as Int;
			blendDirect(
				pixelsPtr: pixelsPtr, strideW: strideW, px: px, py: py,
				cX0: cX0, cY0: cY0, cX1: cX1, cY1: cY1,
				srcR: gc:red(), srcG: gc:green(), srcB: gc:blue(), srcA: ab
			);
		}
	}
}
