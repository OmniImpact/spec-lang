#! specunit: suite
#! Tests off-thread SVG rasterization in [SvgRenderer] and fade-in animation in [SvgFadeTracker], [Icon], and [ImageSvg].

Class of SpecUnitTest is TestSvgAsyncFade{
	merge [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope, as Assert()]],
		['base', 'sys', as Time()],
		['base', 'sys', 'thread', [ThreadScope, Task]],
		['base', 'fabric', [DrawContext, ThemePreset]],
		['base', 'fabric', 'svg', [SvgBitmap, SvgDoc, SvgFadeTracker, SvgImage, SvgRenderer]],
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

		# SvgFadeTracker fades in after waiting on async rasterization, and Icon/ImageSvg stepAnimations cleanly
		local SvgRenderer is sr: SvgRenderer:shared;
		sr:enableAsync(enabled: true);
		local SvgFadeTracker is tracker: ();
		local Int is firstOp: tracker:resolveOpacity(svg: sampleSvg, w: 18, h: 18);
		Assert:areEqualInt(-1, firstOp);
		Assert:isTrue(tracker:awaiting);

		# Complete synchronously via a worker inside ThreadScope
		local >>SvgRenderer<< is srQ: ();
		srQ:push(item: sr);
		ThreadScope:open(
			onError: local Function of Boolean(Any is _e){ return false; },
			body: local Function(ThreadScope is scope){
				local Task of Void is wTask: scope:spawn(task: local Function(){
					srQ:pop(default: SvgRenderer()):workerLoop();
				});
				local Boolean is drained: false;
				local Int is t: 0;
				while { !drained && t < 200 } {
					if { sr:drainCompleted() } then { drained: true; }
					if { !drained } then { Time:sleepMs(ms: 2); }
					t: t + 1;
				}
				Assert:isTrue(drained);
				sr:stopWorker();
				wTask:await();
			}
		);
		sr:enableAsync(enabled: false);

		local Int is fadeOp: tracker:resolveOpacity(svg: sampleSvg, w: 18, h: 18);
		Assert:isTrue(fadeOp >= 0 && fadeOp <= 255);
		Assert:isTrue(tracker:isAnimating(nowMs: Time:monotonicMs()));
		Assert:isFalse(tracker:isAnimating(nowMs: Time:monotonicMs() + SvgFadeTracker:FADE_DURATION_MS + 10));

		# Icon and ImageSvg paint and animate cleanly on a SuitCanvas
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
}
