#! Package base:scrap
#! Compact horizontal application menu bar with overflow menu, toggle/radio/separator items, submenus, and embedded trailing widgets.

Class of Node is MenuBar{
	replace [String] is namespace: ['base', 'scrap'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'suit', [SuitWindow, InputEvent, KeyCode, KeyMod]],
		['base', 'fabric', [AnimState, Color, DrawContext, StrokeStyle]],
		['base', 'suit', [EffectConfig, Material, MaterialEdge]],
		['base', 'suit', 'layout', [Node, Size, Rect, Constraints, Axis, Align, Flex]],
		['base', 'scrap', [MenuEntry, MenuEntryKind, ParsedEvent]]
	];

	Array of MenuEntry is menus: Array();
	Array of Node is trailing: Array();
	Boolean is drawChrome: true;
	Boolean is useOsMenuBar: true;
	Boolean is showTopShortcutBadges: false;
	Float is widthPt: 0.0;
	Int is openIndex: -1;
	Int is openSubIndex: -1;
	Boolean is overflowOpen: false;
	Int is viewportW: 1080;
	Int is viewportH: 700;
	Rect is popup1Rect: Rect();
	Rect is popup2Rect: Rect();
	Rect is overflowBtnRect: Rect();

	local Flex is trailingRow: Flex(axis: Axis:HORIZONTAL, crossAlign: Align:CENTER, gapPt: 4.0);
	local Array of Rect is topRects: Array();
	local Int is visibleTopCount: 0;
	local Int is hoverTopIndex: -1;
	local Boolean is hoverOverflow: false;
	local Int is hoverSubIndex: -1;
	local Int is hoverSub2Index: -1;
	local Boolean is suppressNextRelease: false;
	local AnimState is subAnim: AnimState();
	local Int is closingIndex: -1;
	local Boolean is closingOverflow: false;
	local Int is closingSubIndex: -1;
	local Boolean is openedAbove: false;
	local Array of MenuEntry is osMenuItems: Array();
	local Array of Array of MenuEntry is osMenuSiblings: Array();
	local Array of String is osMenuLastLabels: Array();
	local Array of Boolean is osMenuLastChecked: Array();
	local Array of Boolean is osMenuLastEnabled: Array();
	local String is osMenuSig: '';
	local Boolean is osMenuDirty: true;
	local Boolean is handledInOnEvent: false;

	## Returns `true` (and resets the flag) if [onEvent] already dispatched a shortcut for the current key event.
	Function of Boolean is consumeHandledInOnEvent(){
		if({ :handledInOnEvent }, {
			:handledInOnEvent: false;
			return true;
		});
		return false;
	}

	## Initializes a new [MenuBar] instance with [menus].
	replace Function is init(
		Array of MenuEntry is menus: Array(),
		Array of Node is trailing: Array(),
		Boolean is drawChrome: true,
		Boolean is useOsMenuBar: true,
		Boolean is showTopShortcutBadges: false,
		Float is widthPt: 0.0
	){
		:menus: menus;
		:trailing: trailing;
		:drawChrome: drawChrome;
		:useOsMenuBar: useOsMenuBar;
		:showTopShortcutBadges: showTopShortcutBadges;
		:widthPt: widthPt;
		:topRects: Array();
		:trailingRow: Flex(axis: Axis:HORIZONTAL, crossAlign: Align:CENTER, gapPt: 4.0);
		local Int is i: 0;
		while({ i < trailing:length() }, {
			:trailingRow:addChild(child: trailing:get(index: i));
			i: i + 1;
		});
		:addChild(child: :trailingRow);
	}

	local Function is clearClosing(){
		:closingIndex: -1;
		:closingOverflow: false;
		:closingSubIndex: -1;
	}

	local Function is startOpenAnim(){
		:clearClosing();
		:openedAbove: :popup1Rect:y < :bounds:y;
		local Float is startOffY: if({ :openedAbove }, { 4.0 }, { -4.0 });
		:anim:opacity:animate(startVal: 0.0, endVal: 1.0, durationMs: 120);
		:anim:offsetY:animate(startVal: startOffY, endVal: 0.0, durationMs: 120);
	}

	local Function is startSubOpenAnim(){
		local Float is startOffX: if({ :popup2Rect:x < :popup1Rect:x }, { 4.0 }, { -4.0 });
		:subAnim:opacity:animate(startVal: 0.0, endVal: 1.0, durationMs: 110);
		:subAnim:offsetX:animate(startVal: startOffX, endVal: 0.0, durationMs: 110);
	}

	## Advances active animations to [nowMs], returning `true` while still animating.
	replace Function of Boolean is stepAnimations(Int is nowMs){
		if({ !:visible }, { return false; });
		local Boolean is busy: :anim:step(nowMs: nowMs);
		if({ :subAnim:step(nowMs: nowMs) }, { busy: true; });
		return busy;
	}

	## Executes close.
	Function is close(){
		if({ !:overflowOpen && :openIndex < 0 }, { return; });
		:closingIndex: :openIndex;
		:closingOverflow: :overflowOpen;
		:closingSubIndex: :openSubIndex;
		:openIndex: -1;
		:openSubIndex: -1;
		:overflowOpen: false;
		:hoverSubIndex: -1;
		:hoverSub2Index: -1;
		:anim:opacity:animateTo(target: 0.0, durationMs: 100, onComplete: Function(){
			:clearClosing();
		});
		local Float is endOffY: if({ :openedAbove }, { 3.0 }, { -3.0 });
		:anim:offsetY:animateTo(target: endOffY, durationMs: 100);
	}

	local Function of Int is itemH(){
		local Float is uiSf: :activeTheme:sizes:uiScaleFactor;
		local Int is ph: :px(pt: :activeTheme:sizes:baseTextPt * uiSf);
		local Int is h: DrawContext:measureHeight(pixelHeight: ph) + :px(pt: :activeTheme:sizes:compactControlPaddingPt * 2.0 * uiSf);
		return if({ h < 14 }, { 14 }, { h });
	}

	local Function of Int is rowH(MenuEntry is entry){
		if({ entry:kind == MenuEntryKind:SEPARATOR }, {
			local Int is sh: :px(pt: :activeTheme:sizes:compactControlPaddingPt * 2.0 * :activeTheme:sizes:uiScaleFactor);
			return if({ sh < 5 }, { 5 }, { sh });
		});
		return :itemH();
	}

	local Function of Int is listHeight(Array of MenuEntry is items){
		local Int is total: 0;
		local Int is i: 0;
		while({ i < items:length() }, {
			total: total + :rowH(entry: items:get(index: i));
			i: i + 1;
		});
		return total;
	}

	local Function of Int is itemOffsetY(Array of MenuEntry is items, Int is idx){
		local Int is y: 0;
		local Int is i: 0;
		while({ i < idx && i < items:length() }, {
			y: y + :rowH(entry: items:get(index: i));
			i: i + 1;
		});
		return y;
	}

	## Computes/returns item index at y (`Int`) from [items], [baseY], [y].
	Function of Int is itemIndexAtY(Array of MenuEntry is items, Int is baseY, Int is y){
		if({ y < baseY }, { return -1; });
		local Int is curY: baseY;
		local Int is i: 0;
		while({ i < items:length() }, {
			local Int is h: :rowH(entry: items:get(index: i));
			if({ y >= curY && y < curY + h }, { return i; });
			curY: curY + h;
			i: i + 1;
		});
		return -1;
	}

	## Executes activate entry with [entry], [siblings].
	Function is activateEntry(MenuEntry is entry, Array of MenuEntry is siblings){
		if({ entry:kind == MenuEntryKind:SEPARATOR || !entry:enabled }, { return; });
		if({ entry:kind == MenuEntryKind:TOGGLE }, {
			entry:checked: !entry:checked;
		}, {
			if({ entry:kind == MenuEntryKind:RADIO }, {
				local Int is i: 0;
				while({ i < siblings:length() }, {
					local MenuEntry is sib: siblings:get(index: i);
					if({ sib:kind == MenuEntryKind:RADIO }, { sib:checked: false; });
					i: i + 1;
				});
				entry:checked: true;
			});
		});
		entry:onSelect();
	}

	local Function of Int is entryKindToInt(MenuEntryKind is kind){
		return match(on: kind, when: [
			MenuEntryKind:ACTION: { 0 },
			MenuEntryKind:TOGGLE: { 1 },
			MenuEntryKind:RADIO: { 2 },
			MenuEntryKind:SEPARATOR: { 3 }
		]);
	}

	local Function is syncOsMenuItems(SuitWindow is win, Int is parentHandle, Array of MenuEntry is items){
		local Int is i: 0;
		while({ i < items:length() }, {
			local MenuEntry is item: items:get(index: i);
			local Int is kindInt: :entryKindToInt(kind: item:kind);
			if({ item:kind == MenuEntryKind:SEPARATOR }, {
				win:menuAddItem(parentMenuHandle: parentHandle, itemUid: 0, label: '', kind: 3);
			}, {
				:osMenuItems:add(item: item);
				:osMenuSiblings:add(item: items);
				:osMenuLastLabels:add(item: item:label);
				:osMenuLastChecked:add(item: item:checked);
				:osMenuLastEnabled:add(item: item:enabled);
				local Int is uid: :osMenuItems:length();
				local Boolean is hasSub: item:children:length() > 0;
				local Int is subHandle: win:menuAddItem(
					parentMenuHandle: parentHandle,
					itemUid: uid,
					label: item:label,
					kind: kindInt,
					checked: item:checked,
					enabled: item:enabled,
					hasSubmenu: hasSub
				);
				if({ hasSub && subHandle > 0 }, {
					:syncOsMenuItems(win: win, parentHandle: subHandle, items: item:children);
				});
			});
			i: i + 1;
		});
	}

	local Function of String is computeEntriesSignature(Array of MenuEntry is items){
		local String is sig: (items:length() as String) . '[';
		local Int is i: 0;
		while({ i < items:length() }, {
			local MenuEntry is it: items:get(index: i);
			sig: sig . (:entryKindToInt(kind: it:kind) as String) . ':' . :computeEntriesSignature(items: it:children) . ';';
			i: i + 1;
		});
		return sig . ']';
	}

	local Function of String is computeOsMenuSignature(){
		local String is sig: (:menus:length() as String) . '|';
		local Int is mi: 0;
		while({ mi < :menus:length() }, {
			local MenuEntry is m: :menus:get(index: mi);
			if({ m:visible }, {
				sig: sig . m:label . ':' . :computeEntriesSignature(items: m:children) . '|';
			});
			mi: mi + 1;
		});
		return sig;
	}

	## Pushes all menus, items, checkboxes, radios, and submenus into the OS-level menu bar (macOS).
	Function is syncToOsMenuBar(SuitWindow is win, String is appTitle: ''){
		if({ !:useOsMenuBar || !win:supportsOsMenuBar() }, { return; });
		:osMenuDirty: false;
		:osMenuItems: Array();
		:osMenuSiblings: Array();
		:osMenuLastLabels: Array();
		:osMenuLastChecked: Array();
		:osMenuLastEnabled: Array();
		win:menuBegin(appTitle: appTitle);
		local Int is mi: 0;
		while({ mi < :menus:length() }, {
			local MenuEntry is m: :menus:get(index: mi);
			if({ m:visible }, {
				local Int is mh: win:menuAddMenu(title: m:label);
				if({ mh > 0 }, {
					:syncOsMenuItems(win: win, parentHandle: mh, items: m:children);
				});
			});
			mi: mi + 1;
		});
		:osMenuSig: :computeOsMenuSignature();
		win:menuCommit();
	}

	## Syncs dynamic labels, checked states, and enabled flags to the OS-level menu bar.
	Function is syncOsMenuStates(SuitWindow is win, String is appTitle: ''){
		if({ !:useOsMenuBar || !win:supportsOsMenuBar() }, { return; });
		local String is nextSig: :computeOsMenuSignature();
		if({ :osMenuDirty || nextSig != :osMenuSig }, {
			:syncToOsMenuBar(win: win, appTitle: appTitle);
			return;
		});
		local Int is i: 0;
		while({ i < :osMenuItems:length() }, {
			local MenuEntry is item: :osMenuItems:get(index: i);
			local String is prevL: :osMenuLastLabels:get(index: i, default: '');
			local Boolean is prevC: :osMenuLastChecked:get(index: i, default: false);
			local Boolean is prevE: :osMenuLastEnabled:get(index: i, default: true);
			if({ item:label != prevL || item:checked != prevC || item:enabled != prevE }, {
				:osMenuLastLabels:set(index: i, item: item:label);
				:osMenuLastChecked:set(index: i, item: item:checked);
				:osMenuLastEnabled:set(index: i, item: item:enabled);
				win:menuUpdateItem(itemUid: i + 1, label: item:label, checked: item:checked, enabled: item:enabled);
			});
			i: i + 1;
		});
	}

	## Dispatches an OS menu bar item click by [uid]; returns `true` if handled.
	Function of Boolean is handleOsMenuAction(Int is uid){
		if({ uid <= 0 || uid > :osMenuItems:length() }, { return false; });
		local MenuEntry is item: :osMenuItems:get(index: uid - 1);
		local Array of MenuEntry is siblings: :osMenuSiblings:get(index: uid - 1);
		if({ !item:enabled || item:kind == MenuEntryKind:SEPARATOR }, { return false; });
		:activateEntry(entry: item, siblings: siblings);
		return true;
	}

	local Function of Boolean is matchEntriesShortcut(Array of MenuEntry is items, Int is key, Int is mods){
		local Int is i: 0;
		while({ i < items:length() }, {
			local MenuEntry is it: items:get(index: i);
			if({ it:hasChildren() }, {
				if({ :matchEntriesShortcut(items: it:children, key: key, mods: mods) }, { return true; });
			}, {
				if({ it:matchesShortcut(key: key, mods: mods) }, {
					:activateEntry(entry: it, siblings: items);
					return true;
				});
			});
			i: i + 1;
		});
		return false;
	}

	## Evaluates global Ctrl/Alt/Meta menu shortcuts; opens matching top menus or activates leaf entries.
	Function of Boolean is handleShortcut(Int is key, Int is mods){
		local Int is i: 0;
		while({ i < :menus:length() }, {
			local MenuEntry is m: :menus:get(index: i);
			if({ m:visible && m:matchesShortcut(key: key, mods: mods) }, {
				if({ m:hasChildren() && i < :topRects:length() }, {
					:overflowOpen: false;
					:openIndex: i;
					:openSubIndex: -1;
					:hoverSubIndex: -1;
					:hoverSub2Index: -1;
					:updatePopups();
					:startOpenAnim();
				}, {
					:activateEntry(entry: m, siblings: :menus);
				});
				return true;
			});
			if({ m:visible && m:hasChildren() && :matchEntriesShortcut(items: m:children, key: key, mods: mods) }, {
				return true;
			});
			i: i + 1;
		});
		return false;
	}

	local Function of Int is barH(){
		local Float is uiSf: :activeTheme:sizes:uiScaleFactor;
		local Int is ph: :px(pt: :activeTheme:sizes:baseTextPt * uiSf);
		local Int is h: DrawContext:measureHeight(pixelHeight: ph) + :px(pt: :activeTheme:sizes:compactControlPaddingPt * 2.0 * uiSf);
		return if({ h < 18 }, { 18 }, { h });
	}

	## Toggles shortcut modifier badges on the main menu bar (underlines and menu item badges remain visible).
	Function is setShowTopShortcutBadges(Boolean is next){
		if({ :showTopShortcutBadges != next }, {
			:showTopShortcutBadges: next;
			:markLayoutDirty();
		});
	}

	local Function of Int is shortcutBadgeWidth(MenuEntry is entry, Int is ph){
		local String is btxt: entry:shortcutBadgeText();
		if({ btxt == '' }, { return 0; });
		local Int is bph: if({ ph - 2 >= 9 }, { ph - 2 }, { 9 });
		local Int is bpadX: :px(pt: 3.0 * :activeTheme:sizes:uiScaleFactor);
		if({ bpadX < 3 }, { bpadX: 3; });
		return DrawContext:measureWidth(text: btxt, pixelHeight: bph) + (bpadX * 2);
	}

	local Function is drawLabelWithShortcut(
		DrawContext is ctx,
		Int is textX,
		Int is textY,
		Int is rowRightX,
		Int is rowY,
		Int is rowH,
		MenuEntry is entry,
		Int is textCol,
		Int is ph,
		Int is th,
		Int is rightReservePx: 0,
		Boolean is showBadge: true
	){
		ctx:drawText(x: textX, y: textY, text: entry:label, color: textCol, pixelHeight: ph);
		if({ entry:shortcut == '' }, { return; });

		local Int is matchIdx: entry:shortcutKeyMatchIndex();
		if({ matchIdx >= 0 && matchIdx < entry:label:length() }, {
			local String is prefix: entry:label:substring(start: 0, end: matchIdx);
			local String is ch: entry:label:substring(start: matchIdx, end: matchIdx + 1);
			local Int is pxBefore: if({ prefix != '' }, { DrawContext:measureWidth(text: prefix, pixelHeight: ph) }, { 0 });
			local Int is chW: DrawContext:measureWidth(text: ch, pixelHeight: ph);
			if({ chW < 4 }, { chW: 4; });
			ctx:fillRect(x: textX + pxBefore, y: textY + th, w: chW, h: 1, color: textCol);
		});

		if({ !showBadge }, { return; });
		local String is btxt: entry:shortcutBadgeText();
		if({ btxt != '' }, {
			local Float is uiSf: :activeTheme:sizes:uiScaleFactor;
			local Int is bph: if({ ph - 2 >= 9 }, { ph - 2 }, { 9 });
			local Int is bth: DrawContext:measureHeight(pixelHeight: bph);
			local Int is bpadX: :px(pt: 3.0 * uiSf);
			if({ bpadX < 3 }, { bpadX: 3; });
			local Int is bw: DrawContext:measureWidth(text: btxt, pixelHeight: bph) + (bpadX * 2);
			local Int is bh: bth + 4;
			local Int is bx: rowRightX - rightReservePx - bw;
			local Int is by: rowY + ((rowH - bh) / 2);
			local MaterialEdge is ed: :activeTheme:button:resolvedEdge();
			local Int is brad: :px(pt: ed:cornerRadiusPt * uiSf);
			if({ brad > bh / 2 }, { brad: bh / 2; });
			local Int is bBg: :activeTheme:surface:background:fill:baseColorA():toArgb();
			local Int is bBorder: ed:color:withAlphaByte(a: 150):toArgb();
			local Color is tc: Color:fromArgb(argb: textCol);
			local Int is badgeTextCol: tc:withAlphaByte(a: tc:alpha() / 2):toArgb();
			ctx:fillRoundRect(x: bx, y: by, w: bw, h: bh, radius: brad, color: bBg);
			ctx:strokeRoundRect(x: bx, y: by, w: bw, h: bh, radius: brad, color: bBorder, thickness: 1);
			ctx:drawText(x: bx + bpadX, y: by + ((bh - bth) / 2), text: btxt, color: badgeTextCol, pixelHeight: bph);
		});
	}

	local Function of Int is topMenuWidth(MenuEntry is m, Int is ph, Int is padX){
		local Int is w: DrawContext:measureWidth(text: m:label, pixelHeight: ph) + (padX * 2);
		if({ :showTopShortcutBadges }, {
			local Int is bw: :shortcutBadgeWidth(entry: m, ph: ph);
			if({ bw > 0 }, { w: w + bw + 6; });
		});
		return w;
	}

	## Measures the desired size of this node within [c].
	replace Function of Size is onMeasure(Constraints is c){
		if({ :useOsMenuBar && SuitWindow:osMenuBarSupported() }, {
			return Size(width: c:clampW(w: 0), height: c:clampH(h: 0));
		});
		local Float is uiSf: :activeTheme:sizes:uiScaleFactor;
		local Int is ph: :px(pt: :activeTheme:sizes:baseTextPt * uiSf);
		local Int is padX: :px(pt: :activeTheme:sizes:controlPaddingPt * uiSf);
		local Int is padY: :px(pt: :activeTheme:sizes:compactControlPaddingPt * uiSf);
		local Int is w: padX;
		local Int is i: 0;
		while({ i < :menus:length() }, {
			local MenuEntry is m: :menus:get(index: i);
			if({ m:visible }, {
				w: w + :topMenuWidth(m: m, ph: ph, padX: padX);
			});
			i: i + 1;
		});
		local Size is tsz: :trailingRow:measure(c: Constraints(minW: 0, maxW: c:maxW, minH: 0, maxH: c:maxH));
		if({ tsz:width > 0 }, { w: w + tsz:width + padX; });
		local Int is h: :barH();
		if({ tsz:height + (padY * 2) > h }, { h: tsz:height + (padY * 2); });
		local Int is outW: if({ :widthPt > 0.0 }, {
			:px(pt: :widthPt * uiSf)
		}, {
			if({ c:isBoundedW() }, { c:maxW }, { w })
		});
		return Size(width: c:clampW(w: outW), height: c:clampH(h: h));
	}

	## Arranges this node and its children inside [bounds].
	replace Function is onArrange(Rect is bounds){
		:topRects:clear();
		local Float is uiSf: :activeTheme:sizes:uiScaleFactor;
		local Int is ph: :px(pt: :activeTheme:sizes:baseTextPt * uiSf);
		local Int is padX: :px(pt: :activeTheme:sizes:controlPaddingPt * uiSf);

		local Size is tsz: :trailingRow:measure(c: Constraints(minW: 0, maxW: bounds:width, minH: 0, maxH: bounds:height));
		local Int is trailingReserve: if({ tsz:width > 0 }, { tsz:width + padX }, { 0 });
		if({ tsz:width > 0 }, {
			local Int is ty: bounds:y + ((bounds:height - tsz:height) / 2);
			:trailingRow:arrange(bounds: Rect(x: bounds:x + bounds:width - padX - tsz:width, y: ty, width: tsz:width, height: tsz:height));
		}, {
			:trailingRow:arrange(bounds: Rect());
		});

		local Int is availMenuW: bounds:width - trailingReserve - padX;
		local Int is ovW: DrawContext:measureWidth(text: '...', pixelHeight: ph) + (padX * 2);
		local Int is totalMenusW: 0;
		local Int is k: 0;
		while({ k < :menus:length() }, {
			local MenuEntry is mk: :menus:get(index: k);
			if({ mk:visible }, {
				totalMenusW: totalMenusW + :topMenuWidth(m: mk, ph: ph, padX: padX);
			});
			k: k + 1;
		});

		local Boolean is needsOv: totalMenusW > availMenuW && :menus:length() > 0;
		local Int is limitX: bounds:x + bounds:width - trailingReserve - (if({ needsOv }, { ovW + padX }, { padX }));
		local Int is cursor: bounds:x + padX;
		:visibleTopCount: 0;
		local Int is i: 0;
		while({ i < :menus:length() }, {
			local MenuEntry is mi: :menus:get(index: i);
			if({ !mi:visible }, {
				:topRects:add(item: Rect());
				:visibleTopCount: :visibleTopCount + 1;
			}, {
				local Int is tw: :topMenuWidth(m: mi, ph: ph, padX: padX);
				if({ !needsOv || cursor + tw <= limitX || i == 0 }, {
					:topRects:add(item: Rect(x: cursor, y: bounds:y, width: tw, height: bounds:height));
					cursor: cursor + tw;
					:visibleTopCount: :visibleTopCount + 1;
				}, {
					i: :menus:length();
				});
			});
			i: i + 1;
		});

		if({ :visibleTopCount < :menus:length() }, {
			:overflowBtnRect: Rect(x: cursor, y: bounds:y, width: ovW, height: bounds:height);
		}, {
			:overflowBtnRect: Rect();
			:overflowOpen: false;
		});
	}

	local Function of Array of MenuEntry is overflowEntries(){
		local Array of MenuEntry is out: Array();
		local Int is i: :visibleTopCount;
		while({ i < :menus:length() }, {
			local MenuEntry is m: :menus:get(index: i);
			if({ m:visible }, { out:add(item: m); });
			i: i + 1;
		});
		return out;
	}

	## Computes/returns compute menu rect (`Rect`) from [items], [anchorX], [anchorY].
	Function of Rect is computeMenuRect(Array of MenuEntry is items, Int is anchorX, Int is anchorY){
		local Float is uiSf: :activeTheme:sizes:uiScaleFactor;
		local Int is ph: :px(pt: :activeTheme:sizes:baseTextPt * uiSf);
		local Int is maxW: :px(pt: (:activeTheme:sizes:baseTextPt * 10.0) * uiSf);
		local Int is i: 0;
		while({ i < items:length() }, {
			local MenuEntry is it: items:get(index: i);
			if({ it:kind != MenuEntryKind:SEPARATOR }, {
				local Int is bw: :shortcutBadgeWidth(entry: it, ph: ph);
				local Int is extra: if({ bw > 0 }, { bw + 10 }, { 0 });
				local Int is tw: DrawContext:measureWidth(text: it:label, pixelHeight: ph) + extra + :px(pt: (:activeTheme:sizes:baseTextPt * 2.0 + :activeTheme:sizes:controlPaddingPt * 4.0) * uiSf);
				if({ tw > maxW }, { maxW: tw; });
			});
			i: i + 1;
		});
		local Int is pad: :px(pt: :activeTheme:sizes:compactControlPaddingPt * uiSf);
		local Int is popH: :listHeight(items: items) + (pad * 2) + 2;
		if({ popH < 18 }, { popH: 18; });
		local Int is px: anchorX;
		local Int is py: anchorY;
		if({ :viewportW > 0 && px + maxW > :viewportW }, { px: :viewportW - maxW; });
		if({ px < 0 }, { px: 0; });
		if({ :viewportH > 0 && py + popH > :viewportH }, { py: :viewportH - popH; });
		if({ py < 0 }, { py: 0; });
		return Rect(x: px, y: py, width: maxW, height: popH);
	}

	local Function is updatePopups(){
		local Boolean is effOv: :overflowOpen || :closingOverflow;
		local Int is effOpenIdx: if({ :openIndex >= 0 }, { :openIndex }, { :closingIndex });
		local Int is effSubIdx: if({ :openIndex >= 0 || :overflowOpen }, { :openSubIndex }, { :closingSubIndex });
		if({ effOv }, {
			local Array of MenuEntry is ovItems: :overflowEntries();
			if({ ovItems:length() == 0 || :overflowBtnRect:width <= 0 }, {
				:popup1Rect: Rect();
				:popup2Rect: Rect();
				return;
			});
			:popup1Rect: :computeMenuRect(items: ovItems, anchorX: :overflowBtnRect:x, anchorY: :overflowBtnRect:y + :overflowBtnRect:height + 1);
			if({ effSubIdx >= 0 && effSubIdx < ovItems:length() }, {
				local MenuEntry is sub: ovItems:get(index: effSubIdx);
				if({ sub:hasChildren() }, {
					local Int is subY: :popup1Rect:y + :itemOffsetY(items: ovItems, idx: effSubIdx);
					:popup2Rect: :computeMenuRect(items: sub:children, anchorX: :popup1Rect:x + :popup1Rect:width - 2, anchorY: subY);
					return;
				});
			});
			:popup2Rect: Rect();
			return;
		});

		if({ effOpenIdx < 0 || effOpenIdx >= :menus:length() || effOpenIdx >= :topRects:length() }, {
			:popup1Rect: Rect();
			:popup2Rect: Rect();
			return;
		});
		local Rect is tr: :topRects:get(index: effOpenIdx);
		local MenuEntry is m1: :menus:get(index: effOpenIdx);
		:popup1Rect: :computeMenuRect(items: m1:children, anchorX: tr:x, anchorY: tr:y + tr:height + 1);

		if({ effSubIdx >= 0 && effSubIdx < m1:children:length() }, {
			local MenuEntry is sub: m1:children:get(index: effSubIdx);
			if({ sub:hasChildren() }, {
				local Int is subY: :popup1Rect:y + :itemOffsetY(items: m1:children, idx: effSubIdx);
				:popup2Rect: :computeMenuRect(items: sub:children, anchorX: :popup1Rect:x + :popup1Rect:width - 2, anchorY: subY);
				return;
			});
		});
		:popup2Rect: Rect();
	}

	## Paints this node onto [ctx].
	replace Function is onPaint(DrawContext is ctx){
		if({ :bounds:width <= 0 || :bounds:height <= 0 }, { return; });
		local Float is uiSf: :activeTheme:sizes:uiScaleFactor;
		local Float is sf: :activeScale:factor * uiSf;
		if({ :drawChrome }, {
			:activeTheme:panel:render(ctx: ctx, x: :bounds:x, y: :bounds:y, w: :bounds:width, h: :bounds:height, scaleFactor: sf);
			:activeTheme:groove:render(ctx: ctx, x: :bounds:x, y: :bounds:y + :bounds:height - 1, w: :bounds:width, h: 1, scaleFactor: sf);
		});

		local Int is ph: :px(pt: :activeTheme:sizes:baseTextPt * uiSf);
		local Int is padX: :px(pt: :activeTheme:sizes:controlPaddingPt * uiSf);
		local Int is th: DrawContext:measureHeight(pixelHeight: ph);
		local Int is fg: :activeTheme:foreground:background:fill:baseColorA():toArgb();

		local Int is i: 0;
		local Boolean is visDrift: false;
		while({ i < :topRects:length() && i < :menus:length() }, {
			local Rect is tr: :topRects:get(index: i);
			local MenuEntry is m: :menus:get(index: i);
			if({ m:visible != (tr:width > 0) }, { visDrift: true; });
			if({ m:visible && tr:width > 0 }, {
				local Boolean is isOpenItem: !:overflowOpen && i == :openIndex;
				local Boolean is isHov: i == :hoverTopIndex;
				if({ isOpenItem || isHov }, {
					local EffectConfig is fx: if({ isOpenItem }, { :activeTheme:effects:active }, { :activeTheme:effects:hover });
					:activeTheme:button:render(ctx: ctx, x: tr:x, y: tr:y + 2, w: tr:width, h: tr:height - 4, scaleFactor: sf, effect: fx);
				});
				local Int is bw: if({ :showTopShortcutBadges }, { :shortcutBadgeWidth(entry: m, ph: ph) }, { 0 });
				local Int is textX: if({ bw > 0 }, {
					tr:x + padX
				}, {
					tr:x + ((tr:width - DrawContext:measureWidth(text: m:label, pixelHeight: ph)) / 2)
				});
				:drawLabelWithShortcut(
					ctx: ctx,
					textX: textX,
					textY: tr:y + ((tr:height - th) / 2),
					rowRightX: tr:x + tr:width - padX,
					rowY: tr:y,
					rowH: tr:height,
					entry: m,
					textCol: fg,
					ph: ph,
					th: th,
					showBadge: :showTopShortcutBadges
				);
			});
			i: i + 1;
		});
		if({ visDrift }, { :markLayoutDirty(); });

		if({ :overflowBtnRect:width > 0 }, {
			if({ :overflowOpen || :hoverOverflow }, {
				local EffectConfig is fx: if({ :overflowOpen }, { :activeTheme:effects:active }, { :activeTheme:effects:hover });
				:activeTheme:button:render(ctx: ctx, x: :overflowBtnRect:x, y: :overflowBtnRect:y + 2, w: :overflowBtnRect:width, h: :overflowBtnRect:height - 4, scaleFactor: sf, effect: fx);
			});
			local Int is ow: DrawContext:measureWidth(text: '...', pixelHeight: ph);
			ctx:drawText(
				x: :overflowBtnRect:x + ((:overflowBtnRect:width - ow) / 2),
				y: :overflowBtnRect:y + ((:overflowBtnRect:height - th) / 2),
				text: '...',
				color: fg,
				pixelHeight: ph
			);
		});
	}

	local Function is paintCheckboxIndicator(DrawContext is ctx, Int is x, Int is y, Int is sz, Boolean is checked, Boolean is enabled, Float is sf){
		local EffectConfig is fx: if({ enabled }, {
			if({ checked }, { :activeTheme:effects:active }, { EffectConfig() })
		}, { EffectConfig() });
		:activeTheme:button:render(ctx: ctx, x: x, y: y, w: sz, h: sz, scaleFactor: sf, effect: fx);
		if({ checked }, {
			local Int is inset: (sz * 24) / 100;
			if({ inset < 2 }, { inset: 2; });
			local Int is inner: sz - (inset * 2);
			if({ inner > 0 }, {
				local Int is radPx: ((:activeTheme:button:resolvedEdge():cornerRadiusPt * sf) + 0.5) as Int;
				local Int is innerRad: if({ radPx > inner / 2 }, { inner / 2 }, { radPx });
				local Int is col: if({ enabled }, {
					:activeTheme:accent:resolvedBackground():fill:baseColorA():toArgb()
				}, { :activeTheme:foreground:edge:color:toArgb() });
				ctx:fillRoundRect(x: x + inset, y: y + inset, w: inner, h: inner, radius: innerRad, color: col);
			});
		});
	}

	local Function is paintRadioIndicator(DrawContext is ctx, Int is x, Int is y, Int is sz, Boolean is selected, Boolean is enabled, Float is sf){
		local EffectConfig is fx: if({ enabled }, {
			if({ selected }, { :activeTheme:effects:active }, { EffectConfig() })
		}, { EffectConfig() });
		local Material is btn: :activeTheme:button;
		local MaterialEdge is ed: btn:resolvedEdge();
		local Float is radPt: if({ sf > 0.0 }, { ((sz as Float) * 0.5) / sf }, { (sz as Float) * 0.5 });
		local Material is circMat: Material(
			name: 'menuRadioOuter',
			background: btn:resolvedBackground(),
			edge: MaterialEdge(style: ed:style, thicknessPt: ed:thicknessPt, color: ed:color, cornerRadiusPt: radPt),
			layer: btn:resolvedLayer()
		);
		if({ btn:hasAnchor() }, { circMat:setAnchor(anchor: btn:anchorMaterial()); });
		circMat:render(ctx: ctx, x: x, y: y, w: sz, h: sz, scaleFactor: sf, effect: fx, useCache: false);
		if({ selected }, {
			local Int is inset: (sz * 26) / 100;
			if({ inset < 2 }, { inset: 2; });
			local Int is dot: sz - (inset * 2);
			if({ dot > 0 }, {
				local Int is col: if({ enabled }, {
					:activeTheme:foreground:background:fill:baseColorA():toArgb()
				}, { :activeTheme:foreground:edge:color:toArgb() });
				ctx:fillRoundRect(x: x + inset, y: y + inset, w: dot, h: dot, radius: dot / 2, color: col);
			});
		});
	}

	## Executes paint popup list with [ctx], [rect], [items], [hoverIdx], ....
	Function is paintPopupList(DrawContext is ctx, Rect is rect, Array of MenuEntry is items, Int is hoverIdx, Int is activeIdx){
		if({ rect:width <= 0 || rect:height <= 0 }, { return; });
		local Float is uiSf: :activeTheme:sizes:uiScaleFactor;
		local Float is sf: :activeScale:factor * uiSf;
		:activeTheme:layer:render(ctx: ctx, x: rect:x, y: rect:y, w: rect:width, h: rect:height, scaleFactor: sf);
		ctx:setClip(x: rect:x, y: rect:y, w: rect:width, h: rect:height);

		local Int is ph: :px(pt: :activeTheme:sizes:baseTextPt * uiSf);
		local Int is th: DrawContext:measureHeight(pixelHeight: ph);
		local Int is fg: :activeTheme:foreground:background:fill:baseColorA():toArgb();
		local Int is muted: :activeTheme:foreground:edge:color:toArgb();
		local Int is indSz: if({ ph < 11 }, { 11 }, { ph });
		local Int is pad: :px(pt: :activeTheme:sizes:compactControlPaddingPt * uiSf);
		local Int is curY: rect:y + pad;
		local Int is i: 0;
		while({ i < items:length() }, {
			local MenuEntry is it: items:get(index: i);
			local Int is rh: :rowH(entry: it);
			if({ it:kind == MenuEntryKind:SEPARATOR }, {
				local Int is lineY: curY + (rh / 2);
				local MaterialEdge is btnEd: :activeTheme:button:resolvedEdge();
				if({ btnEd:style != StrokeStyle:NONE && btnEd:thicknessPt > 0.0 }, {
					local Float is divRatio: :activeTheme:sizes:dividerRatio;
					if({ divRatio > 0.0 }, {
						local Float is rawDivPx: btnEd:thicknessPt * divRatio * uiSf * :activeScale:factor;
						local Int is divPx: :px(pt: btnEd:thicknessPt * divRatio * uiSf);
						if({ divPx < 1 }, { divPx: 1; });
						local Color is edgeC: btnEd:color;
						local Int is divEc: edgeC:toArgb();
						if({ divPx == 1 && rawDivPx > 0.0 && rawDivPx < 1.0 }, {
							local Int is da: ((edgeC:alpha() as Float) * rawDivPx) as Int;
							if({ da < 0 }, { da: 0; });
							if({ da > 255 }, { da: 255; });
							divEc: Color(r: edgeC:red(), g: edgeC:green(), b: edgeC:blue(), a: da):toArgb();
						});
						ctx:fillRect(x: rect:x + pad + 4, y: lineY, w: rect:width - ((pad + 4) * 2), h: divPx, color: divEc);
					});
				});
			}, {
				if({ it:enabled && (i == hoverIdx || i == activeIdx) }, {
					local EffectConfig is fx: if({ i == activeIdx }, { :activeTheme:effects:active }, { :activeTheme:effects:hover });
					:activeTheme:button:render(ctx: ctx, x: rect:x + pad, y: curY, w: rect:width - (pad * 2), h: rh, scaleFactor: sf, effect: fx);
				});
				local Int is ix: rect:x + pad + 5;
				local Int is iy: curY + ((rh - indSz) / 2);
				if({ it:kind == MenuEntryKind:TOGGLE }, {
					:paintCheckboxIndicator(ctx: ctx, x: ix, y: iy, sz: indSz, checked: it:checked, enabled: it:enabled, sf: sf);
				}, {
					if({ it:kind == MenuEntryKind:RADIO }, {
						:paintRadioIndicator(ctx: ctx, x: ix, y: iy, sz: indSz, selected: it:checked, enabled: it:enabled, sf: sf);
					}, {
						if({ it:checked }, {
							:paintRadioIndicator(ctx: ctx, x: ix, y: iy, sz: indSz, selected: true, enabled: it:enabled, sf: sf);
						});
					});
				});
				local Int is itemCol: if({ it:enabled }, { fg }, { muted });
				local Int is subReserve: if({ it:hasChildren() }, { DrawContext:measureWidth(text: '...', pixelHeight: ph) + 6 }, { 0 });
				:drawLabelWithShortcut(
					ctx: ctx,
					textX: rect:x + pad + indSz + 11,
					textY: curY + ((rh - th) / 2),
					rowRightX: rect:x + rect:width - pad - 6,
					rowY: curY,
					rowH: rh,
					entry: it,
					textCol: itemCol,
					ph: ph,
					th: th,
					rightReservePx: subReserve
				);
				if({ it:hasChildren() }, {
					local Int is aw: DrawContext:measureWidth(text: '...', pixelHeight: ph);
					ctx:drawText(
						x: rect:x + rect:width - pad - 6 - aw,
						y: curY + ((rh - th) / 2),
						text: '...',
						color: itemCol,
						pixelHeight: ph
					);
				});
			});
			curY: curY + rh;
			i: i + 1;
		});
		ctx:clearClip();
	}

	local Function of Array of MenuEntry is activeList1(){
		if({ :overflowOpen || :closingOverflow }, { return :overflowEntries(); });
		local Int is effOpenIdx: if({ :openIndex >= 0 }, { :openIndex }, { :closingIndex });
		if({ effOpenIdx >= 0 && effOpenIdx < :menus:length() }, {
			return :menus:get(index: effOpenIdx):children;
		});
		return Array();
	}

	## Executes paint overlay with [ctx].
	replace Function is paintOverlay(DrawContext is ctx){
		local Boolean is isActive: :overflowOpen || (:openIndex >= 0 && :openIndex < :menus:length());
		local Boolean is isClosing: :closingOverflow || (:closingIndex >= 0 && :closingIndex < :menus:length());
		if({ !:visible || (!isActive && !isClosing) }, { return; });
		local Float is alpha: :anim:opacity:current;
		if({ alpha <= 0.001 }, { return; });
		:updatePopups();
		local Array of MenuEntry is items1: :activeList1();
		ctx:pushVisual(opacity: alpha, offsetY: :anim:offsetY:current);
		:paintPopupList(ctx: ctx, rect: :popup1Rect, items: items1, hoverIdx: :hoverSubIndex, activeIdx: :openSubIndex);
		local Int is effSubIdx: if({ isActive }, { :openSubIndex }, { :closingSubIndex });
		if({ effSubIdx >= 0 && effSubIdx < items1:length() }, {
			local MenuEntry is sub: items1:get(index: effSubIdx);
			if({ sub:hasChildren() }, {
				local Float is subAlpha: if({ isActive }, { :subAnim:opacity:current }, { 1.0 });
				if({ subAlpha > 0.001 }, {
					ctx:pushVisual(opacity: subAlpha, offsetX: if({ isActive }, { :subAnim:offsetX:current }, { 0.0 }));
					:paintPopupList(ctx: ctx, rect: :popup2Rect, items: sub:children, hoverIdx: :hoverSub2Index, activeIdx: -1);
					ctx:popVisual();
				});
			});
		});
		ctx:popVisual();
	}

	## Returns `true` when has open overlay.
	replace Function of Boolean is hasOpenOverlay(){
		return :visible && (:overflowOpen || (:openIndex >= 0 && :openIndex < :menus:length()));
	}

	## Processes overlay input [ev] and returns `true` if handled.
	replace Function of Boolean is onOverlayEvent(InputEvent is ev){
		local ParsedEvent is pe: ParsedEvent:from(ev: ev);
		if({ !:visible || (!:overflowOpen && (:openIndex < 0 || :openIndex >= :menus:length())) }, {
			if({ :suppressNextRelease && pe:kind == 2 && pe:isLeftButton() && !pe:pressed }, {
				:suppressNextRelease: false;
				return true;
			});
			return false;
		});
		:updatePopups();
		if({ pe:kind == 4 && pe:pressed && pe:key == KeyCode:ESC }, {
			:close();
			return true;
		});
		if({ pe:kind == 3 }, {
			return true;
		});
		local Array of MenuEntry is items1: :activeList1();
		local Int is pad: :px(pt: :activeTheme:sizes:compactControlPaddingPt * :activeTheme:sizes:uiScaleFactor);

		if({ pe:kind == 1 }, {
			local Int is ti: 0;
			while({ ti < :topRects:length() }, {
				if({ :topRects:get(index: ti):contains(px: pe:x, py: pe:y) }, {
					:hoverTopIndex: ti;
					:hoverOverflow: false;
					if({ :overflowOpen || ti != :openIndex }, {
						:clearClosing();
						:anim:opacity:stop(snapVal: 1.0);
						:anim:offsetY:stop(snapVal: 0.0);
						:overflowOpen: false;
						:openIndex: ti;
						:openSubIndex: -1;
						:hoverSubIndex: -1;
						:hoverSub2Index: -1;
					});
					return true;
				});
				ti: ti + 1;
			});
			if({ :overflowBtnRect:width > 0 && :overflowBtnRect:contains(px: pe:x, py: pe:y) }, {
				:hoverTopIndex: -1;
				:hoverOverflow: true;
				if({ !:overflowOpen }, {
					:clearClosing();
					:anim:opacity:stop(snapVal: 1.0);
					:anim:offsetY:stop(snapVal: 0.0);
					:overflowOpen: true;
					:openIndex: -1;
					:openSubIndex: -1;
					:hoverSubIndex: -1;
					:hoverSub2Index: -1;
				});
				return true;
			});

			local Int is prevSub2: :hoverSub2Index;
			if({ :popup2Rect:width > 0 && :popup2Rect:contains(px: pe:x, py: pe:y) && :openSubIndex >= 0 && :openSubIndex < items1:length() }, {
				local MenuEntry is sub: items1:get(index: :openSubIndex);
				local Int is idx2: :itemIndexAtY(items: sub:children, baseY: :popup2Rect:y + pad, y: pe:y);
				:hoverSub2Index: if({ idx2 >= 0 && idx2 < sub:children:length() && sub:children:get(index: idx2):kind != MenuEntryKind:SEPARATOR }, { idx2 }, { -1 });
				return true;
			});
			:hoverSub2Index: -1;

			local Int is prevSub1: :hoverSubIndex;
			if({ :popup1Rect:contains(px: pe:x, py: pe:y) }, {
				local Int is idx1: :itemIndexAtY(items: items1, baseY: :popup1Rect:y + pad, y: pe:y);
				if({ idx1 >= 0 && idx1 < items1:length() }, {
					local MenuEntry is it1: items1:get(index: idx1);
					if({ it1:kind == MenuEntryKind:SEPARATOR || !it1:enabled }, {
						:hoverSubIndex: -1;
					}, {
						:hoverSubIndex: idx1;
						if({ it1:hasChildren() }, {
							local Boolean is subChanged: :openSubIndex != idx1;
							:openSubIndex: idx1;
							:updatePopups();
							if({ subChanged }, { :startSubOpenAnim(); });
						}, {
							:openSubIndex: -1;
							:updatePopups();
						});
					});
				}, {
					:hoverSubIndex: -1;
				});
				return true;
			}, {
				:hoverSubIndex: -1;
			});
			return prevSub1 != :hoverSubIndex || prevSub2 != :hoverSub2Index;
		});

		if({ pe:kind == 2 && pe:isLeftButton() && !pe:pressed }, {
			if({ :popup2Rect:width > 0 && :popup2Rect:contains(px: pe:x, py: pe:y) && :openSubIndex >= 0 && :openSubIndex < items1:length() }, {
				local MenuEntry is sub: items1:get(index: :openSubIndex);
				local Int is idx2: :itemIndexAtY(items: sub:children, baseY: :popup2Rect:y + pad, y: pe:y);
				if({ idx2 >= 0 && idx2 < sub:children:length() }, {
					local MenuEntry is leaf: sub:children:get(index: idx2);
					if({ leaf:kind != MenuEntryKind:SEPARATOR && leaf:enabled }, {
						:close();
						:activateEntry(entry: leaf, siblings: sub:children);
						return true;
					});
				});
				return true;
			});
			if({ :popup1Rect:contains(px: pe:x, py: pe:y) }, {
				local Int is idx1: :itemIndexAtY(items: items1, baseY: :popup1Rect:y + pad, y: pe:y);
				if({ idx1 >= 0 && idx1 < items1:length() }, {
					local MenuEntry is item1: items1:get(index: idx1);
					if({ item1:kind == MenuEntryKind:SEPARATOR || !item1:enabled }, { return true; });
					if({ item1:hasChildren() }, {
						:openSubIndex: idx1;
						return true;
					});
					:close();
					:activateEntry(entry: item1, siblings: items1);
					return true;
				});
				return true;
			});
		});

		if({ pe:kind == 2 && pe:isLeftButton() && pe:pressed }, {
			local Boolean is inTop: :containsPoint(x: pe:x, y: pe:y);
			local Boolean is inP1: :popup1Rect:contains(px: pe:x, py: pe:y);
			local Boolean is inP2: :popup2Rect:width > 0 && :popup2Rect:contains(px: pe:x, py: pe:y);
			if({ !inTop && !inP1 && !inP2 }, {
				:close();
				:suppressNextRelease: true;
				return true;
			});
		});

		return :popup1Rect:contains(px: pe:x, py: pe:y) || (:popup2Rect:width > 0 && :popup2Rect:contains(px: pe:x, py: pe:y));
	}

	## Handles the handle event callback with [ev].
	replace Function of Boolean is onHandleEvent(InputEvent is ev){
		local ParsedEvent is pe: ParsedEvent:from(ev: ev);
		if({ pe:kind == 1 }, {
			local Int is prevTop: :hoverTopIndex;
			local Boolean is prevOv: :hoverOverflow;
			:hoverTopIndex: -1;
			:hoverOverflow: :overflowBtnRect:width > 0 && :overflowBtnRect:contains(px: pe:x, py: pe:y);
			local Int is i: 0;
			while({ i < :topRects:length() }, {
				if({ :topRects:get(index: i):contains(px: pe:x, py: pe:y) }, {
					:hoverTopIndex: i;
				});
				i: i + 1;
			});
			return :hoverTopIndex != prevTop || :hoverOverflow != prevOv;
		});
		if({ pe:kind == 2 && pe:isLeftButton() && !pe:pressed }, {
			if({ :overflowBtnRect:width > 0 && :overflowBtnRect:contains(px: pe:x, py: pe:y) }, {
				if({ :overflowOpen }, {
					:close();
				}, {
					:overflowOpen: true;
					:openIndex: -1;
					:openSubIndex: -1;
					:hoverSubIndex: -1;
					:hoverSub2Index: -1;
					:updatePopups();
					:startOpenAnim();
				});
				return true;
			});
			local Int is i: 0;
			while({ i < :topRects:length() }, {
				if({ :topRects:get(index: i):contains(px: pe:x, py: pe:y) }, {
					if({ !:overflowOpen && :openIndex == i }, {
						:close();
					}, {
						:overflowOpen: false;
						:openIndex: i;
						:openSubIndex: -1;
						:hoverSubIndex: -1;
						:hoverSub2Index: -1;
						:updatePopups();
						:startOpenAnim();
					});
					return true;
				});
				i: i + 1;
			});
		});
		if({ pe:kind == 4 && pe:pressed }, {
			if({ :handleShortcut(key: pe:key, mods: pe:mods) }, {
				:handledInOnEvent: true;
				return true;
			});
		});
		return false;
	}
}
