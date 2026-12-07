#! Package base:fabric
#! Procedural Voronoi cellular fill style with independent X/Y cell spacing, rotation, smooth cell-border blending, and brightness/hue variation.

Class of FillStyle, FillStyleBase is VoronoiFill{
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
	Float is cellWidth: 0.5;
	Float is cellHeight: 0.5;
	Float is angleDeg: 0.0;
	Float is colorVariation: 0.5;
	Float is borderBlend: 0.5;
	Float is jitter: 0.70;
	Int is distanceMetric: 0;
	Float is borderWidth: 0.0;
	Color is borderColor: Color(r: 0, g: 0, b: 0, a: 255);
	Int is seed: 0;
	Float is brightness: 0.0;
	Float is tintShiftDeg: 0.0;
	Float is saturationShift: 0.0;

	## Initializes a new [VoronoiFill] instance with [colorA].
	replace Function is init(
		Color is colorA: Color(r: 40, g: 44, b: 56),
		Color is colorB: Color(r: 90, g: 150, b: 235),
		Float is cellWidth: 0.5,
		Float is cellHeight: 0.5,
		Float is angleDeg: 0.0,
		Float is colorVariation: 0.5,
		Float is borderBlend: 0.5,
		Float is jitter: 0.70,
		Int is distanceMetric: 0,
		Float is borderWidth: 0.0,
		Color is borderColor: Color(r: 0, g: 0, b: 0, a: 255),
		Int is seed: 0,
		Float is brightness: 0.0,
		Float is tintShiftDeg: 0.0,
		Float is saturationShift: 0.0
	){
		:colorA: colorA;
		:colorB: colorB;
		:cellWidth: Color:clamp01(v: cellWidth);
		:cellHeight: Color:clamp01(v: cellHeight);
		:angleDeg: angleDeg;
		:colorVariation: Color:clamp01(v: colorVariation);
		:borderBlend: Color:clamp01(v: borderBlend);
		:jitter: Color:clamp01(v: jitter);
		:distanceMetric: if({ distanceMetric < 0 }, { 0 }, { if({ distanceMetric > 2 }, { 2 }, { distanceMetric }) });
		:borderWidth: Math:clamp(val: borderWidth, minVal: 0.0, maxVal: 0.3);
		:borderColor: borderColor;
		:seed: seed;
		:brightness: brightness;
		:tintShiftDeg: tintShiftDeg;
		:saturationShift: saturationShift;
	}

	## Computes/returns fill mode (`FillMode`).
	replace Function of FillMode is fillMode(){ return FillMode:VORONOI; }
	## Returns `true` when is solid.
	replace Function of Boolean is isSolid(){ return false; }
	## Returns `true` when is screen space.
	replace Function of Boolean is isScreenSpace(){ return true; }
	## Computes/returns cache key (`String`).
	replace Function of String is cacheKey(){
		return "voronoi|{{colorA:toArgb()}}|{{colorB:toArgb()}}|{{cellWidth}}|{{cellHeight}}|{{angleDeg}}|{{colorVariation}}|{{borderBlend}}|{{jitter}}|{{distanceMetric}}|{{borderWidth}}|{{borderColor:toArgb()}}|{{seed}}|{{brightness}}|{{tintShiftDeg}}|{{saturationShift}}";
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
	replace Function of Float is effectSmooth(){ return borderBlend; }

	## Computes/returns apply effects (`Color`) from [c].
	replace Function of Color is applyEffects(Color is c){
		return applyColorEffects(c: c, effTintDeg: tintShiftDeg, effSat: saturationShift, effBri: brightness);
	}

	## Maps normalized spacing control [norm] in [0, 1] to cell grid spacing in pixels (4..256).
	Function of Int is cellSizePx(Float is norm){
		local Float is c: Color:clamp01(v: norm);
		return 4 + (((c * c) * 252.0 + 0.5) as Int);
	}

	## Fast deterministic integer hash for a 2D Voronoi grid cell.
	Function of Int is cellHash(Int is gx, Int is gy){
		local Int is h: ((gx * 374761393 + gy * 668265263 + seed * 1442695041) ^ 1274126177) & 2147483647;
		h: ((h ^ (h >> 13)) * 1274126177) & 2147483647;
		return (h ^ (h >> 16)) & 2147483647;
	}

	local Function of Float is metricDist(Float is dx, Float is dy){
		if { distanceMetric == 1 } then {
			return Math:abs(value: dx) + Math:abs(value: dy);
		}
		if { distanceMetric == 2 } then {
			local Float is ax: Math:abs(value: dx);
			local Float is ay: Math:abs(value: dy);
			return if({ ax > ay }, { ax }, { ay });
		}
		return dx * dx + dy * dy;
	}

	local Function of Int is floorToInt(Float is v){
		local Int is i: toInt(value: v);
		if { (i as Float) > v } then { return i - 1; }
		return i;
	}

	local Function of Color is evalNoiseColor(Float is nMix, Float is nBri, Float is nHue){
		local Float is b: Color:clamp01(v: colorVariation);
		local Float is briAmt: Color:clamp01(v: b * 2.0);
		local Float is hueAmt: Color:clamp01(v: (b - 0.5) * 2.0);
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

	## Samples Voronoi at rotated pixel coordinates ([rx], [ry]).
	Function of Color is sampleAtCoord(Float is rx, Float is ry){
		local Int is gw: cellSizePx(norm: cellWidth);
		local Int is gh: cellSizePx(norm: cellHeight);
		local Float is cx: rx / (gw as Float);
		local Float is cy: ry / (gh as Float);
		local Int is ix: floorToInt(v: cx);
		local Int is iy: floorToInt(v: cy);
		local Float is d1Sq: 1000000.0;
		local Float is d2Sq: 1000000.0;
		local Int is h1: 0;
		local Int is h2: 0;
		local Int is dy: -1;
		while { dy <= 1 } {
			local Int is ny: iy + dy;
			local Int is dx: -1;
			while { dx <= 1 } {
				local Int is nx: ix + dx;
				local Int is ch: cellHash(gx: nx, gy: ny);
				local Int is sh: ((ch ^ (ch >> 9)) * 2654435761) & 2147483647;
				local Float is ox: 0.5 + ((((sh & 65535) as Float) / 65535.0) - 0.5) * jitter;
				local Float is oy: 0.5 + (((((sh >> 15) & 65535) as Float) / 65535.0) - 0.5) * jitter;
				local Float is px: (nx as Float) + ox - cx;
				local Float is py: (ny as Float) + oy - cy;
				local Float is dSq: metricDist(dx: px, dy: py);
				if { dSq < d1Sq } then {
					d2Sq: d1Sq;
					h2: h1;
					d1Sq: dSq;
					h1: ch;
				} else { if { dSq < d2Sq } then {
					d2Sq: dSq;
					h2: ch;
				} }
				dx: dx + 1;
			}
			dy: dy + 1;
		}

		local Float is nMix: ((h1 & 65535) as Float) / 65535.0;
		local Float is nBri: ((((h1 >> 15) & 65535) as Float) / 32767.5) - 1.0;
		local Int is j1: ((h1 ^ (h1 >> 7)) * 2246822519) & 2147483647;
		local Float is nHue: (((j1 & 65535) as Float) / 32767.5) - 1.0;

		local Float is edgeD: if({ distanceMetric == 0 }, {
			sqrt(value: d2Sq) - sqrt(value: d1Sq)
		}, {
			d2Sq - d1Sq
		});
		if { borderBlend > 0.001 && edgeD < borderBlend } then {
			local Float is t: edgeD / borderBlend;
			local Float is s: t * t * (3.0 - 2.0 * t);
			local Float is w2: 0.5 * (1.0 - s);
			local Float is m2: ((h2 & 65535) as Float) / 65535.0;
			local Float is b2: ((((h2 >> 15) & 65535) as Float) / 32767.5) - 1.0;
			local Int is j2: ((h2 ^ (h2 >> 7)) * 2246822519) & 2147483647;
			local Float is u2: (((j2 & 65535) as Float) / 32767.5) - 1.0;
			nMix: nMix + (m2 - nMix) * w2;
			nBri: nBri + (b2 - nBri) * w2;
			nHue: nHue + (u2 - nHue) * w2;
		}

		local Color is outCol: evalNoiseColor(nMix: nMix, nBri: nBri, nHue: nHue);
		if { borderWidth > 0.001 && edgeD < borderWidth } then {
			local Float is bt: 1.0 - (edgeD / borderWidth);
			outCol: outCol:mix(other: borderColor, t: bt);
		}
		return outCol;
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
		return VoronoiFill(
			colorA: colorA,
			colorB: colorB,
			cellWidth: cellWidth,
			cellHeight: cellHeight,
			angleDeg: angleDeg,
			colorVariation: colorVariation,
			borderBlend: borderBlend,
			jitter: jitter,
			distanceMetric: distanceMetric,
			borderWidth: borderWidth,
			borderColor: borderColor,
			seed: seed,
			brightness: brightness,
			tintShiftDeg: tintShiftDeg,
			saturationShift: saturationShift
		);
	}

	## Computes/returns to json map (`Map of String to Any`).
	replace Function of Map of Any is toJsonMap(){
		local Map of Any is m: Map();
		m:set(key: 'mode', value: 'voronoi');
		m:set(key: 'colorA', value: colorToJsonMap(c: colorA));
		m:set(key: 'colorB', value: colorToJsonMap(c: colorB));
		m:set(key: 'cellWidth', value: JsonNumber(rawText: cellWidth as String, isFloating: true));
		m:set(key: 'cellHeight', value: JsonNumber(rawText: cellHeight as String, isFloating: true));
		m:set(key: 'angleDeg', value: JsonNumber(rawText: angleDeg as String, isFloating: true));
		m:set(key: 'colorVariation', value: JsonNumber(rawText: colorVariation as String, isFloating: true));
		m:set(key: 'borderBlend', value: JsonNumber(rawText: borderBlend as String, isFloating: true));
		m:set(key: 'jitter', value: JsonNumber(rawText: jitter as String, isFloating: true));
		m:set(key: 'distanceMetric', value: JsonNumber(rawText: distanceMetric as String, isFloating: false));
		m:set(key: 'borderWidth', value: JsonNumber(rawText: borderWidth as String, isFloating: true));
		m:set(key: 'borderColor', value: colorToJsonMap(c: borderColor));
		m:set(key: 'seed', value: JsonNumber(rawText: seed as String, isFloating: false));
		m:set(key: 'brightness', value: JsonNumber(rawText: brightness as String, isFloating: true));
		m:set(key: 'tintShiftDeg', value: JsonNumber(rawText: tintShiftDeg as String, isFloating: true));
		m:set(key: 'saturationShift', value: JsonNumber(rawText: saturationShift as String, isFloating: true));
		return m;
	}

	local Function is renderVoronoiPixel(
		Int is pixelsPtr, Int is strideW, Int is px, Int is py, Int is cX0, Int is cY0, Int is cX1, Int is cY1,
		Int is x, Int is y, Float is lyf, Float is cov, Float is angleDeg, Float is ux, Float is uy, Float is invGw, Float is invGh,
		Int is minIx, Int is minIy, Int is cellW, Int is rowStrideBytes, Int is cellBuf, Float is sm, Float is edgeBoundSq
	){
		local Float is lxf: (px - x) as Float;
		local Float is rx: if({ angleDeg == 0.0 }, { lxf }, { lxf * ux + lyf * uy });
		local Float is ry: if({ angleDeg == 0.0 }, { lyf }, { (0.0 - lxf) * uy + lyf * ux });
		local Float is gcx: rx * invGw;
		local Float is gcy: ry * invGh;
		local Int is ix: floorToInt(v: gcx);
		local Int is iy: floorToInt(v: gcy);
		local Float is d1Sq: 1000000.0;
		local Float is d2Sq: 1000000.0;
		local Int is c1: 0;
		local Int is c2: 0;
		local Int is baseOff: ((iy - 1 - minIy) * cellW + (ix - 1 - minIx)) * 24;
		local Int is dy: 0;
		while { dy < 3 } {
			local Int is rowOff: baseOff + dy * rowStrideBytes;
			local Int is dx: 0;
			while { dx < 3 } {
				local Int is cellOff: rowOff + dx * 24;
				local Float is sx: Mem:loadF64(ptr: cellBuf, byteOffset: cellOff);
				local Float is sy: Mem:loadF64(ptr: cellBuf, byteOffset: cellOff + 8);
				local Float is dSq: metricDist(dx: sx - gcx, dy: sy - gcy);
				if { dSq < d1Sq } then {
					d2Sq: d1Sq;
					c2: c1;
					d1Sq: dSq;
					c1: Mem:loadI64(ptr: cellBuf, byteOffset: cellOff + 16);
				} else { if { dSq < d2Sq } then {
					d2Sq: dSq;
					c2: Mem:loadI64(ptr: cellBuf, byteOffset: cellOff + 16);
				} }
				dx: dx + 1;
			}
			dy: dy + 1;
		}

		local Int is ir: (c1 >> 16) & 255;
		local Int is ig: (c1 >> 8) & 255;
		local Int is ib: c1 & 255;
		local Int is ia: (c1 >> 24) & 255;
		if { sm > 0.001 && (distanceMetric != 0 || (d2Sq - d1Sq) < edgeBoundSq) } then {
			local Float is edgeD: if({ distanceMetric == 0 }, { sqrt(value: d2Sq) - sqrt(value: d1Sq) }, { d2Sq - d1Sq });
			if { edgeD < sm } then {
				local Float is t: edgeD / sm;
				local Float is s: t * t * (3.0 - 2.0 * t);
				local Float is w2: 0.5 * (1.0 - s);
				local Float is w1: 1.0 - w2;
				ir: ((ir as Float) * w1 + (((c2 >> 16) & 255) as Float) * w2 + 0.5) as Int;
				ig: ((ig as Float) * w1 + (((c2 >> 8) & 255) as Float) * w2 + 0.5) as Int;
				ib: ((ib as Float) * w1 + ((c2 & 255) as Float) * w2 + 0.5) as Int;
				ia: ((ia as Float) * w1 + (((c2 >> 24) & 255) as Float) * w2 + 0.5) as Int;
			}
		}
		if { borderWidth > 0.001 } then {
			local Float is edgeD2: if({ distanceMetric == 0 }, { sqrt(value: d2Sq) - sqrt(value: d1Sq) }, { d2Sq - d1Sq });
			if { edgeD2 < borderWidth } then {
				local Float is bt: 1.0 - (edgeD2 / borderWidth);
				local Float is b1: 1.0 - bt;
				ir: ((ir as Float) * b1 + (:borderColor:red() as Float) * bt + 0.5) as Int;
				ig: ((ig as Float) * b1 + (:borderColor:green() as Float) * bt + 0.5) as Int;
				ib: ((ib as Float) * b1 + (:borderColor:blue() as Float) * bt + 0.5) as Int;
				ia: ((ia as Float) * b1 + (:borderColor:alpha() as Float) * bt + 0.5) as Int;
			}
		}
		local Int is ab: if({ cov >= 1.0 }, { ia }, { (((ia as Float) * cov) + 0.5) as Int });
		blendDirect(pixelsPtr: pixelsPtr, strideW: strideW, px: px, py: py, cX0: cX0, cY0: cY0, cX1: cX1, cY1: cY1, srcR: ir, srcG: ig, srcB: ib, srcA: ab);
	}

	local Function is applyVoronoiHueShift(Array of Float is rgb, Float is hueAmt, Float is nHue){
		local Float is rr: rgb:get(index: 0);
		local Float is gg: rgb:get(index: 1);
		local Float is bb: rgb:get(index: 2);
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
		rgb:set(index: 0, item: avg + dr * ct + st * (db - dg));
		rgb:set(index: 1, item: avg + dg * ct + st * (dr - db));
		rgb:set(index: 2, item: avg + db * ct + st * (dg - dr));
	}

	local Function is paintVoronoiBand(
		Int is pixelsPtr, Int is strideW, Int is x, Int is y, Int is yStart, Int is yEnd,
		Int is cX0, Int is cY0, Int is cX1, Int is cY1, Int is r, Float is cx, Float is cy, Float is halfW, Float is halfH, Float is rf,
		Float is angleDeg, Float is ux, Float is uy, Float is invGw, Float is invGh,
		Int is minIx, Int is minIy, Int is cellW, Int is cellBuf, Float is sm
	){
		local Float is edgeBoundSq: 3.0 * sm + sm * sm;
		local Int is rowStrideBytes: cellW * 24;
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
					renderVoronoiPixel(
						pixelsPtr: pixelsPtr, strideW: strideW, px: px, py: py, cX0: cX0, cY0: cY0, cX1: cX1, cY1: cY1,
						x: x, y: y, lyf: lyf, cov: cov, angleDeg: angleDeg, ux: ux, uy: uy, invGw: invGw, invGh: invGh,
						minIx: minIx, minIy: minIy, cellW: cellW, rowStrideBytes: rowStrideBytes, cellBuf: cellBuf, sm: sm, edgeBoundSq: edgeBoundSq
					);
				}
				px: px + 1;
			}
			py: py + 1;
		}
	}

	local Function is computeVoronoiBounds(
		Int is x, Int is y, Int is yStart, Int is yEnd, Int is cX0, Int is cX1,
		Float is ux, Float is uy, Float is invGw, Float is invGh, Array of Int is outBounds
	){
		local Float is lx0: (cX0 - x) as Float;
		local Float is lx1: (cX1 - 1 - x) as Float;
		local Float is ly0: (yStart - y) as Float;
		local Float is ly1: (yEnd - 1 - y) as Float;
		local Float is rx00: if({ angleDeg == 0.0 }, { lx0 }, { lx0 * ux + ly0 * uy }) * invGw;
		local Float is ry00: if({ angleDeg == 0.0 }, { ly0 }, { (0.0 - lx0) * uy + ly0 * ux }) * invGh;
		local Float is rx10: if({ angleDeg == 0.0 }, { lx1 }, { lx1 * ux + ly0 * uy }) * invGw;
		local Float is ry10: if({ angleDeg == 0.0 }, { ly0 }, { (0.0 - lx1) * uy + ly0 * ux }) * invGh;
		local Float is rx01: if({ angleDeg == 0.0 }, { lx0 }, { lx0 * ux + ly1 * uy }) * invGw;
		local Float is ry01: if({ angleDeg == 0.0 }, { ly1 }, { (0.0 - lx0) * uy + ly1 * ux }) * invGh;
		local Float is rx11: if({ angleDeg == 0.0 }, { lx1 }, { lx1 * ux + ly1 * uy }) * invGw;
		local Float is ry11: if({ angleDeg == 0.0 }, { ly1 }, { (0.0 - lx1) * uy + ly1 * ux }) * invGh;
		local Float is minCx: rx00;
		if { rx10 < minCx } then { minCx: rx10; } if { rx01 < minCx } then { minCx: rx01; } if { rx11 < minCx } then { minCx: rx11; }
		local Float is maxCx: rx00;
		if { rx10 > maxCx } then { maxCx: rx10; } if { rx01 > maxCx } then { maxCx: rx01; } if { rx11 > maxCx } then { maxCx: rx11; }
		local Float is minCy: ry00;
		if { ry10 < minCy } then { minCy: ry10; } if { ry01 < minCy } then { minCy: ry01; } if { ry11 < minCy } then { minCy: ry11; }
		local Float is maxCy: ry00;
		if { ry10 > maxCy } then { maxCy: ry10; } if { ry01 > maxCy } then { maxCy: ry01; } if { ry11 > maxCy } then { maxCy: ry11; }
		outBounds:add(item: floorToInt(v: minCx) - 1);
		outBounds:add(item: floorToInt(v: maxCx) + 1);
		outBounds:add(item: floorToInt(v: minCy) - 1);
		outBounds:add(item: floorToInt(v: maxCy) + 1);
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
		local Int is gw: cellSizePx(norm: cellWidth);
		local Int is gh: cellSizePx(norm: cellHeight);
		local Float is invGw: 1.0 / (gw as Float);
		local Float is invGh: 1.0 / (gh as Float);
		local Float is b: Color:clamp01(v: colorVariation);
		local Float is briAmt: Color:clamp01(v: b * 2.0);
		local Float is hueAmt: Color:clamp01(v: (b - 0.5) * 2.0);
		local Float is sm: Color:clamp01(v: borderBlend);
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

		# Compute bounding box of rotated grid coordinates for this band
		local Array of Int is vb: Array();
		computeVoronoiBounds(x: x, y: y, yStart: yStart, yEnd: yEnd, cX0: cX0, cX1: cX1, ux: ux, uy: uy, invGw: invGw, invGh: invGh, outBounds: vb);
		local Int is minIx: vb:get(index: 0);
		local Int is maxIx: vb:get(index: 1);
		local Int is minIy: vb:get(index: 2);
		local Int is maxIy: vb:get(index: 3);
		local Int is cellW: maxIx - minIx + 1;
		local Int is cellH: maxIy - minIy + 1;
		local Int is totalCells: cellW * cellH;
		# Each cell: 24 bytes -> seedX (f64 +0), seedY (f64 +8), packed ARGB (i64 +16)
		local Int is cellBuf: Mem:alloc(bytes: totalCells * 24);

		local Int is cyIdx: 0;
		while { cyIdx < cellH } {
			local Int is ny: minIy + cyIdx;
			local Int is cxIdx: 0;
			while { cxIdx < cellW } {
				local Int is nx: minIx + cxIdx;
				local Int is ch: cellHash(gx: nx, gy: ny);
				local Int is sh: ((ch ^ (ch >> 9)) * 2654435761) & 2147483647;
				local Float is ox: 0.5 + ((((sh & 65535) as Float) / 65535.0) - 0.5) * jitter;
				local Float is oy: 0.5 + (((((sh >> 15) & 65535) as Float) / 65535.0) - 0.5) * jitter;
				local Float is nMix: ((ch & 65535) as Float) / 65535.0;
				local Float is nBri: ((((ch >> 15) & 65535) as Float) / 32767.5) - 1.0;
				local Int is j1: ((ch ^ (ch >> 7)) * 2246822519) & 2147483647;
				local Float is nHue: (((j1 & 65535) as Float) / 32767.5) - 1.0;
				local Int is argb: 0;
				if { fastFx } then {
					local Float is rr: (aR as Float) + ((bR - aR) as Float) * nMix;
					local Float is gg: (aG as Float) + ((bG - aG) as Float) * nMix;
					local Float is bb: (aB as Float) + ((bB - aB) as Float) * nMix;
					local Float is aa: (aA as Float) + ((bA - aA) as Float) * nMix;
					if { hueAmt > 0.001 } then {
						local Array of Float is rgb: Array([rr, gg, bb]);
						applyVoronoiHueShift(rgb: rgb, hueAmt: hueAmt, nHue: nHue);
						rr: rgb:get(index: 0);
						gg: rgb:get(index: 1);
						bb: rgb:get(index: 2);
					}
					local Float is effBri: brightness + nBri * briAmt * 0.28;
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
					local Int is ia: (aa + 0.5) as Int;
					if { ir < 0 } then { ir: 0; } if { ir > 255 } then { ir: 255; }
					if { ig < 0 } then { ig: 0; } if { ig > 255 } then { ig: 255; }
					if { ib < 0 } then { ib: 0; } if { ib > 255 } then { ib: 255; }
					if { ia < 0 } then { ia: 0; } if { ia > 255 } then { ia: 255; }
					argb: (ia << 24) | (ir << 16) | (ig << 8) | ib;
				} else {
					argb: evalNoiseColor(nMix: nMix, nBri: nBri, nHue: nHue):toArgb();
				}
				local Int is off: (cyIdx * cellW + cxIdx) * 24;
				Mem:storeF64(ptr: cellBuf, byteOffset: off, val: (nx as Float) + ox);
				Mem:storeF64(ptr: cellBuf, byteOffset: off + 8, val: (ny as Float) + oy);
				Mem:storeI64(ptr: cellBuf, byteOffset: off + 16, val: argb);
				cxIdx: cxIdx + 1;
			}
			cyIdx: cyIdx + 1;
		}

		paintVoronoiBand(
			pixelsPtr: pixelsPtr, strideW: strideW, x: x, y: y, yStart: yStart, yEnd: yEnd,
			cX0: cX0, cY0: cY0, cX1: cX1, cY1: cY1, r: r, cx: cx, cy: cy, halfW: halfW, halfH: halfH, rf: rf,
			angleDeg: angleDeg, ux: ux, uy: uy, invGw: invGw, invGh: invGh,
			minIx: minIx, minIy: minIy, cellW: cellW, cellBuf: cellBuf, sm: sm
		);
		Mem:free(ptr: cellBuf);
	}
}
