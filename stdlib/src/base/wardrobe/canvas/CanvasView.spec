#! Package base:wardrobe:canvas
#! Reusable interactive 2D canvas [Node] composed of background, layers, and overlays.

## Reusable 2D [Node] rendering [ICanvasBackground], [ICanvasLayer]s, and interactive [ICanvasOverlay]s.
Class of Node is CanvasView{
	replace [String] is namespace: ['base', 'wardrobe', 'canvas'];

	merge [[String]] is using: [
		['base', 'math', as Math()],
		['base', 'struct', Array],
		['base', 'signal', [IntEmitter, SignalBag]],
		['base', 'fiber', RenderQuality],
		['base', 'fabric', [DrawContext, PixelCanvas]],
		['base', 'suit', [InputEvent, MouseButton]],
		['base', 'suit', 'layout', [Constraints, Node, Rect, Size]],
		['base', 'wardrobe', 'canvas', [CanvasBackground, CanvasSurfaceSlot, ICanvasBackground, ICanvasLayer, ICanvasOverlay]]
	];

	Int is docWidth: 800;
	Int is docHeight: 600;
	Float is zoom: 1.0;
	Int is panX: 0;
	Int is panY: 0;
	RenderQuality is quality: RenderQuality:MEDIUM;
	Boolean is active: true;
	Int is padPx: 32;
	Boolean is clipLayers: true;
	Boolean is enableLayerCache: false;
	Boolean is threadedBackground: false;
	Boolean is threadedLayers: true;
	Boolean is applyLayerZoomVisual: true;
	Boolean is threadedOverlay: false;
	Boolean is stablePainting: true;
	Int is docRev: 0;
	ICanvasBackground is background: CanvasBackground();
	Array of ICanvasLayer is layers: Array();
	Array of ICanvasOverlay is overlays: Array();
	Function is onBeforePaint: local Function(){};
	Function is onLockRenderState: local Function(){};
	Function is onUnlockRenderState: local Function(){};
	Function is onViewportResize: local Function(Int is _w, Int is _h){};
	Function is onPanScrollAdjust: local Function(Int is _dx, Int is _dy){};
	Function of Boolean is onPanDelta: local Function of Boolean (Int is _dx, Int is _dy){ return false; };
	Function of Boolean is onScroll: local Function of Boolean (Int is _axis, Int is _delta, Boolean is _precise){ return false; };
	Function of Boolean is onPinch: local Function of Boolean (Int is _phase, Int is _scale, Int is _dx, Int is _dy){ return false; };
	Function of Boolean is onFileDrop: local Function of Boolean (String is _path, Int is _docX, Int is _docY){ return false; };

	local SignalBag is bag: ();
	local Boolean is dragging: false;
	local Boolean is hasFocus: false;
	local Int is lastViewW: -1;
	local Int is lastViewH: -1;
	local Int is lastOverLeft: 0;
	local Int is lastOverTop: 0;
	local Int is lastDragX: 0;
	local Int is lastDragY: 0;
	local Int is touchCount: 0;
	local Int is t0Id: -1;
	local Int is t0X: 0;
	local Int is t0Y: 0;
	local Int is t1Id: -1;
	local Int is t1X: 0;
	local Int is t1Y: 0;
	local Float is pinchBaseDist: 0.0;
	local Int is pinchLastMidX: 0;
	local Int is pinchLastMidY: 0;
	local PixelCanvas is layerCache: (width: 0, height: 0);
	local PixelCanvas is shadowCache: (width: 0, height: 0);
	local Int is cachedShadowW: -1;
	local Int is cachedShadowH: -1;
	local Int is cachedDocRev: -1;
	local Int is cachedW: -1;
	local Int is cachedH: -1;
	local Float is cachedZoom: -1.0;
	local RenderQuality is cachedQuality: RenderQuality:MEDIUM;
	local |Boolean| is asyncFrameReady: false;
	local CanvasSurfaceSlot is bgSlot: ();
	local Boolean is hasBgSlot: false;
	local [CanvasSurfaceSlot] is layerSlots: [];
	local CanvasSurfaceSlot is overlaySlot: ();
	local Boolean is hasOverlaySlot: false;
	local Int is overlayTick: 0;

	## Initializes a [CanvasView], optionally subscribing to a [revision] emitter for repaint/relayout.
	replace Function is init(
		Int is docWidth: 800,
		Int is docHeight: 600,
		Float is zoom: 1.0,
		Int is panX: 0,
		Int is panY: 0,
		RenderQuality is quality: RenderQuality:MEDIUM,
		Boolean is active: true,
		Int is padPx: 32,
		Boolean is clipLayers: true,
		Boolean is threadedBackground: false,
		Boolean is threadedLayers: true,
		Boolean is applyLayerZoomVisual: true,
		Boolean is threadedOverlay: false,
		Boolean is stablePainting: true,
		ICanvasBackground is background: CanvasBackground(),
		Array of ICanvasLayer is layers: Array(),
		Array of ICanvasOverlay is overlays: Array(),
		IntEmitter is revision: (),
		Function is onBeforePaint: local Function(){},
		Function is onLockRenderState: local Function(){},
		Function is onUnlockRenderState: local Function(){},
		Function is onViewportResize: local Function(Int is _w, Int is _h){},
		Function of Boolean is onPanDelta: local Function of Boolean (Int is _dx, Int is _dy){ return false; },
		Function of Boolean is onScroll: local Function of Boolean (Int is _axis, Int is _delta, Boolean is _precise){ return false; },
		Function of Boolean is onPinch: local Function of Boolean (Int is _phase, Int is _scale, Int is _dx, Int is _dy){ return false; },
		Function of Boolean is onFileDrop: local Function of Boolean (String is _path, Int is _docX, Int is _docY){ return false; }
	){
		:docWidth: docWidth;
		:docHeight: docHeight;
		:zoom: if({ zoom > 0.05 }, { zoom }, { 1.0 });
		:panX: panX;
		:panY: panY;
		:quality: quality;
		:active: active;
		:padPx: padPx;
		:clipLayers: clipLayers;
		:threadedBackground: threadedBackground;
		:threadedLayers: threadedLayers;
		:applyLayerZoomVisual: applyLayerZoomVisual;
		:threadedOverlay: threadedOverlay;
		:stablePainting: stablePainting;
		:background: background;
		:layers: layers;
		:overlays: overlays;
		:onBeforePaint: onBeforePaint;
		:onLockRenderState: onLockRenderState;
		:onUnlockRenderState: onUnlockRenderState;
		:onViewportResize: onViewportResize;
		:onPanDelta: onPanDelta;
		:onScroll: onScroll;
		:onPinch: onPinch;
		:onFileDrop: onFileDrop;
		bag:track(slot: 'rev', emitter: revision, collector: revision:collect(onEmit: local Function(Int is _rev){
			markLayoutDirty();
			invalidate();
		}));
	}

	replace Function is onDispose(){
		bag:clear();
		disposeSlots();
	}

	replace Function of Boolean is stepAnimations(Int is nowMs){
		if { asyncFrameReady:get() } then {
			asyncFrameReady:set(value: false);
			invalidate();
			return true;
		}
		return false;
	}

	replace Function of Size is onMeasure(Constraints is c){
		local Function() is syncCb: onBeforePaint;
		syncCb();
		local Int is pad: padPx * 2;
		local Int is sw: scaledDim(raw: docWidth);
		local Int is sh: scaledDim(raw: docHeight);
		local Int is needW: sw + pad;
		local Int is needH: sh + pad;
		local Int is overLeft: 0;
		local Int is overTop: 0;
		if { lastViewW > 0 && panX != 0 } then {
			local Int is halfPadX: (lastViewW - sw) / 2;
			local Int is baseLeft: if({ halfPadX > padPx }, { halfPadX }, { padPx });
			local Int is docLeft: baseLeft + panX;
			local Int is docRight: docLeft + sw;
			overLeft: if({ docLeft < 0 }, { -docLeft }, { 0 });
			local Int is overRight: if({ docRight > lastViewW }, { docRight - lastViewW }, { 0 });
			if { overLeft > 0 || overRight > 0 } then {
				local Int is panNeedW: lastViewW + overLeft + overRight;
				if { panNeedW > needW } then { needW: panNeedW; }
			}
		}
		if { lastViewH > 0 && panY != 0 } then {
			local Int is halfPadY: (lastViewH - sh) / 2;
			local Int is baseTop: if({ halfPadY > padPx }, { halfPadY }, { padPx });
			local Int is docTop: baseTop + panY;
			local Int is docBottom: docTop + sh;
			overTop: if({ docTop < 0 }, { -docTop }, { 0 });
			local Int is overBottom: if({ docBottom > lastViewH }, { docBottom - lastViewH }, { 0 });
			if { overTop > 0 || overBottom > 0 } then {
				local Int is panNeedH: lastViewH + overTop + overBottom;
				if { panNeedH > needH } then { needH: panNeedH; }
			}
		}
		local Int is dLeft: overLeft - lastOverLeft;
		local Int is dTop: overTop - lastOverTop;
		if { dLeft != 0 || dTop != 0 } then {
			lastOverLeft: overLeft;
			lastOverTop: overTop;
			local Function(Int, Int) is adjCb: onPanScrollAdjust;
			adjCb(dLeft, dTop);
		}
		local Int is w: if({ needW > c:minW }, { needW }, { c:minW });
		local Int is h: if({ needH > c:minH }, { needH }, { c:minH });
		if { c:maxW > 0 && w > c:maxW && needW <= c:maxW } then { w: c:maxW; }
		if { c:maxH > 0 && h > c:maxH && needH <= c:maxH } then { h: c:maxH; }
		return Size(width: w, height: h);
	}

	replace Function is onPaint(DrawContext is ctx){
		local Function() is syncCb: onBeforePaint;
		syncCb();
		local Int is vw: bounds:width;
		local Int is vh: bounds:height;
		local Rect is pb: parentBounds();
		if { pb:width > 0 && pb:height > 0 } then {
			vw: pb:width;
			vh: pb:height;
		}
		if { vw > 0 && vh > 0 && (vw != lastViewW || vh != lastViewH) } then {
			lastViewW: vw;
			lastViewH: vh;
			local Function(Int, Int) is resizeCb: onViewportResize;
			resizeCb(lastViewW, lastViewH);
		}
		if { !active || docWidth <= 0 || docHeight <= 0 } then { return; }

		asyncFrameReady:set(value: false);
		local Int is ox: originX();
		local Int is oy: originY();
		local Int is sw: scaledDim(raw: docWidth);
		local Int is sh: scaledDim(raw: docHeight);
		local Float is z: effZoom();
		local Boolean is canBuffer: sw > 0 && sh > 0 && sw * sh <= 16777216;
		if { canBuffer } then {
			paintDropShadowCached(ctx: ctx, ox: ox, oy: oy, sw: sw, sh: sh);
		} else {
			ctx:drawShadow(
				x: ox, y: oy, w: sw, h: sh, radius: 0,
				offsetX: 0, offsetY: 3, blurRadius: 10, color: 0x55000000, spread: 0
			);
		}
		if { !threadedBackground && !threadedLayers && enableLayerCache && canBuffer } then {
			paintCombinedLayerCache(ctx: ctx, ox: ox, oy: oy, sw: sw, sh: sh, z: z);
		} else {
			paintBackgroundStage(ctx: ctx, ox: ox, oy: oy, sw: sw, sh: sh, z: z, canBuffer: canBuffer);
			paintLayersStage(ctx: ctx, ox: ox, oy: oy, sw: sw, sh: sh, z: z, canBuffer: canBuffer);
		}
		paintOverlaysStage(ctx: ctx, ox: ox, oy: oy, sw: sw, sh: sh, z: z, canBuffer: canBuffer);
	}

	local Function is disposeSlots(){
		if { hasBgSlot } then {
			bgSlot:dispose();
			hasBgSlot: false;
		}
		local Int is i: 0;
		while { i < layerSlots:length() } {
			layerSlots:get(index: i, default: CanvasSurfaceSlot()):dispose();
			i: i + 1;
		}
		layerSlots:clear();
		if { hasOverlaySlot } then {
			overlaySlot:dispose();
			hasOverlaySlot: false;
		}
	}

	local Function of CanvasSurfaceSlot is createSlot(
		Function is paintCb,
		Boolean is applyZoomVisual: true
	){
		return CanvasSurfaceSlot(
			paintCb: paintCb,
			lockCb: local Function(){
				local Function() is lockFn: onLockRenderState;
				lockFn();
			},
			unlockCb: local Function(){
				local Function() is unlockFn: onUnlockRenderState;
				unlockFn();
			},
			readyCb: local Function(){
				asyncFrameReady:set(value: true);
			},
			applyZoomVisual: applyZoomVisual
		);
	}

	local Function is paintDropShadowCached(DrawContext is ctx, Int is ox, Int is oy, Int is sw, Int is sh){
		local Int is padS: 14;
		if { cachedShadowW != sw || cachedShadowH != sh } then {
			local Int is sW: sw + padS * 2;
			local Int is sH: sh + padS * 2;
			if { shadowCache:width != sW || shadowCache:height != sH } then {
				shadowCache: PixelCanvas(width: sW, height: sH);
			}
			local DrawContext is sCtx: (canvas: shadowCache);
			sCtx:clearTransparent();
			sCtx:drawShadow(
				x: padS, y: padS, w: sw, h: sh, radius: 0,
				offsetX: 0, offsetY: 3, blurRadius: 10, color: 0x55000000, spread: 0
			);
			cachedShadowW: sw;
			cachedShadowH: sh;
		}
		ctx:blitArgb(dstX: ox - padS, dstY: oy - padS, srcAddr: shadowCache:pixelsAddr(), srcW: shadowCache:width, srcH: shadowCache:height);
	}

	local Function is paintCombinedLayerCache(DrawContext is ctx, Int is ox, Int is oy, Int is sw, Int is sh, Float is z){
		local Boolean is dirty: (
			layerCache:width != sw || layerCache:height != sh ||
			cachedDocRev != docRev || cachedW != sw || cachedH != sh ||
			cachedZoom != z || cachedQuality != quality
		);
		if { dirty } then {
			if { layerCache:width != sw || layerCache:height != sh } then {
				layerCache: PixelCanvas(width: sw, height: sh);
			}
			local DrawContext is cCtx: (canvas: layerCache);
			cCtx:clearTransparent();
			cCtx:quality: quality;
			if { z != 1.0 } then {
				cCtx:pushVisual(scaleX: z, scaleY: z, anchorX: 0.0, anchorY: 0.0);
			}
			background:paint(ctx: cCtx, ox: 0, oy: 0, width: docWidth, height: docHeight);
			paintLayers(ctx: cCtx, ox: 0, oy: 0, clipW: docWidth, clipH: docHeight);
			if { z != 1.0 } then {
				cCtx:popVisual();
			}
			cachedDocRev: docRev;
			cachedW: sw;
			cachedH: sh;
			cachedZoom: z;
			cachedQuality: quality;
		}
		ctx:blitArgb(dstX: ox, dstY: oy, srcAddr: layerCache:pixelsAddr(), srcW: sw, srcH: sh);
	}

	local Function is paintBackgroundStage(DrawContext is ctx, Int is ox, Int is oy, Int is sw, Int is sh, Float is z, Boolean is canBuffer){
		if { threadedBackground && canBuffer } then {
			if { !hasBgSlot } then {
				bgSlot: createSlot(paintCb: local Function(DrawContext is bCtx, Int is box, Int is boy, Int is bw, Int is bh, Float is _bz){
					background:paint(ctx: bCtx, ox: box, oy: boy, width: bw, height: bh);
				});
				hasBgSlot: true;
			}
			bgSlot:requestRender(
				w: sw, h: sh, ox: 0, oy: 0, docW: docWidth, docH: docHeight,
				zoom: z, docRev: docRev, quality: quality, stable: stablePainting
			);
			bgSlot:blitTo(ctx: ctx, dstX: ox, dstY: oy);
			return;
		}
		local RenderQuality is prevQ: ctx:quality;
		ctx:quality: quality;
		if { z != 1.0 } then {
			ctx:pushVisual(scaleX: z, scaleY: z, anchorX: ox as Float, anchorY: oy as Float);
		}
		background:paint(ctx: ctx, ox: ox, oy: oy, width: docWidth, height: docHeight);
		if { z != 1.0 } then {
			ctx:popVisual();
		}
		ctx:quality: prevQ;
	}

	local Function is syncLayerSlots(){
		while { layerSlots:length() > layers:length() } {
			local Int is lastIdx: layerSlots:length() - 1;
			layerSlots:get(index: lastIdx, default: CanvasSurfaceSlot()):dispose();
			layerSlots:pop();
		}
		while { layerSlots:length() < layers:length() } {
			local Int is idx: layerSlots:length();
			layerSlots:push(item: createSlot(paintCb: local Function(DrawContext is lCtx, Int is lox, Int is loy, Int is lw, Int is lh, Float is _lz){
				if { idx < layers:length() } then {
					local ICanvasLayer is layer: layers:get(index: idx);
					if { layer:isVisible() } then {
						layer:paint(ctx: lCtx, ox: lox, oy: loy, width: lw, height: lh);
					}
				}
			}, applyZoomVisual: applyLayerZoomVisual));
		}
	}

	local Function is paintLayersStage(DrawContext is ctx, Int is ox, Int is oy, Int is sw, Int is sh, Float is z, Boolean is canBuffer){
		if { threadedLayers && canBuffer } then {
			syncLayerSlots();
			if { clipLayers } then {
				ctx:setClip(x: ox, y: oy, w: sw, h: sh);
			}
			local Int is i: 0;
			while { i < layers:length() } {
				local ICanvasLayer is layer: layers:get(index: i);
				if { layer:isVisible() } then {
					local CanvasSurfaceSlot is slot: layerSlots:get(index: i, default: CanvasSurfaceSlot());
					slot:requestRender(
						w: sw, h: sh, ox: 0, oy: 0, docW: docWidth, docH: docHeight,
						zoom: z, docRev: docRev, quality: quality, stable: stablePainting
					);
					slot:blitTo(ctx: ctx, dstX: ox, dstY: oy);
				}
				i: i + 1;
			}
			if { clipLayers } then {
				ctx:clearClip();
			}
			return;
		}
		local RenderQuality is prevQ: ctx:quality;
		ctx:quality: quality;
		local Boolean is pushVis: applyLayerZoomVisual && z != 1.0;
		if { pushVis } then {
			ctx:pushVisual(scaleX: z, scaleY: z, anchorX: ox as Float, anchorY: oy as Float);
		}
		paintLayers(
			ctx: ctx, ox: ox, oy: oy,
			clipW: if({ applyLayerZoomVisual }, { docWidth }, { sw }),
			clipH: if({ applyLayerZoomVisual }, { docHeight }, { sh })
		);
		if { pushVis } then {
			ctx:popVisual();
		}
		ctx:quality: prevQ;
	}

	local Function is paintOverlaysStage(DrawContext is ctx, Int is ox, Int is oy, Int is sw, Int is sh, Float is z, Boolean is canBuffer){
		if { threadedOverlay && canBuffer } then {
			local Int is overPad: 16;
			if { !hasOverlaySlot } then {
				overlaySlot: createSlot(
					paintCb: local Function(DrawContext is oCtx, Int is oox, Int is ooy, Int is _ow, Int is _oh, Float is oz){
						paintOverlays(ctx: oCtx, ox: oox, oy: ooy, zoom: oz);
					},
					applyZoomVisual: false
				);
				hasOverlaySlot: true;
			}
			overlayTick: overlayTick + 1;
			overlaySlot:requestRender(
				w: sw + overPad * 2, h: sh + overPad * 2,
				ox: overPad, oy: overPad,
				docW: docWidth, docH: docHeight,
				zoom: z, docRev: overlayTick, quality: quality, stable: stablePainting
			);
			overlaySlot:blitTo(ctx: ctx, dstX: ox - overPad, dstY: oy - overPad);
			return;
		}
		paintOverlays(ctx: ctx, ox: ox, oy: oy, zoom: z);
	}

	local Function is paintLayers(DrawContext is ctx, Int is ox, Int is oy, Int is clipW, Int is clipH){
		if { clipLayers } then {
			ctx:setClip(x: ox, y: oy, w: clipW, h: clipH);
		}
		local Int is i: 0;
		while { i < layers:length() } {
			local ICanvasLayer is layer: layers:get(index: i);
			if { layer:isVisible() } then {
				layer:paint(ctx: ctx, ox: ox, oy: oy, width: docWidth, height: docHeight);
			}
			i: i + 1;
		}
		if { clipLayers } then {
			ctx:clearClip();
		}
	}

	local Function is paintOverlays(DrawContext is ctx, Int is ox, Int is oy, Float is zoom){
		local Int is i: 0;
		while { i < overlays:length() } {
			overlays:get(index: i):paint(ctx: ctx, ox: ox, oy: oy, width: docWidth, height: docHeight, zoom: zoom);
			i: i + 1;
		}
	}

	replace Function of Boolean is onHandleEvent(InputEvent is ev){
		match ev when [
			InputEvent:PointerButton: { (Int is button, Boolean is pressed, Int is x, Int is y)
				if { pressed && !bounds:contains(px: x, py: y) } then {
					hasFocus: false;
					return false;
				}
				if { !active } then { return false; }
				if { button == MouseButton:LEFT:value() } then {
					local Int is docX: screenToDocX(sx: x);
					local Int is docY: screenToDocY(sy: y);
					if { pressed } then {
						hasFocus: true;
						dragging: true;
						lastDragX: x;
						lastDragY: y;
						return dispatchPointerDown(docX: docX, docY: docY);
					} else {
						dragging: false;
						return dispatchPointerUp(docX: docX, docY: docY);
					}
				}
				return false;
			},
			InputEvent:PointerMotion: { (Int is x, Int is y)
				if { !dragging || !active } then { return false; }
				local Int is dx: x - lastDragX;
				local Int is dy: y - lastDragY;
				lastDragX: x;
				lastDragY: y;
				local Function of Boolean (Int, Int) is panCb: onPanDelta;
				if { panCb(dx, dy) } then { return true; }
				return dispatchPointerMove(docX: screenToDocX(sx: x), docY: screenToDocY(sy: y));
			},
			InputEvent:PointerAxis: { (Int is axis, Int is delta, Boolean is precise)
				if { !active } then { return false; }
				if { Node:hasPointerPos() && !containsPoint(x: Node:lastPointerX(), y: Node:lastPointerY()) } then { return false; }
				local Function of Boolean (Int, Int, Boolean) is scrollCb: onScroll;
				return scrollCb(axis, delta, precise);
			},
			InputEvent:PointerPinch: { (Int is phase, Int is scalePermille, Int is dx, Int is dy)
				if { !active } then { return false; }
				if { Node:hasPointerPos() && !containsPoint(x: Node:lastPointerX(), y: Node:lastPointerY()) } then { return false; }
				local Function of Boolean (Int, Int, Int, Int) is pinchCb: onPinch;
				return pinchCb(phase, scalePermille, dx, dy);
			},
			InputEvent:TouchDown: { (Int is id, Int is x, Int is y)
				if { !active || !bounds:contains(px: x, py: y) } then { return false; }
				hasFocus: true;
				return handleTouchDown(id: id, x: x, y: y);
			},
			InputEvent:TouchMotion: { (Int is id, Int is x, Int is y)
				if { !active || touchCount <= 0 } then { return false; }
				return handleTouchMotion(id: id, x: x, y: y);
			},
			InputEvent:TouchUp: { (Int is id)
				return handleTouchUp(id: id);
			},
			InputEvent:TouchCancel: {
				return handleTouchCancel();
			},
			InputEvent:Key: { (Int is key, Boolean is pressed, Int is mods)
				if { !hasFocus } then { return false; }
				return dispatchKey(key: key, pressed: pressed, mods: mods);
			},
			InputEvent:TextChar: { (Int is codepoint, Int is mods)
				if { !hasFocus } then { return false; }
				return dispatchText(codepoint: codepoint, mods: mods);
			},
			InputEvent:FileDrop: { (String is path, Int is x, Int is y)
				if { !active || !bounds:contains(px: x, py: y) } then { return false; }
				local Function of Boolean (String, Int, Int) is dropCb: onFileDrop;
				return dropCb(path, screenToDocX(sx: x), screenToDocY(sy: y));
			},
			else: { return false; }
		]
	}

	local Function of Float is touchDist(){
		local Float is dx: (t1X - t0X) as Float;
		local Float is dy: (t1Y - t0Y) as Float;
		return Math:sqrt(value: dx * dx + dy * dy);
	}

	local Function of Boolean is handleTouchDown(Int is id, Int is x, Int is y){
		if { touchCount == 0 } then {
			touchCount: 1;
			t0Id: id;
			t0X: x;
			t0Y: y;
			return true;
		}
		if { touchCount == 1 && id != t0Id } then {
			touchCount: 2;
			t1Id: id;
			t1X: x;
			t1Y: y;
			pinchBaseDist: touchDist();
			if { pinchBaseDist < 1.0 } then { pinchBaseDist: 1.0; }
			pinchLastMidX: (t0X + t1X) / 2;
			pinchLastMidY: (t0Y + t1Y) / 2;
			local Function of Boolean (Int, Int, Int, Int) is pinchCb: onPinch;
			return pinchCb(0, 1000, 0, 0);
		}
		return false;
	}

	local Function of Boolean is handleTouchMotion(Int is id, Int is x, Int is y){
		if { touchCount == 1 && id == t0Id } then {
			local Int is dx: x - t0X;
			local Int is dy: y - t0Y;
			t0X: x;
			t0Y: y;
			local Function of Boolean (Int, Int) is panCb: onPanDelta;
			return panCb(dx, dy);
		}
		if { touchCount == 2 } then {
			if { id == t0Id } then {
				t0X: x;
				t0Y: y;
			} else if { id == t1Id } then {
				t1X: x;
				t1Y: y;
			} else {
				return false;
			}
			local Int is midX: (t0X + t1X) / 2;
			local Int is midY: (t0Y + t1Y) / 2;
			local Int is dx: midX - pinchLastMidX;
			local Int is dy: midY - pinchLastMidY;
			pinchLastMidX: midX;
			pinchLastMidY: midY;
			local Float is dist: touchDist();
			local Int is permille: ((dist / pinchBaseDist) * 1000.0 + 0.5) as Int;
			local Function of Boolean (Int, Int, Int, Int) is pinchCb: onPinch;
			return pinchCb(1, permille, dx, dy);
		}
		return false;
	}

	local Function of Boolean is handleTouchUp(Int is id){
		if { touchCount == 2 && (id == t0Id || id == t1Id) } then {
			if { id == t0Id } then {
				t0Id: t1Id;
				t0X: t1X;
				t0Y: t1Y;
			}
			t1Id: -1;
			touchCount: 1;
			local Function of Boolean (Int, Int, Int, Int) is pinchCb: onPinch;
			return pinchCb(2, 1000, 0, 0);
		}
		if { touchCount == 1 && id == t0Id } then {
			t0Id: -1;
			touchCount: 0;
			return true;
		}
		return false;
	}

	local Function of Boolean is handleTouchCancel(){
		local Int is prevCount: touchCount;
		touchCount: 0;
		t0Id: -1;
		t1Id: -1;
		if { prevCount == 2 } then {
			local Function of Boolean (Int, Int, Int, Int) is pinchCb: onPinch;
			return pinchCb(2, 1000, 0, 0);
		}
		return prevCount > 0;
	}

	local Function of Boolean is dispatchPointerDown(Int is docX, Int is docY){
		local Int is i: overlays:length() - 1;
		while { i >= 0 } {
			if { overlays:get(index: i):onPointerDown(docX: docX, docY: docY) } then { return true; }
			i: i - 1;
		}
		return false;
	}

	local Function of Boolean is dispatchPointerMove(Int is docX, Int is docY){
		local Int is i: overlays:length() - 1;
		while { i >= 0 } {
			if { overlays:get(index: i):onPointerMove(docX: docX, docY: docY) } then { return true; }
			i: i - 1;
		}
		return false;
	}

	local Function of Boolean is dispatchPointerUp(Int is docX, Int is docY){
		local Int is i: overlays:length() - 1;
		while { i >= 0 } {
			if { overlays:get(index: i):onPointerUp(docX: docX, docY: docY) } then { return true; }
			i: i - 1;
		}
		return false;
	}

	local Function of Boolean is dispatchKey(Int is key, Boolean is pressed, Int is mods){
		local Int is i: overlays:length() - 1;
		while { i >= 0 } {
			if { overlays:get(index: i):onKey(key: key, pressed: pressed, mods: mods) } then { return true; }
			i: i - 1;
		}
		return false;
	}

	local Function of Boolean is dispatchText(Int is codepoint, Int is mods){
		local Int is i: overlays:length() - 1;
		while { i >= 0 } {
			if { overlays:get(index: i):onText(codepoint: codepoint, mods: mods) } then { return true; }
			i: i - 1;
		}
		return false;
	}

	local Function of Float is effZoom(){
		return if({ zoom > 0.05 }, { zoom }, { 1.0 });
	}

	local Function of Int is scaledDim(Int is raw){
		local Int is v: ((raw as Float) * effZoom() + 0.5) as Int;
		return if({ v < 1 }, { 1 }, { v });
	}

	local Function of Int is screenToDocX(Int is sx){
		return (((sx - originX()) as Float) / effZoom()) as Int;
	}

	local Function of Int is screenToDocY(Int is sy){
		return (((sy - originY()) as Float) / effZoom()) as Int;
	}

	## Returns the document top-left X coordinate in screen pixels.
	Function of Int is originX(){
		local Int is refW: if({ lastViewW > 0 }, { lastViewW }, { bounds:width });
		local Int is halfPad: (refW - scaledDim(raw: docWidth)) / 2;
		local Int is pad: if({ halfPad > padPx }, { halfPad }, { padPx });
		return bounds:x + pad + panX + lastOverLeft;
	}

	## Returns the document top-left Y coordinate in screen pixels.
	Function of Int is originY(){
		local Int is refH: if({ lastViewH > 0 }, { lastViewH }, { bounds:height });
		local Int is halfPad: (refH - scaledDim(raw: docHeight)) / 2;
		local Int is pad: if({ halfPad > padPx }, { halfPad }, { padPx });
		return bounds:y + pad + panY + lastOverTop;
	}
}
