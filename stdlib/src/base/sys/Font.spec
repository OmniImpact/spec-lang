#! Package base:sys
#! Spec-side font layout, glyph spacing, weight boosting, measurement, and rasterization over thin `base:sysinternal:Font` primitives.

Class is Font{
	replace [String] is namespace: ['base', 'sys'];

	merge [[String]] is using: [
		['base', 'sys', as Mem()],
		['base', 'sys', as File()],
		['base', 'sys', as Defer()],
		['base', 'sys', [FontConfig, OpenTypeGpos, OsError, as Process(), SpinLock]],
		['base', 'sys', 'font', FontEngine],
		['base', 'struct', Array],
		['base', 'sysinternal', [Font, Math]]
	];

	held Array of Int is cachedState: Array([-1, 0, -1, -1, -1, -1, -1, -1, -1]);
	held Array of Int is cachedEmojiHandle: Array([-1]);
	held Array of Int is cachedFallbackHandles: Array();
	held Array of String is cachedFallbackPaths: Array();
	held Array of Int is missingFallbackCps: Array();
	held SpinLock is fallbackLock: ();
	held Array of Int is cachedGposHandles: Array();
	held Array of OpenTypeGpos is cachedGposTables: Array();

	Int is handle: -1;
	Boolean is ownsHandle: true;
	Float is letterSpacing: 0.0;
	Float is weightBoost: 0.35;
	Int is metricsAddr: 0;
	Int is scratchAddr: 0;
	Int is scratchCap: 0;
	Int is glyphCachePtr: 0;
	Int is glyphCacheCap: 0;
	Int is glyphCacheCount: 0;
	Int is glyphCacheBytes: 0;
	local Function of Int is roundToInt(Float is v){
		return base:sysinternal:Math:math_to_int(v: if({ v >= 0.0 }, { v + 0.5 }, { v - 0.5 }));
	}

	local Function of Int is floorToInt(Float is v){
		local Int is t: base:sysinternal:Math:math_to_int(v: v);
		return if({ (t as Float) > v }, { t - 1 }, { t });
	}
	Array of Font is fallbacks: Array();
	Boolean is fallbacksLoaded: false;
	Boolean is isFallbackFont: false;
	Int is lastDrawAdvancePx: 0;
	OpenTypeGpos is gposTable: ();
	Boolean is hasGposTable: false;
	local SpinLock is cacheLock: ();

	local Function of Boolean is usePureSpecEngine(){
		return Process:osName() != 'macos';
	}

	local Function of Int is engInitMemory(Int is dataPtr, Int is dataLen){
		if { usePureSpecEngine() } then { return FontEngine:initMemory(dataPtr: dataPtr, dataLen: dataLen); }
		return base:sysinternal:Font:pal_font_init_memory(data_ptr: dataPtr, data_len: dataLen);
	}

	local Function is engClose(Int is fh){
		if { usePureSpecEngine() } then { FontEngine:close(handle: fh); }
		else { base:sysinternal:Font:pal_font_close(handle: fh); }
	}

	local Function of Float is engScale(Int is fh, Int is pixelHeight){
		if { usePureSpecEngine() } then { return FontEngine:scale(handle: fh, pixelHeight: pixelHeight); }
		return base:sysinternal:Font:pal_font_scale(handle: fh, pixel_height: pixelHeight);
	}

	local Function of Int is engVmetrics(Int is fh, Int is outPtr){
		if { usePureSpecEngine() } then { return FontEngine:vmetrics(handle: fh, outPtr: outPtr); }
		return base:sysinternal:Font:pal_font_vmetrics(handle: fh, out_3_i32_ptr: outPtr);
	}

	local Function of Int is engHmetrics(Int is fh, Int is cp, Int is outPtr){
		if { usePureSpecEngine() } then { return FontEngine:hmetrics(handle: fh, cp: cp, outPtr: outPtr); }
		return base:sysinternal:Font:pal_font_hmetrics(handle: fh, cp: cp, out_2_i32_ptr: outPtr);
	}

	local Function of Int is engKern(Int is fh, Int is cp1, Int is cp2){
		if { usePureSpecEngine() } then { return FontEngine:kernAdvance(handle: fh, cp1: cp1, cp2: cp2); }
		return base:sysinternal:Font:pal_font_kern_advance(handle: fh, cp1: cp1, cp2: cp2);
	}

	local Function of Int is engGlyphBoxSubpixel(Int is fh, Int is cp, Int is pixelHeight, Float is shiftX, Int is outPtr){
		if { usePureSpecEngine() } then {
			return FontEngine:glyphBoxSubpixel(handle: fh, cp: cp, pixelHeight: pixelHeight, shiftX: shiftX, outPtr: outPtr);
		}
		return base:sysinternal:Font:pal_font_glyph_box_subpixel(
			handle: fh, cp: cp, pixel_height: pixelHeight, shift_x: shiftX, out_4_i32_ptr: outPtr
		);
	}

	local Function of Int is engRasterizeSubpixel(Int is fh, Int is cp, Int is pixelHeight, Float is shiftX, Int is dstPtr, Int is gw, Int is gh){
		if { usePureSpecEngine() } then {
			return FontEngine:rasterizeGlyphSubpixel(handle: fh, cp: cp, pixelHeight: pixelHeight, shiftX: shiftX, dstPtr: dstPtr, gw: gw, gh: gh);
		}
		return base:sysinternal:Font:pal_font_rasterize_glyph_subpixel(
			handle: fh, cp: cp, pixel_height: pixelHeight, shift_x: shiftX, dst_ptr: dstPtr, gw: gw, gh: gh
		);
	}

	local Function of Boolean is engHasGlyph(Int is fh, Int is cp){
		if { usePureSpecEngine() } then { return FontEngine:hasGlyph(handle: fh, cp: cp); }
		return base:sysinternal:Font:pal_font_has_glyph(handle: fh, cp: cp) != 0;
	}

	local Function of Int is cstrAddr(String is s){
		local Int is sAddr: Mem:objToAddr(obj: s);
		return if({ sAddr != 0 }, { Mem:loadI64(ptr: sAddr, byteOffset: 0) }, { 0 });
	}

	local Function is ensureMetricsBuf(){
		if { metricsAddr == 0 } then {
			metricsAddr: Mem:alloc(bytes: 16);
		}
	}

	local Function of Int is ensureScratch(Int is needed){
		if { needed <= 0 } then { return 0; }
		if { scratchAddr == 0 } then {
			scratchAddr: Mem:alloc(bytes: needed);
			scratchCap: needed;
		} else {
			if { needed > scratchCap } then {
				scratchAddr: Mem:realloc(ptr: scratchAddr, bytes: needed);
				scratchCap: needed;
			}
		}
		return scratchAddr;
	}

	local Function of Int is glyphKey(Int is fh, Int is cp, Int is pixelHeight, Int is phase){
		return ((fh & 134217727) << 36) | ((pixelHeight & 1023) << 26) | ((phase & 3) << 24) | (cp & 16777215);
	}

	local Function of Int is glyphHashSlot(Int is key, Int is mask){
		return (key ^ (key >> 17) ^ (key >> 33)) & mask;
	}

	local Function is clearGlyphCache(){
		if { glyphCachePtr != 0 && glyphCacheCap > 0 } then {
			local Int is i: 0;
			while { i < glyphCacheCap } {
				local Int is off: i * 64;
				if { Mem:loadI64(ptr: glyphCachePtr, byteOffset: off) != 0 } then {
					local Int is bmp: Mem:loadI64(ptr: glyphCachePtr, byteOffset: off + 40);
					if { bmp != 0 } then {
						Mem:free(ptr: bmp);
					}
				}
				i: i + 1;
			}
			Mem:free(ptr: glyphCachePtr);
		}
		glyphCachePtr: 0;
		glyphCacheCap: 0;
		glyphCacheCount: 0;
		glyphCacheBytes: 0;
	}

	local Function of Boolean is ensureGlyphCacheCapacity(){
		if { glyphCacheBytes > 16777216 } then {
			clearGlyphCache();
		}
		if { glyphCacheCap == 0 } then {
			local Int is initCap: 256;
			local Int is ptr: Mem:alloc(bytes: initCap * 64);
			if { ptr == 0 } then { return false; }
			local Int is i: 0;
			while { i < initCap } {
				Mem:storeI64(ptr: ptr, byteOffset: i * 64, val: 0);
				i: i + 1;
			}
			glyphCachePtr: ptr;
			glyphCacheCap: initCap;
			glyphCacheCount: 0;
			return true;
		}
		if { (glyphCacheCount + 1) * 2 >= glyphCacheCap } then {
			local Int is newCap: glyphCacheCap * 2;
			local Int is newPtr: Mem:alloc(bytes: newCap * 64);
			if { newPtr == 0 } then { return true; }
			local Int is i: 0;
			while { i < newCap } {
				Mem:storeI64(ptr: newPtr, byteOffset: i * 64, val: 0);
				i: i + 1;
			}
			local Int is newMask: newCap - 1;
			i: 0;
			while { i < glyphCacheCap } {
				local Int is oldOff: i * 64;
				local Int is k: Mem:loadI64(ptr: glyphCachePtr, byteOffset: oldOff);
				if { k != 0 } then {
					local Int is slot: glyphHashSlot(key: k, mask: newMask);
					while { Mem:loadI64(ptr: newPtr, byteOffset: slot * 64) != 0 } {
						slot: (slot + 1) & newMask;
					}
					local Int is dstOff: slot * 64;
					Mem:storeI64(ptr: newPtr, byteOffset: dstOff, val: k);
					Mem:storeI64(ptr: newPtr, byteOffset: dstOff + 8, val: Mem:loadI64(ptr: glyphCachePtr, byteOffset: oldOff + 8));
					Mem:storeI64(ptr: newPtr, byteOffset: dstOff + 16, val: Mem:loadI64(ptr: glyphCachePtr, byteOffset: oldOff + 16));
					Mem:storeI64(ptr: newPtr, byteOffset: dstOff + 24, val: Mem:loadI64(ptr: glyphCachePtr, byteOffset: oldOff + 24));
					Mem:storeI64(ptr: newPtr, byteOffset: dstOff + 32, val: Mem:loadI64(ptr: glyphCachePtr, byteOffset: oldOff + 32));
					Mem:storeI64(ptr: newPtr, byteOffset: dstOff + 40, val: Mem:loadI64(ptr: glyphCachePtr, byteOffset: oldOff + 40));
					Mem:storeI64(ptr: newPtr, byteOffset: dstOff + 48, val: Mem:loadI64(ptr: glyphCachePtr, byteOffset: oldOff + 48));
					Mem:storeI64(ptr: newPtr, byteOffset: dstOff + 56, val: Mem:loadI64(ptr: glyphCachePtr, byteOffset: oldOff + 56));
				}
				i: i + 1;
			}
			Mem:free(ptr: glyphCachePtr);
			glyphCachePtr: newPtr;
			glyphCacheCap: newCap;
		}
		return true;
	}

	local Function of Int is lookupOrRasterizeGlyph(Int is fh, Int is cp, Int is pixelHeight, Int is phase){
		if { !ensureGlyphCacheCapacity() } then { return -1; }
		local Int is key: glyphKey(fh: fh, cp: cp, pixelHeight: pixelHeight, phase: phase);
		local Int is mask: glyphCacheCap - 1;
		local Int is slot: glyphHashSlot(key: key, mask: mask);
		local Int is probes: 0;
		while { probes < glyphCacheCap } {
			local Int is off: slot * 64;
			local Int is existing: Mem:loadI64(ptr: glyphCachePtr, byteOffset: off);
			if { existing == key } then { return off; }
			if { existing == 0 } then {
				local Float is shiftX: base:sysinternal:Math:math_to_float(v: phase) * 0.25;
				engHmetrics(fh: fh, cp: cp, outPtr: metricsAddr);
				local Int is adv: Mem:loadS32(ptr: metricsAddr, byteOffset: 0);
				local Int is boxRet: engGlyphBoxSubpixel(
					fh: fh,
					cp: cp,
					pixelHeight: pixelHeight,
					shiftX: shiftX,
					outPtr: metricsAddr
				);
				local Int is isColor: if({ boxRet == 2 }, { 1 }, { 0 });
				local Int is bpp: if({ isColor != 0 }, { 4 }, { 1 });
				local Int is x0: Mem:loadS32(ptr: metricsAddr, byteOffset: 0);
				local Int is y0: Mem:loadS32(ptr: metricsAddr, byteOffset: 4);
				local Int is x1: Mem:loadS32(ptr: metricsAddr, byteOffset: 8);
				local Int is y1: Mem:loadS32(ptr: metricsAddr, byteOffset: 12);
				local Int is gw: x1 - x0;
				local Int is gh: y1 - y0;
				local Int is bmp: 0;
				if { gw > 0 && gh > 0 } then {
					bmp: Mem:alloc(bytes: gw * gh * bpp);
					if { bmp != 0 } then {
						engRasterizeSubpixel(
							fh: fh,
							cp: cp,
							pixelHeight: pixelHeight,
							shiftX: shiftX,
							dstPtr: bmp,
							gw: gw,
							gh: gh
						);
						glyphCacheBytes: glyphCacheBytes + (gw * gh * bpp);
					}
				}
				Mem:storeI64(ptr: glyphCachePtr, byteOffset: off, val: key);
				Mem:storeI64(ptr: glyphCachePtr, byteOffset: off + 8, val: x0);
				Mem:storeI64(ptr: glyphCachePtr, byteOffset: off + 16, val: y0);
				Mem:storeI64(ptr: glyphCachePtr, byteOffset: off + 24, val: gw);
				Mem:storeI64(ptr: glyphCachePtr, byteOffset: off + 32, val: gh);
				Mem:storeI64(ptr: glyphCachePtr, byteOffset: off + 40, val: bmp);
				Mem:storeI64(ptr: glyphCachePtr, byteOffset: off + 48, val: adv);
				Mem:storeI64(ptr: glyphCachePtr, byteOffset: off + 56, val: isColor);
				glyphCacheCount: glyphCacheCount + 1;
				return off;
			}
			slot: (slot + 1) & mask;
			probes: probes + 1;
		}
		return -1;
	}

	## Loads a TrueType/OpenType font from raw bytes at ([dataAddr], [byteLen]).
	Function of Boolean is loadMemory(Int is dataAddr, Int is byteLen){
		if { handle > 0 } then { close(); }
		if { dataAddr == 0 || byteLen <= 0 } then { return false; }
		handle: engInitMemory(dataPtr: dataAddr, dataLen: byteLen);
		ownsHandle: true;
		return handle > 0;
	}

	local Function is registerGpos(Int is fontHandle, OpenTypeGpos is gpos){
		if { fontHandle <= 0 } then { return; }
		local Int is i: 0;
		while { i < Font:cachedGposHandles:length() } {
			if { Font:cachedGposHandles:get(index: i) == fontHandle } then {
				Font:cachedGposTables:set(index: i, item: gpos);
				return;
			}
			i: i + 1;
		}
		Font:cachedGposHandles:add(item: fontHandle);
		Font:cachedGposTables:add(item: gpos);
	}

	local Function is bindCachedGpos(Int is fontHandle){
		hasGposTable: false;
		if { fontHandle <= 0 } then { return; }
		local Int is i: 0;
		while { i < Font:cachedGposHandles:length() } {
			if { Font:cachedGposHandles:get(index: i) == fontHandle } then {
				gposTable: Font:cachedGposTables:get(index: i);
				hasGposTable: true;
				return;
			}
			i: i + 1;
		}
	}

	local Function of Int is kernAdvanceFor(Int is fontHandle, Int is cp1, Int is cp2){
		local Int is k: engKern(fh: fontHandle, cp1: cp1, cp2: cp2);
		if { k != 0 } then { return k; }
		if { fontHandle == handle } then {
			if { !hasGposTable } then { return 0; }
			return gposTable:kernAdvance(cp1: cp1, cp2: cp2);
		}
		local Int is i: 0;
		while { i < Font:cachedGposHandles:length() } {
			if { Font:cachedGposHandles:get(index: i) == fontHandle } then {
				return Font:cachedGposTables:get(index: i):kernAdvance(cp1: cp1, cp2: cp2);
			}
			i: i + 1;
		}
		return 0;
	}

	## Loads a TrueType/OpenType font from [path] using `base:sys:File`.
	Function of Boolean is load(String is path){
		local String is bytes: fileReadResult(path: path):unwrapOr(default: '');
		if { bytes:length() == 0 } then { return false; }
		if { !loadMemory(dataAddr: :cstrAddr(s: bytes), byteLen: bytes:length()) } then {
			return false;
		}
		local OpenTypeGpos is gpos: ();
		if { gpos:parse(fontBytes: bytes) } then {
			registerGpos(fontHandle: handle, gpos: gpos);
			gposTable: gpos;
			hasGposTable: true;
		} else {
			hasGposTable: false;
		}
		return true;
	}

	## Resolves and loads the OS default sans-serif TrueType font (cached process-wide).
	Function of Boolean is loadDefault(){
		local Int is cached: Font:cachedState:get(index: 0);
		if { cached > 0 } then {
			if { handle > 0 && ownsHandle } then {
				engClose(fh: handle);
			}
			handle: cached;
			ownsHandle: false;
			bindCachedGpos(fontHandle: cached);
			return true;
		}
		local String is resolved: '';
		if { Process:osName() == 'linux' } then {
			resolved: FontConfig:defaultSansPath();
		} else {
			local Int is pathBuf: Mem:alloc(bytes: 512);
			local Int is pathLen: base:sysinternal:Font:pal_font_default_path(out_buf: pathBuf, out_cap: 512);
			if { pathLen > 0 } then {
				resolved: Mem:strFromBytes(srcAddr: pathBuf, len: pathLen);
			}
			Mem:free(ptr: pathBuf);
		}
		if { resolved != '' && load(path: resolved) } then {
			Font:cachedState:set(index: 0, item: handle);
			ownsHandle: false;
			return true;
		}
		local Array of String is fallbacksList: Array([
			'/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf',
			'/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',
			'/usr/share/fonts/TTF/DejaVuSans.ttf',
			'/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf',
			'/usr/share/fonts/liberation-sans/LiberationSans-Regular.ttf'
		]);
		local Int is i: 0;
		while { i < fallbacksList:length() } {
			local String is p: fallbacksList:get(index: i);
			if { fileExists(path: p) && load(path: p) } then {
				Font:cachedState:set(index: 0, item: handle);
				ownsHandle: false;
				return true;
			}
			i: i + 1;
		}
		return false;
	}

	## Loads a styled variant (bold/italic) of the default sans-serif font, cached process-wide.
	Function of Boolean is loadStyled(Boolean is bold: false, Boolean is italic: false){
		if { !bold && !italic } then { return loadDefault(); }
		local Int is slot: if({ bold && italic }, { 4 }, { if({ bold }, { 2 }, { 3 }) });
		local Int is cached: Font:cachedState:get(index: slot);
		if { cached > 0 } then {
			if { handle > 0 && ownsHandle } then {
				engClose(fh: handle);
			}
			handle: cached;
			ownsHandle: false;
			bindCachedGpos(fontHandle: cached);
			return true;
		}
		local Int is bFlag: if({ bold }, { 1 }, { 0 });
		local Int is iFlag: if({ italic }, { 1 }, { 0 });
		local Int is pathBuf: Mem:alloc(bytes: 512);
		local Int is pathLen: base:sysinternal:Font:pal_font_find_path(mono: 0, bold: bFlag, italic: iFlag, out_buf: pathBuf, out_cap: 512);
		local String is resolved: '';
		if { pathLen > 0 } then {
			resolved: Mem:strFromBytes(srcAddr: pathBuf, len: pathLen);
		}
		Mem:free(ptr: pathBuf);
		if { resolved != '' && load(path: resolved) } then {
			Font:cachedState:set(index: slot, item: handle);
			ownsHandle: false;
			return true;
		}
		local Array of String is candidates: if({ bold && italic }, {
			Array([
				'/usr/share/fonts/truetype/noto/NotoSans-BoldItalic.ttf',
				'/usr/share/fonts/truetype/dejavu/DejaVuSans-BoldOblique.ttf',
				'/usr/share/fonts/truetype/liberation/LiberationSans-BoldItalic.ttf'
			])
		}, {
			if({ bold }, {
				Array([
					'/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf',
					'/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',
					'/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf'
				])
			}, {
				Array([
					'/usr/share/fonts/truetype/noto/NotoSans-Italic.ttf',
					'/usr/share/fonts/truetype/dejavu/DejaVuSans-Oblique.ttf',
					'/usr/share/fonts/truetype/liberation/LiberationSans-Italic.ttf'
				])
			})
		});
		local Int is i: 0;
		while { i < candidates:length() } {
			local String is p: candidates:get(index: i);
			if { fileExists(path: p) && load(path: p) } then {
				Font:cachedState:set(index: slot, item: handle);
				ownsHandle: false;
				return true;
			}
			i: i + 1;
		}
		return false;
	}

	## Loads a monospace font variant (regular/bold/italic/bold-italic), cached process-wide.
	Function of Boolean is loadMonoStyled(Boolean is bold: false, Boolean is italic: false){
		local Int is slot: if({ bold && italic }, { 8 }, { if({ bold }, { 6 }, { if({ italic }, { 7 }, { 5 }) }) });
		local Int is cached: Font:cachedState:get(index: slot);
		if { cached > 0 } then {
			if { handle > 0 && ownsHandle } then {
				engClose(fh: handle);
			}
			handle: cached;
			ownsHandle: false;
			bindCachedGpos(fontHandle: cached);
			return true;
		}
		local Int is bFlag: if({ bold }, { 1 }, { 0 });
		local Int is iFlag: if({ italic }, { 1 }, { 0 });
		local Int is pathBuf: Mem:alloc(bytes: 512);
		local Int is pathLen: base:sysinternal:Font:pal_font_find_path(mono: 1, bold: bFlag, italic: iFlag, out_buf: pathBuf, out_cap: 512);
		local String is resolved: '';
		if { pathLen > 0 } then {
			resolved: Mem:strFromBytes(srcAddr: pathBuf, len: pathLen);
		}
		Mem:free(ptr: pathBuf);
		if { resolved != '' && load(path: resolved) } then {
			Font:cachedState:set(index: slot, item: handle);
			ownsHandle: false;
			return true;
		}
		local Array of String is candidates: if({ bold && italic }, {
			Array([
				'/usr/share/fonts/truetype/dejavu/DejaVuSansMono-BoldOblique.ttf',
				'/usr/share/fonts/truetype/liberation/LiberationMono-BoldItalic.ttf',
				'/usr/share/fonts/truetype/noto/NotoSansMono-Bold.ttf'
			])
		}, {
			if({ bold }, {
				Array([
					'/usr/share/fonts/truetype/noto/NotoSansMono-Bold.ttf',
					'/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf',
					'/usr/share/fonts/truetype/liberation/LiberationMono-Bold.ttf'
				])
			}, {
				if({ italic }, {
					Array([
						'/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Oblique.ttf',
						'/usr/share/fonts/truetype/liberation/LiberationMono-Italic.ttf',
						'/usr/share/fonts/truetype/noto/NotoSansMono-Regular.ttf'
					])
				}, {
					Array([
						'/usr/share/fonts/truetype/noto/NotoSansMono-Regular.ttf',
						'/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf',
						'/usr/share/fonts/truetype/liberation/LiberationMono-Regular.ttf'
					])
				})
			})
		});
		local Int is i: 0;
		while { i < candidates:length() } {
			local String is p: candidates:get(index: i);
			if { fileExists(path: p) && load(path: p) } then {
				Font:cachedState:set(index: slot, item: handle);
				ownsHandle: false;
				return true;
			}
			i: i + 1;
		}
		return false;
	}

	## Decodes one UTF-8 codepoint starting at byte [idx] of [text] and advances [outNext] via return.
	local Function of Int is utf8CodeAt(String is text, Int is idx, Int is len){
		local Int is c0: text:byteAt(index: idx) & 255;
		if { c0 < 128 } then { return c0; }
		if { (c0 & 224) == 192 && idx + 1 < len } then {
			local Int is c1: text:byteAt(index: idx + 1) & 255;
			return ((c0 & 31) << 6) | (c1 & 63);
		}
		if { (c0 & 240) == 224 && idx + 2 < len } then {
			local Int is c1: text:byteAt(index: idx + 1) & 255;
			local Int is c2: text:byteAt(index: idx + 2) & 255;
			return ((c0 & 15) << 12) | ((c1 & 63) << 6) | (c2 & 63);
		}
		if { (c0 & 248) == 240 && idx + 3 < len } then {
			local Int is c1: text:byteAt(index: idx + 1) & 255;
			local Int is c2: text:byteAt(index: idx + 2) & 255;
			local Int is c3: text:byteAt(index: idx + 3) & 255;
			return ((c0 & 7) << 18) | ((c1 & 63) << 12) | ((c2 & 63) << 6) | (c3 & 63);
		}
		return c0;
	}

	local Function of Int is utf8Step(String is text, Int is idx, Int is len){
		local Int is c0: text:byteAt(index: idx) & 255;
		if { c0 < 128 } then { return 1; }
		if { (c0 & 224) == 192 && idx + 1 < len } then { return 2; }
		if { (c0 & 240) == 224 && idx + 2 < len } then { return 3; }
		if { (c0 & 248) == 240 && idx + 3 < len } then { return 4; }
		return 1;
	}

	## Returns `true` if this font contains a non-`.notdef` glyph for Unicode codepoint [cp].
	Function of Boolean is hasGlyph(Int is cp){
		if { handle <= 0 } then { return false; }
		return engHasGlyph(fh: handle, cp: cp);
	}

	## Registers an additional fallback [font] used when a codepoint is missing from this font.
	Function is addFallback(Font is font){
		font:isFallbackFont: true;
		fallbacks:add(item: font);
	}

	local Function of Int is loadFallbackPathLocked(String is p){
		local Int is j: 0;
		while { j < Font:cachedFallbackPaths:length() } {
			if { Font:cachedFallbackPaths:get(index: j) == p } then { return -1; }
			j: j + 1;
		}
		Font:cachedFallbackPaths:add(item: p);
		if { !fileExists(path: p) } then { return -1; }
		local String is bytes: fileReadResult(path: p):unwrapOr(default: '');
		if { bytes:length() <= 0 } then { return -1; }
		local Int is fh: engInitMemory(dataPtr: :cstrAddr(s: bytes), dataLen: bytes:length());
		if { fh > 0 } then {
			Font:cachedFallbackHandles:add(item: fh);
			local OpenTypeGpos is fbGpos: ();
			if { fbGpos:parse(fontBytes: bytes) } then {
				registerGpos(fontHandle: fh, gpos: fbGpos);
			}
			return fh;
		}
		return -1;
	}

	local Function is ensureFallbacksLocked(){
		if { Font:cachedState:get(index: 1) != 0 } then {
			fallbacksLoaded: true;
			return;
		}
		Font:cachedState:set(index: 1, item: 1);
		fallbacksLoaded: true;
		local Array of String is paths: Array([
			'/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',
			'/usr/share/fonts/TTF/DejaVuSans.ttf',
			'/usr/share/fonts/truetype/noto/NotoSansSymbols-Regular.ttf',
			'/usr/share/fonts/truetype/noto/NotoSansSymbols2-Regular.ttf',
			'/usr/share/fonts/truetype/noto/NotoSansMath-Regular.ttf',
			'/usr/share/fonts/truetype/freefont/FreeSans.ttf'
		]);
		local Int is i: 0;
		while { i < paths:length() } {
			loadFallbackPathLocked(p: paths:get(index: i));
			i: i + 1;
		}
	}

	local Function of Boolean is isVariationSelector(Int is cp){
		return cp == 65039 || cp == 65038;
	}

	local Function of Boolean is isEmojiCandidate(Int is cp, Boolean is hasVs16){
		if { hasVs16 } then { return true; }
		return cp >= 126976 && cp <= 129791;
	}

	local Function of Int is ensureEmojiHandleLocked(){
		local Int is eh: Font:cachedEmojiHandle:get(index: 0);
		if { eh != -1 } then { return eh; }
		local Int is found: 0;
		local String is emojiPath: '';
		if { Process:osName() == 'linux' } then {
			emojiPath: FontConfig:findFallbackPath(cp: 128220);
		} else {
			local Int is pathBuf: Mem:alloc(bytes: 512);
			if { pathBuf != 0 } then {
				local Int is pathLen: base:sysinternal:Font:pal_font_find_path(mono: -1, bold: 128220, italic: 0, out_buf: pathBuf, out_cap: 512);
				if { pathLen > 0 } then { emojiPath: Mem:strFromBytes(srcAddr: pathBuf, len: pathLen); }
				Mem:free(ptr: pathBuf);
			}
		}
		if { emojiPath != '' } then {
			local Int is newFh: loadFallbackPathLocked(p: emojiPath);
			if { newFh > 0 } then { found: newFh; }
		}
		if { found <= 0 } then {
			local Int is i: 0;
			while { i < Font:cachedFallbackHandles:length() } {
				local Int is fh: Font:cachedFallbackHandles:get(index: i);
				if { engHasGlyph(fh: fh, cp: 128220) } then {
					found: fh;
					i: Font:cachedFallbackHandles:length();
				}
				i: i + 1;
			}
		}
		Font:cachedEmojiHandle:set(index: 0, item: found);
		return found;
	}

	local Function of Int is resolveEmojiHandleFor(Int is cp){
		Font:fallbackLock:lock();
		push(action: local Function(){ Font:fallbackLock:unlock(); });
		local Int is eh: ensureEmojiHandleLocked();
		if { eh > 0 && engHasGlyph(fh: eh, cp: cp) } then {
			return eh;
		}
		return 0;
	}

	local Function of Int is resolveHandleForWithHint(Int is cp, Boolean is preferEmoji){
		if { cp < 128 } then { return handle; }
		if { preferEmoji && !isFallbackFont } then {
			local Int is eh: resolveEmojiHandleFor(cp: cp);
			if { eh > 0 } then { return eh; }
		}
		if { hasGlyph(cp: cp) } then { return handle; }
		local Int is i: 0;
		while { i < fallbacks:length() } {
			local Font is fb: fallbacks:get(index: i);
			if { fb:hasGlyph(cp: cp) } then {
				return fb:handle;
			}
			i: i + 1;
		}
		if { isFallbackFont } then { return handle; }
		Font:fallbackLock:lock();
		ensureFallbacksLocked();
		i: 0;
		while { i < Font:cachedFallbackHandles:length() } {
			local Int is fh: Font:cachedFallbackHandles:get(index: i);
			if { engHasGlyph(fh: fh, cp: cp) } then {
				Font:fallbackLock:unlock();
				return fh;
			}
			i: i + 1;
		}
		local Boolean is alreadyMissing: false;
		i: 0;
		while { i < Font:missingFallbackCps:length() } {
			if { Font:missingFallbackCps:get(index: i) == cp } then {
				alreadyMissing: true;
				i: Font:missingFallbackCps:length();
			}
			i: i + 1;
		}
		if { !alreadyMissing } then {
			local String is fbPath: '';
			if { Process:osName() == 'linux' } then {
				fbPath: FontConfig:findFallbackPath(cp: cp);
			} else {
				local Int is pathBuf: Mem:alloc(bytes: 512);
				if { pathBuf != 0 } then {
					local Int is pathLen: base:sysinternal:Font:pal_font_find_path(mono: -1, bold: cp, italic: 0, out_buf: pathBuf, out_cap: 512);
					if { pathLen > 0 } then { fbPath: Mem:strFromBytes(srcAddr: pathBuf, len: pathLen); }
					Mem:free(ptr: pathBuf);
				}
			}
			if { fbPath != '' } then {
				local Int is newFh: loadFallbackPathLocked(p: fbPath);
				if { newFh > 0 && engHasGlyph(fh: newFh, cp: cp) } then {
					Font:fallbackLock:unlock();
					return newFh;
				}
			}
			Font:missingFallbackCps:add(item: cp);
		}
		Font:fallbackLock:unlock();
		return handle;
	}

	local Function of Int is resolveHandleFor(Int is cp){
		return resolveHandleForWithHint(cp: cp, preferEmoji: isEmojiCandidate(cp: cp, hasVs16: false));
	}

	local Function of Float is spaceAdvance(Int is pixelHeight, Float is baseScale, Float is tracking, Int is bufPtr: 0){
		local Int is p: bufPtr;
		if { p == 0 } then {
			ensureMetricsBuf();
			p: metricsAddr;
		}
		engHmetrics(fh: handle, cp: 32, outPtr: p);
		local Int is adv: Mem:loadS32(ptr: p, byteOffset: 0);
		return base:sysinternal:Math:math_to_float(v: adv) * baseScale + tracking;
	}

	## Pre-populates the lock-free GPOS kerning cache for any non-ASCII character pairs in [text].
	Function is prewarmGposForText(String is text){
		if { hasGposTable && text != '' } then {
			gposTable:prewarmText(text: text);
		}
	}

	## Measures cumulative pixel X advances at each byte offset [0..len] of UTF-8 [text] in a single O(N) pass.
	Function is measurePrefixAdvances(String is text, Int is pixelHeight: 16, Int is outAdvI32Ptr: 0, Int is scratchPtr: 0, Float is spacing: -1.0){
		if { outAdvI32Ptr == 0 } then { return; }
		Mem:storeI32(ptr: outAdvI32Ptr, byteOffset: 0, val: 0);
		cacheLock:lock();
		if { handle > 0 && pixelHeight > 0 && text != '' } then {
			local Int is bufPtr: scratchPtr;
			if { bufPtr == 0 } then {
				ensureMetricsBuf();
				bufPtr: metricsAddr;
			}
			local Float is baseScale: engScale(fh: handle, pixelHeight: pixelHeight);
			local Float is sp: if({ spacing >= 0.0 }, { spacing }, { letterSpacing });
			local Float is tracking: base:sysinternal:Math:math_to_float(v: pixelHeight) * sp;
			local Float is tabAdv: -1.0;
			local Float is xpos: 0.0;
			local Int is len: text:length();
			local Int is idx: 0;
			local Int is prevCp: 0;
			local Int is prevH: 0;
			while { idx < len } {
				local Int is cp: utf8CodeAt(text: text, idx: idx, len: len);
				local Int is step: utf8Step(text: text, idx: idx, len: len);
				if { cp == 9 } then {
					if { tabAdv < 0.0 } then {
						tabAdv: spaceAdvance(pixelHeight: pixelHeight, baseScale: baseScale, tracking: tracking, bufPtr: bufPtr) * 4.0;
					}
					xpos: xpos + tabAdv;
					prevCp: 0;
					prevH: 0;
				} else {
					if { cp >= 32 && !isVariationSelector(cp: cp) } then {
						local Int is nextOff: idx + step;
						local Boolean is hasVs16: (nextOff < len) && (utf8CodeAt(text: text, idx: nextOff, len: len) == 65039);
						local Int is gh: resolveHandleForWithHint(cp: cp, preferEmoji: isEmojiCandidate(cp: cp, hasVs16: hasVs16));
						local Float is gScale: if({ gh == handle }, { baseScale }, { engScale(fh: gh, pixelHeight: pixelHeight) });
						if { prevCp != 0 && prevH == gh } then {
							local Int is kern: kernAdvanceFor(fontHandle: gh, cp1: prevCp, cp2: cp);
							xpos: xpos + base:sysinternal:Math:math_to_float(v: kern) * gScale;
						}
						engHmetrics(fh: gh, cp: cp, outPtr: bufPtr);
						local Int is adv: Mem:loadS32(ptr: bufPtr, byteOffset: 0);
						xpos: xpos + base:sysinternal:Math:math_to_float(v: adv) * gScale + tracking;
						prevCp: cp;
						prevH: gh;
					}
				}
				local Int is px: roundToInt(v: xpos);
				local Int is nextIdx: idx + step;
				local Int is bi: idx + 1;
				while { bi <= nextIdx && bi <= len } {
					Mem:storeI32(ptr: outAdvI32Ptr, byteOffset: bi * 4, val: px);
					bi: bi + 1;
				}
				idx: nextIdx;
			}
		}
		cacheLock:unlock();
	}

	## Measures the horizontal pixel advance of UTF-8 [text] at [pixelHeight] using an explicit 8-byte [scratchPtr].
	Function of Int is measureWidthWithScratch(String is text, Int is pixelHeight: 16, Int is scratchPtr: 0, Float is spacing: -1.0){
		local Int is res: 0;
		cacheLock:lock();
		if { handle > 0 && pixelHeight > 0 && text != '' } then {
			local Int is bufPtr: scratchPtr;
			if { bufPtr == 0 } then {
				ensureMetricsBuf();
				bufPtr: metricsAddr;
			}
			local Float is baseScale: engScale(fh: handle, pixelHeight: pixelHeight);
			local Float is sp: if({ spacing >= 0.0 }, { spacing }, { letterSpacing });
			local Float is tracking: base:sysinternal:Math:math_to_float(v: pixelHeight) * sp;
			local Float is tabAdv: -1.0;
			local Float is xpos: 0.0;
			local Int is len: text:length();
			local Int is idx: 0;
			local Int is prevCp: 0;
			local Int is prevH: 0;
			while { idx < len } {
				local Int is cp: utf8CodeAt(text: text, idx: idx, len: len);
				idx: idx + utf8Step(text: text, idx: idx, len: len);
				if { cp == 9 } then {
					if { tabAdv < 0.0 } then {
						tabAdv: spaceAdvance(pixelHeight: pixelHeight, baseScale: baseScale, tracking: tracking, bufPtr: bufPtr) * 4.0;
					}
					xpos: xpos + tabAdv;
					prevCp: 0;
					prevH: 0;
				} else {
					if { cp >= 32 && !isVariationSelector(cp: cp) } then {
						local Boolean is hasVs16: (idx < len) && (utf8CodeAt(text: text, idx: idx, len: len) == 65039);
						local Int is gh: resolveHandleForWithHint(cp: cp, preferEmoji: isEmojiCandidate(cp: cp, hasVs16: hasVs16));
						local Float is gScale: if({ gh == handle }, { baseScale }, { engScale(fh: gh, pixelHeight: pixelHeight) });
						if { prevCp != 0 && prevH == gh } then {
							local Int is kern: kernAdvanceFor(fontHandle: gh, cp1: prevCp, cp2: cp);
							xpos: xpos + base:sysinternal:Math:math_to_float(v: kern) * gScale;
						}
						engHmetrics(fh: gh, cp: cp, outPtr: bufPtr);
						local Int is adv: Mem:loadS32(ptr: bufPtr, byteOffset: 0);
						xpos: xpos + base:sysinternal:Math:math_to_float(v: adv) * gScale + tracking;
						prevCp: cp;
						prevH: gh;
					}
				}
			}
			res: roundToInt(v: xpos);
		}
		cacheLock:unlock();
		return res;
	}

	## Measures the horizontal pixel advance of UTF-8 [text] at [pixelHeight].
	Function of Int is measureWidth(String is text, Int is pixelHeight: 16, Float is spacing: -1.0){
		return measureWidthWithScratch(text: text, pixelHeight: pixelHeight, scratchPtr: 0, spacing: spacing);
	}

	## Measures the scaled vertical line height (`round((ascent - descent) * scale)`) for [pixelHeight].
	Function of Int is measureHeight(Int is pixelHeight: 16){
		if { handle <= 0 || pixelHeight <= 0 } then { return pixelHeight; }
		cacheLock:lock();
		local Int is res: pixelHeight;
		if { handle > 0 } then {
			ensureMetricsBuf();
			local Float is scale: engScale(fh: handle, pixelHeight: pixelHeight);
			engVmetrics(fh: handle, outPtr: metricsAddr);
			local Int is ascent: Mem:loadS32(ptr: metricsAddr, byteOffset: 0);
			local Int is descent: Mem:loadS32(ptr: metricsAddr, byteOffset: 4);
			local Int is h: roundToInt(v: ((ascent - descent) as Float) * scale);
			if { h > 0 } then { res: h; }
		}
		cacheLock:unlock();
		return res;
	}

	## Releases the underlying font handle (if owned), custom fallback fonts, glyph cache, and scratch buffers.
	Function is close(){
		cacheLock:lock();
		clearGlyphCache();
		local Array of Font is oldFallbacks: fallbacks;
		fallbacks: Array();
		fallbacksLoaded: false;
		if { handle > 0 } then {
			if { ownsHandle } then {
				engClose(fh: handle);
			}
			handle: -1;
			ownsHandle: true;
		}
		if { metricsAddr != 0 } then {
			Mem:free(ptr: metricsAddr);
			metricsAddr: 0;
		}
		if { scratchAddr != 0 } then {
			Mem:free(ptr: scratchAddr);
			scratchAddr: 0;
			scratchCap: 0;
		}
		cacheLock:unlock();
		local Int is i: 0;
		while { i < oldFallbacks:length() } {
			oldFallbacks:get(index: i):close();
			i: i + 1;
		}
	}

	## Destroys native/backing storage owned by this instance.
	Function is destroy(){
		close();
	}

	local Function is blitGlyph(
		Int is pixelsAddr,
		Int is bufW,
		Int is minX,
		Int is maxX,
		Int is minY,
		Int is maxY,
		Int is dstX0,
		Int is dstY0,
		Int is gw,
		Int is gh,
		Int is buf,
		Int is isColor,
		Boolean is tintColorEmoji,
		Int is fgA,
		Int is fgR,
		Int is fgG,
		Int is fgB,
		Int is boostNum
	){
		local Int is gy: 0;
		while { gy < gh } {
			local Int is py: dstY0 + gy;
			if { py >= minY && py < maxY } then {
				local Int is rowBase: py * bufW;
				local Int is gRowBase: gy * gw;
				local Int is gx: 0;
				while { gx < gw } {
					local Int is px: dstX0 + gx;
					if { px >= minX && px < maxX } then {
						if { isColor != 0 } then {
							blitColorPixel(
								pixelsAddr: pixelsAddr,
								pOff: (rowBase + px) * 4,
								src: Mem:loadI32(ptr: buf, byteOffset: (gRowBase + gx) * 4),
								tintColorEmoji: tintColorEmoji,
								fgA: fgA,
								fgR: fgR,
								fgG: fgG,
								fgB: fgB
							);
						} else {
							blitAlphaPixel(
								pixelsAddr: pixelsAddr,
								pOff: (rowBase + px) * 4,
								rawCov: Mem:loadByte(ptr: buf, byteOffset: gRowBase + gx) & 255,
								boostNum: boostNum,
								fgA: fgA,
								fgR: fgR,
								fgG: fgG,
								fgB: fgB
							);
						}
					}
					gx: gx + 1;
				}
			}
			gy: gy + 1;
		}
	}

	local Function is blitColorPixel(Int is pixelsAddr, Int is pOff, Int is src, Boolean is tintColorEmoji, Int is fgA, Int is fgR, Int is fgG, Int is fgB){
		local Int is srcA: (src >> 24) & 255;
		if { srcA <= 0 } then { return; }
		local Int is effA: (srcA * fgA) / 255;
		local Int is invA: 255 - effA;
		local Int is bg: Mem:loadI32(ptr: pixelsAddr, byteOffset: pOff);
		local Int is bgA: (bg >> 24) & 255;
		local Int is bgR: (bg >> 16) & 255;
		local Int is bgG: (bg >> 8) & 255;
		local Int is bgB: bg & 255;
		local Int is outA: effA + (bgA * invA) / 255;
		local Int is srcR: (src >> 16) & 255;
		local Int is srcG: (src >> 8) & 255;
		local Int is srcB: src & 255;
		local Int is r: 0;
		local Int is g: 0;
		local Int is b: 0;
		if { tintColorEmoji } then {
			local Int is premulLum: (77 * srcR + 150 * srcG + 29 * srcB) / 255;
			local Int is lum: (premulLum * 255) / srcA;
			if { lum > 255 } then { lum: 255; }
			local Int is invLum: 255 - lum;
			local Int is tintEffA: (effA * invLum) / 255;
			local Int is tintInvA: 255 - tintEffA;
			outA: tintEffA + (bgA * tintInvA) / 255;
			r: (fgR * tintEffA + bgR * tintInvA) / 255;
			g: (fgG * tintEffA + bgG * tintInvA) / 255;
			b: (fgB * tintEffA + bgB * tintInvA) / 255;
		} else {
			r: (srcR * fgA) / 255 + (bgR * invA) / 255;
			g: (srcG * fgA) / 255 + (bgG * invA) / 255;
			b: (srcB * fgA) / 255 + (bgB * invA) / 255;
		}
		if { outA > 255 } then { outA: 255; }
		if { r > 255 } then { r: 255; }
		if { g > 255 } then { g: 255; }
		if { b > 255 } then { b: 255; }
		Mem:storeI32(ptr: pixelsAddr, byteOffset: pOff, val: (outA << 24) | (r << 16) | (g << 8) | b);
	}

	local Function is blitAlphaPixel(Int is pixelsAddr, Int is pOff, Int is rawCov, Int is boostNum, Int is fgA, Int is fgR, Int is fgG, Int is fgB){
		local Int is cov: rawCov;
		if { cov <= 0 } then { return; }
		if { boostNum > 0 } then {
			cov: cov + ((cov * (255 - cov) * boostNum) >> 16);
			if { cov > 255 } then { cov: 255; }
		}
		local Int is a: (cov * fgA) / 255;
		local Int is invA: 255 - a;
		local Int is bg: Mem:loadI32(ptr: pixelsAddr, byteOffset: pOff);
		local Int is bgA: (bg >> 24) & 255;
		local Int is bgR: (bg >> 16) & 255;
		local Int is bgG: (bg >> 8) & 255;
		local Int is bgB: bg & 255;
		local Int is outA: a + (bgA * invA) / 255;
		local Int is r: (fgR * a + bgR * invA) / 255;
		local Int is g: (fgG * a + bgG * invA) / 255;
		local Int is b: (fgB * a + bgB * invA) / 255;
		Mem:storeI32(ptr: pixelsAddr, byteOffset: pOff, val: (outA << 24) | (r << 16) | (g << 8) | b);
	}

	local Function of Float is drawCodePointStep(
		Int is cp, Boolean is hasVs16, Int is pixelsAddr, Int is bufW, Int is minX, Int is maxX, Int is minY, Int is maxY,
		Int is pixelHeight, Float is scale, Float is tracking, Float is xpos, Int is baseline,
		Int is fgA, Int is fgR, Int is fgG, Int is fgB, Int is boostNum, Boolean is tintColorEmoji,
		Int is prevCp, Int is prevH, Array of Int is outPrev
	){
		local Int is gHandle: resolveHandleForWithHint(cp: cp, preferEmoji: isEmojiCandidate(cp: cp, hasVs16: hasVs16));
		local Float is gScale: if({ gHandle == handle }, { scale }, { engScale(fh: gHandle, pixelHeight: pixelHeight) });
		local Float is nextX: xpos;
		if { prevCp != 0 && prevH == gHandle } then {
			nextX: nextX + base:sysinternal:Math:math_to_float(v: kernAdvanceFor(fontHandle: gHandle, cp1: prevCp, cp2: cp)) * gScale;
		}
		local Int is basePx: floorToInt(v: nextX);
		local Int is phase: floorToInt(v: (nextX - (basePx as Float)) * 4.0);
		if { phase < 0 } then { phase: 0; }
		if { phase > 3 } then { phase: 3; }

		local Int is eOff: lookupOrRasterizeGlyph(fh: gHandle, cp: cp, pixelHeight: pixelHeight, phase: phase);
		local Int is adv: 0;
		if { eOff >= 0 } then {
			local Int is x0: Mem:loadI64(ptr: glyphCachePtr, byteOffset: eOff + 8);
			local Int is y0: Mem:loadI64(ptr: glyphCachePtr, byteOffset: eOff + 16);
			local Int is gw: Mem:loadI64(ptr: glyphCachePtr, byteOffset: eOff + 24);
			local Int is gh: Mem:loadI64(ptr: glyphCachePtr, byteOffset: eOff + 32);
			local Int is buf: Mem:loadI64(ptr: glyphCachePtr, byteOffset: eOff + 40);
			adv: Mem:loadI64(ptr: glyphCachePtr, byteOffset: eOff + 48);
			local Int is isColor: Mem:loadI64(ptr: glyphCachePtr, byteOffset: eOff + 56);
			if { gw > 0 && gh > 0 && buf != 0 } then {
				blitGlyph(
					pixelsAddr: pixelsAddr, bufW: bufW, minX: minX, maxX: maxX, minY: minY, maxY: maxY,
					dstX0: basePx + x0, dstY0: baseline + y0, gw: gw, gh: gh, buf: buf, isColor: isColor,
					tintColorEmoji: tintColorEmoji, fgA: fgA, fgR: fgR, fgG: fgG, fgB: fgB, boostNum: boostNum
				);
			}
		}
		outPrev:set(index: 0, item: cp);
		outPrev:set(index: 1, item: gHandle);
		return nextX + base:sysinternal:Math:math_to_float(v: adv) * gScale + tracking;
	}

	## Alpha-blends UTF-8 [text] at ([x], [y]) into an ARGB8888 buffer at [pixelsAddr].
	Function of Boolean is drawText(
		Int is pixelsAddr,
		Int is bufW,
		Int is bufH,
		Int is x,
		Int is y,
		String is text,
		Int is pixelHeight: 16,
		Int is argbColor: -1,
		Float is spacing: -1.0,
		Float is weight: -1.0,
		Int is clipX: 0,
		Int is clipY: 0,
		Int is clipW: -1,
		Int is clipH: -1,
		Boolean is tintColorEmoji: false
	){
		cacheLock:lock();
		push(action: local Function(){ cacheLock:unlock(); });
		lastDrawAdvancePx: 0;
		if { handle <= 0 || pixelsAddr == 0 || bufW <= 0 || bufH <= 0 || pixelHeight <= 0 || text == '' } then {
			return false;
		}
		local Int is minX: if({ clipW >= 0 && clipX > 0 }, { clipX }, { 0 });
		local Int is maxX: if({ clipW >= 0 && clipX + clipW < bufW }, { clipX + clipW }, { bufW });
		local Int is minY: if({ clipH >= 0 && clipY > 0 }, { clipY }, { 0 });
		local Int is maxY: if({ clipH >= 0 && clipY + clipH < bufH }, { clipY + clipH }, { bufH });
		if { minX >= maxX || minY >= maxY } then {
			return true;
		}
		ensureMetricsBuf();
		local Float is scale: engScale(fh: handle, pixelHeight: pixelHeight);
		engVmetrics(fh: handle, outPtr: metricsAddr);
		local Int is ascent: Mem:loadS32(ptr: metricsAddr, byteOffset: 0);
		local Int is descent: Mem:loadS32(ptr: metricsAddr, byteOffset: 4);
		local Int is lineGap: Mem:loadS32(ptr: metricsAddr, byteOffset: 8);

		local Int is baseline: y + roundToInt(v: (ascent as Float) * scale);
		local Int is lineStep: roundToInt(v: ((ascent - descent + lineGap) as Float) * scale);
		local Float is sp: if({ spacing >= 0.0 }, { spacing }, { letterSpacing });
		local Float is wb: if({ weight >= 0.0 }, { weight }, { weightBoost });
		local Float is tracking: base:sysinternal:Math:math_to_float(v: pixelHeight) * sp;
		local Float is tabAdv: -1.0;
		local Float is xpos: base:sysinternal:Math:math_to_float(v: x);

		local Int is fgA: (argbColor >> 24) & 255;
		if { fgA == 0 } then { fgA: 255; }
		local Int is fgR: (argbColor >> 16) & 255;
		local Int is fgG: (argbColor >> 8) & 255;
		local Int is fgB: argbColor & 255;
		local Int is boostNum: roundToInt(v: wb * 256.0);
		if { boostNum < 0 } then { boostNum: 0; }

		local Int is len: text:length();
		local Int is idx: 0;
		local Int is prevCp: 0;
		local Int is prevH: 0;
		while { idx < len } {
			local Int is cp: utf8CodeAt(text: text, idx: idx, len: len);
			idx: idx + utf8Step(text: text, idx: idx, len: len);
			if { cp == 10 } then {
				xpos: base:sysinternal:Math:math_to_float(v: x);
				baseline: baseline + lineStep;
				prevCp: 0;
				prevH: 0;
			} else {
				if { cp == 9 } then {
					if { tabAdv < 0.0 } then {
						tabAdv: spaceAdvance(pixelHeight: pixelHeight, baseScale: scale, tracking: tracking) * 4.0;
					}
					xpos: xpos + tabAdv;
					prevCp: 0;
					prevH: 0;
				} else {
					if { cp >= 32 && !isVariationSelector(cp: cp) } then {
						local Boolean is hasVs16: (idx < len) && (utf8CodeAt(text: text, idx: idx, len: len) == 65039);
						local Array of Int is prevOut: Array([prevCp, prevH]);
						xpos: drawCodePointStep(
							cp: cp, hasVs16: hasVs16, pixelsAddr: pixelsAddr, bufW: bufW, minX: minX, maxX: maxX, minY: minY, maxY: maxY,
							pixelHeight: pixelHeight, scale: scale, tracking: tracking, xpos: xpos, baseline: baseline,
							fgA: fgA, fgR: fgR, fgG: fgG, fgB: fgB, boostNum: boostNum, tintColorEmoji: tintColorEmoji,
							prevCp: prevCp, prevH: prevH, outPrev: prevOut
						);
						prevCp: prevOut:get(index: 0);
						prevH: prevOut:get(index: 1);
					}
				}
			}
		}
		lastDrawAdvancePx: roundToInt(v: xpos - (x as Float));
		return true;
	}

	## True when a font is loaded and ready for measurement and rendering.
	Function of Boolean is isLoaded(){
		return handle > 0;
	}

	## Returns the last font loading/rasterization error message.
	Function of String is lastError(){
		return OsError:lastMessage(default: '');
	}
}
