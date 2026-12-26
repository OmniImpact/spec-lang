#! Package base:wardrobe
#! Scrollable row body node used inside [TableView] (wrapped in a [ScrollView] below the sticky header).

Class of Node is TableBody{
	replace [String] is namespace: ['base', 'wardrobe'];

	merge [[String]] is using: [
		['base', 'sys', as Time()],
		['base', 'struct', Array],
		['base', 'suit', InputEvent],
		['base', 'fabric', [Color, DrawContext]],
		['base', 'suit', Theme],
		['base', 'suit', 'layout', [Node, Size, Rect, Constraints, Scale]],
		['base', 'scrap', ParsedEvent]
	];

	Array of String is columns: Array();
	Array of Int is colWidthsPx: Array();
	Array of Array of String is rows: Array();
	Array of Array of Node is cellWidgets: Array();
	Array of Array of Boolean is hasCellWidget: Array();
	Int is rowHeight: 24;
	Int is maxCellLines: 1;
	Int is trailingPadPx: 0;
	Array of Int is rowHeightsPx: Array();
	Array of Int is rowYsPx: Array();
	Int is selectedIndex: -1;
	Int is hoverRow: -1;
	Array of Int is rowTintKinds: Array();
	Array of Int is rowTextTintKinds: Array();
	Array of Array of Int is cellTextTintKinds: Array();
	Array of Boolean is rowMuted: Array();
	Array of Boolean is rowCanActivate: Array();
	Array of String is rowBadgeTexts: Array();
	Array of Boolean is rowBadgeClickables: Array();
	Function is onBadgeClick: local Function(Int is _idx){};
	Int is linkCol: -1;
	String is emptyText: '';
	Boolean is reorderable: false;
	Function is onReorder: local Function(Int is _from, Int is _to){};
	local Int is dragIdx: -1;
	local Int is dragTargetIdx: -1;
	local Int is dragStartY: 0;
	local Boolean is dragMoved: false;
	local Int is lastClickRow: -1;
	local Int is lastClickMs: 0;
	local Boolean is measureCacheValid: false;
	local Int is cachedRowCount: -1;
	local Int is cachedFpx: -1;
	local Int is cachedRowHeight: -1;
	local Int is cachedMaxCellLines: -1;
	local Int is cachedTrailingPadPx: -1;
	local Int is cachedWidgetRowCount: -1;
	local Array of Int is cachedColWidthsPx: Array();
	local Int is cachedTotalW: 0;
	local Int is cachedTotalH: 0;

	## Invalidates cached row height measurements when row data changes.
	Function is invalidateMeasureCache(){
		measureCacheValid: false;
	}

	Function is onRowClick: local Function(Int is _idx, Int is _mods, Boolean is _isDouble){};
	Function is onRowRightClick: local Function(Int is _idx, Int is _x, Int is _y){};

	## Initializes a new [TableBody] instance with [onRowClick], [_mods], [_isDouble].
	replace Function is init(
		Function is onRowClick: local Function(Int is _idx, Int is _mods, Boolean is _isDouble){},
		Function is onRowRightClick: local Function(Int is _idx, Int is _x, Int is _y){}
	){
		:onRowClick: onRowClick;
		:onRowRightClick: onRowRightClick;
	}

	local Function of Boolean is hasWidgetAt(Int is row, Int is col){
		if { row < 0 || row >= hasCellWidget:length() } then { return false; }
		local Array of Boolean is hb: hasCellWidget:get(index: row);
		if { col < 0 || col >= hb:length() } then { return false; }
		return hb:get(index: col);
	}

	local Function of Node is widgetAt(Int is row, Int is col){
		return cellWidgets:get(index: row):get(index: col);
	}

	local Function of String is ellipsizeLine(String is s, Int is maxPx, Int is fpx){
		if { s == '' || maxPx <= 0 } then { return ''; }
		if { DrawContext:measureWidth(text: s, pixelHeight: fpx) <= maxPx } then { return s; }
		local Int is ellW: DrawContext:measureWidth(text: '...', pixelHeight: fpx);
		if { maxPx < ellW } then { return ''; }
		local Int is target: maxPx - ellW;
		local Int is lo: 0;
		local Int is hi: s:length();
		local Int is best: 0;
		while { lo <= hi } {
			local Int is mid: lo + (hi - lo) / 2;
			local Int is w: DrawContext:measureWidth(text: s:substring(start: 0, end: mid), pixelHeight: fpx);
			if { w <= target } then {
				best: mid;
				lo: mid + 1;
			} else {
				hi: mid - 1;
			}
		}
		return s:substring(start: 0, end: best) . '...';
	}

	local Function of String is flattenNewlines(String is s){
		if { s:indexOf(search: "\n") < 0 } then { return s; }
		return s:split(delimiter: "\n"):join(separator: ' ');
	}

	local Function of Array of String is wrapAndEllipsizeLines(String is text, Int is maxPx, Int is fpx, Int is maxLines){
		local Array of String is out: Array();
		if { text == '' || maxPx <= 0 } then {
			out:add(item: '');
			return out;
		}
		if { maxLines <= 1 } then {
			local String is flat: flattenNewlines(s: text);
			out:add(item: ellipsizeLine(s: flat, maxPx: maxPx, fpx: fpx));
			return out;
		}
		local String is rem: text;
		local Int is lineIdx: 0;
		while { lineIdx < maxLines && rem:length() > 0 } {
			local Int is nlPos: rem:indexOf(search: "\n");
			local Boolean is isLast: lineIdx == maxLines - 1;
			if { isLast } then {
				local String is tail: flattenNewlines(s: rem);
				out:add(item: ellipsizeLine(s: tail, maxPx: maxPx, fpx: fpx));
				return out;
			}
			local String is seg: if({ nlPos >= 0 }, { rem:substring(start: 0, end: nlPos) }, { rem });
			if { DrawContext:measureWidth(text: seg, pixelHeight: fpx) <= maxPx } then {
				out:add(item: seg);
				if { nlPos >= 0 } then {
					rem: rem:substring(start: nlPos + 1, end: rem:length());
				} else {
					rem: '';
				}
			} else {
				local Int is lo: 1;
				local Int is hi: seg:length();
				local Int is best: 1;
				while { lo <= hi } {
					local Int is mid: lo + (hi - lo) / 2;
					local Int is w: DrawContext:measureWidth(text: seg:substring(start: 0, end: mid), pixelHeight: fpx);
					if { w <= maxPx } then {
						best: mid;
						lo: mid + 1;
					} else {
						hi: mid - 1;
					}
				}
				local Int is splitAt: best;
				local Int is nextStart: best;
				if { best < seg:length() } then {
					local Int is sp: best - 1;
					while { sp > 0 && seg:substring(start: sp, end: sp + 1) != ' ' } {
						sp: sp - 1;
					}
					if { sp > 0 } then {
						splitAt: sp;
						nextStart: sp + 1;
					}
				}
				out:add(item: seg:substring(start: 0, end: splitAt));
				rem: rem:substring(start: nextStart, end: rem:length());
			}
			lineIdx: lineIdx + 1;
		}
		if { out:length() == 0 } then { out:add(item: ''); }
		return out;
	}

	## Executes sync widget styles.
	Function is syncWidgetStyles(){
		local Int is r: 0;
		while { r < cellWidgets:length() } {
			local Array of Node is rowW: cellWidgets:get(index: r);
			local Int is c: 0;
			while { c < rowW:length() } {
				if { hasWidgetAt(row: r, col: c) } then {
					local Node is w: rowW:get(index: c);
					w:applyTheme(theme: activeTheme);
					w:setScale(scale: activeScale);
				}
				c: c + 1;
			}
			r: r + 1;
		}
	}

	## Applies [theme] styling tokens to this node and its subtree.
	replace Function is applyTheme(Theme is theme){
		activeTheme: theme;
		syncWidgetStyles();
	}

	## Propagates display DPI [scale] to this node and its children.
	replace Function is setScale(Scale is scale){
		activeScale: scale;
		layoutDirty: true;
		syncWidgetStyles();
	}

	## Advances active animations to [nowMs], returning `true` while still animating.
	replace Function of Boolean is stepAnimations(Int is nowMs){
		local Boolean is changed: false;
		local Int is r: 0;
		while { r < cellWidgets:length() } {
			local Array of Node is rowW: cellWidgets:get(index: r);
			local Int is c: 0;
			while { c < rowW:length() } {
				if { hasWidgetAt(row: r, col: c) } then {
					if { rowW:get(index: c):stepAnimations(nowMs: nowMs) } then { changed: true; }
				}
				c: c + 1;
			}
			r: r + 1;
		}
		return changed;
	}

	local Function of Int is rowHeightAt(Int is r){
		if { r >= 0 && r < rowHeightsPx:length() } then { return rowHeightsPx:get(index: r); }
		return rowHeight;
	}

	local Function of Int is rowYAt(Int is r){
		if { r >= 0 && r < rowYsPx:length() } then { return rowYsPx:get(index: r); }
		return r * rowHeight;
	}

	local Function of Int is rowAtLocalY(Int is relY){
		if { relY < 0 || rows:length() == 0 } then { return -1; }
		local Int is n: rows:length();
		if { rowYsPx:length() != n } then {
			local Int is idx: relY / rowHeight;
			return if({ idx >= 0 && idx < n }, { idx }, { -1 });
		}
		local Int is r: 0;
		while { r < n } {
			local Int is ry: rowYsPx:get(index: r);
			local Int is rh: rowHeightAt(r: r);
			if { relY >= ry && relY < ry + rh } then { return r; }
			r: r + 1;
		}
		return -1;
	}

	## Measures the desired size of this node within [c].
	replace Function of Size is onMeasure(Constraints is c){
		local Float is uiSf: activeTheme:sizes:uiScaleFactor;
		local Int is fpx: px(pt: activeTheme:sizes:baseTextPt * uiSf);
		local Int is padX: px(pt: activeTheme:sizes:controlPaddingPt * uiSf) + 2;
		local Int is lineH: DrawContext:measureHeight(pixelHeight: fpx) + 2;
		local Int is totalW: 0;
		local Boolean is sameCols: cachedColWidthsPx:length() == colWidthsPx:length();
		local Int is ci: 0;
		while { ci < colWidthsPx:length() } {
			local Int is cwItem: colWidthsPx:get(index: ci);
			totalW: totalW + cwItem;
			if { sameCols && cachedColWidthsPx:get(index: ci) != cwItem } then {
				sameCols: false;
			}
			ci: ci + 1;
		}

		if { measureCacheValid && sameCols && cachedRowCount == rows:length() && cachedFpx == fpx && cachedRowHeight == rowHeight &&
			cachedMaxCellLines == maxCellLines && cachedTrailingPadPx == trailingPadPx && cachedWidgetRowCount == hasCellWidget:length() } then {
			return Size(width: c:clampW(w: cachedTotalW), height: c:clampH(h: cachedTotalH));
		}
		if { colWidthsPx:length() > 0 && trailingPadPx > 0 } then {
			totalW: totalW + trailingPadPx;
		}

		local Array of Int is rHeights: Array();
		local Array of Int is rYs: Array();
		local Int is curY: 0;
		if { maxCellLines <= 1 && hasCellWidget:length() == 0 } then {
			local Int is r: 0;
			while { r < rows:length() } {
				rHeights:add(item: rowHeight);
				rYs:add(item: curY);
				curY: curY + rowHeight;
				r: r + 1;
			}
		} else {
			local Int is r: 0;
			while { r < rows:length() } {
				local Array of String is row: rows:get(index: r);
				local Int is rh: rowHeight;
				local Int is colIdx: 0;
				while { colIdx < columns:length() && colIdx < colWidthsPx:length() } {
					local Int is cw: colWidthsPx:get(index: colIdx);
					if { hasWidgetAt(row: r, col: colIdx) } then {
						local Node is w: widgetAt(row: r, col: colIdx);
						local Int is maxW: cw - padX * 2;
						if { maxW < 4 } then { maxW: 4; }
						local Size is ws: w:measure(c: Constraints(minW: 0, maxW: maxW, minH: 0, maxH: rowHeight * 4));
						if { ws:height + 4 > rh } then { rh: ws:height + 4; }
					} else {
						if { maxCellLines > 1 && colIdx < row:length() } then {
							local Array of String is lines: wrapAndEllipsizeLines(text: row:get(index: colIdx), maxPx: cw - padX * 2, fpx: fpx, maxLines: maxCellLines);
							local Int is neededH: lines:length() * lineH + 8;
							if { neededH > rh } then { rh: neededH; }
						}
					}
					colIdx: colIdx + 1;
				}
				rHeights:add(item: rh);
				rYs:add(item: curY);
				curY: curY + rh;
				r: r + 1;
			}
		}
		rowHeightsPx: rHeights;
		rowYsPx: rYs;
		local Int is totalH: curY;
		if { totalH == 0 && emptyText != '' } then { totalH: rowHeight * 2; }
		measureCacheValid: true;
		cachedRowCount: rows:length();
		cachedFpx: fpx;
		cachedRowHeight: rowHeight;
		cachedMaxCellLines: maxCellLines;
		cachedTrailingPadPx: trailingPadPx;
		cachedWidgetRowCount: hasCellWidget:length();
		local Array of Int is savedCols: Array();
		local Int is sci: 0;
		while { sci < colWidthsPx:length() } {
			savedCols:add(item: colWidthsPx:get(index: sci));
			sci: sci + 1;
		}
		cachedColWidthsPx: savedCols;
		cachedTotalW: totalW;
		cachedTotalH: totalH;
		return Size(width: c:clampW(w: totalW), height: c:clampH(h: totalH));
	}

	## Arranges this node and its children inside [bounds].
	replace Function is onArrange(Rect is bounds){
		local Float is uiSf: activeTheme:sizes:uiScaleFactor;
		local Int is padX: px(pt: activeTheme:sizes:controlPaddingPt * uiSf) + 2;
		local Int is r: 0;
		while { r < rows:length() } {
			local Int is ry: bounds:y + rowYAt(r: r);
			local Int is rh: rowHeightAt(r: r);
			local Int is cx: bounds:x;
			local Int is c: 0;
			while { c < columns:length() && c < colWidthsPx:length() } {
				local Int is cw: colWidthsPx:get(index: c);
				if { hasWidgetAt(row: r, col: c) } then {
					local Node is w: widgetAt(row: r, col: c);
					local Int is maxW: cw - padX * 2;
					if { maxW < 4 } then { maxW: 4; }
					local Size is ws: w:measure(c: Constraints(minW: 0, maxW: maxW, minH: 0, maxH: rh - 2));
					local Int is ww: if({ ws:width < maxW }, { ws:width }, { maxW });
					local Int is wh: if({ ws:height < rh - 2 }, { ws:height }, { rh - 2 });
					w:arrange(bounds: Rect(x: cx + padX, y: ry + (rh - wh) / 2, width: ww, height: wh));
				}
				cx: cx + cw;
				c: c + 1;
			}
			r: r + 1;
		}
	}

	## Paints this node onto [ctx].
	replace Function is onPaint(DrawContext is ctx){
		if { bounds:width <= 0 || bounds:height <= 0 } then { return; }
		local Float is uiSf: activeTheme:sizes:uiScaleFactor;
		local Float is sf: activeScale:factor * uiSf;
		local Int is fpx: px(pt: activeTheme:sizes:baseTextPt * uiSf);
		local Int is th: DrawContext:measureHeight(pixelHeight: fpx);
		local Int is lineH: th + 2;
		local Int is padX: px(pt: activeTheme:sizes:controlPaddingPt * uiSf) + 2;
		local Int is fg: activeTheme:foreground:background:fill:baseColorA():toArgb();
		local Int is muted: activeTheme:foreground:background:fill:baseColorA():withAlphaByte(a: 150):toArgb();
		local Color is accCol: activeTheme:accent:background:fill:baseColorA();
		local Int is accArgb: accCol:toArgb();
		local Int is accTextCol: if({ accCol:luminance() > 0.55 }, { Color(r: 20, g: 22, b: 26):toArgb() }, { Color(r: 255, g: 255, b: 255):toArgb() });
		local Int is divCol: activeTheme:foreground:background:fill:baseColorA():withAlphaByte(a: 30):toArgb();

		if { rows:length() == 0 && emptyText != '' } then {
			local Int is ew: DrawContext:measureWidth(text: emptyText, pixelHeight: fpx);
			ctx:drawText(x: bounds:x + (bounds:width - ew) / 2, y: bounds:y + (bounds:height - th) / 2, text: emptyText, color: muted, pixelHeight: fpx);
			return;
		}

		local Int is minY: if({ ctx:hasClip }, { ctx:clipY }, { bounds:y });
		local Int is maxY: if({ ctx:hasClip }, { ctx:clipY + ctx:clipH }, { bounds:y + bounds:height });
		local Int is r: 0;
		while { r < rows:length() } {
			local Int is ry: bounds:y + rowYAt(r: r);
			local Int is rh: rowHeightAt(r: r);
			if { ry > maxY } then {
				r: rows:length();
			} else {
				if { ry + rh >= minY } then {
					paintTableRow(
						ctx: ctx, r: r, ry: ry, rh: rh, padX: padX, fpx: fpx, lineH: lineH,
						fg: fg, muted: muted, accArgb: accArgb, accTextCol: accTextCol, divCol: divCol, sf: sf
					);
				}
				r: r + 1;
			}
		}
		if { dragIdx >= 0 && dragMoved && dragTargetIdx >= 0 && dragTargetIdx < rows:length() } then {
			local Int is lineY: bounds:y + rowYAt(r: dragTargetIdx);
			if { dragTargetIdx > dragIdx } then { lineY: lineY + rowHeightAt(r: dragTargetIdx); }
			ctx:fillRect(x: bounds:x + 2, y: lineY - 1, w: bounds:width - 4, h: 2, color: accArgb);
		}
	}

	local Function is paintTableRow(
		DrawContext is ctx, Int is r, Int is ry, Int is rh, Int is padX, Int is fpx,
		Int is lineH, Int is fg, Int is muted, Int is accArgb, Int is accTextCol, Int is divCol, Float is sf
	){
		local Boolean is isSel: r == selectedIndex;
		local Boolean is isHov: r == hoverRow && !isSel;
		local Int is tintKind: if({ r < rowTintKinds:length() }, { rowTintKinds:get(index: r, default: 0) }, { 0 });
		local Int is rowTextTintKind: if({ r < rowTextTintKinds:length() }, { rowTextTintKinds:get(index: r, default: 0) }, { 0 });
		local Array of Int is rowCellTints: if({ r < cellTextTintKinds:length() }, { cellTextTintKinds:get(index: r) }, { Array() });
		local Color is fgColorObj: activeTheme:foreground:background:fill:baseColorA();
		local Boolean is isDarkBg: fgColorObj:luminance() > 0.5;
		local Boolean is isMutedRow: if({ r < rowMuted:length() }, { rowMuted:get(index: r, default: false) }, { false });
		if { isSel } then {
			ctx:fillRect(x: bounds:x, y: ry, w: bounds:width, h: rh, color: accArgb);
		} else {
			if { tintKind != 0 } then {
				local Color is tc: if({ tintKind == 2 }, {
					activeTheme:tints:neutral:baseColorA()
				}, { if({ tintKind == 3 }, {
					activeTheme:tints:alert:baseColorA()
				}, { if({ tintKind > 0 }, {
					activeTheme:tints:positive:baseColorA()
				}, {
					activeTheme:tints:negative:baseColorA()
				}) }) });
				ctx:fillRect(x: bounds:x, y: ry, w: bounds:width, h: rh, color: tc:withAlphaByte(a: 80):toArgb());
			}
			if { isHov } then {
				activeTheme:highlight:render(ctx: ctx, x: bounds:x, y: ry, w: bounds:width, h: rh, scaleFactor: sf);
			}
		}
		if { reorderable && dragMoved && r == dragIdx } then {
			ctx:fillRect(x: bounds:x, y: ry, w: bounds:width, h: rh, color: (45 << 24) | (accArgb & 0x00FFFFFF));
		}

		local Array of String is row: rows:get(index: r);
		local Int is cx: bounds:x;
		local Int is c: 0;
		while { c < columns:length() && c < colWidthsPx:length() } {
			local Int is cw: colWidthsPx:get(index: c);
			paintCell(
				ctx: ctx, r: r, c: c, row: row, cx: cx, ry: ry, cw: cw, rh: rh, padX: padX, fpx: fpx, lineH: lineH,
				fg: fg, muted: muted, accTextCol: accTextCol, isSel: isSel, isMutedRow: isMutedRow, isDarkBg: isDarkBg,
				rowTextTintKind: rowTextTintKind, rowCellTints: rowCellTints
			);
			cx: cx + cw;
			c: c + 1;
		}

		ctx:fillRect(x: bounds:x, y: ry + rh - 1, w: bounds:width, h: 1, color: divCol);
		if { reorderable } then {
			local Int is dotCol: if({ isSel }, { accTextCol }, { muted });
			local Int is gx: bounds:x + padX;
			local Int is gy: ry + (rh - 8) / 2;
			local Int is dr: 0;
			while { dr < 3 } {
				ctx:fillRect(x: gx, y: gy + dr * 3, w: 2, h: 2, color: dotCol);
				ctx:fillRect(x: gx + 4, y: gy + dr * 3, w: 2, h: 2, color: dotCol);
				dr: dr + 1;
			}
		}
	}

	local Function of Int is tintedCellColor(Int is cTint, Int is fg, Boolean is isDarkBg){
		if { cTint == 0 } then { return fg; }
		local Color is baseTc: if({ cTint == 3 }, {
			activeTheme:tints:alert:baseColorA()
		}, { if({ cTint == 2 }, {
			activeTheme:tints:neutral:baseColorA()
		}, { if({ cTint > 0 }, {
			activeTheme:tints:positive:baseColorA()
		}, {
			activeTheme:tints:negative:baseColorA()
		}) }) });
		local Color is adjTc: if({ isDarkBg }, {
			baseTc:saturate(amount: 0.45):lighten(amount: 0.32)
		}, {
			baseTc:saturate(amount: 0.45):darken(amount: 0.48)
		});
		return adjTc:toArgb();
	}

	local Function is paintCell(
		DrawContext is ctx,
		Int is r,
		Int is c,
		Array of String is row,
		Int is cx,
		Int is ry,
		Int is cw,
		Int is rh,
		Int is padX,
		Int is fpx,
		Int is lineH,
		Int is fg,
		Int is muted,
		Int is accTextCol,
		Boolean is isSel,
		Boolean is isMutedRow,
		Boolean is isDarkBg,
		Int is rowTextTintKind,
		Array of Int is rowCellTints
	){
		if { hasWidgetAt(row: r, col: c) } then {
			widgetAt(row: r, col: c):paint(ctx: ctx);
			return;
		}
		if { c >= row:length() || cw <= padX * 2 } then { return; }
		local Int is cTint: if({ c < rowCellTints:length() }, { rowCellTints:get(index: c, default: 0) }, { rowTextTintKind });
		local Int is cellFgCol: tintedCellColor(cTint: cTint, fg: fg, isDarkBg: isDarkBg);
		local Int is tCol: if({ isSel }, { accTextCol }, { if({ isMutedRow }, { muted }, { cellFgCol }) });
		local String is bText: if({ c == linkCol && r < rowBadgeTexts:length() }, { rowBadgeTexts:get(index: r, default: '') }, { '' });
		local Boolean is bClick: if({ c == linkCol && r < rowBadgeClickables:length() }, { rowBadgeClickables:get(index: r, default: false) }, { false });
		local Int is bfpx: if({ fpx - 1 < 9 }, { 9 }, { fpx - 1 });
		local Int is bw: if({ bText:length() > 0 }, { badgeWidthPx(text: bText, fontPx: bfpx, clickable: bClick) }, { 0 });
		local Int is availTextW: cw - padX * 2 - if({ bw > 0 }, { bw + 6 }, { 0 });
		if { availTextW < 8 } then { availTextW: cw - padX * 2; }
		local Array of String is lines: wrapAndEllipsizeLines(text: row:get(index: c), maxPx: availTextW, fpx: fpx, maxLines: maxCellLines);
		local Int is startY: ry + (rh - lines:length() * lineH) / 2;
		ctx:setClip(x: cx + padX, y: ry, w: cw - padX * 2, h: rh);
		local Int is li: 0;
		while { li < lines:length() } {
			local String is lineText: lines:get(index: li);
			local Int is ly: startY + li * lineH;
			ctx:drawText(x: cx + padX, y: ly, text: lineText, color: tCol, pixelHeight: fpx);
			local Boolean is rowAct: if({ r < rowCanActivate:length() }, { rowCanActivate:get(index: r, default: true) }, { true });
			if { li == 0 && c == linkCol && lineText:length() > 0 } then {
				local Int is lw: DrawContext:measureWidth(text: lineText, pixelHeight: fpx);
				if { rowAct } then {
					ctx:fillRect(x: cx + padX, y: ly + fpx, w: lw, h: 1, color: tCol);
				}
				if { bw > 0 } then {
					paintBadgePill(
						ctx: ctx, text: bText, x: cx + padX + lw + 6, ry: ry, rowH: rh,
						fontPx: bfpx, w: bw, clickable: bClick, onSelectedRow: isSel
					);
				}
			}
			li: li + 1;
		}
		ctx:clearClip();
	}

	## Executes paint overlay with [ctx].
	replace Function is paintOverlay(DrawContext is ctx){
		if { !visible } then { return; }
		local Int is r: 0;
		while { r < cellWidgets:length() } {
			local Array of Node is rowW: cellWidgets:get(index: r);
			local Int is c: 0;
			while { c < rowW:length() } {
				if { hasWidgetAt(row: r, col: c) } then {
					rowW:get(index: c):paintOverlay(ctx: ctx);
				}
				c: c + 1;
			}
			r: r + 1;
		}
	}

	## Processes overlay input [ev] and returns `true` if handled.
	replace Function of Boolean is onOverlayEvent(InputEvent is ev){
		if { !visible } then { return false; }
		local Int is r: 0;
		while { r < cellWidgets:length() } {
			local Array of Node is rowW: cellWidgets:get(index: r);
			local Int is c: 0;
			while { c < rowW:length() } {
				if { hasWidgetAt(row: r, col: c) } then {
					if { rowW:get(index: c):onOverlayEvent(ev: ev) } then { return true; }
				}
				c: c + 1;
			}
			r: r + 1;
		}
		return false;
	}

	local Function of Int is badgeWidthPx(String is text, Int is fontPx, Boolean is clickable){
		local Int is w: DrawContext:measureWidth(text: text, pixelHeight: fontPx, bold: clickable) + 12;
		local Int is minPillW: fontPx + 6;
		return if({ w < minPillW }, { minPillW }, { w });
	}

	local Function of Int is contrastTextArgb(Int is bgArgb){
		local Int is r: (bgArgb >> 16) & 255;
		local Int is g: (bgArgb >> 8) & 255;
		local Int is b: bgArgb & 255;
		local Int is lum: r * 299 + g * 587 + b * 114;
		return if({ lum > 150000 }, { -15658735 }, { -1 });
	}

	local Function is paintBadgePill(
		DrawContext is ctx, String is text, Int is x, Int is ry, Int is rowH, Int is fontPx, Int is w, Boolean is clickable, Boolean is onSelectedRow: false
	){
		local Int is bh: DrawContext:measureHeight(pixelHeight: fontPx);
		local Int is pillH: bh + 4;
		if { pillH > rowH - 2 } then { pillH: rowH - 2; }
		local Int is py: ry + (rowH - pillH) / 2;
		local Int is accArgb: activeTheme:accent:resolvedBackground():fill:baseColorA():toArgb();
		local Int is bgCol: if({ clickable }, {
			if({ onSelectedRow }, { contrastTextArgb(bgArgb: accArgb) }, { accArgb })
		}, {
			activeTheme:foreground:background:fill:baseColorA():withAlphaByte(a: 28):toArgb()
		});
		local Int is fgCol: if({ clickable }, {
			if({ onSelectedRow }, { accArgb }, { contrastTextArgb(bgArgb: accArgb) })
		}, {
			activeTheme:foreground:background:fill:baseColorA():toArgb()
		});
		ctx:fillRoundRect(x: x, y: py, w: w, h: pillH, radius: pillH / 2, color: bgCol);
		local Int is tw: DrawContext:measureWidth(text: text, pixelHeight: fontPx, bold: clickable);
		ctx:drawText(x: x + (w - tw) / 2, y: py + (pillH - bh) / 2, text: text, color: fgCol, pixelHeight: fontPx, bold: clickable);
	}

	local Function of Boolean is isBadgeHit(Int is idx, Int is mx){
		if { linkCol < 0 || linkCol >= colWidthsPx:length() || idx < 0 || idx >= rows:length() } then { return false; }
		local String is bText: if({ idx < rowBadgeTexts:length() }, { rowBadgeTexts:get(index: idx, default: '') }, { '' });
		local Boolean is bClick: if({ idx < rowBadgeClickables:length() }, { rowBadgeClickables:get(index: idx, default: false) }, { false });
		if { bText:length() == 0 || !bClick } then { return false; }
		local Array of String is r: rows:get(index: idx);
		if { linkCol >= r:length() } then { return false; }
		local Int is cx: bounds:x;
		times linkCol { (Int is ci)
			cx: cx + colWidthsPx:get(index: ci, default: 0);
		}
		local Float is uiSf: activeTheme:sizes:uiScaleFactor;
		local Int is padX: px(pt: activeTheme:sizes:controlPaddingPt * uiSf) + 2;
		local Int is fpx: px(pt: activeTheme:sizes:baseTextPt * uiSf);
		local Int is colW: colWidthsPx:get(index: linkCol, default: 0);
		local Int is maxW: colW - padX * 2;
		if { maxW <= 0 } then { return false; }
		local Int is bfpx: if({ fpx - 1 < 9 }, { 9 }, { fpx - 1 });
		local Int is bw: badgeWidthPx(text: bText, fontPx: bfpx, clickable: true);
		local Int is availTextW: maxW - bw - 6;
		if { availTextW < 8 } then { availTextW: maxW; }
		local Array of String is lines: wrapAndEllipsizeLines(text: r:get(index: linkCol), maxPx: availTextW, fpx: fpx, maxLines: 1);
		if { lines:length() == 0 } then { return false; }
		local Int is lw: DrawContext:measureWidth(text: lines:get(index: 0), pixelHeight: fpx);
		local Int is bStart: cx + padX + lw + 6;
		local Int is bEnd: bStart + bw;
		local Int is colRight: cx + colW - padX;
		if { bEnd > colRight } then { bEnd: colRight; }
		return bEnd > bStart && mx >= bStart && mx <= bEnd;
	}

	local Function of Boolean is isLinkHit(Int is idx, Int is mx){
		if { linkCol < 0 || linkCol >= colWidthsPx:length() || idx < 0 || idx >= rows:length() } then { return false; }
		local Boolean is rowAct: if({ idx < rowCanActivate:length() }, { rowCanActivate:get(index: idx, default: true) }, { true });
		if { !rowAct } then { return false; }
		local Array of String is r: rows:get(index: idx);
		if { linkCol >= r:length() } then { return false; }
		local Int is cx: bounds:x;
		times linkCol { (Int is ci)
			cx: cx + colWidthsPx:get(index: ci, default: 0);
		}
		local Float is uiSf: activeTheme:sizes:uiScaleFactor;
		local Int is padX: px(pt: activeTheme:sizes:controlPaddingPt * uiSf) + 2;
		local Int is fpx: px(pt: activeTheme:sizes:baseTextPt * uiSf);
		local Int is maxW: colWidthsPx:get(index: linkCol, default: 0) - padX * 2;
		if { maxW <= 0 } then { return false; }
		local String is bText: if({ idx < rowBadgeTexts:length() }, { rowBadgeTexts:get(index: idx, default: '') }, { '' });
		local Boolean is bClick: if({ idx < rowBadgeClickables:length() }, { rowBadgeClickables:get(index: idx, default: false) }, { false });
		local Int is bfpx: if({ fpx - 1 < 9 }, { 9 }, { fpx - 1 });
		local Int is bw: if({ bText:length() > 0 }, { badgeWidthPx(text: bText, fontPx: bfpx, clickable: bClick) }, { 0 });
		local Int is availTextW: maxW - if({ bw > 0 }, { bw + 6 }, { 0 });
		if { availTextW < 8 } then { availTextW: maxW; }
		local Array of String is lines: wrapAndEllipsizeLines(text: r:get(index: linkCol), maxPx: availTextW, fpx: fpx, maxLines: 1);
		if { lines:length() == 0 } then { return false; }
		local Int is lw: DrawContext:measureWidth(text: lines:get(index: 0), pixelHeight: fpx);
		return mx >= cx + padX && mx <= cx + padX + lw;
	}

	## Handles the handle event callback with [ev].
	replace Function of Boolean is onHandleEvent(InputEvent is ev){
		local ParsedEvent is pe: ParsedEvent:from(ev: ev);
		if { pe:kind == 1 } then {
			if { reorderable && dragIdx >= 0 } then {
				local Int is dy: pe:y - dragStartY;
				if { dy < 0 } then { dy: -dy; }
				if { dy > 3 } then { dragMoved: true; }
				local Int is tgt: rowAtLocalY(relY: pe:y - bounds:y);
				if { tgt >= 0 } then { dragTargetIdx: tgt; }
				return true;
			}
			local Int is r: 0;
			while { r < cellWidgets:length() } {
				local Array of Node is rowW: cellWidgets:get(index: r);
				local Int is c: 0;
				while { c < rowW:length() } {
					if { hasWidgetAt(row: r, col: c) } then {
						rowW:get(index: c):onEvent(ev: ev);
					}
					c: c + 1;
				}
				r: r + 1;
			}
			local Int is nextHov: if({ bounds:contains(px: pe:x, py: pe:y) }, { rowAtLocalY(relY: pe:y - bounds:y) }, { -1 });
			local Boolean is ch: nextHov != hoverRow;
			hoverRow: nextHov;
			return ch;
		}

		if { pe:kind == 2 && pe:isRightButton() && !pe:pressed && bounds:contains(px: pe:x, py: pe:y) } then {
			local Int is rIdx: rowAtLocalY(relY: pe:y - bounds:y);
			if { rIdx >= 0 } then {
				selectedIndex: rIdx;
				local Function is rcb: onRowRightClick;
				rcb(rIdx, pe:x, pe:y);
				return true;
			}
		}

		if { pe:kind == 2 && pe:isLeftButton() && !pe:pressed && dragIdx >= 0 } then {
			local Int is srcIdx: dragIdx;
			local Int is dstIdx: dragTargetIdx;
			local Boolean is wasMoved: dragMoved;
			dragIdx: -1;
			dragTargetIdx: -1;
			dragMoved: false;
			if { wasMoved && dstIdx >= 0 && dstIdx != srcIdx } then {
				local Function is rcb: onReorder;
				rcb(srcIdx, dstIdx);
				return true;
			}
		}

		if { pe:kind == 2 && pe:isLeftButton() && bounds:contains(px: pe:x, py: pe:y) } then {
			if { pe:pressed && reorderable } then {
				local Float is uiSf: activeTheme:sizes:uiScaleFactor;
				local Int is gripHitW: px(pt: (activeTheme:sizes:controlPaddingPt + 18.0) * uiSf);
				if { pe:x < bounds:x + gripHitW } then {
					local Int is gIdx: rowAtLocalY(relY: pe:y - bounds:y);
					if { gIdx >= 0 } then {
						dragIdx: gIdx;
						dragTargetIdx: gIdx;
						dragStartY: pe:y;
						dragMoved: false;
						return true;
					}
				}
			}
			local Int is r: 0;
			while { r < cellWidgets:length() } {
				local Array of Node is rowW: cellWidgets:get(index: r);
				local Int is c: 0;
				while { c < rowW:length() } {
					if { hasWidgetAt(row: r, col: c) } then {
						local Node is w: rowW:get(index: c);
						if { w:bounds:contains(px: pe:x, py: pe:y) && w:onEvent(ev: ev) } then {
							return true;
						}
					}
					c: c + 1;
				}
				r: r + 1;
			}
			if { pe:pressed && reorderable } then {
				local Int is pIdx: rowAtLocalY(relY: pe:y - bounds:y);
				if { pIdx >= 0 } then {
					dragIdx: pIdx;
					dragTargetIdx: pIdx;
					dragStartY: pe:y;
					dragMoved: false;
					return true;
				}
			}
			if { !pe:pressed } then {
				local Int is idx: rowAtLocalY(relY: pe:y - bounds:y);
				if { idx >= 0 } then {
					if { isBadgeHit(idx: idx, mx: pe:x) } then {
						lastClickRow: -1;
						lastClickMs: 0;
						selectedIndex: idx;
						local Function is bcb: onBadgeClick;
						bcb(idx);
						return true;
					}
					local Boolean is linkHit: isLinkHit(idx: idx, mx: pe:x);
					local Int is nowMs: Time:monotonicMs();
					local Boolean is isDouble: linkHit || ((idx == lastClickRow) && (nowMs - lastClickMs <= 350));
					lastClickRow: if({ linkHit }, { -1 }, { idx });
					lastClickMs: if({ linkHit }, { 0 }, { nowMs });
					selectedIndex: idx;
					local Function is cb: onRowClick;
					cb(idx, pe:mods, isDouble);
					return true;
				}
			}
		}
		return false;
	}
}
