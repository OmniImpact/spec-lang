#! specunit: suite
#! Unit tests for base:fabric (PixelCanvas, DrawContext, Color) and SuitCanvas inheritance.

Class of SpecUnitTest is TestFabricCanvas{
	replace [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope]],
		['specunit', as Assert()],
		['base', 'fabric', [Color, DrawContext, PixelCanvas, SolidFill, VectorPath]],
		['base', 'fabric', 'svg', [SvgBitmap, SvgRenderer]],
		['base', 'suit', SuitCanvas],
		['base', 'sys', as Mem()]
	];

	replace [Str] is testGroup: ['stdlib', 'fabric'];
	replace TestScope is testScope: TestScope:SURFACE;

	Function is testPixelCanvasFillAndClip(){
		local PixelCanvas is c: (width: 32, height: 16);
		c:clear(color: 0xFF112233);
		Assert:areEqualInt(0xFF112233, c:getPixel(x: 0, y: 0));
		Assert:areEqualInt(0xFF112233, c:getPixel(x: 31, y: 15));
		Assert:areEqualInt(0, c:getPixel(x: -1, y: 0));
		Assert:areEqualInt(0, c:getPixel(x: 32, y: 0));

		local DrawContext is ctx: (canvas: c);
		ctx:setClip(x: 4, y: 4, w: 4, h: 4);
		ctx:fillRect(x: 0, y: 0, w: 32, h: 16, color: 0xFFAABBCC);
		ctx:clearClip();

		Assert:areEqualInt(0xFF112233, c:getPixel(x: 3, y: 4));
		Assert:areEqualInt(0xFFAABBCC, c:getPixel(x: 4, y: 4));
		Assert:areEqualInt(0xFFAABBCC, c:getPixel(x: 7, y: 7));
		Assert:areEqualInt(0xFF112233, c:getPixel(x: 8, y: 7));
		c:dispose();
	}

	Function is testSuitCanvasIsPixelCanvas(){
		local SuitCanvas is sc: (width: 16, height: 16);
		local DrawContext is ctx: (canvas: sc);
		ctx:fillRect(x: 0, y: 0, w: 16, h: 16, color: sc:argb(r: 10, g: 20, b: 30, a: 255));
		Assert:areEqualInt(0xFF0A141E, sc:getPixel(x: 5, y: 5));
		sc:dispose();
	}

	Function is testTransparentAlphaPreserved(){
		local PixelCanvas is c: (width: 40, height: 40);
		c:clear(color: 0);
		local DrawContext is ctx: (canvas: c);
		ctx:fillRect(x: 4, y: 4, w: 8, h: 8, color: 0x40102030);
		local Int is p1: c:getPixel(x: 6, y: 6);
		Assert:areEqualInt(0x40, (p1 >> 24) & 255);
		Assert:areEqualInt(4, (p1 >> 16) & 255);

		# Draw a soft shadow on transparent background and verify intermediate alpha (0 < a < 255).
		c:clear(color: 0);
		ctx:drawShadow(x: 10, y: 10, w: 16, h: 16, radius: 4, offsetX: 0, offsetY: 2, blurRadius: 6, color: 0x80000000);
		local Int is shadowPx: c:getPixel(x: 18, y: 29);
		local Int is shA: (shadowPx >> 24) & 255;
		Assert:isTrue(shA > 0 && shA < 255);
		c:dispose();
	}

	Function is testVectorPathAndViewportCulling(){
		local VectorPath is path: ();
		path:moveTo(x: 2.0, y: 2.0);
		path:curveTo(c1x: 10.0, c1y: 2.0, c2x: 18.0, c2y: 10.0, x: 18.0, y: 18.0);
		path:lineTo(x: 2.0, y: 18.0);
		path:close();
		path:ensureBounds();
		Assert:isTrue(path:minX == 2.0 && path:minY == 2.0 && path:maxX == 18.0 && path:maxY == 18.0);

		# Monotonic flattening: fine tolerance is reused when zooming out to coarser tolerance
		path:ensureFlattened(tolDoc: 0.25);
		local Int is fineCount: path:flatXs:length();
		Assert:isTrue(fineCount > 4);
		Assert:isFalse(path:needsFlatten(tolDoc: 1.0));
		path:ensureFlattened(tolDoc: 1.0);
		Assert:areEqualInt(fineCount, path:flatXs:length());

		local PixelCanvas is c: (width: 32, height: 32);
		c:clear(color: 0);
		local DrawContext is ctx: (canvas: c);
		ctx:setClip(x: 0, y: 0, w: 24, h: 24);
		Assert:isTrue(ctx:isVisibleRect(x: 10.0, y: 10.0, w: 10.0, h: 10.0));
		Assert:isFalse(ctx:isVisibleRect(x: 25.0, y: 10.0, w: 6.0, h: 6.0));
		Assert:isFalse(ctx:isVisibleRect(x: 5.0, y: 25.0, w: 6.0, h: 6.0));

		ctx:fillPath(path: path, fill: SolidFill(colorA: Color:fromArgb(argb: 0xFFFF0000)));
		Assert:areEqualInt(0xFFFF0000, c:getPixel(x: 6, y: 14));
		c:dispose();
	}

	Function is testColorFromHex(){
		local Color is fb: (r: 1, g: 2, b: 3, a: 4);

		local Color is c3: Color:fromHex(hex: '#abc', fallback: fb);
		Assert:areEqualInt(0xFFAABBCC, c3:toArgb());

		local Color is c3NoHash: Color:fromHex(hex: 'f0a', fallback: fb);
		Assert:areEqualInt(0xFFFF00AA, c3NoHash:toArgb());

		local Color is c6: Color:fromHex(hex: '#123456', fallback: fb);
		Assert:areEqualInt(0xFF123456, c6:toArgb());

		local Color is c8: Color:fromHex(hex: '#12345678', fallback: fb);
		Assert:areEqualInt(0x78123456, c8:toArgb());

		local Color is c8RoundTrip: Color:fromHex(hex: c8:toHexAlpha(), fallback: fb);
		Assert:areEqualInt(c8:toArgb(), c8RoundTrip:toArgb());

		Assert:areEqualInt(fb:toArgb(), Color:fromHex(hex: '#1234', fallback: fb):toArgb());
		Assert:areEqualInt(fb:toArgb(), Color:fromHex(hex: '#12g', fallback: fb):toArgb());
		Assert:areEqualInt(fb:toArgb(), Color:fromHex(hex: '#1234567z', fallback: fb):toArgb());
	}

	Function is testSvgRoundedRect(){
		local SvgRenderer is r: ();
		local String is svg: '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><rect width="64" height="64" rx="16" fill="#ffaa00"/></svg>';
		local SvgBitmap is bmp: r:rasterize(svgSrc: svg, widthPx: 64, heightPx: 64);
		Assert:isTrue(bmp:argbAddr != 0);
		# Corner (0,0) must be transparent due to rx="16" rounding; center (32,32) must be opaque #FFAA00
		local Int is cornerPx: Mem:loadU32(ptr: bmp:argbAddr, byteOffset: 0);
		local Int is centerPx: Mem:loadU32(ptr: bmp:argbAddr, byteOffset: (32 * 64 + 32) * 4);
		Assert:areEqualInt(0, (cornerPx >> 24) & 255);
		Assert:areEqualInt(255, (centerPx >> 24) & 255);
		bmp:destroy();
	}
}
