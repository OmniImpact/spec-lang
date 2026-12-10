#! Package base:theo
#! Nestable vertical or horizontal grid splitting a frame into fixed or weighted panes.

Class of Widget is Grid{
	replace [String] is namespace: ['base', 'theo'];

	merge [[String]] is using: [
		['base', 'signal', BoolEmitter],
		['base', 'theo', [Widget, TheoBind, GridPane, Orientation]],
		['base', 'math', as Math()]
	];

	Orientation is orientation: Orientation:VERTICAL;
	Array of GridPane is panes: Array();

	## Initializes a new [Grid] instance with [orientation], [panes], and static or reactive [visible].
	replace Function is init(
		Orientation is orientation: Orientation:VERTICAL,
		Array of GridPane is panes: Array(),
		Boolean | BoolEmitter is visible: true
	){
		:orientation: orientation;
		:panes: panes;
		:visible: TheoBind:bool(owner: :, prop: visible, slot: 'visible', onUpdate: local Function(Boolean is next){
			setVisible(next: next);
		});
	}

	## Computes/returns fixed (`GridPane`) from [size], [child].
	held Function of GridPane is fixed(Int is size, Widget is child){ GridPane(isFixed: true, fixedSize: size, weightVal: 0.0, child: child) }

	## Computes/returns weight (`GridPane`) from [weight], [child].
	held Function of GridPane is weight(Float is weight, Widget is child){ GridPane(isFixed: false, fixedSize: 0, weightVal: weight, child: child) }

	## Applies [theme] styling tokens to this node and its subtree.
	replace Function is applyTheme(TheoTheme is theme){
		activeTheme: theme;
		panes:each(action: local Function(GridPane is gp){
			gp:child:applyTheme(theme: theme);
		});
	}

	## Executes bind dirty with [cb].
	replace Function is bindDirty(Function is cb){
		dirtyListeners: Array([cb]);
		panes:each(action: local Function(GridPane is gp){
			gp:child:bindDirty(cb: cb);
		});
	}

	## Executes layout with [x], [y], [w], [h], skipping invisible panes.
	replace Function is layout(Int is x, Int is y, Int is w, Int is h){
		boxX: x;
		boxY: y;
		boxW: w;
		boxH: h;
		if { !visible } then { return; }
		local Int is total: if({ orientation == Orientation:HORIZONTAL }, { w }, { h });
		local Int is fixedUsed: 0;
		local Float is weightSum: 0.0;
		local Int is lastVisibleWeightIdx: -1;
		local Int is scanIdx: 0;
		while { scanIdx < panes:length() } {
			local GridPane is gp: panes:get(index: scanIdx);
			if { gp:child:visible } then {
				if { gp:isFixed } then {
					fixedUsed: fixedUsed + gp:fixedSize;
				} else {
					weightSum: weightSum + gp:weightVal;
					lastVisibleWeightIdx: scanIdx;
				}
			}
			scanIdx: scanIdx + 1;
		}
		local Int is rem: if({ total > fixedUsed }, { total - fixedUsed }, { 0 });
		local Int is pos: 0;
		local Int is idx: 0;
		local Int is count: panes:length();
		while { idx < count } {
			local GridPane is gp: panes:get(index: idx);
			if { gp:child:visible } then {
				local Int is sz: 0;
				if { gp:isFixed } then {
					sz: gp:fixedSize;
				} else {
					if { idx == lastVisibleWeightIdx } then {
						local Int is fixedAfter: 0;
						local Int is fi: idx + 1;
						while { fi < count } {
							local GridPane is fg: panes:get(index: fi);
							if { fg:child:visible && fg:isFixed } then {
								fixedAfter: fixedAfter + fg:fixedSize;
							}
							fi: fi + 1;
						}
						sz: total - pos - fixedAfter;
					} else {
						if { weightSum > 0.0 } then {
							sz: toInt(value: (toFloat(value: rem) * gp:weightVal) / weightSum);
						}
					}
				}
				if { sz < 0 } then { sz: 0; }
				if { orientation == Orientation:HORIZONTAL } then {
					gp:child:layout(x: x + pos, y: y, w: sz, h: h);
				} else {
					gp:child:layout(x: x, y: y + pos, w: w, h: sz);
				}
				pos: pos + sz;
			}
			idx: idx + 1;
		}
	}

	## Executes paint with [buf], [renderer].
	replace Function is paint(TheoBuffer is buf, TheoRenderer is renderer){
		if { !visible } then { return; }
		panes:each(action: local Function(GridPane is gp){
			if { gp:child:visible } then {
				gp:child:paint(buf: buf, renderer: renderer);
			}
		});
	}

	## Performs handle key ([event]), returning `true` on success.
	replace Function of Boolean is handleKey(KeyEvent is event){
		if { !visible } then { return false; }
		local Int is i: 0;
		while { i < panes:length() } {
			local GridPane is gp: panes:get(index: i);
			if { gp:child:visible && gp:child:handleKey(event: event) } then {
				return true;
			}
			i: i + 1;
		}
		return false;
	}

	## Performs handle mouse ([event]), returning `true` on success.
	replace Function of Boolean is handleMouse(MouseEvent is event){
		if { !visible } then { return false; }
		local Boolean is isMove: event:isMove();
		local Boolean is anyChanged: false;
		local Int is i: 0;
		while { i < panes:length() } {
			local GridPane is gp: panes:get(index: i);
			if { gp:child:visible && gp:child:handleMouse(event: event) } then {
				if { !isMove } then { return true; }
				anyChanged: true;
			}
			i: i + 1;
		}
		return anyChanged;
	}

	## Executes collect focus with [targets], [owners].
	replace Function is collectFocus(Array of FocusTarget is targets, Array of Widget is owners){
		if { !visible } then { return; }
		panes:each(action: local Function(GridPane is gp){
			if { gp:child:visible } then {
				gp:child:collectFocus(targets: targets, owners: owners);
			}
		});
	}

	## Returns `true` when any visible pane has an open overlay.
	replace Function of Boolean is hasOpenOverlay(){
		if { !visible } then { return false; }
		local Int is i: 0;
		while { i < panes:length() } {
			local GridPane is gp: panes:get(index: i);
			if { gp:child:visible && gp:child:hasOpenOverlay() } then { return true; }
			i: i + 1;
		}
		return false;
	}

	## Returns `true` when any visible pane has an active blocking overlay.
	replace Function of Boolean is hasBlockingOverlay(){
		if { !visible } then { return false; }
		local Int is i: 0;
		while { i < panes:length() } {
			local GridPane is gp: panes:get(index: i);
			if { gp:child:visible && gp:child:hasBlockingOverlay() } then { return true; }
			i: i + 1;
		}
		return false;
	}

	## Paints active overlays across all visible panes.
	replace Function is paintOverlay(TheoBuffer is buf, TheoRenderer is renderer, Int is screenW, Int is screenH){
		if { !visible } then { return; }
		panes:each(action: local Function(GridPane is gp){
			if { gp:child:visible } then {
				gp:child:paintOverlay(buf: buf, renderer: renderer, screenW: screenW, screenH: screenH);
			}
		});
	}

	## Routes [event] to active overlays in visible panes.
	replace Function of Boolean is handleOverlayKey(KeyEvent is event){
		if { !visible } then { return false; }
		local Int is i: panes:length() - 1;
		while { i >= 0 } {
			local GridPane is gp: panes:get(index: i);
			if { gp:child:visible && gp:child:handleOverlayKey(event: event) } then { return true; }
			i: i - 1;
		}
		return false;
	}

	## Routes [event] to active overlays in visible panes.
	replace Function of Boolean is handleOverlayMouse(MouseEvent is event){
		if { !visible } then { return false; }
		local Int is i: panes:length() - 1;
		while { i >= 0 } {
			local GridPane is gp: panes:get(index: i);
			if { gp:child:visible && gp:child:handleOverlayMouse(event: event) } then { return true; }
			i: i - 1;
		}
		return false;
	}

	## Collects focus targets from active blocking overlays in visible panes.
	replace Function is collectOverlayFocus(Array of FocusTarget is targets, Array of Widget is owners){
		if { !visible } then { return; }
		local Int is i: panes:length() - 1;
		while { i >= 0 } {
			local GridPane is gp: panes:get(index: i);
			if { gp:child:visible && gp:child:hasBlockingOverlay() } then {
				gp:child:collectOverlayFocus(targets: targets, owners: owners);
				return;
			}
			i: i - 1;
		}
	}

	## Releases native/retained resources owned by this instance.
	replace Function is dispose(){
		disposeBindings();
		panes:each(action: local Function(GridPane is gp){
			gp:child:dispose();
		});
	}
}
