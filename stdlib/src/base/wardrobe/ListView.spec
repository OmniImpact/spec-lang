#! Package base:wardrobe
#! Scrollable list widget with compact [ScrollView] scrollbars, selection,
#! keyboard navigation, and optional 6-dot grip reordering.

Class of Node is ListView{
	replace [String] is namespace: ['base', 'wardrobe'];

	merge [[String]] is using: [
		['base', 'signal', StringListEmitter],
		['base', 'struct', Array],
		['base', 'suit', [InputEvent, KeyCode]],
		['base', 'fabric', DrawContext],
		['base', 'suit', [EffectConfig]],
		['base', 'suit', 'layout', [Node, Size, Rect, Constraints]],
		['base', 'scrap', [ScrollView, ParsedEvent]],
		['base', 'wardrobe', ListBody]
	];

	Array of String is items: Array();
	Int is selectedIndex: -1;
	Boolean is reorderable: false;
	Float is rowHeightPt: 0.0;
	Float is minWidthPt: 160.0;
	Float is heightPt: 180.0;
	Boolean is showBorder: true;
	Function is onSelect: local Function(Int is _idx){};
	Function is onReorder: local Function(Int is _from, Int is _to){};
	Function is onRightClick: local Function(Int is _idx, Int is _x, Int is _y){};

	local ListBody is bodyNode: ();
	local ScrollView is bodyScroll: ();
	local Boolean is focused: false;

	## Initializes a new [ListView] instance with [items].
	replace Function is init(
		Array of String is items: Array(),
		StringListEmitter is itemsEmitter: (),
		Int is selectedIndex: -1,
		Boolean is reorderable: false,
		Float is rowHeightPt: 0.0,
		Float is minWidthPt: 160.0,
		Float is heightPt: 180.0,
		Boolean is showBorder: true,
		Function is onSelect: local Function(Int is _idx){},
		Function is onReorder: local Function(Int is _from, Int is _to){},
		Function is onRightClick: local Function(Int is _idx, Int is _x, Int is _y){},
		String is tooltip: ''
	){
		:items: items;
		:selectedIndex: selectedIndex;
		:reorderable: reorderable;
		:rowHeightPt: rowHeightPt;
		:minWidthPt: minWidthPt;
		:heightPt: heightPt;
		:showBorder: showBorder;
		:onSelect: onSelect;
		:onReorder: onReorder;
		:onRightClick: onRightClick;
		:tooltip: tooltip;

		bodyNode: ListBody(
			onRowSelect: local Function(Int is idx){
				:selectedIndex: idx;
				local Function is cb: :onSelect;
				cb(idx);
			},
			onRowReorder: local Function(Int is fromIdx, Int is toIdx){
				:selectedIndex: bodyNode:selectedIndex;
				local Function is rcb: :onReorder;
				rcb(fromIdx, toIdx);
			},
			onRowRightClick: local Function(Int is idx, Int is x, Int is y){
				:selectedIndex: idx;
				local Function is rccb: :onRightClick;
				rccb(idx, x, y);
			}
		);
		bodyScroll: ScrollView(child: bodyNode, horizontal: true, compact: true, showEndCaps: true, showJumpButtons: true);
		addChild(child: bodyScroll);
		if { items:length() == 0 } then {
			local [String] is initItems: itemsEmitter:current();
			if { initItems:length() > 0 } then {
				:items: Array(initItems);
			}
			itemsEmitter:collect(onEmit: local Function([String] is next){
				setItems(next: Array(next));
				invalidate();
			});
		}
		syncBody();
	}

	## Returns `true` if this node can accept keyboard focus.
	replace Function of Boolean is canFocus(){ return visible; }
	## Returns `true` if this node currently holds keyboard focus.
	replace Function of Boolean is isFocused(){ return focused; }
	## Updates keyboard focus state to [next].
	replace Function is setFocused(Boolean is next){ focused: next; }

	local Function is syncBody(){
		bodyNode:items: items;
		bodyNode:selectedIndex: selectedIndex;
		bodyNode:reorderable: reorderable;
		bodyNode:rowHeight: rowHeightPx();
	}

	## Replaces the list items and clamps [selectedIndex].
	Function is setItems(Array of String is next){
		items: next;
		if { selectedIndex >= items:length() } then {
			selectedIndex: items:length() - 1;
		}
		bodyNode:hoverIdx: -1;
		syncBody();
		layoutDirty: true;
	}

	## Updates [selectedIndex] if within bounds (`-1` clears selection).
	Function is setSelectedIndex(Int is index){
		if { index < -1 || index >= items:length() } then { return; }
		selectedIndex: index;
		bodyNode:selectedIndex: index;
	}

	local Function of Int is rowHeightPx(){
		local Float is uiSf: activeTheme:sizes:uiScaleFactor;
		if { rowHeightPt > 0.0 } then {
			local Int is h: px(pt: rowHeightPt * uiSf);
			return if({ h < 16 }, { 16 }, { h });
		}
		local Int is fpx: px(pt: activeTheme:sizes:baseTextPt * uiSf);
		local Int is pad: px(pt: activeTheme:sizes:compactControlPaddingPt * uiSf);
		local Int is h: fpx + pad * 2 + 2;
		return if({ h < 18 }, { 18 }, { h });
	}

	local Function of Int is insetPx(){
		return if({ showBorder }, { 1 }, { 0 });
	}

	## Measures the desired size of this node within [c].
	replace Function of Size is onMeasure(Constraints is c){
		local Float is uiSf: activeTheme:sizes:uiScaleFactor;
		local Int is rh: rowHeightPx();
		local Int is ins: insetPx();
		local Int is padX: px(pt: activeTheme:sizes:controlPaddingPt * uiSf) * 2 + 4;
		local Int is gripSpace: if({ reorderable }, { px(pt: 16.0 * uiSf) }, { 0 });
		local Int is maxTextW: px(pt: minWidthPt * uiSf);
		local Int is fpx: px(pt: activeTheme:sizes:baseTextPt * uiSf);
		local Int is i: 0;
		while { i < items:length() } {
			local Int is tw: DrawContext:measureWidth(text: items:get(index: i), pixelHeight: fpx) + padX + gripSpace + ins * 2;
			if { tw > maxTextW } then { maxTextW: tw; }
			i: i + 1;
		}
		local Int is prefW: c:clampW(w: maxTextW);
		local Int is contentH: items:length() * rh + ins * 2;
		local Int is prefH: if({ heightPt > 0.0 }, { px(pt: heightPt * uiSf) }, { contentH });
		return Size(width: prefW, height: c:clampH(h: prefH));
	}

	## Arranges this node and its children inside [bounds].
	replace Function is onArrange(Rect is bounds){
		local Int is ins: insetPx();
		local Int is innerW: bounds:width - ins * 2;
		local Int is innerH: bounds:height - ins * 2;
		if { innerW < 0 } then { innerW: 0; }
		if { innerH < 0 } then { innerH: 0; }
		bodyNode:rowHeight: rowHeightPx();
		bodyScroll:measure(c: Constraints(minW: innerW, maxW: innerW, minH: innerH, maxH: innerH));
		bodyScroll:arrange(bounds: Rect(x: bounds:x + ins, y: bounds:y + ins, width: innerW, height: innerH));
	}

	## Paints this node onto [ctx].
	replace Function is onPaint(DrawContext is ctx){
		if { bounds:width <= 0 || bounds:height <= 0 } then { return; }
		if { showBorder } then {
			local Float is sf: activeScale:factor * activeTheme:sizes:uiScaleFactor;
			local EffectConfig is fx: if({ focused }, { activeTheme:effects:containerFocus }, { EffectConfig() });
			activeTheme:surface:render(ctx: ctx, x: bounds:x, y: bounds:y, w: bounds:width, h: bounds:height, scaleFactor: sf, effect: fx);
		}
	}

	## Handles the handle event callback with [ev].
	replace Function of Boolean is onHandleEvent(InputEvent is ev){
		local ParsedEvent is pe: ParsedEvent:from(ev: ev);
		if { pe:kind == 4 && pe:pressed && focused && items:length() > 0 } then {
			local Int is n: items:length();
			if { pe:key == KeyCode:UP } then {
				local Int is next: if({ selectedIndex <= 0 }, { 0 }, { selectedIndex - 1 });
				setSelectedIndex(index: next);
				local Function is scb: onSelect;
				scb(next);
				return true;
			}
			if { pe:key == KeyCode:DOWN } then {
				local Int is next: if({ selectedIndex < 0 }, { 0 }, { if({ selectedIndex >= n - 1 }, { n - 1 }, { selectedIndex + 1 }) });
				setSelectedIndex(index: next);
				local Function is scb: onSelect;
				scb(next);
				return true;
			}
			if { pe:key == KeyCode:HOME } then {
				setSelectedIndex(index: 0);
				local Function is scb: onSelect;
				scb(0);
				return true;
			}
			if { pe:key == KeyCode:END } then {
				setSelectedIndex(index: n - 1);
				local Function is scb: onSelect;
				scb(n - 1);
				return true;
			}
		}
		return consumePointerOrGesture(ev: ev, includeAxis: true);
	}
}
