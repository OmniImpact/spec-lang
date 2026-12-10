#! Package base:suit:layout
#! Axis-parameterized resizable split-grid container backing [GridFlexH] and [GridFlexV].

Class of Node is GridFlex{
	replace [String] is namespace: ['base', 'suit', 'layout'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'signal', SignalBag],
		['base', 'suit', [AccessibleRole, InputEvent, MouseButton, EffectConfig]],
		['base', 'fabric', DrawContext],
		['base', 'suit', 'layout', [Node, Size, Rect, Constraints, Axis, GridFlexPanel]]
	];

	Axis is axis: Axis:HORIZONTAL;
	Array of GridFlexPanel is panels: Array();
	Float is spacingPt: 4.0;
	Boolean is movable: true;

	local Int is dragDivider: -1;
	local Int is hoverDivider: -1;
	local Int is dragStartPos: 0;
	local Int is dragStartSizeA: 0;
	local Int is dragStartSizeB: 0;
	local Array of Int is panelSizesPx: Array();
	local Array of Int is dividerPosPx: Array();
	local Array of Int is dividerLeftIdx: Array();
	local Array of Int is dividerRightIdx: Array();
	local SignalBag is signalBag: ();

	## Returns the semantic accessibility role (`CONTAINER`).
	replace Function of AccessibleRole is accessibleRole(){ return AccessibleRole:CONTAINER; }

	## Initializes a new [GridFlex] instance with [axis], [panels].
	replace Function is init(
		Axis is axis: Axis:HORIZONTAL,
		Array of GridFlexPanel is panels: Array(),
		Float is spacingPt: 4.0,
		Boolean is movable: true
	){
		:axis: axis;
		:spacingPt: spacingPt;
		:movable: movable;
		:panels: Array();
		local Int is i: 0;
		while { i < panels:length() } {
			addPanel(panel: panels:get(index: i));
			i: i + 1;
		}
	}

	## Executes add panel with [panel].
	Function is addPanel(GridFlexPanel is panel){
		panel:child:visible: panel:visible;
		local Int is panelIdx: panels:length();
		panels:add(item: panel);
		addChild(child: panel:child);
		if { panel:hasVisibleEmitter } then {
			signalBag:track(
				slot: "panel_{{panelIdx}}",
				emitter: panel:visibleEmitter,
				collector: panel:visibleEmitter:collect(onEmit: local Function(Boolean is next){
					setPanelVisible(index: panelIdx, visible: next);
				})
			);
		}
	}

	## Replaces all panels declaratively with [newPanels].
	Function is setPanels(Array of GridFlexPanel is newPanels){
		signalBag:clear();
		clearChildren();
		panels: Array();
		local Int is i: 0;
		while { i < newPanels:length() } {
			addPanel(panel: newPanels:get(index: i));
			i: i + 1;
		}
		markLayoutDirty();
	}

	## Releases reactive visibility subscriptions when this node is disposed.
	replace Function is onDispose(){
		signalBag:clear();
	}

	## Sets panel visible using [index], [visible].
	Function is setPanelVisible(Int is index, Boolean is visible){
		if { index < 0 || index >= panels:length() } then { return; }
		local GridFlexPanel is p: panels:get(index: index);
		p:visible: visible;
		p:child:visible: visible;
		dragDivider: -1;
		hoverDivider: -1;
		markLayoutDirty();
	}

	local Function of Int is spacingPx(){
		local Int is s: px(pt: spacingPt * activeTheme:sizes:uiScaleFactor);
		return if({ s < 2 }, { 2 }, { s });
	}

	local Function of Int is clampPanelPx(GridFlexPanel is p, Int is px, Int is totalAvail){
		local Int is minPx: if({ p:minSizePt > 0.0 }, { :px(pt: p:minSizePt * activeTheme:sizes:uiScaleFactor) }, { 0 });
		local Int is maxPx: if({ p:maxSizePt > 0.0 }, { :px(pt: p:maxSizePt * activeTheme:sizes:uiScaleFactor) }, { totalAvail });
		if { maxPx < minPx } then { maxPx: minPx; }
		local Int is v: px;
		if { v < minPx } then { v: minPx; }
		if { v > maxPx } then { v: maxPx; }
		if { v < 0 } then { v: 0; }
		return v;
	}

	local Function of Array of Int is computeSizes(Int is totalMain){
		local Int is count: panels:length();
		local Array of Int is sizes: Array();
		if { count == 0 } then { return sizes; }

		local Int is visCount: 0;
		local Int is i: 0;
		while { i < count } {
			if { panels:get(index: i):visible } then { visCount: visCount + 1; }
			sizes:add(item: 0);
			i: i + 1;
		}
		if { visCount == 0 } then { return sizes; }

		local Int is sp: spacingPx();
		local Int is avail: totalMain - (if({ visCount > 1 }, { sp * (visCount - 1) }, { 0 }));
		if { avail < 0 } then { avail: 0; }

		local Int is fixedSum: 0;
		local Int is flexCount: 0;
		i: 0;
		while { i < count } {
			local GridFlexPanel is p: panels:get(index: i);
			if { p:visible } then {
				if { !p:flex || p:sizePt > 0.0 } then {
					local Float is szPt: if({ p:sizePt > 0.0 }, { p:sizePt }, { p:minSizePt });
					local Int is px: :px(pt: szPt * activeTheme:sizes:uiScaleFactor);
					px: clampPanelPx(p: p, px: px, totalAvail: avail);
					sizes:set(index: i, item: px);
					fixedSum: fixedSum + px;
				} else {
					flexCount: flexCount + 1;
				}
			}
			i: i + 1;
		}

		if { flexCount > 0 } then {
			local Int is rem: avail - fixedSum;
			if { rem < 0 } then { rem: 0; }
			local Int is each: rem / flexCount;
			local Int is extra: rem % flexCount;
			local Int is fi: 0;
			i: 0;
			while { i < count } {
				local GridFlexPanel is p: panels:get(index: i);
				if { p:visible && p:flex && p:sizePt <= 0.0 } then {
					local Int is px: each + if({ fi < extra }, { 1 }, { 0 });
					px: clampPanelPx(p: p, px: px, totalAvail: avail);
					sizes:set(index: i, item: px);
					fi: fi + 1;
				}
				i: i + 1;
			}
		} else {
			if { fixedSum < avail } then {
				local Int is sizedFlexCount: 0;
				i: 0;
				while { i < count } {
					local GridFlexPanel is p: panels:get(index: i);
					if { p:visible && p:flex } then { sizedFlexCount: sizedFlexCount + 1; }
					i: i + 1;
				}
				if { sizedFlexCount > 0 } then {
					local Int is rem: avail - fixedSum;
					local Int is each: rem / sizedFlexCount;
					local Int is extra: rem % sizedFlexCount;
					local Int is fi: 0;
					i: 0;
					while { i < count } {
						local GridFlexPanel is p: panels:get(index: i);
						if { p:visible && p:flex } then {
							local Int is nextPx: sizes:get(index: i, default: 0) + each + if({ fi < extra }, { 1 }, { 0 });
							nextPx: clampPanelPx(p: p, px: nextPx, totalAvail: avail);
							sizes:set(index: i, item: nextPx);
							fi: fi + 1;
						}
						i: i + 1;
					}
				}
			}
		}
		return sizes;
	}

	## Measures the desired size of this node within [c].
	replace Function of Size is onMeasure(Constraints is c){
		local Boolean is horiz: axis == Axis:HORIZONTAL;
		local Int is count: panels:length();
		local Int is w: if({ c:isBoundedW() }, { c:maxW }, { 400 });
		local Int is h: if({ c:isBoundedH() }, { c:maxH }, { 300 });
		local Array of Int is sizes: computeSizes(totalMain: if({ horiz }, { w }, { h }));
		local Int is i: 0;
		while { i < count } {
			local GridFlexPanel is p: panels:get(index: i);
			if { p:visible } then {
				local Int is sz: sizes:get(index: i, default: 0);
				if { horiz } then {
					p:child:measure(c: Constraints(minW: sz, maxW: sz, minH: 0, maxH: h));
				} else {
					p:child:measure(c: Constraints(minW: 0, maxW: w, minH: sz, maxH: sz));
				}
			}
			i: i + 1;
		}
		return Size(width: c:clampW(w: w), height: c:clampH(h: h));
	}

	## Arranges this node and its children inside [bounds].
	replace Function is onArrange(Rect is bounds){
		local Boolean is horiz: axis == Axis:HORIZONTAL;
		local Int is totalMain: if({ horiz }, { bounds:width }, { bounds:height });
		local Int is sp: spacingPx();
		panelSizesPx: computeSizes(totalMain: totalMain);
		dividerPosPx: Array();
		dividerLeftIdx: Array();
		dividerRightIdx: Array();

		local Int is cursor: 0;
		local Int is prevVis: -1;
		local Int is i: 0;
		while { i < panels:length() } {
			local GridFlexPanel is p: panels:get(index: i);
			if { p:visible } then {
				if { prevVis >= 0 } then {
					dividerPosPx:add(item: (if({ horiz }, { bounds:x }, { bounds:y })) + cursor);
					dividerLeftIdx:add(item: prevVis);
					dividerRightIdx:add(item: i);
					cursor: cursor + sp;
				}
				local Int is sz: panelSizesPx:get(index: i, default: 0);
				if { horiz } then {
					p:child:measure(c: Constraints(minW: sz, maxW: sz, minH: bounds:height, maxH: bounds:height));
					p:child:arrange(bounds: Rect(x: bounds:x + cursor, y: bounds:y, width: sz, height: bounds:height));
				} else {
					p:child:measure(c: Constraints(minW: bounds:width, maxW: bounds:width, minH: sz, maxH: sz));
					p:child:arrange(bounds: Rect(x: bounds:x, y: bounds:y + cursor, width: bounds:width, height: sz));
				}
				cursor: cursor + sz;
				prevVis: i;
			}
			i: i + 1;
		}
	}

	## Paints this node onto [ctx].
	replace Function is onPaint(DrawContext is ctx){
		local Boolean is horiz: axis == Axis:HORIZONTAL;
		local Int is sp: spacingPx();
		local Float is sf: activeScale:factor * activeTheme:sizes:uiScaleFactor;
		local Int is i: 0;
		while { i < dividerPosPx:length() } {
			local Int is dp: dividerPosPx:get(index: i, default: 0);
			local EffectConfig is fx: if({ i == dragDivider }, { activeTheme:effects:press }, {
				if({ i == hoverDivider }, { activeTheme:effects:hover }, { EffectConfig() })
			});
			if { horiz } then {
				activeTheme:groove:render(ctx: ctx, x: dp, y: bounds:y, w: sp, h: bounds:height, scaleFactor: sf, effect: fx);
			} else {
				activeTheme:groove:render(ctx: ctx, x: bounds:x, y: dp, w: bounds:width, h: sp, scaleFactor: sf, effect: fx);
			}
			i: i + 1;
		}
	}

	local Function of Int is findDividerAt(Int is mx, Int is my){
		if { !movable || !containsPoint(x: mx, y: my) } then { return -1; }
		local Boolean is horiz: axis == Axis:HORIZONTAL;
		local Int is pos: if({ horiz }, { mx }, { my });
		local Int is sp: spacingPx();
		local Int is margin: 4;
		local Int is i: 0;
		while { i < dividerPosPx:length() } {
			local Int is dp: dividerPosPx:get(index: i, default: 0);
			if { pos >= dp - margin && pos <= dp + sp + margin } then {
				return i;
			}
			i: i + 1;
		}
		return -1;
	}

	## Processes input [ev] and returns `true` if handled.
	replace Function of Boolean is onEvent(InputEvent is ev){
		if { !visible } then { return false; }

		if { movable } then {
			local Boolean is handled: false;
			match ev when [
				InputEvent:PointerButton: local Function(Int is button, Boolean is pressed, Int is x, Int is y){
					if { button == 1 || button == MouseButton:LEFT:value() } then {
						if { pressed } then {
							local Int is hit: findDividerAt(mx: x, my: y);
							if { hit >= 0 } then {
								dragDivider: hit;
								dragStartPos: if({ axis == Axis:HORIZONTAL }, { x }, { y });
								local Int is li: dividerLeftIdx:get(index: hit, default: 0);
								local Int is ri: dividerRightIdx:get(index: hit, default: 0);
								dragStartSizeA: panelSizesPx:get(index: li, default: 0);
								dragStartSizeB: panelSizesPx:get(index: ri, default: 0);
								handled: true;
							}
						} else {
							if { dragDivider >= 0 } then {
								dragDivider: -1;
								handled: true;
							}
						}
					}
				},
				InputEvent:PointerMotion: local Function(Int is x, Int is y){
					if { dragDivider >= 0 } then {
						local Int is curPos: if({ axis == Axis:HORIZONTAL }, { x }, { y });
						local Int is delta: curPos - dragStartPos;
						local Int is li: dividerLeftIdx:get(index: dragDivider, default: 0);
						local Int is ri: dividerRightIdx:get(index: dragDivider, default: 0);
						local GridFlexPanel is pA: panels:get(index: li);
						local GridFlexPanel is pB: panels:get(index: ri);
						local Int is combined: dragStartSizeA + dragStartSizeB;
						local Int is nextA: clampPanelPx(p: pA, px: dragStartSizeA + delta, totalAvail: combined);
						local Int is nextB: clampPanelPx(p: pB, px: combined - nextA, totalAvail: combined);
						nextA: combined - nextB;
						local Float is divScale: activeScale:factor * activeTheme:sizes:uiScaleFactor;
						if { divScale <= 0.0 } then { divScale: 1.0; }
						pA:sizePt: (nextA as Float) / divScale;
						if { !pB:flex || pB:sizePt > 0.0 } then {
							pB:sizePt: (nextB as Float) / divScale;
						}
						markLayoutDirty();
						handled: true;
					} else {
						hoverDivider: findDividerAt(mx: x, my: y);
					}
				},
				else: {}
			]
			if { handled } then { return true; }
		}

		local Int is i: children:length() - 1;
		while { i >= 0 } {
			if { children:get(index: i):onEvent(ev: ev) } then { return true; }
			i: i - 1;
		}
		return false;
	}
}
