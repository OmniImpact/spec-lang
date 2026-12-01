#! Package base:scrap
#! Color swatch button with a floating dropdown containing an optional [ColorSelector] and/or [ColorSwatchHistory].

Class of SewNode is ColorSwatchDropdown{
	replace [String] is namespace: ['base', 'scrap'];

	merge [[String]] is using: [
		['base', 'sew', SewNode],
		['base', 'sew', Column],
		['base', 'fabric', [Color, FillStyle, AnimState]],
		['base', 'scrap', DropdownPopup],
		['base', 'scrap', ColorSelector],
		['base', 'scrap', ColorSwatchHistory]
	];

	Color is color: Color(r: 100, g: 180, b: 255);
	Boolean is open: false;
	Boolean is closing: false;
	Boolean is hovered: false;
	Boolean is focused: false;
	Boolean is showPicker: true;
	Boolean is showHistory: true;
	Boolean is linearPicker: false;
	Boolean is compactPicker: false;
	Boolean is showAlpha: false;
	ColorSelector is picker: ColorSelector();
	ColorSwatchHistory is history: ColorSwatchHistory();
	Column is popupCol: Column();
	Rect is popupRect: Rect();
	Int is lastViewW: 0;
	Int is lastViewH: 0;
	Function is onChange: local Function(Color is _c){};

	replace Function is init(
		Color is color: Color(r: 100, g: 180, b: 255),
		Boolean is showPicker: true,
		Boolean is showHistory: true,
		Boolean is linearPicker: false,
		Boolean is compactPicker: false,
		Boolean is showAlpha: false,
		Array of Color is historyColors: Array(),
		Function is onChange: local Function(Color is _c){},
		String is tooltip: ''
	){
		:color: color;
		:open: false;
		:hovered: false;
		:focused: false;
		:showPicker: showPicker;
		:showHistory: showHistory;
		:linearPicker: linearPicker;
		:compactPicker: compactPicker;
		:showAlpha: showAlpha;
		:onChange: onChange;
		:tooltip: tooltip;

		:picker: ColorSelector(
			color: color,
			currentColor: color,
			hasCurrent: true,
			linear: linearPicker,
			compact: compactPicker,
			showAlpha: showAlpha,
			onChange: local Function(Color is next){
				:color: next;
				local Function is cb: :onChange;
				cb(next);
				invalidate();
			},
			onCommit: local Function(Color is next){
				if({ :showHistory }, { :history:addColor(c: next); });
			}
		);

		local Array of Color is initHist: historyColors;
		if({ showHistory && initHist:length() == 0 }, {
			initHist: Array([
				Color(r: 20, g: 23, b: 33),
				Color(r: 242, g: 245, b: 250),
				Color(r: 66, g: 133, b: 244),
				Color(r: 76, g: 175, b: 80),
				Color(r: 239, g: 83, b: 80),
				Color(r: 255, g: 193, b: 7)
			]);
		});
		:history: ColorSwatchHistory(
			colors: initHist,
			maxColors: 10,
			compact: compactPicker,
			showEmptySlots: true,
			onSelect: local Function(Color is next){
				:setColor(next: next);
				local Function is cb: :onChange;
				cb(next);
				:closePopup();
			}
		);

		:rebuildPopup();
	}

	local Function is rebuildPopup(){
		local Array of SewNode is items: Array();
		if({ showPicker }, { items:add(item: picker); });
		if({ showHistory }, { items:add(item: history); });
		:popupCol: Column(children: items, gapPt: if({ compactPicker }, { 4.0 }, { 8.0 }));
		popupCol:applyTheme(theme: activeTheme);
		popupCol:setScale(scale: activeScale);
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
				picker:setCurrentColor(next: color, hasCurrent: true);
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

	Function is setColor(Color is next){
		:color: next;
		picker:setColor(next: next);
		invalidate();
	}

	replace Function is applyTheme(Theme is theme){
		:activeTheme: theme;
		popupCol:applyTheme(theme: theme);
	}

	replace Function is setScale(Scale is scale){
		:activeScale: scale;
		popupCol:setScale(scale: scale);
	}

	replace Function is bindDirty(Function is cb){
		:dirtyListeners: Array([cb]);
		popupCol:bindDirty(cb: cb);
	}


	replace Function of Size is measure(Constraints is c){
		local Int is sw: activeScale:px(pt: 20.0);
		local Int is fpx: activeScale:px(pt: activeTheme:baseTextPt);
		local String is sampleHex: if({ showAlpha }, { '#RRGGBBAA' }, { '#RRGGBB' });
		local Int is tw: DrawContext:measureWidth(text: sampleHex, pixelHeight: fpx);
		local Int is pad: activeScale:px(pt: activeTheme:paddingPt);
		local Int is w: sw + tw + pad * 3;
		local Int is h: activeScale:px(pt: activeTheme:buttonHeightPt);
		if({ h < 20 }, { h: 20; });
		desiredSize: Size(width: c:clampW(w: w), height: c:clampH(h: h));
		return desiredSize;
	}

	local Function is layoutPopup(Int is viewW, Int is viewH){
		if({ viewW > 0 }, { :lastViewW: viewW; });
		if({ viewH > 0 }, { :lastViewH: viewH; });
		local Rect is b: bounds();
		local Int is pad: activeScale:px(pt: activeTheme:paddingMediumPt);
		if({ pad < 6 }, { pad: 6; });
		local Size is cs: popupCol:measure(c: Constraints(minW: 0, maxW: activeScale:px(pt: 240.0), minH: 0, maxH: 1000));
		local Int is pw: cs:width + pad * 2;
		local Int is ph: cs:height + pad * 2;
		local Rect is placed: DropdownPopup:shared:placeRect(
			anchor: b,
			popupW: pw,
			popupH: ph,
			viewW: lastViewW,
			viewH: lastViewH,
			gapPx: 2
		);
		:popupRect: placed;
		popupCol:arrange(bounds: Rect(x: placed:x + pad, y: placed:y + pad, width: cs:width, height: cs:height));
	}


	replace Function of Boolean is blocksPointerAt(Int is x, Int is y){
		if({ pointerTransparent }, { return false; });
		if({ :containsPoint(x: x, y: y) }, { return true; });
		if({ open && popupRect:contains(px: x, py: y) }, { return true; });
		return false;
	}

	local Function is openPopup(){
		:closing: false;
		:open: true;
		picker:setCurrentColor(next: color, hasCurrent: true);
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
		local Boolean is c2: if({ open }, { popupCol:tick(nowMs: nowMs) }, { false });
		return c1 || c2;
	}

	replace Function of Boolean is onPointerMove(Int is x, Int is y){
		local Boolean is h: :containsPoint(x: x, y: y);
		local Boolean is changed: false;
		if({ h != hovered }, {
			:hovered: h;
			local AnimState is st: :ensureAnim();
			st:hoverT:animateTo(target: if({ h }, { 1.0 }, { 0.0 }), durationMs: 110);
			invalidate();
			changed: true;
		});
		if({ open && !closing }, {
			if({ popupCol:onPointerMove(x: x, y: y) }, { changed: true; });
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
		popupCol:clearHover();
	}

	replace Function of Boolean is onPointerClickMod(Int is x, Int is y, Int is mods: 0){
		if({ :containsPoint(x: x, y: y) }, {
			if({ open && !closing }, {
				:closePopup();
			}, {
				:openPopup();
			});
			return true;
		});
		if({ open && !closing }, {
			if({ popupRect:contains(px: x, py: y) }, {
				return popupCol:onPointerClickMod(x: x, y: y, mods: mods);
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
			popupCol:onPointerClickMod(x: x, y: y, mods: mods);
			return true;
		});
		return false;
	}

	replace Function of Boolean is onOverlayPointerMove(Int is x, Int is y){
		if({ open && popupRect:contains(px: x, py: y) }, {
			popupCol:onPointerMove(x: x, y: y);
			return true;
		});
		return false;
	}

	replace Function of Boolean is onOverlayPointerDrag(Int is x, Int is y, Int is mods: 0){
		if({ open }, {
			local Boolean is handled: popupCol:onPointerDrag(x: x, y: y, mods: mods);
			if({ handled || popupRect:contains(px: x, py: y) }, {
				return true;
			});
		});
		return false;
	}

	replace Function of Boolean is onOverlayPointerUp(Int is x, Int is y){
		if({ open }, {
			local Boolean is handled: popupCol:onPointerUp(x: x, y: y);
			if({ handled || popupRect:contains(px: x, py: y) }, {
				return true;
			});
		});
		return false;
	}

	replace Function of Boolean is onPointerDrag(Int is x, Int is y, Int is mods: 0){
		if({ open }, {
			return popupCol:onPointerDrag(x: x, y: y, mods: mods);
		});
		return false;
	}

	replace Function of Boolean is onPointerUp(Int is x, Int is y){
		if({ open }, {
			return popupCol:onPointerUp(x: x, y: y);
		});
		return false;
	}

	replace Function of String is tooltipAt(Int is x, Int is y){
		if({ open && popupRect:contains(px: x, py: y) }, {
			return popupCol:tooltipAt(x: x, y: y);
		});
		if({ tooltip != '' && :containsPoint(x: x, y: y) }, { return tooltip; });
		return '';
	}

	replace Function of CursorShape is cursorAt(Int is x, Int is y){
		if({ :containsPoint(x: x, y: y) }, { return CursorShape:POINTER; });
		return CursorShape:DEFAULT;
	}

	replace Function is paint(DrawContext is ctx){
		local Rect is b: bounds();
		if({ b:width <= 0 || b:height <= 0 }, { return; });
		local Int is bw: activeTheme:buttonBorderPx(scaleFactor: activeScale:factor);
		local Float is hT: if({ hasAnim }, { anim:hoverT:current }, { if({ hovered }, { 1.0 }, { 0.0 }) });
		DropdownPopup:shared:paintButtonBox(
			ctx: ctx, theme: activeTheme, scale: activeScale, bounds: b,
			selected: open && !closing, hovered: hovered, focused: focused, hoverT: hT
		);
		local Int is pad: activeScale:px(pt: activeTheme:paddingPt);
		local Int is sw: b:height - pad * 2;
		if({ sw < 10 }, { sw: 10; });
		local Int is sx: b:x + pad;
		local Int is sy: b:y + (b:height - sw) / 2;
		if({ showAlpha || color:alpha() < 255 }, {
			local Int is cy: 0;
			while({ cy < sw }, {
				local Int is ch: if({ cy + 4 <= sw }, { 4 }, { sw - cy });
				local Int is cx: 0;
				while({ cx < sw }, {
					local Int is cw: if({ cx + 4 <= sw }, { 4 }, { sw - cx });
					local Int is chk: ((cx / 4) + (cy / 4)) & 1;
					local Color is cc: if({ chk == 0 }, { Color(r: 200, g: 200, b: 200) }, { Color(r: 130, g: 130, b: 130) });
					ctx:fillRect(x: sx + cx, y: sy + cy, w: cw, h: ch, color: cc:toArgb());
					cx: cx + 4;
				});
				cy: cy + 4;
			});
		});
		ctx:fillRect(x: sx, y: sy, w: sw, h: sw, color: color:toArgb());
		if({ bw > 0 }, {
			ctx:strokeRect(x: sx, y: sy, w: sw, h: sw, color: activeTheme:buttonBorder, thickness: bw);
		});
		local Int is fpx: activeScale:px(pt: activeTheme:baseTextPt);
		local Int is th: ctx:measureTextHeight(pixelHeight: fpx);
		local String is hexTxt: if({ showAlpha }, { color:toHexAlpha() }, { color:toHex() });
		ctx:drawText(x: b:x + pad * 2 + sw, y: b:y + (b:height - th) / 2, text: hexTxt, color: activeTheme:textPrimary, pixelHeight: fpx);
	}

	replace Function is paintOverlay(DrawContext is ctx){
		if({ !open && !closing }, { return; });
		local Float is alpha: if({ hasAnim }, { anim:opacity:current }, { 1.0 });
		local Float is offY: if({ hasAnim }, { anim:offsetY:current }, { 0.0 });
		local Boolean is pushedVis: alpha < 0.999 || offY != 0.0;
		if({ pushedVis }, { ctx:pushVisual(opacity: alpha, offsetY: offY); });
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
		popupCol:paint(ctx: ctx);
		if({ pushedVis }, { ctx:popVisual(); });
	}
}
