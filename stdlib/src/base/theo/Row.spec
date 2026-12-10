#! Package base:theo
#! Horizontal container placing children one after another with optional [gap] and [Spacer] flex.

Class of Widget is Row{
	replace [String] is namespace: ['base', 'theo'];

	merge [[String]] is using: [
		['base', 'signal', BoolEmitter],
		['base', 'theo', [Widget, TheoBind, RowAlign]],
		['base', 'math', as Math()]
	];

	Int is gap: 0;
	Boolean is arrowFocus: false;
	RowAlign is align: RowAlign:TOP;
	Array of Widget is children: Array();

	## Initializes a new [Row] instance with [gap], [arrowFocus], [align], [children], and static or reactive [visible].
	replace Function is init(
		Int is gap: 0,
		Boolean is arrowFocus: false,
		RowAlign is align: RowAlign:TOP,
		Array of Widget is children: Array(),
		Boolean | BoolEmitter is visible: true
	){
		:gap: gap;
		:arrowFocus: arrowFocus;
		:align: align;
		:children: children;
		:visible: TheoBind:bool(owner: :, prop: visible, slot: 'visible', onUpdate: local Function(Boolean is next){
			setVisible(next: next);
		});
	}

	## Applies [theme] styling tokens to this node and its subtree.
	replace Function is applyTheme(TheoTheme is theme){
		activeTheme: theme;
		children:each(action: local Function(Widget is ch){
			ch:applyTheme(theme: theme);
		});
	}

	## Executes bind dirty with [cb].
	replace Function is bindDirty(Function is cb){
		dirtyListeners: Array([cb]);
		children:each(action: local Function(Widget is ch){
			ch:bindDirty(cb: cb);
		});
	}

	## Computes/returns measure width (`Int`) from [maxW].
	replace Function of Int is measureWidth(Int is maxW){
		if { !visible } then { return 0; }
		local Int is count: children:length();
		if { count == 0 } then { return 0; }
		local Int is total: 0;
		local Int is visCount: 0;
		local Int is i: 0;
		while { i < count } {
			local Widget is ch: children:get(index: i);
			if { ch:visible } then {
				if { ch:flexWeight() > 0.0 } then {
					visCount: visCount + 1;
				} else {
					local Int is cw: ch:measureWidth(maxW: maxW);
					if { cw > 0 } then {
						total: total + cw;
						visCount: visCount + 1;
					}
				}
			}
			i: i + 1;
		}
		if { visCount > 1 } then {
			total: total + (visCount - 1) * gap;
		}
		if { total > maxW } then { return maxW; }
		return total;
	}

	## Computes/returns measure height (`Int`) from [maxW], [maxH].
	replace Function of Int is measureHeight(Int is maxW, Int is maxH){
		if { !visible } then { return 0; }
		local Int is best: 0;
		local Int is i: 0;
		while { i < children:length() } {
			local Widget is ch: children:get(index: i);
			if { ch:visible && ch:flexWeight() <= 0.0 } then {
				local Int is cw: ch:measureWidth(maxW: maxW);
				local Int is chH: ch:measureHeight(maxW: cw, maxH: maxH);
				if { chH > best } then { best: chH; }
			}
			i: i + 1;
		}
		if { best > maxH } then { return maxH; }
		return best;
	}

	## Executes layout with [x], [y], [w], [h].
	replace Function is layout(Int is x, Int is y, Int is w, Int is h){
		boxX: x;
		boxY: y;
		boxW: w;
		boxH: h;
		if { !visible } then { return; }
		local Int is count: children:length();
		if { count == 0 } then { return; }
		local Int is fixedTotal: 0;
		local Float is weightTotal: 0.0;
		local Int is visCount: 0;
		local Int is i: 0;
		while { i < count } {
			local Widget is ch: children:get(index: i);
			if { ch:visible } then {
				local Float is fw: ch:flexWeight();
				if { fw > 0.0 } then {
					weightTotal: weightTotal + fw;
					visCount: visCount + 1;
				} else {
					local Int is cw: ch:measureWidth(maxW: w);
					if { cw > 0 } then {
						fixedTotal: fixedTotal + cw;
						visCount: visCount + 1;
					}
				}
			}
			i: i + 1;
		}
		if { visCount > 1 } then {
			fixedTotal: fixedTotal + (visCount - 1) * gap;
		}
		local Int is rem: if({ w > fixedTotal }, { w - fixedTotal }, { 0 });
		local Int is curX: x;
		i: 0;
		while { i < count } {
			local Widget is ch: children:get(index: i);
			if { ch:visible } then {
				local Float is fw: ch:flexWeight();
				local Int is cw: 0;
				if { fw > 0.0 } then {
					if { weightTotal > 0.0 } then {
						cw: toInt(value: (toFloat(value: rem) * fw) / weightTotal);
					}
				} else {
					cw: ch:measureWidth(maxW: w);
				}
				local Int is chH: ch:measureHeight(maxW: cw, maxH: h);
				if { chH > h } then { chH: h; }
				local Int is chY: y;
				if { align == RowAlign:CENTER && chH < h } then { chY: y + (h - chH) / 2; }
				if { align == RowAlign:BOTTOM && chH < h } then { chY: y + h - chH; }
				ch:layout(x: curX, y: chY, w: cw, h: chH);
				if { fw > 0.0 || cw > 0 } then {
					curX: curX + cw + gap;
				}
			}
			i: i + 1;
		}
	}

	## Executes paint with [buf], [renderer].
	replace Function is paint(TheoBuffer is buf, TheoRenderer is renderer){
		if { !visible } then { return; }
		children:each(action: local Function(Widget is ch){
			if { ch:visible } then {
				ch:paint(buf: buf, renderer: renderer);
			}
		});
	}

	## Performs handle key ([event]), returning `true` on success.
	replace Function of Boolean is handleKey(KeyEvent is event){
		if { !visible } then { return false; }
		local Int is i: 0;
		while { i < children:length() } {
			local Widget is ch: children:get(index: i);
			if { ch:visible && ch:handleKey(event: event) } then {
				return true;
			}
			i: i + 1;
		}
		if { arrowFocus && (event:isLeft() || event:isRight()) } then {
			local Array of FocusTarget is fts: Array();
			local Array of Widget is fws: Array();
			collectFocus(targets: fts, owners: fws);
			local Int is n: fts:length();
			if { n > 1 } then {
				local Int is cur: -1;
				local Int is fi: 0;
				while { fi < n } {
					if { fts:get(index: fi):focused } then { cur: fi; }
					fi: fi + 1;
				}
				if { cur >= 0 } then {
					local Int is next: if({ event:isLeft() }, { (cur - 1 + n) % n }, { (cur + 1) % n });
					fts:get(index: next):requestFocus();
					return true;
				}
			}
		}
		return false;
	}

	## Performs handle mouse ([event]), returning `true` on success.
	replace Function of Boolean is handleMouse(MouseEvent is event){
		if { !visible } then { return false; }
		local Boolean is isMove: event:isMove();
		local Boolean is anyChanged: false;
		local Int is i: 0;
		while { i < children:length() } {
			local Widget is ch: children:get(index: i);
			if { ch:visible && ch:handleMouse(event: event) } then {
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
		children:each(action: local Function(Widget is ch){
			if { ch:visible } then {
				ch:collectFocus(targets: targets, owners: owners);
			}
		});
	}

	## Returns `true` when any visible child has an open overlay.
	replace Function of Boolean is hasOpenOverlay(){
		if { !visible } then { return false; }
		local Int is i: 0;
		while { i < children:length() } {
			local Widget is ch: children:get(index: i);
			if { ch:visible && ch:hasOpenOverlay() } then { return true; }
			i: i + 1;
		}
		return false;
	}

	## Returns `true` when any visible child has an active blocking overlay.
	replace Function of Boolean is hasBlockingOverlay(){
		if { !visible } then { return false; }
		local Int is i: 0;
		while { i < children:length() } {
			local Widget is ch: children:get(index: i);
			if { ch:visible && ch:hasBlockingOverlay() } then { return true; }
			i: i + 1;
		}
		return false;
	}

	## Paints active overlays across all visible children.
	replace Function is paintOverlay(TheoBuffer is buf, TheoRenderer is renderer, Int is screenW, Int is screenH){
		if { !visible } then { return; }
		children:each(action: local Function(Widget is ch){
			if { ch:visible } then {
				ch:paintOverlay(buf: buf, renderer: renderer, screenW: screenW, screenH: screenH);
			}
		});
	}

	## Routes [event] to active overlays in visible children.
	replace Function of Boolean is handleOverlayKey(KeyEvent is event){
		if { !visible } then { return false; }
		local Int is i: children:length() - 1;
		while { i >= 0 } {
			local Widget is ch: children:get(index: i);
			if { ch:visible && ch:handleOverlayKey(event: event) } then { return true; }
			i: i - 1;
		}
		return false;
	}

	## Routes [event] to active overlays in visible children.
	replace Function of Boolean is handleOverlayMouse(MouseEvent is event){
		if { !visible } then { return false; }
		local Int is i: children:length() - 1;
		while { i >= 0 } {
			local Widget is ch: children:get(index: i);
			if { ch:visible && ch:handleOverlayMouse(event: event) } then { return true; }
			i: i - 1;
		}
		return false;
	}

	## Collects focus targets from active blocking overlays in visible children.
	replace Function is collectOverlayFocus(Array of FocusTarget is targets, Array of Widget is owners){
		if { !visible } then { return; }
		local Int is i: children:length() - 1;
		while { i >= 0 } {
			local Widget is ch: children:get(index: i);
			if { ch:visible && ch:hasBlockingOverlay() } then {
				ch:collectOverlayFocus(targets: targets, owners: owners);
				return;
			}
			i: i - 1;
		}
	}

	## Releases native/retained resources owned by this instance.
	replace Function is dispose(){
		disposeBindings();
		children:each(action: local Function(Widget is ch){
			ch:dispose();
		});
	}
}
