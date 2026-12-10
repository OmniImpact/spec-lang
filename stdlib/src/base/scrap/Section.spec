#! Package base:scrap
#! Axis-parameterized sectional container supporting optional title, segmented shared-edge buttons,
#! and child node lists. Backs [SectionH] and [SectionV].

Class of Node is Section{
	replace [String] is namespace: ['base', 'scrap'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'suit', [AccessibleRole, InputEvent]],
		['base', 'fabric', DrawContext],
		['base', 'suit', 'layout', [Node, Rect, Axis, Align, Flex]],
		['base', 'scrap', [Label, Button, DragDropState, ParsedEvent]]
	];

	Axis is axis: Axis:VERTICAL;
	String is title: '';

	## Returns the semantic accessibility role (`CONTAINER`).
	replace Function of AccessibleRole is accessibleRole(){ return AccessibleRole:CONTAINER; }

	## Returns the section's title (falling back to [tooltip]).
	replace Function of String is accessibleLabel(){ return if({ title != '' }, { title }, { tooltip }); }
	Float is gapPt: 0.0;
	Boolean is segmented: false;
	Boolean is draggable: false;
	Int is selectedIndex: -1;
	Function is onSelect: local Function(Int is _idx){};
	Function is onReorder: local Function(Int is fromIdx, Int is toIdx){};

	Array of String is options: Array();
	Array of Button is segmentItems: Array();
	local Flex is container: ();
	local Int is dragSegIdx: -1;
	local Int is dragTargetIdx: -1;
	local Int is dragStartX: 0;
	local Int is dragStartY: 0;
	local Boolean is dragActive: false;

	## Initializes a new [Section] instance with [axis], [title], [children].
	replace Function is init(
		Axis is axis: Axis:VERTICAL,
		String is title: '',
		Array of Node is children: Array(),
		Array of Boolean is flexFlags: Array(),
		Float is gapPt: 0.0,
		Boolean is segmented: false,
		Boolean is draggable: false,
		Array of String is options: Array(),
		Int is selectedIndex: -1,
		Function is onSelect: local Function(Int is _idx){},
		Function is onReorder: local Function(Int is fromIdx, Int is toIdx){}
	){
		initSection(
			axis: axis,
			title: title,
			children: children,
			flexFlags: flexFlags,
			gapPt: gapPt,
			segmented: segmented,
			draggable: draggable,
			options: options,
			selectedIndex: selectedIndex,
			onSelect: onSelect,
			onReorder: onReorder
		);
	}

	## Executes init section with [axis], [title], [children].
	Function is initSection(
		Axis is axis: Axis:VERTICAL,
		String is title: '',
		Array of Node is children: Array(),
		Array of Boolean is flexFlags: Array(),
		Float is gapPt: 0.0,
		Boolean is segmented: false,
		Boolean is draggable: false,
		Array of String is options: Array(),
		Int is selectedIndex: -1,
		Function is onSelect: local Function(Int is _idx){},
		Function is onReorder: local Function(Int is fromIdx, Int is toIdx){}
	){
		clearChildren();
		:axis: axis;
		:title: title;
		:gapPt: gapPt;
		:segmented: segmented;
		:draggable: draggable;
		:selectedIndex: selectedIndex;
		:onSelect: onSelect;
		:onReorder: onReorder;
		:options: Array();
		segmentItems: Array();
		local Int is oiCopy: 0;
		while { oiCopy < options:length() } {
			:options:add(item: options:get(index: oiCopy, default: ''));
			oiCopy: oiCopy + 1;
		}

		local Boolean is horiz: axis == Axis:HORIZONTAL;
		local Float is effGap: if({ segmented }, { 0.0 }, { gapPt });
		local Flex is bodyFlex: (
			axis: axis,
			crossAlign: if({ horiz }, { Align:CENTER }, { Align:STRETCH }),
			gapPt: effGap
		);

		if { options:length() > 0 } then {
			local Int is nOpt: options:length();
			local Int is oi: 0;
			while { oi < nOpt } {
				local Int is idx: oi;
				local Button is item: (
					label: options:get(index: idx, default: ''),
					selected: idx == selectedIndex,
					onClick: local Function(){
						setSelectedIndex(index: idx);
						local Function is cb: :onSelect;
						cb(idx);
					}
				);
				if { segmented } then {
					item:flatCorners: true;
					item:showGrip: draggable;
					if { horiz } then {
						item:drawTop: true;
						item:drawBottom: true;
						item:drawLeft: true;
						item:dividerLeft: idx > 0;
						item:drawRight: idx == nOpt - 1;
						item:roundTL: idx == 0;
						item:roundBL: idx == 0;
						item:roundTR: idx == nOpt - 1;
						item:roundBR: idx == nOpt - 1;
					} else {
						item:drawLeft: true;
						item:drawRight: true;
						item:drawTop: true;
						item:dividerTop: idx > 0;
						item:drawBottom: idx == nOpt - 1;
						item:roundTL: idx == 0;
						item:roundTR: idx == 0;
						item:roundBL: idx == nOpt - 1;
						item:roundBR: idx == nOpt - 1;
					}
				}
				segmentItems:add(item: item);
				bodyFlex:addChildFlex(child: item, expand: false);
				oi: oi + 1;
			}
		} else {
			local Int is ci: 0;
			while { ci < children:length() } {
				local Boolean is isExp: ci < flexFlags:length() && flexFlags:get(index: ci, default: false);
				bodyFlex:addChildFlex(child: children:get(index: ci), expand: isExp);
				ci: ci + 1;
			}
		}

		if { title != '' } then {
			local Flex is outer: (axis: Axis:VERTICAL, crossAlign: Align:STRETCH, gapPt: 4.0);
			outer:addChildFlex(child: Label(text: title, muted: true), expand: false);
			outer:addChildFlex(child: bodyFlex, expand: true);
			container: outer;
		} else {
			container: bodyFlex;
		}
		addChild(child: container);
	}

	## Updates the active segment index.
	Function is setSelectedIndex(Int is index){
		selectedIndex: index;
		local Int is i: 0;
		while { i < segmentItems:length() } {
			segmentItems:get(index: i):selected: i == index;
			i: i + 1;
		}
	}

	## Executes move segment with [fromIdx], [toIdx].
	Function is moveSegment(Int is fromIdx, Int is toIdx){
		local Int is n: segmentItems:length();
		if { fromIdx < 0 || fromIdx >= n || toIdx < 0 || toIdx >= n || fromIdx == toIdx } then { return; }
		local String is mvLabel: segmentItems:get(index: fromIdx):label;
		if { fromIdx < toIdx } then {
			local Int is k: fromIdx;
			while { k < toIdx } {
				local String is nxt: segmentItems:get(index: k + 1):label;
				segmentItems:get(index: k):label: nxt;
				if { k < options:length() } then { options:set(index: k, item: nxt); }
				k: k + 1;
			}
		} else {
			local Int is k: fromIdx;
			while { k > toIdx } {
				local String is prv: segmentItems:get(index: k - 1):label;
				segmentItems:get(index: k):label: prv;
				if { k < options:length() } then { options:set(index: k, item: prv); }
				k: k - 1;
			}
		}
		segmentItems:get(index: toIdx):label: mvLabel;
		if { toIdx < options:length() } then { options:set(index: toIdx, item: mvLabel); }

		local Int is nextSel: selectedIndex;
		if { nextSel == fromIdx } then {
			nextSel: toIdx;
		} else {
			if { fromIdx < toIdx && nextSel > fromIdx && nextSel <= toIdx } then {
				nextSel: nextSel - 1;
			} else {
				if { fromIdx > toIdx && nextSel >= toIdx && nextSel < fromIdx } then {
					nextSel: nextSel + 1;
				}
			}
		}
		setSelectedIndex(index: nextSel);
		markLayoutDirty();
		onReorder(fromIdx, toIdx);
	}

	## Executes paint with [ctx].
	replace Function is paint(DrawContext is ctx){
		if { !visible } then { return; }
		local Int is i: 0;
		while { i < children:length() } {
			children:get(index: i):paint(ctx: ctx);
			i: i + 1;
		}
		if { segmented && draggable && dragSegIdx >= 0 && dragActive && dragTargetIdx >= 0 && dragTargetIdx < segmentItems:length() } then {
			local Rect is tb: segmentItems:get(index: dragTargetIdx):bounds;
			local Int is col: activeTheme:accent:resolvedBackground():fill:baseColorA():toArgb();
			if { axis == Axis:HORIZONTAL } then {
				local Int is lineW: px(pt: (activeTheme:panel:resolvedEdge():thicknessPt * 2.0) * activeTheme:sizes:uiScaleFactor);
				if { lineW < 2 } then { lineW: 2; }
				local Int is ix: if({ dragTargetIdx > dragSegIdx }, { tb:x + tb:width - lineW }, { tb:x });
				ctx:fillRect(x: ix, y: tb:y, w: lineW, h: tb:height, color: col);
			} else {
				local Int is lineH: px(pt: (activeTheme:panel:resolvedEdge():thicknessPt * 2.0) * activeTheme:sizes:uiScaleFactor);
				if { lineH < 2 } then { lineH: 2; }
				local Int is iy: if({ dragTargetIdx > dragSegIdx }, { tb:y + tb:height - lineH }, { tb:y });
				ctx:fillRect(x: tb:x, y: iy, w: tb:width, h: lineH, color: col);
			}
		}
	}

	## Executes paint overlay with [ctx].
	replace Function is paintOverlay(DrawContext is ctx){
		if { !visible } then { return; }
		local Int is i: 0;
		while { i < children:length() } {
			children:get(index: i):paintOverlay(ctx: ctx);
			i: i + 1;
		}
		if { dragActive && DragDropState:shared:active } then {
			DragDropState:shared:paintOverlay(ctx: ctx, theme: activeTheme, scale: activeScale);
		}
	}

	## Processes overlay input [ev] and returns `true` if handled.
	replace Function of Boolean is onOverlayEvent(InputEvent is ev){
		if { !visible } then { return false; }
		local Int is ci: children:length() - 1;
		while { ci >= 0 } {
			if { children:get(index: ci):onOverlayEvent(ev: ev) } then { return true; }
			ci: ci - 1;
		}
		if { !segmented || !draggable || dragSegIdx < 0 || segmentItems:length() <= 1 } then {
			return false;
		}
		local ParsedEvent is pe: ParsedEvent:from(ev: ev);
		if { pe:kind == 1 } then {
			if { !dragActive } then {
				local Int is dx: if({ pe:x >= dragStartX }, { pe:x - dragStartX }, { dragStartX - pe:x });
				local Int is dy: if({ pe:y >= dragStartY }, { pe:y - dragStartY }, { dragStartY - pe:y });
				local Int is thresh: px(pt: (activeTheme:sizes:baseTextPt * 0.4) * activeTheme:sizes:uiScaleFactor);
				if { thresh < 3 } then { thresh: 3; }
				if { dx + dy >= thresh } then {
					dragActive: true;
					local Int is ri: 0;
					while { ri < segmentItems:length() } {
						local Button is sb: segmentItems:get(index: ri);
						sb:pressed: false;
						sb:hovered: false;
						sb:anim:pressT:stop(snapVal: 0.0);
						sb:anim:hoverT:stop(snapVal: 0.0);
						ri: ri + 1;
					}
					local String is lbl: segmentItems:get(index: dragSegIdx):label;
					DragDropState:shared:beginDrag(payload: '', label: lbl, x: pe:x, y: pe:y);
				}
			}
			if { dragActive } then {
				DragDropState:shared:updatePointer(x: pe:x, y: pe:y);
				local Int is n: segmentItems:length();
				local Int is newTarget: n - 1;
				local Int is ti: 0;
				while { ti < n } {
					local Rect is ib: segmentItems:get(index: ti):bounds;
					if { axis == Axis:HORIZONTAL } then {
						if { pe:x < ib:x + (ib:width / 2) } then {
							newTarget: ti;
							ti: n;
						}
					} else {
						if { pe:y < ib:y + (ib:height / 2) } then {
							newTarget: ti;
							ti: n;
						}
					}
					ti: ti + 1;
				}
				dragTargetIdx: newTarget;
				return true;
			}
			return false;
		}
		if { pe:kind == 2 && pe:isLeftButton() && !pe:pressed } then {
			local Int is fromI: dragSegIdx;
			local Int is toI: dragTargetIdx;
			local Boolean is wasDrag: dragActive;
			dragSegIdx: -1;
			dragTargetIdx: -1;
			dragActive: false;
			if { wasDrag } then {
				DragDropState:shared:finishDrag();
				if { fromI != toI && toI >= 0 && toI < segmentItems:length() } then {
					moveSegment(fromIdx: fromI, toIdx: toI);
				}
				return true;
			}
		}
		return false;
	}

	## Processes input [ev] and returns `true` if handled.
	replace Function of Boolean is onEvent(InputEvent is ev){
		if { !visible } then { return false; }
		if { segmented && draggable && segmentItems:length() > 1 } then {
			local ParsedEvent is pe: ParsedEvent:from(ev: ev);
			if { pe:kind == 2 && pe:isLeftButton() && pe:pressed } then {
				local Int is si: 0;
				while { si < segmentItems:length() } {
					if { segmentItems:get(index: si):containsPoint(x: pe:x, y: pe:y) } then {
						dragSegIdx: si;
						dragTargetIdx: si;
						dragStartX: pe:x;
						dragStartY: pe:y;
						dragActive: false;
						si: segmentItems:length();
					}
					si: si + 1;
				}
			}
		}
		local Int is i: children:length() - 1;
		while { i >= 0 } {
			if { children:get(index: i):onEvent(ev: ev) } then { return true; }
			i: i - 1;
		}
		return onHandleEvent(ev: ev);
	}
}
