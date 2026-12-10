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
	NavOverlay is navOverlay;

	replace Function is init(IExplorerCoordinator is coord){
		:coord: coord;
		navOverlay: NavOverlay(coord: coord);
	}

	replace Function of Float is flexWeight(){ 1.0 }

	replace Function of Int is measureWidth(Int is maxW){ maxW }

	replace Function of Int is measureHeight(Int is maxW, Int is maxH){ maxH }

	replace Function is applyTheme(TheoTheme is theme){
		activeTheme: theme;
		navOverlay:applyTheme(theme: theme);
	}

	replace Function is bindDirty(Function is cb){
		dirtyListeners: Array([cb]);
		navOverlay:bindDirty(cb: cb);
	}

	replace Function is layout(Int is x, Int is y, Int is w, Int is h){
		boxX: x;
		boxY: y;
		boxW: w;
		boxH: h;
		navOverlay:layout(x: x, y: y, w: w, h: h);
	}

	replace Function is paint(TheoBuffer is buf, TheoRenderer is renderer){
		if { boxW <= 0 || boxH <= 0 } then { return; }
		if { !coord:hasFractal() } then {
			buf:fillRect(x: boxX, y: boxY, w: boxW, h: boxH, fg: activeTheme:foreground, bg: activeTheme:background);
			return;
		}

		local Int is pixH: boxH * 2;
		local [Int] is pixels: coord:ensurePixels(w: boxW, h: pixH);
		buf:blitRgb(x: boxX, y: boxY, w: boxW, h: boxH, pixels: pixels);

		navOverlay:paint(buf: buf, renderer: renderer);
	}

	replace Function of Boolean is handleMouse(MouseEvent is event){
		if { !coord:hasFractal() } then { return false; }
		return navOverlay:handleMouse(event: event);
	}

	replace Function of Boolean is handleKey(KeyEvent is event){
		if { !coord:hasFractal() } then { return false; }
		return navOverlay:handleKey(event: event);
	}

	replace Function is collectFocus(Array of FocusTarget is targets, Array of Widget is owners){
		if { !coord:hasFractal() } then { return; }
		navOverlay:collectFocus(targets: targets, owners: owners);
	}
}
