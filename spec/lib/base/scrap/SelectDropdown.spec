#! Package base:scrap
#! Generic dropdown / combobox selector with optional search filter and keyboard navigation.

Class of SewNode is SelectDropdown{
	replace [String] is namespace: ['base', 'scrap'];

	merge [[String]] is using: [
		['base', 'fabric', [FillStyle, AnimState]],
		['base', 'suit', KeyCode],
		['base', 'sew', SewNode],
		['base', 'scrap', DropdownPopup]
	];

	Array of String is options: Array();
	Int is selectedIndex: -1;
	String is placeholder: 'Select...';
	Boolean is searchable: false;
	Float is minWidthPt: 140.0;
	Float is heightPt: 0.0;
	Float is maxPopupHeightPt: 200.0;
	Function is onSelect: local Function(Int is _idx, String is _val){};

	Boolean is open: false;
	Boolean is closing: false;
	Boolean is hovered: false;
	Boolean is focused: false;
	Int is highlightPos: 0;
	Int is hoverPos: -1;
	Int is scrollY: 0;
	String is filterText: '';
	Array of Int is filteredIndices: Array();
	Rect is popupRect: Rect();

	replace Function is init(
		Array of String is options: Array(),
		Int is selectedIndex: -1,
		String is placeholder: 'Select...',
		Boolean is searchable: false,
		Float is minWidthPt: 140.0,
		Float is heightPt: 0.0,
		Float is maxPopupHeightPt: 200.0,
		String is tooltip: '',
		Function is onSelect: local Function(Int is _idx, String is _val){}
	){
		:options: options;
		:selectedIndex: selectedIndex;
		:placeholder: placeholder;
		:searchable: searchable;
		:minWidthPt: minWidthPt;
		:heightPt: heightPt;
		:maxPopupHeightPt: maxPopupHeightPt;
		:tooltip: tooltip;
		:onSelect: onSelect;
		:rebuildFilter();
	}

	Function is setOptions(Array of String is next){
		:options: next;
		if({ selectedIndex >= options:length() }, {
			:selectedIndex: -1;
		});
		:rebuildFilter();
		:invalidate();
	}

	Function is setSelectedIndex(Int is index){
		if({ index < -1 || index >= options:length() }, { return; });
		:selectedIndex: index;
		:invalidate();
	}

	local Function is rebuildFilter(){
		local Array of Int is out: Array();
		local String is needle: filterText:toLower();
		local Int is i: 0;
		while({ i < options:length() }, {
			if({ needle == '' }, {
				out:add(item: i);
			}, {
				local String is opt: options:get(index: i):toLower();
				if({ opt:sContains(needle: needle) }, {
					out:add(item: i);
				});
			});
			i: i + 1;
		});
		:filteredIndices: out;
		if({ highlightPos >= filteredIndices:length() }, {
			:highlightPos: if({ filteredIndices:length() > 0 }, { filteredIndices:length() - 1 }, { 0 });
		});
		if({ highlightPos < 0 }, { :highlightPos: 0; });
	}

	local Function of Int is fontPx(){
		local Int is px: activeScale:px(pt: activeTheme:baseTextPt);
		return if({ px < 10 }, { 10 }, { px });
	}

	local Function of Int is rowHeightPx(){
		local Int is fpx: :fontPx();
		local Int is pad: activeScale:px(pt: activeTheme:paddingPt);
		local Int is h: fpx + pad;
		local Int is minH: activeScale:px(pt: activeTheme:buttonHeightPt * 0.85);
		return if({ h > minH }, { h }, { minH });
	}

	local Function of Int is searchBarHeightPx(){
		if({ !searchable }, { return 0; });
		return :rowHeightPx();
	}

	local Function is openPopup(){
		:closing: false;
		:open: true;
		:filterText: '';
		:rebuildFilter();
		:highlightPos: 0;
		local Int is i: 0;
		while({ i < filteredIndices:length() }, {
			if({ filteredIndices:get(index: i) == selectedIndex }, {
				:highlightPos: i;
				i: filteredIndices:length();
			});
			i: i + 1;
		});
		:scrollY: 0;
		:hoverPos: -1;
		local AnimState is st: :ensureAnim();
		st:opacity:animate(startVal: if({ hasAnim }, { st:opacity:current }, { 0.0 }), endVal: 1.0, durationMs: 120);
		st:offsetY:animate(startVal: -4.0, endVal: 0.0, durationMs: 120);
		:invalidate();
	}

	local Function is closePopup(){
		if({ !open }, { return; });
		:open: false;
		:closing: true;
		:hoverPos: -1;
		local AnimState is st: :ensureAnim();
		st:opacity:animate(startVal: st:opacity:current, endVal: 0.0, durationMs: 100, onComplete: {
			:closing: false;
			:invalidate();
		});
		st:offsetY:animate(startVal: st:offsetY:current, endVal: -3.0, durationMs: 100);
		:invalidate();
	}

	local Function is chooseFilteredPos(Int is pos){
		if({ pos < 0 || pos >= filteredIndices:length() }, { return; });
		local Int is realIdx: filteredIndices:get(index: pos);
		:selectedIndex: realIdx;
		:closePopup();
		local Function is cb: :onSelect;
		cb(realIdx, options:get(index: realIdx));
	}

	local Function is layoutPopup(Int is viewW, Int is viewH){
		local Rect is b: bounds();
		local Int is bw: activeTheme:panelBorderPx(scaleFactor: activeScale:factor);
		local Int is rh: :rowHeightPx();
		local Int is searchH: :searchBarHeightPx();
		local Int is n: filteredIndices:length();
		local Int is listH: if({ n > 0 }, { n * rh }, { rh });
		local Int is maxH: activeScale:px(pt: maxPopupHeightPt);
		local Int is rawPopH: searchH + listH + bw * 2;
		local Int is popH: if({ rawPopH > maxH }, { maxH }, { rawPopH });
		local Int is popW: b:width;
		local Int is minPopW: activeScale:px(pt: minWidthPt);
		if({ popW < minPopW }, { popW: minPopW; });
		:popupRect: DropdownPopup:shared:placeRect(
			anchor: b, popupW: popW, popupH: popH,
			viewW: viewW, viewH: viewH, gapPx: 2
		);
	}


	local Function of Int is posAtPopupY(Int is y){
		local Int is bw: activeTheme:panelBorderPx(scaleFactor: activeScale:factor);
		local Int is searchH: :searchBarHeightPx();
		local Int is rh: :rowHeightPx();
		local Int is listTop: popupRect:y + bw + searchH;
		if({ y < listTop || rh <= 0 }, { return -1; });
		local Int is relY: y - listTop + scrollY;
		local Int is pos: relY / rh;
		if({ pos < 0 || pos >= filteredIndices:length() }, { return -1; });
		return pos;
	}

	replace Function of Size is measure(Constraints is c){
		local Int is minW: activeScale:px(pt: minWidthPt);
		local Int is h: if({ heightPt > 0.0 }, {
			activeScale:px(pt: heightPt)
		}, {
			activeScale:px(pt: activeTheme:buttonHeightPt)
		});
		desiredSize: Size(width: c:clampW(w: minW), height: c:clampH(h: h));
		return desiredSize;
	}

	replace Function is paint(DrawContext is ctx){
		local Rect is b: bounds();
		if({ b:width <= 0 || b:height <= 0 }, { return; });
		local Float is hT: if({ hasAnim }, { anim:hoverT:current }, { if({ hovered }, { 1.0 }, { 0.0 }) });
		DropdownPopup:shared:paintButtonBox(
			ctx: ctx, theme: activeTheme, scale: activeScale, bounds: b,
			selected: open, hovered: hovered, focused: focused, hoverT: hT
		);
		local Int is fpx: :fontPx();
		local Int is th: ctx:measureTextHeight(pixelHeight: fpx);
		local Int is pad: activeScale:px(pt: activeTheme:paddingPt);
		local String is disp: if({ selectedIndex >= 0 && selectedIndex < options:length() }, {
			options:get(index: selectedIndex)
		}, {
			placeholder
		});
		local Int is textCol: if({ selectedIndex >= 0 && selectedIndex < options:length() }, {
			activeTheme:textPrimary
		}, {
			activeTheme:textMuted
		});
		local Int is arrowW: ctx:measureTextWidth(text: '▾', pixelHeight: fpx);
		local Int is textW: b:width - pad * 2 - arrowW - 4;
		if({ textW > 0 }, {
			ctx:setClip(x: b:x + pad, y: b:y, w: textW, h: b:height);
			ctx:drawText(x: b:x + pad, y: b:y + (b:height - th) / 2, text: disp, color: textCol, pixelHeight: fpx);
			ctx:clearClip();
		});
		ctx:drawText(
			x: b:x + b:width - pad - arrowW,
			y: b:y + (b:height - th) / 2,
			text: if({ open }, { '▴' }, { '▾' }),
			color: activeTheme:textMuted,
			pixelHeight: fpx
		);
	}

	replace Function is paintOverlay(DrawContext is ctx){
		if({ !open && !closing }, { return; });
		local Float is alpha: if({ hasAnim }, { anim:opacity:current }, { 1.0 });
		local Float is offY: if({ hasAnim }, { anim:offsetY:current }, { 0.0 });
		local Boolean is pushedVis: alpha < 0.999 || offY != 0.0;
		if({ pushedVis }, { ctx:pushVisual(opacity: alpha, offsetY: offY); });
		:layoutPopup(viewW: ctx:canvas:width, viewH: ctx:canvas:height);
		local Rect is pr: popupRect;
		if({ pr:width <= 0 || pr:height <= 0 }, { return; });
		local Int is bw: activeTheme:panelBorderPx(scaleFactor: activeScale:factor);
		local Float is bwF: activeTheme:panelBorderPxF(scaleFactor: activeScale:factor);
		local Int is rad: activeScale:px(pt: activeTheme:panelCornerRadiusPt);
		local Int is divPx: activeTheme:dividerPx(scaleFactor: activeScale:factor);
		local Float is divPxF: activeTheme:dividerPxF(scaleFactor: activeScale:factor);
		DropdownPopup:shared:drawLayeredShadow(
			ctx: ctx, theme: activeTheme, scale: activeScale,
			x: pr:x, y: pr:y, w: pr:width, h: pr:height, radius: rad
		);
		ctx:drawStyledBox(
			x: pr:x, y: pr:y, w: pr:width, h: pr:height,
			bgColor: activeTheme:surfaceBg, borderColor: activeTheme:panelBorderColorArgb(),
			thickness: bw, radius: rad, style: activeTheme:panelBorderStyle, thicknessF: bwF
		);

		local Int is innerX: pr:x + bw;
		local Int is innerY: pr:y + bw;
		local Int is innerW: pr:width - bw * 2;
		local Int is innerH: pr:height - bw * 2;
		if({ innerW <= 0 || innerH <= 0 }, { return; });

		local Int is fpx: :fontPx();
		local Int is th: ctx:measureTextHeight(pixelHeight: fpx);
		local Int is pad: activeScale:px(pt: activeTheme:paddingPt);
		local Int is rh: :rowHeightPx();
		local Int is searchH: :searchBarHeightPx();

		ctx:setClip(x: innerX, y: innerY, w: innerW, h: innerH);
		if({ searchable }, {
			ctx:fillRect(x: innerX, y: innerY, w: innerW, h: searchH, color: activeTheme:hoverBg);
			local String is sTxt: if({ filterText != '' }, { filterText }, { 'Filter...' });
			local Int is sCol: if({ filterText != '' }, { activeTheme:textPrimary }, { activeTheme:textMuted });
			ctx:drawText(x: innerX + pad, y: innerY + (searchH - th) / 2, text: sTxt, color: sCol, pixelHeight: fpx);
			if({ divPx > 0 }, {
				ctx:drawDivider(
					x: innerX, y: innerY + searchH - divPx, w: innerW, h: divPx,
					color: activeTheme:dividerColorArgb(), thickness: divPx, style: activeTheme:dividerStyle, thicknessF: divPxF
				);
			});
		});

		local Int is listY: innerY + searchH;
		local Int is listH: innerH - searchH;
		if({ listH > 0 }, {
			ctx:setClip(x: innerX, y: listY, w: innerW, h: listH);
			local Int is n: filteredIndices:length();
			if({ n == 0 }, {
				ctx:drawText(
					x: innerX + pad,
					y: listY + (rh - th) / 2,
					text: 'No matches',
					color: activeTheme:textMuted,
					pixelHeight: fpx
				);
			}, {
				local Int is contentH: n * rh;
				local Int is ms: contentH - listH;
				if({ ms < 0 }, { ms: 0; });
				if({ scrollY > ms }, { :scrollY: ms; });
				local Int is i: 0;
				while({ i < n }, {
					local Int is ry: listY + i * rh - scrollY;
					if({ ry + rh > listY && ry < listY + listH }, {
						local Int is realIdx: filteredIndices:get(index: i);
						local Boolean is isSel: realIdx == selectedIndex;
						local Boolean is isHov: i == hoverPos || i == highlightPos;
						if({ isSel || isHov }, {
							local FillStyle is rowFill: activeTheme:resolveButtonFill(
								enabled: true, selected: isSel, hovered: isHov, focused: false
							);
							ctx:drawStyledBoxFill(
								x: innerX, y: ry, w: innerW, h: rh,
								fill: rowFill, borderColor: 0, thickness: 0, radius: 0,
								style: activeTheme:buttonBorderStyle
							);
						});
						ctx:drawText(
							x: innerX + pad,
							y: ry + (rh - th) / 2,
							text: options:get(index: realIdx),
							color: if({ isSel }, { activeTheme:textPrimary }, { activeTheme:textMuted }),
							pixelHeight: fpx,
							bold: isSel,
							italic: false,
							mono: false
						);
					});
					i: i + 1;
				});
			});
			ctx:clearClip();
		});
		ctx:clearClip();
		if({ pushedVis }, { ctx:popVisual(); });
	}

	replace Function of Boolean is onPointerMove(Int is x, Int is y){
		local Boolean is inside: :containsPoint(x: x, y: y);
		if({ inside != hovered }, {
			:hovered: inside;
			local AnimState is st: :ensureAnim();
			st:hoverT:animateTo(target: if({ inside }, { 1.0 }, { 0.0 }), durationMs: 110);
			:invalidate();
		});
		return inside;
	}

	replace Function is clearHover(){
		if({ hovered }, {
			:hovered: false;
			local AnimState is st: :ensureAnim();
			st:hoverT:animateTo(target: 0.0, durationMs: 120);
			:invalidate();
		});
	}

	replace Function of Boolean is onPointerClickMod(Int is x, Int is y, Int is mods: 0){
		if({ :containsPoint(x: x, y: y) }, {
			if({ open }, {
				:closePopup();
			}, {
				:openPopup();
			});
			return true;
		});
		if({ open }, {
			:closePopup();
		});
		return false;
	}

	replace Function of Boolean is closePopupsOutside(Int is x, Int is y){
		if({ !open }, { return false; });
		if({ popupRect:contains(px: x, py: y) || :containsPoint(x: x, y: y) }, { return false; });
		:closePopup();
		return true;
	}

	replace Function of Boolean is onOverlayPointerClickMod(Int is x, Int is y, Int is mods: 0){
		if({ !open }, { return false; });
		if({ popupRect:contains(px: x, py: y) }, {
			local Int is pos: :posAtPopupY(y: y);
			if({ pos >= 0 }, {
				:chooseFilteredPos(pos: pos);
			});
			return true;
		});
		:closePopup();
		if({ :containsPoint(x: x, y: y) }, {
			return true;
		});
		return false;
	}

	replace Function of Boolean is onOverlayPointerMove(Int is x, Int is y){
		if({ open && popupRect:contains(px: x, py: y) }, {
			local Int is pos: :posAtPopupY(y: y);
			if({ pos != hoverPos }, {
				:hoverPos: pos;
				if({ pos >= 0 }, { :highlightPos: pos; });
				:invalidate();
			});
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

	replace Function of Boolean is onOverlayScroll(Int is deltaY){
		return :onScroll(deltaY: deltaY);
	}

	replace Function of Boolean is onScroll(Int is deltaY){
		if({ open }, {
			local Int is bw: activeTheme:panelBorderPx(scaleFactor: activeScale:factor);
			local Int is searchH: :searchBarHeightPx();
			local Int is rh: :rowHeightPx();
			local Int is listH: popupRect:height - bw * 2 - searchH;
			local Int is maxS: filteredIndices:length() * rh - listH;
			if({ maxS < 0 }, { maxS: 0; });
			local Int is step: activeScale:px(pt: 28.0);
			local Int is next: scrollY - deltaY * step;
			if({ next < 0 }, { next: 0; });
			if({ next > maxS }, { next: maxS; });
			if({ next != scrollY }, {
				:scrollY: next;
				:invalidate();
			});
			return true;
		});
		return false;
	}

	replace Function of Boolean is onKey(Int is key, Int is mods){
		if({ !focused && !open }, { return false; });
		if({ !open }, {
			if({ KeyCode:isEnter(key: key) || key == KeyCode:SPACE || key == KeyCode:DOWN }, {
				:openPopup();
				return true;
			});
			return false;
		});
		if({ key == KeyCode:ESC }, {
			:closePopup();
			return true;
		});
		local Int is n: filteredIndices:length();
		if({ key == KeyCode:UP }, {
			if({ n > 0 && highlightPos > 0 }, {
				:highlightPos: highlightPos - 1;
				:invalidate();
			});
			return true;
		});
		if({ key == KeyCode:DOWN }, {
			if({ n > 0 && highlightPos + 1 < n }, {
				:highlightPos: highlightPos + 1;
				:invalidate();
			});
			return true;
		});
		if({ KeyCode:isEnter(key: key) }, {
			if({ highlightPos >= 0 && highlightPos < n }, {
				:chooseFilteredPos(pos: highlightPos);
			});
			return true;
		});
		if({ searchable && key == KeyCode:BACKSPACE }, {
			local Int is fl: filterText:length();
			if({ fl > 0 }, {
				:filterText: filterText:substring(start: 0, end: fl - 1);
				:rebuildFilter();
				:scrollY: 0;
				:invalidate();
			});
			return true;
		});
		return false;
	}

	replace Function of Boolean is onText(String is ch, Int is mods){
		if({ !open || !searchable }, { return false; });
		if({ ch == '' }, { return false; });
		:filterText: filterText . ch;
		:rebuildFilter();
		:scrollY: 0;
		:invalidate();
		return true;
	}

	replace Function of Boolean is canFocus(){
		return true;
	}

	replace Function of Boolean is isFocused(){
		return focused;
	}

	replace Function is setFocused(Boolean is next){
		:focused: next;
		:invalidate();
	}

	replace Function of CursorShape is cursorAt(Int is x, Int is y){
		if({ :containsPoint(x: x, y: y) }, { return CursorShape:POINTER; });
		if({ open && popupRect:contains(px: x, py: y) }, { return CursorShape:POINTER; });
		return CursorShape:DEFAULT;
	}
}
