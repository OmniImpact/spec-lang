#! Package base:scrap
#! Horizontal tab bar (`SewNode`) with min/max tab widths, optional close ('X') buttons, and right-click support.

Class of SewNode is TabBar{
	replace [String] is namespace: ['base', 'scrap', 'tab'];

	merge [[String]] is using: [
		['base', 'sew', SewNode],
		['base', 'sew', DockSide],
		['base', 'fabric', [FillStyle, AnimTrack]],
		['base', 'fabric', 'svg', SvgRenderer],
		['base', 'scrap', DragDropState],
		['base', 'scrap', Gripper],
		['base', 'scrap', 'tab', TabAlign],
		['base', 'scrap', 'tab', TabItemConfig]
	];

	held String is ICON_CLOSE_SVG: "<svg viewBox=\"0 0 16 16\"><path d=\"M4.5 4.5L11.5 11.5M11.5 4.5L4.5 11.5\" fill=\"none\" stroke=\"#ffffff\" stroke-width=\"1.7\" stroke-linecap=\"round\"/></svg>";

	Array of TabItemConfig is tabs: Array();
	Array of AnimTrack is tabOffsets: Array();
	Int is activeIndex: 0;
	Float is heightPt: 0.0;
	Float is outerPadPt: -1.0;
	DockSide is dockSide: DockSide:TOP;
	TabAlign is tabAlign: TabAlign:LEFT;
	Float is minTabWidthPt: 0.0;
	Float is maxTabWidthPt: 0.0;
	Boolean is showCloseButton: true;
	Boolean is reorderable: true;
	Function is onSelectTab: local Function(Int is _idx){};
	Function is onCloseTab: local Function(Int is _idx){};
	Function is onRightClickTab: local Function(Int is _idx, Int is _x, Int is _y){};
	Function is onReorderTab: local Function(Int is _fromIdx, Int is _toIdx){};

	Int is hoverTabIdx: -1;
	Int is hoverCloseIdx: -1;
	Int is dragTabIdx: -1;
	Int is dragTargetIdx: -1;
	Int is dragStartX: 0;
	Boolean is draggingTab: false;
	Boolean is suppressNextClick: false;

	replace Function is init(
		Array of TabItemConfig is tabs: Array(),
		Int is activeIndex: 0,
		Float is heightPt: 0.0,
		Float is outerPadPt: -1.0,
		DockSide is dockSide: DockSide:TOP,
		TabAlign is tabAlign: TabAlign:LEFT,
		Float is minTabWidthPt: 0.0,
		Float is maxTabWidthPt: 0.0,
		Boolean is showCloseButton: true,
		Boolean is reorderable: true,
		Function is onSelectTab: local Function(Int is _idx){},
		Function is onCloseTab: local Function(Int is _idx){},
		Function is onRightClickTab: local Function(Int is _idx, Int is _x, Int is _y){},
		Function is onReorderTab: local Function(Int is _fromIdx, Int is _toIdx){}
	){
		:tabs: tabs;
		:activeIndex: activeIndex;
		:heightPt: heightPt;
		:outerPadPt: outerPadPt;
		:dockSide: dockSide;
		:tabAlign: tabAlign;
		:minTabWidthPt: minTabWidthPt;
		:maxTabWidthPt: maxTabWidthPt;
		:showCloseButton: showCloseButton;
		:reorderable: reorderable;
		:onSelectTab: onSelectTab;
		:onCloseTab: onCloseTab;
		:onRightClickTab: onRightClickTab;
		:onReorderTab: onReorderTab;
		hoverTabIdx: -1;
		hoverCloseIdx: -1;
		dragTabIdx: -1;
		dragTargetIdx: -1;
		dragStartX: 0;
		draggingTab: false;
		suppressNextClick: false;
	}

	## Replaces the visible tab list and active index, triggering a redraw.
	Function is setTabs(Array of TabItemConfig is tabs, Int is activeIndex){
		:tabs: tabs;
		:activeIndex: activeIndex;
		hoverTabIdx: -1;
		hoverCloseIdx: -1;
		invalidate();
	}

	## Selects tab [index] if in range and triggers a redraw.
	Function is selectTab(Int is index){
		if({ index < 0 || index >= tabs:length() }, { return; });
		if({ activeIndex != index }, {
			:activeIndex: index;
			invalidate();
		});
	}

	## Appends [tab] to the tab list, optionally activating it, and triggers a redraw.
	Function is addTab(TabItemConfig is tab, Boolean is activate: false){
		tabs:add(item: tab);
		if({ activate || activeIndex < 0 }, {
			:activeIndex: tabs:length() - 1;
		});
		invalidate();
	}

	## Removes tab at [index], clamping [activeIndex] cleanly, and triggers a redraw.
	Function is removeTab(Int is index){
		local Int is n: tabs:length();
		if({ index < 0 || index >= n }, { return; });
		local Array of TabItemConfig is next: Array();
		local Int is i: 0;
		while({ i < n }, {
			if({ i != index }, { next:add(item: tabs:get(index: i)); });
			i: i + 1;
		});
		local Int is nextActive: activeIndex;
		if({ next:length() == 0 }, {
			nextActive: -1;
		}, {
			if({ nextActive >= next:length() }, { nextActive: next:length() - 1; });
			if({ nextActive > index }, { nextActive: nextActive - 1; });
		});
		:setTabs(tabs: next, activeIndex: nextActive);
	}


	local Function of Int is tabWidthPx(Int is totalW){
		local Int is count: tabs:length();
		if({ count <= 0 }, { return 0; });
		local Int is minW: activeScale:px(pt: if({ minTabWidthPt > 0.0 }, { minTabWidthPt }, { activeTheme:tabMinWidthPt }));
		local Int is maxW: activeScale:px(pt: if({ maxTabWidthPt > 0.0 }, { maxTabWidthPt }, { activeTheme:tabMaxWidthPt }));
		local Int is w: totalW / count;
		if({ w > maxW }, { w: maxW; });
		if({ w < minW }, { w: minW; });
		return w;
	}

	local Function of Int is tabsStartX(Rect is area, Int is tw){
		local Int is count: tabs:length();
		if({ count <= 0 || tw <= 0 }, { return area:x; });
		local Int is totalW: count * tw;
		if({ totalW >= area:width }, { return area:x; });
		if({ tabAlign == TabAlign:RIGHT }, { return area:x + area:width - totalW; });
		if({ tabAlign == TabAlign:CENTER }, { return area:x + (area:width - totalW) / 2; });
		return area:x;
	}

	local Function of Int is closeBoxSizePx(){
		return activeScale:px(pt: activeTheme:iconSizePt * 1.15);
	}

	local Function of Int is outerPadPx(){
		local Float is pt: if({ outerPadPt >= 0.0 }, { outerPadPt }, { activeTheme:paddingSmallPt });
		local Int is p: activeScale:px(pt: pt);
		return if({ p < 1 }, { 1 }, { p });
	}

	local Function of Rect is tabsAreaRect(Rect is b){
		local Int is p: :outerPadPx();
		local Int is h: if({ b:height > p }, { b:height - p }, { b:height });
		local Int is w: if({ b:width > p }, { b:width - p }, { b:width });
		return match(on: dockSide, when: [
			BOTTOM: { Rect(x: b:x, y: b:y, width: b:width, height: h) },
			LEFT:   { Rect(x: b:x + p, y: b:y, width: w, height: b:height) },
			RIGHT:  { Rect(x: b:x, y: b:y, width: w, height: b:height) },
			else:   { Rect(x: b:x, y: b:y + p, width: b:width, height: h) }
		]);
	}

	local Function of Boolean is pointInCloseBtn(Int is x, Int is y, Int is tabX, Int is tabW, Rect is area){
		if({ !showCloseButton }, { return false; });
		local Int is cs: :closeBoxSizePx();
		local Int is padR: activeScale:px(pt: activeTheme:paddingSmallPt * 2.0);
		local Int is cx: tabX + tabW - padR - cs;
		local Int is cy: area:y + (area:height - cs) / 2;
		local Int is hitPad: activeScale:px(pt: 2.0);
		if({ hitPad < 2 }, { hitPad: 2; });
		return x >= cx - hitPad && x < cx + cs + hitPad && y >= cy - hitPad && y < cy + cs + hitPad;
	}

	local Function of String is fitLabel(String is label, Int is maxTextW, Int is fpx){
		if({ maxTextW <= 0 || label == '' }, { return ''; });
		if({ DrawContext:measureWidth(text: label, pixelHeight: fpx) <= maxTextW }, {
			return label;
		});
		local Int is ellW: DrawContext:measureWidth(text: '...', pixelHeight: fpx);
		local Int is target: maxTextW - ellW;
		if({ target <= 0 }, { return '...'; });
		local Int is endIdx: label:length() - 1;
		while({ endIdx > 0 && DrawContext:measureWidth(text: label:substring(start: 0, end: endIdx), pixelHeight: fpx) > target }, {
			endIdx: endIdx - 1;
		});
		return label:substring(start: 0, end: endIdx) . '...';
	}

	replace Function of Size is measure(Constraints is c){
		local Int is hPx: activeScale:px(pt: if({ heightPt > 0.0 }, { heightPt }, { activeTheme:tabBarHeightPt }));
		desiredSize: Size(width: c:maxW, height: c:clampH(h: hPx));
		return desiredSize;
	}

	replace Function of Boolean is onPointerMove(Int is x, Int is y){
		local Rect is area: :tabsAreaRect(b: bounds());
		local Int is nextTab: -1;
		local Int is nextClose: -1;
		if({ x >= area:x && x < area:x + area:width && y >= area:y && y < area:y + area:height && tabs:length() > 0 }, {
			local Int is tw: :tabWidthPx(totalW: area:width);
			if({ tw > 0 }, {
				local Int is startX: :tabsStartX(area: area, tw: tw);
				if({ x >= startX }, {
					local Int is idx: (x - startX) / tw;
					if({ idx >= 0 && idx < tabs:length() }, {
						nextTab: idx;
						local TabItemConfig is t: tabs:get(index: idx);
						if({ showCloseButton && t:closable }, {
							if({ :pointInCloseBtn(x: x, y: y, tabX: startX + idx * tw, tabW: tw, area: area) }, {
								nextClose: idx;
							});
						});
					});
				});
			});
		});
		if({ nextTab != hoverTabIdx || nextClose != hoverCloseIdx }, {
			hoverTabIdx: nextTab;
			hoverCloseIdx: nextClose;
			return true;
		});
		return false;
	}

	replace Function is clearHover(){
		if({ hoverTabIdx >= 0 || hoverCloseIdx >= 0 }, {
			hoverTabIdx: -1;
			hoverCloseIdx: -1;
			invalidate();
		});
	}

	local Function is moveTabItem(Int is fromIdx, Int is toIdx){
		local Int is n: tabs:length();
		if({ fromIdx < 0 || fromIdx >= n || toIdx < 0 || toIdx >= n || fromIdx == toIdx }, { return; });
		local TabItemConfig is moved: tabs:get(index: fromIdx);
		local Array of TabItemConfig is next: Array();
		local Int is i: 0;
		while({ i < n }, {
			if({ i == toIdx && toIdx < fromIdx }, { next:add(item: moved); });
			if({ i != fromIdx }, { next:add(item: tabs:get(index: i)); });
			if({ i == toIdx && toIdx > fromIdx }, { next:add(item: moved); });
			i: i + 1;
		});
		:tabs: next;
		if({ activeIndex == fromIdx }, {
			:activeIndex: toIdx;
		}, {
		if({ fromIdx < activeIndex && activeIndex <= toIdx }, {
			:activeIndex: activeIndex - 1;
		}, {
		if({ toIdx <= activeIndex && activeIndex < fromIdx }, {
			:activeIndex: activeIndex + 1;
		}); }); });
		:hoverTabIdx: toIdx;
		local Int is tw: :tabWidthPx(totalW: :tabsAreaRect(b: bounds()):width);
		local Array of AnimTrack is nextOffs: Array();
		local Int is ai: 0;
		while({ ai < n }, {
			local AnimTrack is tr: AnimTrack();
			local Int is oldPos: ai;
			if({ ai == toIdx }, {
				oldPos: fromIdx;
			}, {
				if({ fromIdx < toIdx && ai >= fromIdx && ai < toIdx }, {
					oldPos: ai + 1;
				}, {
					if({ fromIdx > toIdx && ai > toIdx && ai <= fromIdx }, {
						oldPos: ai - 1;
					});
				});
			});
			local Float is dx: ((oldPos - ai) * tw) as Float;
			if({ dx != 0.0 }, {
				tr:animate(startVal: dx, endVal: 0.0, durationMs: 180);
			});
			nextOffs:add(item: tr);
			ai: ai + 1;
		});
		:tabOffsets: nextOffs;
		local Function is rcb: onReorderTab;
		rcb(fromIdx, toIdx);
		invalidate();
	}

	replace Function of Boolean is tick(Int is nowMs){
		local Boolean is changed: :stepAnim(nowMs: nowMs);
		local Int is i: 0;
		while({ i < tabOffsets:length() }, {
			if({ tabOffsets:get(index: i):step(nowMs: nowMs) }, { changed: true; });
			i: i + 1;
		});
		return changed;
	}

	replace Function of Boolean is onPointerDrag(Int is x, Int is y, Int is mods: 0){
		if({ !reorderable || tabs:length() <= 1 }, { return false; });
		local Rect is area: :tabsAreaRect(b: bounds());
		local Int is tw: :tabWidthPx(totalW: area:width);
		if({ tw <= 0 }, { return false; });
		local Int is startX: :tabsStartX(area: area, tw: tw);
		if({ dragTabIdx < 0 }, {
			if({ x < startX || x >= area:x + area:width || y < area:y || y >= area:y + area:height }, { return false; });
			local Int is idx: (x - startX) / tw;
			if({ idx < 0 || idx >= tabs:length() }, { return false; });
			local TabItemConfig is t: tabs:get(index: idx);
			if({ showCloseButton && t:closable && :pointInCloseBtn(x: x, y: y, tabX: startX + idx * tw, tabW: tw, area: area) }, {
				return false;
			});
			:dragTabIdx: idx;
			:dragTargetIdx: idx;
			:dragStartX: x;
			:draggingTab: false;
			return true;
		});
		if({ !draggingTab }, {
			local Int is thresh: activeScale:px(pt: 4.0);
			if({ thresh < 3 }, { thresh: 3; });
			local Int is dx: if({ x >= dragStartX }, { x - dragStartX }, { dragStartX - x });
			if({ dx >= thresh }, {
				:draggingTab: true;
				:suppressNextClick: true;
				local TabItemConfig is dt: tabs:get(index: dragTabIdx);
				DragDropState:shared:beginDrag(payload: '', label: dt:label, x: x, y: y);
			});
		});
		if({ draggingTab }, {
			DragDropState:shared:updatePointer(x: x, y: y);
			local Int is slot: (x - startX + tw / 2) / tw;
			if({ x < startX }, { slot: 0; });
			if({ slot < 0 }, { slot: 0; });
			if({ slot > tabs:length() }, { slot: tabs:length(); });
			if({ slot != dragTargetIdx }, {
				:dragTargetIdx: slot;
				invalidate();
			});
		});
		return true;
	}

	replace Function of Boolean is onPointerUp(Int is x, Int is y){
		if({ dragTabIdx >= 0 }, {
			local Int is fromI: dragTabIdx;
			local Int is slot: dragTargetIdx;
			local Boolean is wasDragging: draggingTab;
			:dragTabIdx: -1;
			:dragTargetIdx: -1;
			:draggingTab: false;
			DragDropState:shared:finishDrag();
			if({ wasDragging && slot >= 0 && slot <= tabs:length() }, {
				local Int is toI: if({ slot > fromI }, { slot - 1 }, { slot });
				if({ toI != fromI && toI >= 0 && toI < tabs:length() }, {
					:moveTabItem(fromIdx: fromI, toIdx: toI);
				});
			});
			invalidate();
			return true;
		});
		return false;
	}

	replace Function of Boolean is onPointerClickMod(Int is x, Int is y, Int is mods: 0){
		if({ suppressNextClick }, {
			:suppressNextClick: false;
			return true;
		});
		local Rect is area: :tabsAreaRect(b: bounds());
		if({ x < area:x || x >= area:x + area:width || y < area:y || y >= area:y + area:height || tabs:length() == 0 }, { return false; });
		local Int is tw: :tabWidthPx(totalW: area:width);
		if({ tw <= 0 }, { return false; });
		local Int is startX: :tabsStartX(area: area, tw: tw);
		if({ x < startX }, { return false; });
		local Int is idx: (x - startX) / tw;
		if({ idx < 0 || idx >= tabs:length() }, { return false; });
		local TabItemConfig is t: tabs:get(index: idx);
		if({ showCloseButton && t:closable && :pointInCloseBtn(x: x, y: y, tabX: startX + idx * tw, tabW: tw, area: area) }, {
			local Function is ccb: onCloseTab;
			ccb(idx);
			return true;
		});
		local Function is scb: onSelectTab;
		scb(idx);
		return true;
	}

	replace Function of Boolean is onRightClickMod(Int is x, Int is y, Int is mods: 0){
		local Rect is area: :tabsAreaRect(b: bounds());
		if({ x < area:x || x >= area:x + area:width || y < area:y || y >= area:y + area:height || tabs:length() == 0 }, { return false; });
		local Int is tw: :tabWidthPx(totalW: area:width);
		if({ tw <= 0 }, { return false; });
		local Int is startX: :tabsStartX(area: area, tw: tw);
		if({ x < startX }, { return false; });
		local Int is idx: (x - startX) / tw;
		if({ idx < 0 || idx >= tabs:length() }, { return false; });
		local Function is rcb: onRightClickTab;
		rcb(idx, x, y);
		return true;
	}

	replace Function is paint(DrawContext is ctx){
		local Rect is b: bounds();
		if({ b:width <= 0 || b:height <= 0 }, { return; });

		local Int is divPx: activeTheme:dividerPx(scaleFactor: activeScale:factor);
		local Int is btnPx: activeTheme:buttonBorderPx(scaleFactor: activeScale:factor);
		local Int is btnRad: activeScale:px(pt: activeTheme:buttonCornerRadiusPt);
		ctx:fillRect(x: b:x, y: b:y, w: b:width, h: b:height, color: activeTheme:tabBarBg);

		local Int is count: tabs:length();
		if({ count > 0 }, {
			local Rect is area: :tabsAreaRect(b: b);
			local Int is tw: :tabWidthPx(totalW: area:width);
			local Int is startX: :tabsStartX(area: area, tw: tw);
			local Int is fpx: activeScale:px(pt: activeTheme:baseTextPt);
			local Int is th: ctx:measureTextHeight(pixelHeight: fpx);
			local Int is padL: activeScale:px(pt: activeTheme:paddingPt * 1.5);
			local Int is padR: activeScale:px(pt: activeTheme:paddingSmallPt * 2.0);
			local Int is cs: :closeBoxSizePx();
			local Boolean is showGrip: reorderable && count > 1;
			local Int is gripH: Gripper:shared:gridHeightPx(rows: 3);
			local Int is gripW: if({ showGrip }, { Gripper:shared:gridWidthPx(cols: 2) + activeScale:px(pt: 6.0) }, { 0 });

			local Boolean is hasTabAnim: tabOffsets:length() == count;
			ctx:setClip(x: area:x, y: area:y, w: area:width, h: area:height);
			local Int is i: 0;
			while({ i < count }, {
				local Int is offX: if({ hasTabAnim }, {
					local AnimTrack is tr: tabOffsets:get(index: i);
					tr:current as Int
				}, { 0 });
				local Int is tx: startX + i * tw + offX;
				if({ tx < area:x + area:width && tx + tw > area:x }, {
					local TabItemConfig is tab: tabs:get(index: i);
					local Boolean is isActive: i == activeIndex;
					local Boolean is isHov: hoverTabIdx == i || (draggingTab && dragTabIdx == i);
					local FillStyle is tabFill: activeTheme:resolveTabFill(active: isActive, hovered: isHov);
					local Int is ty0: if({ dockSide == DockSide:BOTTOM && !isActive }, { area:y + divPx }, { area:y });
					local Int is fillH: area:height - (if({ dockSide != DockSide:BOTTOM }, { divPx }, { 0 }));
					if({ fillH > 0 }, {
						ctx:setClip(x: tx, y: ty0, w: tw, h: fillH);
						ctx:fillRoundRectStyled(x: tx, y: ty0, w: tw, h: fillH + btnRad, radius: btnRad, fill: tabFill);
						ctx:clearClip();
					});

					local Int is tcol: if({ isActive }, { activeTheme:textPrimary }, { activeTheme:textMuted });
					if({ showGrip }, {
						local Int is gx: tx + padL / 2;
						local Int is gy: area:y + (area:height - gripH) / 2;
						local Int is gcol: if({ isActive || isHov }, { activeTheme:textPrimary }, { activeTheme:textMuted });
						Gripper:shared:draw(ctx: ctx, x: gx, y: gy, color: gcol);
					});

					local Int is textStartX: tx + padL + gripW;
					local Int is closeReserve: if({ showCloseButton && tab:closable }, { cs + padR * 2 }, { padR });
					local String is rawTitle: if({ tab:dirty }, { String:fromCodePoint(code: 8226) . ' ' . tab:label }, { tab:label });
					local String is disp: :fitLabel(label: rawTitle, maxTextW: tw - padL - gripW - closeReserve, fpx: fpx);
					local Int is ty: area:y + (area:height - th) / 2;
					ctx:drawText(x: textStartX, y: ty, text: disp, color: tcol, pixelHeight: fpx);

					if({ showCloseButton && tab:closable }, {
						local Int is cx: tx + tw - padR - cs;
						local Int is cy: area:y + (area:height - cs) / 2;
						if({ hoverCloseIdx == i }, {
							local FillStyle is closeFill: activeTheme:resolveButtonFill(enabled: true, selected: false, hovered: true);
							ctx:drawStyledBoxFill(
								x: cx, y: cy, w: cs, h: cs,
								fill: closeFill, borderColor: activeTheme:buttonBorderColorArgb(),
								thickness: btnPx, radius: btnRad, style: activeTheme:buttonBorderStyle
							);
						});
						local Int is iconSz: (cs * 7) / 10;
						if({ iconSz < 6 }, { iconSz: 6; });
						SvgRenderer:shared:draw(
							ctx: ctx, svgSrc: TabBar:ICON_CLOSE_SVG,
							x: cx + (cs - iconSz) / 2, y: cy + (cs - iconSz) / 2, widthPx: iconSz, heightPx: iconSz,
							tintColor: tcol, useTint: true
						);
					});
				});
				i: i + 1;
			});
			if({ divPx > 0 }, {
				if({ tabAlign == TabAlign:RIGHT || tabAlign == TabAlign:CENTER }, {
					ctx:drawDivider(x: startX, y: area:y, w: divPx, h: area:height, color: activeTheme:dividerColorArgb(), thickness: divPx, style: activeTheme:dividerStyle);
				});
				local Int is di: 1;
				while({ di < count }, {
					ctx:drawDivider(x: startX + di * tw, y: area:y, w: divPx, h: area:height, color: activeTheme:dividerColorArgb(), thickness: divPx, style: activeTheme:dividerStyle);
					di: di + 1;
				});
				if({ tabAlign == TabAlign:LEFT || tabAlign == TabAlign:CENTER }, {
					local Int is endX: startX + count * tw - divPx;
					if({ endX < area:x + area:width }, {
						ctx:drawDivider(x: endX, y: area:y, w: divPx, h: area:height, color: activeTheme:dividerColorArgb(), thickness: divPx, style: activeTheme:dividerStyle);
					});
				});
			});
			if({ reorderable && draggingTab && dragTargetIdx >= 0 && dragTargetIdx <= count }, {
				local Int is lineW: activeScale:px(pt: 3.0);
				if({ lineW < 3 }, { lineW: 3; });
				local Int is divX: startX + dragTargetIdx * tw - lineW / 2;
				if({ divX < area:x }, { divX: area:x; });
				if({ divX + lineW > area:x + area:width }, { divX: area:x + area:width - lineW; });
				ctx:fillRect(x: divX, y: area:y, w: lineW, h: area:height, color: activeTheme:textAccent);
			});
			ctx:clearClip();
		});
		if({ divPx > 0 }, {
			if({ dockSide == DockSide:BOTTOM }, {
				ctx:drawDivider(x: b:x, y: b:y, w: b:width, h: divPx, color: activeTheme:dividerColorArgb(), thickness: divPx, style: activeTheme:dividerStyle);
			}, {
				ctx:drawDivider(x: b:x, y: b:y + b:height - divPx, w: b:width, h: divPx, color: activeTheme:dividerColorArgb(), thickness: divPx, style: activeTheme:dividerStyle);
			});
		});
	}

	replace Function of String is tooltipAt(Int is x, Int is y){
		local Rect is area: :tabsAreaRect(b: bounds());
		if({ x < area:x || x >= area:x + area:width || y < area:y || y >= area:y + area:height }, { return ''; });
		if({ hoverCloseIdx >= 0 }, { return 'Close tab'; });
		if({ hoverTabIdx >= 0 && hoverTabIdx < tabs:length() }, {
			return tabs:get(index: hoverTabIdx):label;
		});
		return '';
	}

	replace Function of CursorShape is cursorAt(Int is x, Int is y){
		if({ draggingTab }, { return CursorShape:POINTER; });
		local Rect is area: :tabsAreaRect(b: bounds());
		if({ x >= area:x && x < area:x + area:width && y >= area:y && y < area:y + area:height && hoverTabIdx >= 0 }, {
			return CursorShape:POINTER;
		});
		return CursorShape:DEFAULT;
	}
}
