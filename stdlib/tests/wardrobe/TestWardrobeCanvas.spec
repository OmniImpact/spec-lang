#! specunit: suite
#! Unit tests for base:wardrobe:canvas (CanvasView, CanvasBackground, CanvasLayer, CanvasOverlay).

Class of SpecUnitTest is TestWardrobeCanvas{
	replace [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope]],
		['specunit', as Assert()],
		['base', 'sys', as Time()],
		['base', 'sys', 'thread', ThreadScope],
		['base', 'core', SpecError],
		['base', 'struct', Array],
		['base', 'fabric', [DrawContext, PixelCanvas, ThemePreset]],
		['base', 'suit', [InputEvent, MouseButton, Theme]],
		['base', 'suit', 'layout', [Constraints, Rect, Size]],
		['base', 'wardrobe', 'canvas', [
			CanvasBackground, CanvasLayer, CanvasOverlay, CanvasOverlayPrimitives, CanvasView,
			ICanvasLayer, ICanvasOverlay, OverlayHandleKind
		]]
	];

	replace [Str] is testGroup: ['stdlib', 'wardrobe'];
	replace TestScope is testScope: TestScope:SURFACE;

	Function is testCanvasViewBackgroundLayersAndOverlay(){
		local Boolean is visiblePainted: false;
		local Boolean is hiddenPainted: false;
		local Boolean is overlayPainted: false;
		local Int is gotDownX: -1;
		local Int is gotDownY: -1;
		local Int is gotPinchPhase: -1;
		local Int is gotPinchScale: 0;
		local Int is gotPanDx: 0;

		local CanvasLayer is visibleLayer: (
			name: 'Visible',
			visible: true,
			onPaint: local Function(DrawContext is ctx, Int is ox, Int is oy, Int is _w, Int is _h){
				visiblePainted: true;
				ctx:fillRect(x: ox + 10, y: oy + 10, w: 20, h: 20, color: 0xFFFF0000);
				# Draw outside document bounds to verify layer clipping
				ctx:fillRect(x: ox + 190, y: oy + 10, w: 30, h: 20, color: 0xFFFF0000);
			}
		);
		local CanvasLayer is hiddenLayer: (
			name: 'Hidden',
			visible: false,
			onPaint: local Function(DrawContext is _ctx, Int is _ox, Int is _oy, Int is _w, Int is _h){
				hiddenPainted: true;
			}
		);
		local CanvasOverlay is overlay: (
			visible: true,
			onPaint: local Function(DrawContext is ctx, Int is ox, Int is oy, Int is _w, Int is _h, Float is zoom){
				overlayPainted: true;
				CanvasOverlay:paintSelectionBox(ctx: ctx, ox: ox, oy: oy, x: 10, y: 10, w: 20, h: 20, zoom: zoom);
			},
			onDown: local Function of Boolean (Int is docX, Int is docY){
				gotDownX: docX;
				gotDownY: docY;
				return true;
			}
		);

		local Array of ICanvasLayer is layerList: Array();
		layerList:add(item: visibleLayer as ICanvasLayer);
		layerList:add(item: hiddenLayer as ICanvasLayer);
		local Array of ICanvasOverlay is overlayList: Array();
		overlayList:add(item: overlay as ICanvasOverlay);

		local CanvasView is view: (
			docWidth: 100,
			docHeight: 80,
			padPx: 10,
			background: CanvasBackground(fillColor: 0xFFFFFFFF, borderColor: 0xFF000000, borderThickness: 1),
			layers: layerList,
			overlays: overlayList,
			onPanDelta: local Function of Boolean (Int is dx, Int is _dy){
				gotPanDx: gotPanDx + dx;
				return true;
			},
			onPinch: local Function of Boolean (Int is phase, Int is scalePermille, Int is _dx, Int is _dy){
				gotPinchPhase: phase;
				gotPinchScale: scalePermille;
				return true;
			}
		);

		local Size is measured: view:onMeasure(c: Constraints(minW: 0, maxW: 400, minH: 0, maxH: 400));
		Assert:areEqualInt(120, measured:width);
		Assert:areEqualInt(100, measured:height);

		view:bounds: Rect(x: 0, y: 0, width: 120, height: 100);
		local PixelCanvas is surface: (width: 120, height: 100);
		surface:clear(color: 0xFFEEEEEE);
		local DrawContext is ctx: (canvas: surface);
		view:onPaint(ctx: ctx);

		Assert:isTrue(visiblePainted);
		Assert:isFalse(hiddenPainted);
		Assert:isTrue(overlayPainted);
		# Background is white inside document
		Assert:areEqualInt(0xFFFFFFFF, surface:getPixel(x: 50, y: 50));
		# Visible layer red rect inside document (clear of the top-left handle at 20,20)
		Assert:areEqualInt(0xFFFF0000, surface:getPixel(x: 27, y: 27));
		# Clipped out-of-bounds draw does not bleed outside document
		Assert:isTrue(surface:getPixel(x: 115, y: 25) != 0xFFFF0000);
		# Drop shadow darkens pixels just below the document bottom edge
		local Int is belowEdge: surface:getPixel(x: 50, y: 92);
		Assert:isTrue(((belowEdge >> 16) & 255) < 0xEE);
		# Top-left handle center at (20, 20) uses blended button fill (0xFFD2D2D2 on light theme)
		Assert:areEqualInt(0xFFD2D2D2, surface:getPixel(x: 20, y: 20));

		# Pointer event translates screen coords (25, 25) -> document coords (15, 15)
		local Boolean is handled: view:onHandleEvent(
			ev: InputEvent:PointerButton(button: MouseButton:LEFT:value(), pressed: true, x: 25, y: 25)
		);
		Assert:isTrue(handled);
		Assert:areEqualInt(15, gotDownX);
		Assert:areEqualInt(15, gotDownY);

		# Touchpad PointerPinch dispatches to onPinch
		Assert:isTrue(view:onHandleEvent(ev: InputEvent:PointerPinch(phase: 0, scalePermille: 1000, dx: 0, dy: 0)));
		Assert:isTrue(view:onHandleEvent(ev: InputEvent:PointerPinch(phase: 1, scalePermille: 1250, dx: 2, dy: -1)));
		Assert:areEqualInt(1, gotPinchPhase);
		Assert:areEqualInt(1250, gotPinchScale);
		Assert:isTrue(view:onHandleEvent(ev: InputEvent:PointerPinch(phase: 2, scalePermille: 1000, dx: 0, dy: 0)));

		# Touchscreen 1-finger pan + 2-finger pinch via TouchDown/Motion/Up
		Assert:isTrue(view:onHandleEvent(ev: InputEvent:TouchDown(id: 1, x: 30, y: 30)));
		Assert:isTrue(view:onHandleEvent(ev: InputEvent:TouchMotion(id: 1, x: 42, y: 30)));
		Assert:areEqualInt(12, gotPanDx);
		Assert:isTrue(view:onHandleEvent(ev: InputEvent:TouchDown(id: 2, x: 52, y: 30)));
		Assert:areEqualInt(0, gotPinchPhase);
		Assert:isTrue(view:onHandleEvent(ev: InputEvent:TouchMotion(id: 2, x: 62, y: 30)));
		Assert:areEqualInt(1, gotPinchPhase);
		Assert:areEqualInt(2000, gotPinchScale);
		Assert:isTrue(view:onHandleEvent(ev: InputEvent:TouchUp(id: 2)));
		Assert:areEqualInt(2, gotPinchPhase);
		Assert:isTrue(view:onHandleEvent(ev: InputEvent:TouchUp(id: 1)));
	}

	Function is testOverlayPrimitives(){
		Assert:areEqualInt(30, CanvasOverlayPrimitives:docToScreenX(ox: 10, x: 10, zoom: 2.0));
		Assert:areEqualInt(45, CanvasOverlayPrimitives:docToScreenY(oy: 5, y: 20, zoom: 2.0));
		Assert:areEqualInt(1, CanvasOverlayPrimitives:docToScreenDim(d: 1, zoom: 0.2));
		Assert:areEqualInt(40, CanvasOverlayPrimitives:docToScreenDim(d: 20, zoom: 2.0));
		Assert:areEqualInt(3, CanvasOverlayPrimitives:embossedLinePx(scale: 0.5));
		Assert:areEqualInt(3, CanvasOverlayPrimitives:embossedLinePx(scale: 1.0));
		Assert:areEqualInt(4, CanvasOverlayPrimitives:embossedLinePx(scale: 3.0));

		local Theme is theme: ();
		theme:applyPreset(preset: ThemePreset:LIGHT);
		local PixelCanvas is px: (width: 140, height: 140);
		local DrawContext is ctx: (canvas: px);
		CanvasOverlayPrimitives:paintBoundaryRect(
			ctx: ctx, ox: 10, oy: 10, x: 5, y: 5, w: 20, h: 20, zoom: 2.0,
			theme: theme, scale: 1.0, fillColor: 0x443898FF
		);
		CanvasOverlayPrimitives:paintBoundaryEllipse(
			ctx: ctx, ox: 10, oy: 10, x: 10, y: 10, w: 16, h: 16, zoom: 2.0,
			theme: theme, scale: 1.0, fillColor: 0
		);
		CanvasOverlayPrimitives:paintSelectionBox(
			ctx: ctx, ox: 10, oy: 10, x: 5, y: 5, w: 20, h: 20, zoom: 2.0,
			theme: theme, scale: 1.0
		);
		# Top-left handle center at (20, 20) should be non-zero (themed surface fill)
		Assert:isTrue(px:getPixel(x: 20, y: 20) != 0);

		# Verify all OverlayHandleKind variants render without error on dark theme
		local Theme is dark: ();
		dark:applyPreset(preset: ThemePreset:DARK);
		local PixelCanvas is hpx: (width: 200, height: 120);
		local DrawContext is hctx: (canvas: hpx);
		local Array of OverlayHandleKind is kinds: Array([
			OverlayHandleKind:SQUARE,
			OverlayHandleKind:CIRCLE,
			OverlayHandleKind:SPIKE,
			OverlayHandleKind:CORNER_TL,
			OverlayHandleKind:CORNER_TR,
			OverlayHandleKind:CORNER_BL,
			OverlayHandleKind:CORNER_BR,
			OverlayHandleKind:CORNER_T,
			OverlayHandleKind:CORNER_B,
			OverlayHandleKind:CORNER_L,
			OverlayHandleKind:CORNER_R,
			OverlayHandleKind:CURVE_TL,
			OverlayHandleKind:CURVE_TR,
			OverlayHandleKind:CURVE_BL,
			OverlayHandleKind:CURVE_BR,
			OverlayHandleKind:CURVE_T,
			OverlayHandleKind:CURVE_B,
			OverlayHandleKind:CURVE_L,
			OverlayHandleKind:CURVE_R,
			OverlayHandleKind:TRIANGLE_TL,
			OverlayHandleKind:TRIANGLE_TR,
			OverlayHandleKind:TRIANGLE_BL,
			OverlayHandleKind:TRIANGLE_BR,
			OverlayHandleKind:TRIANGLE_T,
			OverlayHandleKind:TRIANGLE_B,
			OverlayHandleKind:TRIANGLE_L,
			OverlayHandleKind:TRIANGLE_R
		]);
		local Int is k: 0;
		while { k < kinds:length() } {
			local Int is hx: 16 + (k % 9) * 20;
			local Int is hy: 18 + (k / 9) * 32;
			CanvasOverlayPrimitives:paintHandle(
				ctx: hctx, hx: hx, hy: hy, kind: kinds:get(index: k), theme: dark, scale: 1.5, radius: 5
			);
			local Boolean is anyLit: false;
			local Int is dy: -8;
			while { dy <= 8 && !anyLit } {
				local Int is dx: -8;
				while { dx <= 8 && !anyLit } {
					if { hpx:getPixel(x: hx + dx, y: hy + dy) != 0 } then { anyLit: true; }
					dx: dx + 1;
				}
				dy: dy + 1;
			}
			Assert:isTrue(anyLit);
			k: k + 1;
		}
	}

	Function is testCanvasViewThreadedStagesAndStablePainting(){
		local CanvasView is defaults: ();
		Assert:isFalse(defaults:threadedBackground);
		Assert:isTrue(defaults:threadedLayers);
		Assert:isFalse(defaults:threadedOverlay);
		Assert:isTrue(defaults:stablePainting);
		defaults:onDispose();

		local |Int| is lockCount: 0;
		local |Int| is unlockCount: 0;
		local CanvasLayer is layerA: (
			name: 'A',
			visible: true,
			onPaint: local Function(DrawContext is ctx, Int is ox, Int is oy, Int is _w, Int is _h){
				ctx:fillRect(x: ox + 4, y: oy + 4, w: 30, h: 30, color: 0xFF00FF00);
			}
		);
		local CanvasLayer is layerB: (
			name: 'B',
			visible: true,
			onPaint: local Function(DrawContext is ctx, Int is ox, Int is oy, Int is _w, Int is _h){
				ctx:fillRect(x: ox + 12, y: oy + 12, w: 12, h: 12, color: 0xFF0000FF);
			}
		);
		local CanvasOverlay is ov: (
			visible: true,
			onPaint: local Function(DrawContext is ctx, Int is ox, Int is oy, Int is _w, Int is _h, Float is _z){
				ctx:fillRect(x: ox + 40, y: oy + 40, w: 8, h: 8, color: 0xFFFF00FF);
			}
		);

		local CanvasView is view: (
			docWidth: 64,
			docHeight: 64,
			padPx: 8,
			threadedBackground: true,
			threadedLayers: true,
			threadedOverlay: true,
			stablePainting: true,
			background: CanvasBackground(fillColor: 0xFFFFFFFF, borderThickness: 0),
			layers: Array([layerA as ICanvasLayer, layerB as ICanvasLayer]),
			overlays: Array([ov as ICanvasOverlay]),
			onLockRenderState: local Function(){ lockCount:add(delta: 1); },
			onUnlockRenderState: local Function(){ unlockCount:add(delta: 1); }
		);
		view:bounds: Rect(x: 0, y: 0, width: 80, height: 80);
		local PixelCanvas is surface: (width: 80, height: 80);
		local DrawContext is ctx: (canvas: surface);
		view:onPaint(ctx: ctx);

		Assert:areEqualInt(4, lockCount:get());
		Assert:areEqualInt(4, unlockCount:get());
		Assert:areEqualInt(0xFFFFFFFF, surface:getPixel(x: 8, y: 8));
		Assert:areEqualInt(0xFF00FF00, surface:getPixel(x: 13, y: 13));
		Assert:areEqualInt(0xFF0000FF, surface:getPixel(x: 22, y: 22));
		Assert:areEqualInt(0xFFFF00FF, surface:getPixel(x: 50, y: 50));

		# stablePainting: false skips lock callbacks
		view:stablePainting: false;
		view:docRev: 1;
		view:onPaint(ctx: ctx);
		Assert:areEqualInt(4, lockCount:get());
		Assert:areEqualInt(4, unlockCount:get());
		view:onDispose();

		# Inside an active ThreadScope, persistent async workers render and signal stepAnimations
		ThreadScope:open(
			onError: local Function of Boolean(SpecError is _e){ return false; },
			body: local Function(ThreadScope is _scope){
				local CanvasView is asyncView: (
					docWidth: 40,
					docHeight: 40,
					padPx: 0,
					threadedLayers: true,
					background: CanvasBackground(fillColor: 0xFFFFFFFF, borderThickness: 0),
					layers: Array([
						CanvasLayer(
							name: 'Async',
							visible: true,
							onPaint: local Function(DrawContext is lctx, Int is lox, Int is loy, Int is _lw, Int is _lh){
								lctx:fillRect(x: lox + 5, y: loy + 5, w: 10, h: 10, color: 0xFF112233);
							}
						) as ICanvasLayer
					])
				);
				asyncView:bounds: Rect(x: 0, y: 0, width: 40, height: 40);
				local PixelCanvas is asyncSurf: (width: 40, height: 40);
				local DrawContext is asyncCtx: (canvas: asyncSurf);
				asyncView:onPaint(ctx: asyncCtx);
				local Int is tries: 0;
				while { !asyncView:stepAnimations(nowMs: 0) && tries < 200 } {
					Time:sleepMs(ms: 2);
					tries: tries + 1;
				}
				asyncView:onPaint(ctx: asyncCtx);
				Assert:areEqualInt(0xFF112233, asyncSurf:getPixel(x: 10, y: 10));
				asyncView:onDispose();
			}
		);
	}
}
