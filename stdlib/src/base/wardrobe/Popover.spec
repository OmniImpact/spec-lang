#! Package base:wardrobe
#! Reusable floating popover wrapper pairing an anchor [Node] with overlay content via [DropdownBase].
#! Supports a draggable header/gripper bar with optional left/right buttons (defaulting to a centered-x close button on the right),
#! optional edge resizing, and per-session position memory across open/close toggles.

Class of DropdownBase is Popover{
	replace [String] is namespace: ['base', 'wardrobe'];

	merge [[String]] is using: [
		['base', 'signal', [BoolEmitter, SignalBag]],
		['base', 'suit', [InputEvent, KeyCode]],
		['base', 'fabric', [Color, DrawContext]],
		['base', 'suit', [Theme]],
		['base', 'suit', 'layout', [Node, Size, Rect, Constraints, Scale, Padding]],
		['base', 'scrap', [DropdownBase, ScrollView, Button, Gripper, Line, ParsedEvent]]
	];

	Node is anchor: ();
	Node is content: ();
	Boolean is scrollable: true;
	ScrollView is contentScroll: ();
	Boolean is toggleOnAnchorClick: true;
	Boolean is closeOnOutsideClick: false;
	Boolean is closeOnEscape: true;
	Float is padPt: 6.0;
	Float is maxWidthPt: 420.0;
	Float is maxHeightPt: 340.0;
	Float is minWidthPt: 180.0;
	Float is minHeightPt: 120.0;
	Boolean is draggable: true;
	Boolean is resizable: false;
	Boolean is showCloseButton: true;
	Node is headerLeft: ();
	Node is headerRight: ();
	Boolean is hasHeaderLeft: false;
	Boolean is hasHeaderRight: false;
	Function is onOpenChange: local Function(Boolean is _open){};
	local BoolEmitter is openEmitter: (initial: false);
	local Boolean is hasOpenEmitter: false;
	local SignalBag is signalBag: ();

	local Boolean is popSuppressRelease: false;
	local Boolean is dragging: false;
	local Boolean is gripHovered: false;
	local Int is dragOffsetX: 0;
	local Int is dragOffsetY: 0;
	local Int is dragStartPtrX: 0;
	local Int is dragStartPtrY: 0;
	local Int is dragStartOffX: 0;
	local Int is dragStartOffY: 0;
	local Int is customWidthPx: 0;
	local Int is customHeightPx: 0;
	local Int is resizeMode: 0;
	local Int is hoverResizeMode: 0;
	local Int is resizeStartPtrX: 0;
	local Int is resizeStartPtrY: 0;
	local Int is resizeStartW: 0;
	local Int is resizeStartH: 0;
	local Boolean is hasPinnedPos: false;
	local Int is pinnedX: 0;
	local Int is pinnedY: 0;

	## Initializes a new [Popover] instance with [anchor].
	replace Function is init(
		Node is anchor: (),
		Node is content: (),
		Boolean | BoolEmitter is open: false,
		Boolean is toggleOnAnchorClick: true,
		Boolean is closeOnOutsideClick: false,
		Boolean is closeOnEscape: true,
		Boolean is scrollable: true,
		Float is padPt: 6.0,
		Float is maxWidthPt: 420.0,
		Float is maxHeightPt: 340.0,
		Float is minWidthPt: 180.0,
		Float is minHeightPt: 120.0,
		Boolean is draggable: true,
		Boolean is resizable: false,
		Boolean is showCloseButton: true,
		Node is leftButton: (),
		Node is rightButton: (),
		Function is onOpenChange: local Function(Boolean is _open){}
	){
		:anchor: anchor;
		:content: content;
		:scrollable: scrollable;
		contentScroll: ScrollView(
			child: Padding(all: padPt, child: content),
			compact: true,
			showEndCaps: true,
			showJumpButtons: true
		);
		isOpen: match(on: open, when: [
			Boolean: local Function of Boolean(Boolean is b){ return b; },
			BoolEmitter: local Function of Boolean(BoolEmitter is em){
				openEmitter: em;
				hasOpenEmitter: true;
				signalBag:track(
					slot: 'open',
					emitter: em,
					collector: em:collect(onEmit: local Function(Boolean is next){ setOpen(next: next); })
				);
				return em:current();
			}
		]);
		:toggleOnAnchorClick: toggleOnAnchorClick;
		:closeOnOutsideClick: closeOnOutsideClick;
		:closeOnEscape: closeOnEscape;
		:padPt: padPt;
		:maxWidthPt: maxWidthPt;
		:maxHeightPt: maxHeightPt;
		:minWidthPt: if({ minWidthPt < 100.0 }, { 100.0 }, { minWidthPt });
		:minHeightPt: if({ minHeightPt < 80.0 }, { 80.0 }, { minHeightPt });
		:draggable: draggable;
		:resizable: resizable;
		:showCloseButton: showCloseButton;
		:onOpenChange: onOpenChange;

		local Size is lsz: leftButton:measure(c: Constraints(minW: 0, maxW: 400, minH: 0, maxH: 200));
		headerLeft: leftButton;
		hasHeaderLeft: lsz:width > 0 || lsz:height > 0;

		local Size is rsz: rightButton:measure(c: Constraints(minW: 0, maxW: 400, minH: 0, maxH: 200));
		if { rsz:width > 0 || rsz:height > 0 } then {
			headerRight: rightButton;
			hasHeaderRight: true;
		} else {
			if { showCloseButton } then {
				local Button is closeBtn: (
					label: '×',
					compact: true,
					padXPt: 3.0,
					padYPt: 0.0,
					onClick: local Function(){ setOpen(next: false); }
				);
				closeBtn:tooltip: 'Close';
				headerRight: closeBtn as Node;
				hasHeaderRight: true;
			} else {
				headerRight: rightButton;
				hasHeaderRight: false;
			}
		}
	}

	local Function of Node is popupRoot(){
		return if({ scrollable }, { :contentScroll as Node }, { content });
	}

	## Opens or closes the popover and fires [onOpenChange].
	Function is setOpen(Boolean is next){
		if { next } then {
			if { !isOpen } then {
				open();
				if { hasOpenEmitter && !openEmitter:current() } then { openEmitter:emit(value: true); }
				local Function is cb: onOpenChange;
				cb(true);
			}
		} else {
			if { isOpen } then {
				dragging: false;
				gripHovered: false;
				resizeMode: 0;
				hoverResizeMode: 0;
				close();
				if { hasOpenEmitter && openEmitter:current() } then { openEmitter:emit(value: false); }
				local Function is cb: onOpenChange;
				cb(false);
			}
		}
	}

	local Function of Int is gripHeight(){
		if { !draggable && !hasHeaderLeft && !hasHeaderRight } then { return 0; }
		local Float is uiSf: activeTheme:sizes:uiScaleFactor;
		local Int is gh: px(pt: 16.0 * uiSf);
		if { gh < 14 } then { gh: 14; }
		local Int is padY: px(pt: 2.0 * uiSf);
		local Constraints is loose: (minW: 0, maxW: 400, minH: 0, maxH: 200);
		if { hasHeaderLeft } then {
			local Size is lsz: headerLeft:measure(c: loose);
			if { lsz:height + padY > gh } then { gh: lsz:height + padY; }
		}
		if { hasHeaderRight } then {
			local Size is rsz: headerRight:measure(c: loose);
			if { rsz:height + padY > gh } then { gh: rsz:height + padY; }
		}
		return gh;
	}

	local Function of Boolean is inGrip(Int is x, Int is y){
		if { !draggable || !isOpen } then { return false; }
		local Int is gh: gripHeight();
		if { gh <= 0 } then { return false; }
		return x >= popupBounds:x && x < popupBounds:x + popupBounds:width && y >= popupBounds:y && y < popupBounds:y + gh;
	}

	local Function of Int is hitResizeEdge(Int is x, Int is y){
		if { !resizable || !isOpen } then { return 0; }
		local Int is edge: px(pt: 6.0 * activeTheme:sizes:uiScaleFactor);
		if { edge < 6 } then { edge: 6; }
		local Int is rx: popupBounds:x + popupBounds:width;
		local Int is by: popupBounds:y + popupBounds:height;
		local Boolean is inX: x >= popupBounds:x && x <= rx + 2;
		local Boolean is inY: y >= popupBounds:y && y <= by + 2;
		if { !inX || !inY } then { return 0; }
		local Boolean is onRight: x >= rx - edge;
		local Boolean is onBottom: y >= by - edge;
		if { onRight && onBottom } then { return 3; }
		if { onRight } then { return 1; }
		if { onBottom } then { return 2; }
		return 0;
	}

	## Applies [theme] styling tokens to this node and its subtree.
	replace Function is applyTheme(Theme is theme){
		activeTheme: theme;
		anchor:applyTheme(theme: theme);
		popupRoot():applyTheme(theme: theme);
		if { hasHeaderLeft } then { headerLeft:applyTheme(theme: theme); }
		if { hasHeaderRight } then { headerRight:applyTheme(theme: theme); }
	}

	## Propagates display DPI [scale] to this node and its children.
	replace Function is setScale(Scale is scale){
		activeScale: scale;
		layoutDirty: true;
		anchor:setScale(scale: scale);
		popupRoot():setScale(scale: scale);
		if { hasHeaderLeft } then { headerLeft:setScale(scale: scale); }
		if { hasHeaderRight } then { headerRight:setScale(scale: scale); }
	}

	## Measures the desired size of this node within [c].
	replace Function of Size is onMeasure(Constraints is c){
		return anchor:measure(c: c);
	}

	## Arranges this node and its children inside [bounds].
	replace Function is onArrange(Rect is bounds){
		anchor:arrange(bounds: bounds);
	}

	local Function is layoutHeaderButtons(Int is px, Int is py, Int is pw, Int is gh, Int is btnPadX, Constraints is loose){
		if { gh <= 0 } then { return; }
		if { hasHeaderLeft } then {
			local Size is lsz2: headerLeft:measure(c: loose);
			headerLeft:arrange(bounds: Rect(
				x: px + btnPadX,
				y: py + (gh - lsz2:height) / 2,
				width: lsz2:width,
				height: lsz2:height
			));
		}
		if { hasHeaderRight } then {
			local Size is rsz2: headerRight:measure(c: loose);
			headerRight:arrange(bounds: Rect(
				x: px + pw - btnPadX - rsz2:width,
				y: py + (gh - rsz2:height) / 2,
				width: rsz2:width,
				height: rsz2:height
			));
		}
	}

	## Executes update popup bounds.
	replace Function is updatePopupBounds(){
		local Float is uiSf: activeTheme:sizes:uiScaleFactor;
		local Int is pad: if({ padPt > 0.0 }, { :px(pt: padPt * uiSf) }, { 0 });
		local Int is gh: gripHeight();
		local Int is maxW: :px(pt: maxWidthPt * uiSf);
		local Int is maxH: :px(pt: maxHeightPt * uiSf);
		if { viewportW > 24 && (maxW <= 0 || maxW > viewportW - 24) } then { maxW: viewportW - 24; }
		if { viewportH > 24 && (maxH <= 0 || maxH > viewportH - 24) } then { maxH: viewportH - 24; }

		local Int is bw: if({ activeTheme:layer:edge:thicknessPt > 0.0 }, {
			local Int is b: :px(pt: activeTheme:layer:edge:thicknessPt * uiSf);
			if({ b < 1 }, { 1 }, { b })
		}, { 0 });

		local Int is cMaxW: if({ maxW > pad * 2 + bw * 2 }, { maxW - pad * 2 - bw * 2 }, { 64 });
		local Boolean is contentDirty: content:layoutDirty;
		local Size is cs: content:measure(c: Constraints(minW: 0, maxW: cMaxW, minH: 0, maxH: Constraints:UNBOUNDED));
		if { contentDirty } then { content:markLayoutDirty(); }
		local Int is pw: cs:width + pad * 2 + bw * 2;
		local Int is ph: cs:height + gh + pad * 2 + bw;
		if { scrollable && maxH > 0 && ph > maxH } then {
			local Int is sbW: :px(pt: activeTheme:sizes:compactScrollbarSizePt * uiSf);
			if { sbW < 4 } then { sbW: 4; }
			pw: pw + sbW;
		}

		local Constraints is loose: (minW: 0, maxW: 400, minH: 0, maxH: 200);
		local Int is btnPadX: :px(pt: 4.0 * uiSf);
		local Int is headerMinW: btnPadX * 2;
		if { hasHeaderLeft } then {
			local Size is lsz: headerLeft:measure(c: loose);
			headerMinW: headerMinW + lsz:width + btnPadX;
		}
		if { hasHeaderRight } then {
			local Size is rsz: headerRight:measure(c: loose);
			headerMinW: headerMinW + rsz:width + btnPadX;
		}
		if { draggable } then {
			headerMinW: headerMinW + :px(pt: 28.0 * uiSf);
		}
		if { pw < headerMinW } then { pw: headerMinW; }
		local Int is minW: :px(pt: minWidthPt * uiSf);
		local Int is minH: :px(pt: minHeightPt * uiSf);
		if { pw < minW } then { pw: minW; }
		if { ph < minH } then { ph: minH; }
		if { maxW > 0 && pw > maxW && (!resizable || customWidthPx == 0) } then { pw: maxW; }
		if { maxH > 0 && ph > maxH && (!resizable || customHeightPx == 0) } then { ph: maxH; }

		if { resizable && customWidthPx > 0 } then {
			pw: customWidthPx;
			if { pw < minW } then { pw: minW; }
			if { viewportW > 16 && pw > viewportW - 16 } then { pw: viewportW - 16; }
		}
		if { resizable && customHeightPx > 0 } then {
			ph: customHeightPx;
			if { ph < minH } then { ph: minH; }
			if { viewportH > 16 && ph > viewportH - 16 } then { ph: viewportH - 16; }
		}

		local Int is px: 0;
		local Int is py: 0;
		if { hasPinnedPos } then {
			px: pinnedX + dragOffsetX;
			py: pinnedY + dragOffsetY;
		} else {
			placePopupRect(pw: pw, ph: ph);
			if { popupBounds:height < ph && viewportH > 24 && ph <= viewportH - 8 } then {
				local Int is cx: bounds:x + (bounds:width - pw) / 2;
				local Int is cy: bounds:y + (bounds:height - ph) / 2;
				px: cx + dragOffsetX;
				py: cy + dragOffsetY;
			} else {
				px: popupBounds:x + dragOffsetX;
				py: popupBounds:y + dragOffsetY;
				pw: popupBounds:width;
				ph: popupBounds:height;
			}
		}

		if { viewportW > 0 } then {
			if { px + pw > viewportW - 4 } then { px: viewportW - pw - 4; }
			if { px < 4 } then { px: 4; }
		}
		if { viewportH > 0 } then {
			if { py + ph > viewportH - 4 } then { py: viewportH - ph - 4; }
			if { py < 4 } then { py: 4; }
		}
		popupBounds: Rect(x: px, y: py, width: pw, height: ph);

		layoutHeaderButtons(px: px, py: py, pw: pw, gh: gh, btnPadX: btnPadX, loose: loose);

		local Node is pr: popupRoot();
		if { scrollable } then {
			local Int is scrollW: if({ pw > bw * 2 }, { pw - bw * 2 }, { 0 });
			local Int is scrollH: if({ ph > gh + bw }, { ph - gh - bw }, { 0 });
			contentScroll:measure(c: Constraints(minW: scrollW, maxW: scrollW, minH: scrollH, maxH: scrollH));
			contentScroll:arrange(bounds: Rect(x: px + bw, y: py + gh, width: scrollW, height: scrollH));
		} else {
			local Int is innerW: if({ pw > pad * 2 + bw * 2 }, { pw - pad * 2 - bw * 2 }, { 0 });
			local Int is innerH: if({ ph > gh + pad * 2 + bw }, { ph - gh - pad * 2 - bw }, { 0 });
			pr:measure(c: Constraints(minW: innerW, maxW: innerW, minH: 0, maxH: innerH));
			pr:arrange(bounds: Rect(x: px + bw + pad, y: py + gh + pad, width: innerW, height: innerH));
		}
	}

	## Handles the paint trigger callback with [ctx].
	replace Function is onPaintTrigger(DrawContext is ctx){
		anchor:paint(ctx: ctx);
	}

	## Handles the paint popup callback with [ctx], [popupRect].
	replace Function is onPaintPopup(DrawContext is ctx, Rect is popupRect){
		local Float is uiSf: activeTheme:sizes:uiScaleFactor;
		local Float is sf: activeScale:factor * uiSf;
		local Int is gh: gripHeight();
		if { gh > 0 } then {
			local Int is bw: if({ activeTheme:layer:edge:thicknessPt > 0.0 }, {
				local Int is b: px(pt: activeTheme:layer:edge:thicknessPt * uiSf);
				if({ b < 1 }, { 1 }, { b })
			}, { 0 });
			if { dragging || gripHovered } then {
				local Color is hBg: activeTheme:effects:hover:applyToColor(c: activeTheme:layer:background:fill:baseColorA());
				local Int is hx: popupRect:x + bw;
				local Int is hy: popupRect:y + bw;
				local Int is hw: popupRect:width - bw * 2;
				local Int is hh: gh - bw - 1;
				if { hw > 0 && hh > 0 } then {
					ctx:fillRect(x: hx, y: hy, w: hw, h: hh, color: hBg:toArgb());
				}
			}
			local Int is lineCol: activeTheme:layer:edge:color:toArgb();
			ctx:fillRect(x: popupRect:x, y: popupRect:y + gh - 1, w: popupRect:width, h: 1, color: lineCol);
			if { draggable } then {
				local Color is fgCol: activeTheme:foreground:background:fill:baseColorA();
				local Int is dotCol: if({ dragging || gripHovered }, { fgCol:toArgb() }, { fgCol:withAlphaByte(a: 140):toArgb() });
				Gripper:shared:drawCentered(
					ctx: ctx,
					x: popupRect:x,
					y: popupRect:y,
					w: popupRect:width,
					h: gh,
					color: dotCol,
					cols: 5,
					rows: 2,
					baseTextPt: activeTheme:sizes:baseTextPt * 1.25,
					scaleFactor: sf
				);
			}
			if { hasHeaderLeft } then { headerLeft:paint(ctx: ctx); }
			if { hasHeaderRight } then { headerRight:paint(ctx: ctx); }
		}

		popupRoot():paint(ctx: ctx);

		if { resizable } then {
			local Int is activeEdge: if({ resizeMode != 0 }, { resizeMode }, { hoverResizeMode });
			local Int is accCol: activeTheme:accent:background:fill:baseColorA():toArgb();
			if { activeEdge != 0 } then {
				local Int is linePx: px(pt: 2.0 * uiSf);
				if { linePx < 2 } then { linePx: 2; }
				if { activeEdge == 1 || activeEdge == 3 } then {
					ctx:fillRect(x: popupRect:x + popupRect:width - linePx, y: popupRect:y, w: linePx, h: popupRect:height, color: accCol);
				}
				if { activeEdge == 2 || activeEdge == 3 } then {
					ctx:fillRect(x: popupRect:x, y: popupRect:y + popupRect:height - linePx, w: popupRect:width, h: linePx, color: accCol);
				}
			}
			local Int is diagCol: if({ activeEdge != 0 }, {
				activeTheme:accent:background:fill:baseColorA():withAlphaByte(a: 128):toArgb()
			}, {
				activeTheme:foreground:background:fill:baseColorA():withAlphaByte(a: 128):toArgb()
			});
			local Int is inset: px(pt: 2.5 * uiSf);
			if { inset < 2 } then { inset: 2; }
			local Int is span: px(pt: 4.5 * uiSf);
			if { span < 4 } then { span: 4; }
			local Float is diagTh: 1.25 * sf;
			if { diagTh < 1.25 } then { diagTh: 1.25; }
			local Int is xR: popupRect:x + popupRect:width - inset;
			local Int is yB: popupRect:y + popupRect:height - inset;
			Line:drawSegment(ctx: ctx, x0: xR - span, y0: yB, x1: xR, y1: yB - span, color: diagCol, thickness: diagTh);
		}
	}

	## Handles the popup event callback with [ev], [popupRect].
	replace Function of Boolean is onPopupEvent(InputEvent is ev, Rect is popupRect){
		local ParsedEvent is pe: ParsedEvent:from(ev: ev);
		if { hasHeaderLeft && headerLeft:onEvent(ev: ev) } then { return true; }
		if { hasHeaderRight && headerRight:onEvent(ev: ev) } then { return true; }
		if { popupRoot():onEvent(ev: ev) } then { return true; }
		if { pe:kind == 2 && pe:isLeftButton() && pe:pressed && popupRect:contains(px: pe:x, py: pe:y) } then {
			return true;
		}
		return false;
	}

	## Paints anchor overlays, the popover popup layer, and any child overlays inside the popup.
	merge Function is paintOverlay(DrawContext is ctx){
		if { !visible } then { return; }
		anchor:paintOverlay(ctx: ctx);
		(ctx: ctx);
		if { isOpen } then {
			popupRoot():paintOverlay(ctx: ctx);
		}
	}

	## Processes overlay input [ev] and returns `true` if handled.
	replace Function of Boolean is onOverlayEvent(InputEvent is ev){
		local ParsedEvent is pe: ParsedEvent:from(ev: ev);
		if { !visible || !isOpen } then {
			if { popSuppressRelease && pe:kind == 2 && pe:isLeftButton() && !pe:pressed } then {
				popSuppressRelease: false;
				return true;
			}
			return anchor:onOverlayEvent(ev: ev);
		}
		if { popupRoot():onOverlayEvent(ev: ev) } then {
			return true;
		}
		updatePopupBounds();

		if { dragging } then {
			if { pe:kind == 1 } then {
				dragOffsetX: dragStartOffX + (pe:x - dragStartPtrX);
				dragOffsetY: dragStartOffY + (pe:y - dragStartPtrY);
				updatePopupBounds();
				return true;
			}
			if { pe:kind == 2 && pe:isLeftButton() && !pe:pressed } then {
				dragging: false;
				return true;
			}
			return true;
		}

		if { resizeMode != 0 } then {
			if { pe:kind == 1 } then {
				if { resizeMode == 1 || resizeMode == 3 } then {
					customWidthPx: resizeStartW + (pe:x - resizeStartPtrX);
				}
				if { resizeMode == 2 || resizeMode == 3 } then {
					customHeightPx: resizeStartH + (pe:y - resizeStartPtrY);
				}
				updatePopupBounds();
				return true;
			}
			if { pe:kind == 2 && pe:isLeftButton() && !pe:pressed } then {
				resizeMode: 0;
				return true;
			}
			return true;
		}

		if { closeOnEscape && pe:kind == 4 && pe:pressed && pe:key == KeyCode:ESC } then {
			setOpen(next: false);
			return true;
		}

		if { pe:kind == 1 } then {
			local Boolean is ghov: inGrip(x: pe:x, y: pe:y)
				&& !(hasHeaderLeft && headerLeft:containsPoint(x: pe:x, y: pe:y))
				&& !(hasHeaderRight && headerRight:containsPoint(x: pe:x, y: pe:y));
			gripHovered: ghov;
			hoverResizeMode: hitResizeEdge(x: pe:x, y: pe:y);
			if { hasHeaderLeft } then { headerLeft:onEvent(ev: ev); }
			if { hasHeaderRight } then { headerRight:onEvent(ev: ev); }
			if { popupBounds:contains(px: pe:x, py: pe:y) } then {
				popupRoot():onEvent(ev: ev);
				return true;
			}
			return ghov || hoverResizeMode != 0;
		}

		if { pe:kind == 2 && pe:isLeftButton() && pe:pressed } then {
			if { hasHeaderLeft && headerLeft:containsPoint(x: pe:x, y: pe:y) } then {
				headerLeft:onEvent(ev: ev);
				return true;
			}
			if { hasHeaderRight && headerRight:containsPoint(x: pe:x, y: pe:y) } then {
				headerRight:onEvent(ev: ev);
				return true;
			}
			if { inGrip(x: pe:x, y: pe:y) } then {
				dragging: true;
				dragStartPtrX: pe:x;
				dragStartPtrY: pe:y;
				dragStartOffX: dragOffsetX;
				dragStartOffY: dragOffsetY;
				return true;
			}
			local Int is re: hitResizeEdge(x: pe:x, y: pe:y);
			if { re != 0 } then {
				resizeMode: re;
				resizeStartPtrX: pe:x;
				resizeStartPtrY: pe:y;
				resizeStartW: popupBounds:width;
				resizeStartH: popupBounds:height;
				pinnedX: popupBounds:x;
				pinnedY: popupBounds:y;
				hasPinnedPos: true;
				dragOffsetX: 0;
				dragOffsetY: 0;
				return true;
			}
		}

		if { onPopupEvent(ev: ev, popupRect: popupBounds) } then {
			return true;
		}
		if { pe:kind == 3 && popupBounds:contains(px: pe:x, py: pe:y) } then {
			return true;
		}
		if { closeOnOutsideClick && pe:kind == 2 && pe:isLeftButton() && pe:pressed } then {
			if { !popupBounds:contains(px: pe:x, py: pe:y) && !containsPoint(x: pe:x, y: pe:y) } then {
				setOpen(next: false);
				popSuppressRelease: true;
				return true;
			}
		}
		return popupBounds:contains(px: pe:x, py: pe:y);
	}

	## Advances active animations to [nowMs], returning `true` while still animating.
	replace Function of Boolean is stepAnimations(Int is nowMs){
		if { !visible } then { return false; }
		local Boolean is active: anim:step(nowMs: nowMs);
		if { anchor:stepAnimations(nowMs: nowMs) } then { active: true; }
		if { isOpen } then {
			if { hasHeaderLeft && headerLeft:stepAnimations(nowMs: nowMs) } then { active: true; }
			if { hasHeaderRight && headerRight:stepAnimations(nowMs: nowMs) } then { active: true; }
			if { popupRoot():stepAnimations(nowMs: nowMs) } then { active: true; }
		}
		return active;
	}

	## Handles the handle event callback with [ev].
	replace Function of Boolean is onHandleEvent(InputEvent is ev){
		local ParsedEvent is pe: ParsedEvent:from(ev: ev);
		if { pe:kind == 1 } then {
			hovered: containsPoint(x: pe:x, y: pe:y);
		}
		local Boolean is anchorHandled: anchor:onEvent(ev: ev);
		if { toggleOnAnchorClick && pe:kind == 2 && pe:isLeftButton() && !pe:pressed && containsPoint(x: pe:x, y: pe:y) } then {
			setOpen(next: !isOpen);
			return true;
		}
		return anchorHandled;
	}

	## Computes/returns cursor overlay at (`Int`) from [x], [y].
	replace Function of Int is cursorOverlayAt(Int is x, Int is y){
		if { !visible || !isOpen } then { return 0; }
		local Int is re: if({ resizeMode != 0 }, { resizeMode }, { hitResizeEdge(x: x, y: y) });
		if { re == 1 } then { return 3; }
		if { re == 2 } then { return 4; }
		if { re == 3 } then { return 5; }
		if { popupBounds:contains(px: x, py: y) } then {
			return popupRoot():cursorAt(x: x, y: y);
		}
		return 0;
	}

	## Computes/returns tooltip at (`String`) from [x], [y].
	replace Function of String is tooltipAt(Int is x, Int is y){
		if { isOpen } then {
			if { hasHeaderLeft && headerLeft:containsPoint(x: x, y: y) } then {
				return headerLeft:tooltipAt(x: x, y: y);
			}
			if { hasHeaderRight && headerRight:containsPoint(x: x, y: y) } then {
				return headerRight:tooltipAt(x: x, y: y);
			}
			if { inGrip(x: x, y: y) && !dragging } then {
				return 'Drag to move';
			}
			if { popupBounds:contains(px: x, py: y) } then {
				return popupRoot():tooltipAt(x: x, y: y);
			}
		}
		return anchor:tooltipAt(x: x, y: y);
	}
}
