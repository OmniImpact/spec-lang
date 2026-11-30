#! Package base:scrap
#! Resolution-independent toolbar widget built over `Bar` with dropdown menus and sub-menus.

Class of SewNode is Toolbar{
	replace [String] is namespace: ['base', 'scrap', 'toolbar'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'sew', SewNode],
		['base', 'sew', DockSide],
		['base', 'sew', Em],
		['base', 'fabric', [ThemePreset, AnimState]],
		['base', 'suit', [SuitCanvas, SuitWindow]],
		['base', 'scrap', Bar],
		['base', 'scrap', Checkbox],
		['base', 'scrap', RadioButton],
		['base', 'scrap', DropdownPopup],
		['base', 'fabric', 'svg', [SvgRenderer, SvgBitmap]],
		['base', 'scrap', 'toolbar', ToolbarConfig],
		['base', 'scrap', 'menu', MenuConfig],
		['base', 'scrap', 'menu', MenuItemConfig],
		['base', 'scrap', 'menu', MenuItemKind]
	];

	held Float is DEFAULT_DROPDOWN_WIDTH_EM: 14.0;

	Bar is bar: Bar(borderSide: DockSide:BOTTOM);
	Theme is theme: Theme:forPreset(preset: ThemePreset:LIGHT);
	Scale is scale: Scale(factor: 1.0);
	ToolbarConfig is config: ToolbarConfig();
	Int is openMenuIdx: -1;
	Int is closingMenuIdx: -1;
	Int is hoverMenuIdx: -1;
	Int is hoverItemIdx: -1;
	Int is openSubMenuIdx: -1;
	Int is hoverSubItemIdx: -1;
	Function is onMenuOpen: local Function(MenuConfig is menu){};
	Boolean is useOsMenuBar: false;
	Boolean is osMenuDirty: false;
	String is osMenuSig: '';
	Array of MenuItemConfig is osMenuItems: Array();
	Array of String is osMenuLastLabels: Array();
	Array of Boolean is osMenuLastChecked: Array();
	Array of Boolean is osMenuLastEnabled: Array();

	replace Function is init(
		Theme is theme: Theme:forPreset(preset: ThemePreset:LIGHT),
		Scale is scale: Scale(factor: 1.0),
		ToolbarConfig is config: ToolbarConfig(),
		Function is onMenuOpen: local Function(MenuConfig is menu){}
	){
		:theme: theme;
		:scale: scale;
		:config: config;
		:onMenuOpen: onMenuOpen;
		:bar: Bar(heightPt: config:heightPt, borderSide: DockSide:BOTTOM, theme: theme, scale: scale);
		openMenuIdx: -1;
		hoverMenuIdx: -1;
		hoverItemIdx: -1;
		openSubMenuIdx: -1;
		hoverSubItemIdx: -1;
	}

	Function is setConfig(ToolbarConfig is config){
		:config: config;
		bar:setHeightPt(heightPt: config:heightPt);
		openMenuIdx: -1;
		hoverMenuIdx: -1;
		hoverItemIdx: -1;
		openSubMenuIdx: -1;
		hoverSubItemIdx: -1;
		osMenuDirty: true;
		invalidate();
	}

	replace Function is applyTheme(Theme is theme){
		:activeTheme: theme;
		:theme: theme;
		bar:applyTheme(theme: theme);
	}

	replace Function is setScale(Scale is scale){
		:scale: scale;
		bar:setScale(scale: scale);
	}

	replace Function is arrange(Rect is bounds){
		layoutBounds: bounds;
		bar:arrange(bounds: bounds);
	}

	local Function of Int is fontPx(){
		local Int is px: scale:px(pt: theme:baseTextPt);
		return if({ px < 10 }, { 10 }, { px });
	}

	local Function of Int is menuButtonWidthPx(MenuConfig is menu){
		local Int is tw: DrawContext:measureWidth(text: menu:label, pixelHeight: :fontPx());
		return tw + scale:px(pt: theme:paddingPt * 2.0);
	}

	local Function of Int is menuButtonX(Int is idx){
		local Rect is b: bounds();
		local Int is x: b:x + scale:px(pt: theme:paddingSmallPt);
		times(count: idx, worker: local Function(Int is i){
			local MenuConfig is m: config:menus:get(index: i);
			if({ m:visible }, {
				x: x + :menuButtonWidthPx(menu: m);
			});
		});
		return x;
	}

	local Function of Int is dropdownWidthPx(){
		return Em(value: Toolbar:DEFAULT_DROPDOWN_WIDTH_EM):toPx(scale: scale, emPx: scale:px(pt: theme:baseTextPt) as Float);
	}

	local Function of Int is dropdownItemHeightPx(){
		return scale:px(pt: theme:menuItemHeightPt);
	}

	local Function of Int is itemRowHeightPx(MenuItemConfig is item){
		if({ item:kind == MenuItemKind:SEPARATOR }, {
			local Int is sh: scale:px(pt: theme:paddingMediumPt);
			return if({ sh < 5 }, { 5 }, { sh });
		});
		return :dropdownItemHeightPx();
	}

	local Function of Int is listHeightPx(Array of MenuItemConfig is list){
		local Int is total: 0;
		local Int is i: 0;
		while({ i < list:length() }, {
			total: total + :itemRowHeightPx(item: list:get(index: i));
			i: i + 1;
		});
		return total;
	}

	local Function of Int is itemOffsetYPx(Array of MenuItemConfig is list, Int is idx){
		local Int is off: 0;
		local Int is i: 0;
		while({ i < idx && i < list:length() }, {
			off: off + :itemRowHeightPx(item: list:get(index: i));
			i: i + 1;
		});
		return off;
	}

	local Function of Int is itemIndexAtY(Array of MenuItemConfig is list, Int is baseY, Int is y){
		if({ y < baseY }, { return -1; });
		local Int is curY: baseY;
		local Int is i: 0;
		while({ i < list:length() }, {
			local Int is h: :itemRowHeightPx(item: list:get(index: i));
			if({ y >= curY && y < curY + h }, { return i; });
			curY: curY + h;
			i: i + 1;
		});
		return -1;
	}

	replace Function of Size is measure(Constraints is c){
		if({ useOsMenuBar }, {
			desiredSize: Size(width: c:clampW(w: 0), height: c:clampH(h: 0));
			return desiredSize;
		});
		local Float is hPt: if({ config:heightPt > 0.0 }, { config:heightPt }, { theme:toolbarHeightPt });
		local Int is h: scale:px(pt: hPt);
		desiredSize: Size(width: c:clampW(w: c:maxW), height: c:clampH(h: h));
		return desiredSize;
	}

	Function is setUseOsMenuBar(Boolean is enabled){
		if({ useOsMenuBar != enabled }, {
			:useOsMenuBar: enabled;
			if({ enabled }, { :closeMenu(); });
			invalidate();
		});
	}

	local Function of Int is menuKindToInt(MenuItemKind is kind){
		return match(on: kind, when: [
			ACTION:    { 0 },
			TOGGLE:    { 1 },
			RADIO:     { 2 },
			SEPARATOR: { 3 }
		]);
	}

	local Function is syncOsMenuItems(SuitWindow is win, Int is parentHandle, Array of MenuItemConfig is items, Int is iconPx){
		local Int is i: 0;
		while({ i < items:length() }, {
			local MenuItemConfig is item: items:get(index: i);
			local Int is kindInt: :menuKindToInt(kind: item:kind);
			if({ item:kind == MenuItemKind:SEPARATOR }, {
				win:menuAddItem(parentMenuHandle: parentHandle, itemUid: 0, label: '', kind: 3);
			}, {
				osMenuItems:add(item: item);
				osMenuLastLabels:add(item: item:label);
				osMenuLastChecked:add(item: item:checked);
				osMenuLastEnabled:add(item: item:enabled);
				local Int is uid: osMenuItems:length();
				local Int is pixAddr: 0;
				local Int is pixW: 0;
				local Int is pixH: 0;
				local SvgBitmap is bmp: SvgBitmap();
				if({ item:iconSvg != '' }, {
					bmp: SvgRenderer:shared:rasterize(svgSrc: item:iconSvg, widthPx: iconPx, heightPx: iconPx);
					if({ bmp:argbAddr != 0 }, {
						pixAddr: bmp:argbAddr;
						pixW: bmp:width;
						pixH: bmp:height;
					});
				});
				local Boolean is hasSub: item:subItems:length() > 0;
				local Int is subHandle: win:menuAddItem(
					parentMenuHandle: parentHandle,
					itemUid: uid,
					label: item:label,
					kind: kindInt,
					checked: item:checked,
					enabled: item:enabled,
					iconPixelsAddr: pixAddr,
					iconW: pixW,
					iconH: pixH,
					hasSubmenu: hasSub
				);
				if({ bmp:argbAddr != 0 }, {
					bmp:destroy();
				});
				if({ hasSub && subHandle > 0 }, {
					:syncOsMenuItems(win: win, parentHandle: subHandle, items: item:subItems, iconPx: iconPx);
				});
			});
			i: i + 1;
		});
	}

	local Function of String is computeItemsSignature(Array of MenuItemConfig is items){
		local String is sig: (items:length() as String) . '[';
		local Int is i: 0;
		while({ i < items:length() }, {
			local MenuItemConfig is it: items:get(index: i);
			sig: sig . (:menuKindToInt(kind: it:kind) as String) . ':' . (if({ it:iconSvg != '' }, { '1' }, { '0' })) . ':' . :computeItemsSignature(items: it:subItems) . ';';
			i: i + 1;
		});
		return sig . ']';
	}

	local Function of String is computeOsMenuSignature(){
		local String is sig: (config:menus:length() as String) . '|';
		local Int is mi: 0;
		while({ mi < config:menus:length() }, {
			local MenuConfig is m: config:menus:get(index: mi);
			sig: sig . m:label . ':' . (if({ m:visible }, { '1' }, { '0' })) . ':' . :computeItemsSignature(items: m:items) . '|';
			mi: mi + 1;
		});
		return sig;
	}

	## Pushes all visible menus, items, submenus, and icons into the OS-level menu bar.
	Function is syncToOsMenuBar(SuitWindow is win, String is appTitle){
		if({ !win:supportsOsMenuBar() }, { return; });
		:osMenuDirty: false;
		:osMenuItems: Array();
		:osMenuLastLabels: Array();
		:osMenuLastChecked: Array();
		:osMenuLastEnabled: Array();
		win:menuBegin(appTitle: appTitle);
		local Int is iconPx: scale:px(pt: 16.0);
		if({ iconPx < 16 }, { iconPx: 16; });
		local Int is mi: 0;
		while({ mi < config:menus:length() }, {
			local MenuConfig is m: config:menus:get(index: mi);
			local Function is ocb: onMenuOpen;
			ocb(m);
			if({ m:visible }, {
				local Int is mh: win:menuAddMenu(title: m:label);
				if({ mh > 0 }, {
					:syncOsMenuItems(win: win, parentHandle: mh, items: m:items, iconPx: iconPx);
				});
			});
			mi: mi + 1;
		});
		:osMenuSig: :computeOsMenuSignature();
		win:menuCommit();
	}

	## Refreshes dynamic item labels, checked states, and enabled flags on the OS-level menu bar,
	## rebuilding the OS menu bar automatically if menu visibility or structure changed.
	Function is syncOsMenuStates(SuitWindow is win, String is appTitle: ''){
		if({ !useOsMenuBar || !win:supportsOsMenuBar() }, { return; });
		local Int is mi: 0;
		while({ mi < config:menus:length() }, {
			local MenuConfig is m: config:menus:get(index: mi);
			local Function is ocb: onMenuOpen;
			ocb(m);
			mi: mi + 1;
		});
		local String is nextSig: :computeOsMenuSignature();
		if({ osMenuDirty || nextSig != osMenuSig }, {
			:syncToOsMenuBar(win: win, appTitle: appTitle);
			return;
		});
		local Int is i: 0;
		while({ i < osMenuItems:length() }, {
			local MenuItemConfig is item: osMenuItems:get(index: i);
			local String is prevL: osMenuLastLabels:get(index: i, default: '');
			local Boolean is prevC: osMenuLastChecked:get(index: i, default: false);
			local Boolean is prevE: osMenuLastEnabled:get(index: i, default: true);
			if({ item:label != prevL || item:checked != prevC || item:enabled != prevE }, {
				osMenuLastLabels:set(index: i, item: item:label);
				osMenuLastChecked:set(index: i, item: item:checked);
				osMenuLastEnabled:set(index: i, item: item:enabled);
				win:menuUpdateItem(itemUid: i + 1, label: item:label, checked: item:checked, enabled: item:enabled);
			});
			i: i + 1;
		});
	}

	## Dispatches an OS menu bar item click by [uid]; returns `true` if handled.
	Function of Boolean is handleOsMenuAction(Int is uid){
		if({ uid <= 0 || uid > osMenuItems:length() }, { return false; });
		local MenuItemConfig is item: osMenuItems:get(index: uid - 1);
		if({ !item:enabled || item:kind == MenuItemKind:SEPARATOR }, { return false; });
		local Function is cb: item:onClick;
		cb();
		return true;
	}

	## Updates hover state; returns `true` if visual state changed.
	replace Function of Boolean is onPointerMove(Int is x, Int is y){
		if({ useOsMenuBar }, { return false; });
		local Int is prevMenu: hoverMenuIdx;
		local Int is prevItem: hoverItemIdx;
		local Int is prevSubOpen: openSubMenuIdx;
		local Int is prevSubHover: hoverSubItemIdx;
		hoverMenuIdx: -1;
		hoverItemIdx: -1;
		hoverSubItemIdx: -1;

		local Rect is b: bounds();
		if({ y >= b:y && y < b:y + b:height }, {
			times(count: config:menus:length(), worker: local Function(Int is i){
				local MenuConfig is m: config:menus:get(index: i);
				if({ m:visible }, {
					local Int is bx: :menuButtonX(idx: i);
					local Int is bw: :menuButtonWidthPx(menu: m);
					if({ x >= bx && x < bx + bw }, {
						hoverMenuIdx: i;
					});
				});
			});
		});

		if({ openMenuIdx >= 0 && hoverMenuIdx >= 0 && hoverMenuIdx != openMenuIdx }, {
			openMenuIdx: hoverMenuIdx;
			openSubMenuIdx: -1;
			hoverItemIdx: -1;
			hoverSubItemIdx: -1;
			local MenuConfig is nextMenu: config:menus:get(index: openMenuIdx);
			local Function is ocb: onMenuOpen;
			ocb(nextMenu);
		});

		if({ openMenuIdx >= 0 && openMenuIdx < config:menus:length() }, {
			local MenuConfig is om: config:menus:get(index: openMenuIdx);
			local Int is dx: :menuButtonX(idx: openMenuIdx);
			local Int is dy: b:y + b:height;
			local Int is dw: :dropdownWidthPx();
			local Int is dh: :listHeightPx(list: om:items);

			if({ openSubMenuIdx >= 0 && openSubMenuIdx < om:items:length() }, {
				local MenuItemConfig is parentItem: om:items:get(index: openSubMenuIdx);
				if({ parentItem:subItems:length() > 0 }, {
					local Int is sdx: dx + dw;
					local Int is sdy: dy + :itemOffsetYPx(list: om:items, idx: openSubMenuIdx);
					local Int is sdh: :listHeightPx(list: parentItem:subItems);
					if({ x >= sdx && x < sdx + dw && y >= sdy && y < sdy + sdh }, {
						hoverSubItemIdx: :itemIndexAtY(list: parentItem:subItems, baseY: sdy, y: y);
						hoverItemIdx: openSubMenuIdx;
					});
				});
			});

			if({ hoverSubItemIdx < 0 && x >= dx && x < dx + dw && y >= dy && y < dy + dh }, {
				local Int is idx: :itemIndexAtY(list: om:items, baseY: dy, y: y);
				hoverItemIdx: idx;
				if({ idx >= 0 && idx < om:items:length() }, {
					local MenuItemConfig is item: om:items:get(index: idx);
					if({ item:kind != MenuItemKind:SEPARATOR && item:enabled && item:subItems:length() > 0 }, {
						openSubMenuIdx: idx;
					}, {
						openSubMenuIdx: -1;
					});
				});
			});
		});

		return prevMenu != hoverMenuIdx || prevItem != hoverItemIdx || prevSubOpen != openSubMenuIdx || prevSubHover != hoverSubItemIdx;
	}

	replace Function of Boolean is blocksPointerAt(Int is x, Int is y){
		if({ pointerTransparent }, { return false; });
		if({ :containsPoint(x: x, y: y) }, { return true; });
		if({ openMenuIdx >= 0 && openMenuIdx < config:menus:length() }, {
			local Rect is b: bounds();
			local MenuConfig is om: config:menus:get(index: openMenuIdx);
			local Int is dx: :menuButtonX(idx: openMenuIdx);
			local Int is dy: b:y + b:height;
			local Int is dw: :dropdownWidthPx();
			local Int is dh: :listHeightPx(list: om:items);
			if({ x >= dx && x < dx + dw && y >= dy && y < dy + dh }, { return true; });
			if({ openSubMenuIdx >= 0 && openSubMenuIdx < om:items:length() }, {
				local MenuItemConfig is parentItem: om:items:get(index: openSubMenuIdx);
				if({ parentItem:subItems:length() > 0 }, {
					local Int is sdx: dx + dw;
					local Int is sdy: dy + :itemOffsetYPx(list: om:items, idx: openSubMenuIdx);
					local Int is sdh: :listHeightPx(list: parentItem:subItems);
					if({ x >= sdx && x < sdx + dw && y >= sdy && y < sdy + sdh }, { return true; });
				});
			});
		});
		return false;
	}

	replace Function is clearHover(){
		if({ hoverMenuIdx >= 0 || hoverItemIdx >= 0 || hoverSubItemIdx >= 0 }, {
			hoverMenuIdx: -1;
			hoverItemIdx: -1;
			hoverSubItemIdx: -1;
			invalidate();
		});
	}

	## Handles a left-click at ([x], [y]); returns `true` if visual state changed.
	local Function is openMenu(Int is idx){
		:openMenuIdx: idx;
		:closingMenuIdx: -1;
		:openSubMenuIdx: -1;
		local AnimState is st: :ensureAnim();
		st:opacity:animate(startVal: if({ hasAnim }, { st:opacity:current }, { 0.0 }), endVal: 1.0, durationMs: 120);
		st:offsetY:animate(startVal: -4.0, endVal: 0.0, durationMs: 120);
		invalidate();
	}

	local Function is closeMenu(){
		if({ openMenuIdx < 0 }, { return; });
		:closingMenuIdx: openMenuIdx;
		:openMenuIdx: -1;
		:openSubMenuIdx: -1;
		local AnimState is st: :ensureAnim();
		st:opacity:animate(startVal: st:opacity:current, endVal: 0.0, durationMs: 100, onComplete: {
			:closingMenuIdx: -1;
			invalidate();
		});
		st:offsetY:animate(startVal: st:offsetY:current, endVal: -3.0, durationMs: 100);
		invalidate();
	}

	replace Function of Boolean is onPointerClickMod(Int is x, Int is y, Int is mods: 0){
		return :onPointerClick(x: x, y: y);
	}

	Function of Boolean is onPointerClick(Int is x, Int is y){
		if({ useOsMenuBar }, { return false; });
		local Rect is b: bounds();
		local Boolean is handled: false;

		if({ y >= b:y && y < b:y + b:height }, {
			times(count: config:menus:length(), worker: local Function(Int is i){
				local MenuConfig is m: config:menus:get(index: i);
				if({ m:visible }, {
					local Int is bx: :menuButtonX(idx: i);
					local Int is bw: :menuButtonWidthPx(menu: m);
					if({ x >= bx && x < bx + bw }, {
						if({ openMenuIdx == i }, {
							:closeMenu();
						}, {
							:openMenu(idx: i);
							local Function is ocb: onMenuOpen;
							ocb(m);
						});
						handled: true;
					});
				});
			});
			if({ handled }, { return true; });
		});

		if({ openMenuIdx >= 0 && openMenuIdx < config:menus:length() }, {
			local MenuConfig is om: config:menus:get(index: openMenuIdx);
			local Int is dx: :menuButtonX(idx: openMenuIdx);
			local Int is dy: b:y + b:height;
			local Int is dw: :dropdownWidthPx();
			local Int is dh: :listHeightPx(list: om:items);

			if({ openSubMenuIdx >= 0 && openSubMenuIdx < om:items:length() }, {
				local MenuItemConfig is parentItem: om:items:get(index: openSubMenuIdx);
				if({ parentItem:subItems:length() > 0 }, {
					local Int is sdx: dx + dw;
					local Int is sdy: dy + :itemOffsetYPx(list: om:items, idx: openSubMenuIdx);
					local Int is sdh: :listHeightPx(list: parentItem:subItems);
					if({ x >= sdx && x < sdx + dw && y >= sdy && y < sdy + sdh }, {
						local Int is subIdx: :itemIndexAtY(list: parentItem:subItems, baseY: sdy, y: y);
						if({ subIdx >= 0 && subIdx < parentItem:subItems:length() }, {
							local MenuItemConfig is subItem: parentItem:subItems:get(index: subIdx);
							if({ subItem:kind == MenuItemKind:SEPARATOR || !subItem:enabled }, { return true; });
							:closeMenu();
							local Function is scb: subItem:onClick;
							scb();
							return true;
						});
					});
				});
			});

			if({ x >= dx && x < dx + dw && y >= dy && y < dy + dh }, {
				local Int is itemIdx: :itemIndexAtY(list: om:items, baseY: dy, y: y);
				if({ itemIdx >= 0 && itemIdx < om:items:length() }, {
					local MenuItemConfig is item: om:items:get(index: itemIdx);
					if({ item:kind == MenuItemKind:SEPARATOR || !item:enabled }, { return true; });
					if({ !item:enabled }, { return true; });
					if({ item:subItems:length() > 0 }, {
						openSubMenuIdx: itemIdx;
						return true;
					});
					:closeMenu();
					local Function is cb: item:onClick;
					cb();
					return true;
				});
			});
			:closeMenu();
			return true;
		});

		return false;
	}

	## Paints the underlying `Bar` overlaid with menu trigger buttons.
	replace Function is paint(DrawContext is ctx){
		if({ useOsMenuBar }, { return; });
		local Rect is b: bounds();
		if({ b:width <= 0 || b:height <= 0 }, { return; });

		bar:paint(ctx: ctx);
		local Int is borderH: theme:dividerPx(scaleFactor: scale:factor);
		local Int is fpx: :fontPx();
		local Int is th: ctx:measureTextHeight(pixelHeight: fpx);
		local Int is textY: b:y + (b:height - th) / 2;
		local Int is padX: scale:px(pt: theme:paddingPt);

		times(count: config:menus:length(), worker: local Function(Int is i){
			local MenuConfig is m: config:menus:get(index: i);
			if({ m:visible }, {
				local Int is bx: :menuButtonX(idx: i);
				local Int is bw: :menuButtonWidthPx(menu: m);
				if({ openMenuIdx == i }, {
					ctx:fillRect(x: bx, y: b:y, w: bw, h: b:height - borderH, color: theme:activeBg);
				}, {
					if({ hoverMenuIdx == i }, {
						ctx:fillRect(x: bx, y: b:y, w: bw, h: b:height - borderH, color: theme:hoverBg);
					});
				});
				ctx:drawText(x: bx + padX, y: textY, text: m:label, color: theme:textPrimary, pixelHeight: fpx);
			});
		});
	}

	local Function of Boolean is listHasIndicators(Array of MenuItemConfig is list){
		local Int is i: 0;
		while({ i < list:length() }, {
			local MenuItemConfig is it: list:get(index: i);
			if({ it:kind == MenuItemKind:RADIO || it:kind == MenuItemKind:TOGGLE || it:checked || it:iconSvg != '' }, {
				return true;
			});
			i: i + 1;
		});
		return false;
	}

	local Function is paintMenuItem(
		DrawContext is ctx,
		MenuItemConfig is item,
		Int is x,
		Int is y,
		Int is w,
		Int is h,
		Int is fpx,
		Int is th,
		Int is padX,
		Boolean is hovered,
		Boolean is reserveInd
	){
		if({ item:kind == MenuItemKind:SEPARATOR }, {
			local Int is lineY: y + h / 2;
			local Int is divPx: theme:dividerPx(scaleFactor: scale:factor);
			local Float is divPxF: theme:dividerPxF(scaleFactor: scale:factor);
			if({ divPx < 1 }, { divPx: 1; });
			local Int is inset: scale:px(pt: 6.0);
			ctx:drawDivider(
				x: x + inset, y: lineY, w: w - inset * 2, h: divPx,
				color: theme:dividerColorArgb(), thickness: divPx, style: theme:dividerStyle, thicknessF: divPxF
			);
			return;
		});
		if({ hovered && item:enabled }, {
			ctx:fillRect(x: x + 1, y: y + 1, w: w - 2, h: h - 2, color: theme:hoverBg);
		});
		local Int is fgCol: if({ item:enabled }, { theme:textPrimary }, { theme:textMuted });
		local Int is iconPadLeft: scale:px(pt: theme:paddingPt);
		local Int is iconGapAfter: scale:px(pt: theme:paddingPt);
		local Int is cy: y + h / 2;
		local Int is iconSz: scale:px(pt: theme:iconSizePt);
		if({ iconSz < 10 }, { iconSz: 10; });
		local Int is iy: cy - iconSz / 2;
		local Int is textX: if({ reserveInd }, { x + iconPadLeft + iconSz + iconGapAfter }, { x + padX });
		if({ item:kind == MenuItemKind:RADIO }, {
			local String is rSvg: if({ item:checked }, { config:radioOnIconSvg }, { config:radioOffIconSvg });
			if({ rSvg != '' }, {
				SvgRenderer:shared:draw(ctx: ctx, svgSrc: rSvg, x: x + iconPadLeft, y: iy, widthPx: iconSz, heightPx: iconSz, tintColor: fgCol, useTint: true);
			}, {
				RadioButton:paintIndicator(
					ctx: ctx, theme: theme, scale: scale,
					x: x + iconPadLeft, y: iy, sizePx: iconSz,
					selected: item:checked, enabled: item:enabled, hovered: hovered, focused: false
				);
			});
		}, {
			if({ item:kind == MenuItemKind:TOGGLE }, {
				local String is cSvg: if({ item:checked }, { config:checkboxOnIconSvg }, { config:checkboxOffIconSvg });
				if({ cSvg != '' }, {
					SvgRenderer:shared:draw(ctx: ctx, svgSrc: cSvg, x: x + iconPadLeft, y: iy, widthPx: iconSz, heightPx: iconSz, tintColor: fgCol, useTint: true);
				}, {
					Checkbox:paintIndicator(
						ctx: ctx, theme: theme, scale: scale,
						x: x + iconPadLeft, y: iy, sizePx: iconSz,
						checked: item:checked, enabled: item:enabled, hovered: hovered, focused: false
					);
				});
			}, {
				if({ item:iconSvg != '' }, {
					SvgRenderer:shared:draw(ctx: ctx, svgSrc: item:iconSvg, x: x + iconPadLeft, y: iy, widthPx: iconSz, heightPx: iconSz, tintColor: fgCol, useTint: true);
				});
			});
		});
		local Int is ty: y + (h - th) / 2;
		ctx:drawText(x: textX, y: ty, text: item:label, color: fgCol, pixelHeight: fpx);
	}

	## Paints the open dropdown menu popup (and any open sub-menu) above the body layer.
	replace Function is paintOverlay(DrawContext is ctx){
		local Int is activeIdx: if({ openMenuIdx >= 0 }, { openMenuIdx }, { closingMenuIdx });
		if({ activeIdx < 0 || activeIdx >= config:menus:length() }, { return; });
		local Rect is b: bounds();
		local MenuConfig is om: config:menus:get(index: activeIdx);
		local Int is count: om:items:length();
		if({ count <= 0 }, { return; });

		local Float is alpha: if({ hasAnim }, { anim:opacity:current }, { 1.0 });
		local Float is offY: if({ hasAnim }, { anim:offsetY:current }, { 0.0 });
		local Boolean is pushedVis: alpha < 0.999 || offY != 0.0;
		if({ pushedVis }, { ctx:pushVisual(opacity: alpha, offsetY: offY); });

		local Int is dx: :menuButtonX(idx: activeIdx);
		local Int is dy: b:y + b:height;
		local Int is dw: :dropdownWidthPx();
		local Int is dh: :listHeightPx(list: om:items);

		local Int is strokePx: theme:borderPx(scaleFactor: scale:factor);
		DropdownPopup:shared:drawLayeredShadow(
			ctx: ctx, theme: theme, scale: scale,
			x: dx, y: dy, w: dw, h: dh, radius: 0
		);
		ctx:fillRect(x: dx, y: dy, w: dw, h: dh, color: theme:menuBg);
		if({ strokePx > 0 }, {
			ctx:strokeRect(x: dx, y: dy, w: dw, h: dh, color: theme:menuBorder, thickness: strokePx);
		});

		local Int is fpx: :fontPx();
		local Int is th: ctx:measureTextHeight(pixelHeight: fpx);
		local Int is padX: scale:px(pt: theme:paddingMediumPt);
		local Boolean is mainInd: :listHasIndicators(list: om:items);

		local Int is curY: dy;
		times(count: count, worker: local Function(Int is i){
			local MenuItemConfig is item: om:items:get(index: i);
			local Int is rowH: :itemRowHeightPx(item: item);
			:paintMenuItem(
				ctx: ctx,
				item: item,
				x: dx,
				y: curY,
				w: dw,
				h: rowH,
				fpx: fpx,
				th: th,
				padX: padX,
				hovered: (hoverItemIdx == i || openSubMenuIdx == i),
				reserveInd: mainInd
			);
			if({ item:kind != MenuItemKind:SEPARATOR && item:subItems:length() > 0 }, {
				local Int is ty: curY + (rowH - th) / 2;
				local Int is aw: ctx:measureTextWidth(text: '...', pixelHeight: fpx);
				ctx:drawText(x: dx + dw - padX - aw, y: ty, text: '...', color: theme:textMuted, pixelHeight: fpx);
			});
			curY: curY + rowH;
		});

		if({ openSubMenuIdx >= 0 && openSubMenuIdx < count }, {
			local MenuItemConfig is parentItem: om:items:get(index: openSubMenuIdx);
			local Int is scount: parentItem:subItems:length();
			if({ scount > 0 }, {
				local Int is sdx: dx + dw;
				local Int is sdy: dy + :itemOffsetYPx(list: om:items, idx: openSubMenuIdx);
				local Int is sdh: :listHeightPx(list: parentItem:subItems);
				DropdownPopup:shared:drawLayeredShadow(
					ctx: ctx, theme: theme, scale: scale,
					x: sdx, y: sdy, w: dw, h: sdh, radius: 0
				);
				ctx:fillRect(x: sdx, y: sdy, w: dw, h: sdh, color: theme:menuBg);
				if({ strokePx > 0 }, {
					ctx:strokeRect(x: sdx, y: sdy, w: dw, h: sdh, color: theme:menuBorder, thickness: strokePx);
				});
				local Boolean is subInd: :listHasIndicators(list: parentItem:subItems);
				local Int is scurY: sdy;
				times(count: scount, worker: local Function(Int is j){
					local MenuItemConfig is sub: parentItem:subItems:get(index: j);
					local Int is srowH: :itemRowHeightPx(item: sub);
					:paintMenuItem(
						ctx: ctx,
						item: sub,
						x: sdx,
						y: scurY,
						w: dw,
						h: srowH,
						fpx: fpx,
						th: th,
						padX: padX,
						hovered: (hoverSubItemIdx == j),
						reserveInd: subInd
					);
					scurY: scurY + srowH;
				});
			});
		});
		if({ pushedVis }, { ctx:popVisual(); });
	}

	replace Function of String is tooltipAt(Int is x, Int is y){
		if({ useOsMenuBar || openMenuIdx >= 0 }, { return ''; });
		local Rect is b: bounds();
		if({ x < b:x || x >= b:x + b:width || y < b:y || y >= b:y + b:height }, { return ''; });
		if({ hoverMenuIdx >= 0 && hoverMenuIdx < config:menus:length() }, {
			local MenuConfig is m: config:menus:get(index: hoverMenuIdx);
			if({ m:visible }, { return m:label . ' menu'; });
		});
		return '';
	}

	replace Function of Boolean is closePopupsOutside(Int is x, Int is y){
		if({ openMenuIdx >= 0 && !:blocksPointerAt(x: x, y: y) }, {
			:closeMenu();
			return true;
		});
		return false;
	}

	replace Function of Boolean is onOverlayPointerClickMod(Int is x, Int is y, Int is mods: 0){
		if({ openMenuIdx >= 0 && :blocksPointerAt(x: x, y: y) }, {
			return :onPointerClick(x: x, y: y);
		});
		return false;
	}

	replace Function of Boolean is onOverlayPointerMove(Int is x, Int is y){
		if({ openMenuIdx >= 0 && :blocksPointerAt(x: x, y: y) }, {
			:onPointerMove(x: x, y: y);
			return true;
		});
		return false;
	}
}
