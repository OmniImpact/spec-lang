#! Package base:scrap
#! Scrollable row body node used inside [TableView] (wrapped in a [ScrollView] below the sticky header).

Class of SewNode is TableBody{
	replace [String] is namespace: ['base', 'scrap'];

	merge [[String]] is using: [
		['base', 'sys', Time],
		['base', 'fabric', [DrawContext, FillStyle]],
		['base', 'sew', SewNode]
	];

	Array of String is columns: Array();
	Array of Int is colWidthsPx: Array();
	Array of Array of String is rows: Array();
	Array of Array of SewNode is cellWidgets: Array();
	Array of Array of Boolean is hasCellWidget: Array();
	Int is rowHeight: 24;
	Int is maxCellLines: 1;
	Array of Int is rowHeightsPx: Array();
	Array of Int is rowYsPx: Array();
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

	local Function of String is ellipsizeLine(String is s, Int is maxPx, Int is fpx){
		if({ s == '' || maxPx <= 0 }, { return ''; });
		if({ DrawContext:measureWidth(text: s, pixelHeight: fpx) <= maxPx }, { return s; });
		local Int is ellW: DrawContext:measureWidth(text: '...', pixelHeight: fpx);
		if({ maxPx < ellW }, { return ''; });
		local Int is target: maxPx - ellW;
		local Int is lo: 0;
		local Int is hi: s:length();
		local Int is best: 0;
		while({ lo <= hi }, {
			local Int is mid: lo + (hi - lo) / 2;
			local Int is w: DrawContext:measureWidth(text: s:substring(start: 0, end: mid), pixelHeight: fpx);
			if({ w <= target }, {
				best: mid;
				lo: mid + 1;
			}, {
				hi: mid - 1;
			});
		});
		return s:substring(start: 0, end: best) . '...';
	}

	local Function of String is flattenNewlines(String is s){
		local Int is p: s:indexOf(search: "\n");
		if({ p < 0 }, { return s; });
		local String is out: '';
		local String is rem: s;
		while({ p >= 0 }, {
			out: out . rem:substring(start: 0, end: p) . ' ';
			rem: rem:substring(start: p + 1, end: rem:length());
			p: rem:indexOf(search: "\n");
		});
		return out . rem;
	}

	local Function of Array of String is wrapAndEllipsizeLines(String is text, Int is maxPx, Int is fpx, Int is maxLines){
		local Array of String is out: Array();
		if({ text == '' || maxPx <= 0 }, {
			out:add(item: '');
			return out;
		});
		if({ maxLines <= 1 }, {
			local String is flat: :flattenNewlines(s: text);
			out:add(item: :ellipsizeLine(s: flat, maxPx: maxPx, fpx: fpx));
			return out;
		});
		local String is rem: text;
		local Int is lineIdx: 0;
		while({ lineIdx < maxLines && rem:length() > 0 }, {
			local Int is nlPos: rem:indexOf(search: "\n");
			local Boolean is isLast: (lineIdx == maxLines - 1);
			if({ isLast }, {
				local String is tail: :flattenNewlines(s: rem);
				out:add(item: :ellipsizeLine(s: tail, maxPx: maxPx, fpx: fpx));
				return out;
			});
			local String is seg: if({ nlPos >= 0 }, { rem:substring(start: 0, end: nlPos) }, { rem });
			if({ DrawContext:measureWidth(text: seg, pixelHeight: fpx) <= maxPx }, {
				out:add(item: seg);
				if({ nlPos >= 0 }, {
					rem: rem:substring(start: nlPos + 1, end: rem:length());
				}, {
					rem: '';
				});
			}, {
				local Int is lo: 1;
				local Int is hi: seg:length();
				local Int is best: 1;
				while({ lo <= hi }, {
					local Int is mid: lo + (hi - lo) / 2;
					local Int is w: DrawContext:measureWidth(text: seg:substring(start: 0, end: mid), pixelHeight: fpx);
					if({ w <= maxPx }, {
						best: mid;
						lo: mid + 1;
					}, {
						hi: mid - 1;
					});
				});
				local Int is cut: best;
				local Int is spScan: best - 1;
				local Int is minSp: best / 2;
				while({ spScan >= minSp }, {
					if({ seg:substring(start: spScan, end: spScan + 1) == ' ' }, {
						cut: spScan;
						spScan: -1;
					}, {
						spScan: spScan - 1;
					});
				});
				out:add(item: seg:substring(start: 0, end: cut));
				local Int is nextStart: cut;
				while({ nextStart < rem:length() && rem:substring(start: nextStart, end: nextStart + 1) == ' ' }, {
					nextStart: nextStart + 1;
				});
				rem: rem:substring(start: nextStart, end: rem:length());
			});
			lineIdx: lineIdx + 1;
		});
		if({ out:length() == 0 }, { out:add(item: ''); });
		return out;
	}

	local Function is recomputeRowLayout(){
		local Int is n: rows:length();
		local Int is rh: rowHeight;
		local Int is fontPx: activeScale:px(pt: activeTheme:baseTextPt);
		local Int is padX: activeScale:px(pt: activeTheme:paddingPt);
		local Int is lineH: fontPx + 2;
		:rowHeightsPx: Array();
		:rowYsPx: Array();
		local Int is curY: 0;
		local Int is ri: 0;
		while({ ri < n }, {
			local Int is linesNeeded: 1;
			if({ maxCellLines > 1 }, {
				local Array of String is r: rows:get(index: ri);
				local Int is cj: 0;
				while({ cj < columns:length() }, {
					if({ !:hasWidgetAt(row: ri, col: cj) && cj < r:length() }, {
						local String is ct: r:get(index: cj);
						local Int is cw: if({ cj < colWidthsPx:length() }, { colWidthsPx:get(index: cj) }, { activeScale:px(pt: 110.0) });
						local Int is availW: cw - padX;
						if({ availW > 0 && ct != '' }, {
							local Array of String is wrapped: :wrapAndEllipsizeLines(text: ct, maxPx: availW, fpx: fontPx, maxLines: maxCellLines);
							if({ wrapped:length() > linesNeeded }, { linesNeeded: wrapped:length(); });
						});
					});
					cj: cj + 1;
				});
			});
			local Int is thisH: if({ linesNeeded <= 1 }, { rh }, { rh + (linesNeeded - 1) * lineH });
			:rowYsPx:add(item: curY);
			:rowHeightsPx:add(item: thisH);
			curY: curY + thisH;
			ri: ri + 1;
		});
	}

	Function of Int is rowAtPoint(Int is x, Int is y){
		local Rect is b: bounds();
		if({ x < b:x || x >= b:x + b:width || y < b:y || y >= b:y + b:height || rowHeight <= 0 }, { return -1; });
		local Int is relY: y - b:y;
		if({ rowYsPx:length() == rows:length() && rowHeightsPx:length() == rows:length() }, {
			local Int is ri: 0;
			while({ ri < rows:length() }, {
				local Int is ry: rowYsPx:get(index: ri);
				local Int is rh: rowHeightsPx:get(index: ri);
				if({ relY >= ry && relY < ry + rh }, { return ri; });
				ri: ri + 1;
			});
			return -1;
		});
		local Int is idx: relY / rowHeight;
		if({ idx < 0 || idx >= rows:length() }, { return -1; });
		return idx;
	}

	replace Function of Size is measure(Constraints is c){
		:recomputeRowLayout();
		local Int is totalW: 0;
		local Int is i: 0;
		while({ i < colWidthsPx:length() }, {
			totalW: totalW + colWidthsPx:get(index: i);
			i: i + 1;
		});
		if({ c:maxW < 100000 && c:maxW > totalW }, { totalW: c:maxW; });
		local Int is totalH: 0;
		if({ rowHeightsPx:length() == rows:length() }, {
			local Int is ri: 0;
			while({ ri < rowHeightsPx:length() }, {
				totalH: totalH + rowHeightsPx:get(index: ri);
				ri: ri + 1;
			});
		}, {
			totalH: rows:length() * rowHeight;
		});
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

		:recomputeRowLayout();
		local Int is lineH: fontPx + 2;
		local Int is ri: 0;
		while({ ri < n }, {
			local Int is thisRowH: if({ ri < rowHeightsPx:length() }, { rowHeightsPx:get(index: ri) }, { rh });
			local Int is ry: b:y + if({ ri < rowYsPx:length() }, { rowYsPx:get(index: ri) }, { ri * rh });
			local Boolean is isSel: ri == selectedIndex;
			local Boolean is isHov: ri == hoverRow;
			if({ isSel || isHov }, {
				local FillStyle is rowFill: activeTheme:resolveButtonFill(
					enabled: true, selected: isSel, hovered: isHov, focused: false
				);
				ctx:drawStyledBoxFill(
					x: b:x, y: ry, w: b:width, h: thisRowH,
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
					local Int is wy: ry + (thisRowH - wh) / 2;
					cwgt:arrange(bounds: Rect(x: wx, y: wy, width: ww, height: wh));
					ctx:setClip(x: cellX, y: ry, w: cw, h: thisRowH);
					cwgt:paint(ctx: ctx);
					ctx:clearClip();
				}, {
					local String is cellText: if({ cj < r:length() }, { r:get(index: cj) }, { '' });
					local Int is availW: if({ cw > padX }, { cw - padX }, { cw });
					local Array of String is lines: :wrapAndEllipsizeLines(text: cellText, maxPx: availW, fpx: fontPx, maxLines: maxCellLines);
					local Int is blockH: fontPx + (lines:length() - 1) * lineH;
					local Int is startY: ry + (thisRowH - blockH) / 2;
					local Int is txtColor: if({ isSel }, { activeTheme:textPrimary }, { activeTheme:textMuted });
					ctx:setClip(x: cellX, y: ry, w: cw, h: thisRowH);
					local Int is li: 0;
					while({ li < lines:length() }, {
						ctx:drawText(
							x: cellX + padX / 2,
							y: startY + li * lineH,
							text: lines:get(index: li),
							color: txtColor,
							pixelHeight: fontPx,
							bold: isSel,
							italic: false,
							mono: false
						);
						li: li + 1;
					});
					ctx:clearClip();
				});
				if({ divPx > 0 && cj + 1 < columns:length() }, {
					ctx:drawDivider(
						x: cellX + cw - divPx, y: ry, w: divPx, h: thisRowH,
						color: activeTheme:dividerColorArgb(), thickness: divPx, style: activeTheme:dividerStyle
					);
				});
				cellX: cellX + cw;
				cj: cj + 1;
			});
			if({ divPx > 0 }, {
				ctx:drawDivider(
					x: b:x, y: ry + thisRowH - divPx, w: b:width, h: divPx,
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
		local Int is wi: 0;
		while({ wi < cellWidgets:length() }, {
			local Array of SewNode is rw: cellWidgets:get(index: wi);
			local Int is wj: 0;
			while({ wj < rw:length() }, {
				if({ :hasWidgetAt(row: wi, col: wj) }, {
					rw:get(index: wj):clearHover();
				});
				wj: wj + 1;
			});
			wi: wi + 1;
		});
	}

	replace Function of Boolean is onPointerClickMod(Int is x, Int is y, Int is mods: 0){
		local Int is wi: 0;
		while({ wi < cellWidgets:length() }, {
			local Array of SewNode is rw: cellWidgets:get(index: wi);
			local Int is wj: 0;
			while({ wj < rw:length() }, {
				if({ :hasWidgetAt(row: wi, col: wj) }, {
					local SewNode is cwgt: rw:get(index: wj);
					if({ cwgt:containsPoint(x: x, y: y) && cwgt:onPointerClickMod(x: x, y: y, mods: mods) }, {
						return true;
					});
				});
				wj: wj + 1;
			});
			wi: wi + 1;
		});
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
