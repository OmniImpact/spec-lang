#! Package base:fabric
#! Abstract base class providing shared color-effect, pixel-blending, and JSON helpers for [FillStyle] implementations.

Class is FillStyleBase{
	replace [String] is namespace: ['base', 'fabric'];

	merge [[String]] is using: [
		['base', 'sys', as Mem()],
		['base', 'math', as Math()],
		['base', 'struct', Map],
		['base', 'data', JsonNumber],
		['base', 'fabric', Color],
		['base', 'fabric', FillStyle]
	];

	## Applies tint (hue), saturation, and brightness adjustments to [c].
	Function of Color is applyColorEffects(Color is c, Float is effTintDeg, Float is effSat, Float is effBri){
		local Color is out: c;
		if { effTintDeg != 0.0 } then {
			out: out:rotateHue(degrees: effTintDeg);
		}
		if { effSat != 0.0 } then {
			out: out:saturate(amount: effSat);
		}
		if { effBri > 0.0 } then {
			local Float is amt: if({ effBri > 1.0 }, { 1.0 }, { effBri });
			out: out:lighten(amount: amt);
		} else { if { effBri < 0.0 } then {
			local Float is amt: if({ effBri < -1.0 }, { 1.0 }, { 0.0 - effBri });
			out: out:darken(amount: amt);
		} }
		return out;
	}

	## Serializes a [Color] to a JSON-compatible RGBA map.
	Function of Map of Any is colorToJsonMap(Color is c){
		local Map of Any is m: Map();
		m:set(key: 'r', value: JsonNumber(rawText: c:red() as String, isFloating: false));
		m:set(key: 'g', value: JsonNumber(rawText: c:green() as String, isFloating: false));
		m:set(key: 'b', value: JsonNumber(rawText: c:blue() as String, isFloating: false));
		m:set(key: 'a', value: JsonNumber(rawText: c:alpha() as String, isFloating: false));
		return m;
	}

	## Quantizes gradient factor [t] in [0, 1] according to [smooth] in [0, 1].
	## 0.5 -> 65 steps (balanced), 0.0 -> 2 steps (hard bands), >= 0.99 -> continuous.
	Function of Float is quantizeSmooth(Float is t, Float is smooth){
		local Float is s: Color:clamp01(v: smooth);
		if { s >= 0.99 } then { return Color:clamp01(v: t); }
		local Int is steps: 2 + (((s * s) * 254.0 + 0.5) as Int);
		local Float is maxIdx: (steps - 1) as Float;
		local Int is idx: ((Color:clamp01(v: t) * maxIdx) + 0.5) as Int;
		return (idx as Float) / maxIdx;
	}

	## Signed distance to an axis-aligned rounded box centered at ([cx], [cy]).
	Function of Float is roundBoxSd(Float is px, Float is py, Float is cx, Float is cy, Float is halfW, Float is halfH, Float is r){
		local Float is dxAbs: Math:abs(value: px - cx);
		local Float is dyAbs: Math:abs(value: py - cy);
		local Float is dx: dxAbs - (halfW - r);
		local Float is dy: dyAbs - (halfH - r);
		local Float is qx: Math:max(a: dx, b: 0.0);
		local Float is qy: Math:max(a: dy, b: 0.0);
		local Float is outD: sqrt(value: qx * qx + qy * qy);
		local Float is maxD: Math:max(a: dx, b: dy);
		local Float is inD: Math:min(a: maxD, b: 0.0);
		return outD + inD - r;
	}

	## Alpha-blends a single RGBA pixel into [pixelsPtr] within clip ([cX0], [cY0], [cX1], [cY1]).
	Function is blendDirect(
		Int is pixelsPtr,
		Int is strideW,
		Int is px,
		Int is py,
		Int is cX0,
		Int is cY0,
		Int is cX1,
		Int is cY1,
		Int is srcR,
		Int is srcG,
		Int is srcB,
		Int is srcA
	){
		if { srcA <= 0 || px < cX0 || px >= cX1 || py < cY0 || py >= cY1 } then { return; }
		local Int is off: (py * strideW + px) * 4;
		if { srcA >= 255 } then {
			Mem:storeI32(ptr: pixelsPtr, byteOffset: off, val: (255 << 24) | (srcR << 16) | (srcG << 8) | srcB);
			return;
		}
		local Int is dst: Mem:loadI32(ptr: pixelsPtr, byteOffset: off);
		local Int is invA: 255 - srcA;
		local Int is outR: (srcR * srcA + ((dst >> 16) & 255) * invA) / 255;
		local Int is outG: (srcG * srcA + ((dst >> 8) & 255) * invA) / 255;
		local Int is outB: (srcB * srcA + (dst & 255) * invA) / 255;
		Mem:storeI32(ptr: pixelsPtr, byteOffset: off, val: (255 << 24) | (outR << 16) | (outG << 8) | outB);
	}

	## Fast RGB mix + brightness + coverage blend without allocating [Color] objects.
	Function is blendFastFxPixel(
		Int is pixelsPtr, Int is strideW,
		Int is px, Int is py,
		Int is cX0, Int is cY0, Int is cX1, Int is cY1,
		Int is aR, Int is aG, Int is aB, Int is aA,
		Int is bR, Int is bG, Int is bB, Int is bA,
		Float is bri, Float is t, Float is cov
	){
		local Int is mr: (aR as Float + ((bR - aR) as Float) * t + 0.5) as Int;
		local Int is mg: (aG as Float + ((bG - aG) as Float) * t + 0.5) as Int;
		local Int is mb: (aB as Float + ((bB - aB) as Float) * t + 0.5) as Int;
		local Int is ma: (aA as Float + ((bA - aA) as Float) * t + 0.5) as Int;
		if { bri > 0.0 } then {
			local Float is amt: if({ bri > 1.0 }, { 1.0 }, { bri });
			mr: mr + (((255 - mr) as Float) * amt + 0.5) as Int;
			mg: mg + (((255 - mg) as Float) * amt + 0.5) as Int;
			mb: mb + (((255 - mb) as Float) * amt + 0.5) as Int;
		} else { if { bri < 0.0 } then {
			local Float is amt: if({ bri < -1.0 }, { 1.0 }, { 0.0 - bri });
			local Float is keep: 1.0 - amt;
			mr: ((mr as Float) * keep + 0.5) as Int;
			mg: ((mg as Float) * keep + 0.5) as Int;
			mb: ((mb as Float) * keep + 0.5) as Int;
		} }
		local Int is ab: if({ cov >= 1.0 }, { ma }, { (((ma as Float) * cov) + 0.5) as Int });
		blendDirect(pixelsPtr: pixelsPtr, strideW: strideW, px: px, py: py, cX0: cX0, cY0: cY0, cX1: cX1, cY1: cY1, srcR: mr, srcG: mg, srcB: mb, srcA: ab);
	}

	## Default row renderer delegating each covered pixel to [style:sampleAtPx].
	Function is renderRowsSampled(
		FillStyle is style,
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
		local Int is py: yStart;
		while { py < yEnd } {
			local Int is px: cX0;
			while { px < cX1 } {
				local Float is cov: 1.0;
				if { r > 0 } then {
					local Float is sd: roundBoxSd(px: (px as Float) + 0.5, py: (py as Float) + 0.5, cx: cx, cy: cy, halfW: halfW, halfH: halfH, r: rf);
					cov: Math:clamp01(val: 0.5 - sd);
				}
				if { cov > 0.0 } then {
					local Color is c: style:sampleAtPx(lx: px - x, ly: py - y, w: w, h: h);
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
				px: px + 1;
			}
			py: py + 1;
		}
	}
}
