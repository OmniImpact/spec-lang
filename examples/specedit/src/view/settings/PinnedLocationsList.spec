#! Package specedit:view:settings
#! Interactive pinned-locations list with drag-and-drop gripper handles and remove buttons.

Class of Node is PinnedLocationsList{
	replace [String] is namespace: ['specedit', 'view', 'settings'];

	merge [[String]] is using: [
		['base', 'sys', as Loops()],
		['base', 'suit', InputEvent],
		['base', 'fabric', [Color, DrawContext]],
		['base', 'suit', EffectConfig],
		['base', 'suit', 'layout', [Node, Size, Constraints, Rect]],
		['base', 'scrap', [Gripper, ParsedEvent]],
		['specedit', 'util', SpecEditNumerics],
		['specedit', 'util', SpecEditStrings],
		['specedit', 'viewmodel', SettingsViewModel]
	];

	SettingsViewModel is vm: SettingsViewModel();
	Int is hoverRow: -1;
	Int is hoverRemoveRow: -1;
	Int is dragFromIdx: -1;
	Int is dragToIdx: -1;

	replace Function is init(SettingsViewModel is vm){
		:vm: vm;
	}

	local Function of Int is fontPx(){
		local Int is px: :px(pt: :activeTheme:sizes:baseTextPt * :activeTheme:sizes:uiScaleFactor);
		return if({ px < SpecEditNumerics:PINNED_MIN_FONT_PX }, { SpecEditNumerics:PINNED_MIN_FONT_PX }, { px });
	}

	local Function of Int is rowHeightPx(){
		local Int is h: :px(pt: (:activeTheme:sizes:baseTextPt + :activeTheme:sizes:controlPaddingPt * 2.0) * :activeTheme:sizes:uiScaleFactor);
		return if({ h < SpecEditNumerics:PINNED_MIN_ROW_PX }, { SpecEditNumerics:PINNED_MIN_ROW_PX }, { h });
	}

	local Function of Int is rowIndexAt(Int is y){
		local Int is count: :vm:pinned:paths:length();
		if({ y < :bounds:y || count <= 0 }, { return -1; });
		local Int is rh: :rowHeightPx();
		local Int is idx: (y - :bounds:y) / rh;
		if({ idx < 0 || idx >= count }, { return -1; });
		return idx;
	}

	local Function of Rect is removeBtnRect(Rect is b, Int is rowIdx){
		local Int is rh: :rowHeightPx();
		local Int is ry: b:y + rowIdx * rh;
		local Int is pad: :px(pt: :activeTheme:sizes:controlPaddingPt * 0.5 * :activeTheme:sizes:uiScaleFactor);
		local Int is btnW: :px(pt: SpecEditNumerics:PINNED_REMOVE_WIDTH_PT * :activeTheme:sizes:uiScaleFactor);
		local Int is btnH: rh - pad;
		if({ btnH < SpecEditNumerics:PINNED_REMOVE_MIN_HEIGHT_PX }, { btnH: SpecEditNumerics:PINNED_REMOVE_MIN_HEIGHT_PX; });
		local Int is bx: b:x + b:width - btnW - pad;
		local Int is by: ry + (rh - btnH) / 2;
		return Rect(x: bx, y: by, width: btnW, height: btnH);
	}

	local Function of Boolean is inRect(Rect is r, Int is x, Int is y){
		return x >= r:x && x < r:x + r:width && y >= r:y && y < r:y + r:height;
	}

	replace Function of Size is onMeasure(Constraints is c){
		local Int is count: :vm:pinned:paths:length();
		local Int is rh: :rowHeightPx();
		local Int is totalH: if({ count > 0 }, { count * rh }, { rh });
		return Size(width: c:clampW(w: c:maxW), height: c:clampH(h: totalH));
	}

	replace Function is onPaint(DrawContext is ctx){
		if({ :bounds:width <= 0 || :bounds:height <= 0 }, { return; });
		local Int is count: :vm:pinned:paths:length();
		local Int is fpx: :fontPx();
		local Int is th: DrawContext:measureHeight(pixelHeight: fpx);
		local Float is uiSf: :activeTheme:sizes:uiScaleFactor;
		local Float is sf: :activeScale:factor * uiSf;
		local Int is linePx: :px(pt: 1.0 * uiSf);
		if({ linePx < 1 }, { linePx: 1; });

		local Color is fgCol: :activeTheme:foreground:background:fill:baseColorA();
		local Int is fg: fgCol:toArgb();
		local Int is muted: fgCol:withAlphaByte(a: 150):toArgb();

		if({ count == 0 }, {
			ctx:drawText(x: :bounds:x, y: :bounds:y + (:bounds:height - th) / 2, text: 'No pinned locations.', color: muted, pixelHeight: fpx);
			return;
		});

		local Int is rh: :rowHeightPx();
		local Int is pad: :px(pt: :activeTheme:sizes:controlPaddingPt * uiSf);
		local Int is gripH: Gripper:shared:gridHeightPx(rows: 3, baseTextPt: :activeTheme:sizes:baseTextPt, scaleFactor: sf);
		local Int is gripW: Gripper:shared:gridWidthPx(cols: 2, baseTextPt: :activeTheme:sizes:baseTextPt, scaleFactor: sf) + pad;
		local Color is bgCol: :activeTheme:surface:background:fill:baseColorA();
		local Int is hoverBg: :activeTheme:effects:hover:applyToColor(c: bgCol):toArgb();
		local Int is activeBg: :activeTheme:effects:active:applyToColor(c: bgCol):toArgb();
		local Int is divCol: fgCol:withAlphaByte(a: 40):toArgb();

		local Int is i: 0;
		Loops:while({ i < count }, {
			local Int is ry: :bounds:y + i * rh;
			local Boolean is isDragged: (i == :dragFromIdx);
			if({ isDragged }, {
				ctx:fillRect(x: :bounds:x, y: ry, w: :bounds:width, h: rh, color: activeBg);
			}, {
			if({ i == :hoverRow }, {
				ctx:fillRect(x: :bounds:x, y: ry, w: :bounds:width, h: rh, color: hoverBg);
			}); });

			local Int is gx: :bounds:x + pad / 2;
			local Int is gy: ry + (rh - gripH) / 2;
			local Int is gCol: if({ isDragged || i == :hoverRow }, { fg }, { muted });
			Gripper:shared:draw(ctx: ctx, x: gx, y: gy, color: gCol, baseTextPt: :activeTheme:sizes:baseTextPt, scaleFactor: sf);

			local Boolean is canRemove: !:vm:pinned:isDefaultAt(index: i);
			local Rect is btnR: :removeBtnRect(b: :bounds, rowIdx: i);
			local String is nm: :vm:pinned:names:get(index: i);
			local String is pp: :vm:pinned:paths:get(index: i);
			local Int is tx: :bounds:x + gripW;
			local Int is maxTextW: if({ canRemove }, { btnR:x - tx - pad }, { (:bounds:x + :bounds:width) - tx - pad });
			if({ maxTextW > 20 }, {
				ctx:setClip(x: tx, y: ry, w: maxTextW, h: rh);
				ctx:drawText(x: tx, y: ry + (rh - th) / 2, text: nm . '  (' . pp . ')', color: fg, pixelHeight: fpx);
				ctx:clearClip();
			});

			if({ canRemove }, {
				local EffectConfig is fx: if({ i == :hoverRemoveRow }, { :activeTheme:effects:hover }, { EffectConfig() });
				:activeTheme:button:render(ctx: ctx, x: btnR:x, y: btnR:y, w: btnR:width, h: btnR:height, scaleFactor: sf, effect: fx);
				local Int is rw: DrawContext:measureWidth(text: SpecEditStrings:BTN_REMOVE, pixelHeight: fpx);
				ctx:drawText(
					x: btnR:x + (btnR:width - rw) / 2,
					y: btnR:y + (btnR:height - th) / 2,
					text: SpecEditStrings:BTN_REMOVE,
					color: fg,
					pixelHeight: fpx
				);
			});

			if({ i + 1 < count && linePx > 0 }, {
				ctx:fillRect(x: :bounds:x, y: ry + rh - linePx, w: :bounds:width, h: linePx, color: divCol);
			});
			i: i + 1;
		});

		if({ :dragFromIdx >= 0 && :dragToIdx >= 0 && :dragToIdx != :dragFromIdx }, {
			local Int is lineY: :bounds:y + :dragToIdx * rh;
			if({ :dragToIdx > :dragFromIdx }, { lineY: lineY + rh - linePx * 2; });
			ctx:fillRect(x: :bounds:x, y: lineY, w: :bounds:width, h: linePx * 2, color: :activeTheme:accent:background:fill:baseColorA():toArgb());
		});
	}

	replace Function of Boolean is onHandleEvent(InputEvent is ev){
		local ParsedEvent is pe: ParsedEvent:from(ev: ev);
		if({ pe:kind == 1 }, {
			if({ :dragFromIdx >= 0 }, {
				local Int is idx: :rowIndexAt(y: pe:y);
				if({ idx >= 0 }, { :dragToIdx: idx; });
				return true;
			});
			local Int is nextRow: :rowIndexAt(y: pe:y);
			if({ !:containsPoint(x: pe:x, y: pe:y) }, { nextRow: -1; });
			local Int is nextRem: -1;
			if({ nextRow >= 0 && !:vm:pinned:isDefaultAt(index: nextRow) }, {
				if({ :inRect(r: :removeBtnRect(b: :bounds, rowIdx: nextRow), x: pe:x, y: pe:y) }, {
					nextRem: nextRow;
				});
			});
			:hoverRow: nextRow;
			:hoverRemoveRow: nextRem;
			return false;
		});
		if({ pe:kind == 2 && pe:isLeftButton() && pe:pressed }, {
			local Int is idx2: :rowIndexAt(y: pe:y);
			if({ idx2 >= 0 }, {
				if({ !:vm:pinned:isDefaultAt(index: idx2) && :inRect(r: :removeBtnRect(b: :bounds, rowIdx: idx2), x: pe:x, y: pe:y) }, {
					:vm:removePinned(index: idx2);
					return true;
				});
				:dragFromIdx: idx2;
				:dragToIdx: idx2;
				return true;
			});
		});
		if({ pe:kind == 2 && pe:isLeftButton() && !pe:pressed && :dragFromIdx >= 0 }, {
			if({ :dragToIdx >= 0 && :dragToIdx != :dragFromIdx }, {
				:vm:movePinned(fromIdx: :dragFromIdx, toIdx: :dragToIdx);
			});
			:dragFromIdx: -1;
			:dragToIdx: -1;
			return true;
		});
		return false;
	}
}
