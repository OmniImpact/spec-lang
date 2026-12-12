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
	Boolean is active: true;
	Int is surroundColor: 0xFF1E1E22;
	Int is padPx: 32;
	Boolean is clipLayers: true;
	ICanvasBackground is background: CanvasBackground();
	Array of ICanvasLayer is layers: Array();
	Array of ICanvasOverlay is overlays: Array();
	Function is onBeforePaint: local Function(){};

	local SignalBag is bag: ();
	local Boolean is dragging: false;
	local Boolean is hasFocus: false;

	## Initializes a [CanvasView], optionally subscribing to a [revision] emitter for repaint/relayout.
	replace Function is init(
		Int is docWidth: 800,
		Int is docHeight: 600,
		Boolean is active: true,
		Int is surroundColor: 0xFF1E1E22,
		Int is padPx: 32,
		Boolean is clipLayers: true,
		ICanvasBackground is background: CanvasBackground(),
		Array of ICanvasLayer is layers: Array(),
		Array of ICanvasOverlay is overlays: Array(),
		IntEmitter is revision: (),
		Function is onBeforePaint: local Function(){}
	){
		:docWidth: docWidth;
		:docHeight: docHeight;
		:active: active;
		:surroundColor: surroundColor;
		:padPx: padPx;
		:clipLayers: clipLayers;
		:background: background;
		:layers: layers;
		:overlays: overlays;
		:onBeforePaint: onBeforePaint;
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
		local Int is needW: docWidth + pad;
		local Int is needH: docHeight + pad;
		local Int is w: if({ needW > c:minW }, { needW }, { c:minW });
		local Int is h: if({ needH > c:minH }, { needH }, { c:minH });
		if { c:maxW > 0 && w > c:maxW && needW <= c:maxW } then { w: c:maxW; }
		if { c:maxH > 0 && h > c:maxH && needH <= c:maxH } then { h: c:maxH; }
		return Size(width: w, height: h);
	}

	replace Function is onPaint(DrawContext is ctx){
		local Function() is syncCb: onBeforePaint;
		syncCb();
		ctx:fillRect(x: bounds:x, y: bounds:y, w: bounds:width, h: bounds:height, color: surroundColor);
		if { !active || docWidth <= 0 || docHeight <= 0 } then { return; }

		local Int is ox: originX();
		local Int is oy: originY();
		background:paint(ctx: ctx, ox: ox, oy: oy, width: docWidth, height: docHeight);
		paintLayers(ctx: ctx, ox: ox, oy: oy);
		paintOverlays(ctx: ctx, ox: ox, oy: oy);
	}

	local Function is paintLayers(DrawContext is ctx, Int is ox, Int is oy){
		if { clipLayers } then {
			ctx:setClip(x: ox, y: oy, w: docWidth, h: docHeight);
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
					local Int is docX: x - originX();
					local Int is docY: y - originY();
					if { pressed } then {
						hasFocus: true;
						dragging: true;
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
				return dispatchPointerMove(docX: x - originX(), docY: y - originY());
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

	## Returns the document top-left X coordinate in screen pixels.
	Function of Int is originX(){
		local Int is halfPad: (bounds:width - docWidth) / 2;
		local Int is pad: if({ halfPad > padPx }, { halfPad }, { padPx });
		return bounds:x + pad;
	}

	## Returns the document top-left Y coordinate in screen pixels.
	Function of Int is originY(){
		local Int is halfPad: (bounds:height - docHeight) / 2;
		local Int is pad: if({ halfPad > padPx }, { halfPad }, { padPx });
		return bounds:y + pad;
	}
}
