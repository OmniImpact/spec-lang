#! Package base:wardrobe:canvas
#! Reusable interactive 2D canvas [Node] composed of background, layers, and overlays.

## Reusable 2D [Node] rendering [ICanvasBackground], [ICanvasLayer]s, and interactive [ICanvasOverlay]s.
Class of Node is CanvasView{
	replace [String] is namespace: ['base', 'wardrobe', 'canvas'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'signal', [IntEmitter, SignalBag]],
		['base', 'fabric', DrawContext],
		['base', 'suit', [InputEvent, MouseButton]],
		['base', 'suit', 'layout', [Constraints, Node, Size]],
		['base', 'wardrobe', 'canvas', [CanvasBackground, ICanvasBackground, ICanvasLayer, ICanvasOverlay]]
	];

	Int is docWidth: 800;
	Int is docHeight: 600;
	Float is zoom: 1.0;
	Int is panX: 0;
	Int is panY: 0;
	Boolean is active: true;
	Int is padPx: 32;
	Boolean is clipLayers: true;
	ICanvasBackground is background: CanvasBackground();
	Array of ICanvasLayer is layers: Array();
	Array of ICanvasOverlay is overlays: Array();
	Function is onBeforePaint: local Function(){};
	Function is onViewportResize: local Function(Int is _w, Int is _h){};
	Function of Boolean is onPanDelta: local Function of Boolean (Int is _dx, Int is _dy){ return false; };
	Function of Boolean is onScroll: local Function of Boolean (Int is _axis, Int is _delta, Boolean is _precise){ return false; };

	local SignalBag is bag: ();
	local Boolean is dragging: false;
	local Boolean is hasFocus: false;
	local Int is lastViewW: -1;
	local Int is lastViewH: -1;
	local Int is lastDragX: 0;
	local Int is lastDragY: 0;

	## Initializes a [CanvasView], optionally subscribing to a [revision] emitter for repaint/relayout.
	replace Function is init(
		Int is docWidth: 800,
		Int is docHeight: 600,
		Float is zoom: 1.0,
		Int is panX: 0,
		Int is panY: 0,
		Boolean is active: true,
		Int is padPx: 32,
		Boolean is clipLayers: true,
		ICanvasBackground is background: CanvasBackground(),
		Array of ICanvasLayer is layers: Array(),
		Array of ICanvasOverlay is overlays: Array(),
		IntEmitter is revision: (),
		Function is onBeforePaint: local Function(){},
		Function is onViewportResize: local Function(Int is _w, Int is _h){},
		Function of Boolean is onPanDelta: local Function of Boolean (Int is _dx, Int is _dy){ return false; },
		Function of Boolean is onScroll: local Function of Boolean (Int is _axis, Int is _delta, Boolean is _precise){ return false; }
	){
		:docWidth: docWidth;
		:docHeight: docHeight;
		:zoom: if({ zoom > 0.05 }, { zoom }, { 1.0 });
		:panX: panX;
		:panY: panY;
		:active: active;
		:padPx: padPx;
		:clipLayers: clipLayers;
		:background: background;
		:layers: layers;
		:overlays: overlays;
		:onBeforePaint: onBeforePaint;
		:onViewportResize: onViewportResize;
		:onPanDelta: onPanDelta;
		:onScroll: onScroll;
		bag:track(slot: 'rev', emitter: revision, collector: revision:collect(onEmit: local Function(Int is _rev){
			markLayoutDirty();
			invalidate();
		}));
	}

	replace Function is onDispose(){
		bag:clear();
	}

	replace Function of Size is onMeasure(Constraints is c){
		local Function() is syncCb: onBeforePaint;
		syncCb();
		local Int is pad: padPx * 2;
		local Int is needW: scaledDim(raw: docWidth) + pad;
		local Int is needH: scaledDim(raw: docHeight) + pad;
		local Int is w: if({ needW > c:minW }, { needW }, { c:minW });
		local Int is h: if({ needH > c:minH }, { needH }, { c:minH });
		if { c:maxW > 0 && w > c:maxW && needW <= c:maxW } then { w: c:maxW; }
		if { c:maxH > 0 && h > c:maxH && needH <= c:maxH } then { h: c:maxH; }
		return Size(width: w, height: h);
	}

	replace Function is onPaint(DrawContext is ctx){
		local Function() is syncCb: onBeforePaint;
		syncCb();
		if { bounds:width > 0 && bounds:height > 0 && (bounds:width != lastViewW || bounds:height != lastViewH) } then {
			lastViewW: bounds:width;
			lastViewH: bounds:height;
			local Function(Int, Int) is resizeCb: onViewportResize;
			resizeCb(lastViewW, lastViewH);
		}
		if { !active || docWidth <= 0 || docHeight <= 0 } then { return; }

		local Int is ox: originX();
		local Int is oy: originY();
		local Int is sw: scaledDim(raw: docWidth);
		local Int is sh: scaledDim(raw: docHeight);
		ctx:drawShadow(
			x: ox, y: oy, w: sw, h: sh, radius: 0,
			offsetX: 0, offsetY: 3, blurRadius: 10, color: 0x55000000, spread: 0
		);
		local Float is z: effZoom();
		if { z != 1.0 } then {
			ctx:pushVisual(scaleX: z, scaleY: z, anchorX: ox as Float, anchorY: oy as Float);
		}
		background:paint(ctx: ctx, ox: ox, oy: oy, width: docWidth, height: docHeight);
		paintLayers(ctx: ctx, ox: ox, oy: oy, clipW: sw, clipH: sh);
		if { z != 1.0 } then {
			ctx:popVisual();
			ctx:pushVisual(scaleX: z, scaleY: z, anchorX: ox as Float, anchorY: oy as Float);
		}
		paintOverlays(ctx: ctx, ox: ox, oy: oy);
		if { z != 1.0 } then {
			ctx:popVisual();
		}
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

	local Function is paintOverlays(DrawContext is ctx, Int is ox, Int is oy){
		local Int is i: 0;
		while { i < overlays:length() } {
			overlays:get(index: i):paint(ctx: ctx, ox: ox, oy: oy, width: docWidth, height: docHeight);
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
				local Function of Boolean (Int, Int, Boolean) is scrollCb: onScroll;
				return scrollCb(axis, delta, precise);
			},
			InputEvent:Key: { (Int is key, Boolean is pressed, Int is mods)
				if { !hasFocus } then { return false; }
				return dispatchKey(key: key, pressed: pressed, mods: mods);
			},
			else: { return false; }
		]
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
		local Int is halfPad: (bounds:width - scaledDim(raw: docWidth)) / 2;
		local Int is pad: if({ halfPad > padPx }, { halfPad }, { padPx });
		return bounds:x + pad + panX;
	}

	## Returns the document top-left Y coordinate in screen pixels.
	Function of Int is originY(){
		local Int is halfPad: (bounds:height - scaledDim(raw: docHeight)) / 2;
		local Int is pad: if({ halfPad > padPx }, { halfPad }, { padPx });
		return bounds:y + pad + panY;
	}
}
