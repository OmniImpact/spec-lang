#! specunit: suite
#! Tests [Patch], [PatchWorkerPool], layout sizing, loading pass, stale-seq rejection, and unified [Icon]/[ImageSvg]/[IconButton].

Class of SpecUnitTest is TestPatch{
	merge [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope, as Assert()]],
		['base', 'fabric', [Color, DrawContext, PatchWorkerPool]],
		['base', 'scrap', [Icon, IconButton, ImageSvg, Patch]],
		['base', 'suit', [SuitApp, SuitCanvas, Theme]],
		['base', 'suit', 'layout', [Constraints, Rect, Row, Size]],
		['base', 'sys', as Time()],
		['base', 'sys', 'thread', [Task, ThreadScope]],
		['base', 'fabric', ThemePreset]
	];

	replace [Str] is testGroup: ['stdlib', 'suit', 'scrap'];
	replace TestScope is testScope: TestScope:BEHAVIOR;

	Function is testLayoutSizingAndFlex(){
		local Theme is theme: Theme:forPreset(preset: ThemePreset:DARK);

		# Fixed-size Patch
		local Patch is fixedP: (widthPt: 40.0, heightPt: 24.0);
		fixedP:applyTheme(theme: theme);
		local Size is fsz: fixedP:measure(c: Constraints(minW: 0, maxW: 200, minH: 0, maxH: 200));
		Assert:areEqualInt(40, fsz:width);
		Assert:areEqualInt(24, fsz:height);
		fixedP:onDispose();

		# Flex Patch filling 1/3 of a 300px Row
		local Patch is p1: (minHeightPt: 20.0);
		local Patch is p2: (minHeightPt: 20.0);
		local Patch is p3: (minHeightPt: 20.0);
		local Row is row: (children: Array([p1 as Node, p2 as Node, p3 as Node]), flexFlags: Array([true, true, true]));
		row:applyTheme(theme: theme);
		row:measure(c: Constraints(minW: 300, maxW: 300, minH: 0, maxH: 100));
		row:arrange(bounds: Rect(x: 0, y: 0, width: 300, height: 60));
		Assert:areEqualInt(100, p1:bounds:width);
		Assert:areEqualInt(100, p2:bounds:width);
		Assert:areEqualInt(100, p3:bounds:width);
		p1:onDispose();
		p2:onDispose();
		p3:onDispose();
	}

	Function is testConfigurablePatchWorkers(){
		local SuitApp is defApp: ();
		Assert:areEqualInt(2, defApp:patchWorkers);
		local SuitApp is customApp: (patchWorkers: 4);
		Assert:areEqualInt(4, customApp:patchWorkers);
		local SuitApp is clampedApp: (patchWorkers: 0);
		Assert:areEqualInt(1, clampedApp:patchWorkers);
	}

	Function is testAsyncLifecycleAndLoadingPass(){
		local Theme is theme: Theme:forPreset(preset: ThemePreset:DARK);
		local SuitCanvas is canvas: (width: 64, height: 64);
		local DrawContext is ctx: (canvas: canvas);
		local Int is loadingCalls: 0;
		local Int is drawCalls: 0;

		local Patch is p: (
			widthPt: 24.0,
			heightPt: 24.0,
			useTint: true,
			tintColor: Color(r: 255, g: 170, b: 0, a: 255):toArgb(),
			hasLoadingDraw: true,
			onDrawLoading: local Function(DrawContext is lCtx, Int is w, Int is h, Float is _sf){
				loadingCalls: loadingCalls + 1;
				lCtx:fillRect(x: 0, y: 0, w: w, h: h, color: Color(r: 60, g: 60, b: 60, a: 255):toArgb());
			},
			onDraw: local Function(DrawContext is dCtx, Int is w, Int is h, Float is _sf){
				drawCalls: drawCalls + 1;
				dCtx:fillRect(x: 0, y: 0, w: w, h: h, color: Color(r: 255, g: 255, b: 255, a: 255):toArgb());
			}
		);
		p:applyTheme(theme: theme);
		p:measure(c: Constraints(minW: 0, maxW: 64, minH: 0, maxH: 64));
		p:arrange(bounds: Rect(x: 0, y: 0, width: 24, height: 24));

		local PatchWorkerPool is pool: PatchWorkerPool:shared;
		local >>PatchWorkerPool<< is poolQ: ();
		poolQ:push(item: pool);
		ThreadScope:open(
			onError: local Function of Boolean(Any is _e){ return false; },
			body: local Function(ThreadScope is scope){
				pool:enableAsync(enabled: true);
				local Task of Void is wTask: scope:spawn(task: local Function(){
					poolQ:pop(default: PatchWorkerPool()):workerLoop();
				});

				# First paint queues async job and draws optional loading first-pass
				p:paint(ctx: ctx);
				Assert:isTrue(p:isLoading);
				Assert:isTrue(loadingCalls >= 1);

				# Drain until worker finishes
				local Boolean is drained: false;
				local Int is tries: 0;
				while { !drained && tries < 200 } {
					if { pool:drainCompleted() } then { drained: true; }
					if { !drained } then { Time:sleepMs(ms: 2); }
					tries: tries + 1;
				}
				Assert:isTrue(drained);

				# Next paint consumes rendered buffer and stops loading
				p:paint(ctx: ctx);
				Assert:isFalse(p:isLoading);

				# Blit-time tint change must NOT re-trigger async draw
				local Int is callsBeforeTint: drawCalls;
				p:tintColor: Color(r: 100, g: 200, b: 255, a: 255):toArgb();
				p:paint(ctx: ctx);
				Assert:areEqualInt(callsBeforeTint, drawCalls);

				pool:stopWorkers(workerCount: 1);
				wTask:await();
				pool:enableAsync(enabled: false);
			}
		);
		p:onDispose();
		canvas:dispose();
	}

	Function is testUnifiedIconWidgetsRenderAsync(){
		local String is refreshSvg: "<svg viewBox=\"0 0 16 16\"><path d=\"M12.8 8A4.8 4.8 0 1 1 11 4.2M12.8 2.6v2.6h-2.6\" fill=\"none\" stroke=\"#FFFFFF\" stroke-width=\"1.4\" stroke-linecap=\"round\" stroke-linejoin=\"round\"/></svg>";
		local Theme is theme: Theme:forPreset(preset: ThemePreset:DARK);
		local SuitCanvas is canvas: (width: 64, height: 64);
		local DrawContext is ctx: (canvas: canvas);

		local Icon is ic: (svg: refreshSvg, sizePt: 16.0);
		local ImageSvg is img: (svg: refreshSvg, widthPt: 16.0, heightPt: 16.0, useTint: true);
		local IconButton is btn: (svg: refreshSvg, sizePt: 22.0, iconSizePt: 12.0);
		ic:applyTheme(theme: theme);
		img:applyTheme(theme: theme);
		btn:applyTheme(theme: theme);
		ic:arrange(bounds: Rect(x: 0, y: 0, width: 16, height: 16));
		img:arrange(bounds: Rect(x: 20, y: 0, width: 16, height: 16));
		btn:arrange(bounds: Rect(x: 40, y: 0, width: 22, height: 22));
		ic:paint(ctx: ctx);
		img:paint(ctx: ctx);
		btn:paint(ctx: ctx);

		ic:onDispose();
		img:onDispose();
		btn:onDispose();
		canvas:dispose();
	}
}
