#! Package base:scrap
#! Option-list dropdown built on [DropdownBase] with a compact [ScrollView] popup.

Class of DropdownBase is SelectDropdown{
	replace [String] is namespace: ['base', 'scrap'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'suit', [AccessibleRole, InputEvent]],
		['base', 'fabric', DrawContext],
		['base', 'suit', EffectConfig],
		['base', 'suit', 'layout', [Node, Size, Rect, Constraints]],
		['base', 'scrap', [DropdownBase, ParsedEvent, ScrollView, SelectPopupList, Triangle, Icon]]
	];

	Array of String is options: Array();

	## Returns the semantic accessibility role (`DROPDOWN`).
	replace Function of AccessibleRole is accessibleRole(){ return AccessibleRole:DROPDOWN; }
	Int is selectedIndex: 0;
	Int is hoverIndex: -1;
	Float is itemHeightPt: -1.0;
	Float is maxPopupHeightPt: -1.0;
	Float is popupExtraWidthPt: 0.0;
	String is chevronIconSvg: '';
	Boolean is compact: false;
	Function is onSelect: local Function(Int is idx){};

	local ScrollView is popupScroll: (compact: true, showEndCaps: true, showJumpButtons: false);
	local SelectPopupList is defaultPopupList: ();
	local Boolean is usingCustomPopupContent: false;
	local Boolean is popupLayoutDirty: true;
	local Rect is lastPopupRect: ();

	## Initializes a new [SelectDropdown] instance with [options].
	replace Function is init(
		Array of String is options: Array(),
		Int is selectedIndex: 0,
		Boolean is compact: false,
		Function is onSelect: local Function(Int is idx){}
	){
		:options: options;
		:selectedIndex: selectedIndex;
		:compact: compact;
		:onSelect: onSelect;
		popupWidthPt: 100.0;
		defaultPopupList: SelectPopupList(
			onPick: local Function(Int is idx){
				:selectedIndex: idx;
				close();
				:onSelect(idx);
			}
		);
		popupScroll: ScrollView(child: defaultPopupList, compact: true, showEndCaps: true, showJumpButtons: false);
		updatePopupHeight();
	}

	## Replaces the popup scroll content with a custom [Node] (used by subclasses like [MultiCheckDropdown]).
	Function is setPopupContent(Node is content){
		usingCustomPopupContent: true;
		if { popupScroll:children:length() > 0 } then {
			popupScroll:children:set(index: 0, item: content);
		} else {
			popupScroll:addChild(child: content);
		}
		popupLayoutDirty: true;
	}

	local Function of Float is effItemHeightPt(){
		if { itemHeightPt >= 0.0 } then { return itemHeightPt; }
		return activeTheme:sizes:baseTextPt + (activeTheme:sizes:compactControlPaddingPt * 2.0);
	}

	## Computes [popupHeightPt] capped to [maxPopupHeightPt] and snapped cleanly to whole rows.
	Function is updatePopupHeight(){
		local Float is padPt: activeTheme:sizes:compactControlPaddingPt;
		local Float is rowPt: effItemHeightPt();
		local Int is count: if({ options:length() > 0 }, { options:length() }, { 1 });
		local Float is hPt: (count as Float) * rowPt + (padPt * 2.0) + 4.0;
		if { usingCustomPopupContent && popupScroll:children:length() > 0 } then {
			local Node is content: popupScroll:children:get(index: 0);
			content:applyTheme(theme: activeTheme);
			content:setScale(scale: activeScale);
			local Size is csz: content:measure(c: Constraints(minW: 0, maxW: 1000000, minH: 0, maxH: Constraints:UNBOUNDED));
			local Float is sf: activeScale:factor * activeTheme:sizes:uiScaleFactor;
			if { sf <= 0.0 } then { sf: 1.0; }
			hPt: ((csz:height as Float) / sf) + (padPt * 2.0) + 4.0;
		}
		if { maxPopupHeightPt > 0.0 && hPt > maxPopupHeightPt } then {
			local Int is maxRows: ((:maxPopupHeightPt - (padPt * 2.0) - 4.0) / rowPt) as Int;
			if { maxRows < 1 } then { maxRows: 1; }
			hPt: (maxRows as Float) * rowPt + (padPt * 2.0) + 4.0;
		}
		popupHeightPt: hPt;
	}

	## Measures the desired size of this node within [c].
	replace Function of Size is onMeasure(Constraints is c){
		updatePopupHeight();
		local Float is uiSf: activeTheme:sizes:uiScaleFactor;
		local Int is ph: px(pt: activeTheme:sizes:baseTextPt * uiSf);
		local Int is maxW: px(pt: (activeTheme:sizes:baseTextPt * 4.8) * uiSf);
		local Int is i: 0;
		while { i < options:length() } {
			local Int is tw: DrawContext:measureWidth(text: options:get(index: i, default: ''), pixelHeight: ph);
			if { tw > maxW } then { maxW: tw; }
			i: i + 1;
		}
		local Float is extraPt: if({ compact }, {
			(activeTheme:sizes:compactControlPaddingPt * 2.0) + (activeTheme:sizes:baseTextPt * 0.7) + 6.0
		}, {
			(activeTheme:sizes:controlPaddingPt * 2.0) + (activeTheme:sizes:baseTextPt * 0.7) + 10.0
		});
		local Float is sf: activeScale:factor * uiSf;
		if { sf <= 0.0 } then { sf: 1.0; }
		local Float is sbPt: if({ maxPopupHeightPt > 0.0 && (:options:length() as Float) * effItemHeightPt() > maxPopupHeightPt }, {
			activeTheme:sizes:compactScrollbarSizePt + 2.0
		}, {
			if({ viewportH > 0 && px(pt: popupHeightPt * uiSf) > (viewportH - 80) }, {
				activeTheme:sizes:compactScrollbarSizePt + 2.0
			}, { 0.0 })
		});
		local Float is popW: ((maxW as Float) / sf) + extraPt + popupExtraWidthPt + sbPt;
		local Float is minPopW: activeTheme:sizes:baseTextPt * 10.0;
		popupWidthPt: if({ popW < minPopW }, { minPopW }, { popW });
		local Int is w: maxW + px(pt: extraPt * uiSf);
		local Float is vPadPt: if({ compact }, { activeTheme:sizes:compactControlPaddingPt * 0.5 }, { activeTheme:sizes:controlPaddingPt });
		local Int is h: DrawContext:measureHeight(pixelHeight: ph) + px(pt: vPadPt * 2.0 * uiSf);
		return Size(width: c:clampW(w: w), height: c:clampH(h: h));
	}

	local Function is syncPopupScroll(Rect is popupRect){
		if { !usingCustomPopupContent } then {
			defaultPopupList:options: options;
			defaultPopupList:selectedIndex: selectedIndex;
			defaultPopupList:itemHeightPt: itemHeightPt;
		}
		local Int is pad: px(pt: activeTheme:sizes:compactControlPaddingPt * activeTheme:sizes:uiScaleFactor);
		local Int is ix: popupRect:x + pad;
		local Int is iy: popupRect:y + pad;
		local Int is iw: popupRect:width - (pad * 2);
		local Int is ih: popupRect:height - (pad * 2);
		if { iw < 1 } then { iw: 1; }
		if { ih < 1 } then { ih: 1; }
		if { popupLayoutDirty || lastPopupRect:x != ix || lastPopupRect:y != iy || lastPopupRect:width != iw || lastPopupRect:height != ih } then {
			popupScroll:applyTheme(theme: activeTheme);
			popupScroll:setScale(scale: activeScale);
			popupScroll:measure(c: Constraints(minW: iw, maxW: iw, minH: ih, maxH: ih));
			popupScroll:arrange(bounds: Rect(x: ix, y: iy, width: iw, height: ih));
			lastPopupRect: Rect(x: ix, y: iy, width: iw, height: ih);
			popupLayoutDirty: false;
		}
	}

	replace Function is onOpen(){
		popupLayoutDirty: true;
	}

	## Handles the paint trigger callback with [ctx].
	replace Function is onPaintTrigger(DrawContext is ctx){
		local Float is uiSf: activeTheme:sizes:uiScaleFactor;
		local Float is sf: activeScale:factor * uiSf;
		local EffectConfig is fx: if({ hovered || isOpen }, { activeTheme:effects:hover }, { EffectConfig() });
		activeTheme:button:render(ctx: ctx, x: bounds:x, y: bounds:y, w: bounds:width, h: bounds:height, scaleFactor: sf, effect: fx);

		local Int is ph: px(pt: activeTheme:sizes:baseTextPt * uiSf);
		local Int is fg: activeTheme:foreground:background:fill:baseColorA():toArgb();
		local String is label: if({ selectedIndex >= 0 && selectedIndex < options:length() }, {
			options:get(index: selectedIndex, default: '')
		}, { '' });
		local Int is th: DrawContext:measureHeight(pixelHeight: ph);
		local Int is leftPad: if({ compact }, { px(pt: activeTheme:sizes:compactControlPaddingPt * 1.5 * uiSf) }, { 8 });
		ctx:drawText(x: bounds:x + leftPad, y: bounds:y + ((bounds:height - th) / 2), text: label, color: fg, pixelHeight: ph);

		# Down indicator on the right (built-in Triangle primitive or custom SVG Icon override)
		local Int is padX: px(pt: (if({ compact }, { activeTheme:sizes:compactControlPaddingPt }, { activeTheme:sizes:controlPaddingPt })) * uiSf);
		local Int is chevSz: px(pt: (activeTheme:sizes:baseTextPt * 0.7) * uiSf);
		if { chevSz < 5 } then { chevSz: 5; }
		local Int is cx: bounds:x + bounds:width - padX - chevSz;
		local Int is cy: bounds:y + ((bounds:height - chevSz) / 2);
		if { chevronIconSvg != '' } then {
			Icon:draw(ctx: ctx, svg: chevronIconSvg, x: cx, y: cy, w: chevSz, h: chevSz, tint: activeTheme:foreground);
		} else {
			Triangle:draw(ctx: ctx, x: cx, y: cy, w: chevSz, h: chevSz, color: fg, direction: Triangle:DOWN);
		}
	}

	## Steps animations on this dropdown and its [popupScroll] subtree.
	replace Function of Boolean is stepAnimations(Int is nowMs){
		local Boolean is active: anim:step(nowMs: nowMs);
		if { popupScroll:stepAnimations(nowMs: nowMs) } then {
			active: true;
		}
		local Int is i: 0;
		while { i < children:length() } {
			if { children:get(index: i):stepAnimations(nowMs: nowMs) } then {
				active: true;
			}
			i++;
		}
		return active;
	}

	## Handles the paint popup callback with [ctx], [popupRect].
	replace Function is onPaintPopup(DrawContext is ctx, Rect is popupRect){
		updatePopupHeight();
		syncPopupScroll(popupRect: popupRect);
		popupScroll:paint(ctx: ctx);
	}

	## Handles the popup event callback with [ev], [popupRect].
	replace Function of Boolean is onPopupEvent(InputEvent is ev, Rect is popupRect){
		syncPopupScroll(popupRect: popupRect);
		if { popupScroll:onEvent(ev: ev) } then {
			return true;
		}
		local ParsedEvent is pe: ParsedEvent:from(ev: ev);
		return popupRect:contains(px: pe:x, py: pe:y);
	}
}
