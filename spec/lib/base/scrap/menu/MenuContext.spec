#! Package base:scrap
#! Floating right-click context menu overlay backed by `MenuItemConfig` items.

Class of SewNode is MenuContext{
	replace [String] is namespace: ['base', 'scrap', 'menu'];

	merge [[String]] is using: [
		['base', 'sew', SewNode],
		['base', 'fabric', AnimState],
		['base', 'fabric', 'svg', SvgRenderer],
		['base', 'scrap', Checkbox],
		['base', 'scrap', RadioButton],
		['base', 'scrap', DropdownPopup],
		['base', 'scrap', 'menu', MenuItemConfig],
		['base', 'scrap', 'menu', MenuItemKind]
	];

	Boolean is isOpen: false;
	Boolean is closing: false;
	Int is posX: 0;
	Int is posY: 0;
	Int is hoverIdx: -1;
	Int is scrollY: 0;
	Array of MenuItemConfig is items: Array();
	String is radioOffIconSvg: '';
	String is radioOnIconSvg: '';
	String is checkboxOffIconSvg: '';
	String is checkboxOnIconSvg: '';

	replace Function is init(
		String is radioOffIconSvg: '',
		String is radioOnIconSvg: '',
		String is checkboxOffIconSvg: '',
		String is checkboxOnIconSvg: ''
	){
		isOpen: false;
		posX: 0;
		posY: 0;
		hoverIdx: -1;
		items: Array();
		:radioOffIconSvg: radioOffIconSvg;
		:radioOnIconSvg: radioOnIconSvg;
		:checkboxOffIconSvg: checkboxOffIconSvg;
		:checkboxOnIconSvg: checkboxOnIconSvg;
	}

	## Opens the context menu at ([x], [y]) with [items] and invalidates.
	Function is open(Int is x, Int is y, Array of MenuItemConfig is items){
		:posX: x;
		:posY: y;
		:items: items;
		:hoverIdx: -1;
		:scrollY: 0;
		:closing: false;
		:isOpen: items:length() > 0;
		if({ isOpen }, {
			local AnimState is st: :ensureAnim();
			st:opacity:animate(startVal: 0.0, endVal: 1.0, durationMs: 120);
			st:offsetY:animate(startVal: -4.0, endVal: 0.0, durationMs: 120);
		});
		invalidate();
	}

	## Closes the context menu and invalidates.
	Function is close(){
		if({ !isOpen || closing }, { return; });
		:closing: true;
		:hoverIdx: -1;
		local AnimState is st: :ensureAnim();
		st:opacity:animate(startVal: st:opacity:current, endVal: 0.0, durationMs: 110, onComplete: {
			:isOpen: false;
			:closing: false;
			invalidate();
		});
		st:offsetY:animate(startVal: st:offsetY:current, endVal: -3.0, durationMs: 110);
		invalidate();
	}

	local Function of Int is fontPx(){
		local Int is px: activeScale:px(pt: activeTheme:baseTextPt);
		return if({ px < 10 }, { 10 }, { px });
	}

	local Function of Int is itemHeightPx(){
		local Int is h: activeScale:px(pt: activeTheme:menuItemHeightPt);
		return if({ h < 16 }, { 16 }, { h });
	}

	local Function of Boolean is hasIndicators(){
		local Int is i: 0;
		while({ i < items:length() }, {
			local MenuItemConfig is it: items:get(index: i);
			if({ it:iconSvg != '' || it:checked || it:kind == MenuItemKind:RADIO || it:kind == MenuItemKind:TOGGLE }, { return true; });
			i: i + 1;
		});
		return false;
	}

	local Function of Int is menuWidthPx(){
		local Int is fpx: :fontPx();
		local Int is padX: activeScale:px(pt: activeTheme:paddingMediumPt);
		local Int is indW: if({ :hasIndicators() }, { activeScale:px(pt: activeTheme:iconSizePt + activeTheme:paddingPt) }, { 0 });
		local Int is minW: activeScale:px(pt: activeTheme:buttonMinWidthPt * 2.0);
		local Int is maxW: minW;
		local Int is i: 0;
		while({ i < items:length() }, {
			local Int is tw: DrawContext:measureWidth(text: items:get(index: i):label, pixelHeight: fpx) + padX * 2 + indW;
			if({ tw > maxW }, { maxW: tw; });
			i: i + 1;
		});
		return maxW;
	}

	local Function of Int is clampedX(Int is viewW, Int is mw){
		local Int is x: posX;
		if({ x + mw > viewW }, { x: viewW - mw - 2; });
		if({ x < 2 }, { x: 2; });
		return x;
	}

	local Function of Int is clampedY(Int is viewH, Int is mh){
		local Int is y: posY;
		if({ y + mh > viewH }, { y: viewH - mh - 2; });
		if({ y < 2 }, { y: 2; });
		return y;
	}

	replace Function of Boolean is blocksPointerAt(Int is x, Int is y){
		return isOpen && !pointerTransparent;
	}

	replace Function is clearHover(){
		if({ hoverIdx >= 0 }, {
			hoverIdx: -1;
			invalidate();
		});
	}

	local Function of Int is effMenuH(Int is viewH, Int is totalH){
		if({ viewH > 8 && totalH > viewH - 4 }, { return viewH - 4; });
		return totalH;
	}

	local Function of Int is clampedScrollY(Int is totalH, Int is effH){
		local Int is maxScroll: totalH - effH;
		if({ maxScroll <= 0 }, { return 0; });
		local Int is sy: scrollY;
		if({ sy < 0 }, { sy: 0; });
		if({ sy > maxScroll }, { sy: maxScroll; });
		return sy;
	}

	Function of Boolean is handlePointerMove(Int is x, Int is y, Int is viewW, Int is viewH){
		if({ !isOpen }, { return false; });
		local Int is mw: :menuWidthPx();
		local Int is ih: :itemHeightPx();
		local Int is totalH: items:length() * ih;
		local Int is mh: :effMenuH(viewH: viewH, totalH: totalH);
		local Int is sy: :clampedScrollY(totalH: totalH, effH: mh);
		local Int is mx: :clampedX(viewW: viewW, mw: mw);
		local Int is my: :clampedY(viewH: viewH, mh: mh);
		local Int is nextHover: -1;
		if({ x >= mx && x < mx + mw && y >= my && y < my + mh && ih > 0 }, {
			nextHover: (y - my + sy) / ih;
		});
		if({ nextHover != hoverIdx }, {
			hoverIdx: nextHover;
			invalidate();
			return true;
		});
		return false;
	}

	local Function of Int is effViewW(){
		local Rect is b: bounds();
		local Int is w: b:x + b:width;
		return if({ w > 0 }, { w }, { 100000 });
	}

	local Function of Int is effViewH(){
		local Rect is b: bounds();
		local Int is h: b:y + b:height;
		return if({ h > 0 }, { h }, { 100000 });
	}

	replace Function of Boolean is onPointerMove(Int is x, Int is y){
		if({ !isOpen || closing }, { return false; });
		:handlePointerMove(x: x, y: y, viewW: :effViewW(), viewH: :effViewH());
		return true;
	}

	replace Function of Boolean is onPointerUp(Int is x, Int is y){
		return isOpen && !closing;
	}

	replace Function of Boolean is onPointerClickMod(Int is x, Int is y, Int is mods: 0){
		if({ !isOpen || closing }, { return false; });
		return :handlePointerClick(x: x, y: y, viewW: :effViewW(), viewH: :effViewH());
	}

	Function of Boolean is handleScroll(Int is deltaY, Int is viewH){
		if({ !isOpen }, { return false; });
		local Int is ih: :itemHeightPx();
		local Int is totalH: items:length() * ih;
		local Int is mh: :effMenuH(viewH: viewH, totalH: totalH);
		local Int is maxScroll: totalH - mh;
		if({ maxScroll <= 0 }, { return true; });
		local Int is nextSy: scrollY + deltaY * 24;
		if({ nextSy < 0 }, { nextSy: 0; });
		if({ nextSy > maxScroll }, { nextSy: maxScroll; });
		if({ nextSy != scrollY }, {
			:scrollY: nextSy;
			invalidate();
		});
		return true;
	}

	replace Function of Boolean is onScroll(Int is deltaY){
		return :handleScroll(deltaY: deltaY, viewH: :effViewH());
	}

	replace Function of Boolean is onScrollX(Int is deltaX){
		return isOpen;
	}

	replace Function of CursorShape is cursorAt(Int is x, Int is y){
		if({ !isOpen || items:length() == 0 }, { return CursorShape:DEFAULT; });
		local Int is mw: :menuWidthPx();
		local Int is ih: :itemHeightPx();
		local Int is mh: items:length() * ih;
		local Int is mx: :clampedX(viewW: :effViewW(), mw: mw);
		local Int is my: :clampedY(viewH: :effViewH(), mh: mh);
		if({ x >= mx && x < mx + mw && y >= my && y < my + mh && ih > 0 }, {
			local Int is idx: (y - my) / ih;
			if({ idx >= 0 && idx < items:length() && items:get(index: idx):enabled }, {
				return CursorShape:POINTER;
			});
		});
		return CursorShape:DEFAULT;
	}

	Function of Boolean is handlePointerClick(Int is x, Int is y, Int is viewW, Int is viewH){
		if({ !isOpen }, { return false; });
		local Int is mw: :menuWidthPx();
		local Int is ih: :itemHeightPx();
		local Int is totalH: items:length() * ih;
		local Int is mh: :effMenuH(viewH: viewH, totalH: totalH);
		local Int is sy: :clampedScrollY(totalH: totalH, effH: mh);
		local Int is mx: :clampedX(viewW: viewW, mw: mw);
		local Int is my: :clampedY(viewH: viewH, mh: mh);
		if({ x >= mx && x < mx + mw && y >= my && y < my + mh && ih > 0 }, {
			local Int is idx: (y - my + sy) / ih;
			if({ idx >= 0 && idx < items:length() }, {
				local MenuItemConfig is item: items:get(index: idx);
				if({ !item:enabled }, { return true; });
				:close();
				local Function is cb: item:onClick;
				cb();
				return true;
			});
		});
		:close();
		return true;
	}

	replace Function is paint(DrawContext is ctx){
		if({ !isOpen || items:length() == 0 }, { return; });
		local Float is alpha: if({ hasAnim }, { anim:opacity:current }, { 1.0 });
		local Float is offY: if({ hasAnim }, { anim:offsetY:current }, { 0.0 });
		local Boolean is pushedVis: alpha < 0.999 || offY != 0.0;
		if({ pushedVis }, { ctx:pushVisual(opacity: alpha, offsetY: offY); });
		local Int is viewW: ctx:canvas:width;
		local Int is viewH: ctx:canvas:height;
		local Int is mw: :menuWidthPx();
		local Int is ih: :itemHeightPx();
		local Int is totalH: items:length() * ih;
		local Int is mh: :effMenuH(viewH: viewH, totalH: totalH);
		local Int is sy: :clampedScrollY(totalH: totalH, effH: mh);
		local Int is mx: :clampedX(viewW: viewW, mw: mw);
		local Int is my: :clampedY(viewH: viewH, mh: mh);

		local Int is linePx: activeTheme:borderPx(scaleFactor: activeScale:factor);
		DropdownPopup:shared:drawLayeredShadow(
			ctx: ctx, theme: activeTheme, scale: activeScale,
			x: mx, y: my, w: mw, h: mh, radius: 0
		);
		ctx:fillRect(x: mx, y: my, w: mw, h: mh, color: activeTheme:menuBg);
		if({ linePx > 0 }, {
			ctx:strokeRect(x: mx, y: my, w: mw, h: mh, color: activeTheme:menuBorder, thickness: linePx);
		});
		ctx:setClip(x: mx + 1, y: my + 1, w: mw - 2, h: mh - 2);

		local Int is fpx: :fontPx();
		local Int is th: ctx:measureTextHeight(pixelHeight: fpx);
		local Int is padX: activeScale:px(pt: activeTheme:paddingMediumPt);
		local Int is iconPadLeft: activeScale:px(pt: 6.0);
		local Int is iconGapAfter: activeScale:px(pt: 5.0);
		local Boolean is hasInd: :hasIndicators();
		local Int is iconSz: activeScale:px(pt: 12.0);
		if({ iconSz < 10 }, { iconSz: 10; });
		local Int is i: 0;
		while({ i < items:length() }, {
			local MenuItemConfig is item: items:get(index: i);
			local Int is iy: my + i * ih - sy;
			if({ iy + ih > my && iy < my + mh }, {
			if({ item:kind == MenuItemKind:SEPARATOR }, {
				local Int is divPx: activeTheme:dividerPx(scaleFactor: activeScale:factor);
				if({ divPx < 1 }, { divPx: 1; });
				local Int is inset: activeScale:px(pt: 6.0);
				ctx:drawDivider(
					x: mx + inset, y: iy + ih / 2, w: mw - inset * 2, h: divPx,
					color: activeTheme:dividerColorArgb(), thickness: divPx, style: activeTheme:dividerStyle
				);
			}, {
				if({ hoverIdx == i && item:enabled }, {
					ctx:fillRect(x: mx + 1, y: iy + 1, w: mw - 2, h: ih - 2, color: activeTheme:hoverBg);
				});
				local Int is ty: iy + (ih - th) / 2;
				local Int is txtColor: if({ item:enabled }, { activeTheme:textPrimary }, { activeTheme:textMuted });
				local Int is textX: if({ hasInd }, { mx + iconPadLeft + iconSz + iconGapAfter }, { mx + padX });
				if({ hasInd }, {
					local Int is icoY: iy + (ih - iconSz) / 2;
					if({ item:iconSvg != '' }, {
						SvgRenderer:shared:draw(ctx: ctx, svgSrc: item:iconSvg, x: mx + iconPadLeft, y: icoY, widthPx: iconSz, heightPx: iconSz, tintColor: txtColor, useTint: true);
					}, {
						if({ item:kind == MenuItemKind:RADIO }, {
							local String is rSvg: if({ item:checked }, { radioOnIconSvg }, { radioOffIconSvg });
							if({ rSvg != '' }, {
								SvgRenderer:shared:draw(ctx: ctx, svgSrc: rSvg, x: mx + iconPadLeft, y: icoY, widthPx: iconSz, heightPx: iconSz, tintColor: txtColor, useTint: true);
							}, {
								RadioButton:paintIndicator(
									ctx: ctx, theme: activeTheme, scale: activeScale,
									x: mx + iconPadLeft, y: icoY, sizePx: iconSz,
									selected: item:checked, enabled: item:enabled, hovered: (hoverIdx == i), focused: false
								);
							});
						}, {
							if({ item:kind == MenuItemKind:TOGGLE }, {
								local String is cSvg: if({ item:checked }, { checkboxOnIconSvg }, { checkboxOffIconSvg });
								if({ cSvg != '' }, {
									SvgRenderer:shared:draw(ctx: ctx, svgSrc: cSvg, x: mx + iconPadLeft, y: icoY, widthPx: iconSz, heightPx: iconSz, tintColor: txtColor, useTint: true);
								}, {
									Checkbox:paintIndicator(
										ctx: ctx, theme: activeTheme, scale: activeScale,
										x: mx + iconPadLeft, y: icoY, sizePx: iconSz,
										checked: item:checked, enabled: item:enabled, hovered: (hoverIdx == i), focused: false
									);
								});
							});
						});
					});
				});
				ctx:drawText(x: textX, y: ty, text: item:label, color: txtColor, pixelHeight: fpx);
			});
			});
			i: i + 1;
		});
		ctx:clearClip();
		if({ pushedVis }, { ctx:popVisual(); });
	}
}
