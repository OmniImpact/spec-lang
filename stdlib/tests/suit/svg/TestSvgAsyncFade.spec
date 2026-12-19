#! specunit: suite
#! Tests off-thread SVG rasterization in [SvgRenderer], `A/a` + `S/s` paths, and [Icon]/[ImageSvg] painting.

Class of SpecUnitTest is TestSvgAsyncFade{
	merge [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope, as Assert()]],
		['base', 'sys', [as Mem(), as Time()]],
		['base', 'sys', 'thread', [ThreadScope, Task]],
		['base', 'fabric', [DrawContext, ThemePreset]],
		['base', 'fabric', 'svg', [SvgBitmap, SvgDoc, SvgImage, SvgRenderer]],
		['base', 'suit', [SuitCanvas, Theme]],
		['base', 'suit', 'layout', [Constraints, Rect]],
		['base', 'scrap', [Icon, ImageSvg]]
	];

	replace [Str] is testGroup: ['stdlib', 'suit', 'svg'];
	replace TestScope is testScope: TestScope:BEHAVIOR;

	Function is testAsyncRasterizeAndFadeIn(){
		local String is sampleSvg: '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 16 16"><circle cx="8" cy="8" r="6" fill="#ffffff"/></svg>';
		local SvgRenderer is r: ();
		r:enableAsync(enabled: true);

		local >>SvgRenderer<< is rQ: ();
		rQ:push(item: r);
		ThreadScope:open(
			onError: local Function of Boolean(Any is _e){ return false; },
			body: local Function(ThreadScope is scope){
				local Task of Void is wTask: scope:spawn(task: local Function(){
					rQ:pop(default: SvgRenderer()):workerLoop();
				});

				# First call queues background job and returns empty bitmap without blocking UI thread
				local SvgBitmap is initial: r:tryGetBitmap(svgSrc: sampleSvg, widthPx: 20, heightPx: 20);
				Assert:areEqualInt(0, initial:width);

				# Drain until background worker finishes
				local Boolean is got: false;
				local Int is tries: 0;
				while { !got && tries < 200 } {
					if { r:drainCompleted() } then { got: true; }
					if { !got } then { Time:sleepMs(ms: 2); }
					tries: tries + 1;
				}
				Assert:isTrue(got);

				local SvgBitmap is ready: r:tryGetBitmap(svgSrc: sampleSvg, widthPx: 20, heightPx: 20);
				Assert:areEqualInt(20, ready:width);
				Assert:areEqualInt(20, ready:height);

				r:stopWorker();
				wTask:await();
			}
		);
		r:enableAsync(enabled: false);

		# Icon and ImageSvg paint cleanly via their embedded Patch on a SuitCanvas
		local SuitCanvas is canvas: (width: 64, height: 64);
		local DrawContext is ctx: (canvas: canvas);
		local Theme is theme: Theme:forPreset(preset: ThemePreset:LIGHT);

		local Icon is ic: (svg: sampleSvg, sizePt: 16.0);
		ic:applyTheme(theme: theme);
		ic:measure(c: Constraints(minW: 0, maxW: 64, minH: 0, maxH: 64));
		ic:arrange(bounds: Rect(x: 0, y: 0, width: 16, height: 16));
		ic:paint(ctx: ctx);

		local ImageSvg is img: (svg: sampleSvg, widthPt: 24.0, heightPt: 24.0);
		img:applyTheme(theme: theme);
		img:measure(c: Constraints(minW: 0, maxW: 64, minH: 0, maxH: 64));
		img:arrange(bounds: Rect(x: 20, y: 0, width: 24, height: 24));
		img:paint(ctx: ctx);

		canvas:dispose();
	}

	Function is testSvgEmbeddedImageParsing(){
		local String is imgSvg: '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><rect x="0" y="0" width="24" height="24" fill="#112233"/><image x="2" y="3" width="16" height="8" opacity="0.5" href="data:image/png;base64,AA=="/></svg>';
		local SvgRenderer is sr: SvgRenderer:shared;
		local SvgDoc is doc: sr:parse(svgSrc: imgSvg);
		Assert:areEqualInt(1, doc:shapes:length());
		Assert:areEqualInt(1, doc:images:length());
		local SvgImage is im: doc:images:get(index: 0);
		Assert:isTrue(im:x == 2.0 && im:y == 3.0);
		Assert:isTrue(im:w == 16.0 && im:h == 8.0);
		Assert:isTrue(im:opacity == 0.5);
		Assert:isTrue(im:zOrder > doc:shapes:get(index: 0):zOrder);
		local SvgBitmap is bmp: sr:rasterize(svgSrc: imgSvg, widthPx: 24, heightPx: 24);
		Assert:areEqualInt(24, bmp:width);
		Assert:areEqualInt(24, bmp:height);
	}

	Function is testArcAndSmoothCubicPaths(){
		local SvgRenderer is sr: SvgRenderer:shared;
		local String is refreshSvg: "<svg viewBox=\"0 0 16 16\"><path d=\"M12.8 8A4.8 4.8 0 1 1 11 4.2M12.8 2.6v2.6h-2.6\" fill=\"none\" stroke=\"#FFFFFF\" stroke-width=\"1.4\"/></svg>";
		local String is eyeSvg: "<svg viewBox=\"0 0 16 16\"><path d=\"M1.5 8s2.5-4.2 6.5-4.2S14.5 8 14.5 8s-2.5 4.2-6.5 4.2S1.5 8 1.5 8z\" fill=\"none\" stroke=\"#FFFFFF\" stroke-opacity=\"0.5\" stroke-width=\"1.3\"/></svg>";

		local SvgDoc is rDoc: sr:parse(svgSrc: refreshSvg);
		Assert:isTrue(rDoc:shapes:length() >= 2);
		Assert:isTrue(rDoc:shapes:get(index: 0):xs:length() >= 12);

		local SvgBitmap is rBmp: sr:rasterize(svgSrc: refreshSvg, widthPx: 32, heightPx: 32);
		Assert:areEqualInt(32, rBmp:width);
		# Left side of the circular arc (x ~ 6, y ~ 16) must have nonzero alpha coverage
		local Int is arcHits: 0;
		times 16 { (Int is yOff)
			local Int is py: 8 + yOff;
			times 8 { (Int is xOff)
				local Int is px: 3 + xOff;
				local Int is a: Mem:loadByte(ptr: rBmp:maskAddr, byteOffset: py * 32 + px) & 255;
				if { a > 0 } then { arcHits: arcHits + 1; }
			}
		}
		Assert:isTrue(arcHits > 0);

		local SvgDoc is eDoc: sr:parse(svgSrc: eyeSvg);
		Assert:areEqualInt(1, eDoc:shapes:length());
		Assert:isTrue(eDoc:shapes:get(index: 0):xs:length() >= 20);
		local Int is sa: (eDoc:shapes:get(index: 0):strokeColor >> 24) & 255;
		Assert:isTrue(sa > 100 && sa < 160);
	}
}
