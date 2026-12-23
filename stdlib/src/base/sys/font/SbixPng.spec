#! Package base:sys:font
#! Pure-Spec OpenType `sbix` bitmap-strike PNG decoder and resampler for color emoji fonts
#! (e.g. macOS `Apple Color Emoji.ttc`). Decodes PNG `IDAT` via `base:compress:Deflate`
#! into premultiplied ARGB32 (`kind = 2`) with zero C or OS-specific dependencies.

Class is SbixPng{
	replace [String] is namespace: ['base', 'sys', 'font'];

	merge [[String]] is using: [
		['base', 'compress', Deflate],
		['base', 'math', as Math()],
		['base', 'struct', Array],
		['base', 'sys', as Mem()]
	];

	local held Function of Int is u8(Int is ptr, Int is off){
		return Mem:loadByte(ptr: ptr, byteOffset: off) & 255;
	}

	local held Function of Int is u16(Int is ptr, Int is off){
		return (SbixPng:u8(ptr: ptr, off: off) << 8) | SbixPng:u8(ptr: ptr, off: off + 1);
	}

	local held Function of Int is u32(Int is ptr, Int is off){
		return (SbixPng:u8(ptr: ptr, off: off) << 24)
			| (SbixPng:u8(ptr: ptr, off: off + 1) << 16)
			| (SbixPng:u8(ptr: ptr, off: off + 2) << 8)
			| SbixPng:u8(ptr: ptr, off: off + 3);
	}

	local held Function of Boolean is hasPngSig(Int is ptr, Int is off, Int is len){
		if { len < 33 } then { return false; }
		return SbixPng:u8(ptr: ptr, off: off) == 137
			&& SbixPng:u8(ptr: ptr, off: off + 1) == 80
			&& SbixPng:u8(ptr: ptr, off: off + 2) == 78
			&& SbixPng:u8(ptr: ptr, off: off + 3) == 71
			&& SbixPng:u8(ptr: ptr, off: off + 4) == 13
			&& SbixPng:u8(ptr: ptr, off: off + 5) == 10
			&& SbixPng:u8(ptr: ptr, off: off + 6) == 26
			&& SbixPng:u8(ptr: ptr, off: off + 7) == 10;
	}

	## Finds the best `'png '` glyph strike for [gid] at [pixelHeight] inside `sbix`.
	## Returns `[pngOff, pngLen]` or empty list if no strike exists.
	held Function of [Int] is findGlyphPng(
		Int is dataPtr,
		Int is dataLen,
		Int is sbixOff,
		Int is sbixLen,
		Int is numGlyphs,
		Int is gid,
		Int is pixelHeight
	){
		if { dataPtr == 0 || sbixOff < 0 || sbixLen < 8 || gid <= 0 || gid >= numGlyphs } then { return []; }
		if { sbixOff + 8 > dataLen } then { return []; }
		local Int is numStrikes: SbixPng:u32(ptr: dataPtr, off: sbixOff + 4);
		if { numStrikes <= 0 || numStrikes > 64 } then { return []; }
		if { sbixOff + 8 + numStrikes * 4 > dataLen } then { return []; }

		local Int is bestOff: -1;
		local Int is bestLen: 0;
		local Int is bestPpem: 0;
		local Int is si: 0;
		while { si < numStrikes } {
			local Int is sRel: SbixPng:u32(ptr: dataPtr, off: sbixOff + 8 + si * 4);
			local Int is sOff: sbixOff + sRel;
			local Int is gTableEnd: sOff + 4 + (gid + 2) * 4;
			if { sRel >= 8 && gTableEnd <= dataLen } then {
				local Int is ppem: SbixPng:u16(ptr: dataPtr, off: sOff);
				local Int is g0: SbixPng:u32(ptr: dataPtr, off: sOff + 4 + gid * 4);
				local Int is g1: SbixPng:u32(ptr: dataPtr, off: sOff + 4 + (gid + 1) * 4);
				if { g1 - g0 > 8 && sOff + g1 <= dataLen } then {
					local Int is gtOff: sOff + g0 + 4;
					local Boolean is isPng: SbixPng:u8(ptr: dataPtr, off: gtOff) == 112
						&& SbixPng:u8(ptr: dataPtr, off: gtOff + 1) == 110
						&& SbixPng:u8(ptr: dataPtr, off: gtOff + 2) == 103
						&& SbixPng:u8(ptr: dataPtr, off: gtOff + 3) == 32;
					if { isPng } then {
						local Boolean is better: bestOff < 0
							|| (bestPpem < pixelHeight && ppem > bestPpem)
							|| (ppem >= pixelHeight && bestPpem >= pixelHeight && ppem < bestPpem);
						if { better } then {
							bestOff: sOff + g0 + 8;
							bestLen: g1 - g0 - 8;
							bestPpem: ppem;
						}
					}
				}
			}
			si++;
		}
		if { bestOff < 0 } then { return []; }
		return [bestOff, bestLen];
	}

	## Computes `[x0, y0, x1, y1, 2]` for an `sbix` glyph strike, or empty list if absent.
	held Function of [Int] is glyphBox(
		Int is dataPtr,
		Int is dataLen,
		Int is sbixOff,
		Int is sbixLen,
		Int is numGlyphs,
		Int is gid,
		Int is pixelHeight,
		Int is ascent,
		Float is scale
	){
		local [Int] is span: SbixPng:findGlyphPng(
			dataPtr: dataPtr, dataLen: dataLen, sbixOff: sbixOff, sbixLen: sbixLen,
			numGlyphs: numGlyphs, gid: gid, pixelHeight: pixelHeight
		);
		if { span:length() < 2 } then { return []; }
		local Int is pOff: span:get(index: 0, default: 0);
		local Int is pLen: span:get(index: 1, default: 0);
		if { !SbixPng:hasPngSig(ptr: dataPtr, off: pOff, len: pLen) } then { return []; }
		local Int is pngW: SbixPng:u32(ptr: dataPtr, off: pOff + 16);
		local Int is pngH: SbixPng:u32(ptr: dataPtr, off: pOff + 20);
		if { pngW <= 0 || pngH <= 0 } then { return []; }
		local Int is gh: pixelHeight;
		local Int is gw: (pngW * pixelHeight + pngH / 2) / pngH;
		if { gw < 1 } then { gw: 1; }
		local Int is ascPx: Math:round(value: (ascent as Float) * scale) as Int;
		if { ascPx <= 0 } then { ascPx: (pixelHeight * 85) / 100; }
		return [0, 0 - ascPx, gw, (0 - ascPx) + gh, 2];
	}

	local held Function of Int is paeth(Int is a, Int is b, Int is c){
		local Int is p: a + b - c;
		local Int is pa: if({ p >= a }, { p - a }, { a - p });
		local Int is pb: if({ p >= b }, { p - b }, { b - p });
		local Int is pc: if({ p >= c }, { p - c }, { c - p });
		if { pa <= pb && pa <= pc } then { return a; }
		if { pb <= pc } then { return b; }
		return c;
	}

	local held Function of Int is premulArgb(Int is r, Int is g, Int is b, Int is a){
		if { a <= 0 } then { return 0; }
		local Int is pr: (r * a + 127) / 255;
		local Int is pg: (g * a + 127) / 255;
		local Int is pb: (b * a + 127) / 255;
		return (a << 24) | (pr << 16) | (pg << 8) | pb;
	}

	local held Function of Array of Int is unfilterScanlines(Array of Int is raw, Int is w, Int is h, Int is bpp){
		local Int is stride: w * bpp;
		local Array of Int is out: Array();
		if { raw:length() < h * (stride + 1) } then { return out; }
		local Int is y: 0;
		while { y < h } {
			local Int is rowIn: y * (stride + 1);
			local Int is ftype: raw:get(index: rowIn, default: 0);
			local Int is rowOut: y * stride;
			local Int is x: 0;
			while { x < stride } {
				local Int is v: raw:get(index: rowIn + 1 + x, default: 0);
				local Int is a: if({ x >= bpp }, { out:get(index: rowOut + x - bpp, default: 0) }, { 0 });
				local Int is b: if({ y > 0 }, { out:get(index: rowOut - stride + x, default: 0) }, { 0 });
				local Int is c: if({ x >= bpp && y > 0 }, { out:get(index: rowOut - stride + x - bpp, default: 0) }, { 0 });
				local Int is recon: v;
				if { ftype == 1 } then { recon: (v + a) & 255; }
				if { ftype == 2 } then { recon: (v + b) & 255; }
				if { ftype == 3 } then { recon: (v + ((a + b) >> 1)) & 255; }
				if { ftype == 4 } then { recon: (v + SbixPng:paeth(a: a, b: b, c: c)) & 255; }
				out:add(item: recon);
				x++;
			}
			y++;
		}
		return out;
	}

	local held Function of Array of Int is packPremulPixels(
		Array of Int is pixels,
		Int is pngW,
		Int is pngH,
		Int is bpp,
		Int is colorType,
		Array of Int is plte,
		Array of Int is trns
	){
		local Array of Int is out: Array();
		out:add(item: pngW);
		out:add(item: pngH);
		local Int is total: pngW * pngH;
		local Int is idx: 0;
		while { idx < total } {
			local Int is o: idx * bpp;
			local Int is argb: 0;
			if { colorType == 6 } then {
				argb: SbixPng:premulArgb(
					r: pixels:get(index: o, default: 0),
					g: pixels:get(index: o + 1, default: 0),
					b: pixels:get(index: o + 2, default: 0),
					a: pixels:get(index: o + 3, default: 0)
				);
			}
			if { colorType == 2 } then {
				argb: SbixPng:premulArgb(
					r: pixels:get(index: o, default: 0),
					g: pixels:get(index: o + 1, default: 0),
					b: pixels:get(index: o + 2, default: 0),
					a: 255
				);
			}
			if { colorType == 4 } then {
				local Int is gv: pixels:get(index: o, default: 0);
				argb: SbixPng:premulArgb(r: gv, g: gv, b: gv, a: pixels:get(index: o + 1, default: 0));
			}
			if { colorType == 0 } then {
				local Int is gv: pixels:get(index: o, default: 0);
				argb: SbixPng:premulArgb(r: gv, g: gv, b: gv, a: 255);
			}
			if { colorType == 3 } then {
				local Int is palIdx: pixels:get(index: o, default: 0);
				local Int is pr: plte:get(index: palIdx * 3, default: 0);
				local Int is pg: plte:get(index: palIdx * 3 + 1, default: 0);
				local Int is pb: plte:get(index: palIdx * 3 + 2, default: 0);
				local Int is pa: trns:get(index: palIdx, default: 255);
				argb: SbixPng:premulArgb(r: pr, g: pg, b: pb, a: pa);
			}
			out:add(item: argb);
			idx++;
		}
		return out;
	}

	## Decodes an 8-bit non-interlaced PNG at `[pngOff .. pngOff + pngLen)` into `[w, h, argb0, ...]`.
	held Function of Array of Int is decodePngToPremulArgb(Int is dataPtr, Int is pngOff, Int is pngLen){
		local Array of Int is empty: Array();
		if { !SbixPng:hasPngSig(ptr: dataPtr, off: pngOff, len: pngLen) } then { return empty; }
		local Int is pngW: 0;
		local Int is pngH: 0;
		local Int is bitDepth: 0;
		local Int is colorType: -1;
		local Array of Int is zlibBytes: Array();
		local Array of Int is plte: Array();
		local Array of Int is trns: Array();

		local Int is pos: pngOff + 8;
		local Int is endPos: pngOff + pngLen;
		while { pos + 12 <= endPos } {
			local Int is cLen: SbixPng:u32(ptr: dataPtr, off: pos);
			local Int is t0: SbixPng:u8(ptr: dataPtr, off: pos + 4);
			local Int is t1: SbixPng:u8(ptr: dataPtr, off: pos + 5);
			local Int is t2: SbixPng:u8(ptr: dataPtr, off: pos + 6);
			local Int is t3: SbixPng:u8(ptr: dataPtr, off: pos + 7);
			local Int is dOff: pos + 8;
			if { cLen < 0 || dOff + cLen + 4 > endPos } then { pos: endPos; }
			else {
				if { t0 == 73 && t1 == 72 && t2 == 68 && t3 == 82 && cLen >= 13 } then {
					pngW: SbixPng:u32(ptr: dataPtr, off: dOff);
					pngH: SbixPng:u32(ptr: dataPtr, off: dOff + 4);
					bitDepth: SbixPng:u8(ptr: dataPtr, off: dOff + 8);
					colorType: SbixPng:u8(ptr: dataPtr, off: dOff + 9);
					if { SbixPng:u8(ptr: dataPtr, off: dOff + 12) != 0 } then { return empty; }
				}
				if { t0 == 73 && t1 == 68 && t2 == 65 && t3 == 84 } then {
					local Int is ci: 0;
					while { ci < cLen } {
						zlibBytes:add(item: SbixPng:u8(ptr: dataPtr, off: dOff + ci));
						ci++;
					}
				}
				if { t0 == 80 && t1 == 76 && t2 == 84 && t3 == 69 } then {
					local Int is pi: 0;
					while { pi < cLen } {
						plte:add(item: SbixPng:u8(ptr: dataPtr, off: dOff + pi));
						pi++;
					}
				}
				if { t0 == 116 && t1 == 82 && t2 == 78 && t3 == 83 } then {
					local Int is ti: 0;
					while { ti < cLen } {
						trns:add(item: SbixPng:u8(ptr: dataPtr, off: dOff + ti));
						ti++;
					}
				}
				if { t0 == 73 && t1 == 69 && t2 == 78 && t3 == 68 } then { pos: endPos; }
				else { pos: dOff + cLen + 4; }
			}
		}

		if { pngW <= 0 || pngH <= 0 || bitDepth != 8 || zlibBytes:length() < 6 } then { return empty; }
		local Int is bpp: 0;
		if { colorType == 6 } then { bpp: 4; }
		if { colorType == 2 } then { bpp: 3; }
		if { colorType == 4 } then { bpp: 2; }
		if { colorType == 0 || colorType == 3 } then { bpp: 1; }
		if { bpp == 0 } then { return empty; }

		local Int is flg: zlibBytes:get(index: 1, default: 0);
		local Int is zStart: if({ (flg & 32) != 0 }, { 6 }, { 2 });
		local Int is zEnd: zlibBytes:length() - 4;
		if { zStart >= zEnd } then { return empty; }
		local Array of Int is deflateIn: Array();
		local Int is zi: zStart;
		while { zi < zEnd } {
			deflateIn:add(item: zlibBytes:get(index: zi, default: 0));
			zi++;
		}
		local Array of Int is raw: Deflate():decompress(data: deflateIn);
		local Array of Int is pixels: SbixPng:unfilterScanlines(raw: raw, w: pngW, h: pngH, bpp: bpp);
		if { pixels:length() < pngW * pngH * bpp } then { return empty; }
		return SbixPng:packPremulPixels(pixels: pixels, pngW: pngW, pngH: pngH, bpp: bpp, colorType: colorType, plte: plte, trns: trns);
	}

	## Rasterizes an `sbix` PNG glyph strike into [dstPtr] (`gw x gh` premultiplied ARGB32). Returns `2` on success, `0` otherwise.
	held Function of Int is rasterizeGlyph(
		Int is dataPtr,
		Int is dataLen,
		Int is sbixOff,
		Int is sbixLen,
		Int is numGlyphs,
		Int is gid,
		Int is pixelHeight,
		Int is dstPtr,
		Int is gw,
		Int is gh
	){
		if { dstPtr == 0 || gw <= 0 || gh <= 0 } then { return 0; }
		local [Int] is span: SbixPng:findGlyphPng(
			dataPtr: dataPtr, dataLen: dataLen, sbixOff: sbixOff, sbixLen: sbixLen,
			numGlyphs: numGlyphs, gid: gid, pixelHeight: pixelHeight
		);
		if { span:length() < 2 } then { return 0; }
		local Array of Int is dec: SbixPng:decodePngToPremulArgb(
			dataPtr: dataPtr,
			pngOff: span:get(index: 0, default: 0),
			pngLen: span:get(index: 1, default: 0)
		);
		if { dec:length() < 3 } then { return 0; }
		local Int is sw: dec:get(index: 0, default: 0);
		local Int is sh: dec:get(index: 1, default: 0);
		if { sw <= 0 || sh <= 0 } then { return 0; }

		local Int is dy: 0;
		while { dy < gh } {
			local Int is sy0: (dy * sh) / gh;
			local Int is sy1: ((dy + 1) * sh) / gh;
			if { sy1 <= sy0 } then { sy1: sy0 + 1; }
			if { sy1 > sh } then { sy1: sh; }
			local Int is dx: 0;
			while { dx < gw } {
				local Int is sx0: (dx * sw) / gw;
				local Int is sx1: ((dx + 1) * sw) / gw;
				if { sx1 <= sx0 } then { sx1: sx0 + 1; }
				if { sx1 > sw } then { sx1: sw; }
				local Int is sumA: 0;
				local Int is sumR: 0;
				local Int is sumG: 0;
				local Int is sumB: 0;
				local Int is cnt: 0;
				local Int is sy: sy0;
				while { sy < sy1 } {
					local Int is rowBase: 2 + sy * sw;
					local Int is sx: sx0;
					while { sx < sx1 } {
						local Int is px: dec:get(index: rowBase + sx, default: 0);
						sumA: sumA + ((px >> 24) & 255);
						sumR: sumR + ((px >> 16) & 255);
						sumG: sumG + ((px >> 8) & 255);
						sumB: sumB + (px & 255);
						cnt++;
						sx++;
					}
					sy++;
				}
				local Int is outPx: 0;
				if { cnt > 0 } then {
					outPx: ((sumA / cnt) << 24) | ((sumR / cnt) << 16) | ((sumG / cnt) << 8) | (sumB / cnt);
				}
				Mem:storeI32(ptr: dstPtr, byteOffset: (dy * gw + dx) * 4, val: outPx);
				dx++;
			}
			dy++;
		}
		return 2;
	}
}
