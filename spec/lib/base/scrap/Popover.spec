#! Package base:scrap
#! Reusable floating popover wrapper (`SewNode`) pairing an anchor node with overlay content via [DropdownPopup].

Class of SewNode is Popover{
	replace [String] is namespace: ['base', 'scrap'];

	merge [[String]] is using: [
		['base', 'sew', SewNode],
		['base', 'fabric', AnimState],
		['base', 'scrap', DropdownPopup],
		['base', 'scrap', ScrollView]
	];

	SewNode is anchor: SewNode();
	SewNode is content: SewNode();
	Boolean is scrollable: true;
	ScrollView is contentScroll: ScrollView(child: SewNode());
	Boolean is open: false;
	Boolean is closing: false;
	Boolean is toggleOnAnchorClick: true;
	Boolean is closeOnOutsideClick: false;
	Float is padPt: 6.0;
	Float is maxWidthPt: 420.0;
	Float is maxHeightPt: 340.0;
	Boolean is resizable: false;
	Boolean is draggable: true;
	Boolean is dragging: false;
	Boolean is gripHovered: false;
	Int is dragOffsetX: 0;
	Int is dragOffsetY: 0;
	Int is dragStartPtrX: 0;
	Int is dragStartPtrY: 0;
	Int is dragStartOffX: 0;
	Int is dragStartOffY: 0;
	Int is customWidthPx: 0;
	Int is customHeightPx: 0;
	Int is resizeMode: 0;
	Int is hoverResizeMode: 0;
	Int is resizeStartPtrX: 0;
	Int is resizeStartPtrY: 0;
	Int is resizeStartW: 0;
	Int is resizeStartH: 0;
	Boolean is hasPinnedPos: false;
	Int is pinnedX: 0;
	Int is pinnedY: 0;
	Int is lastPtrX: -1;
	Int is lastPtrY: -1;
	Boolean is popupFocused: false;
	Rect is popupRect: Rect();
	Int is lastViewW: 0;
	Int is lastViewH: 0;
	Function is onOpenChange: local Function(Boolean is _open){};

	replace Function is init(
		SewNode is anchor: SewNode(),
		SewNode is content: SewNode(),
		Boolean is open: false,
		Boolean is toggleOnAnchorClick: true,
		Boolean is closeOnOutsideClick: false,
		Boolean is scrollable: true,
		Float is padPt: 6.0,
		Float is maxWidthPt: 420.0,
		Float is maxHeightPt: 340.0,
		Boolean is resizable: false,
		Boolean is draggable: true,
		Function is onOpenChange: local Function(Boolean is _open){}
	){
		:anchor: anchor;
		:content: content;
		:scrollable: scrollable;
		:contentScroll: ScrollView(child: content);
		:open: open;
		:toggleOnAnchorClick: toggleOnAnchorClick;
		:closeOnOutsideClick: closeOnOutsideClick;
		:padPt: padPt;
		:maxWidthPt: maxWidthPt;
		:maxHeightPt: maxHeightPt;
		:resizable: resizable;
		:draggable: draggable;
		:dragging: false;
		:gripHovered: false;
		:dragOffsetX: 0;
		:dragOffsetY: 0;
		:customWidthPx: 0;
		:customHeightPx: 0;
		:resizeMode: 0;
		:hoverResizeMode: 0;
		:onOpenChange: onOpenChange;
	}

	Function is setOpen(Boolean is next){
		if({ next }, {
			if({ !open || closing }, {
				:closing: false;
				:open: true;
				:layoutPopup(viewW: lastViewW, viewH: lastViewH);
				local AnimState is st: :ensureAnim();
				st:opacity:animate(startVal: if({ hasAnim }, { st:opacity:current }, { 0.0 }), endVal: 1.0, durationMs: 130);
				local Function is cb: onOpenChange;
				cb(true);
				invalidate();
			});
			return;
		});
		if({ open && !closing }, {
			:closing: true;
			:dragging: false;
			:gripHovered: false;
			:resizeMode: 0;
			:hoverResizeMode: 0;
			:clearPopupFocus();
			local AnimState is st: :ensureAnim();
			st:opacity:animate(startVal: st:opacity:current, endVal: 0.0, durationMs: 110, onComplete: {
				:open: false;
				:closing: false;
				:dragOffsetX: 0;
				:dragOffsetY: 0;
				:hasPinnedPos: false;
				local Function is cb: onOpenChange;
				cb(false);
				invalidate();
			});
			invalidate();
		});
	}

	local Function of Boolean is hasFocusInPopup(){
		if({ !open }, { return false; });
		if({ popupFocused }, { return true; });
		local Array of SewNode is focusables: Array();
		:popupRoot():collectFocusables(out: focusables);
		local Int is i: 0;
		while({ i < focusables:length() }, {
			local SewNode is fn: focusables:get(index: i);
			if({ fn:isFocused() }, { return true; });
			i: i + 1;
		});
		return false;
	}

	local Function is clearPopupFocus(){
		:popupFocused: false;
		local Array of SewNode is focusables: Array();
		:popupRoot():collectFocusables(out: focusables);
		local Int is i: 0;
		while({ i < focusables:length() }, {
			local SewNode is fn: focusables:get(index: i);
			if({ fn:isFocused() }, { fn:setFocused(next: false); });
			i: i + 1;
		});
	}

	Function is toggle(){
		:setOpen(next: !open);
	}


	local Function of Int is gripHeight(){
		if({ !draggable }, { return 0; });
		local Int is gh: activeScale:px(pt: 14.0);
		return if({ gh < 12 }, { 12 }, { gh });
	}

	local Function of Boolean is inGrip(Int is x, Int is y){
		if({ !draggable || !open }, { return false; });
		local Int is gh: :gripHeight();
		return x >= popupRect:x && x < popupRect:x + popupRect:width && y >= popupRect:y && y < popupRect:y + gh;
	}

	local Function of SewNode is popupRoot(){
		return if({ scrollable }, { contentScroll }, { content });
	}

	local Function of Int is hitResizeEdge(Int is x, Int is y){
		if({ !resizable || !open }, { return 0; });
		local Int is edge: activeScale:px(pt: 6.0);
		if({ edge < 6 }, { edge: 6; });
		local Int is rx: popupRect:x + popupRect:width;
		local Int is by: popupRect:y + popupRect:height;
		local Boolean is inX: x >= popupRect:x && x <= rx + 2;
		local Boolean is inY: y >= popupRect:y && y <= by + 2;
		if({ !inX || !inY }, { return 0; });
		local Boolean is onRight: x >= rx - edge;
		local Boolean is onBottom: y >= by - edge;
		if({ onRight && onBottom }, { return 3; });
		if({ onRight }, { return 1; });
		if({ onBottom }, { return 2; });
		return 0;
	}

	local Function is layoutPopup(Int is viewW, Int is viewH){
		if({ viewW > 0 }, { lastViewW: viewW; });
		if({ viewH > 0 }, { lastViewH: viewH; });
		local Int is gh: :gripHeight();
		local Int is padPx: if({ padPt > 0.0 }, { activeScale:px(pt: padPt) }, { 0 });
		local Int is maxW: if({ lastViewW > 24 }, { lastViewW - 24 }, { Constraints:UNBOUNDED });
		local Int is maxH: if({ lastViewH > 24 }, { lastViewH - 24 }, { Constraints:UNBOUNDED });
		if({ maxWidthPt > 0.0 && (!resizable || customWidthPx == 0) }, {
			local Int is capW: activeScale:px(pt: maxWidthPt);
			if({ maxW == Constraints:UNBOUNDED || capW < maxW }, { maxW: capW; });
		});
		if({ maxHeightPt > 0.0 && (!resizable || customHeightPx == 0) }, {
			local Int is capH: activeScale:px(pt: maxHeightPt);
			if({ maxH == Constraints:UNBOUNDED || capH < maxH }, { maxH: capH; });
		});
		local Int is cMaxW: if({ maxW == Constraints:UNBOUNDED }, { Constraints:UNBOUNDED }, {
			if({ maxW > padPx * 2 }, { maxW - padPx * 2 }, { 64 })
		});
		local Int is cMaxH: if({ maxH == Constraints:UNBOUNDED }, { Constraints:UNBOUNDED }, {
			if({ maxH > gh + padPx * 2 }, { maxH - gh - padPx * 2 }, { 64 })
		});
		local Size is ps: content:measure(c: Constraints(minW: 0, maxW: cMaxW, minH: 0, maxH: Constraints:UNBOUNDED));
		local Int is popW: ps:width + padPx * 2;
		local Int is popH: ps:height + gh + padPx * 2;
		if({ maxW != Constraints:UNBOUNDED && popW > maxW }, { popW: maxW; });
		if({ maxH != Constraints:UNBOUNDED && popH > maxH }, { popH: maxH; });
		if({ resizable && customWidthPx > 0 }, {
			local Int is minW: activeScale:px(pt: 180.0);
			popW: customWidthPx;
			if({ popW < minW }, { popW: minW; });
			if({ lastViewW > 16 && popW > lastViewW - 16 }, { popW: lastViewW - 16; });
		});
		if({ resizable && customHeightPx > 0 }, {
			local Int is minH: activeScale:px(pt: 120.0);
			popH: customHeightPx;
			if({ popH < minH }, { popH: minH; });
			if({ lastViewH > 16 && popH > lastViewH - 16 }, { popH: lastViewH - 16; });
		});
		local Int is px: 0;
		local Int is py: 0;
		if({ hasPinnedPos }, {
			px: pinnedX + dragOffsetX;
			py: pinnedY + dragOffsetY;
			if({ lastViewW > 0 }, {
				if({ px < 0 }, { px: 0; });
				if({ dragging && px + popW > lastViewW }, { px: lastViewW - popW; });
				if({ px + popW > lastViewW }, { popW: lastViewW - px; });
			});
			if({ lastViewH > 0 }, {
				if({ py < 0 }, { py: 0; });
				if({ dragging && py + popH > lastViewH }, { py: lastViewH - popH; });
				if({ py + popH > lastViewH }, { popH: lastViewH - py; });
			});
		}, {
			local Rect is pr: DropdownPopup:shared:placeRect(
				anchor: anchor:bounds(),
				popupW: popW,
				popupH: popH,
				viewW: lastViewW,
				viewH: lastViewH,
				gapPx: 2
			);
			px: pr:x + dragOffsetX;
			py: pr:y + dragOffsetY;
			if({ lastViewW > 0 }, {
				if({ px + popW > lastViewW }, { px: lastViewW - popW; });
				if({ px < 0 }, { px: 0; });
			});
			if({ lastViewH > 0 }, {
				if({ py + popH > lastViewH }, { py: lastViewH - popH; });
				if({ py < 0 }, { py: 0; });
			});
		});
		:popupRect: Rect(x: px, y: py, width: popW, height: popH);
		local Int is innerW: if({ popW > padPx * 2 }, { popW - padPx * 2 }, { 0 });
		local Int is innerH: if({ popH > gh + padPx * 2 }, { popH - gh - padPx * 2 }, { 0 });
		if({ scrollable }, {
			contentScroll:measure(c: Constraints(minW: innerW, maxW: innerW, minH: innerH, maxH: innerH));
			contentScroll:arrange(bounds: Rect(x: px + padPx, y: py + gh + padPx, width: innerW, height: innerH));
		}, {
			if({ resizable && (customWidthPx > 0 || customHeightPx > 0) }, {
				content:measure(c: Constraints(minW: innerW, maxW: innerW, minH: 0, maxH: innerH));
			});
			content:arrange(bounds: Rect(x: px + padPx, y: py + gh + padPx, width: innerW, height: innerH));
		});
	}

	replace Function is applyTheme(Theme is theme){
		:activeTheme: theme;
		anchor:applyTheme(theme: theme);
		:popupRoot():applyTheme(theme: theme);
	}

	replace Function is setScale(Scale is scale){
		:activeScale: scale;
		anchor:setScale(scale: scale);
		:popupRoot():setScale(scale: scale);
	}

	replace Function is bindDirty(Function is cb){
		:dirtyListeners: Array([cb]);
		anchor:bindDirty(cb: cb);
		:popupRoot():bindDirty(cb: cb);
	}

	replace Function is collectFocusables(Array of SewNode is out){
		anchor:collectFocusables(out: out);
		if({ open }, {
			:popupRoot():collectFocusables(out: out);
		});
	}

	replace Function of Boolean is onScroll(Int is deltaY){
		if({ open && popupRect:contains(px: lastPtrX, py: lastPtrY) && :popupRoot():onScroll(deltaY: deltaY) }, { return true; });
		return anchor:onScroll(deltaY: deltaY);
	}

	replace Function of Boolean is onScrollX(Int is deltaX){
		if({ open && popupRect:contains(px: lastPtrX, py: lastPtrY) && :popupRoot():onScrollX(deltaX: deltaX) }, { return true; });
		return anchor:onScrollX(deltaX: deltaX);
	}

	replace Function of Boolean is onOverlayScroll(Int is deltaY){
		if({ !open }, { return false; });
		local SewNode is root: :popupRoot();
		if({ root:onOverlayScroll(deltaY: deltaY) }, { return true; });
		if({ popupRect:contains(px: lastPtrX, py: lastPtrY) }, {
			root:onScroll(deltaY: deltaY);
			return true;
		});
		return false;
	}

	replace Function of Boolean is onOverlayScrollX(Int is deltaX){
		if({ !open }, { return false; });
		local SewNode is root: :popupRoot();
		if({ root:onOverlayScrollX(deltaX: deltaX) }, { return true; });
		if({ popupRect:contains(px: lastPtrX, py: lastPtrY) }, {
			root:onScrollX(deltaX: deltaX);
			return true;
		});
		return false;
	}

	replace Function of Size is measure(Constraints is c){
		desiredSize: anchor:measure(c: c);
		return desiredSize;
	}

	replace Function is arrange(Rect is bounds){
		layoutBounds: bounds;
		anchor:arrange(bounds: bounds);
		if({ open }, { :layoutPopup(viewW: lastViewW, viewH: lastViewH); });
	}

	replace Function of Boolean is blocksPointerAt(Int is x, Int is y){
		if({ pointerTransparent }, { return false; });
		if({ anchor:blocksPointerAt(x: x, y: y) }, { return true; });
		if({ open && (dragging || resizeMode != 0 || popupRect:contains(px: x, py: y)) }, { return true; });
		return false;
	}

	replace Function of Boolean is onPointerMove(Int is x, Int is y){
		local Boolean is changed: anchor:onPointerMove(x: x, y: y);
		local Boolean is ghov: :inGrip(x: x, y: y);
		if({ ghov != gripHovered }, {
			:gripHovered: ghov;
			invalidate();
			changed: true;
		});
		if({ open }, {
			if({ :popupRoot():onPointerMove(x: x, y: y) }, { changed: true; });
		});
		return changed;
	}

	replace Function is clearHover(){
		anchor:clearHover();
		:popupRoot():clearHover();
		if({ gripHovered }, {
			:gripHovered: false;
			invalidate();
		});
	}

	replace Function of Boolean is onPointerClickMod(Int is x, Int is y, Int is mods: 0){
		if({ anchor:containsPoint(x: x, y: y) }, {
			:clearPopupFocus();
			local Boolean is handled: anchor:onPointerClickMod(x: x, y: y, mods: mods);
			if({ toggleOnAnchorClick }, {
				:setOpen(next: !open);
				return true;
			});
			return handled;
		});
		if({ open }, {
			if({ :inGrip(x: x, y: y) }, {
				:dragging: true;
				:dragStartPtrX: x;
				:dragStartPtrY: y;
				:dragStartOffX: dragOffsetX;
				:dragStartOffY: dragOffsetY;
				invalidate();
				return true;
			});
			if({ popupRect:contains(px: x, py: y) }, {
				return :popupRoot():onPointerClickMod(x: x, y: y, mods: mods);
			});
			if({ closeOnOutsideClick }, {
				:setOpen(next: false);
				return true;
			});
		});
		return false;
	}

	replace Function of Boolean is onPointerDrag(Int is x, Int is y, Int is mods: 0){
		if({ open && dragging }, {
			:dragOffsetX: dragStartOffX + (x - dragStartPtrX);
			:dragOffsetY: dragStartOffY + (y - dragStartPtrY);
			:layoutPopup(viewW: lastViewW, viewH: lastViewH);
			invalidate();
			return true;
		});
		if({ open && popupRect:contains(px: x, py: y) }, {
			return :popupRoot():onPointerDrag(x: x, y: y, mods: mods);
		});
		return anchor:onPointerDrag(x: x, y: y, mods: mods);
	}

	replace Function of Boolean is onPointerUp(Int is x, Int is y){
		if({ dragging }, {
			:dragging: false;
			invalidate();
			return true;
		});
		if({ open && popupRect:contains(px: x, py: y) }, {
			return :popupRoot():onPointerUp(x: x, y: y);
		});
		return anchor:onPointerUp(x: x, y: y);
	}

	replace Function of Boolean is closePopupsOutside(Int is x, Int is y){
		if({ !closeOnOutsideClick || dragging }, { return false; });
		if({ open && !:blocksPointerAt(x: x, y: y) }, {
			:setOpen(next: false);
			return true;
		});
		return false;
	}

	replace Function of Boolean is onOverlayPointerClickMod(Int is x, Int is y, Int is mods: 0){
		if({ open && :inGrip(x: x, y: y) }, {
			:popupFocused: true;
			:dragging: true;
			:dragStartPtrX: x;
			:dragStartPtrY: y;
			:dragStartOffX: dragOffsetX;
			:dragStartOffY: dragOffsetY;
			invalidate();
			return true;
		});
		local Int is re: :hitResizeEdge(x: x, y: y);
		if({ re != 0 }, {
			:popupFocused: true;
			:resizeMode: re;
			:resizeStartPtrX: x;
			:resizeStartPtrY: y;
			:resizeStartW: popupRect:width;
			:resizeStartH: popupRect:height;
			:pinnedX: popupRect:x;
			:pinnedY: popupRect:y;
			:hasPinnedPos: true;
			:dragOffsetX: 0;
			:dragOffsetY: 0;
			invalidate();
			return true;
		});
		if({ open && popupRect:contains(px: x, py: y) }, {
			:popupFocused: true;
			:popupRoot():onPointerClickMod(x: x, y: y, mods: mods);
			return true;
		});
		:clearPopupFocus();
		return false;
	}

	replace Function of Boolean is onOverlayPointerMove(Int is x, Int is y){
		:lastPtrX: x;
		:lastPtrY: y;
		local Boolean is ghov: :inGrip(x: x, y: y);
		local Int is rEdge: :hitResizeEdge(x: x, y: y);
		if({ ghov != gripHovered || rEdge != hoverResizeMode }, {
			:gripHovered: ghov;
			:hoverResizeMode: rEdge;
			invalidate();
		});
		if({ open && popupRect:contains(px: x, py: y) }, {
			:popupRoot():onPointerMove(x: x, y: y);
			return true;
		});
		return ghov || rEdge != 0;
	}

	replace Function of Boolean is onOverlayPointerDrag(Int is x, Int is y, Int is mods: 0){
		if({ open && dragging }, {
			:dragOffsetX: dragStartOffX + (x - dragStartPtrX);
			:dragOffsetY: dragStartOffY + (y - dragStartPtrY);
			:layoutPopup(viewW: lastViewW, viewH: lastViewH);
			invalidate();
			return true;
		});
		if({ open && resizeMode != 0 }, {
			if({ resizeMode == 1 || resizeMode == 3 }, {
				:customWidthPx: resizeStartW + (x - resizeStartPtrX);
			});
			if({ resizeMode == 2 || resizeMode == 3 }, {
				:customHeightPx: resizeStartH + (y - resizeStartPtrY);
			});
			:layoutPopup(viewW: lastViewW, viewH: lastViewH);
			invalidate();
			return true;
		});
		if({ open && popupRect:contains(px: x, py: y) }, {
			:popupRoot():onPointerDrag(x: x, y: y, mods: mods);
			return true;
		});
		return false;
	}

	replace Function of Boolean is onOverlayPointerUp(Int is x, Int is y){
		if({ dragging }, {
			:dragging: false;
			invalidate();
			return true;
		});
		if({ resizeMode != 0 }, {
			:resizeMode: 0;
			invalidate();
			return true;
		});
		if({ open && popupRect:contains(px: x, py: y) }, {
			:popupRoot():onPointerUp(x: x, y: y);
			return true;
		});
		return false;
	}

	replace Function of Boolean is onRightClickMod(Int is x, Int is y, Int is mods: 0){
		if({ open && popupRect:contains(px: x, py: y) }, {
			return :popupRoot():onRightClickMod(x: x, y: y, mods: mods);
		});
		return anchor:onRightClickMod(x: x, y: y, mods: mods);
	}

	replace Function of Boolean is onKey(Int is key, Int is mods){
		if({ :hasFocusInPopup() }, {
			return :popupRoot():onKey(key: key, mods: mods);
		});
		return anchor:onKey(key: key, mods: mods);
	}

	replace Function of Boolean is onText(String is ch, Int is mods){
		if({ :hasFocusInPopup() }, {
			return :popupRoot():onText(ch: ch, mods: mods);
		});
		return anchor:onText(ch: ch, mods: mods);
	}

	replace Function of Boolean is tick(Int is nowMs){
		local Boolean is changed: :stepAnim(nowMs: nowMs);
		if({ anchor:tick(nowMs: nowMs) }, { changed: true; });
		if({ open && :popupRoot():tick(nowMs: nowMs) }, { changed: true; });
		return changed;
	}

	replace Function of CursorShape is cursorAt(Int is x, Int is y){
		if({ dragging || :inGrip(x: x, y: y) }, { return CursorShape:POINTER; });
		local Int is re: if({ resizeMode != 0 }, { resizeMode }, { :hitResizeEdge(x: x, y: y) });
		if({ re == 1 }, { return CursorShape:EW_RESIZE; });
		if({ re == 2 }, { return CursorShape:NS_RESIZE; });
		if({ re == 3 }, { return CursorShape:NWSE_RESIZE; });
		if({ open && popupRect:contains(px: x, py: y) }, { return :popupRoot():cursorAt(x: x, y: y); });
		return anchor:cursorAt(x: x, y: y);
	}

	replace Function of String is tooltipAt(Int is x, Int is y){
		if({ :inGrip(x: x, y: y) && !dragging }, { return 'Drag to move'; });
		if({ open && popupRect:contains(px: x, py: y) }, {
			return :popupRoot():tooltipAt(x: x, y: y);
		});
		return anchor:tooltipAt(x: x, y: y);
	}

	replace Function is paint(DrawContext is ctx){
		anchor:paint(ctx: ctx);
	}

	replace Function is paintOverlay(DrawContext is ctx){
		if({ !open }, { return; });
		local Float is alpha: if({ hasAnim }, { anim:opacity:current }, { 1.0 });
		local Boolean is pushedVis: alpha < 0.999;
		if({ pushedVis }, { ctx:pushVisual(opacity: alpha); });
		:layoutPopup(viewW: ctx:canvas:width, viewH: ctx:canvas:height);
		local Int is bw: activeTheme:panelBorderPx(scaleFactor: activeScale:factor);
		local Int is radPx: activeScale:px(pt: activeTheme:panelCornerRadiusPt);
		DropdownPopup:shared:drawLayeredShadow(
			ctx: ctx, theme: activeTheme, scale: activeScale,
			x: popupRect:x, y: popupRect:y, w: popupRect:width, h: popupRect:height, radius: radPx
		);
		ctx:drawStyledBox(
			x: popupRect:x, y: popupRect:y, w: popupRect:width, h: popupRect:height,
			bgColor: activeTheme:menuBg, borderColor: activeTheme:menuBorder,
			thickness: bw, radius: radPx, style: activeTheme:panelBorderStyle
		);
		if({ draggable }, {
			local Int is gh: :gripHeight();
			if({ dragging || gripHovered }, {
				local Int is inset: if({ bw > 0 }, { bw }, { 1 });
				if({ popupRect:width > inset * 2 && gh > inset + 1 }, {
					ctx:fillRect(x: popupRect:x + inset, y: popupRect:y + inset, w: popupRect:width - inset * 2, h: gh - inset - 1, color: activeTheme:hoverBg);
				});
			});
			ctx:fillRect(x: popupRect:x, y: popupRect:y + gh - 1, w: popupRect:width, h: 1, color: activeTheme:menuBorder);
			local Int is dotCol: if({ dragging || gripHovered }, { activeTheme:textPrimary }, { activeTheme:textMuted });
			Gripper:shared:drawCentered(ctx: ctx, x: popupRect:x, y: popupRect:y, w: popupRect:width, h: gh, color: dotCol, cols: 4, rows: 2);
		});
		:popupRoot():paint(ctx: ctx);
		:popupRoot():paintOverlay(ctx: ctx);
		if({ resizable }, {
			local Int is activeEdge: if({ resizeMode != 0 }, { resizeMode }, { hoverResizeMode });
			if({ activeEdge != 0 }, {
				local Int is linePx: activeTheme:linePx(scaleFactor: activeScale:factor);
				if({ linePx < 2 }, { linePx: 2; });
				if({ activeEdge == 1 || activeEdge == 3 }, {
					ctx:fillRect(x: popupRect:x + popupRect:width - linePx, y: popupRect:y, w: linePx, h: popupRect:height, color: activeTheme:textAccent);
				});
				if({ activeEdge == 2 || activeEdge == 3 }, {
					ctx:fillRect(x: popupRect:x, y: popupRect:y + popupRect:height - linePx, w: popupRect:width, h: linePx, color: activeTheme:textAccent);
				});
			});
			local Int is gCol: if({ activeEdge != 0 }, { activeTheme:textAccent }, { activeTheme:textMuted });
			local Int is sz: activeScale:px(pt: 2.0);
			if({ sz < 2 }, { sz: 2; });
			local Int is step: sz * 2;
			local Int is rx: popupRect:x + popupRect:width - sz * 2;
			local Int is by: popupRect:y + popupRect:height - sz * 2;
			ctx:fillRect(x: rx, y: by, w: sz, h: sz, color: gCol);
			ctx:fillRect(x: rx - step, y: by, w: sz, h: sz, color: gCol);
			ctx:fillRect(x: rx, y: by - step, w: sz, h: sz, color: gCol);
		});
		if({ pushedVis }, { ctx:popVisual(); });
	}
}
