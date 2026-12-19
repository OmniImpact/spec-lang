#! Package base:sys:font
#! Pure-Spec Linux FreeType (`libfreetype.so.6`) wrapper via `DynLib` for
#! bitmap-strike color emoji fonts (`CBDT`/`CBLC`, e.g. Noto Color Emoji).

Class is FreeTypeEmoji{
	replace [String] is namespace: ['base', 'sys', 'font'];

	merge [[String]] is using: [
		['base', 'sys', [CStructBuf, as Defer(), as DynLib(), as Mem(), SpinLock]],
		['base', 'math', as Math()]
	];

	held SpinLock is ftLock: ();
	# ftFns slots: 0=so, 1=ftLib, 2=attempted, 3=Init, 4=NewMemoryFace,
	# 5=DoneFace, 6=GetCharIndex, 7=SelectSize, 8=SetPixelSizes, 9=LoadChar
	held [Int] is ftFns: [0, 0, 0, 0, 0, 0, 0, 0, 0, 0];

	Int is dataPtr: 0;
	Int is facePtr: 0;
	Int is strikeH: 128;

	local held Function of Boolean is ensureLocked(){
		if { FreeTypeEmoji:ftFns:get(index: 1, default: 0) != 0 } then { return true; }
		if { FreeTypeEmoji:ftFns:get(index: 2, default: 0) != 0 } then { return false; }
		FreeTypeEmoji:ftFns:set(index: 2, item: 1);
		local Int is so: DynLib:open(path: 'libfreetype.so.6');
		if { so == 0 } then { return false; }
		local [String] is names: [
			'FT_Init_FreeType', 'FT_New_Memory_Face', 'FT_Done_Face',
			'FT_Get_Char_Index', 'FT_Select_Size', 'FT_Set_Pixel_Sizes', 'FT_Load_Char'
		];
		local Boolean is ok: true;
		times names:length() { (Int is i)
			local Int is p: DynLib:sym(handle: so, name: names:get(index: i, default: ''));
			FreeTypeEmoji:ftFns:set(index: i + 3, item: p);
			if { p == 0 } then { ok: false; }
		}
		if { !ok } then { DynLib:close(handle: so); return false; }
		local CStructBuf is outLib: (bytes: 8);
		local Int is rc: DynLib:callI32_1(fnPtr: FreeTypeEmoji:ftFns:get(index: 3, default: 0), a0: outLib:addr());
		local Int is lib: outLib:getI64(offset: 0);
		outLib:free();
		if { rc != 0 || lib == 0 } then { DynLib:close(handle: so); return false; }
		FreeTypeEmoji:ftFns:set(index: 0, item: so);
		FreeTypeEmoji:ftFns:set(index: 1, item: lib);
		return true;
	}

	## Releases the FreeType face and owned memory buffer.
	Function is destroy(){
		if { facePtr != 0 } then {
			FreeTypeEmoji:ftLock:lock();
			Defer:push(action: { FreeTypeEmoji:ftLock:unlock(); });
			local Int is fnDone: FreeTypeEmoji:ftFns:get(index: 5, default: 0);
			if { fnDone != 0 } then { DynLib:callI32_1(fnPtr: fnDone, a0: facePtr); }
			facePtr: 0;
		}
		if { dataPtr != 0 } then {
			Mem:free(ptr: dataPtr);
			dataPtr: 0;
		}
	}

	## Loads a font from raw bytes at [srcPtr] ([len] bytes) into FreeType.
	Function of Boolean is loadMemory(Int is srcPtr, Int is len){
		destroy();
		if { srcPtr == 0 || len <= 0 } then { return false; }
		FreeTypeEmoji:ftLock:lock();
		Defer:push(action: { FreeTypeEmoji:ftLock:unlock(); });
		if { !FreeTypeEmoji:ensureLocked() } then { return false; }
		dataPtr: Mem:alloc(bytes: len);
		if { dataPtr == 0 } then { return false; }
		Mem:copy(dst: dataPtr, src: srcPtr, bytes: len);
		local CStructBuf is outFace: (bytes: 8);
		if { outFace:addr() == 0 } then {
			Mem:free(ptr: dataPtr);
			dataPtr: 0;
			return false;
		}
		local Int is rc: DynLib:callI32_5(
			fnPtr: FreeTypeEmoji:ftFns:get(index: 4, default: 0),
			a0: FreeTypeEmoji:ftFns:get(index: 1, default: 0),
			a1: dataPtr, a2: len, a3: 0, a4: outFace:addr()
		);
		facePtr: outFace:getI64(offset: 0);
		outFace:free();
		if { rc != 0 || facePtr == 0 } then {
			Mem:free(ptr: dataPtr);
			dataPtr: 0;
			facePtr: 0;
			return false;
		}
		# FaceRec offsets: num_fixed_sizes=56 (i32), available_sizes=64 (ptr), BitmapSize sizeof=32, height=0 (i16)
		local Int is nFixed: Mem:loadS32(ptr: facePtr, byteOffset: 56);
		local Int is avail: Mem:loadI64(ptr: facePtr, byteOffset: 64);
		if { nFixed > 0 && avail != 0 } then {
			local Int is bestIdx: 0;
			local Int is bestH: 0;
			times nFixed { (Int is i)
				local Int is lo: Mem:loadByte(ptr: avail, byteOffset: i * 32) & 255;
				local Int is hi: Mem:loadByte(ptr: avail, byteOffset: i * 32 + 1) & 255;
				local Int is h: lo | (hi << 8);
				if { h > bestH } then { bestH: h; bestIdx: i; }
			}
			DynLib:callI32_2(fnPtr: FreeTypeEmoji:ftFns:get(index: 7, default: 0), a0: facePtr, a1: bestIdx);
			strikeH: if({ bestH > 0 }, { bestH }, { 128 });
		} else {
			DynLib:callI32_3(fnPtr: FreeTypeEmoji:ftFns:get(index: 8, default: 0), a0: facePtr, a1: 0, a2: 128);
			strikeH: 128;
		}
		return true;
	}

	## Returns `true` if this FreeType face contains a glyph for [cp].
	Function of Boolean is hasGlyph(Int is cp){
		if { facePtr == 0 || cp < 0 } then { return false; }
		FreeTypeEmoji:ftLock:lock();
		Defer:push(action: { FreeTypeEmoji:ftLock:unlock(); });
		return DynLib:callI32_2(fnPtr: FreeTypeEmoji:ftFns:get(index: 6, default: 0), a0: facePtr, a1: cp) != 0;
	}

	## Returns `[advance, lsb]` scaled to 1000-em units.
	Function of [Int] is hmetrics(Int is cp){
		if { facePtr == 0 } then { return [0, 0]; }
		FreeTypeEmoji:ftLock:lock();
		Defer:push(action: { FreeTypeEmoji:ftLock:unlock(); });
		local Int is adv: 0;
		local Int is flags: 4 | (1 << 20);
		if { DynLib:callI32_3(fnPtr: FreeTypeEmoji:ftFns:get(index: 9, default: 0), a0: facePtr, a1: cp, a2: flags) == 0 } then {
			local Int is slot: Mem:loadI64(ptr: facePtr, byteOffset: 152);
			if { slot != 0 } then {
				local Int is sh: if({ strikeH > 0 }, { strikeH }, { 128 });
				local Int is advPx: Mem:loadI64(ptr: slot, byteOffset: 128) >> 6;
				local Int is bmpH: Mem:loadU32(ptr: slot, byteOffset: 152);
				local Int is bmpW: Mem:loadU32(ptr: slot, byteOffset: 156);
				if { bmpH > 0 && bmpW > 0 } then {
					local Int is scaledW: (bmpW * 1000 + bmpH / 2) / bmpH;
					local Int is adv1000: (advPx * 1000 + sh / 2) / sh;
					adv: if({ adv1000 > scaledW }, { adv1000 }, { scaledW }) + 60;
				} else if { advPx > 0 } then {
					adv: (advPx * 1000 + sh / 2) / sh;
				}
			}
		}
		return [adv, 0];
	}

	## Returns `[x0, y0, x1, y1, kind]` (`kind=2` for BGRA color emoji, `1` for alpha8).
	Function of [Int] is glyphBox(Int is cp, Int is pixelHeight){
		if { facePtr == 0 || pixelHeight <= 0 } then { return [0, 0, 0, 0, 0]; }
		FreeTypeEmoji:ftLock:lock();
		Defer:push(action: { FreeTypeEmoji:ftLock:unlock(); });
		local Int is flags: 4 | (1 << 20);
		if { DynLib:callI32_3(fnPtr: FreeTypeEmoji:ftFns:get(index: 9, default: 0), a0: facePtr, a1: cp, a2: flags) != 0 } then {
			return [0, 0, 0, 0, 1];
		}
		local Int is slot: Mem:loadI64(ptr: facePtr, byteOffset: 152);
		if { slot == 0 } then { return [0, 0, 0, 0, 1]; }
		local Int is bmpH: Mem:loadU32(ptr: slot, byteOffset: 152);
		local Int is bmpW: Mem:loadU32(ptr: slot, byteOffset: 156);
		if { bmpW <= 0 || bmpH <= 0 } then { return [0, 0, 0, 0, 1]; }
		local Int is gh: if({ pixelHeight > 0 }, { pixelHeight }, { 1 });
		local Int is gw: Math:floor(value: ((bmpW as Float) * (gh as Float)) / (bmpH as Float) + 0.5) as Int;
		if { gw < 1 } then { gw: 1; }
		local Int is y0: 0 - (Math:floor(value: (gh as Float) * 0.82 + 0.5) as Int);
		local Int is mode: Mem:loadByte(ptr: slot, byteOffset: 152 + 26) & 255;
		return [0, y0, gw, y0 + gh, if({ mode == 7 }, { 2 }, { 1 })];
	}

	## Downsamples FreeType BGRA/Gray glyph bitmap into [dstPtr] ([dw] x [dh]).
	Function of Int is rasterize(Int is cp, Int is dstPtr, Int is dw, Int is dh){
		if { facePtr == 0 || dstPtr == 0 || dw <= 0 || dh <= 0 } then { return 0; }
		FreeTypeEmoji:ftLock:lock();
		Defer:push(action: { FreeTypeEmoji:ftLock:unlock(); });
		local Int is flags: 4 | (1 << 20);
		if { DynLib:callI32_3(fnPtr: FreeTypeEmoji:ftFns:get(index: 9, default: 0), a0: facePtr, a1: cp, a2: flags) != 0 } then {
			return 0;
		}
		local Int is slot: Mem:loadI64(ptr: facePtr, byteOffset: 152);
		if { slot == 0 } then { return 0; }
		local Int is sh: Mem:loadU32(ptr: slot, byteOffset: 152);
		local Int is sw: Mem:loadU32(ptr: slot, byteOffset: 156);
		local Int is pitch: Mem:loadS32(ptr: slot, byteOffset: 160);
		local Int is buf: Mem:loadI64(ptr: slot, byteOffset: 168);
		local Int is mode: Mem:loadByte(ptr: slot, byteOffset: 178) & 255;
		if { sw <= 0 || sh <= 0 || buf == 0 } then { return 0; }
		if { mode == 7 } then {
			downsampleBgra(buf: buf, pitch: pitch, sw: sw, sh: sh, dstPtr: dstPtr, dw: dw, dh: dh);
			return 2;
		}
		downsampleGray(buf: buf, pitch: pitch, sw: sw, sh: sh, dstPtr: dstPtr, dw: dw, dh: dh);
		return 1;
	}

	local Function is downsampleBgra(Int is buf, Int is pitch, Int is sw, Int is sh, Int is dstPtr, Int is dw, Int is dh){
		times dh { (Int is dy)
			local Int is sy0: (dy * sh) / dh;
			local Int is sy1: ((dy + 1) * sh) / dh;
			if { sy1 <= sy0 } then { sy1: sy0 + 1; }
			if { sy1 > sh } then { sy1: sh; }
			times dw { (Int is dx)
				local Int is sx0: (dx * sw) / dw;
				local Int is sx1: ((dx + 1) * sw) / dw;
				if { sx1 <= sx0 } then { sx1: sx0 + 1; }
				if { sx1 > sw } then { sx1: sw; }
				local Int is sumB: 0;
				local Int is sumG: 0;
				local Int is sumR: 0;
				local Int is sumA: 0;
				local Int is cnt: 0;
				local Int is sy: sy0;
				while { sy < sy1 } {
					local Int is rowOff: sy * pitch;
					local Int is sx: sx0;
					while { sx < sx1 } {
						local Int is off: rowOff + sx * 4;
						sumB: sumB + (Mem:loadByte(ptr: buf, byteOffset: off) & 255);
						sumG: sumG + (Mem:loadByte(ptr: buf, byteOffset: off + 1) & 255);
						sumR: sumR + (Mem:loadByte(ptr: buf, byteOffset: off + 2) & 255);
						sumA: sumA + (Mem:loadByte(ptr: buf, byteOffset: off + 3) & 255);
						cnt++;
						sx++;
					}
					sy++;
				}
				local Int is px: 0;
				if { cnt > 0 } then {
					local Int is oa: (sumA + cnt / 2) / cnt;
					local Int is orVal: (sumR + cnt / 2) / cnt;
					local Int is og: (sumG + cnt / 2) / cnt;
					local Int is ob: (sumB + cnt / 2) / cnt;
					px: (oa << 24) | (orVal << 16) | (og << 8) | ob;
				}
				Mem:storeI32(ptr: dstPtr, byteOffset: (dy * dw + dx) * 4, val: px);
			}
		}
	}

	local Function is downsampleGray(Int is buf, Int is pitch, Int is sw, Int is sh, Int is dstPtr, Int is dw, Int is dh){
		times dh { (Int is dy)
			local Int is sy: (dy * sh) / dh;
			local Int is rowOff: sy * pitch;
			times dw { (Int is dx)
				local Int is sx: (dx * sw) / dw;
				Mem:storeByte(ptr: dstPtr, byteOffset: dy * dw + dx, val: Mem:loadByte(ptr: buf, byteOffset: rowOff + sx) & 255);
			}
		}
	}
}
