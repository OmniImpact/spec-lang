#! Package base:fabric
#! Separable O(W*H) Gaussian-approximating blur [ImageEffect] (`0..100%`, default `0%` = off)
#! that opts into a dedicated worker thread stage when hosted in a media pipeline.

Class of ImageEffect is GaussianBlurEffect{
	replace [String] is namespace: ['base', 'fabric'];

	merge [[String]] is using: [
		['base', 'fabric', [ImageEffect, PixelCanvas]],
		['base', 'math', as Math()],
		['base', 'sys', as Mem()]
	];

	local Float is blurPctVal: 0.0;
	local Int is radiusVal: 0;
	local Int is scratchPtr: 0;
	local Int is scratchBytes: 0;

	## Sets blur strength percentage in `0.0..100.0` (`0.0` = bypassed, `100.0` = radius 8px).
	Function is setBlurPercent(Float is pct){
		local Float is clamped: pct;
		if { clamped < 0.0 } then { clamped: 0.0; }
		if { clamped > 100.0 } then { clamped: 100.0; }
		blurPctVal: clamped;
		radiusVal: Math:toInt(value: (clamped / 100.0) * 8.0 + 0.5);
	}

	## Returns current blur percentage (`0.0..100.0`).
	Function of Float is blurPercent(){
		return blurPctVal;
	}

	## Returns current blur kernel radius in pixels (`0..8`).
	Function of Int is radius(){
		return radiusVal;
	}

	replace Function of String is effectName(){
		return 'gaussian_blur';
	}

	replace Function of Boolean is isBypassed(){
		return radiusVal <= 0;
	}

	replace Function of Boolean is preferDedicatedThread(){
		return true;
	}

	local Function of Boolean is ensureScratch(Int is bytes){
		if { scratchBytes >= bytes && scratchPtr != 0 } then { return true; }
		if { scratchPtr != 0 } then { Mem:free(ptr: scratchPtr); }
		scratchPtr: Mem:alloc(bytes: bytes);
		scratchBytes: if({ scratchPtr != 0 }, { bytes }, { 0 });
		return scratchPtr != 0;
	}

	local Function is boxPassH(Int is src, Int is dst, Int is w, Int is h, Int is r){
		local Int is span: r * 2 + 1;
		local Int is y: 0;
		while { y < h } {
			local Int is rowOff: y * w * 4;
			local Int is firstPx: Mem:loadU32(ptr: src, byteOffset: rowOff);
			local Int is sumR: ((firstPx >> 16) & 255) * (r + 1);
			local Int is sumG: ((firstPx >> 8) & 255) * (r + 1);
			local Int is sumB: (firstPx & 255) * (r + 1);
			local Int is k: 1;
			while { k <= r } {
				local Int is cx: if({ k < w }, { k }, { w - 1 });
				local Int is px: Mem:loadU32(ptr: src, byteOffset: rowOff + cx * 4);
				sumR: sumR + ((px >> 16) & 255);
				sumG: sumG + ((px >> 8) & 255);
				sumB: sumB + (px & 255);
				k++;
			}
			local Int is x: 0;
			while { x < w } {
				local Int is curOff: rowOff + x * 4;
				local Int is alpha: Mem:loadU32(ptr: src, byteOffset: curOff) & (-16777216);
				local Int is outPx: alpha | ((sumR / span) << 16) | ((sumG / span) << 8) | (sumB / span);
				Mem:storeI32(ptr: dst, byteOffset: curOff, val: outPx);

				local Int is subX: if({ x - r > 0 }, { x - r }, { 0 });
				local Int is addX: if({ x + r + 1 < w }, { x + r + 1 }, { w - 1 });
				local Int is pSub: Mem:loadU32(ptr: src, byteOffset: rowOff + subX * 4);
				local Int is pAdd: Mem:loadU32(ptr: src, byteOffset: rowOff + addX * 4);
				sumR: sumR + ((pAdd >> 16) & 255) - ((pSub >> 16) & 255);
				sumG: sumG + ((pAdd >> 8) & 255) - ((pSub >> 8) & 255);
				sumB: sumB + (pAdd & 255) - (pSub & 255);
				x++;
			}
			y++;
		}
	}

	local Function is boxPassV(Int is src, Int is dst, Int is w, Int is h, Int is r){
		local Int is span: r * 2 + 1;
		local Int is stride: w * 4;
		local Int is x: 0;
		while { x < w } {
			local Int is colOff: x * 4;
			local Int is firstPx: Mem:loadU32(ptr: src, byteOffset: colOff);
			local Int is sumR: ((firstPx >> 16) & 255) * (r + 1);
			local Int is sumG: ((firstPx >> 8) & 255) * (r + 1);
			local Int is sumB: (firstPx & 255) * (r + 1);
			local Int is k: 1;
			while { k <= r } {
				local Int is cy: if({ k < h }, { k }, { h - 1 });
				local Int is px: Mem:loadU32(ptr: src, byteOffset: cy * stride + colOff);
				sumR: sumR + ((px >> 16) & 255);
				sumG: sumG + ((px >> 8) & 255);
				sumB: sumB + (px & 255);
				k++;
			}
			local Int is y: 0;
			while { y < h } {
				local Int is curOff: y * stride + colOff;
				local Int is alpha: Mem:loadU32(ptr: src, byteOffset: curOff) & (-16777216);
				local Int is outPx: alpha | ((sumR / span) << 16) | ((sumG / span) << 8) | (sumB / span);
				Mem:storeI32(ptr: dst, byteOffset: curOff, val: outPx);

				local Int is subY: if({ y - r > 0 }, { y - r }, { 0 });
				local Int is addY: if({ y + r + 1 < h }, { y + r + 1 }, { h - 1 });
				local Int is pSub: Mem:loadU32(ptr: src, byteOffset: subY * stride + colOff);
				local Int is pAdd: Mem:loadU32(ptr: src, byteOffset: addY * stride + colOff);
				sumR: sumR + ((pAdd >> 16) & 255) - ((pSub >> 16) & 255);
				sumG: sumG + ((pAdd >> 8) & 255) - ((pSub >> 8) & 255);
				sumB: sumB + (pAdd & 255) - (pSub & 255);
				y++;
			}
			x++;
		}
	}

	replace Function is apply(PixelCanvas is canvas){
		local Int is r: radiusVal;
		local Int is w: canvas:width;
		local Int is h: canvas:height;
		local Int is addr: canvas:pixelsAddr();
		if { r <= 0 || w <= 1 || h <= 1 || addr == 0 } then { return; }
		local Int is bytes: w * h * 4;
		if { !ensureScratch(bytes: bytes) } then { return; }
		# Two separable box passes closely approximate a Gaussian kernel in O(W*H).
		boxPassH(src: addr, dst: scratchPtr, w: w, h: h, r: r);
		boxPassV(src: scratchPtr, dst: addr, w: w, h: h, r: r);
		boxPassH(src: addr, dst: scratchPtr, w: w, h: h, r: r);
		boxPassV(src: scratchPtr, dst: addr, w: w, h: h, r: r);
	}

	replace Function is destroy(){
		if { scratchPtr != 0 } then {
			Mem:free(ptr: scratchPtr);
			scratchPtr: 0;
			scratchBytes: 0;
		}
	}
}
