#! Package base:wardrobe:canvas
#! Double-buffered async surface slot for [CanvasView] background, layer, and overlay stages.

## Manages off-thread rendering and double-buffered compositing for a single [CanvasView] stage or layer.
Class is CanvasSurfaceSlot{
	replace [String] is namespace: ['base', 'wardrobe', 'canvas'];

	merge [[String]] is using: [
		['base', 'sys', as Defer()],
		['base', 'sys', as Thread()],
		['base', 'sys', 'thread', ThreadScope],
		['base', 'fiber', RenderQuality],
		['base', 'fabric', [DrawContext, PixelCanvas]]
	];

	local Int is reqMutex: 0;
	local Int is wakeCond: 0;
	local Int is bufMutex: 0;
	local PixelCanvas is front: (width: 0, height: 0);
	local PixelCanvas is back: (width: 0, height: 0);
	local Boolean is hasFrame: false;
	local Boolean is hasRequested: false;
	local Boolean is workerStarted: false;
	local Boolean is workerRunning: false;
	local Boolean is stopRequested: false;
	local Int is reqSeq: 0;
	local Int is doneSeq: 0;
	local Int is reqW: 0;
	local Int is reqH: 0;
	local Int is reqOx: 0;
	local Int is reqOy: 0;
	local Int is reqDocW: 0;
	local Int is reqDocH: 0;
	local Float is reqZoom: 1.0;
	local Int is reqDocRev: -1;
	local RenderQuality is reqQuality: RenderQuality:MEDIUM;
	local Boolean is reqStable: true;
	local Boolean is applyZoomVisual: true;

	local Function is paintCb: local Function(DrawContext is _ctx, Int is _ox, Int is _oy, Int is _w, Int is _h, Float is _z){};
	local Function is lockCb: local Function(){};
	local Function is unlockCb: local Function(){};
	local Function is readyCb: local Function(){};

	## Initializes a [CanvasSurfaceSlot] with its [paintCb], optional render lock callbacks, and [readyCb] wake hook.
	replace Function is init(
		Function is paintCb: local Function(DrawContext is _ctx, Int is _ox, Int is _oy, Int is _w, Int is _h, Float is _z){},
		Function is lockCb: local Function(){},
		Function is unlockCb: local Function(){},
		Function is readyCb: local Function(){},
		Boolean is applyZoomVisual: true
	){
		:paintCb: paintCb;
		:lockCb: lockCb;
		:unlockCb: unlockCb;
		:readyCb: readyCb;
		:applyZoomVisual: applyZoomVisual;
		reqMutex: Thread:mutexCreate();
		wakeCond: Thread:condCreate();
		bufMutex: Thread:mutexCreate();
	}

	## Requests an asynchronous render if the target dimensions, zoom, revision, or quality changed.
	Function is requestRender(
		Int is w, Int is h,
		Int is ox, Int is oy,
		Int is docW, Int is docH,
		Float is zoom,
		Int is docRev,
		RenderQuality is quality,
		Boolean is stable
	){
		if { w <= 0 || h <= 0 || reqMutex == 0 } then { return; }
		local Boolean is needRender: false;
		local Int is targetSeq: 0;
		local Boolean is shouldStartWorker: false;
		local Boolean is inScope: ThreadScope:inScope();
		Thread:mutexLock(handle: reqMutex);
		if {
			!hasRequested || reqW != w || reqH != h || reqOx != ox || reqOy != oy ||
			reqDocW != docW || reqDocH != docH || reqZoom != zoom || reqDocRev != docRev || reqQuality != quality
		} then {
			hasRequested: true;
			reqW: w;
			reqH: h;
			reqOx: ox;
			reqOy: oy;
			reqDocW: docW;
			reqDocH: docH;
			reqZoom: zoom;
			reqDocRev: docRev;
			reqQuality: quality;
			reqStable: stable;
			reqSeq: reqSeq + 1;
			needRender: true;
		} else {
			reqStable: stable;
		}
		targetSeq: reqSeq;
		if { needRender && inScope } then {
			if { !workerStarted && !stopRequested } then {
				workerStarted: true;
				workerRunning: true;
				shouldStartWorker: true;
			}
			Thread:condSignal(cond: wakeCond);
		}
		Thread:mutexUnlock(handle: reqMutex);

		if { !needRender } then { return; }
		if { inScope } then {
			if { shouldStartWorker } then {
				ThreadScope:dispatch(task: local Function(){
					workerLoop();
				});
			}
		} else {
			ThreadScope:dispatch(task: local Function(){
				renderFrame(
					seq: targetSeq, w: w, h: h, ox: ox, oy: oy,
					docW: docW, docH: docH, zoom: zoom, stable: stable, quality: quality
				);
			});
		}
	}

	## Blits the latest published front buffer to [ctx] at ([dstX], [dstY]), returning `true` if a frame was available.
	Function of Boolean is blitTo(DrawContext is ctx, Int is dstX, Int is dstY){
		if { bufMutex == 0 } then { return false; }
		Thread:mutexLock(handle: bufMutex);
		Defer:push(action: local Function(){ Thread:mutexUnlock(handle: bufMutex); });
		if { !hasFrame || front:width <= 0 || front:height <= 0 } then { return false; }
		ctx:blitArgb(dstX: dstX, dstY: dstY, srcAddr: front:pixelsAddr(), srcW: front:width, srcH: front:height);
		return true;
	}

	## Stops any active worker thread and releases OS synchronization handles.
	Function is dispose(){
		if { reqMutex != 0 } then {
			Thread:mutexLock(handle: reqMutex);
			stopRequested: true;
			if { wakeCond != 0 } then {
				Thread:condBroadcast(cond: wakeCond);
			}
			while { workerRunning } {
				Thread:condWait(cond: wakeCond, mutex: reqMutex);
			}
			Thread:mutexUnlock(handle: reqMutex);
		}
		if { wakeCond != 0 } then {
			Thread:condDestroy(handle: wakeCond);
			wakeCond: 0;
		}
		if { reqMutex != 0 } then {
			Thread:mutexDestroy(handle: reqMutex);
			reqMutex: 0;
		}
		if { bufMutex != 0 } then {
			Thread:mutexDestroy(handle: bufMutex);
			bufMutex: 0;
		}
	}

	local Function is workerLoop(){
		while { true } {
			local Int is mySeq: 0;
			local Int is w: 0;
			local Int is h: 0;
			local Int is ox: 0;
			local Int is oy: 0;
			local Int is docW: 0;
			local Int is docH: 0;
			local Float is z: 1.0;
			local Boolean is stable: true;
			local RenderQuality is q: RenderQuality:MEDIUM;
			local Boolean is shouldExit: false;

			Thread:mutexLock(handle: reqMutex);
			while { !stopRequested && doneSeq == reqSeq } {
				Thread:condWait(cond: wakeCond, mutex: reqMutex);
			}
			if { stopRequested } then {
				workerRunning: false;
				Thread:condBroadcast(cond: wakeCond);
				shouldExit: true;
			} else {
				mySeq: reqSeq;
				w: reqW;
				h: reqH;
				ox: reqOx;
				oy: reqOy;
				docW: reqDocW;
				docH: reqDocH;
				z: reqZoom;
				stable: reqStable;
				q: reqQuality;
			}
			Thread:mutexUnlock(handle: reqMutex);

			if { shouldExit } then { return; }
			renderFrame(
				seq: mySeq, w: w, h: h, ox: ox, oy: oy,
				docW: docW, docH: docH, zoom: z, stable: stable, quality: q
			);
			local Function() is ready: readyCb;
			ready();
		}
	}

	local Function is renderFrame(
		Int is seq,
		Int is w, Int is h,
		Int is ox, Int is oy,
		Int is docW, Int is docH,
		Float is zoom,
		Boolean is stable,
		RenderQuality is quality
	){
		if { w <= 0 || h <= 0 } then { return; }
		if { back:width != w || back:height != h } then {
			back: PixelCanvas(width: w, height: h);
		}
		local DrawContext is bCtx: (canvas: back);
		bCtx:clearTransparent();
		bCtx:quality: quality;
		local Boolean is pushedVis: applyZoomVisual && zoom != 1.0;
		if { pushedVis } then {
			bCtx:pushVisual(scaleX: zoom, scaleY: zoom, anchorX: ox as Float, anchorY: oy as Float);
		}
		if { stable } then {
			local Function() is lockFn: lockCb;
			local Function() is unlockFn: unlockCb;
			lockFn();
			Defer:push(action: unlockFn);
			local Function(DrawContext, Int, Int, Int, Int, Float) is cb: paintCb;
			cb(bCtx, ox, oy, docW, docH, zoom);
		} else {
			local Function(DrawContext, Int, Int, Int, Int, Float) is cb: paintCb;
			cb(bCtx, ox, oy, docW, docH, zoom);
		}
		if { pushedVis } then {
			bCtx:popVisual();
		}

		if { bufMutex != 0 } then {
			Thread:mutexLock(handle: bufMutex);
			local PixelCanvas is tmp: front;
			front: back;
			back: tmp;
			hasFrame: true;
			Thread:mutexUnlock(handle: bufMutex);
		}
		if { reqMutex != 0 } then {
			Thread:mutexLock(handle: reqMutex);
			if { seq > doneSeq } then {
				doneSeq: seq;
			}
			Thread:mutexUnlock(handle: reqMutex);
		}
	}
}
