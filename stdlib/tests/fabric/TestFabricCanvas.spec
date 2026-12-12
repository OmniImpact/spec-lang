#! specunit: suite
#! Unit tests for base:fabric (PixelCanvas, DrawContext, Color) and SuitCanvas inheritance.

Class of SpecUnitTest is TestFabricCanvas{
	replace [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope]],
		['specunit', as Assert()],
		['base', 'fabric', [DrawContext, PixelCanvas]],
		['base', 'suit', SuitCanvas]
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
		Assert:areEqualInt(0x10, (p1 >> 16) & 255);

		# Draw a soft shadow on transparent background and verify intermediate alpha (0 < a < 255).
		c:clear(color: 0);
		ctx:drawShadow(x: 10, y: 10, w: 16, h: 16, radius: 4, offsetX: 0, offsetY: 2, blurRadius: 6, color: 0x80000000);
		local Int is shadowPx: c:getPixel(x: 18, y: 29);
		local Int is shA: (shadowPx >> 24) & 255;
		Assert:isTrue(shA > 0 && shA < 255);
		c:dispose();
	}
}
