#! Package base:fiber
#! Pure Porter-Duff src-over alpha blending and ARGB8888 channel helpers.

## Stateless pixel-blending helpers operating on 32-bit premultiplied ARGB32 buffers
## with straight-ARGB color inputs at API boundaries.
Class is FiberBlend{
	replace [String] is namespace: ['base', 'fiber'];

	merge [[String]] is using: [
		['base', 'sys', as Mem()],
		['base', 'fiber', FiberTarget]
	];

	## Packs 8-bit A, R, G, B channels into an ARGB8888 integer.
	held Function of Int is pack(Int is a, Int is r, Int is g, Int is b){
		return ((a & 255) << 24) | ((r & 255) << 16) | ((g & 255) << 8) | (b & 255);
	}

	## Converts a straight ARGB8888 [color] to premultiplied ARGB32.
	held Function of Int is premul(Int is color){
		local Int is a: (color >> 24) & 255;
		if { a >= 255 } then { return color; }
		if { a <= 0 } then { return 0; }
		local Int is r: (((color >> 16) & 255) * a + 127) / 255;
		local Int is g: (((color >> 8) & 255) * a + 127) / 255;
		local Int is b: ((color & 255) * a + 127) / 255;
		return (a << 24) | (r << 16) | (g << 8) | b;
	}

	## Converts a premultiplied ARGB32 [color] back to straight ARGB8888.
	held Function of Int is unpremul(Int is color){
		local Int is a: (color >> 24) & 255;
		if { a >= 255 } then { return color; }
		if { a <= 0 } then { return 0; }
		local Int is half: a / 2;
		local Int is r: (((color >> 16) & 255) * 255 + half) / a;
		local Int is g: (((color >> 8) & 255) * 255 + half) / a;
		local Int is b: ((color & 255) * 255 + half) / a;
		if { r > 255 } then { r: 255; }
		if { g > 255 } then { g: 255; }
		if { b > 255 } then { b: 255; }
		return (a << 24) | (r << 16) | (g << 8) | b;
	}

	## Scales the alpha byte of [color] by [cov] (`0.0..1.0`).
	held Function of Int is scaleAlpha(Int is color, Float is cov){
		if { cov >= 0.999 } then { return color; }
		if { cov <= 0.0 } then { return 0; }
		local Int is a: (color >> 24) & 255;
		local Int is na: (((a as Float) * cov) + 0.5) as Int;
		if { na <= 0 } then { return 0; }
		if { na > 255 } then { na: 255; }
		return (na << 24) | (color & 16777215);
	}

	## Porter-Duff `src-over` compositing of straight ARGB channels over premultiplied [dst].
	held Function of Int is srcOver(Int is dst, Int is srcA, Int is srcR, Int is srcG, Int is srcB){
		if { srcA <= 0 } then { return dst; }
		if { srcA >= 255 } then { return (255 << 24) | (srcR << 16) | (srcG << 8) | srcB; }
		local Int is invA: 255 - srcA;
		if { dst == 0 } then {
			local Int is pR: (srcR * srcA + 127) / 255;
			local Int is pG: (srcG * srcA + 127) / 255;
			local Int is pB: (srcB * srcA + 127) / 255;
			return (srcA << 24) | (pR << 16) | (pG << 8) | pB;
		}
		local Int is dstA: (dst >> 24) & 255;
		local Int is outA: srcA + (dstA * invA + 127) / 255;
		local Int is outR: (srcR * srcA + ((dst >> 16) & 255) * invA + 127) / 255;
		local Int is outG: (srcG * srcA + ((dst >> 8) & 255) * invA + 127) / 255;
		local Int is outB: (srcB * srcA + (dst & 255) * invA + 127) / 255;
		if { outA > 255 } then { outA: 255; }
		if { outR > outA } then { outR: outA; }
		if { outG > outA } then { outG: outA; }
		if { outB > outA } then { outB: outA; }
		return (outA << 24) | (outR << 16) | (outG << 8) | outB;
	}

	## Porter-Duff `src-over` compositing of premultiplied [srcPremul] over premultiplied [dst].
	held Function of Int is srcOverPremul(Int is dst, Int is srcPremul){
		local Int is srcA: (srcPremul >> 24) & 255;
		if { srcA <= 0 } then { return dst; }
		if { srcA >= 255 || dst == 0 } then { return srcPremul; }
		local Int is invA: 255 - srcA;
		local Int is dstA: (dst >> 24) & 255;
		local Int is outA: srcA + (dstA * invA + 127) / 255;
		local Int is outR: ((srcPremul >> 16) & 255) + (((dst >> 16) & 255) * invA + 127) / 255;
		local Int is outG: ((srcPremul >> 8) & 255) + (((dst >> 8) & 255) * invA + 127) / 255;
		local Int is outB: (srcPremul & 255) + ((dst & 255) * invA + 127) / 255;
		if { outA > 255 } then { outA: 255; }
		if { outR > outA } then { outR: outA; }
		if { outG > outA } then { outG: outA; }
		if { outB > outA } then { outB: outA; }
		return (outA << 24) | (outR << 16) | (outG << 8) | outB;
	}

	## Composites a packed ARGB8888 [color] over [dst].
	held Function of Int is srcOverArgb(Int is dst, Int is color){
		return FiberBlend:srcOver(
			dst: dst,
			srcA: (color >> 24) & 255,
			srcR: (color >> 16) & 255,
			srcG: (color >> 8) & 255,
			srcB: color & 255
		);
	}

	## Blends a single pixel onto [target] at ([px], [py]) if inside clip bounds.
	held Function is plotClipped(FiberTarget is target, Int is px, Int is py, Int is color){
		if { !target:isValid() } then { return; }
		local Int is a: (color >> 24) & 255;
		if { a <= 0 || !target:contains(x: px, y: py) } then { return; }
		local Int is off: (py * target:width + px) * 4;
		if { a >= 255 } then {
			Mem:storeI32(ptr: target:pixelsPtr, byteOffset: off, val: color);
			return;
		}
		local Int is dst: Mem:loadI32(ptr: target:pixelsPtr, byteOffset: off);
		local Int is blended: FiberBlend:srcOver(
			dst: dst,
			srcA: a,
			srcR: (color >> 16) & 255,
			srcG: (color >> 8) & 255,
			srcB: color & 255
		);
		Mem:storeI32(ptr: target:pixelsPtr, byteOffset: off, val: blended);
	}
}
