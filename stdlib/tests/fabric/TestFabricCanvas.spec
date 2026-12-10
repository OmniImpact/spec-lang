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
}
