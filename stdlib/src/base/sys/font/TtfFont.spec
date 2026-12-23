#! Package base:sys:font
#! Pure-Spec TrueType/OpenType SFNT parser (`head`, `hhea`, `maxp`, `hmtx`, `loca`, `glyf`, `cmap`, `kern`, `COLR`/`CPAL`).

Class is TtfFont{
	replace [String] is namespace: ['base', 'sys', 'font'];

	merge [[String]] is using: [
		['base', 'sys', as Mem()],
		['base', 'sys', 'font', [GlyphRasterizer, SbixPng]],
		['base', 'math', as Math()]
	];

	Int is dataPtr: 0;
	Int is dataLen: 0;
	Boolean is valid: false;

	# Table offsets
	Int is headOff: -1;
	Int is hheaOff: -1;
	Int is maxpOff: -1;
	Int is hmtxOff: -1;
	Int is locaOff: -1;
	Int is glyfOff: -1;
	Int is cmapOff: -1;
	Int is kernOff: -1;
	Int is colrOff: -1;
	Int is cpalOff: -1;
	Int is sbixOff: -1;
	Int is sbixLen: 0;

	# Parsed header metrics
	Int is unitsPerEm: 1000;
	Int is indexToLocFormat: 0;
	Int is ascent: 0;
	Int is descent: 0;
	Int is lineGap: 0;
	Int is numHMetrics: 0;
	Int is numGlyphs: 0;
	Int is cmapFmt4Off: -1;
	Int is cmapFmt12Off: -1;
	Boolean is hasColr: false;

	# Reusable rasterizer instance (zero per-glyph buffer reallocations)
	GlyphRasterizer is rast: ();

	local Function of Int is u8(Int is off){
		if { off < 0 || off >= dataLen } then { return 0; }
		return Mem:loadByte(ptr: dataPtr, byteOffset: off) & 255;
	}

	local Function of Int is u16(Int is off){
		return (u8(off: off) << 8) | u8(off: off + 1);
	}

	local Function of Int is i16(Int is off){
		local Int is v: u16(off: off);
		return if({ v >= 32768 }, { v - 65536 }, { v });
	}

	local Function of Int is u32(Int is off){
		return (u8(off: off) << 24) | (u8(off: off + 1) << 16) | (u8(off: off + 2) << 8) | u8(off: off + 3);
	}

	local Function of Boolean is matchTag(Int is off, Int is a, Int is b, Int is c, Int is d){
		return u8(off: off) == a && u8(off: off + 1) == b && u8(off: off + 2) == c && u8(off: off + 3) == d;
	}

	## Releases owned copy of font bytes and rasterizer buffers.
	Function is destroy(){
		rast:destroy();
		if { dataPtr != 0 } then {
			Mem:free(ptr: dataPtr);
			dataPtr: 0;
			dataLen: 0;
		}
		headOff: -1;
		hheaOff: -1;
		maxpOff: -1;
		hmtxOff: -1;
		locaOff: -1;
		glyfOff: -1;
		cmapOff: -1;
		kernOff: -1;
		colrOff: -1;
		cpalOff: -1;
		sbixOff: -1;
		sbixLen: 0;
		cmapFmt4Off: -1;
		cmapFmt12Off: -1;
		unitsPerEm: 1000;
		indexToLocFormat: 0;
		ascent: 0;
		descent: 0;
		lineGap: 0;
		numHMetrics: 0;
		numGlyphs: 0;
		hasColr: false;
		valid: false;
	}

	## Initializes the font from raw SFNT bytes at [srcPtr] ([len] bytes). Copies the buffer.
	Function of Boolean is loadMemory(Int is srcPtr, Int is len){
		destroy();
		if { srcPtr == 0 || len < 12 } then { return false; }
		dataPtr: Mem:alloc(bytes: len);
		if { dataPtr == 0 } then { return false; }
		Mem:copy(dst: dataPtr, src: srcPtr, bytes: len);
		dataLen: len;

		# Handle TrueType Collection ('ttcf') by jumping to font 0 offset
		local Int is fontStart: 0;
		if { matchTag(off: 0, a: 116, b: 116, c: 99, d: 102) && len >= 16 } then {
			fontStart: u32(off: 12);
		}
		if { fontStart < 0 || fontStart + 12 > dataLen } then { destroy(); return false; }
		local Int is numTables: u16(off: fontStart + 4);
		if { fontStart + 12 + numTables * 16 > dataLen } then { destroy(); return false; }

		times numTables { (Int is i)
			local Int is rec: fontStart + 12 + i * 16;
			local Int is tOff: u32(off: rec + 8);
			local Int is tLen: u32(off: rec + 12);
			match [
				{ matchTag(off: rec, a: 104, b: 101, c: 97, d: 100) }:  { headOff: tOff; },
				{ matchTag(off: rec, a: 104, b: 104, c: 101, d: 97) }:  { hheaOff: tOff; },
				{ matchTag(off: rec, a: 109, b: 97, c: 120, d: 112) }:  { maxpOff: tOff; },
				{ matchTag(off: rec, a: 104, b: 109, c: 116, d: 120) }: { hmtxOff: tOff; },
				{ matchTag(off: rec, a: 108, b: 111, c: 99, d: 97) }:   { locaOff: tOff; },
				{ matchTag(off: rec, a: 103, b: 108, c: 121, d: 102) }: { glyfOff: tOff; },
				{ matchTag(off: rec, a: 99, b: 109, c: 97, d: 112) }:   { cmapOff: tOff; },
				{ matchTag(off: rec, a: 107, b: 101, c: 114, d: 110) }: { kernOff: tOff; },
				{ matchTag(off: rec, a: 67, b: 79, c: 76, d: 82) }:     { colrOff: tOff; },
				{ matchTag(off: rec, a: 67, b: 80, c: 65, d: 76) }:     { cpalOff: tOff; },
				{ matchTag(off: rec, a: 115, b: 98, c: 105, d: 120) }:  { sbixOff: tOff; sbixLen: tLen; },
				else: {}
			]
		}
		local Boolean is hasGlyf: locaOff >= 0 && glyfOff >= 0;
		if { headOff < 0 || hheaOff < 0 || maxpOff < 0 || hmtxOff < 0 || cmapOff < 0 || (!hasGlyf && sbixOff < 0) } then {
			destroy();
			return false;
		}
		if { headOff + 54 > dataLen || hheaOff + 36 > dataLen || maxpOff + 6 > dataLen || cmapOff + 4 > dataLen } then {
			destroy();
			return false;
		}
		unitsPerEm: u16(off: headOff + 18);
		if { unitsPerEm <= 0 } then { unitsPerEm: 1000; }
		indexToLocFormat: i16(off: headOff + 50);
		ascent: i16(off: hheaOff + 4);
		descent: i16(off: hheaOff + 6);
		lineGap: i16(off: hheaOff + 8);
		numHMetrics: u16(off: hheaOff + 34);
		numGlyphs: u16(off: maxpOff + 4);
		parseCmapSubtables();
		local Int is colrVer: if({ colrOff >= 0 }, { u16(off: colrOff) }, { -1 });
		hasColr: colrOff >= 0 && cpalOff >= 0 && (colrVer == 0 || colrVer == 1) && u16(off: colrOff + 2) > 0;
		valid: cmapFmt4Off >= 0 || cmapFmt12Off >= 0;
		if { !valid } then { destroy(); }
		return valid;
	}

	local Function is parseCmapSubtables(){
		local Int is numSub: u16(off: cmapOff + 2);
		times numSub { (Int is i)
			local Int is rec: cmapOff + 4 + i * 8;
			local Int is plat: u16(off: rec);
			local Int is enc: u16(off: rec + 2);
			local Int is subOff: cmapOff + u32(off: rec + 4);
			if { subOff > 0 && subOff + 4 <= dataLen } then {
				local Int is fmt: u16(off: subOff);
				if { fmt == 12 && (plat == 0 || (plat == 3 && enc == 10)) } then {
					cmapFmt12Off: subOff;
				} else if { fmt == 4 && (plat == 0 || (plat == 3 && enc == 1)) } then {
					if { cmapFmt4Off < 0 } then { cmapFmt4Off: subOff; }
				}
			}
		}
	}

	## Returns `scale = pixelHeight / unitsPerEm`.
	Function of Float is scaleForPixelHeight(Int is pixelHeight){
		if { !valid || pixelHeight <= 0 || unitsPerEm <= 0 } then { return 0.0; }
		return (pixelHeight as Float) / (unitsPerEm as Float);
	}

	## Looks up the glyph index for Unicode codepoint [cp], or `0` if missing.
	Function of Int is findGlyphIndex(Int is cp){
		if { !valid || cp < 0 } then { return 0; }
		if { cmapFmt12Off >= 0 } then {
			local Int is nGroups: u32(off: cmapFmt12Off + 12);
			local Int is lo: 0;
			local Int is hi: nGroups - 1;
			while { lo <= hi } {
				local Int is mid: (lo + hi) >> 1;
				local Int is gOff: cmapFmt12Off + 16 + mid * 12;
				local Int is startC: u32(off: gOff);
				local Int is endC: u32(off: gOff + 4);
				if { cp < startC } then {
					hi: mid - 1;
				} else if { cp > endC } then {
					lo: mid + 1;
				} else {
					return u32(off: gOff + 8) + (cp - startC);
				}
			}
			return 0;
		}
		if { cmapFmt4Off >= 0 && cp <= 65535 } then {
			local Int is segCount2: u16(off: cmapFmt4Off + 6);
			local Int is segCount: segCount2 >> 1;
			local Int is endBase: cmapFmt4Off + 14;
			local Int is startBase: endBase + segCount2 + 2;
			local Int is deltaBase: startBase + segCount2;
			local Int is rangeBase: deltaBase + segCount2;
			local Int is lo: 0;
			local Int is hi: segCount - 1;
			while { lo <= hi } {
				local Int is mid: (lo + hi) >> 1;
				local Int is endC: u16(off: endBase + mid * 2);
				if { cp > endC } then {
					lo: mid + 1;
				} else {
					local Int is startC: u16(off: startBase + mid * 2);
					if { cp < startC } then {
						hi: mid - 1;
					} else {
						local Int is rangeOff: u16(off: rangeBase + mid * 2);
						if { rangeOff == 0 } then {
							return (cp + i16(off: deltaBase + mid * 2)) & 65535;
						}
						local Int is gidAddr: rangeBase + mid * 2 + rangeOff + (cp - startC) * 2;
						local Int is gid: u16(off: gidAddr);
						if { gid == 0 } then { return 0; }
						return (gid + i16(off: deltaBase + mid * 2)) & 65535;
					}
				}
			}
		}
		return 0;
	}

	## Returns `[advanceWidth, leftSideBearing]` for codepoint [cp].
	Function of [Int] is hmetrics(Int is cp){
		if { !valid || numHMetrics <= 0 } then { return [0, 0]; }
		local Int is gid: findGlyphIndex(cp: cp);
		if { gid < numHMetrics } then {
			local Int is off: hmtxOff + gid * 4;
			return [u16(off: off), i16(off: off + 2)];
		}
		local Int is adv: u16(off: hmtxOff + (numHMetrics - 1) * 4);
		local Int is lsb: i16(off: hmtxOff + numHMetrics * 4 + (gid - numHMetrics) * 2);
		return [adv, lsb];
	}

	## Returns legacy `kern` Format 0 kerning advance between [cp1] and [cp2].
	Function of Int is kernAdvance(Int is cp1, Int is cp2){
		if { !valid || kernOff < 0 } then { return 0; }
		local Int is g1: findGlyphIndex(cp: cp1);
		local Int is g2: findGlyphIndex(cp: cp2);
		local Int is needle: (g1 << 16) | g2;
		local Int is nTables: u16(off: kernOff + 2);
		local Int is subOff: kernOff + 4;
		local Int is ti: 0;
		while { ti < nTables && subOff + 6 <= dataLen } {
			local Int is subLen: u16(off: subOff + 2);
			local Int is cov: u16(off: subOff + 4);
			if { (cov & 65280) == 0 && (cov & 1) != 0 } then {
				local Int is nPairs: u16(off: subOff + 6);
				local Int is lo: 0;
				local Int is hi: nPairs - 1;
				while { lo <= hi } {
					local Int is mid: (lo + hi) >> 1;
					local Int is pOff: subOff + 14 + mid * 6;
					local Int is pair: u32(off: pOff);
					if { needle < pair } then { hi: mid - 1; }
					else if { needle > pair } then { lo: mid + 1; }
					else { return i16(off: pOff + 4); }
				}
			}
			subOff: subOff + subLen;
			ti++;
		}
		return 0;
	}

	## Returns the byte offset of [gid] inside `glyf`, or `-1` if empty/whitespace glyph.
	local Function of Int is glyphOffset(Int is gid){
		if { gid < 0 || gid >= numGlyphs } then { return -1; }
		local Int is o0: 0;
		local Int is o1: 0;
		if { indexToLocFormat == 0 } then {
			o0: u16(off: locaOff + gid * 2) * 2;
			o1: u16(off: locaOff + (gid + 1) * 2) * 2;
		} else {
			o0: u32(off: locaOff + gid * 4);
			o1: u32(off: locaOff + (gid + 1) * 4);
		}
		if { o0 == o1 || glyfOff + o0 + 10 > dataLen } then { return -1; }
		return glyfOff + o0;
	}

	## Returns `[x0, y0, x1, y1, isColor]` bitmap box for [cp] at [pixelHeight] with subpixel [shiftX].
	Function of [Int] is glyphBoxSubpixel(Int is cp, Int is pixelHeight, Float is shiftX){
		if { !valid || pixelHeight <= 0 } then { return [0, 0, 0, 0, 0]; }
		local Int is gid: findGlyphIndex(cp: cp);
		local Float is s: scaleForPixelHeight(pixelHeight: pixelHeight);
		if { hasColr && gid > 0 } then {
			local [Int] is colrInfo: findColrBase(gid: gid);
			if { colrInfo:length() == 2 } then {
				return colrUnionBox(firstLayer: colrInfo:get(index: 0, default: 0), numLayers: colrInfo:get(index: 1, default: 0), s: s, shiftX: shiftX);
			}
		}
		if { sbixOff >= 0 && gid > 0 } then {
			local [Int] is sbixBox: SbixPng:glyphBox(
				dataPtr: dataPtr, dataLen: dataLen, sbixOff: sbixOff, sbixLen: sbixLen,
				numGlyphs: numGlyphs, gid: gid, pixelHeight: pixelHeight, ascent: ascent, scale: s
			);
			if { sbixBox:length() == 5 } then { return sbixBox; }
		}
		if { locaOff < 0 || glyfOff < 0 } then { return [0, 0, 0, 0, 1]; }
		local Int is gOff: glyphOffset(gid: gid);
		if { gOff < 0 } then { return [0, 0, 0, 0, 1]; }
		local Int is xMin: i16(off: gOff + 2);
		local Int is yMin: i16(off: gOff + 4);
		local Int is xMax: i16(off: gOff + 6);
		local Int is yMax: i16(off: gOff + 8);
		local Int is ix0: Math:floor(value: (xMin as Float) * s + shiftX) as Int;
		local Int is iy0: Math:floor(value: ((0 - yMax) as Float) * s) as Int;
		local Int is ix1: Math:ceil(value: (xMax as Float) * s + shiftX) as Int;
		local Int is iy1: Math:ceil(value: ((0 - yMin) as Float) * s) as Int;
		return [ix0, iy0, ix1, iy1, 1];
	}

	## Rasterizes [cp] into [dstPtr] ([gw] x [gh] alpha8, or ARGB32 if COLR color glyph).
	## Returns `1` for alpha8, `2` for ARGB32 color glyph, `0` on failure.
	Function of Int is rasterizeGlyphSubpixel(Int is cp, Int is pixelHeight, Float is shiftX, Int is dstPtr, Int is gw, Int is gh){
		if { !valid || dstPtr == 0 || pixelHeight <= 0 || gw <= 0 || gh <= 0 } then { return 0; }
		local Int is gid: findGlyphIndex(cp: cp);
		local Float is s: scaleForPixelHeight(pixelHeight: pixelHeight);
		if { hasColr && gid > 0 } then {
			local [Int] is colrInfo: findColrBase(gid: gid);
			if { colrInfo:length() == 2 } then {
				return rasterizeColr(
					firstLayer: colrInfo:get(index: 0, default: 0),
					numLayers: colrInfo:get(index: 1, default: 0),
					s: s, shiftX: shiftX, dstPtr: dstPtr, gw: gw, gh: gh
				);
			}
		}
		if { sbixOff >= 0 && gid > 0 } then {
			local Int is sbixKind: SbixPng:rasterizeGlyph(
				dataPtr: dataPtr, dataLen: dataLen, sbixOff: sbixOff, sbixLen: sbixLen,
				numGlyphs: numGlyphs, gid: gid, pixelHeight: pixelHeight,
				dstPtr: dstPtr, gw: gw, gh: gh
			);
			if { sbixKind == 2 } then { return 2; }
		}
		if { locaOff < 0 || glyfOff < 0 } then { return 0; }
		local [Int] is box: glyphBoxSubpixel(cp: cp, pixelHeight: pixelHeight, shiftX: shiftX);
		local Float is offX: shiftX - (box:get(index: 0, default: 0) as Float);
		local Float is offY: 0.0 - (box:get(index: 1, default: 0) as Float);
		if { !rast:begin(w: gw, h: gh) } then { return 0; }
		emitGlyphOutline(gid: gid, a: s, b: 0.0, c: 0.0, d: s, tx: offX, ty: offY);
		rast:resolveAlpha8(dstPtr: dstPtr);
		return 1;
	}

	local Function is emitGlyphOutline(Int is gid, Float is a, Float is b, Float is c, Float is d, Float is tx, Float is ty){
		# Iterative stack of (gid, a, b, c, d, tx, ty) to avoid recursion on compound glyphs
		local [Int] is stackGid: [gid];
		local [Float] is stackA: [a];
		local [Float] is stackB: [b];
		local [Float] is stackC: [c];
		local [Float] is stackD: [d];
		local [Float] is stackTx: [tx];
		local [Float] is stackTy: [ty];
		local Int is guardCount: 0;
		while { stackGid:length() > 0 && guardCount < 64 } {
			guardCount++;
			local Int is last: stackGid:length() - 1;
			local Int is curGid: stackGid:get(index: last, default: 0);
			local Float is ca: stackA:get(index: last, default: 1.0);
			local Float is cb: stackB:get(index: last, default: 0.0);
			local Float is cc: stackC:get(index: last, default: 0.0);
			local Float is cd: stackD:get(index: last, default: 1.0);
			local Float is ctx: stackTx:get(index: last, default: 0.0);
			local Float is cty: stackTy:get(index: last, default: 0.0);
			stackGid:pop();
			stackA:pop();
			stackB:pop();
			stackC:pop();
			stackD:pop();
			stackTx:pop();
			stackTy:pop();

			local Int is gOff: glyphOffset(gid: curGid);
			if { gOff >= 0 } then {
				local Int is nContours: i16(off: gOff);
				if { nContours > 0 } then {
					emitSimpleGlyph(gOff: gOff, nContours: nContours, a: ca, b: cb, c: cc, d: cd, tx: ctx, ty: cty);
				} else if { nContours < 0 } then {
					pushCompoundComponents(
						posInit: gOff + 10, a: ca, b: cb, c: cc, d: cd, tx: ctx, ty: cty,
						stackGid: stackGid, stackA: stackA, stackB: stackB, stackC: stackC,
						stackD: stackD, stackTx: stackTx, stackTy: stackTy
					);
				}
			}
		}
	}

	local Function is pushCompoundComponents(
		Int is posInit, Float is a, Float is b, Float is c, Float is d, Float is tx, Float is ty,
		[Int] is stackGid, [Float] is stackA, [Float] is stackB, [Float] is stackC,
		[Float] is stackD, [Float] is stackTx, [Float] is stackTy
	){
		local Int is pos: posInit;
		local Boolean is more: true;
		while { more && pos + 4 <= dataLen } {
			local Int is flags: u16(off: pos);
			local Int is compGid: u16(off: pos + 2);
			pos: pos + 4;
			local Float is dx: 0.0;
			local Float is dy: 0.0;
			if { (flags & 1) != 0 } then {
				local Int is a1: i16(off: pos);
				local Int is a2: i16(off: pos + 2);
				pos: pos + 4;
				if { (flags & 2) != 0 } then { dx: a1 as Float; dy: a2 as Float; }
			} else {
				local Int is b1: u8(off: pos);
				local Int is b2: u8(off: pos + 1);
				pos: pos + 2;
				if { (flags & 2) != 0 } then {
					dx: if({ b1 >= 128 }, { (b1 - 256) as Float }, { b1 as Float });
					dy: if({ b2 >= 128 }, { (b2 - 256) as Float }, { b2 as Float });
				}
			}
			local Float is m0: 1.0;
			local Float is m1: 0.0;
			local Float is m2: 0.0;
			local Float is m3: 1.0;
			if { (flags & 8) != 0 } then {
				m0: (i16(off: pos) as Float) / 16384.0;
				m3: m0;
				pos: pos + 2;
			} else if { (flags & 64) != 0 } then {
				m0: (i16(off: pos) as Float) / 16384.0;
				m3: (i16(off: pos + 2) as Float) / 16384.0;
				pos: pos + 4;
			} else if { (flags & 128) != 0 } then {
				m0: (i16(off: pos) as Float) / 16384.0;
				m1: (i16(off: pos + 2) as Float) / 16384.0;
				m2: (i16(off: pos + 4) as Float) / 16384.0;
				m3: (i16(off: pos + 6) as Float) / 16384.0;
				pos: pos + 8;
			}
			# Compose affine transform: outer * inner
			stackGid:push(item: compGid);
			stackA:push(item: a * m0 + b * m2);
			stackB:push(item: a * m1 + b * m3);
			stackC:push(item: c * m0 + d * m2);
			stackD:push(item: c * m1 + d * m3);
			stackTx:push(item: a * dx + b * dy + tx);
			stackTy:push(item: 0.0 - (c * dx + d * dy) + ty);
			more: (flags & 32) != 0;
		}
	}

	local Function is emitSimpleGlyph(
		Int is gOff, Int is nContours,
		Float is a, Float is b, Float is c, Float is d, Float is tx, Float is ty
	){
		local Int is endPtsOff: gOff + 10;
		local Int is nPts: u16(off: endPtsOff + (nContours - 1) * 2) + 1;
		if { nPts <= 0 || nPts > 8192 } then { return; }
		local Int is insLen: u16(off: endPtsOff + nContours * 2);
		local Int is pos: endPtsOff + nContours * 2 + 2 + insLen;

		local [Int] is flags: [];
		while { flags:length() < nPts && pos < dataLen } {
			local Int is fl: u8(off: pos);
			pos++;
			flags:push(item: fl);
			if { (fl & 8) != 0 && pos < dataLen } then {
				local Int is rep: u8(off: pos);
				pos++;
				times rep { (Int is r)
					if { flags:length() < nPts } then { flags:push(item: fl); }
				}
			}
		}

		local [Float] is xs: [];
		local Int is curX: 0;
		times nPts { (Int is i)
			local Int is fl: flags:get(index: i, default: 0);
			if { (fl & 2) != 0 } then {
				local Int is dx: u8(off: pos);
				pos++;
				curX: curX + if({ (fl & 16) != 0 }, { dx }, { 0 - dx });
			} else if { (fl & 16) == 0 } then {
				curX: curX + i16(off: pos);
				pos: pos + 2;
			}
			xs:push(item: curX as Float);
		}

		local [Float] is ys: [];
		local Int is curY: 0;
		times nPts { (Int is i)
			local Int is fl: flags:get(index: i, default: 0);
			if { (fl & 4) != 0 } then {
				local Int is dy: u8(off: pos);
				pos++;
				curY: curY + if({ (fl & 32) != 0 }, { dy }, { 0 - dy });
			} else if { (fl & 32) == 0 } then {
				curY: curY + i16(off: pos);
				pos: pos + 2;
			}
			ys:push(item: curY as Float);
		}

		# Transform points to bitmap space (Y-down: yBmp = -(c*x + d*y) + ty)
		local [Float] is bx: [];
		local [Float] is by: [];
		times nPts { (Int is i)
			local Float is gx: xs:get(index: i, default: 0.0);
			local Float is gy: ys:get(index: i, default: 0.0);
			bx:push(item: a * gx + b * gy + tx);
			by:push(item: 0.0 - (c * gx + d * gy) + ty);
		}

		local Int is startPt: 0;
		times nContours { (Int is ci)
			local Int is endPt: u16(off: endPtsOff + ci * 2);
			if { endPt >= startPt && endPt < nPts } then {
				emitContour(flags: flags, bx: bx, by: by, startPt: startPt, endPt: endPt);
			}
			startPt: endPt + 1;
		}
	}

	local Function is emitContour([Int] is flags, [Float] is bx, [Float] is by, Int is startPt, Int is endPt){
		local Int is count: endPt - startPt + 1;
		if { count < 2 } then { return; }
		local Boolean is firstOn: (flags:get(index: startPt, default: 0) & 1) != 0;
		local Boolean is lastOn: (flags:get(index: endPt, default: 0) & 1) != 0;
		local Float is sx: bx:get(index: startPt, default: 0.0);
		local Float is sy: by:get(index: startPt, default: 0.0);
		local Int is idx: startPt + 1;
		if { !firstOn } then {
			if { lastOn } then {
				sx: bx:get(index: endPt, default: 0.0);
				sy: by:get(index: endPt, default: 0.0);
				idx: startPt;
			} else {
				sx: (bx:get(index: startPt, default: 0.0) + bx:get(index: endPt, default: 0.0)) * 0.5;
				sy: (by:get(index: startPt, default: 0.0) + by:get(index: endPt, default: 0.0)) * 0.5;
				idx: startPt;
			}
		}
		local Float is curX: sx;
		local Float is curY: sy;
		local Boolean is hasCtrl: false;
		local Float is ctrlX: 0.0;
		local Float is ctrlY: 0.0;
		local Int is limit: if({ !firstOn && lastOn }, { endPt }, { endPt + 1 });
		while { idx < limit } {
			local Boolean is on: (flags:get(index: idx, default: 0) & 1) != 0;
			local Float is px: bx:get(index: idx, default: 0.0);
			local Float is py: by:get(index: idx, default: 0.0);
			if { on } then {
				if { hasCtrl } then {
					rast:addQuad(x0: curX, y0: curY, cx: ctrlX, cy: ctrlY, x1: px, y1: py);
					hasCtrl: false;
				} else {
					rast:addEdge(x0: curX, y0: curY, x1: px, y1: py);
				}
				curX: px;
				curY: py;
			} else {
				if { hasCtrl } then {
					local Float is midX: (ctrlX + px) * 0.5;
					local Float is midY: (ctrlY + py) * 0.5;
					rast:addQuad(x0: curX, y0: curY, cx: ctrlX, cy: ctrlY, x1: midX, y1: midY);
					curX: midX;
					curY: midY;
				}
				ctrlX: px;
				ctrlY: py;
				hasCtrl: true;
			}
			idx++;
		}
		if { hasCtrl } then {
			rast:addQuad(x0: curX, y0: curY, cx: ctrlX, cy: ctrlY, x1: sx, y1: sy);
		} else {
			rast:addEdge(x0: curX, y0: curY, x1: sx, y1: sy);
		}
	}

	local Function of [Int] is findColrBase(Int is gid){
		local Int is numBase: u16(off: colrOff + 2);
		local Int is baseOff: colrOff + u32(off: colrOff + 4);
		local Int is lo: 0;
		local Int is hi: numBase - 1;
		while { lo <= hi } {
			local Int is mid: (lo + hi) >> 1;
			local Int is rec: baseOff + mid * 6;
			local Int is bg: u16(off: rec);
			if { bg == gid } then { return [u16(off: rec + 2), u16(off: rec + 4)]; }
			if { bg < gid } then { lo: mid + 1; } else { hi: mid - 1; }
		}
		return [];
	}

	local Function of [Int] is colrUnionBox(Int is firstLayer, Int is numLayers, Float is s, Float is shiftX){
		local Int is layerOff: colrOff + u32(off: colrOff + 8);
		local Boolean is any: false;
		local Int is ux0: 0;
		local Int is uy0: 0;
		local Int is ux1: 0;
		local Int is uy1: 0;
		times numLayers { (Int is i)
			local Int is lgid: u16(off: layerOff + (firstLayer + i) * 4);
			local Int is gOff: glyphOffset(gid: lgid);
			if { gOff >= 0 } then {
				local Int is x0: Math:floor(value: (i16(off: gOff + 2) as Float) * s + shiftX) as Int;
				local Int is y0: Math:floor(value: ((0 - i16(off: gOff + 8)) as Float) * s) as Int;
				local Int is x1: Math:ceil(value: (i16(off: gOff + 6) as Float) * s + shiftX) as Int;
				local Int is y1: Math:ceil(value: ((0 - i16(off: gOff + 4)) as Float) * s) as Int;
				if { !any } then {
					ux0: x0; uy0: y0; ux1: x1; uy1: y1; any: true;
				} else {
					if { x0 < ux0 } then { ux0: x0; }
					if { y0 < uy0 } then { uy0: y0; }
					if { x1 > ux1 } then { ux1: x1; }
					if { y1 > uy1 } then { uy1: y1; }
				}
			}
		}
		return if({ any }, { [ux0, uy0, ux1, uy1, 2] }, { [0, 0, 0, 0, 1] });
	}

	local Function of Int is rasterizeColr(Int is firstLayer, Int is numLayers, Float is s, Float is shiftX, Int is dstPtr, Int is gw, Int is gh){
		local [Int] is ubox: colrUnionBox(firstLayer: firstLayer, numLayers: numLayers, s: s, shiftX: shiftX);
		local Float is offX: shiftX - (ubox:get(index: 0, default: 0) as Float);
		local Float is offY: 0.0 - (ubox:get(index: 1, default: 0) as Float);
		Mem:set(dst: dstPtr, byteVal: 0, bytes: gw * gh * 4);
		local Int is tmpMask: Mem:alloc(bytes: gw * gh);
		if { tmpMask == 0 } then { return 0; }
		local Int is layerOff: colrOff + u32(off: colrOff + 8);
		local Int is colorRecOff: cpalOff + u32(off: cpalOff + 8);
		local Int is palStart: u16(off: cpalOff + 12);
		times numLayers { (Int is i)
			local Int is rec: layerOff + (firstLayer + i) * 4;
			local Int is lgid: u16(off: rec);
			local Int is palIdx: u16(off: rec + 2);
			if { rast:begin(w: gw, h: gh) } then {
				emitGlyphOutline(gid: lgid, a: s, b: 0.0, c: 0.0, d: s, tx: offX, ty: offY);
				rast:resolveAlpha8(dstPtr: tmpMask);
				local Int is cOff: colorRecOff + (palStart + palIdx) * 4;
				local Int is cb: if({ palIdx == 65535 }, { 255 }, { u8(off: cOff) });
				local Int is cg: if({ palIdx == 65535 }, { 255 }, { u8(off: cOff + 1) });
				local Int is cr: if({ palIdx == 65535 }, { 255 }, { u8(off: cOff + 2) });
				local Int is ca: if({ palIdx == 65535 }, { 255 }, { u8(off: cOff + 3) });
				blendColrLayer(dstPtr: dstPtr, maskPtr: tmpMask, nPx: gw * gh, cr: cr, cg: cg, cb: cb, ca: ca);
			}
		}
		Mem:free(ptr: tmpMask);
		return 2;
	}

	local Function is blendColrLayer(Int is dstPtr, Int is maskPtr, Int is nPx, Int is cr, Int is cg, Int is cb, Int is ca){
		times nPx { (Int is p)
			local Int is cov: Mem:loadByte(ptr: maskPtr, byteOffset: p) & 255;
			if { cov > 0 } then {
				local Int is sa: (cov * ca + 127) / 255;
				if { sa > 0 } then {
					local Int is dPx: Mem:loadU32(ptr: dstPtr, byteOffset: p * 4);
					local Int is da: (dPx >> 24) & 255;
					local Int is dr: (dPx >> 16) & 255;
					local Int is dg: (dPx >> 8) & 255;
					local Int is db: dPx & 255;
					local Int is inv: 255 - sa;
					local Int is oa: sa + (da * inv + 127) / 255;
					local Int is orVal: (cr * sa + dr * inv + 127) / 255;
					local Int is og: (cg * sa + dg * inv + 127) / 255;
					local Int is ob: (cb * sa + db * inv + 127) / 255;
					Mem:storeI32(ptr: dstPtr, byteOffset: p * 4, val: (oa << 24) | (orVal << 16) | (og << 8) | ob);
				}
			}
		}
	}
}
