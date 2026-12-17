#! Package theofractal:view
#! Floating 3x2 overlay button cluster for panning (L/R/U/D) and zooming (+/-).

Class of Widget is NavOverlay{
	replace [String] is namespace: ['theofractal', 'view'];

	merge [[String]] is using: [
		['base', 'theo', '*'],
		['theofractal', 'util', FractalStrings],
		['theofractal', 'coordinator', 'interfaces', IExplorerCoordinator]
	];

	Col is grid: ();

	replace Function is init(IExplorerCoordinator is coord){
		visible: TheoBind:bool(owner: :, prop: coord:hasFractalEmitter(), slot: 'visible', onUpdate: local Function(Boolean is next){
			setVisible(next: next);
		});
		grid: Col(
			gap: 0,
			children: Array([
				Row(
					gap: 1,
					children: Array([
						Button(label: FractalStrings:NAV_ZOOM_OUT, width: 3, onClick: coord:zoomOut),
						Button(label: FractalStrings:NAV_UP, width: 3, onClick: coord:panUp),
						Button(label: FractalStrings:NAV_ZOOM_IN, width: 3, onClick: coord:zoomIn)
					])
				),
				Row(
					gap: 1,
					children: Array([
						Button(label: FractalStrings:NAV_LEFT, width: 3, onClick: coord:panLeft),
						Button(label: FractalStrings:NAV_DOWN, width: 3, onClick: coord:panDown),
						Button(label: FractalStrings:NAV_RIGHT, width: 3, onClick: coord:panRight)
					])
				)
			])
		);
	}

	Function of Boolean is fitsIn(Int is w, Int is h){ w >= 13 && h >= 3 }

	replace Function is applyTheme(TheoTheme is theme){
		activeTheme: theme;
		grid:applyTheme(theme: theme);
	}

	replace Function is bindDirty(Function is cb){
		dirtyListeners: Array([cb]);
		grid:bindDirty(cb: cb);
	}

	replace Function is layout(Int is x, Int is y, Int is w, Int is h){
		boxX: x;
		boxY: y;
		boxW: w;
		boxH: h;
		if { !fitsIn(w: w, h: h) } then { return; }
		grid:layout(x: x + w - 12, y: y + h - 3, w: 11, h: 2);
	}

	replace Function is paint(TheoBuffer is buf, TheoRenderer is renderer){
		if { !visible || !fitsIn(w: boxW, h: boxH) } then { return; }
		grid:paint(buf: buf, renderer: renderer);
	}

	replace Function of Boolean is handleMouse(MouseEvent is event){
		if { !visible || !fitsIn(w: boxW, h: boxH) } then { return false; }
		grid:handleMouse(event: event);
	}

	replace Function of Boolean is handleKey(KeyEvent is event){
		if { !visible || !fitsIn(w: boxW, h: boxH) } then { return false; }
		grid:handleKey(event: event);
	}

	replace Function is collectFocus(Array of FocusTarget is targets, Array of Widget is owners){
		if { !visible || !fitsIn(w: boxW, h: boxH) } then { return; }
		grid:collectFocus(targets: targets, owners: owners);
	}

	## Releases reactive visibility binding and child button grid.
	replace Function is dispose(){
		signalBag:clear();
		grid:dispose();
	}
}
