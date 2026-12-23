#! specunit: suite
#! Tests pure-Spec TtfFont SFNT parser and analytic subpixel GlyphRasterizer against real system fonts.

Class of SpecUnitTest is TestTtfFont{
	replace [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope]],
		['specunit', as Assert()],
		['base', 'compress', Deflate],
		['base', 'struct', Array],
		['base', 'sys', [as File(), FontConfig, as Mem(), as Process()]],
		['base', 'sys', 'font', [SbixPng, TtfFont, WinFontScan]]
	];

	replace [Str] is testGroup: ['stdlib', 'sys', 'ttf'];
	replace TestScope is testScope: TestScope:SURFACE;

	local Function of String is findSystemTtf(){
		if { Process:osName() == 'linux' } then {
			local String is fc: FontConfig:defaultSansPath();
			if { fc != '' && File:fileExists(path: fc) } then { return fc; }
		}
		local [String] is cands: [
			'/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',
			'/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf',
			'/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf',
			'/usr/share/fonts/TTF/DejaVuSans.ttf'
		];
		local String is found: '';
		times cands:length() { (Int is i)
			local String is c: cands:get(index: i, default: '');
			if { found == '' && File:fileExists(path: c) } then { found: c; }
		}
		return found;
	}

	Function is testParseMetricsAndRasterizeAsciiAndCompound(){
		local String is path: findSystemTtf();
		if { path == '' } then { return; }
		local String is bytes: File:fileRead(path: path, default: '');
		Assert:isTrue(condition: bytes:length() > 1000);
		local Int is sAddr: Mem:objToAddr(obj: bytes);
		local Int is rawPtr: Mem:loadI64(ptr: sAddr, byteOffset: 0);

		local TtfFont is font: ();
		Assert:isTrue(condition: font:loadMemory(srcPtr: rawPtr, len: bytes:length()));
		Assert:isTrue(condition: font:unitsPerEm > 0);
		Assert:isTrue(condition: font:ascent > 0);
		Assert:isTrue(condition: font:descent < 0);

		local Float is s16: font:scaleForPixelHeight(pixelHeight: 16);
		Assert:isTrue(condition: s16 > 0.0);

		# Verify ASCII 'A' (65) and compound glyph 'é' (233)
		Assert:isTrue(condition: font:findGlyphIndex(cp: 65) > 0);
		local [Int] is hmA: font:hmetrics(cp: 65);
		Assert:isTrue(condition: hmA:get(index: 0, default: 0) > 0);

		local [Int] is boxA: font:glyphBoxSubpixel(cp: 65, pixelHeight: 24, shiftX: 0.0);
		local Int is gw: boxA:get(index: 2, default: 0) - boxA:get(index: 0, default: 0);
		local Int is gh: boxA:get(index: 3, default: 0) - boxA:get(index: 1, default: 0);
		Assert:isTrue(condition: gw >= 6 && gh >= 10);

		local Int is bmp: Mem:alloc(bytes: gw * gh);
		local Int is kind: font:rasterizeGlyphSubpixel(cp: 65, pixelHeight: 24, shiftX: 0.0, dstPtr: bmp, gw: gw, gh: gh);
		Assert:areEqualInt(expected: 1, actual: kind);
		local Int is nonZero: 0;
		local Int is fullOpaque: 0;
		times gw * gh { (Int is p)
			local Int is a: Mem:loadByte(ptr: bmp, byteOffset: p) & 255;
			if { a > 0 } then { nonZero++; }
			if { a >= 250 } then { fullOpaque++; }
		}
		Mem:free(ptr: bmp);
		Assert:isTrue(condition: nonZero > (gw * gh) / 8);
		Assert:isTrue(condition: fullOpaque > 10);

		# Compound glyph 'é' (233) with subpixel shift
		if { font:findGlyphIndex(cp: 233) > 0 } then {
			local [Int] is boxE: font:glyphBoxSubpixel(cp: 233, pixelHeight: 24, shiftX: 0.35);
			local Int is ew: boxE:get(index: 2, default: 0) - boxE:get(index: 0, default: 0);
			local Int is eh: boxE:get(index: 3, default: 0) - boxE:get(index: 1, default: 0);
			Assert:isTrue(condition: ew >= 4 && eh >= 10);
			local Int is ebmp: Mem:alloc(bytes: ew * eh);
			local Int is ek: font:rasterizeGlyphSubpixel(cp: 233, pixelHeight: 24, shiftX: 0.35, dstPtr: ebmp, gw: ew, gh: eh);
			Assert:areEqualInt(expected: 1, actual: ek);
			local Int is eNz: 0;
			times ew * eh { (Int is p)
				if { (Mem:loadByte(ptr: ebmp, byteOffset: p) & 255) > 0 } then { eNz++; }
			}
			Mem:free(ptr: ebmp);
			Assert:isTrue(condition: eNz > 10);
		}
		font:destroy();
	}

	Function is testWinFontScanInspectAndCodepoint(){
		local String is path: findSystemTtf();
		if { path == '' } then { return; }
		local [Int] is info: WinFontScan:inspectTtf(path: path);
		Assert:areEqualInt(expected: 2, actual: info:length());
		Assert:isTrue(condition: info:get(index: 1, default: 0) >= 80);
		Assert:isTrue(condition: WinFontScan:ttfHasCodepoint(path: path, cp: 65));
		Assert:isFalse(condition: WinFontScan:ttfHasCodepoint(path: path, cp: 1114110));
	}

	local Function is pushBe32(Array of Int is buf, Int is v){
		buf:add(item: (v >> 24) & 255);
		buf:add(item: (v >> 16) & 255);
		buf:add(item: (v >> 8) & 255);
		buf:add(item: v & 255);
	}

	local Function is pushChunk(Array of Int is buf, Int is a, Int is b, Int is c, Int is d, Array of Int is payload){
		pushBe32(buf: buf, v: payload:length());
		buf:add(item: a);
		buf:add(item: b);
		buf:add(item: c);
		buf:add(item: d);
		times payload:length() { (Int is i)
			buf:add(item: payload:get(index: i, default: 0));
		}
		pushBe32(buf: buf, v: 0);
	}

	Function is testSbixPngDecodeAndPremul(){
		local Array of Int is scan: Array();
		# 2x2 RGBA image: row 0 = Filter 0 (red, green), row 1 = Filter 0 (blue, semi-transparent yellow)
		scan:add(item: 0);
		scan:add(item: 255); scan:add(item: 0); scan:add(item: 0); scan:add(item: 255);
		scan:add(item: 0); scan:add(item: 200); scan:add(item: 0); scan:add(item: 255);
		scan:add(item: 0);
		scan:add(item: 0); scan:add(item: 0); scan:add(item: 255); scan:add(item: 255);
		scan:add(item: 200); scan:add(item: 100); scan:add(item: 0); scan:add(item: 128);

		local Array of Int is deflated: Deflate():compress(data: scan);
		local Array of Int is idat: Array([120, 156]);
		times deflated:length() { (Int is i) idat:add(item: deflated:get(index: i, default: 0)); }
		pushBe32(buf: idat, v: 0);

		local Array of Int is png: Array([137, 80, 78, 71, 13, 10, 26, 10]);
		local Array of Int is ihdr: Array([0, 0, 0, 2, 0, 0, 0, 2, 8, 6, 0, 0, 0]);
		pushChunk(buf: png, a: 73, b: 72, c: 68, d: 82, payload: ihdr);
		pushChunk(buf: png, a: 73, b: 68, c: 65, d: 84, payload: idat);
		pushChunk(buf: png, a: 73, b: 69, c: 78, d: 68, payload: Array());

		local Int is ptr: Mem:alloc(bytes: png:length());
		times png:length() { (Int is i)
			Mem:storeByte(ptr: ptr, byteOffset: i, val: png:get(index: i, default: 0));
		}
		local Array of Int is dec: SbixPng:decodePngToPremulArgb(dataPtr: ptr, pngOff: 0, pngLen: png:length());
		Mem:free(ptr: ptr);

		Assert:areEqualInt(6, dec:length());
		Assert:areEqualInt(2, dec:get(index: 0, default: 0));
		Assert:areEqualInt(2, dec:get(index: 1, default: 0));
		local Int is p0: dec:get(index: 2, default: 0);
		Assert:areEqualInt(255, (p0 >> 24) & 255);
		Assert:areEqualInt(255, (p0 >> 16) & 255);
		Assert:areEqualInt(0, (p0 >> 8) & 255);
		local Int is p3: dec:get(index: 5, default: 0);
		Assert:areEqualInt(128, (p3 >> 24) & 255);
		Assert:areEqualInt(100, (p3 >> 16) & 255);
		Assert:areEqualInt(50, (p3 >> 8) & 255);
	}
}
