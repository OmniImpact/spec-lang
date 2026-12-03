#! Package base:wardrobe
#! Reusable floating popover wrapper pairing an anchor [Node] with overlay content via [DropdownBase].
#! Supports a draggable header/gripper bar with optional left/right buttons (defaulting to a centered-x close button on the right),
#! optional edge resizing, and per-session position memory across open/close toggles.

Class of DropdownBase is Popover{
	replace [String] is namespace: ['base', 'wardrobe'];

	merge [[String]] is using: [
		['base', 'suit', [InputEvent, KeyCode]],
		['base', 'fabric', [Color, DrawContext]],
		['base', 'suit', [Theme, EffectConfig]],
		['base', 'suit', 'layout', [Node, Size, Rect, Constraints, Scale, Padding]],
		['base', 'scrap', [DropdownBase, ScrollView, Button, Gripper, Line, ParsedEvent]]
	];

	Node is anchor: Node();
	Node is content: Node();
	Boolean is scrollable: true;
	ScrollView is contentScroll: ScrollView();
	Boolean is toggleOnAnchorClick: true;
	Boolean is closeOnOutsideClick: false;
	Float is padPt: 6.0;
	Float is maxWidthPt: 420.0;
	Float is maxHeightPt: 340.0;
	Boolean is draggable: true;
	Boolean is resizable: false;
	Boolean is showCloseButton: true;
	Node is headerLeft: Node();
	Node is headerRight: Node();
	Boolean is hasHeaderLeft: false;
	Boolean is hasHeaderRight: false;
	Function is onOpenChange: local Function(Boolean is _open){};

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
		Node is anchor: Node(),
		Node is content: Node(),
		Boolean is open: false,
		Boolean is toggleOnAnchorClick: true,
		Boolean is closeOnOutsideClick: false,
		Boolean is scrollable: true,
		Float is padPt: 6.0,
		Float is maxWidthPt: 420.0,
		Float is maxHeightPt: 340.0,
		Boolean is draggable: true,
		Boolean is resizable: false,
		Boolean is showCloseButton: true,
		Node is leftButton: Node(),
		Node is rightButton: Node(),
		Function is onOpenChange: local Function(Boolean is _open){}
	){
		:anchor: anchor;
		:content: content;
		:scrollable: scrollable;
		:contentScroll: ScrollView(
			child: Padding(all: padPt, child: content),
			compact: true,
			showEndCaps: true,
			showJumpButtons: true
		);
		:isOpen: open;
		:toggleOnAnchorClick: toggleOnAnchorClick;
		:closeOnOutsideClick: closeOnOutsideClick;
		:padPt: padPt;
		:maxWidthPt: maxWidthPt;
		:maxHeightPt: maxHeightPt;
		:draggable: draggable;
		:resizable: resizable;
		:showCloseButton: showCloseButton;
		:onOpenChange: onOpenChange;

		local Size is lsz: leftButton:measure(c: Constraints(minW: 0, maxW: 400, minH: 0, maxH: 200));
		:headerLeft: leftButton;
		:hasHeaderLeft: lsz:width > 0 || lsz:height > 0;

		local Size is rsz: rightButton:measure(c: Constraints(minW: 0, maxW: 400, minH: 0, maxH: 200));
		if({ rsz:width > 0 || rsz:height > 0 }, {
			:headerRight: rightButton;
			:hasHeaderRight: true;
		}, {
			if({ showCloseButton }, {
				local Button is closeBtn: Button(
					label: '×',
					compact: true,
					padXPt: 3.0,
					padYPt: 0.0,
					onClick: local Function(){ :setOpen(next: false); }
				);
				closeBtn:tooltip: 'Close';
				:headerRight: closeBtn as Node;
				:hasHeaderRight: true;
			}, {
				:headerRight: rightButton;
				:hasHeaderRight: false;
			});
		});
	}

	local Function of Node is popupRoot(){
		return if({ :scrollable }, { :contentScroll as Node }, { :content });
	}

	## Opens or closes the popover and fires [onOpenChange].
	Function is setOpen(Boolean is next){
		if({ next }, {
			if({ !:isOpen }, {
				:open();
				local Function is cb: :onOpenChange;
				cb(true);
			});
		}, {
			if({ :isOpen }, {
				:dragging: false;
				:gripHovered: false;
				:resizeMode: 0;
				:hoverResizeMode: 0;
				:close();
				local Function is cb: :onOpenChange;
				cb(false);
			});
		});
	}

	local Function of Int is gripHeight(){
		if({ !:draggable && !:hasHeaderLeft && !:hasHeaderRight }, { return 0; });
		local Float is uiSf: :activeTheme:sizes:uiScaleFactor;
		local Int is gh: :px(pt: 16.0 * uiSf);
		if({ gh < 14 }, { gh: 14; });
		local Int is padY: :px(pt: 2.0 * uiSf);
		local Constraints is loose: Constraints(minW: 0, maxW: 400, minH: 0, maxH: 200);
		if({ :hasHeaderLeft }, {
			local Size is lsz: :headerLeft:measure(c: loose);
			if({ lsz:height + padY > gh }, { gh: lsz:height + padY; });
		});
		if({ :hasHeaderRight }, {
			local Size is rsz: :headerRight:measure(c: loose);
			if({ rsz:height + padY > gh }, { gh: rsz:height + padY; });
		});
		return gh;
	}

	local Function of Boolean is inGrip(Int is x, Int is y){
		if({ !:draggable || !:isOpen }, { return false; });
		local Int is gh: :gripHeight();
		if({ gh <= 0 }, { return false; });
		return x >= :popupBounds:x && x < :popupBounds:x + :popupBounds:width && y >= :popupBounds:y && y < :popupBounds:y + gh;
	}

	local Function of Int is hitResizeEdge(Int is x, Int is y){
		if({ !:resizable || !:isOpen }, { return 0; });
		local Int is edge: :px(pt: 6.0 * :activeTheme:sizes:uiScaleFactor);
		if({ edge < 6 }, { edge: 6; });
		local Int is rx: :popupBounds:x + :popupBounds:width;
		local Int is by: :popupBounds:y + :popupBounds:height;
		local Boolean is inX: x >= :popupBounds:x && x <= rx + 2;
		local Boolean is inY: y >= :popupBounds:y && y <= by + 2;
		if({ !inX || !inY }, { return 0; });
		local Boolean is onRight: x >= rx - edge;
		local Boolean is onBottom: y >= by - edge;
		if({ onRight && onBottom }, { return 3; });
		if({ onRight }, { return 1; });
		if({ onBottom }, { return 2; });
		return 0;
	}

	## Applies [theme] styling tokens to this node and its subtree.
	replace Function is applyTheme(Theme is theme){
		:activeTheme: theme;
		:anchor:applyTheme(theme: theme);
		:popupRoot():applyTheme(theme: theme);
		if({ :hasHeaderLeft }, { :headerLeft:applyTheme(theme: theme); });
		if({ :hasHeaderRight }, { :headerRight:applyTheme(theme: theme); });
	}

	## Propagates display DPI [scale] to this node and its children.
	replace Function is setScale(Scale is scale){
		:activeScale: scale;
		:layoutDirty: true;
		:anchor:setScale(scale: scale);
		:popupRoot():setScale(scale: scale);
		if({ :hasHeaderLeft }, { :headerLeft:setScale(scale: scale); });
		if({ :hasHeaderRight }, { :headerRight:setScale(scale: scale); });
	}

	## Measures the desired size of this node within [c].
	replace Function of Size is onMeasure(Constraints is c){
		return :anchor:measure(c: c);
	}

	## Arranges this node and its children inside [bounds].
	replace Function is onArrange(Rect is bounds){
		:anchor:arrange(bounds: bounds);
	}

	## Executes update popup bounds.
	replace Function is updatePopupBounds(){
		local Float is uiSf: :activeTheme:sizes:uiScaleFactor;
		local Int is pad: if({ :padPt > 0.0 }, { :px(pt: :padPt * uiSf) }, { 0 });
		local Int is gh: :gripHeight();
		local Int is maxW: :px(pt: :maxWidthPt * uiSf);
		local Int is maxH: :px(pt: :maxHeightPt * uiSf);
		if({ :viewportW > 24 && (maxW <= 0 || maxW > :viewportW - 24) }, { maxW: :viewportW - 24; });
		if({ :viewportH > 24 && (maxH <= 0 || maxH > :viewportH - 24) }, { maxH: :viewportH - 24; });

		local Int is bw: if({ :activeTheme:layer:edge:thicknessPt > 0.0 }, {
			local Int is b: :px(pt: :activeTheme:layer:edge:thicknessPt * uiSf);
			if({ b < 1 }, { 1 }, { b })
		}, { 0 });

		local Int is cMaxW: if({ maxW > pad * 2 + bw * 2 }, { maxW - pad * 2 - bw * 2 }, { 64 });
		local Size is cs: :content:measure(c: Constraints(minW: 0, maxW: cMaxW, minH: 0, maxH: Constraints:UNBOUNDED));
		local Int is pw: cs:width + pad * 2 + bw * 2;
		local Int is ph: cs:height + gh + pad * 2 + bw;
		if({ :scrollable && maxH > 0 && ph > maxH }, {
			local Int is sbW: :px(pt: :activeTheme:sizes:compactScrollbarSizePt * uiSf);
			if({ sbW < 4 }, { sbW: 4; });
			pw: pw + sbW;
		});

		local Constraints is loose: Constraints(minW: 0, maxW: 400, minH: 0, maxH: 200);
		local Int is btnPadX: :px(pt: 4.0 * uiSf);
		local Int is headerMinW: btnPadX * 2;
		if({ :hasHeaderLeft }, {
			local Size is lsz: :headerLeft:measure(c: loose);
			headerMinW: headerMinW + lsz:width + btnPadX;
		});
		if({ :hasHeaderRight }, {
			local Size is rsz: :headerRight:measure(c: loose);
			headerMinW: headerMinW + rsz:width + btnPadX;
		});
		if({ :draggable }, {
			headerMinW: headerMinW + :px(pt: 28.0 * uiSf);
		});
		if({ pw < headerMinW }, { pw: headerMinW; });
		if({ maxW > 0 && pw > maxW && (!:resizable || :customWidthPx == 0) }, { pw: maxW; });
		if({ maxH > 0 && ph > maxH && (!:resizable || :customHeightPx == 0) }, { ph: maxH; });

		if({ :resizable && :customWidthPx > 0 }, {
			local Int is minW: :px(pt: 180.0 * uiSf);
			pw: :customWidthPx;
			if({ pw < minW }, { pw: minW; });
			if({ :viewportW > 16 && pw > :viewportW - 16 }, { pw: :viewportW - 16; });
		});
		if({ :resizable && :customHeightPx > 0 }, {
			local Int is minH: :px(pt: 120.0 * uiSf);
			ph: :customHeightPx;
			if({ ph < minH }, { ph: minH; });
			if({ :viewportH > 16 && ph > :viewportH - 16 }, { ph: :viewportH - 16; });
		});

		local Int is px: 0;
		local Int is py: 0;
		if({ :hasPinnedPos }, {
			px: :pinnedX + :dragOffsetX;
			py: :pinnedY + :dragOffsetY;
		}, {
			:placePopupRect(pw: pw, ph: ph);
			px: :popupBounds:x + :dragOffsetX;
			py: :popupBounds:y + :dragOffsetY;
			pw: :popupBounds:width;
			ph: :popupBounds:height;
		});

		if({ :viewportW > 0 }, {
			if({ px + pw > :viewportW - 4 }, { px: :viewportW - pw - 4; });
			if({ px < 4 }, { px: 4; });
		});
		if({ :viewportH > 0 }, {
			if({ py + ph > :viewportH - 4 }, { py: :viewportH - ph - 4; });
			if({ py < 4 }, { py: 4; });
		});
		:popupBounds: Rect(x: px, y: py, width: pw, height: ph);

		if({ gh > 0 }, {
			if({ :hasHeaderLeft }, {
				local Size is lsz2: :headerLeft:measure(c: loose);
				:headerLeft:arrange(bounds: Rect(
					x: px + btnPadX,
					y: py + (gh - lsz2:height) / 2,
					width: lsz2:width,
					height: lsz2:height
				));
			});
			if({ :hasHeaderRight }, {
				local Size is rsz2: :headerRight:measure(c: loose);
				:headerRight:arrange(bounds: Rect(
					x: px + pw - btnPadX - rsz2:width,
					y: py + (gh - rsz2:height) / 2,
					width: rsz2:width,
					height: rsz2:height
				));
			});
		});

		local Node is pr: :popupRoot();
		if({ :scrollable }, {
			local Int is scrollW: if({ pw > bw * 2 }, { pw - bw * 2 }, { 0 });
			local Int is scrollH: if({ ph > gh + bw }, { ph - gh - bw }, { 0 });
			:contentScroll:measure(c: Constraints(minW: scrollW, maxW: scrollW, minH: scrollH, maxH: scrollH));
			:contentScroll:arrange(bounds: Rect(x: px + bw, y: py + gh, width: scrollW, height: scrollH));
		}, {
			local Int is innerW: if({ pw > pad * 2 + bw * 2 }, { pw - pad * 2 - bw * 2 }, { 0 });
			local Int is innerH: if({ ph > gh + pad * 2 + bw }, { ph - gh - pad * 2 - bw }, { 0 });
			pr:measure(c: Constraints(minW: innerW, maxW: innerW, minH: 0, maxH: innerH));
			pr:arrange(bounds: Rect(x: px + bw + pad, y: py + gh + pad, width: innerW, height: innerH));
		});
	}

	## Handles the paint trigger callback with [ctx].
	replace Function is onPaintTrigger(DrawContext is ctx){
		:anchor:paint(ctx: ctx);
	}

	## Handles the paint popup callback with [ctx], [popupRect].
	replace Function is onPaintPopup(DrawContext is ctx, Rect is popupRect){
		local Float is uiSf: :activeTheme:sizes:uiScaleFactor;
		local Float is sf: :activeScale:factor * uiSf;
		local Int is gh: :gripHeight();
		if({ gh > 0 }, {
			local Int is bw: if({ :activeTheme:layer:edge:thicknessPt > 0.0 }, {
				local Int is b: :px(pt: :activeTheme:layer:edge:thicknessPt * uiSf);
				if({ b < 1 }, { 1 }, { b })
			}, { 0 });
			if({ :dragging || :gripHovered }, {
				local Color is hBg: :activeTheme:effects:hover:applyToColor(c: :activeTheme:layer:background:fill:baseColorA());
				local Int is hx: popupRect:x + bw;
				local Int is hy: popupRect:y + bw;
				local Int is hw: popupRect:width - bw * 2;
				local Int is hh: gh - bw - 1;
				if({ hw > 0 && hh > 0 }, {
					ctx:fillRect(x: hx, y: hy, w: hw, h: hh, color: hBg:toArgb());
				});
			});
			local Int is lineCol: :activeTheme:layer:edge:color:toArgb();
			ctx:fillRect(x: popupRect:x, y: popupRect:y + gh - 1, w: popupRect:width, h: 1, color: lineCol);
			if({ :draggable }, {
				local Color is fgCol: :activeTheme:foreground:background:fill:baseColorA();
				local Int is dotCol: if({ :dragging || :gripHovered }, { fgCol:toArgb() }, { fgCol:withAlphaByte(a: 140):toArgb() });
				Gripper:shared:drawCentered(
					ctx: ctx,
					x: popupRect:x,
					y: popupRect:y,
					w: popupRect:width,
					h: gh,
					color: dotCol,
					cols: 5,
					rows: 2,
					baseTextPt: :activeTheme:sizes:baseTextPt * 1.25,
					scaleFactor: sf
				);
			});
			if({ :hasHeaderLeft }, { :headerLeft:paint(ctx: ctx); });
			if({ :hasHeaderRight }, { :headerRight:paint(ctx: ctx); });
		});

		:popupRoot():paint(ctx: ctx);

		if({ :resizable }, {
			local Int is activeEdge: if({ :resizeMode != 0 }, { :resizeMode }, { :hoverResizeMode });
			local Int is accCol: :activeTheme:accent:background:fill:baseColorA():toArgb();
			if({ activeEdge != 0 }, {
				local Int is linePx: :px(pt: 2.0 * uiSf);
				if({ linePx < 2 }, { linePx: 2; });
				if({ activeEdge == 1 || activeEdge == 3 }, {
					ctx:fillRect(x: popupRect:x + popupRect:width - linePx, y: popupRect:y, w: linePx, h: popupRect:height, color: accCol);
				});
				if({ activeEdge == 2 || activeEdge == 3 }, {
					ctx:fillRect(x: popupRect:x, y: popupRect:y + popupRect:height - linePx, w: popupRect:width, h: linePx, color: accCol);
				});
			});
			local Int is diagCol: if({ activeEdge != 0 }, {
				:activeTheme:accent:background:fill:baseColorA():withAlphaByte(a: 128):toArgb()
			}, {
				:activeTheme:foreground:background:fill:baseColorA():withAlphaByte(a: 128):toArgb()
			});
			local Int is inset: :px(pt: 2.5 * uiSf);
			if({ inset < 2 }, { inset: 2; });
			local Int is span: :px(pt: 4.5 * uiSf);
			if({ span < 4 }, { span: 4; });
			local Float is diagTh: 1.25 * sf;
			if({ diagTh < 1.25 }, { diagTh: 1.25; });
			local Int is xR: popupRect:x + popupRect:width - inset;
			local Int is yB: popupRect:y + popupRect:height - inset;
			Line:drawSegment(ctx: ctx, x0: xR - span, y0: yB, x1: xR, y1: yB - span, color: diagCol, thickness: diagTh);
		});
	}

	## Handles the popup event callback with [ev], [popupRect].
	replace Function of Boolean is onPopupEvent(InputEvent is ev, Rect is popupRect){
		local ParsedEvent is pe: ParsedEvent:from(ev: ev);
		if({ :hasHeaderLeft && :headerLeft:onEvent(ev: ev) }, { return true; });
		if({ :hasHeaderRight && :headerRight:onEvent(ev: ev) }, { return true; });
		if({ :popupRoot():onEvent(ev: ev) }, { return true; });
		if({ pe:kind == 2 && pe:isLeftButton() && pe:pressed && popupRect:contains(px: pe:x, py: pe:y) }, {
			return true;
		});
		return false;
	}

	## Processes overlay input [ev] and returns `true` if handled.
	replace Function of Boolean is onOverlayEvent(InputEvent is ev){
		local ParsedEvent is pe: ParsedEvent:from(ev: ev);
		if({ !:visible || !:isOpen }, {
			if({ :popSuppressRelease && pe:kind == 2 && pe:isLeftButton() && !pe:pressed }, {
				:popSuppressRelease: false;
				return true;
			});
			return false;
		});
		:updatePopupBounds();

		if({ :dragging }, {
			if({ pe:kind == 1 }, {
				:dragOffsetX: :dragStartOffX + (pe:x - :dragStartPtrX);
				:dragOffsetY: :dragStartOffY + (pe:y - :dragStartPtrY);
				:updatePopupBounds();
				return true;
			});
			if({ pe:kind == 2 && pe:isLeftButton() && !pe:pressed }, {
				:dragging: false;
				return true;
			});
			return true;
		});

		if({ :resizeMode != 0 }, {
			if({ pe:kind == 1 }, {
				if({ :resizeMode == 1 || :resizeMode == 3 }, {
					:customWidthPx: :resizeStartW + (pe:x - :resizeStartPtrX);
				});
				if({ :resizeMode == 2 || :resizeMode == 3 }, {
					:customHeightPx: :resizeStartH + (pe:y - :resizeStartPtrY);
				});
				:updatePopupBounds();
				return true;
			});
			if({ pe:kind == 2 && pe:isLeftButton() && !pe:pressed }, {
				:resizeMode: 0;
				return true;
			});
			return true;
		});

		if({ pe:kind == 4 && pe:pressed && pe:key == KeyCode:ESC }, {
			:setOpen(next: false);
			return true;
		});

		if({ pe:kind == 1 }, {
			local Boolean is ghov: :inGrip(x: pe:x, y: pe:y)
				&& !(:hasHeaderLeft && :headerLeft:containsPoint(x: pe:x, y: pe:y))
				&& !(:hasHeaderRight && :headerRight:containsPoint(x: pe:x, y: pe:y));
			:gripHovered: ghov;
			:hoverResizeMode: :hitResizeEdge(x: pe:x, y: pe:y);
			if({ :hasHeaderLeft }, { :headerLeft:onEvent(ev: ev); });
			if({ :hasHeaderRight }, { :headerRight:onEvent(ev: ev); });
			if({ :popupBounds:contains(px: pe:x, py: pe:y) }, {
				:popupRoot():onEvent(ev: ev);
				return true;
			});
			return ghov || :hoverResizeMode != 0;
		});

		if({ pe:kind == 2 && pe:isLeftButton() && pe:pressed }, {
			if({ :hasHeaderLeft && :headerLeft:containsPoint(x: pe:x, y: pe:y) }, {
				:headerLeft:onEvent(ev: ev);
				return true;
			});
			if({ :hasHeaderRight && :headerRight:containsPoint(x: pe:x, y: pe:y) }, {
				:headerRight:onEvent(ev: ev);
				return true;
			});
			if({ :inGrip(x: pe:x, y: pe:y) }, {
				:dragging: true;
				:dragStartPtrX: pe:x;
				:dragStartPtrY: pe:y;
				:dragStartOffX: :dragOffsetX;
				:dragStartOffY: :dragOffsetY;
				return true;
			});
			local Int is re: :hitResizeEdge(x: pe:x, y: pe:y);
			if({ re != 0 }, {
				:resizeMode: re;
				:resizeStartPtrX: pe:x;
				:resizeStartPtrY: pe:y;
				:resizeStartW: :popupBounds:width;
				:resizeStartH: :popupBounds:height;
				:pinnedX: :popupBounds:x;
				:pinnedY: :popupBounds:y;
				:hasPinnedPos: true;
				:dragOffsetX: 0;
				:dragOffsetY: 0;
				return true;
			});
		});

		if({ :onPopupEvent(ev: ev, popupRect: :popupBounds) }, {
			return true;
		});
		if({ pe:kind == 3 && :popupBounds:contains(px: pe:x, py: pe:y) }, {
			return true;
		});
		if({ :closeOnOutsideClick && pe:kind == 2 && pe:isLeftButton() && pe:pressed }, {
			if({ !:popupBounds:contains(px: pe:x, py: pe:y) && !:containsPoint(x: pe:x, y: pe:y) }, {
				:setOpen(next: false);
				:popSuppressRelease: true;
				return true;
			});
		});
		return :popupBounds:contains(px: pe:x, py: pe:y);
	}

	## Advances active animations to [nowMs], returning `true` while still animating.
	replace Function of Boolean is stepAnimations(Int is nowMs){
		if({ !:visible }, { return false; });
		local Boolean is active: :anim:step(nowMs: nowMs);
		if({ :anchor:stepAnimations(nowMs: nowMs) }, { active: true; });
		if({ :isOpen }, {
			if({ :hasHeaderLeft && :headerLeft:stepAnimations(nowMs: nowMs) }, { active: true; });
			if({ :hasHeaderRight && :headerRight:stepAnimations(nowMs: nowMs) }, { active: true; });
			if({ :popupRoot():stepAnimations(nowMs: nowMs) }, { active: true; });
		});
		return active;
	}

	## Handles the handle event callback with [ev].
	replace Function of Boolean is onHandleEvent(InputEvent is ev){
		local ParsedEvent is pe: ParsedEvent:from(ev: ev);
		if({ pe:kind == 1 }, {
			:hovered: :containsPoint(x: pe:x, y: pe:y);
		});
		local Boolean is anchorHandled: :anchor:onEvent(ev: ev);
		if({ :toggleOnAnchorClick && pe:kind == 2 && pe:isLeftButton() && !pe:pressed && :containsPoint(x: pe:x, y: pe:y) }, {
			:setOpen(next: !:isOpen);
			return true;
		});
		return anchorHandled;
	}

	## Computes/returns cursor overlay at (`Int`) from [x], [y].
	replace Function of Int is cursorOverlayAt(Int is x, Int is y){
		if({ !:visible || !:isOpen }, { return 0; });
		local Int is re: if({ :resizeMode != 0 }, { :resizeMode }, { :hitResizeEdge(x: x, y: y) });
		if({ re == 1 }, { return 3; });
		if({ re == 2 }, { return 4; });
		if({ re == 3 }, { return 5; });
		if({ :popupBounds:contains(px: x, py: y) }, {
			return :popupRoot():cursorAt(x: x, y: y);
		});
		return 0;
	}

	## Computes/returns tooltip at (`String`) from [x], [y].
	replace Function of String is tooltipAt(Int is x, Int is y){
		if({ :isOpen }, {
			if({ :hasHeaderLeft && :headerLeft:containsPoint(x: x, y: y) }, {
				return :headerLeft:tooltipAt(x: x, y: y);
			});
			if({ :hasHeaderRight && :headerRight:containsPoint(x: x, y: y) }, {
				return :headerRight:tooltipAt(x: x, y: y);
			});
			if({ :inGrip(x: x, y: y) && !:dragging }, {
				return 'Drag to move';
			});
			if({ :popupBounds:contains(px: x, py: y) }, {
				return :popupRoot():tooltipAt(x: x, y: y);
			});
		});
		return :anchor:tooltipAt(x: x, y: y);
	}
}
