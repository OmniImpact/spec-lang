#! Package base:scrap
#! Generic standalone tab bar rendered over a [Theme:groove] background.
#! Can be used anywhere standalone, or attached to a [TabContainer] on any [TabEdge].

Class of Node is TabBar{
	replace [String] is namespace: ['base', 'scrap'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'suit', [AccessibleRole, InputEvent, KeyCode]],
		['base', 'fabric', [DrawContext, StrokeStyle]],
		['base', 'fabric', 'svg', SvgRenderer],
		['base', 'suit', [EffectConfig, Material, MaterialBackground, MaterialEdge, MaterialLayer, MaterialBlendMode, MaterialBlendShape]],
		['base', 'suit', 'layout', [Node, Size, Rect, Constraints, Axis]],
		['base', 'scrap', [DragDropState, Gripper, TabEdge, ParsedEvent]]
	];

	held String is ICON_CLOSE_SVG: "<svg viewBox=\"0 0 16 16\"><path d=\"M4.5 4.5L11.5 11.5M11.5 4.5L4.5 11.5\" fill=\"none\" stroke=\"#ffffff\" stroke-width=\"1.7\" stroke-linecap=\"round\"/></svg>";

	Array of String is tabs: Array();
	Array of Int is tabDotColors: Array();
	Int is selectedIndex: 0;
	Int is hoverIndex: -1;
	Axis is axis: Axis:HORIZONTAL;
	TabEdge is attachedEdge: TabEdge:TOP;
	Boolean is attachedToSurface: false;
	Boolean is useBackgroundSurface: false;
	Float is tabPadXPt: -1.0;
	Float is tabPadYPt: -1.0;
	Float is gapPt: -1.0;
	Boolean is draggable: false;
	Boolean is closable: false;
	Boolean is compact: false;
	String is dragPayloadPrefix: '';
	Function is onSelect: local Function(Int is idx){};
	Function is onReorder: local Function(Int is fromIdx, Int is toIdx){};
	Function is onRightClickTab: local Function(Int is idx, Int is x, Int is y){};
	Function is onCloseTab: local Function(Int is idx){};

	Boolean is overflowing: false;
	Int is scrollOffset: 0;
	Int is maxScroll: 0;
	Boolean is menuOpen: false;
	Boolean is focused: false;
	Int is menuHoverIndex: -1;
	Rect is stripRect: ();
	Rect is leftBtnRect: ();
	Rect is menuBtnRect: ();
	Rect is rightBtnRect: ();
	Rect is menuPopupRect: ();

	local Array of Rect is tabRects: Array();
	local Array of Int is offscreenIndices: Array();
	local Array of Boolean is tabEnabled: Array();
	local Int is hoverControl: 0;
	local Int is hoverCloseIndex: -1;
	local Int is pressedCloseIndex: -1;
	local Boolean is suppressNextRelease: false;
	local Int is dragTabIdx: -1;
	local Int is dragTargetIdx: -1;
	local Int is dragStartX: 0;
	local Int is dragStartY: 0;
	local Boolean is dragActive: false;

	## Initializes a new [TabBar] instance with [tabs].
	replace Function is init(
		Array of String is tabs: Array(),
		Int is selectedIndex: 0,
		Axis is axis: Axis:HORIZONTAL,
		Boolean is draggable: false,
		Boolean is closable: false,
		Boolean is useBackgroundSurface: false,
		Function is onSelect: local Function(Int is idx){},
		Function is onReorder: local Function(Int is fromIdx, Int is toIdx){},
		Function is onRightClickTab: local Function(Int is idx, Int is x, Int is y){},
		Function is onCloseTab: local Function(Int is idx){},
		Boolean is compact: false,
		String is dragPayloadPrefix: ''
	){
		:tabs: tabs;
		:selectedIndex: selectedIndex;
		:useBackgroundSurface: useBackgroundSurface;
		:axis: axis;
		:draggable: draggable;
		:closable: closable;
		:compact: compact;
		:dragPayloadPrefix: dragPayloadPrefix;
		:onSelect: onSelect;
		:onReorder: onReorder;
		:onRightClickTab: onRightClickTab;
		:onCloseTab: onCloseTab;
		tabRects: Array();
		tabEnabled: Array();
	}

	## Returns `true` when is tab enabled ([idx]).
	Function of Boolean is isTabEnabled(Int is idx){
		if { idx < 0 || idx >= tabs:length() } then { return false; }
		if { idx >= tabEnabled:length() } then { return true; }
		return tabEnabled:get(index: idx, default: true);
	}

	## Sets an optional status dot ARGB color for tab [idx] (`0` clears the dot).
	Function is setTabDot(Int is idx, Int is argbColor){
		if { idx < 0 || idx >= tabs:length() } then { return; }
		while { tabDotColors:length() < tabs:length() } {
			tabDotColors:add(item: 0);
		}
		tabDotColors:set(index: idx, item: argbColor);
		invalidate();
	}

	## Sets tab enabled using [idx], [enabled].
	Function is setTabEnabled(Int is idx, Boolean is enabled){
		if { idx < 0 || idx >= tabs:length() } then { return; }
		while { tabEnabled:length() < tabs:length() } {
			tabEnabled:add(item: true);
		}
		tabEnabled:set(index: idx, item: enabled);
	}

	## Returns `true` if this node can accept keyboard focus.
	replace Function of Boolean is canFocus(){ return tabs:length() > 0; }
	## Returns `true` if this node currently holds keyboard focus.
	replace Function of Boolean is isFocused(){ return focused; }
	## Updates keyboard focus state to [next].
	replace Function is setFocused(Boolean is next){ focused: next; }

	## Sets selected index using [idx].
	Function is setSelectedIndex(Int is idx){
		if { idx >= 0 && idx < tabs:length() && isTabEnabled(idx: idx) } then {
			selectedIndex: idx;
			ensureTabVisible(idx: idx);
		}
	}

	local Function of Float is tabTextPt(){
		if { compact } then { return activeTheme:sizes:baseTextPt * 0.85; }
		return activeTheme:sizes:baseTextPt;
	}

	local Function of Int is tabHeightPx(){
		local Float is uiSf: activeTheme:sizes:uiScaleFactor;
		local Float is sf: activeScale:factor * uiSf;
		local Float is txtPt: tabTextPt();
		local Int is ph: px(pt: txtPt * uiSf);
		local Int is contentH: DrawContext:measureHeight(pixelHeight: ph);
		if { closable } then {
			local Int is cs: closeBtnSizePx();
			if { cs > contentH } then { contentH: cs; }
		}
		if { draggable } then {
			local Int is gh: Gripper:shared:gridHeightPx(rows: 3, baseTextPt: txtPt, scaleFactor: sf);
			if { gh > contentH } then { contentH: gh; }
		}
		local Float is defPadYPt: if({ compact }, { activeTheme:sizes:compactControlPaddingPt * 0.9 }, { activeTheme:sizes:controlPaddingPt * 1.5 });
		local Float is pyPt: if({ tabPadYPt >= 0.0 }, { tabPadYPt }, { defPadYPt });
		local Int is borderPx: px(pt: activeTheme:surface:resolvedEdge():thicknessPt * uiSf);
		return contentH + (px(pt: pyPt * uiSf) * 2) + (borderPx * 2);
	}

	local Function of Int is gripReservePx(){
		if { !draggable } then { return 0; }
		local Float is sf: activeScale:factor * activeTheme:sizes:uiScaleFactor;
		local Float is txtPt: tabTextPt();
		local Int is gripW: Gripper:shared:gridWidthPx(cols: 2, baseTextPt: txtPt, scaleFactor: sf);
		local Float is gapPt: if({ compact }, { activeTheme:sizes:compactControlPaddingPt }, { activeTheme:sizes:controlPaddingPt });
		return gripW + px(pt: gapPt * activeTheme:sizes:uiScaleFactor);
	}

	local Function of Int is tabPadXPx(){
		local Float is uiSf: activeTheme:sizes:uiScaleFactor;
		local Float is defPadXPt: if({ compact }, { activeTheme:sizes:compactControlPaddingPt * 1.4 }, { activeTheme:sizes:controlPaddingPt * 2.0 });
		local Float is pxPt: if({ tabPadXPt >= 0.0 }, { tabPadXPt }, { defPadXPt });
		return px(pt: pxPt * uiSf);
	}

	local Function of Int is closeBtnSizePx(){
		local Float is uiSf: activeTheme:sizes:uiScaleFactor;
		local Int is ph: px(pt: tabTextPt() * uiSf);
		local Int is cs: DrawContext:measureHeight(pixelHeight: ph);
		if { cs < 12 } then { cs: 12; }
		return cs;
	}

	local Function of Int is closeReservePx(){
		if { !closable } then { return 0; }
		return closeBtnSizePx() + tabPadXPx();
	}

	local Function of Rect is closeBtnRectForTab(Rect is tr){
		local Int is padX: tabPadXPx();
		local Int is cs: closeBtnSizePx();
		local Int is cx: tr:x + tr:width - padX - cs;
		local Int is cy: tr:y + ((tr:height - cs) / 2);
		return Rect(x: cx, y: cy, width: cs, height: cs);
	}

	local Function of Int is dotReservePx(Int is idx, Int is ph){
		if { idx < 0 || idx >= tabDotColors:length() } then { return 0; }
		if { tabDotColors:get(index: idx, default: 0) == 0 } then { return 0; }
		local Int is dotSz: (ph * 45) / 100;
		if { dotSz < 6 } then { dotSz: 6; }
		local Int is gap: ph / 3;
		if { gap < 4 } then { gap: 4; }
		return gap + dotSz;
	}

	replace Function of AccessibleRole is accessibleRole(){ return AccessibleRole:TAB_BAR; }

	local Function of Int is tabWidthPx(String is label, Int is idx: -1){
		local Float is uiSf: activeTheme:sizes:uiScaleFactor;
		local Int is ph: px(pt: tabTextPt() * uiSf);
		return DrawContext:measureWidth(text: label, pixelHeight: ph, bold: true) + (tabPadXPx() * 2) + gripReservePx() + closeReservePx() + dotReservePx(
			idx: idx,
			ph: ph
		);
	}

	local Function of Int is groovePadPx(){
		if { attachedToSurface } then { return 0; }
		local Int is p: px(pt: (activeTheme:sizes:containerPaddingPt * 0.25) * activeTheme:sizes:uiScaleFactor);
		return if({ p < 1 }, { 1 }, { p });
	}

	local Function of Int is grooveBorderPx(){
		local MaterialEdge is ed: activeTheme:groove:resolvedEdge();
		if { ed:style == StrokeStyle:NONE || ed:thicknessPt <= 0.0 } then { return 0; }
		local Int is thPx: px(pt: ed:thicknessPt * activeTheme:sizes:uiScaleFactor);
		return if({ thPx < 1 }, { 1 }, { thPx });
	}

	local Function of Int is padTopPx(){
		if { attachedToSurface } then { return 0; }
		if { attachedEdge == TabEdge:BOTTOM } then { return grooveBorderPx(); }
		return groovePadPx();
	}

	local Function of Int is padBottomPx(){
		if { attachedToSurface } then { return 0; }
		if { attachedEdge == TabEdge:TOP } then { return grooveBorderPx(); }
		return groovePadPx();
	}

	local Function of Int is padLeftPx(){
		if { attachedToSurface } then { return 0; }
		if { attachedEdge == TabEdge:RIGHT } then { return grooveBorderPx(); }
		return groovePadPx();
	}

	local Function of Int is padRightPx(){
		if { attachedToSurface } then { return 0; }
		if { attachedEdge == TabEdge:LEFT } then { return grooveBorderPx(); }
		return groovePadPx();
	}

	## Measures the desired size of this node within [c].
	replace Function of Size is onMeasure(Constraints is c){
		local Int is padL: padLeftPx();
		local Int is padR: padRightPx();
		local Int is padT: padTopPx();
		local Int is padB: padBottomPx();
		local Int is th: tabHeightPx();
		local Int is totalMain: if({ axis == Axis:HORIZONTAL }, { padL + padR }, { padT + padB });
		local Int is maxCross: 0;
		local Int is i: 0;
		while { i < tabs:length() } {
			local Int is tw: tabWidthPx(label: tabs:get(index: i, default: ''), idx: i);
			if { axis == Axis:HORIZONTAL } then {
				totalMain: totalMain + tw;
				if { th > maxCross } then { maxCross: th; }
			} else {
				totalMain: totalMain + th;
				if { tw > maxCross } then { maxCross: tw; }
			}
			i: i + 1;
		}
		local Int is w: if({ axis == Axis:HORIZONTAL }, { totalMain }, { maxCross + padL + padR });
		local Int is h: if({ axis == Axis:HORIZONTAL }, { maxCross + padT + padB }, { totalMain });
		return Size(width: c:clampW(w: w), height: c:clampH(h: h));
	}

	local Function is recomputeHorizontalTabs(Int is startX, Int is y, Int is rH, Int is gap){
		tabRects:clear();
		local Int is cursor: 0;
		local Int is i: 0;
		while { i < tabs:length() } {
			local String is lbl: tabs:get(index: i, default: '');
			local Int is tw: tabWidthPx(label: lbl, idx: i);
			tabRects:add(item: Rect(x: startX + cursor - scrollOffset, y: y, width: tw, height: rH));
			cursor: cursor + tw + gap;
			i: i + 1;
		}
	}

	local Function is scrollBy(Int is delta){
		if { !overflowing } then { return; }
		scrollOffset: scrollOffset + delta;
		if { scrollOffset < 0 } then { scrollOffset: 0; }
		if { scrollOffset > maxScroll } then { scrollOffset: maxScroll; }
		recomputeHorizontalTabs(startX: stripRect:x, y: stripRect:y, rH: stripRect:height, gap: 0);
	}

	## Executes ensure tab visible with [idx].
	Function is ensureTabVisible(Int is idx){
		if { !overflowing || idx < 0 || idx >= tabs:length() } then { return; }
		local Int is cursor: 0;
		local Int is i: 0;
		while { i < idx } {
			cursor: cursor + tabWidthPx(label: tabs:get(index: i, default: ''), idx: i);
			i: i + 1;
		}
		local Int is tw: tabWidthPx(label: tabs:get(index: idx, default: ''), idx: idx);
		local Int is tabStart: cursor;
		local Int is tabEnd: cursor + tw;
		if { tabStart - scrollOffset < 0 } then {
			scrollOffset: tabStart;
		} else {
			if { tabEnd - scrollOffset > stripRect:width } then {
				scrollOffset: tabEnd - stripRect:width;
			}
		}
		if { scrollOffset < 0 } then { scrollOffset: 0; }
		if { scrollOffset > maxScroll } then { scrollOffset: maxScroll; }
		recomputeHorizontalTabs(startX: stripRect:x, y: stripRect:y, rH: stripRect:height, gap: 0);
	}

	## Arranges this node and its children inside [bounds].
	replace Function is onArrange(Rect is bounds){
		tabRects:clear();
		local Int is padL: padLeftPx();
		local Int is padR: padRightPx();
		local Int is padT: padTopPx();
		local Int is padB: padBottomPx();
		local Int is th: tabHeightPx();
		if { axis == Axis:HORIZONTAL } then {
			local Int is rH: bounds:height - (padT + padB);
			if { rH < th } then { rH: th; }
			local Int is totalW: 0;
			local Int is i: 0;
			while { i < tabs:length() } {
				totalW: totalW + tabWidthPx(label: tabs:get(index: i, default: ''), idx: i);
				i: i + 1;
			}
			local Int is availW: bounds:width - (padL + padR);
			if { availW < 0 } then { availW: 0; }
			local Int is by: bounds:y + padT;
			if { tabs:length() > 0 && totalW > availW } then {
				overflowing: true;
				local Int is btnW: th;
				if { btnW * 3 > availW } then { btnW: availW / 3; }
				if { btnW < 0 } then { btnW: 0; }
				leftBtnRect: Rect(x: bounds:x + padL, y: by, width: btnW, height: rH);
				local Int is rightX: bounds:x + bounds:width - padR - btnW;
				rightBtnRect: Rect(x: rightX, y: by, width: btnW, height: rH);
				local Int is menuX: rightX - btnW;
				menuBtnRect: Rect(x: menuX, y: by, width: btnW, height: rH);
				local Int is stripX: leftBtnRect:x + leftBtnRect:width;
				local Int is stripW: menuX - stripX;
				if { stripW < 0 } then { stripW: 0; }
				stripRect: Rect(x: stripX, y: by, width: stripW, height: rH);
				maxScroll: totalW - stripW;
				if { maxScroll < 0 } then { maxScroll: 0; }
				if { scrollOffset < 0 } then { scrollOffset: 0; }
				if { scrollOffset > maxScroll } then { scrollOffset: maxScroll; }
				recomputeHorizontalTabs(startX: stripX, y: by, rH: rH, gap: 0);
			} else {
				overflowing: false;
				scrollOffset: 0;
				maxScroll: 0;
				menuOpen: false;
				leftBtnRect: Rect();
				menuBtnRect: Rect();
				rightBtnRect: Rect();
				stripRect: Rect(x: bounds:x + padL, y: by, width: availW, height: rH);
				recomputeHorizontalTabs(startX: bounds:x + padL, y: by, rH: rH, gap: 0);
			}
			return;
		}

		overflowing: false;
		scrollOffset: 0;
		maxScroll: 0;
		menuOpen: false;
		leftBtnRect: Rect();
		menuBtnRect: Rect();
		rightBtnRect: Rect();
		stripRect: Rect();
		local Int is cursor: 0;
		local Int is i: 0;
		while { i < tabs:length() } {
			local String is lbl: tabs:get(index: i, default: '');
			local Int is tw: tabWidthPx(label: lbl, idx: i);
			local Int is rW: bounds:width - (padL + padR);
			if { rW < tw } then { rW: tw; }
			tabRects:add(item: Rect(x: bounds:x + padL, y: bounds:y + padT + cursor, width: rW, height: th));
			cursor: cursor + th;
			i: i + 1;
		}
	}

	local Function of Float is blendAngleForEdge(TabEdge is edge){
		if { edge == TabEdge:BOTTOM } then { return 270.0; }
		if { edge == TabEdge:LEFT } then { return 0.0; }
		if { edge == TabEdge:RIGHT } then { return 180.0; }
		return 90.0;
	}

	## Returns the layout bounds of the currently selected tab, or an empty [Rect].
	Function of Rect is selectedTabRect(){
		if { selectedIndex >= 0 && selectedIndex < tabRects:length() } then {
			local Rect is tr: tabRects:get(index: selectedIndex);
			if { !overflowing } then { return tr; }
			local Int is x0: if({ tr:x > stripRect:x }, { tr:x }, { stripRect:x });
			local Int is x1: if({ tr:x + tr:width < stripRect:x + stripRect:width }, { tr:x + tr:width }, { stripRect:x + stripRect:width });
			if { x1 > x0 } then {
				return Rect(x: x0, y: tr:y, width: x1 - x0, height: tr:height);
			}
		}
		return Rect();
	}

	local Function is drawArrow(DrawContext is ctx, Int is dir, Rect is r, Int is color){
		local Int is cx: r:x + (r:width / 2);
		local Int is cy: r:y + (r:height / 2);
		if { dir == 0 } then {
			# Down arrow
			ctx:fillRect(x: cx - 3, y: cy - 1, w: 7, h: 1, color: color);
			ctx:fillRect(x: cx - 2, y: cy, w: 5, h: 1, color: color);
			ctx:fillRect(x: cx - 1, y: cy + 1, w: 3, h: 1, color: color);
			ctx:fillRect(x: cx, y: cy + 2, w: 1, h: 1, color: color);
			return;
		}
		if { dir < 0 } then {
			# Left arrow
			ctx:fillRect(x: cx - 2, y: cy, w: 1, h: 1, color: color);
			ctx:fillRect(x: cx - 1, y: cy - 1, w: 1, h: 3, color: color);
			ctx:fillRect(x: cx, y: cy - 2, w: 1, h: 5, color: color);
			ctx:fillRect(x: cx + 1, y: cy - 3, w: 1, h: 7, color: color);
			return;
		}
		# Right arrow
		ctx:fillRect(x: cx - 1, y: cy - 3, w: 1, h: 7, color: color);
		ctx:fillRect(x: cx, y: cy - 2, w: 1, h: 5, color: color);
		ctx:fillRect(x: cx + 1, y: cy - 1, w: 1, h: 3, color: color);
		ctx:fillRect(x: cx + 2, y: cy, w: 1, h: 1, color: color);
	}

	local Function is paintControlBtn(
		DrawContext is ctx,
		Rect is r,
		Int is dir,
		Boolean is hovered,
		Boolean is active,
		Boolean is enabled,
		Float is sf,
		Int is fg,
		Int is muted
	){
		if { r:width <= 0 || r:height <= 0 } then { return; }
		local EffectConfig is fx: if({ active }, { activeTheme:effects:active }, {
			if({ hovered && enabled }, { activeTheme:effects:hover }, { EffectConfig() })
		});
		if { attachedToSurface } then {
			local Material is btnMat: (
				name: 'tabControlBtn',
				background: activeTheme:button:resolvedBackground(),
				edge: MaterialEdge(style: StrokeStyle:NONE, thicknessPt: 0.0),
				layer: activeTheme:button:resolvedLayer()
			);
			btnMat:render(ctx: ctx, x: r:x, y: r:y, w: r:width, h: r:height, scaleFactor: sf, effect: fx, useCache: false);
			local MaterialEdge is ed: activeTheme:surface:resolvedEdge();
			if { ed:style != StrokeStyle:NONE && ed:thicknessPt > 0.0 } then {
				local Int is thPx: px(pt: ed:thicknessPt * activeTheme:sizes:uiScaleFactor);
				if { thPx < 1 } then { thPx: 1; }
				local Int is ec: ed:color:toArgb();
				if { attachedEdge != TabEdge:TOP } then { ctx:fillRect(x: r:x, y: r:y + r:height - thPx, w: r:width, h: thPx, color: ec); }
				if { attachedEdge != TabEdge:BOTTOM } then { ctx:fillRect(x: r:x, y: r:y, w: r:width, h: thPx, color: ec); }
				ctx:fillRect(x: r:x, y: r:y, w: thPx, h: r:height, color: ec);
				ctx:fillRect(x: r:x + r:width - thPx, y: r:y, w: thPx, h: r:height, color: ec);
			}
		} else {
			activeTheme:button:render(ctx: ctx, x: r:x, y: r:y, w: r:width, h: r:height, scaleFactor: sf, effect: fx);
		}
		drawArrow(ctx: ctx, dir: dir, r: r, color: if({ enabled }, { fg }, { muted }));
	}

	local Function is refreshOffscreenTabs(){
		offscreenIndices:clear();
		local Int is i: 0;
		while { i < tabs:length() && i < tabRects:length() } {
			local Rect is tr: tabRects:get(index: i);
			if { tr:x < stripRect:x || tr:x + tr:width > stripRect:x + stripRect:width } then {
				offscreenIndices:add(item: i);
			}
			i: i + 1;
		}
	}

	local Function of Int is overflowItemH(){
		local Float is uiSf: activeTheme:sizes:uiScaleFactor;
		local Int is ph: px(pt: activeTheme:sizes:baseTextPt * uiSf);
		return DrawContext:measureHeight(pixelHeight: ph) + (px(pt: activeTheme:sizes:compactControlPaddingPt * uiSf) * 2);
	}

	local Function is updateMenuPopupBounds(){
		local Float is uiSf: activeTheme:sizes:uiScaleFactor;
		local Int is ph: px(pt: activeTheme:sizes:baseTextPt * uiSf);
		local Int is itemH: overflowItemH();
		local Int is pad: px(pt: activeTheme:sizes:compactControlPaddingPt * uiSf);
		local Int is maxW: px(pt: (activeTheme:sizes:baseTextPt * 10.0) * uiSf);
		local Int is i: 0;
		while { i < offscreenIndices:length() } {
			local Int is tabIdx: offscreenIndices:get(index: i);
			local String is lbl: tabs:get(index: tabIdx, default: '');
			local Int is tw: DrawContext:measureWidth(text: lbl, pixelHeight: ph) + (px(pt: activeTheme:sizes:controlPaddingPt * uiSf) * 4);
			if { tw > maxW } then { maxW: tw; }
			i: i + 1;
		}
		local Int is count: if({ offscreenIndices:length() > 0 }, { offscreenIndices:length() }, { 1 });
		local Int is popH: (count * itemH) + (pad * 2) + 2;
		local Int is popX: menuBtnRect:x + menuBtnRect:width - maxW;
		if { popX < 0 } then { popX: 0; }
		local Int is popY: if({ attachedEdge == TabEdge:BOTTOM }, {
			menuBtnRect:y - popH - 2
		}, {
			menuBtnRect:y + menuBtnRect:height + 2
		});
		if { popY < 0 } then { popY: menuBtnRect:y + menuBtnRect:height + 2; }
		menuPopupRect: Rect(x: popX, y: popY, width: maxW, height: popH);
	}

	local Function is paintTabFillWithOuterRadius(
		DrawContext is ctx,
		Material is baseMat,
		Rect is tr,
		Float is radPt,
		Int is rPx,
		Float is sf,
		EffectConfig is fx
	){
		if { rPx <= 0 } then {
			baseMat:render(ctx: ctx, x: tr:x, y: tr:y, w: tr:width, h: tr:height, scaleFactor: sf, effect: fx, useCache: false);
			return;
		}
		local Material is roundMat: (
			name: baseMat:name,
			background: baseMat:background,
			edge: MaterialEdge(style: StrokeStyle:NONE, thicknessPt: 0.0, cornerRadiusPt: radPt),
			layer: MaterialLayer()
		);
		if { baseMat:hasAnchor() } then { roundMat:setAnchor(anchor: baseMat:anchorMaterial()); }

		local Rect is outerClip: if({ attachedEdge == TabEdge:BOTTOM }, {
			Rect(x: tr:x, y: tr:y + tr:height - rPx, width: tr:width, height: rPx)
		}, {
			if({ attachedEdge == TabEdge:LEFT }, {
				Rect(x: tr:x, y: tr:y, width: rPx, height: tr:height)
			}, {
				if({ attachedEdge == TabEdge:RIGHT }, {
					Rect(x: tr:x + tr:width - rPx, y: tr:y, width: rPx, height: tr:height)
				}, {
					Rect(x: tr:x, y: tr:y, width: tr:width, height: rPx)
				})
			})
		});
		local Rect is bodyClip: if({ attachedEdge == TabEdge:BOTTOM }, {
			Rect(x: tr:x, y: tr:y, width: tr:width, height: tr:height - rPx)
		}, {
			if({ attachedEdge == TabEdge:LEFT }, {
				Rect(x: tr:x + rPx, y: tr:y, width: tr:width - rPx, height: tr:height)
			}, {
				if({ attachedEdge == TabEdge:RIGHT }, {
					Rect(x: tr:x, y: tr:y, width: tr:width - rPx, height: tr:height)
				}, {
					Rect(x: tr:x, y: tr:y + rPx, width: tr:width, height: tr:height - rPx)
				})
			})
		});

		if { outerClip:width > 0 && outerClip:height > 0 } then {
			local Int is ox0: outerClip:x;
			local Int is ox1: outerClip:x + outerClip:width;
			if { overflowing } then {
				if { stripRect:x > ox0 } then { ox0: stripRect:x; }
				if { stripRect:x + stripRect:width < ox1 } then { ox1: stripRect:x + stripRect:width; }
			}
			if { ox1 > ox0 } then {
				ctx:setClip(x: ox0, y: outerClip:y, w: ox1 - ox0, h: outerClip:height);
				roundMat:render(ctx: ctx, x: tr:x, y: tr:y, w: tr:width, h: tr:height, scaleFactor: sf, effect: fx, useCache: false);
				ctx:clearClip();
			}
		}

		if { bodyClip:width > 0 && bodyClip:height > 0 } then {
			local Int is bx0: bodyClip:x;
			local Int is bx1: bodyClip:x + bodyClip:width;
			if { overflowing } then {
				if { stripRect:x > bx0 } then { bx0: stripRect:x; }
				if { stripRect:x + stripRect:width < bx1 } then { bx1: stripRect:x + stripRect:width; }
			}
			if { bx1 > bx0 } then {
				ctx:setClip(x: bx0, y: bodyClip:y, w: bx1 - bx0, h: bodyClip:height);
				baseMat:render(ctx: ctx, x: tr:x, y: tr:y, w: tr:width, h: tr:height, scaleFactor: sf, effect: fx, useCache: false);
				ctx:clearClip();
			}
		}
	}

	local Function is paintTabBorders(DrawContext is ctx, Rect is tr, Int is i, Boolean is isSel, Int is rPx, Int is thPx, Int is ec){
		if { rPx > 0 } then {
			# Draw only the outer rounded corner strip (rPx thick) using strokeRoundRect
			local Rect is outerClip: if({ attachedEdge == TabEdge:BOTTOM }, {
				Rect(x: tr:x, y: tr:y + tr:height - rPx, width: tr:width, height: rPx)
			}, {
				if({ attachedEdge == TabEdge:LEFT }, {
					Rect(x: tr:x, y: tr:y, width: rPx, height: tr:height)
				}, {
					if({ attachedEdge == TabEdge:RIGHT }, {
						Rect(x: tr:x + tr:width - rPx, y: tr:y, width: rPx, height: tr:height)
					}, {
						Rect(x: tr:x, y: tr:y, width: tr:width, height: rPx)
					})
				})
			});
			if { outerClip:width > 0 && outerClip:height > 0 } then {
				local Int is cx0: outerClip:x;
				local Int is cx1: outerClip:x + outerClip:width;
				if { overflowing } then {
					if { stripRect:x > cx0 } then { cx0: stripRect:x; }
					if { stripRect:x + stripRect:width < cx1 } then { cx1: stripRect:x + stripRect:width; }
				}
				if { cx1 > cx0 } then {
					ctx:setClip(x: cx0, y: outerClip:y, w: cx1 - cx0, h: outerClip:height);
					ctx:strokeRoundRect(x: tr:x, y: tr:y, w: tr:width, h: tr:height, radius: rPx, color: ec, thickness: thPx);
					ctx:clearClip();
				}
			}
		}

		local Boolean is drawTopEdge: attachedEdge != TabEdge:BOTTOM && (axis == Axis:HORIZONTAL || i == 0);
		local Boolean is drawBotEdge: attachedEdge != TabEdge:TOP;
		local Boolean is drawLeftEdge: attachedEdge != TabEdge:RIGHT && (axis == Axis:VERTICAL || i == 0);
		local Boolean is drawRightEdge: attachedEdge != TabEdge:LEFT;

		if { drawTopEdge } then {
			local Int is x0: tr:x;
			local Int is x1: tr:x + tr:width;
			if { rPx > 0 } then {
				if { attachedEdge == TabEdge:LEFT } then { x0: tr:x + rPx; }
				if { attachedEdge == TabEdge:RIGHT } then { x1: tr:x + tr:width - rPx; }
				if { attachedEdge == TabEdge:TOP } then { x1: x0; }
			}
			if { x1 > x0 } then { ctx:fillRect(x: x0, y: tr:y, w: x1 - x0, h: thPx, color: ec); }
		}
		if { drawBotEdge } then {
			local Int is x0: tr:x;
			local Int is x1: tr:x + tr:width;
			if { rPx > 0 } then {
				if { attachedEdge == TabEdge:LEFT } then { x0: tr:x + rPx; }
				if { attachedEdge == TabEdge:RIGHT } then { x1: tr:x + tr:width - rPx; }
				if { attachedEdge == TabEdge:BOTTOM } then { x1: x0; }
			}
			if { x1 > x0 } then { ctx:fillRect(x: x0, y: tr:y + tr:height - thPx, w: x1 - x0, h: thPx, color: ec); }
		}
		if { drawLeftEdge } then {
			local Int is y0: tr:y;
			local Int is y1: tr:y + tr:height;
			if { rPx > 0 } then {
				if { attachedEdge == TabEdge:TOP } then { y0: tr:y + rPx; }
				if { attachedEdge == TabEdge:BOTTOM } then { y1: tr:y + tr:height - rPx; }
				if { attachedEdge == TabEdge:LEFT } then { y1: y0; }
			}
			if { y1 > y0 } then { ctx:fillRect(x: tr:x, y: y0, w: thPx, h: y1 - y0, color: ec); }
		}
		if { drawRightEdge } then {
			local Int is y0: tr:y;
			local Int is y1: tr:y + tr:height;
			if { rPx > 0 } then {
				if { attachedEdge == TabEdge:TOP } then { y0: tr:y + rPx; }
				if { attachedEdge == TabEdge:BOTTOM } then { y1: tr:y + tr:height - rPx; }
				if { attachedEdge == TabEdge:RIGHT } then { y1: y0; }
			}
			if { y1 > y0 } then { ctx:fillRect(x: tr:x + tr:width - thPx, y: y0, w: thPx, h: y1 - y0, color: ec); }
		}
	}

	local Function is paintSingleTab(
		DrawContext is ctx,
		Int is i,
		Rect is tr,
		Int is ph,
		Int is thText,
		Int is fg,
		Int is muted,
		Float is radPt,
		Int is rPx,
		Float is sf
	){
		local Boolean is isEn: isTabEnabled(idx: i);
		local Boolean is isSel: i == selectedIndex;
		local Boolean is isHov: isEn && i == hoverIndex;

		if { isSel } then {
			local Material is tabMat: (
				name: 'activeTab',
				background: MaterialBackground(
					fill: activeTheme:button:resolvedBackground():fill,
					blendMode: MaterialBlendMode:NORMAL,
					blendShape: MaterialBlendShape:LINEAR,
					opacity: 0.9,
					endOpacity: 0.0,
					angleDeg: blendAngleForEdge(edge: attachedEdge)
				),
				edge: MaterialEdge(style: StrokeStyle:NONE, thicknessPt: 0.0),
				layer: activeTheme:button:resolvedLayer()
			);
			tabMat:setAnchor(anchor: if({ useBackgroundSurface }, { activeTheme:background }, { activeTheme:surface }));
			paintTabFillWithOuterRadius(ctx: ctx, baseMat: tabMat, tr: tr, radPt: radPt, rPx: rPx, sf: sf, fx: EffectConfig());
		} else {
			local EffectConfig is fx: if({ isHov }, { activeTheme:effects:hover }, { EffectConfig() });
			local Material is inactMat: (
				name: 'inactiveTab',
				background: activeTheme:button:resolvedBackground(),
				edge: MaterialEdge(style: StrokeStyle:NONE, thicknessPt: 0.0),
				layer: activeTheme:button:resolvedLayer()
			);
			paintTabFillWithOuterRadius(ctx: ctx, baseMat: inactMat, tr: tr, radPt: radPt, rPx: rPx, sf: sf, fx: fx);
		}

		local MaterialEdge is ed: activeTheme:surface:resolvedEdge();
		if { ed:style != StrokeStyle:NONE && ed:thicknessPt > 0.0 } then {
			local Int is thPx: px(pt: ed:thicknessPt * activeTheme:sizes:uiScaleFactor);
			if { thPx < 1 } then { thPx: 1; }
			paintTabBorders(ctx: ctx, tr: tr, i: i, isSel: isSel, rPx: rPx, thPx: thPx, ec: ed:color:toArgb());
		}

		local Int is gripOff: gripReservePx();
		if { draggable } then {
			local Float is gPadPt: if({ compact }, { activeTheme:sizes:compactControlPaddingPt }, { activeTheme:sizes:controlPaddingPt });
			local Int is gPad: px(pt: gPadPt * activeTheme:sizes:uiScaleFactor);
			local Int is gx: tr:x + gPad;
			local Int is gy: tr:y + ((tr:height - Gripper:shared:gridHeightPx(rows: 3, baseTextPt: tabTextPt(), scaleFactor: sf)) / 2);
			local Int is gCol: if({ dragActive && i == dragTabIdx }, {
				activeTheme:accent:resolvedBackground():fill:baseColorA():toArgb()
			}, {
				muted
			});
			Gripper:shared:draw(ctx: ctx, x: gx, y: gy, color: gCol, baseTextPt: tabTextPt(), scaleFactor: sf);
		}

		local String is lbl: tabs:get(index: i, default: '');
		local Int is tw: DrawContext:measureWidth(text: lbl, pixelHeight: ph, bold: isSel);
		local Int is textAreaX: tr:x + gripOff;
		local Int is textAreaW: tr:width - gripOff - closeReservePx();
		local Int is dotCol: if({ i < tabDotColors:length() }, { tabDotColors:get(index: i, default: 0) }, { 0 });
		local Int is dotGap: if({ dotCol != 0 }, { if({ ph / 3 < 4 }, { 4 }, { ph / 3 }) }, { 0 });
		local Int is dotSz: if({ dotCol != 0 }, { if({ (ph * 45) / 100 < 6 }, { 6 }, { (ph * 45) / 100 }) }, { 0 });
		local Int is totalLblW: tw + dotGap + dotSz;
		local Int is lblX: textAreaX + ((textAreaW - totalLblW) / 2);
		ctx:drawText(
			x: lblX,
			y: tr:y + ((tr:height - thText) / 2),
			text: lbl,
			color: if({ isSel }, { fg }, { muted }),
			pixelHeight: ph,
			bold: isSel
		);
		if { dotCol != 0 } then {
			ctx:fillRoundRect(x: lblX + tw + dotGap, y: tr:y + ((tr:height - dotSz) / 2), w: dotSz, h: dotSz, radius: dotSz / 2, color: dotCol);
		}
		if { closable } then {
			local Rect is cr: closeBtnRectForTab(tr: tr);
			local Boolean is cHov: isEn && i == hoverCloseIndex;
			local Boolean is cDown: isEn && i == pressedCloseIndex;
			if { cHov || cDown } then {
				local EffectConfig is cfx: if({ cDown }, { activeTheme:effects:active }, { activeTheme:effects:hover });
				activeTheme:button:render(ctx: ctx, x: cr:x, y: cr:y, w: cr:width, h: cr:height, scaleFactor: sf, effect: cfx);
			}
			local Int is iconSz: (cr:width * 7) / 10;
			if { iconSz < 6 } then { iconSz: 6; }
			local Int is iconCol: if({ isSel || cHov }, { fg }, { muted });
			SvgRenderer:shared:draw(
				ctx: ctx, svgSrc: TabBar:ICON_CLOSE_SVG,
				x: cr:x + ((cr:width - iconSz) / 2), y: cr:y + ((cr:height - iconSz) / 2),
				widthPx: iconSz, heightPx: iconSz, tintColor: iconCol, useTint: true
			);
		}
	}

	local Function is handleTabHover(ParsedEvent is pe){
		hoverIndex: -1;
		hoverCloseIndex: -1;
		hoverControl: 0;
		if { overflowing } then {
			if { leftBtnRect:contains(px: pe:x, py: pe:y) } then { hoverControl: 1; return; }
			if { menuBtnRect:contains(px: pe:x, py: pe:y) } then { hoverControl: 2; return; }
			if { rightBtnRect:contains(px: pe:x, py: pe:y) } then { hoverControl: 3; return; }
			if { !stripRect:contains(px: pe:x, py: pe:y) } then { return; }
		}
		local Int is i: 0;
		while { i < tabRects:length() } {
			local Rect is tr: tabRects:get(index: i);
			if { isTabEnabled(idx: i) && tr:contains(px: pe:x, py: pe:y) } then {
				hoverIndex: i;
				if { closable && closeBtnRectForTab(tr: tr):contains(px: pe:x, py: pe:y) } then {
					hoverCloseIndex: i;
				}
			}
			i: i + 1;
		}
	}

	local Function of Boolean is handleLeftRelease(ParsedEvent is pe, Int is step){
		if { pressedCloseIndex >= 0 } then {
			local Int is ci: pressedCloseIndex;
			pressedCloseIndex: -1;
			if { ci < tabRects:length() && isTabEnabled(idx: ci) && (!overflowing || stripRect:contains(px: pe:x, py: pe:y)) } then {
				local Rect is cr: closeBtnRectForTab(tr: tabRects:get(index: ci));
				if { cr:contains(px: pe:x, py: pe:y) } then {
					onCloseTab(ci);
					return true;
				}
			}
			return true;
		}
		if { overflowing } then {
			if { leftBtnRect:contains(px: pe:x, py: pe:y) } then { scrollBy(delta: -step); return true; }
			if { rightBtnRect:contains(px: pe:x, py: pe:y) } then { scrollBy(delta: step); return true; }
			if { menuBtnRect:contains(px: pe:x, py: pe:y) } then {
				if { menuOpen } then {
					menuOpen: false;
				} else {
					refreshOffscreenTabs();
					if { offscreenIndices:length() > 0 } then {
						menuHoverIndex: -1;
						updateMenuPopupBounds();
						menuOpen: true;
					}
				}
				return true;
			}
			if { !stripRect:contains(px: pe:x, py: pe:y) } then { return false; }
		}
		local Int is i: 0;
		while { i < tabRects:length() } {
			if { isTabEnabled(idx: i) && tabRects:get(index: i):contains(px: pe:x, py: pe:y) } then {
				selectedIndex: i;
				ensureTabVisible(idx: i);
				onSelect(i);
				return true;
			}
			i: i + 1;
		}
		return false;
	}

	## Paints this node onto [ctx].
	replace Function is onPaint(DrawContext is ctx){
		local Float is sf: activeScale:factor * activeTheme:sizes:uiScaleFactor;
		# Dedicated groove background only when TabBar is used standalone
		if { !attachedToSurface } then {
			activeTheme:groove:render(ctx: ctx, x: bounds:x, y: bounds:y, w: bounds:width, h: bounds:height, scaleFactor: sf);
		}

		local Int is ph: px(pt: tabTextPt() * activeTheme:sizes:uiScaleFactor);
		local Int is thText: DrawContext:measureHeight(pixelHeight: ph);
		local Int is fg: activeTheme:foreground:background:fill:baseColorA():toArgb();
		local Int is muted: activeTheme:foreground:edge:color:toArgb();
		local Float is radPt: activeTheme:button:resolvedEdge():cornerRadiusPt;
		local Int is rPx: px(pt: radPt * activeTheme:sizes:uiScaleFactor);

		if { overflowing } then {
			ctx:setClip(x: stripRect:x, y: stripRect:y, w: stripRect:width, h: stripRect:height);
		}

		local Int is i: 0;
		while { i < tabs:length() && i < tabRects:length() } {
			local Rect is tr: tabRects:get(index: i);
			local Boolean is visibleInStrip: !overflowing || (tr:x + tr:width > stripRect:x && tr:x < stripRect:x + stripRect:width);
			if { visibleInStrip } then {
				paintSingleTab(ctx: ctx, i: i, tr: tr, ph: ph, thText: thText, fg: fg, muted: muted, radPt: radPt, rPx: rPx, sf: sf);
			}
			i: i + 1;
		}

		if { draggable && dragActive && dragTargetIdx >= 0 && dragTargetIdx <= tabRects:length() && tabRects:length() > 0 } then {
			local Int is lineW: px(pt: activeTheme:sizes:controlPaddingPt * activeTheme:sizes:uiScaleFactor);
			if { lineW < 3 } then { lineW: 3; }
			local Int is insCol: activeTheme:accent:resolvedBackground():fill:baseColorA():toArgb();
			if { axis == Axis:HORIZONTAL } then {
				local Int is divX: if({ dragTargetIdx < tabRects:length() }, {
					tabRects:get(index: dragTargetIdx):x - (lineW / 2)
				}, {
					local Rect is lastR: tabRects:get(index: tabRects:length() - 1);
					lastR:x + lastR:width - (lineW / 2)
				});
				ctx:fillRect(x: divX, y: bounds:y, w: lineW, h: bounds:height, color: insCol);
			} else {
				local Int is divY: if({ dragTargetIdx < tabRects:length() }, {
					tabRects:get(index: dragTargetIdx):y - (lineW / 2)
				}, {
					local Rect is lastR: tabRects:get(index: tabRects:length() - 1);
					lastR:y + lastR:height - (lineW / 2)
				});
				ctx:fillRect(x: bounds:x, y: divY, w: bounds:width, h: lineW, color: insCol);
			}
		}

		if { overflowing } then {
			ctx:clearClip();
			paintControlBtn(
				ctx: ctx, r: leftBtnRect, dir: -1,
				hovered: hoverControl == 1, active: false, enabled: scrollOffset > 0,
				sf: sf, fg: fg, muted: muted
			);
			paintControlBtn(
				ctx: ctx, r: menuBtnRect, dir: 0,
				hovered: hoverControl == 2, active: menuOpen, enabled: true,
				sf: sf, fg: fg, muted: muted
			);
			paintControlBtn(
				ctx: ctx, r: rightBtnRect, dir: 1,
				hovered: hoverControl == 3, active: false, enabled: scrollOffset < maxScroll,
				sf: sf, fg: fg, muted: muted
			);
		}
	}

	## Executes paint overlay with [ctx].
	replace Function is paintOverlay(DrawContext is ctx){
		if { !visible } then { return; }
		if { dragActive && DragDropState:shared:active } then {
			DragDropState:shared:paintOverlay(ctx: ctx, theme: activeTheme, scale: activeScale);
		}
		if { !overflowing || !menuOpen } then { return; }
		refreshOffscreenTabs();
		if { offscreenIndices:length() == 0 } then {
			menuOpen: false;
			return;
		}
		updateMenuPopupBounds();
		local Float is uiSf: activeTheme:sizes:uiScaleFactor;
		local Float is sf: activeScale:factor * uiSf;
		activeTheme:layer:render(
			ctx: ctx,
			x: menuPopupRect:x,
			y: menuPopupRect:y,
			w: menuPopupRect:width,
			h: menuPopupRect:height,
			scaleFactor: sf
		);
		ctx:setClip(x: menuPopupRect:x, y: menuPopupRect:y, w: menuPopupRect:width, h: menuPopupRect:height);
		local Int is itemH: overflowItemH();
		local Int is ph: px(pt: activeTheme:sizes:baseTextPt * uiSf);
		local Int is th: DrawContext:measureHeight(pixelHeight: ph);
		local Int is fg: activeTheme:foreground:background:fill:baseColorA():toArgb();
		local Int is pad: px(pt: activeTheme:sizes:compactControlPaddingPt * uiSf);
		local Int is i: 0;
		while { i < offscreenIndices:length() } {
			local Int is tabIdx: offscreenIndices:get(index: i);
			local Int is iy: menuPopupRect:y + pad + (i * itemH);
			if { tabIdx == selectedIndex || i == menuHoverIndex } then {
				local EffectConfig is fx: if({ tabIdx == selectedIndex }, { activeTheme:effects:active }, { activeTheme:effects:hover });
				activeTheme:button:render(
					ctx: ctx,
					x: menuPopupRect:x + pad,
					y: iy,
					w: menuPopupRect:width - (pad * 2),
					h: itemH,
					scaleFactor: sf,
					effect: fx
				);
			}
			ctx:drawText(
				x: menuPopupRect:x + pad + 8,
				y: iy + ((itemH - th) / 2),
				text: tabs:get(index: tabIdx, default: ''),
				color: fg,
				pixelHeight: ph,
				bold: tabIdx == selectedIndex
			);
			i: i + 1;
		}
		ctx:clearClip();
	}

	## Processes overlay input [ev] and returns `true` if handled.
	replace Function of Boolean is onOverlayEvent(InputEvent is ev){
		local ParsedEvent is pe: ParsedEvent:from(ev: ev);
		if { draggable && dragTabIdx >= 0 } then {
			if { pe:kind == 1 } then {
				if { !dragActive } then {
					local Int is dx: if({ pe:x >= dragStartX }, { pe:x - dragStartX }, { dragStartX - pe:x });
					local Int is dy: if({ pe:y >= dragStartY }, { pe:y - dragStartY }, { dragStartY - pe:y });
					local Int is thresh: px(pt: (activeTheme:sizes:baseTextPt * 0.4) * activeTheme:sizes:uiScaleFactor);
					if { thresh < 3 } then { thresh: 3; }
					if { dx + dy >= thresh } then {
						dragActive: true;
						local String is lbl: tabs:get(index: dragTabIdx, default: '');
						local String is pay: if({ dragPayloadPrefix != '' }, { "{{dragPayloadPrefix}}{{dragTabIdx}}" }, { '' });
						DragDropState:shared:beginDrag(payload: pay, label: lbl, x: pe:x, y: pe:y);
					}
				}
				if { dragActive } then {
					DragDropState:shared:updatePointer(x: pe:x, y: pe:y);
					local Int is n: tabRects:length();
					local Int is slot: n;
					local Int is si: 0;
					while { si < n } {
						local Rect is tb: tabRects:get(index: si);
						local Boolean is pastHalf: if({ axis == Axis:HORIZONTAL }, { pe:x < tb:x + (tb:width / 2) }, { pe:y < tb:y + (tb:height / 2) });
						if { pastHalf } then {
							slot: si;
							si: n;
						}
						si: si + 1;
					}
					dragTargetIdx: slot;
					return true;
				}
				return false;
			}
			if { pe:kind == 2 && pe:isLeftButton() && !pe:pressed } then {
				local Int is fromI: dragTabIdx;
				local Int is slot: dragTargetIdx;
				local Boolean is wasDrag: dragActive;
				dragTabIdx: -1;
				dragTargetIdx: -1;
				dragActive: false;
				if { wasDrag } then {
					local Boolean is handledExternally: DragDropState:shared:dropAccepted;
					DragDropState:shared:finishDrag();
					if { !handledExternally } then {
						local Int is toI: if({ slot > fromI }, { slot - 1 }, { slot });
						if { toI != fromI && toI >= 0 && toI < tabs:length() } then {
							moveTab(fromIdx: fromI, toIdx: toI);
						}
					}
					return true;
				}
				return false;
			}
		}
		if { !visible || !overflowing || !menuOpen } then {
			if { suppressNextRelease && pe:kind == 2 && pe:isLeftButton() && !pe:pressed } then {
				suppressNextRelease: false;
				return true;
			}
			return false;
		}
		refreshOffscreenTabs();
		updateMenuPopupBounds();
		if { pe:kind == 4 && pe:pressed && pe:key == KeyCode:ESC } then {
			menuOpen: false;
			return true;
		}
		if { pe:kind == 3 } then {
			return true;
		}
		local Int is itemH: overflowItemH();
		local Int is pad: px(pt: activeTheme:sizes:compactControlPaddingPt * activeTheme:sizes:uiScaleFactor);
		if { pe:kind == 1 } then {
			if { menuPopupRect:contains(px: pe:x, py: pe:y) } then {
				local Int is idx: (pe:y - (menuPopupRect:y + pad)) / itemH;
				menuHoverIndex: if({ idx >= 0 && idx < offscreenIndices:length() }, { idx }, { -1 });
				return true;
			} else {
				menuHoverIndex: -1;
			}
			return false;
		}
		if { pe:kind == 2 && pe:isLeftButton() && !pe:pressed && menuPopupRect:contains(px: pe:x, py: pe:y) } then {
			local Int is idx: (pe:y - (menuPopupRect:y + pad)) / itemH;
			if { idx >= 0 && idx < offscreenIndices:length() } then {
				local Int is tabIdx: offscreenIndices:get(index: idx);
				selectedIndex: tabIdx;
				menuOpen: false;
				ensureTabVisible(idx: tabIdx);
				onSelect(tabIdx);
				return true;
			}
			return true;
		}
		if { pe:kind == 2 && pe:isLeftButton() && pe:pressed } then {
			if { !menuPopupRect:contains(px: pe:x, py: pe:y) && !menuBtnRect:contains(px: pe:x, py: pe:y) } then {
				menuOpen: false;
				suppressNextRelease: true;
				return true;
			}
		}
		return menuPopupRect:contains(px: pe:x, py: pe:y);
	}

	## Executes move tab with [fromIdx], [toIdx].
	Function is moveTab(Int is fromIdx, Int is toIdx){
		if { fromIdx < 0 || fromIdx >= tabs:length() || toIdx < 0 || toIdx >= tabs:length() || fromIdx == toIdx } then { return; }
		while { tabEnabled:length() < tabs:length() } { tabEnabled:add(item: true); }
		local String is mvLabel: tabs:get(index: fromIdx, default: '');
		local Boolean is mvEnabled: tabEnabled:get(index: fromIdx, default: true);
		if { fromIdx < toIdx } then {
			local Int is k: fromIdx;
			while { k < toIdx } {
				tabs:set(index: k, item: tabs:get(index: k + 1, default: ''));
				tabEnabled:set(index: k, item: tabEnabled:get(index: k + 1, default: true));
				k: k + 1;
			}
		} else {
			local Int is k: fromIdx;
			while { k > toIdx } {
				tabs:set(index: k, item: tabs:get(index: k - 1, default: ''));
				tabEnabled:set(index: k, item: tabEnabled:get(index: k - 1, default: true));
				k: k - 1;
			}
		}
		tabs:set(index: toIdx, item: mvLabel);
		tabEnabled:set(index: toIdx, item: mvEnabled);
		if { selectedIndex == fromIdx } then {
			selectedIndex: toIdx;
		} else {
			if { fromIdx < toIdx && selectedIndex > fromIdx && selectedIndex <= toIdx } then {
				selectedIndex: selectedIndex - 1;
			} else {
				if { fromIdx > toIdx && selectedIndex >= toIdx && selectedIndex < fromIdx } then {
					selectedIndex: selectedIndex + 1;
				}
			}
		}
		onArrange(bounds: bounds);
		onReorder(fromIdx, toIdx);
	}

	local Function of Boolean is clearHoverOnLeave(InputEvent is ev){
		local Boolean is leftWindow: false;
		match ev when [
			InputEvent:PointerEnter: local Function(Boolean is entered, Int is _x, Int is _y){
				if { !entered } then { leftWindow: true; }
			},
			else: {}
		]
		if { !leftWindow } then { return false; }
		if { hoverIndex != -1 || hoverControl != 0 || hoverCloseIndex != -1 } then {
			hoverIndex: -1;
			hoverControl: 0;
			hoverCloseIndex: -1;
			invalidate();
		}
		return true;
	}

	## Handles the handle event callback with [ev].
	replace Function of Boolean is onHandleEvent(InputEvent is ev){
		local ParsedEvent is pe: ParsedEvent:from(ev: ev);
		local Int is step: if({ stripRect:width > 0 }, { stripRect:width / 2 }, { 60 });
		if { step < 40 } then { step: 40; }

		if { pe:kind == 1 } then {
			handleTabHover(pe: pe);
			return false;
		}
		if { clearHoverOnLeave(ev: ev) } then { return false; }

		if { pe:kind == 3 && overflowing && containsPoint(x: pe:x, y: pe:y) } then {
			scrollBy(delta: if({ pe:delta > 0 }, { step / 2 }, { -(step / 2) }));
			return true;
		}

		if { pe:kind == 2 && pe:isLeftButton() && pe:pressed && closable } then {
			if { !overflowing || stripRect:contains(px: pe:x, py: pe:y) } then {
				local Int is ci: 0;
				while { ci < tabRects:length() } {
					local Rect is cr: closeBtnRectForTab(tr: tabRects:get(index: ci));
					if { isTabEnabled(idx: ci) && cr:contains(px: pe:x, py: pe:y) } then {
						pressedCloseIndex: ci;
						return true;
					}
					ci: ci + 1;
				}
			}
		}

		if { pe:kind == 2 && pe:isLeftButton() && pe:pressed && draggable } then {
			if { !overflowing || stripRect:contains(px: pe:x, py: pe:y) } then {
				local Int is di: 0;
				while { di < tabRects:length() } {
					if { isTabEnabled(idx: di) && tabRects:get(index: di):contains(px: pe:x, py: pe:y) } then {
						dragTabIdx: di;
						dragTargetIdx: di;
						dragStartX: pe:x;
						dragStartY: pe:y;
						dragActive: false;
						return true;
					}
					di: di + 1;
				}
			}
		}

		if { pe:kind == 2 && pe:isRightButton() && !pe:pressed && containsPoint(x: pe:x, y: pe:y) } then {
			if { !overflowing || stripRect:contains(px: pe:x, py: pe:y) } then {
				local Int is ri: 0;
				while { ri < tabRects:length() } {
					if { tabRects:get(index: ri):contains(px: pe:x, py: pe:y) } then {
						local Function is rcb: onRightClickTab;
						rcb(ri, pe:x, pe:y);
						return true;
					}
					ri: ri + 1;
				}
			}
		}

		if { pe:kind == 2 && pe:isLeftButton() && !pe:pressed } then {
			return handleLeftRelease(pe: pe, step: step);
		}
		if { pe:kind == 4 && pe:pressed && focused && tabs:length() > 0 } then {
			local Int is nTabs: tabs:length();
			if { pe:key == KeyCode:LEFT || pe:key == KeyCode:UP } then {
				local Int is j: selectedIndex - 1;
				while { j >= 0 && !isTabEnabled(idx: j) } { j: j - 1; }
				if { j >= 0 } then {
					selectedIndex: j;
					ensureTabVisible(idx: j);
					onSelect(j);
				}
				return true;
			}
			if { pe:key == KeyCode:RIGHT || pe:key == KeyCode:DOWN } then {
				local Int is j: selectedIndex + 1;
				while { j < nTabs && !isTabEnabled(idx: j) } { j: j + 1; }
				if { j < nTabs } then {
					selectedIndex: j;
					ensureTabVisible(idx: j);
					onSelect(j);
				}
				return true;
			}
			if { pe:key == KeyCode:HOME } then {
				local Int is j: 0;
				while { j < nTabs && !isTabEnabled(idx: j) } { j: j + 1; }
				if { j < nTabs } then {
					selectedIndex: j;
					ensureTabVisible(idx: j);
					onSelect(j);
				}
				return true;
			}
			if { pe:key == KeyCode:END } then {
				local Int is j: nTabs - 1;
				while { j >= 0 && !isTabEnabled(idx: j) } { j: j - 1; }
				if { j >= 0 } then {
					selectedIndex: j;
					ensureTabVisible(idx: j);
					onSelect(j);
				}
				return true;
			}
		}
		return false;
	}
}
