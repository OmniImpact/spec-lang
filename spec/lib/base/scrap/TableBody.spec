#! Package base:scrap
#! Scrollable row body node used inside [TableView] (wrapped in a [ScrollView] below the sticky header).

Class of SewNode is TableBody{
	replace [String] is namespace: ['base', 'scrap'];

	replace [[String]] is using: [
		['base', 'sys', as Conditional()],
		['base', 'sys', Time],
		['base', 'struct', Array],
		['base', 'fabric', Theme],
		['base', 'fabric', FillStyle],
		['base', 'fabric', DrawContext],
		['base', 'sew', SewNode],
		['base', 'sew', CursorShape],
		['base', 'sew', Size],
		['base', 'sew', Rect],
		['base', 'sew', Constraints]
	];

	Array of String is columns: Array();
	Array of Int is colWidthsPx: Array();
	Array of Array of String is rows: Array();
	Array of Array of SewNode is cellWidgets: Array();
	Array of Array of Boolean is hasCellWidget: Array();
	Int is rowHeight: 24;
	Int is selectedIndex: -1;
	Int is hoverRow: -1;
	String is emptyText: '';
	Int is lastClickRow: -1;
	Int is lastClickMs: 0;
	Time is clickClock: Time();

	Function is onRowClick: local Function(Int is _idx, Int is _mods, Boolean is _isDouble){};

	replace Function is init(
		Function is onRowClick: local Function(Int is _idx, Int is _mods, Boolean is _isDouble){}
	){
		:onRowClick: onRowClick;
	}

	local Function of Boolean is hasWidgetAt(Int is row, Int is col){
		if({ row < 0 || row >= hasCellWidget:length() }, { return false; });
		local Array of Boolean is hb: hasCellWidget:get(index: row);
		if({ col < 0 || col >= hb:length() }, { return false; });
		return hb:get(index: col);
	}

	local Function of SewNode is widgetAt(Int is row, Int is col){
		return cellWidgets:get(index: row):get(index: col);
	}

	Function of Int is rowAtPoint(Int is x, Int is y){
		local Rect is b: bounds();
		if({ x < b:x || x >= b:x + b:width || y < b:y || y >= b:y + b:height || rowHeight <= 0 }, { return -1; });
		local Int is idx: (y - b:y) / rowHeight;
		if({ idx < 0 || idx >= rows:length() }, { return -1; });
		return idx;
	}

	replace Function of Size is measure(Constraints is c){
		local Int is totalW: 0;
		local Int is i: 0;
		while({ i < colWidthsPx:length() }, {
			totalW: totalW + colWidthsPx:get(index: i);
			i: i + 1;
		});
		if({ c:maxW < 100000 && c:maxW > totalW }, { totalW: c:maxW; });
		local Int is totalH: rows:length() * rowHeight;
		if({ totalH < rowHeight }, { totalH: rowHeight; });
		desiredSize: Size(width: c:clampW(w: totalW), height: c:clampH(h: totalH));
		return desiredSize;
	}

	replace Function is paint(DrawContext is ctx){
		local Rect is b: bounds();
		if({ b:width <= 0 || b:height <= 0 }, { return; });
		local Int is divPx: activeTheme:dividerPx(scaleFactor: activeScale:factor);
		local Int is fontPx: activeScale:px(pt: activeTheme:baseTextPt);
		local Int is padX: activeScale:px(pt: activeTheme:paddingPt);
		local Int is rh: rowHeight;
		local Int is n: rows:length();

		if({ n == 0 && emptyText != '' }, {
			local Int is ew: ctx:measureTextWidth(text: emptyText, pixelHeight: fontPx);
			ctx:drawText(
				x: b:x + (b:width - ew) / 2,
				y: b:y + (b:height - fontPx) / 2,
				text: emptyText,
				color: activeTheme:textMuted,
				pixelHeight: fontPx
			);
			return;
		});

		local Int is ri: 0;
		while({ ri < n }, {
			local Int is ry: b:y + ri * rh;
			local Boolean is isSel: ri == selectedIndex;
			local Boolean is isHov: ri == hoverRow;
			if({ isSel || isHov }, {
				local FillStyle is rowFill: activeTheme:resolveButtonFill(
					enabled: true, selected: isSel, hovered: isHov, focused: false
				);
				ctx:drawStyledBoxFill(
					x: b:x, y: ry, w: b:width, h: rh,
					fill: rowFill, borderColor: 0, thickness: 0, radius: 0,
					style: activeTheme:buttonBorderStyle
				);
			});

			local Array of String is r: rows:get(index: ri);
			local Int is cellX: b:x;
			local Int is cj: 0;
			while({ cj < columns:length() }, {
				local Int is cw: if({ cj < colWidthsPx:length() }, { colWidthsPx:get(index: cj) }, { activeScale:px(pt: 110.0) });
				if({ :hasWidgetAt(row: ri, col: cj) }, {
					local SewNode is cwgt: :widgetAt(row: ri, col: cj);
					local Int is maxW: if({ cw > 6 }, { cw - 6 }, { cw });
					local Int is maxH: if({ rh > 2 }, { rh - 2 }, { rh });
					cwgt:applyTheme(theme: activeTheme);
					cwgt:setScale(scale: activeScale);
					local Size is csz: cwgt:measure(c: Constraints(minW: maxW, maxW: maxW, minH: 0, maxH: maxH));
					local Int is ww: maxW;
					local Int is wh: if({ csz:height < maxH }, { csz:height }, { maxH });
					local Int is wx: cellX + 3;
					local Int is wy: ry + (rh - wh) / 2;
					cwgt:arrange(bounds: Rect(x: wx, y: wy, width: ww, height: wh));
					ctx:setClip(x: cellX, y: ry, w: cw, h: rh);
					cwgt:paint(ctx: ctx);
					ctx:clearClip();
				}, {
					local String is cellText: if({ cj < r:length() }, { r:get(index: cj) }, { '' });
					ctx:setClip(x: cellX, y: ry, w: cw, h: rh);
					ctx:drawText(
						x: cellX + padX / 2,
						y: ry + (rh - fontPx) / 2,
						text: cellText,
						color: if({ isSel }, { activeTheme:textPrimary }, { activeTheme:textMuted }),
						pixelHeight: fontPx,
						bold: isSel,
						italic: false,
						mono: false
					);
					ctx:clearClip();
				});
				if({ divPx > 0 && cj + 1 < columns:length() }, {
					ctx:drawDivider(
						x: cellX + cw - divPx, y: ry, w: divPx, h: rh,
						color: activeTheme:dividerColorArgb(), thickness: divPx, style: activeTheme:dividerStyle
					);
				});
				cellX: cellX + cw;
				cj: cj + 1;
			});
			if({ divPx > 0 && ri + 1 < n }, {
				ctx:drawDivider(
					x: b:x, y: ry + rh - divPx, w: b:width, h: divPx,
					color: activeTheme:dividerColorArgb(), thickness: divPx, style: activeTheme:dividerStyle
				);
			});
			ri: ri + 1;
		});
	}

	replace Function of Boolean is onPointerMove(Int is x, Int is y){
		local Int is nextRow: :rowAtPoint(x: x, y: y);
		if({ nextRow != hoverRow }, {
			:hoverRow: nextRow;
			invalidate();
		});
		local Int is wi: 0;
		while({ wi < cellWidgets:length() }, {
			local Array of SewNode is rw: cellWidgets:get(index: wi);
			local Int is wj: 0;
			while({ wj < rw:length() }, {
				if({ :hasWidgetAt(row: wi, col: wj) }, {
					rw:get(index: wj):onPointerMove(x: x, y: y);
				});
				wj: wj + 1;
			});
			wi: wi + 1;
		});
		return nextRow >= 0;
	}

	replace Function is clearHover(){
		if({ hoverRow != -1 }, {
			:hoverRow: -1;
			invalidate();
		});
	}

	replace Function of Boolean is onPointerClickMod(Int is x, Int is y, Int is mods: 0){
		local Int is rIdx: :rowAtPoint(x: x, y: y);
		if({ rIdx < 0 }, { return false; });
		local Int is nowMs: clickClock:monotonicMs();
		local Boolean is isDouble: (rIdx == lastClickRow) && ((nowMs - lastClickMs) <= 450);
		:lastClickRow: rIdx;
		:lastClickMs: nowMs;
		:selectedIndex: rIdx;
		local Function is cb: onRowClick;
		cb(rIdx, mods, isDouble);
		invalidate();
		return true;
	}

	replace Function of CursorShape is cursorAt(Int is x, Int is y){
		if({ :rowAtPoint(x: x, y: y) >= 0 }, { return CursorShape:POINTER; });
		return CursorShape:DEFAULT;
	}
}
