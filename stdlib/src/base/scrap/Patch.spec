#! Package base:scrap
#! Lightweight layout-sized, always-async custom drawing [Node] sharing the [PixelCanvas] + [DrawContext] backend.

## Renders bespoke graphics into a cached [PixelCanvas] off-thread via [PatchWorkerPool],
## supporting normal layout sizing, blit-time tinting, optional fade-in, and an opt-in loading first-pass.
Class of Node is Patch{
	replace [String] is namespace: ['base', 'scrap'];

	merge [[String]] is using: [
		['base', 'fabric', [DrawContext, PatchJob, PatchResult, PatchWorkerPool, PixelCanvas]],
		['base', 'signal', BoolEmitter],
		['base', 'suit', 'layout', [Constraints, Node, Size]],
		['base', 'sys', as Time()]
	];

	held Int is FADE_DURATION_MS: 160;

	Float is widthPt: -1.0;
	Float is heightPt: -1.0;
	Float is minWidthPt: 0.0;
	Float is minHeightPt: 0.0;
	Float is aspectRatio: 0.0;
	Int is opacity: 255;
	Boolean is useTint: false;
	Int is tintColor: 0;
	Boolean is fadeIn: false;
	Int is revision: 0;
	Function is onDraw: local Function(DrawContext is _ctx, Int is _w, Int is _h, Float is _sf){};
	Function is onDrawLoading: local Function(DrawContext is _ctx, Int is _w, Int is _h, Float is _sf){};
	Boolean is hasLoadingDraw: false;
	Boolean is isLoading: false;
	BoolEmitter is loadingEmitter: (initial: false);

	local Int is patchId: 0;
	local Int is renderSeq: 0;
	local Int is queuedW: -1;
	local Int is queuedH: -1;
	local Float is queuedSf: -1.0;
	local Int is queuedRev: -1;
	local Boolean is hasQueued: false;
	local PixelCanvas is front: (width: 0, height: 0);
	local Boolean is hasFrame: false;
	local Boolean is awaitingFirstFrame: false;
	local Int is fadeStartMs: -1;

	## Initializes a [Patch] widget with layout sizing, tinting, fade-in, and async draw callbacks.
	replace Function is init(
		Float is widthPt: -1.0,
		Float is heightPt: -1.0,
		Float is minWidthPt: 0.0,
		Float is minHeightPt: 0.0,
		Float is aspectRatio: 0.0,
		Int is opacity: 255,
		Boolean is useTint: false,
		Int is tintColor: 0,
		Boolean is fadeIn: false,
		Int is revision: 0,
		Boolean is pointerTransparent: false,
		String is tooltip: '',
		Function is onDraw: local Function(DrawContext is _ctx, Int is _w, Int is _h, Float is _sf){},
		Function is onDrawLoading: local Function(DrawContext is _ctx, Int is _w, Int is _h, Float is _sf){},
		Boolean is hasLoadingDraw: false
	){
		:widthPt: widthPt;
		:heightPt: heightPt;
		:minWidthPt: minWidthPt;
		:minHeightPt: minHeightPt;
		:aspectRatio: aspectRatio;
		:opacity: opacity;
		:useTint: useTint;
		:tintColor: tintColor;
		:fadeIn: fadeIn;
		:revision: revision;
		:pointerTransparent: pointerTransparent;
		:tooltip: tooltip;
		:onDraw: onDraw;
		:onDrawLoading: onDrawLoading;
		:hasLoadingDraw: hasLoadingDraw;
		patchId: PatchWorkerPool:shared:allocateId();
	}

	## Invalidates the cached buffer and requests a fresh asynchronous render on the next paint.
	Function is markDirty(){
		revision: revision + 1;
		hasQueued: false;
		invalidate();
	}

	## Sets an opt-in loading first-pass renderer drawn while the async [onDraw] job is pending and no frame exists.
	Function is setLoadingDrawer(Function is drawer){
		onDrawLoading: drawer;
		hasLoadingDraw: true;
	}

	## Cancels any pending render, discards cached worker output, and frees the backing [PixelCanvas].
	replace Function is onDispose(){
		renderSeq: renderSeq + 1;
		if { patchId > 0 } then {
			PatchWorkerPool:shared:discardPatch(patchId: patchId);
		}
		if { hasFrame } then {
			front:dispose();
			front: PixelCanvas(width: 0, height: 0);
			hasFrame: false;
		}
		hasQueued: false;
		isLoading: false;
		loadingEmitter:emit(value: false);
	}

	replace Function of Size is onMeasure(Constraints is c){
		local Float is uiSf: activeTheme:sizes:uiScaleFactor;
		local Int is minW: px(pt: minWidthPt * uiSf);
		local Int is minH: px(pt: minHeightPt * uiSf);
		local Int is w: if({ widthPt >= 0.0 }, { px(pt: widthPt * uiSf) }, {
			if({ c:isBoundedW() }, { c:maxW }, { minW })
		});
		local Int is h: if({ heightPt >= 0.0 }, { px(pt: heightPt * uiSf) }, {
			if({ c:isBoundedH() }, { c:maxH }, { minH })
		});
		if { aspectRatio > 0.0 } then {
			if { widthPt < 0.0 && heightPt >= 0.0 } then {
				w: ((h as Float) * aspectRatio + 0.5) as Int;
			} else if { heightPt < 0.0 && widthPt >= 0.0 } then {
				h: ((w as Float) / aspectRatio + 0.5) as Int;
			}
		}
		if { w < minW } then { w: minW; }
		if { h < minH } then { h: minH; }
		return Size(width: c:clampW(w: w), height: c:clampH(h: h));
	}

	local Function of Float is currentScale(){
		local Float is sf: activeScale:factor * activeTheme:sizes:uiScaleFactor;
		return if({ sf > 0.0 }, { sf }, { 1.0 });
	}

	local Function is consumeReadyBuffer(){
		if { patchId <= 0 } then { return; }
		local PatchResult is res: PatchWorkerPool:shared:takeResult(patchId: patchId);
		if { res:patchId <= 0 } then { return; }
		if { res:seq != renderSeq } then {
			res:canvas:dispose();
			return;
		}
		if { hasFrame } then {
			front:dispose();
		}
		front: res:canvas;
		hasFrame: front:width > 0 && front:height > 0;
		isLoading: false;
		loadingEmitter:emit(value: false);
		if { fadeIn && awaitingFirstFrame } then {
			awaitingFirstFrame: false;
			fadeStartMs: Time:monotonicMs();
		}
	}

	local Function is ensureRenderRequested(Int is w, Int is h, Float is sf){
		if { w <= 0 || h <= 0 } then { return; }
		if { hasQueued && queuedW == w && queuedH == h && queuedSf == sf && queuedRev == revision } then { return; }
		hasQueued: true;
		queuedW: w;
		queuedH: h;
		queuedSf: sf;
		queuedRev: revision;
		renderSeq: renderSeq + 1;

		if { PatchWorkerPool:shared:isAsyncEnabled() } then {
			isLoading: true;
			loadingEmitter:emit(value: true);
			if { !hasFrame } then { awaitingFirstFrame: true; }
			PatchWorkerPool:shared:submit(job: PatchJob(
				patchId: patchId,
				seq: renderSeq,
				widthPx: w,
				heightPx: h,
				scaleFactor: sf,
				drawFn: onDraw
			));
			return;
		}

		local PixelCanvas is nextCanvas: (width: w, height: h);
		nextCanvas:clear(color: 0);
		local DrawContext is offCtx: (canvas: nextCanvas);
		local Function is fn: onDraw;
		fn(offCtx, w, h, sf);
		if { hasFrame } then { front:dispose(); }
		front: nextCanvas;
		hasFrame: nextCanvas:width > 0 && nextCanvas:height > 0;
		isLoading: false;
		loadingEmitter:emit(value: false);
	}

	local Function of Int is effectiveOpacity(){
		local Int is baseOp: opacity;
		if { baseOp <= 0 } then { return 0; }
		if { baseOp > 255 } then { baseOp: 255; }
		if { fadeStartMs < 0 } then { return baseOp; }
		local Int is dt: Time:monotonicMs() - fadeStartMs;
		if { dt >= Patch:FADE_DURATION_MS } then {
			fadeStartMs: -1;
			return baseOp;
		}
		local Float is t: (dt as Float) / (Patch:FADE_DURATION_MS as Float);
		local Float is inv: 1.0 - t;
		local Float is eased: 1.0 - (inv * inv);
		local Int is op: ((baseOp as Float) * eased + 0.5) as Int;
		if { op < 0 } then { return 0; }
		if { op > baseOp } then { return baseOp; }
		return op;
	}

	## Advances fade-in animation state to [nowMs], returning `true` while fading.
	replace Function of Boolean is stepAnimations(Int is nowMs){
		if { fadeStartMs < 0 } then { return false; }
		if { nowMs - fadeStartMs >= Patch:FADE_DURATION_MS } then {
			fadeStartMs: -1;
			return false;
		}
		return true;
	}

	replace Function is onPaint(DrawContext is ctx){
		if { bounds:width <= 0 || bounds:height <= 0 } then { return; }
		local Float is sf: currentScale();
		ensureRenderRequested(w: bounds:width, h: bounds:height, sf: sf);
		consumeReadyBuffer();

		if { hasFrame } then {
			local Int is effOp: effectiveOpacity();
			if { effOp <= 0 } then { return; }
			local Int is srcPtr: front:pixelsAddr();
			if { srcPtr == 0 } then { return; }
			if { useTint } then {
				local Int is effTint: tintColor;
				if { effOp < 255 } then {
					local Int is ta: (tintColor >> 24) & 255;
					local Int is na: (ta * effOp) / 255;
					effTint: (na << 24) | (tintColor & 16777215);
				}
				ctx:blendTintedArgbBuffer(
					x: bounds:x, y: bounds:y, w: front:width, h: front:height,
					argbAddr: srcPtr, tintColor: effTint
				);
			} else {
				ctx:blendArgbBuffer(
					x: bounds:x, y: bounds:y, w: front:width, h: front:height,
					argbAddr: srcPtr, opacity: effOp
				);
			}
			return;
		}
		if { hasLoadingDraw } then {
			local Function is loadFn: onDrawLoading;
			loadFn(ctx, bounds:width, bounds:height, sf);
		}
	}
}
