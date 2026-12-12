#! specunit: suite
#! Comprehensive unit tests for base:fiber (FiberTarget, FiberBlend, FiberBlit, FiberFilter).

Class of SpecUnitTest is TestFiber{
	replace [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope]],
		['specunit', as Assert()],
		['base', 'sys', as Mem()],
		['base', 'fiber', [FiberBlend, FiberBlit, FiberFilter, FiberTarget]]
	];

	replace [Str] is testGroup: ['stdlib', 'fiber'];
	replace TestScope is testScope: TestScope:SURFACE;

	local Function of Int is allocClearedBuffer(Int is w, Int is h){
		local Int is bytes: w * h * 4;
		local Int is ptr: Mem:alloc(bytes: bytes);
		local Int is i: 0;
		while { i < bytes } {
			Mem:storeI32(ptr: ptr, byteOffset: i, val: 0);
			i: i + 4;
		}
		return ptr;
	}

	local Function of Int is readPx(Int is ptr, Int is w, Int is x, Int is y){
		return Mem:loadI32(ptr: ptr, byteOffset: (y * w + x) * 4);
	}

	local Function is writePx(Int is ptr, Int is w, Int is x, Int is y, Int is col){
		Mem:storeI32(ptr: ptr, byteOffset: (y * w + x) * 4, val: col);
	}

	Function is testFiberTargetBoundsAndClip(){
		local FiberTarget is invalid: (
			pixelsPtr: 0, width: 10, height: 10, hasClip: false, clipX: 0, clipY: 0, clipW: 0, clipH: 0
		);
		Assert:isFalse(invalid:isValid());

		local Int is buf: allocClearedBuffer(w: 16, h: 12);
		local FiberTarget is unclipped: (
			pixelsPtr: buf, width: 16, height: 12, hasClip: false, clipX: 0, clipY: 0, clipW: 0, clipH: 0
		);
		Assert:isTrue(unclipped:isValid());
		Assert:areEqualInt(0, unclipped:minX());
		Assert:areEqualInt(0, unclipped:minY());
		Assert:areEqualInt(16, unclipped:maxX());
		Assert:areEqualInt(12, unclipped:maxY());
		Assert:isTrue(unclipped:contains(x: 15, y: 11));
		Assert:isFalse(unclipped:contains(x: 16, y: 11));

		local FiberTarget is clipped: (
			pixelsPtr: buf, width: 16, height: 12, hasClip: true, clipX: -2, clipY: 3, clipW: 8, clipH: 20
		);
		Assert:areEqualInt(0, clipped:minX());
		Assert:areEqualInt(3, clipped:minY());
		Assert:areEqualInt(6, clipped:maxX());
		Assert:areEqualInt(12, clipped:maxY());
		Assert:isTrue(clipped:contains(x: 5, y: 11));
		Assert:isFalse(clipped:contains(x: 6, y: 11));
		Assert:isFalse(clipped:contains(x: 2, y: 2));
		Mem:free(ptr: buf);
	}

	Function is testFiberBlendSrcOverAndPlotClipped(){
		Assert:areEqualInt(0x80102030, FiberBlend:pack(a: 0x80, r: 0x10, g: 0x20, b: 0x30));
		Assert:areEqualInt(0xFF112233, FiberBlend:srcOverArgb(dst: 0xFF000000, color: 0xFF112233));
		Assert:areEqualInt(0xFF445566, FiberBlend:srcOverArgb(dst: 0xFF445566, color: 0x00112233));

		# Transparent destination premultiplies source RGB by source alpha
		local Int is onTransparent: FiberBlend:srcOverArgb(dst: 0x00000000, color: 0x80204060);
		Assert:areEqualInt(FiberBlend:premul(color: 0x80204060), onTransparent);

		# Semi-transparent over semi-transparent increases alpha via Porter-Duff src-over
		local Int is blended: FiberBlend:srcOverArgb(dst: 0x80000000, color: 0x80FFFFFF);
		local Int is outA: (blended >> 24) & 255;
		Assert:isTrue(outA > 180 && outA < 200);

		# scaleAlpha scales alpha channel and preserves RGB
		local Int is scaled: FiberBlend:scaleAlpha(color: 0xFF102030, cov: 0.5);
		local Int is scaledA: (scaled >> 24) & 255;
		Assert:isTrue(scaledA >= 127 && scaledA <= 128);
		Assert:areEqualInt(0x102030, scaled & 0x00FFFFFF);

		# plotClipped respects clip bounds
		local Int is buf: allocClearedBuffer(w: 8, h: 8);
		local FiberTarget is target: (
			pixelsPtr: buf, width: 8, height: 8, hasClip: true, clipX: 2, clipY: 2, clipW: 3, clipH: 3
		);
		FiberBlend:plotClipped(target: target, px: 1, py: 2, color: 0xFFFF0000);
		FiberBlend:plotClipped(target: target, px: 2, py: 2, color: 0xFFFF0000);
		FiberBlend:plotClipped(target: target, px: 5, py: 2, color: 0xFFFF0000);
		Assert:areEqualInt(0, readPx(ptr: buf, w: 8, x: 1, y: 2));
		Assert:areEqualInt(0xFFFF0000, readPx(ptr: buf, w: 8, x: 2, y: 2));
		Assert:areEqualInt(0, readPx(ptr: buf, w: 8, x: 5, y: 2));
		Mem:free(ptr: buf);
	}

	Function is testFiberBlitOperations(){
		local Int is dst: allocClearedBuffer(w: 8, h: 8);
		local Int is src: allocClearedBuffer(w: 4, h: 4);
		writePx(ptr: src, w: 4, x: 0, y: 0, col: 0xFF112233);
		writePx(ptr: src, w: 4, x: 1, y: 1, col: 0x80FFFFFF);

		local FiberTarget is target: (
			pixelsPtr: dst, width: 8, height: 8, hasClip: true, clipX: 1, clipY: 1, clipW: 6, clipH: 6
		);
		FiberBlit:blitArgb(target: target, dstX: 0, dstY: 0, srcAddr: src, srcW: 4, srcH: 4);
		Assert:areEqualInt(0, readPx(ptr: dst, w: 8, x: 0, y: 0));
		Assert:areEqualInt(0x80FFFFFF, readPx(ptr: dst, w: 8, x: 1, y: 1));

		# blendAlphaMask
		local Int is mask: Mem:alloc(bytes: 4);
		Mem:storeByte(ptr: mask, byteOffset: 0, val: 255);
		Mem:storeByte(ptr: mask, byteOffset: 1, val: 0);
		Mem:storeByte(ptr: mask, byteOffset: 2, val: 128);
		Mem:storeByte(ptr: mask, byteOffset: 3, val: 255);
		FiberBlit:blendAlphaMask(target: target, x: 2, y: 2, w: 2, h: 2, maskAddr: mask, color: 0xFF00FF00);
		Assert:areEqualInt(0xFF00FF00, readPx(ptr: dst, w: 8, x: 2, y: 2));
		Assert:areEqualInt(0, readPx(ptr: dst, w: 8, x: 3, y: 2));
		Assert:areEqualInt(0x80008000, readPx(ptr: dst, w: 8, x: 2, y: 3));

		# blendArgbBuffer with opacity
		writePx(ptr: src, w: 4, x: 0, y: 0, col: 0xFFFF0000);
		FiberBlit:blendArgbBuffer(target: target, x: 4, y: 4, w: 4, h: 4, argbAddr: src, opacity: 128);
		local Int is p44: readPx(ptr: dst, w: 8, x: 4, y: 4);
		local Int is a44: (p44 >> 24) & 255;
		Assert:isTrue(a44 >= 126 && a44 <= 129);
		Assert:areEqualInt(128, (p44 >> 16) & 255);

		# blendTintedArgbBuffer
		writePx(ptr: src, w: 4, x: 0, y: 0, col: 0xFFFFFFFF);
		FiberBlit:blendTintedArgbBuffer(target: target, x: 5, y: 5, w: 4, h: 4, argbAddr: src, tintColor: 0xFF0080FF);
		Assert:areEqualInt(0xFF0080FF, readPx(ptr: dst, w: 8, x: 5, y: 5));

		# blendTintedArgbBufferFromBuffer
		local Int is tintBuf: allocClearedBuffer(w: 4, h: 4);
		writePx(ptr: tintBuf, w: 4, x: 0, y: 0, col: 0xFF4080C0);
		FiberBlit:blendTintedArgbBufferFromBuffer(target: target, x: 6, y: 6, w: 4, h: 4, argbAddr: src, tintAddr: tintBuf);
		Assert:areEqualInt(0xFF4080C0, readPx(ptr: dst, w: 8, x: 6, y: 6));

		Mem:free(ptr: tintBuf);
		Mem:free(ptr: mask);
		Mem:free(ptr: src);
		Mem:free(ptr: dst);
	}

	Function is testFiberFilters(){
		local Int is buf: allocClearedBuffer(w: 5, h: 5);
		local Int is i: 0;
		while { i < 25 } {
			Mem:storeI32(ptr: buf, byteOffset: i * 4, val: 0xFFFF0000);
			i: i + 1;
		}
		local FiberTarget is target: (
			pixelsPtr: buf, width: 5, height: 5, hasClip: false, clipX: 0, clipY: 0, clipW: 0, clipH: 0
		);

		# Invert single pixel
		FiberFilter:invert(target: target, x: 0, y: 0, w: 1, h: 1);
		Assert:areEqualInt(0xFF00FFFF, readPx(ptr: buf, w: 5, x: 0, y: 0));

		# Grayscale single pixel
		FiberFilter:grayscale(target: target, x: 1, y: 0, w: 1, h: 1);
		local Int is gPx: readPx(ptr: buf, w: 5, x: 1, y: 0);
		local Int is gR: (gPx >> 16) & 255;
		local Int is gG: (gPx >> 8) & 255;
		local Int is gB: gPx & 255;
		Assert:areEqualInt(gR, gG);
		Assert:areEqualInt(gG, gB);
		Assert:isTrue(gR > 60 && gR < 90);

		# Tint white pixel with 0xFF204080
		writePx(ptr: buf, w: 5, x: 2, y: 2, col: 0xFFFFFFFF);
		FiberFilter:tint(target: target, x: 2, y: 2, w: 1, h: 1, tintColor: 0xFF204080);
		Assert:areEqualInt(0xFF204080, readPx(ptr: buf, w: 5, x: 2, y: 2));

		# Box blur spreads center white pixel into neighbors
		i: 0;
		while { i < 25 } {
			Mem:storeI32(ptr: buf, byteOffset: i * 4, val: 0xFF000000);
			i: i + 1;
		}
		writePx(ptr: buf, w: 5, x: 2, y: 2, col: 0xFFFFFFFF);
		FiberFilter:boxBlur(target: target, x: 0, y: 0, w: 5, h: 5, radius: 1);
		local Int is center: readPx(ptr: buf, w: 5, x: 2, y: 2);
		local Int is neighbor: readPx(ptr: buf, w: 5, x: 2, y: 1);
		Assert:isTrue(((center >> 16) & 255) > 0 && ((center >> 16) & 255) < 255);
		Assert:isTrue(((neighbor >> 16) & 255) > 0);

		Mem:free(ptr: buf);
	}
}
