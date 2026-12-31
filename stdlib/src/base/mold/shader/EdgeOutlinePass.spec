#! Package base:mold:shader
#! Reusable 2-pass screen-space silhouette edge-detection pass for object selection highlights.

## Detects silhouette boundaries via a reusable 1-byte mask buffer and paints a crisp 2px accent border.
Class is EdgeOutlinePass{
	replace [String] is namespace: ['base', 'mold', 'shader'];

	merge [[String]] is using: [
		['base', 'sys', as Mem()]
	];

	local Int is maskAddr: 0;
	local Int is maskCap: 0;

	local Function of Boolean is ensureMask(Int is needed){
		if { needed <= 0 } then { return false; }
		if { maskAddr != 0 && maskCap >= needed } then { return true; }
		if { maskAddr != 0 } then {
			Mem:free(ptr: maskAddr);
			maskAddr: 0;
			maskCap: 0;
		}
		maskAddr: Mem:alloc(bytes: needed);
		if { maskAddr == 0 } then { return false; }
		maskCap: needed;
		return true;
	}

	## Highlights silhouette edges of pixels matching [primaryRgb] or [secondaryRgb] (within [tolerance]) using [accentArgb].
	Function is highlightColorMatch(
		Int is pxAddr,
		Int is w,
		Int is h,
		Int is primaryRgb,
		Int is secondaryRgb,
		Int is accentArgb,
		Int is tolerance: 3
	){
		if { pxAddr == 0 || w < 3 || h < 3 } then { return; }
		local Int is totalPx: w * h;
		if { !ensureMask(needed: totalPx) } then { return; }

		local Int is pR: (primaryRgb >> 16) & 0xFF;
		local Int is pG: (primaryRgb >> 8) & 0xFF;
		local Int is pB: primaryRgb & 0xFF;
		local Int is sR: (secondaryRgb >> 16) & 0xFF;
		local Int is sG: (secondaryRgb >> 8) & 0xFF;
		local Int is sB: secondaryRgb & 0xFF;
		local Int is negTol: -tolerance;
		local Int is edgeCol: 0xFF000000 | (accentArgb & 0x00FFFFFF);

		# Pass 1: Build immutable 1-byte mask and track tight screen bounding box of matched pixels.
		local Int is minX: w;
		local Int is maxX: -1;
		local Int is minY: h;
		local Int is maxY: -1;
		local Int is y: 0;
		while { y < h } {
			local Int is rowIdx: y * w;
			local Int is x: 0;
			while { x < w } {
				local Int is idx: rowIdx + x;
				local Int is px: Mem:loadI32(ptr: pxAddr, byteOffset: idx * 4);
				local Int is r: (px >> 16) & 0xFF;
				local Int is g: (px >> 8) & 0xFF;
				local Int is b: px & 0xFF;
				local Int is drP: r - pR;
				local Int is dgP: g - pG;
				local Int is dbP: b - pB;
				local Boolean is hit: drP >= negTol && drP <= tolerance && dgP >= negTol && dgP <= tolerance && dbP >= negTol && dbP <= tolerance;
				if { !hit } then {
					local Int is drS: r - sR;
					local Int is dgS: g - sG;
					local Int is dbS: b - sB;
					hit: drS >= negTol && drS <= tolerance && dgS >= negTol && dgS <= tolerance && dbS >= negTol && dbS <= tolerance;
				}
				if { hit } then {
					Mem:storeByte(ptr: maskAddr, byteOffset: idx, val: 1);
					if { x < minX } then { minX: x; }
					if { x > maxX } then { maxX: x; }
					if { y < minY } then { minY: y; }
					if { y > maxY } then { maxY: y; }
				} else {
					Mem:storeByte(ptr: maskAddr, byteOffset: idx, val: 0);
				}
				x: x + 1;
			}
			y: y + 1;
		}
		if { maxX < minX || maxY < minY } then { return; }

		# Pass 2: Read immutable mask neighbors inside the matched bounding box and paint 2px silhouette edges.
		local Int is startY: if({ minY < 1 }, { 1 }, { minY });
		local Int is endY: if({ maxY > h - 2 }, { h - 2 }, { maxY });
		local Int is startX: if({ minX < 1 }, { 1 }, { minX });
		local Int is endX: if({ maxX > w - 2 }, { w - 2 }, { maxX });
		local Int is py: startY;
		while { py <= endY } {
			local Int is rowIdx: py * w;
			local Int is px: startX;
			while { px <= endX } {
				local Int is idx: rowIdx + px;
				if { Mem:loadByte(ptr: maskAddr, byteOffset: idx) == 1 } then {
					local Boolean is missL: Mem:loadByte(ptr: maskAddr, byteOffset: idx - 1) == 0;
					local Boolean is missR: Mem:loadByte(ptr: maskAddr, byteOffset: idx + 1) == 0;
					local Boolean is missU: Mem:loadByte(ptr: maskAddr, byteOffset: idx - w) == 0;
					local Boolean is missD: Mem:loadByte(ptr: maskAddr, byteOffset: idx + w) == 0;
					if { missL || missR || missU || missD } then {
						Mem:storeI32(ptr: pxAddr, byteOffset: idx * 4, val: edgeCol);
						if { missL } then { Mem:storeI32(ptr: pxAddr, byteOffset: (idx - 1) * 4, val: edgeCol); }
						if { missR } then { Mem:storeI32(ptr: pxAddr, byteOffset: (idx + 1) * 4, val: edgeCol); }
						if { missU } then { Mem:storeI32(ptr: pxAddr, byteOffset: (idx - w) * 4, val: edgeCol); }
						if { missD } then { Mem:storeI32(ptr: pxAddr, byteOffset: (idx + w) * 4, val: edgeCol); }
					}
				}
				px: px + 1;
			}
			py: py + 1;
		}
	}

	## Releases the reusable 1-byte mask buffer.
	Function is dispose(){
		if { maskAddr != 0 } then {
			Mem:free(ptr: maskAddr);
			maskAddr: 0;
			maskCap: 0;
		}
	}

	## Destroys native buffers owned by this edge outline pass.
	Function is destroy(){
		dispose();
	}
}
