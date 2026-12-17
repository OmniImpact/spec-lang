#! Package theofractal:view
#! Half-block fractal canvas widget delegating overlayed navigation controls to [NavOverlay].

Class of Widget is FractalCanvas{
	replace [String] is namespace: ['theofractal', 'view'];

	merge [[String]] is using: [
		['base', 'theo', '*'],
		['theofractal', 'coordinator', 'interfaces', IExplorerCoordinator],
		['theofractal', 'view', NavOverlay]
	];

	IExplorerCoordinator is coord;
	PixelCanvas is canvas: ();
	NavOverlay is navOverlay;

	replace Function is init(IExplorerCoordinator is coord){
		:coord: coord;
		navOverlay: NavOverlay(coord: coord);
		signalBag:track(slot: 'renderVersion', emitter: coord:renderVersion(), collector: coord:renderVersion():collect(onEmit: {
			syncCanvas();
		}));
	}

	local Function is syncCanvas(){
		local [Int] is px: coord:currentPixels();
		canvas:setPixels(w: coord:currentPixelWidth(), pixH: coord:currentPixelHeight(), pixels: px);
	}

	replace Function of Float is flexWeight(){ 1.0 }

	replace Function of Int is measureWidth(Int is maxW){ maxW }

	replace Function of Int is measureHeight(Int is maxW, Int is maxH){ maxH }

	replace Function is applyTheme(TheoTheme is theme){
		activeTheme: theme;
		canvas:applyTheme(theme: theme);
		navOverlay:applyTheme(theme: theme);
	}

	replace Function is bindDirty(Function is cb){
		dirtyListeners: Array([cb]);
		canvas:bindDirty(cb: cb);
		navOverlay:bindDirty(cb: cb);
	}

	replace Function is layout(Int is x, Int is y, Int is w, Int is h){
		boxX: x;
		boxY: y;
		boxW: w;
		boxH: h;
		canvas:layout(x: x, y: y, w: w, h: h);
		navOverlay:layout(x: x, y: y, w: w, h: h);
		coord:setCanvasSize(w: w, h: h * 2);
		syncCanvas();
	}

	replace Function is paint(TheoBuffer is buf, TheoRenderer is renderer){
		canvas:paint(buf: buf, renderer: renderer);
		navOverlay:paint(buf: buf, renderer: renderer);
	}

	replace Function of Boolean is handleMouse(MouseEvent is event){
		navOverlay:handleMouse(event: event);
	}

	replace Function of Boolean is handleKey(KeyEvent is event){
		navOverlay:handleKey(event: event);
	}

	replace Function is collectFocus(Array of FocusTarget is targets, Array of Widget is owners){
		navOverlay:collectFocus(targets: targets, owners: owners);
	}

	## Releases child widget and reactive signal subscriptions.
	replace Function is dispose(){
		signalBag:clear();
		canvas:dispose();
		navOverlay:dispose();
	}
}
