#! Package base:suit
#! Double-buffered [SuitCanvas] layer allowing a producer thread to rasterize without blocking composition.

Class is LayerBuffer{
	replace [String] is namespace: ['base', 'suit'];

	merge [[String]] is using: [
		['base', 'sys', SpinLock],
		['base', 'sys', as Defer()],
		['base', 'sys', as Mem()],
		['base', 'suit', SuitCanvas]
	];

	Int is x: 0;
	Int is y: 0;
	Boolean is visible: true;
	Boolean is transparent: false;

	local SpinLock is lock: ();
	local SuitCanvas is front: (width: 0, height: 0);
	local SuitCanvas is back: (width: 0, height: 0);
	local Int is generation: 0;
	local Int is frontW: 0;
	local Int is frontH: 0;

	## Initializes a new [LayerBuffer] instance with [width], [height], [x], [y], ....
	replace Function is init(
		Int is width: 1,
		Int is height: 1,
		Int is x: 0,
		Int is y: 0,
		Boolean is visible: true,
		Boolean is transparent: false
	){
		:x: x;
		:y: y;
		:visible: visible;
		:transparent: transparent;
		lock: SpinLock();
		front: SuitCanvas(width: width, height: height);
		back: SuitCanvas(width: width, height: height);
		frontW: width;
		frontH: height;
		generation: 0;
	}

	## Returns the producer-owned back [SuitCanvas], resized to ([width], [height]) if needed.
	Function of SuitCanvas is acquireBack(Int is width, Int is height){
		lock:lock();
		Defer:push(action: { lock:unlock(); });
		if { width > 0 && height > 0 } then {
			back:resize(width: width, height: height);
		}
		return back;
	}

	## Swaps the completed back buffer to front and advances [generation] atomically.
	Function of Int is publish(Int is x: -999999, Int is y: -999999){
		lock:lock();
		Defer:push(action: { lock:unlock(); });
		if { x != -999999 } then { :x: x; }
		if { y != -999999 } then { :y: y; }
		local SuitCanvas is tmp: front;
		front: back;
		back: tmp;
		frontW: front:width;
		frontH: front:height;
		generation: generation + 1;
		return generation;
	}

	## Current published frame generation counter.
	Function of Int is currentGeneration(){
		lock:lock();
		Defer:push(action: { lock:unlock(); });
		return generation;
	}

	## Copies the current front buffer into [dst] at ([x], [y]) under lock, handling alpha when [transparent] is true.
	Function is compositeInto(SuitCanvas is dst){
		if { !visible } then { return; }
		lock:lock();
		Defer:push(action: { lock:unlock(); });
		local Int is sw: front:width;
		local Int is sh: front:height;
		local Int is srcPtr: front:pixelsAddr();
		local Int is dstPtr: dst:pixelsAddr();
		local Int is dw: dst:width;
		local Int is dh: dst:height;
		if { srcPtr == 0 || dstPtr == 0 || sw <= 0 || sh <= 0 || dw <= 0 || dh <= 0 } then {
			return;
		}

		local Int is dx0: x;
		local Int is dy0: y;
		local Int is sx0: 0;
		local Int is sy0: 0;
		if { dx0 < 0 } then { sx0: 0 - dx0; dx0: 0; }
		if { dy0 < 0 } then { sy0: 0 - dy0; dy0: 0; }
		local Int is copyW: sw - sx0;
		if { dx0 + copyW > dw } then { copyW: dw - dx0; }
		local Int is copyH: sh - sy0;
		if { dy0 + copyH > dh } then { copyH: dh - dy0; }

		if { copyW <= 0 || copyH <= 0 } then {
			return;
		}

		if { !transparent } then {
			local Int is row: 0;
			local Int is rowBytes: copyW * 4;
			while { row < copyH } {
				local Int is sOff: ((sy0 + row) * sw + sx0) * 4;
				local Int is dOff: ((dy0 + row) * dw + dx0) * 4;
				Mem:copy(dst: dstPtr + dOff, src: srcPtr + sOff, bytes: rowBytes);
				row: row + 1;
			}
		} else {
			local Int is row: 0;
			while { row < copyH } {
				local Int is col: 0;
				local Int is sRowBase: (sy0 + row) * sw + sx0;
				local Int is dRowBase: (dy0 + row) * dw + dx0;
				while { col < copyW } {
					local Int is sp: Mem:loadI32(ptr: srcPtr, byteOffset: (sRowBase + col) * 4);
					local Int is sa: (sp >> 24) & 255;
					if { sa == 255 } then {
						Mem:storeI32(ptr: dstPtr, byteOffset: (dRowBase + col) * 4, val: sp);
					} else {
						if { sa > 0 } then {
							local Int is dp: Mem:loadI32(ptr: dstPtr, byteOffset: (dRowBase + col) * 4);
							local Int is invA: 255 - sa;
							local Int is sr: (sp >> 16) & 255;
							local Int is sg: (sp >> 8) & 255;
							local Int is sb: sp & 255;
							local Int is dr: (dp >> 16) & 255;
							local Int is dg: (dp >> 8) & 255;
							local Int is db: dp & 255;
							local Int is tr: (sr * sa) + (dr * invA);
							local Int is tg: (sg * sa) + (dg * invA);
							local Int is tb: (sb * sa) + (db * invA);
							local Int is or: (tr + 1 + (tr >> 8)) >> 8;
							local Int is og: (tg + 1 + (tg >> 8)) >> 8;
							local Int is ob: (tb + 1 + (tb >> 8)) >> 8;
							local Int is outPx: (255 << 24) | (or << 16) | (og << 8) | ob;
							Mem:storeI32(ptr: dstPtr, byteOffset: (dRowBase + col) * 4, val: outPx);
						}
					}
					col: col + 1;
				}
				row: row + 1;
			}
		}
	}

	## True when either front or back canvas holds an allocated pixel buffer.
	Function of Boolean is hasBuffers(){
		lock:lock();
		Defer:push(action: { lock:unlock(); });
		return front:pixelsAddr() != 0 || back:pixelsAddr() != 0;
	}

	## Releases native pixel buffers.
	Function is dispose(){
		lock:lock();
		Defer:push(action: { lock:unlock(); });
		front:dispose();
		back:dispose();
		frontW: 0;
		frontH: 0;
	}
}
