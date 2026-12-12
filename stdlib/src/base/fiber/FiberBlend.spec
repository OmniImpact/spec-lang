#! Package base:fiber
#! Pure Porter-Duff src-over alpha blending and ARGB8888 channel helpers.

## Stateless pixel-blending helpers operating on 32-bit straight ARGB8888 integers.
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

	## Porter-Duff `src-over` compositing of straight ARGB channels over [dst].
	held Function of Int is srcOver(Int is dst, Int is srcA, Int is srcR, Int is srcG, Int is srcB){
		if { srcA <= 0 } then { return dst; }
		if { srcA >= 255 } then { return (255 << 24) | (srcR << 16) | (srcG << 8) | srcB; }
		local Int is dstA: (dst >> 24) & 255;
		if { dstA == 0 } then {
			return (srcA << 24) | (srcR << 16) | (srcG << 8) | srcB;
		}
		local Int is invA: 255 - srcA;
		if { dstA >= 255 } then {
			local Int is outR: (srcR * srcA + ((dst >> 16) & 255) * invA) / 255;
			local Int is outG: (srcG * srcA + ((dst >> 8) & 255) * invA) / 255;
			local Int is outB: (srcB * srcA + (dst & 255) * invA) / 255;
			return (255 << 24) | (outR << 16) | (outG << 8) | outB;
		}
		local Int is outA255: srcA * 255 + dstA * invA;
		local Int is outA: (outA255 + 127) / 255;
		if { outA > 255 } then { outA: 255; }
		local Int is halfA: outA255 / 2;
		local Int is dstW: dstA * invA;
		local Int is outR: (srcR * srcA * 255 + ((dst >> 16) & 255) * dstW + halfA) / outA255;
		local Int is outG: (srcG * srcA * 255 + ((dst >> 8) & 255) * dstW + halfA) / outA255;
		local Int is outB: (srcB * srcA * 255 + (dst & 255) * dstW + halfA) / outA255;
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
