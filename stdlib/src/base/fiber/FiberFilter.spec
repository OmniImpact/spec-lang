#! Package base:fiber
#! Region pixel filters (grayscale, invert, tint, separable box blur) on [FiberTarget].

## Stateless in-place pixel filters operating on an ARGB8888 [FiberTarget].
Class is FiberFilter{
	replace [String] is namespace: ['base', 'fiber'];

	merge [[String]] is using: [
		['base', 'sys', as Mem()],
		['base', 'sys', as Defer()],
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

	## Converts pixels in ([x], [y], [w], [h]) to perceptual luminance grayscale, preserving alpha.
	held Function is grayscale(FiberTarget is target, Int is x, Int is y, Int is w, Int is h){
		if { !target:isValid() || w <= 0 || h <= 0 } then { return; }
		local Int is x0: FiberFilter:clampMin(a: target:minX(), b: x);
		local Int is y0: FiberFilter:clampMin(a: target:minY(), b: y);
		local Int is x1: FiberFilter:clampMax(a: target:maxX(), b: x + w);
		local Int is y1: FiberFilter:clampMax(a: target:maxY(), b: y + h);
		if { x1 <= x0 || y1 <= y0 } then { return; }
		local Int is bw: target:width;
		local Int is ptr: target:pixelsPtr;
		local Int is py: y0;
		while { py < y1 } {
			local Int is px: x0;
			while { px < x1 } {
				local Int is off: (py * bw + px) * 4;
				local Int is p: Mem:loadI32(ptr: ptr, byteOffset: off);
				local Int is a: (p >> 24) & 255;
				local Int is lum: (77 * ((p >> 16) & 255) + 150 * ((p >> 8) & 255) + 29 * (p & 255)) / 255;
				if { lum > 255 } then { lum: 255; }
				Mem:storeI32(ptr: ptr, byteOffset: off, val: (a << 24) | (lum << 16) | (lum << 8) | lum);
				px: px + 1;
			}
			py: py + 1;
		}
	}

	## Inverts RGB channels in ([x], [y], [w], [h]), preserving alpha.
	held Function is invert(FiberTarget is target, Int is x, Int is y, Int is w, Int is h){
		if { !target:isValid() || w <= 0 || h <= 0 } then { return; }
		local Int is x0: FiberFilter:clampMin(a: target:minX(), b: x);
		local Int is y0: FiberFilter:clampMin(a: target:minY(), b: y);
		local Int is x1: FiberFilter:clampMax(a: target:maxX(), b: x + w);
		local Int is y1: FiberFilter:clampMax(a: target:maxY(), b: y + h);
		if { x1 <= x0 || y1 <= y0 } then { return; }
		local Int is bw: target:width;
		local Int is ptr: target:pixelsPtr;
		local Int is py: y0;
		while { py < y1 } {
			local Int is px: x0;
			while { px < x1 } {
				local Int is off: (py * bw + px) * 4;
				local Int is p: Mem:loadI32(ptr: ptr, byteOffset: off);
				local Int is a: (p >> 24) & 255;
				local Int is r: 255 - ((p >> 16) & 255);
				local Int is g: 255 - ((p >> 8) & 255);
				local Int is b: 255 - (p & 255);
				Mem:storeI32(ptr: ptr, byteOffset: off, val: (a << 24) | (r << 16) | (g << 8) | b);
				px: px + 1;
			}
			py: py + 1;
		}
	}

	## Applies a [tintColor] overlay over ([x], [y], [w], [h]) using Porter-Duff src-over.
	held Function is tint(FiberTarget is target, Int is x, Int is y, Int is w, Int is h, Int is tintColor){
		if { !target:isValid() || w <= 0 || h <= 0 } then { return; }
		local Int is srcA: (tintColor >> 24) & 255;
		if { srcA == 0 } then { return; }
		local Int is x0: FiberFilter:clampMin(a: target:minX(), b: x);
		local Int is y0: FiberFilter:clampMin(a: target:minY(), b: y);
		local Int is x1: FiberFilter:clampMax(a: target:maxX(), b: x + w);
		local Int is y1: FiberFilter:clampMax(a: target:maxY(), b: y + h);
		if { x1 <= x0 || y1 <= y0 } then { return; }
		local Int is bw: target:width;
		local Int is ptr: target:pixelsPtr;
		local Int is srcR: (tintColor >> 16) & 255;
		local Int is srcG: (tintColor >> 8) & 255;
		local Int is srcB: tintColor & 255;
		local Int is py: y0;
		while { py < y1 } {
			local Int is px: x0;
			while { px < x1 } {
				local Int is off: (py * bw + px) * 4;
				local Int is dst: Mem:loadI32(ptr: ptr, byteOffset: off);
				Mem:storeI32(ptr: ptr, byteOffset: off, val: FiberBlend:srcOver(dst: dst, srcA: srcA, srcR: srcR, srcG: srcG, srcB: srcB));
				px: px + 1;
			}
			py: py + 1;
		}
	}

	## Applies a separable box blur with [radius] inside ([x], [y], [w], [h]).
	held Function is boxBlur(FiberTarget is target, Int is x, Int is y, Int is w, Int is h, Int is radius){
		if { !target:isValid() || w <= 0 || h <= 0 || radius <= 0 } then { return; }
		local Int is x0: FiberFilter:clampMin(a: target:minX(), b: x);
		local Int is y0: FiberFilter:clampMin(a: target:minY(), b: y);
		local Int is x1: FiberFilter:clampMax(a: target:maxX(), b: x + w);
		local Int is y1: FiberFilter:clampMax(a: target:maxY(), b: y + h);
		local Int is rw: x1 - x0;
		local Int is rh: y1 - y0;
		if { rw <= 0 || rh <= 0 } then { return; }

		local Int is bw: target:width;
		local Int is ptr: target:pixelsPtr;
		local Int is tmpPtr: Mem:alloc(bytes: rw * rh * 4);
		if { tmpPtr == 0 } then { return; }
		Defer:push(action: { Mem:free(ptr: tmpPtr); });

		# Horizontal pass -> tmpPtr
		local Int is py: 0;
		while { py < rh } {
			local Int is sy: y0 + py;
			local Int is px: 0;
			while { px < rw } {
				local Int is sumA: 0;
				local Int is sumR: 0;
				local Int is sumG: 0;
				local Int is sumB: 0;
				local Int is cnt: 0;
				local Int is dx: -radius;
				while { dx <= radius } {
					local Int is sx: x0 + px + dx;
					if { sx < x0 } then { sx: x0; }
					if { sx >= x1 } then { sx: x1 - 1; }
					local Int is p: Mem:loadI32(ptr: ptr, byteOffset: (sy * bw + sx) * 4);
					sumA: sumA + ((p >> 24) & 255);
					sumR: sumR + ((p >> 16) & 255);
					sumG: sumG + ((p >> 8) & 255);
					sumB: sumB + (p & 255);
					cnt: cnt + 1;
					dx: dx + 1;
				}
				Mem:storeI32(ptr: tmpPtr, byteOffset: (py * rw + px) * 4, val: FiberBlend:pack(
					a: sumA / cnt, r: sumR / cnt, g: sumG / cnt, b: sumB / cnt
				));
				px: px + 1;
			}
			py: py + 1;
		}

		# Vertical pass -> ptr
		local Int is py2: 0;
		while { py2 < rh } {
			local Int is dy2: y0 + py2;
			local Int is px2: 0;
			while { px2 < rw } {
				local Int is sumA: 0;
				local Int is sumR: 0;
				local Int is sumG: 0;
				local Int is sumB: 0;
				local Int is cnt: 0;
				local Int is dy: -radius;
				while { dy <= radius } {
					local Int is sy2: py2 + dy;
					if { sy2 < 0 } then { sy2: 0; }
					if { sy2 >= rh } then { sy2: rh - 1; }
					local Int is p: Mem:loadI32(ptr: tmpPtr, byteOffset: (sy2 * rw + px2) * 4);
					sumA: sumA + ((p >> 24) & 255);
					sumR: sumR + ((p >> 16) & 255);
					sumG: sumG + ((p >> 8) & 255);
					sumB: sumB + (p & 255);
					cnt: cnt + 1;
					dy: dy + 1;
				}
				Mem:storeI32(ptr: ptr, byteOffset: (dy2 * bw + (x0 + px2)) * 4, val: FiberBlend:pack(
					a: sumA / cnt, r: sumR / cnt, g: sumG / cnt, b: sumB / cnt
				));
				px2: px2 + 1;
			}
			py2: py2 + 1;
		}
	}
}
