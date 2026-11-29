#! Package base:scrap
#! Time picker dropdown button with a floating [TimeSelector] overlay placed via [DropdownPopup].

Class of SewNode is TimeDropdown{
	replace [String] is namespace: ['base', 'scrap'];

	merge [[String]] is using: [
		['base', 'sys', DateTime],
		['base', 'sys', as DateTime()],
		['base', 'sew', SewNode],
		['base', 'fabric', [FillStyle, AnimState]],
		['base', 'scrap', DropdownPopup],
		['base', 'scrap', TimeSelector],
		['base', 'fabric', 'svg', SvgRenderer]
	];

	DateTime is value: DateTime:now();
	Boolean is use24Hour: false;
	Boolean is showSeconds: false;
	String is iconSvg: '';
	Boolean is open: false;
	Boolean is closing: false;
	Boolean is hovered: false;
	Boolean is focused: false;
	TimeSelector is selector: TimeSelector();
	Rect is popupRect: Rect();
	Int is lastViewW: 0;
	Int is lastViewH: 0;
	Function is onChange: local Function(DateTime is _dt){};

	replace Function is init(
		DateTime is value: DateTime:now(),
		Boolean is use24Hour: false,
		Boolean is showSeconds: false,
		String is iconSvg: '',
		Function is onChange: local Function(DateTime is _dt){},
		String is tooltip: ''
	){
		:value: value;
		:use24Hour: use24Hour;
		:showSeconds: showSeconds;
		:iconSvg: iconSvg;
		:open: false;
		:hovered: false;
		:focused: false;
		:onChange: onChange;
		:tooltip: tooltip;
		:selector: TimeSelector(
			value: value,
			use24Hour: use24Hour,
			showSeconds: showSeconds,
			onChange: local Function(DateTime is next){
				:value: next;
				local Function is cb: :onChange;
				cb(next);
				invalidate();
			}
		);
	}

	replace Function of Boolean is canFocus(){
		return true;
	}

	replace Function of Boolean is isFocused(){
		return focused;
	}

	replace Function is setFocused(Boolean is next){
		if({ focused != next }, {
			:focused: next;
			if({ !next && open }, { :open: false; });
			invalidate();
		});
	}

	replace Function of Boolean is onKey(Int is key, Int is mods){
		if({ focused && (key == 10 || key == 13 || key == 32) }, {
			:open: !open;
			if({ open }, {
				selector:setValue(next: value);
				:layoutPopup(viewW: lastViewW, viewH: lastViewH);
			});
			invalidate();
			return true;
		});
		if({ open && key == 27 }, {
			:open: false;
			invalidate();
			return true;
		});
		return false;
	}

	Function is setValue(DateTime is next){
		:value: next;
		selector:setValue(next: next);
		invalidate();
	}

	local Function of String is formattedText(){
		if({ use24Hour }, {
			return if({ showSeconds }, { value:formatTime() }, { value:formatTimeShort() });
		});
		return value:formatTime12(includeSeconds: showSeconds);
	}



	local Function of Boolean is hitSelf(Int is x, Int is y){
		return bounds():contains(px: x, py: y);
	}

	local Function is layoutPopup(Int is viewW, Int is viewH){
		if({ viewW > 0 }, { lastViewW: viewW; });
		if({ viewH > 0 }, { lastViewH: viewH; });
		local Int is maxW: if({ lastViewW > 0 }, { lastViewW }, { Constraints:UNBOUNDED });
		local Int is maxH: if({ lastViewH > 0 }, { lastViewH }, { Constraints:UNBOUNDED });
		local Size is ps: selector:measure(c: Constraints(minW: 0, maxW: maxW, minH: 0, maxH: maxH));
		local Rect is pr: DropdownPopup:shared:placeRect(
			anchor: bounds(),
			popupW: ps:width,
			popupH: ps:height,
			viewW: lastViewW,
			viewH: lastViewH,
			gapPx: 2
		);
		:popupRect: pr;
		selector:arrange(bounds: pr);
	}

	replace Function is applyTheme(Theme is theme){
		:activeTheme: theme;
		selector:applyTheme(theme: theme);
	}

	replace Function is setScale(Scale is scale){
		:activeScale: scale;
		selector:setScale(scale: scale);
	}

	replace Function is bindDirty(Function is cb){
		:dirtyListeners: Array([cb]);
		selector:bindDirty(cb: cb);
	}

	replace Function of Size is measure(Constraints is c){
		local Int is fpx: activeScale:px(pt: activeTheme:baseTextPt);
		local Int is pad: activeScale:px(pt: activeTheme:paddingPt);
		local Int is h: activeScale:px(pt: activeTheme:buttonHeightPt);
		local String is sample: if({ use24Hour }, { if({ showSeconds }, { '23:59:59  ▾' }, { '23:59  ▾' }) }, { if({ showSeconds }, { '12:59:59 PM  ▾' }, { '12:59 PM  ▾' }) });
		local Int is dw: DrawContext:measureWidth(text: sample, pixelHeight: fpx);
		local Int is w: dw + pad * 3;
		desiredSize: Size(width: c:clampW(w: w), height: c:clampH(h: h));
		return desiredSize;
	}

	replace Function is arrange(Rect is bounds){
		layoutBounds: bounds;
		if({ open }, { :layoutPopup(viewW: lastViewW, viewH: lastViewH); });
	}

	replace Function of Boolean is blocksPointerAt(Int is x, Int is y){
		if({ pointerTransparent }, { return false; });
		if({ :hitSelf(x: x, y: y) }, { return true; });
		if({ open && popupRect:contains(px: x, py: y) }, { return true; });
		return false;
	}

	local Function is openPopup(){
		:closing: false;
		:open: true;
		selector:setValue(next: value);
		:layoutPopup(viewW: lastViewW, viewH: lastViewH);
		local AnimState is st: :ensureAnim();
		st:opacity:animate(startVal: if({ hasAnim }, { st:opacity:current }, { 0.0 }), endVal: 1.0, durationMs: 120);
		st:offsetY:animate(startVal: -4.0, endVal: 0.0, durationMs: 120);
		invalidate();
	}

	local Function is closePopup(){
		if({ !open }, { return; });
		:open: false;
		:closing: true;
		local AnimState is st: :ensureAnim();
		st:opacity:animate(startVal: st:opacity:current, endVal: 0.0, durationMs: 100, onComplete: {
			:closing: false;
			invalidate();
		});
		st:offsetY:animate(startVal: st:offsetY:current, endVal: -3.0, durationMs: 100);
		invalidate();
	}

	replace Function of Boolean is tick(Int is nowMs){
		local Boolean is c1: :stepAnim(nowMs: nowMs);
		local Boolean is c2: if({ open }, { selector:tick(nowMs: nowMs) }, { false });
		return c1 || c2;
	}

	replace Function of Boolean is onPointerMove(Int is x, Int is y){
		local Boolean is h: :hitSelf(x: x, y: y);
		local Boolean is changed: false;
		if({ h != hovered }, {
			:hovered: h;
			local AnimState is st: :ensureAnim();
			st:hoverT:animateTo(target: if({ h }, { 1.0 }, { 0.0 }), durationMs: 110);
			invalidate();
			changed: true;
		});
		if({ open && !closing }, {
			if({ selector:onPointerMove(x: x, y: y) }, { changed: true; });
		});
		return changed;
	}

	replace Function is clearHover(){
		if({ hovered }, {
			:hovered: false;
			local AnimState is st: :ensureAnim();
			st:hoverT:animateTo(target: 0.0, durationMs: 120);
			invalidate();
		});
		selector:clearHover();
	}

	replace Function of Boolean is onPointerClickMod(Int is x, Int is y, Int is mods: 0){
		if({ :hitSelf(x: x, y: y) }, {
			if({ open && !closing }, {
				:closePopup();
			}, {
				:openPopup();
			});
			return true;
		});
		if({ open && !closing }, {
			if({ popupRect:contains(px: x, py: y) }, {
				return selector:onPointerClickMod(x: x, y: y, mods: mods);
			});
			:closePopup();
			return true;
		});
		return false;
	}

	replace Function of Boolean is closePopupsOutside(Int is x, Int is y){
		if({ open && !closing && !:blocksPointerAt(x: x, y: y) }, {
			:closePopup();
			return true;
		});
		return false;
	}

	replace Function of Boolean is onOverlayPointerClickMod(Int is x, Int is y, Int is mods: 0){
		if({ open && popupRect:contains(px: x, py: y) }, {
			selector:onPointerClickMod(x: x, y: y, mods: mods);
			return true;
		});
		return false;
	}

	replace Function of Boolean is onOverlayPointerMove(Int is x, Int is y){
		if({ open && popupRect:contains(px: x, py: y) }, {
			selector:onPointerMove(x: x, y: y);
			return true;
		});
		return false;
	}

	replace Function of Boolean is onOverlayPointerDrag(Int is x, Int is y, Int is mods: 0){
		if({ open && popupRect:contains(px: x, py: y) }, { return true; });
		return false;
	}

	replace Function of Boolean is onOverlayPointerUp(Int is x, Int is y){
		if({ open && popupRect:contains(px: x, py: y) }, { return true; });
		return false;
	}

	replace Function of String is tooltipAt(Int is x, Int is y){
		if({ tooltip != '' && :hitSelf(x: x, y: y) }, { return tooltip; });
		return '';
	}

	replace Function of CursorShape is cursorAt(Int is x, Int is y){
		if({ :hitSelf(x: x, y: y) }, { return CursorShape:POINTER; });
		return CursorShape:DEFAULT;
	}

	replace Function is paint(DrawContext is ctx){
		local Rect is b: bounds();
		if({ b:width <= 0 || b:height <= 0 }, { return; });
		local Float is hT: if({ hasAnim }, { anim:hoverT:current }, { if({ hovered }, { 1.0 }, { 0.0 }) });
		DropdownPopup:shared:paintButtonBox(
			ctx: ctx, theme: activeTheme, scale: activeScale, bounds: b,
			selected: open && !closing, hovered: hovered, focused: focused, hoverT: hT
		);
		local Int is fpx: activeScale:px(pt: activeTheme:baseTextPt);
		local Int is th: ctx:measureTextHeight(pixelHeight: fpx);
		local Int is pad: activeScale:px(pt: activeTheme:paddingPt);
		local String is txt: :formattedText();
		ctx:drawText(x: b:x + pad, y: b:y + (b:height - th) / 2, text: txt, color: activeTheme:textPrimary, pixelHeight: fpx);
		if({ iconSvg != '' }, {
			local Int is iconSz: activeScale:px(pt: activeTheme:iconSizePt);
			if({ iconSz < 10 }, { iconSz: 10; });
			SvgRenderer:shared:draw(ctx: ctx, svgSrc: iconSvg, x: b:x + b:width - pad - iconSz, y: b:y + (b:height - iconSz) / 2, widthPx: iconSz, heightPx: iconSz, tintColor: activeTheme:textMuted, useTint: true);
		}, {
			local Int is cw: ctx:measureTextWidth(text: '▾', pixelHeight: fpx);
			ctx:drawText(x: b:x + b:width - pad - cw, y: b:y + (b:height - th) / 2, text: '▾', color: activeTheme:textMuted, pixelHeight: fpx);
		});
	}

	replace Function is paintOverlay(DrawContext is ctx){
		if({ !open && !closing }, { return; });
		local Float is alpha: if({ hasAnim }, { anim:opacity:current }, { 1.0 });
		local Float is offY: if({ hasAnim }, { anim:offsetY:current }, { 0.0 });
		local Boolean is pushedVis: alpha < 0.999 || offY != 0.0;
		if({ pushedVis }, { ctx:pushVisual(opacity: alpha, offsetY: offY); });
		:layoutPopup(viewW: ctx:canvas:width, viewH: ctx:canvas:height);
		local Int is radPx: activeScale:px(pt: activeTheme:panelCornerRadiusPt);
		DropdownPopup:shared:drawLayeredShadow(
			ctx: ctx, theme: activeTheme, scale: activeScale,
			x: popupRect:x, y: popupRect:y, w: popupRect:width, h: popupRect:height, radius: radPx
		);
		selector:paint(ctx: ctx);
		if({ pushedVis }, { ctx:popVisual(); });
	}
}
