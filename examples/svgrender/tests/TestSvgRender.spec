#! specunit: suite
#! Unit tests for `svgrender` (PPM/BMP encoding, coordinator validation, and live SVG rasterization).

Class of SpecUnitTest is TestSvgRender{
	replace [String] is namespace: ['svgrender', 'tests'];

	merge [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope, as Assert()]],
		['base', 'fabric', PixelCanvas],
		['base', 'struct', Array],
		['base', 'sys', [as File(), as Process(), as Uri()]],
		['svgrender', 'coordinator', SvgRenderCoordinator],
		['svgrender', 'coordinator', 'interfaces', InMemorySvgRasterizer],
		['svgrender', 'util', [ImageEncoder, SvgRasterizerAdapter]],
		['svgrender', 'view', CliView]
	];

	replace [Str] is testGroup: ['examples', 'svgrender'];
	replace TestScope is testScope: TestScope:STRUCTURE;

	Function is testImageEncoderPpmAndBmp(){
		local PixelCanvas is canvas: (width: 2, height: 2);
		canvas:clear(color: 0xFFFFAA00);

		local String is ppm: ImageEncoder:encodePpm(canvas: canvas);
		Assert:isTrue(ppm:startsWith(prefix: "P3\n2 2\n255\n"));
		Assert:isTrue(ppm:contains(needle: '255 170 0'));

		local Array of Int is bmp: ImageEncoder:encodeBmpBytes(canvas: canvas);
		# 'B', 'M' header + 54 byte header + 2 rows * (6 + 2 pad) = 70 bytes
		Assert:areEqualInt(70, bmp:length());
		Assert:areEqualInt(66, bmp:get(index: 0));
		Assert:areEqualInt(77, bmp:get(index: 1));
	}

	Function is testCoordinatorAndLiveAdapter(){
		local InMemorySvgRasterizer is mock: ();
		mock:files:set(key: 'in.svg', value: "<svg viewBox=\"0 0 16 16\"><circle cx=\"8\" cy=\"8\" r=\"6\" fill=\"#FFAA00\"/></svg>");
		local SvgRenderCoordinator is coord: (rasterizer: mock, view: CliView());

		Assert:areEqualInt(1, coord:runRender(inputPath: '', outPath: 'a.bmp', size: 16, bgHex: '0xFF0F172A'));
		Assert:areEqualInt(0, coord:runRender(inputPath: 'in.svg', outPath: 'out.ppm', size: 16, bgHex: '#FFAA00'));
		Assert:isTrue(mock:writtenText:has(key: 'out.ppm'));
		Assert:areEqualInt(0, coord:runRender(inputPath: 'in.svg', outPath: 'out.bmp', size: 16, bgHex: '0xFF0F172A'));
		Assert:isTrue(mock:writtenBytes:has(key: 'out.bmp'));

		local String is tmpSvg: "{{Uri:systemTempDir()}}/svgrender_test_{{Process:getPid()}}.svg";
		local String is tmpBmp: "{{Uri:systemTempDir()}}/svgrender_test_{{Process:getPid()}}.bmp";
		Assert:isTrue(File:fileWriteResult(path: tmpSvg, content: "<svg viewBox=\"0 0 32 32\"><circle cx=\"16\" cy=\"16\" r=\"10\" fill=\"#FFAA00\"/></svg>"):isOk());
		local SvgRenderCoordinator is liveCoord: (rasterizer: SvgRasterizerAdapter(), view: CliView());
		Assert:areEqualInt(0, liveCoord:runRender(inputPath: tmpSvg, outPath: tmpBmp, size: 32, bgHex: '0xFF0F172A'));
		Assert:isTrue(File:fileExists(path: tmpBmp));
		File:fileRemove(path: tmpSvg);
		File:fileRemove(path: tmpBmp);
	}
}
