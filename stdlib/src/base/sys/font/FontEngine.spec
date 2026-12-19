#! Package base:sys:font
#! Pure-Spec font handle registry unifying [TtfFont] outlines and [FreeTypeEmoji] bitmap strikes.

Class is FontEngine{
	replace [String] is namespace: ['base', 'sys', 'font'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'sys', [as Defer(), as Mem(), as Process(), SpinLock]],
		['base', 'sys', 'font', [FreeTypeEmoji, TtfFont]]
	];

	held SpinLock is regLock: ();
	# Parallel handle tables (1-based handle index). kind: 0=free, 1=TtfFont, 2=FreeTypeEmoji
	held [Int] is kinds: [];
	held Array of TtfFont is ttfSlots: Array();
	held Array of FreeTypeEmoji is ftSlots: Array();

	## Loads SFNT font bytes at [dataPtr] ([dataLen] bytes). Returns a 1-based handle, or `0` on failure.
	held Function of Int is initMemory(Int is dataPtr, Int is dataLen){
		local TtfFont is ttf: ();
		if { ttf:loadMemory(srcPtr: dataPtr, len: dataLen) } then {
			return FontEngine:allocSlot(kind: 1, ttf: ttf, ft: FreeTypeEmoji());
		}
		if { Process:osName() == 'linux' } then {
			local FreeTypeEmoji is ft: ();
			if { ft:loadMemory(srcPtr: dataPtr, len: dataLen) } then {
				return FontEngine:allocSlot(kind: 2, ttf: TtfFont(), ft: ft);
			}
		}
		return 0;
	}

	local held Function of Int is allocSlot(Int is kind, TtfFont is ttf, FreeTypeEmoji is ft){
		FontEngine:regLock:lock();
		Defer:push(action: { FontEngine:regLock:unlock(); });
		local Int is n: FontEngine:kinds:length();
		local Int is idx: 0;
		while { idx < n } {
			if { FontEngine:kinds:get(index: idx, default: 0) == 0 } then {
				FontEngine:kinds:set(index: idx, item: kind);
				FontEngine:ttfSlots:set(index: idx, item: ttf);
				FontEngine:ftSlots:set(index: idx, item: ft);
				return idx + 1;
			}
			idx++;
		}
		FontEngine:kinds:push(item: kind);
		FontEngine:ttfSlots:add(item: ttf);
		FontEngine:ftSlots:add(item: ft);
		return n + 1;
	}

	## Closes font [handle] and frees its backing memory.
	held Function is close(Int is handle){
		local Int is idx: handle - 1;
		if { idx < 0 } then { return; }
		FontEngine:regLock:lock();
		Defer:push(action: { FontEngine:regLock:unlock(); });
		if { idx >= FontEngine:kinds:length() } then { return; }
		local Int is k: FontEngine:kinds:get(index: idx, default: 0);
		if { k == 1 } then { FontEngine:ttfSlots:get(index: idx):destroy(); }
		if { k == 2 } then { FontEngine:ftSlots:get(index: idx):destroy(); }
		FontEngine:kinds:set(index: idx, item: 0);
	}

	## Returns pixel scale for [handle] at [pixelHeight].
	held Function of Float is scale(Int is handle, Int is pixelHeight){
		local Int is idx: handle - 1;
		if { idx < 0 || pixelHeight <= 0 } then { return 0.0; }
		FontEngine:regLock:lock();
		Defer:push(action: { FontEngine:regLock:unlock(); });
		local Int is k: FontEngine:kinds:get(index: idx, default: 0);
		if { k == 1 } then { return FontEngine:ttfSlots:get(index: idx):scaleForPixelHeight(pixelHeight: pixelHeight); }
		if { k == 2 } then { return (pixelHeight as Float) / 1000.0; }
		return 0.0;
	}

	## Writes `[ascent, descent, lineGap]` (3 x i32) into [outPtr].
	held Function of Int is vmetrics(Int is handle, Int is outPtr){
		local Int is idx: handle - 1;
		if { idx < 0 || outPtr == 0 } then { return 0; }
		FontEngine:regLock:lock();
		Defer:push(action: { FontEngine:regLock:unlock(); });
		local Int is k: FontEngine:kinds:get(index: idx, default: 0);
		if { k == 1 } then {
			local TtfFont is f: FontEngine:ttfSlots:get(index: idx);
			Mem:storeI32(ptr: outPtr, byteOffset: 0, val: f:ascent);
			Mem:storeI32(ptr: outPtr, byteOffset: 4, val: f:descent);
			Mem:storeI32(ptr: outPtr, byteOffset: 8, val: f:lineGap);
			return 1;
		}
		if { k == 2 } then {
			Mem:storeI32(ptr: outPtr, byteOffset: 0, val: 850);
			Mem:storeI32(ptr: outPtr, byteOffset: 4, val: -150);
			Mem:storeI32(ptr: outPtr, byteOffset: 8, val: 0);
			return 1;
		}
		return 0;
	}

	## Writes `[advance, lsb]` (2 x i32) into [outPtr].
	held Function of Int is hmetrics(Int is handle, Int is cp, Int is outPtr){
		local Int is idx: handle - 1;
		if { idx < 0 || outPtr == 0 } then { return 0; }
		FontEngine:regLock:lock();
		Defer:push(action: { FontEngine:regLock:unlock(); });
		local Int is k: FontEngine:kinds:get(index: idx, default: 0);
		if { k == 1 } then {
			local [Int] is hm: FontEngine:ttfSlots:get(index: idx):hmetrics(cp: cp);
			Mem:storeI32(ptr: outPtr, byteOffset: 0, val: hm:get(index: 0, default: 0));
			Mem:storeI32(ptr: outPtr, byteOffset: 4, val: hm:get(index: 1, default: 0));
			return 1;
		}
		if { k == 2 } then {
			local [Int] is hm: FontEngine:ftSlots:get(index: idx):hmetrics(cp: cp);
			Mem:storeI32(ptr: outPtr, byteOffset: 0, val: hm:get(index: 0, default: 0));
			Mem:storeI32(ptr: outPtr, byteOffset: 4, val: hm:get(index: 1, default: 0));
			return 1;
		}
		return 0;
	}

	## Returns legacy `kern` advance between [cp1] and [cp2].
	held Function of Int is kernAdvance(Int is handle, Int is cp1, Int is cp2){
		local Int is idx: handle - 1;
		if { idx < 0 } then { return 0; }
		FontEngine:regLock:lock();
		Defer:push(action: { FontEngine:regLock:unlock(); });
		if { FontEngine:kinds:get(index: idx, default: 0) == 1 } then {
			return FontEngine:ttfSlots:get(index: idx):kernAdvance(cp1: cp1, cp2: cp2);
		}
		return 0;
	}

	## Writes `[x0, y0, x1, y1]` (4 x i32) into [outPtr]; returns `1` (alpha8), `2` (ARGB32), or `0`.
	held Function of Int is glyphBoxSubpixel(Int is handle, Int is cp, Int is pixelHeight, Float is shiftX, Int is outPtr){
		local Int is idx: handle - 1;
		if { idx < 0 || outPtr == 0 || pixelHeight <= 0 } then { return 0; }
		FontEngine:regLock:lock();
		Defer:push(action: { FontEngine:regLock:unlock(); });
		local Int is k: FontEngine:kinds:get(index: idx, default: 0);
		if { k == 1 } then {
			local [Int] is b: FontEngine:ttfSlots:get(index: idx):glyphBoxSubpixel(cp: cp, pixelHeight: pixelHeight, shiftX: shiftX);
			times 4 { (Int is i) Mem:storeI32(ptr: outPtr, byteOffset: i * 4, val: b:get(index: i, default: 0)); }
			return b:get(index: 4, default: 0);
		}
		if { k == 2 } then {
			local [Int] is b: FontEngine:ftSlots:get(index: idx):glyphBox(cp: cp, pixelHeight: pixelHeight);
			times 4 { (Int is i) Mem:storeI32(ptr: outPtr, byteOffset: i * 4, val: b:get(index: i, default: 0)); }
			return b:get(index: 4, default: 0);
		}
		return 0;
	}

	## Rasterizes [cp] into [dstPtr] ([gw] x [gh]); returns `1` (alpha8), `2` (ARGB32), or `0`.
	held Function of Int is rasterizeGlyphSubpixel(
		Int is handle, Int is cp, Int is pixelHeight, Float is shiftX, Int is dstPtr, Int is gw, Int is gh
	){
		local Int is idx: handle - 1;
		if { idx < 0 || dstPtr == 0 || pixelHeight <= 0 || gw <= 0 || gh <= 0 } then { return 0; }
		FontEngine:regLock:lock();
		Defer:push(action: { FontEngine:regLock:unlock(); });
		local Int is k: FontEngine:kinds:get(index: idx, default: 0);
		if { k == 1 } then {
			return FontEngine:ttfSlots:get(index: idx):rasterizeGlyphSubpixel(
				cp: cp, pixelHeight: pixelHeight, shiftX: shiftX, dstPtr: dstPtr, gw: gw, gh: gh
			);
		}
		if { k == 2 } then {
			return FontEngine:ftSlots:get(index: idx):rasterize(cp: cp, dstPtr: dstPtr, dw: gw, dh: gh);
		}
		return 0;
	}

	## Returns `true` if [handle] contains a glyph for [cp].
	held Function of Boolean is hasGlyph(Int is handle, Int is cp){
		local Int is idx: handle - 1;
		if { idx < 0 } then { return false; }
		FontEngine:regLock:lock();
		Defer:push(action: { FontEngine:regLock:unlock(); });
		local Int is k: FontEngine:kinds:get(index: idx, default: 0);
		if { k == 1 } then { return FontEngine:ttfSlots:get(index: idx):findGlyphIndex(cp: cp) != 0; }
		if { k == 2 } then { return FontEngine:ftSlots:get(index: idx):hasGlyph(cp: cp); }
		return false;
	}
}
