#! Package base:fiber
#! Clipped ARGB8888, alpha-mask, and luminance-tinted buffer blitting primitives.

## Stateless buffer blitting helpers targeting a [FiberTarget].
Class is FiberBlit{
	replace [String] is namespace: ['base', 'fiber'];

	merge [[String]] is using: [
		['base', 'core', SpecError],
		['base', 'sys', [as Mem(), as Simd()]],
		['base', 'sys', 'thread', ThreadScope],
		['base', 'fiber', [FiberBlend, FiberTarget]]
	];

	local held Function of Int is clampMin(Int is a, Int is b){
		if { a > b } then { return a; }
		return b;
	}

	local held Function of Int is clampMax(Int is a, Int is b){
		if { a < b } then { return a; }
		return b;
	}

	## Blits an ARGB8888 native pixel buffer at [srcAddr] into [target] at ([dstX], [dstY]).
	held Function is blitArgb(FiberTarget is target, Int is dstX, Int is dstY, Int is srcAddr, Int is srcW, Int is srcH){
		if { !target:isValid() || srcAddr == 0 || srcW <= 0 || srcH <= 0 } then { return; }
		local Int is x0: FiberBlit:clampMin(a: target:minX(), b: dstX);
		local Int is y0: FiberBlit:clampMin(a: target:minY(), b: dstY);
		local Int is x1: FiberBlit:clampMax(a: target:maxX(), b: dstX + srcW);
		local Int is y1: FiberBlit:clampMax(a: target:maxY(), b: dstY + srcH);
		if { x1 <= x0 || y1 <= y0 } then { return; }

		local Int is bw: target:width;
		local Int is pixelsPtr: target:pixelsPtr;
		local Int is count: x1 - x0;
		local Int is rows: y1 - y0;
		if { !ThreadScope:inScope() && rows >= 64 && count * rows >= 65536 } then {
			local Int is stepH: (rows + 3) / 4;
			ThreadScope:open(
				onError: local Function of Boolean(SpecError is _err){ return false; },
				body: local Function(ThreadScope is scope){
					local Int is ti: 0;
					while { ti < 4 } {
						local Int is sy0: y0 + ti * stepH;
						local Int is sy1: sy0 + stepH;
						if { sy1 > y1 } then { sy1: y1; }
						if { sy1 > sy0 } then {
							scope:spawn(task: local Function(){
								local Int is py: sy0;
								while { py < sy1 } {
									local Int is srcOff: ((py - dstY) * srcW + (x0 - dstX)) * 4;
									local Int is dstOff: (py * bw + x0) * 4;
									Simd:blitSpanSrcOver(dst: pixelsPtr + dstOff, src: srcAddr + srcOff, count: count);
									py: py + 1;
								}
							});
						}
						ti: ti + 1;
					}
				}
			);
			return;
		}
		local Int is py: y0;
		while { py < y1 } {
			local Int is srcOff: ((py - dstY) * srcW + (x0 - dstX)) * 4;
			local Int is dstOff: (py * bw + x0) * 4;
			Simd:blitSpanSrcOver(dst: pixelsPtr + dstOff, src: srcAddr + srcOff, count: count);
			py: py + 1;
		}
	}

	## Alpha-blends an 8-bit coverage mask ([maskAddr], [w]x[h]) onto [target] at ([x], [y]) using [color].
	held Function is blendAlphaMask(FiberTarget is target, Int is x, Int is y, Int is w, Int is h, Int is maskAddr, Int is color){
		if { !target:isValid() || maskAddr == 0 || w <= 0 || h <= 0 } then { return; }
		local Int is srcA: (color >> 24) & 255;
		if { srcA == 0 } then { return; }
		local Int is x0: FiberBlit:clampMin(a: target:minX(), b: x);
		local Int is y0: FiberBlit:clampMin(a: target:minY(), b: y);
		local Int is x1: FiberBlit:clampMax(a: target:maxX(), b: x + w);
		local Int is y1: FiberBlit:clampMax(a: target:maxY(), b: y + h);
		if { x1 <= x0 || y1 <= y0 } then { return; }

		local Int is bw: target:width;
		local Int is pixelsPtr: target:pixelsPtr;
		local Int is srcR: (color >> 16) & 255;
		local Int is srcG: (color >> 8) & 255;
		local Int is srcB: color & 255;
		local Int is py: y0;
		while { py < y1 } {
			local Int is sy: py - y;
			local Int is px: x0;
			while { px < x1 } {
				local Int is sx: px - x;
				local Int is cov: Mem:loadByte(ptr: maskAddr, byteOffset: sy * w + sx) & 255;
				if { cov > 0 } then {
					local Int is a: (cov * srcA) / 255;
					if { a >= 255 } then {
						Mem:storeI32(ptr: pixelsPtr, byteOffset: (py * bw + px) * 4, val: (255 << 24) | (srcR << 16) | (srcG << 8) | srcB);
					} else if { a > 0 } then {
						local Int is dstOff: (py * bw + px) * 4;
						local Int is dst: Mem:loadI32(ptr: pixelsPtr, byteOffset: dstOff);
						Mem:storeI32(ptr: pixelsPtr, byteOffset: dstOff, val: FiberBlend:srcOver(dst: dst, srcA: a, srcR: srcR, srcG: srcG, srcB: srcB));
					}
				}
				px: px + 1;
			}
			py: py + 1;
		}
	}

	## Alpha-blends a pre-colored ARGB8888 buffer ([argbAddr], [w]x[h]) at ([x], [y]) with [opacity] (0..255).
	held Function is blendArgbBuffer(FiberTarget is target, Int is x, Int is y, Int is w, Int is h, Int is argbAddr, Int is opacity: 255){
		if { !target:isValid() || argbAddr == 0 || w <= 0 || h <= 0 || opacity <= 0 } then { return; }
		local Int is effOp: if({ opacity > 255 }, { 255 }, { opacity });
		local Int is x0: FiberBlit:clampMin(a: target:minX(), b: x);
		local Int is y0: FiberBlit:clampMin(a: target:minY(), b: y);
		local Int is x1: FiberBlit:clampMax(a: target:maxX(), b: x + w);
		local Int is y1: FiberBlit:clampMax(a: target:maxY(), b: y + h);
		if { x1 <= x0 || y1 <= y0 } then { return; }

		local Int is bw: target:width;
		local Int is pixelsPtr: target:pixelsPtr;
		local Int is py: y0;
		while { py < y1 } {
			local Int is sy: py - y;
			local Int is px: x0;
			while { px < x1 } {
				local Int is sx: px - x;
				local Int is src: Mem:loadI32(ptr: argbAddr, byteOffset: (sy * w + sx) * 4);
				local Int is a: (src >> 24) & 255;
				if { a > 0 } then {
					local Int is effSrc: src;
					if { effOp < 255 } then {
						local Int is na: (a * effOp + 127) / 255;
						local Int is nr: (((src >> 16) & 255) * effOp + 127) / 255;
						local Int is ng: (((src >> 8) & 255) * effOp + 127) / 255;
						local Int is nb: ((src & 255) * effOp + 127) / 255;
						effSrc: (na << 24) | (nr << 16) | (ng << 8) | nb;
					}
					local Int is effA: (effSrc >> 24) & 255;
					if { effA >= 255 } then {
						Mem:storeI32(ptr: pixelsPtr, byteOffset: (py * bw + px) * 4, val: effSrc);
					} else if { effA > 0 } then {
						local Int is dstOff: (py * bw + px) * 4;
						local Int is dst: Mem:loadI32(ptr: pixelsPtr, byteOffset: dstOff);
						Mem:storeI32(ptr: pixelsPtr, byteOffset: dstOff, val: FiberBlend:srcOverPremul(dst: dst, srcPremul: effSrc));
					}
				}
				px: px + 1;
			}
			py: py + 1;
		}
	}

	## Alpha-blends a pre-colored ARGB8888 buffer ([argbAddr], [w]x[h]) tinted by [tintColor] using source luminance.
	held Function is blendTintedArgbBuffer(FiberTarget is target, Int is x, Int is y, Int is w, Int is h, Int is argbAddr, Int is tintColor){
		if { !target:isValid() || argbAddr == 0 || w <= 0 || h <= 0 } then { return; }
		local Int is tintA: (tintColor >> 24) & 255;
		if { tintA == 0 } then { return; }
		local Int is x0: FiberBlit:clampMin(a: target:minX(), b: x);
		local Int is y0: FiberBlit:clampMin(a: target:minY(), b: y);
		local Int is x1: FiberBlit:clampMax(a: target:maxX(), b: x + w);
		local Int is y1: FiberBlit:clampMax(a: target:maxY(), b: y + h);
		if { x1 <= x0 || y1 <= y0 } then { return; }

		local Int is bw: target:width;
		local Int is pixelsPtr: target:pixelsPtr;
		local Int is tintR: (tintColor >> 16) & 255;
		local Int is tintG: (tintColor >> 8) & 255;
		local Int is tintB: tintColor & 255;
		local Int is py: y0;
		while { py < y1 } {
			local Int is sy: py - y;
			local Int is px: x0;
			while { px < x1 } {
				local Int is sx: px - x;
				local Int is src: Mem:loadI32(ptr: argbAddr, byteOffset: (sy * w + sx) * 4);
				local Int is cov: (src >> 24) & 255;
				if { cov > 0 } then {
					local Int is lum: (77 * ((src >> 16) & 255) + 150 * ((src >> 8) & 255) + 29 * (src & 255)) / 255;
					if { lum > cov } then { lum: cov; }
					local Int is pR: (((tintR * lum) / 255) * tintA + 127) / 255;
					local Int is pG: (((tintG * lum) / 255) * tintA + 127) / 255;
					local Int is pB: (((tintB * lum) / 255) * tintA + 127) / 255;
					local Int is a: (cov * tintA + 127) / 255;
					if { a >= 255 } then {
						Mem:storeI32(ptr: pixelsPtr, byteOffset: (py * bw + px) * 4, val: (255 << 24) | (pR << 16) | (pG << 8) | pB);
					} else if { a > 0 } then {
						local Int is dstOff: (py * bw + px) * 4;
						local Int is dst: Mem:loadI32(ptr: pixelsPtr, byteOffset: dstOff);
						Mem:storeI32(ptr: pixelsPtr, byteOffset: dstOff, val: FiberBlend:srcOverPremul(
							dst: dst, srcPremul: (a << 24) | (pR << 16) | (pG << 8) | pB
						));
					}
				}
				px: px + 1;
			}
			py: py + 1;
		}
	}

	## Alpha-blends a pre-colored ARGB8888 buffer ([argbAddr], [w]x[h]) tinted per-pixel by [tintAddr] ([w]x[h]).
	held Function is blendTintedArgbBufferFromBuffer(
		FiberTarget is target, Int is x, Int is y, Int is w, Int is h, Int is argbAddr, Int is tintAddr
	){
		if { !target:isValid() || argbAddr == 0 || tintAddr == 0 || w <= 0 || h <= 0 } then { return; }
		local Int is x0: FiberBlit:clampMin(a: target:minX(), b: x);
		local Int is y0: FiberBlit:clampMin(a: target:minY(), b: y);
		local Int is x1: FiberBlit:clampMax(a: target:maxX(), b: x + w);
		local Int is y1: FiberBlit:clampMax(a: target:maxY(), b: y + h);
		if { x1 <= x0 || y1 <= y0 } then { return; }

		local Int is bw: target:width;
		local Int is pixelsPtr: target:pixelsPtr;
		local Int is py: y0;
		while { py < y1 } {
			local Int is sy: py - y;
			local Int is px: x0;
			while { px < x1 } {
				local Int is sx: px - x;
				local Int is bufOff: (sy * w + sx) * 4;
				local Int is src: Mem:loadI32(ptr: argbAddr, byteOffset: bufOff);
				local Int is cov: (src >> 24) & 255;
				if { cov > 0 } then {
					local Int is tintColor: Mem:loadI32(ptr: tintAddr, byteOffset: bufOff);
					local Int is tintA: (tintColor >> 24) & 255;
					if { tintA > 0 } then {
						local Int is lum: (77 * ((src >> 16) & 255) + 150 * ((src >> 8) & 255) + 29 * (src & 255)) / 255;
						if { lum > cov } then { lum: cov; }
						local Int is pR: (((((tintColor >> 16) & 255) * lum) / 255) * tintA + 127) / 255;
						local Int is pG: (((((tintColor >> 8) & 255) * lum) / 255) * tintA + 127) / 255;
						local Int is pB: ((((tintColor & 255) * lum) / 255) * tintA + 127) / 255;
						local Int is a: (cov * tintA + 127) / 255;
						if { a >= 255 } then {
							Mem:storeI32(ptr: pixelsPtr, byteOffset: (py * bw + px) * 4, val: (255 << 24) | (pR << 16) | (pG << 8) | pB);
						} else if { a > 0 } then {
							local Int is dstOff: (py * bw + px) * 4;
							local Int is dst: Mem:loadI32(ptr: pixelsPtr, byteOffset: dstOff);
							Mem:storeI32(ptr: pixelsPtr, byteOffset: dstOff, val: FiberBlend:srcOverPremul(
								dst: dst, srcPremul: (a << 24) | (pR << 16) | (pG << 8) | pB
							));
						}
					}
				}
				px: px + 1;
			}
			py: py + 1;
		}
	}
}
