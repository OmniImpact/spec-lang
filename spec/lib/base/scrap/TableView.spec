#! Package base:scrap
#! Data grid / table widget with sticky sortable header, row selection, cell widgets,
#! and a standard [ScrollView] for the scrollable rows body.

Class of SewNode is TableView{
	replace [String] is namespace: ['base', 'scrap'];

	merge [[String]] is using: [
		['base', 'suit', KeyCode],
		['base', 'fabric', DrawContext],
		['base', 'sew', SewNode],
		['base', 'scrap', [ScrollView, TableBody, TextAlign]]
	];

	Array of String is columns: Array();
	Array of Float is colWidthsPt: Array();
	Array of Array of String is rows: Array();
	Int is selectedIndex: -1;
	Int is sortColumn: -1;
	Boolean is sortAscending: true;
	Boolean is sortable: true;
	Boolean is autoSort: true;
	Boolean is expand: false;
	TextAlign is headerAlign: TextAlign:LEFT;
	Array of TextAlign is headerAligns: Array();
	Array of Boolean is shrinkCols: Array();
	Int is flexCol: -1;
	Int is maxCellLines: 1;
	String is emptyText: '';
	Float is rowHeightPt: 0.0;
	Float is minWidthPt: 240.0;
	Float is heightPt: 200.0;
	Function is onSelect: local Function(Int is _idx){};
	Function is onSelectMod: local Function(Int is _idx, Int is _mods){};
	Function is onDoubleClick: local Function(Int is _idx){};
	Function is onSort: local Function(Int is _col, Boolean is _asc){};

	Array of Array of SewNode is cellWidgets: Array();
	Array of Array of Boolean is hasCellWidget: Array();
	Array of Array of String is sortKeys: Array();
	Array of Array of Int is sortNums: Array();
	Array of Array of Boolean is hasSortNum: Array();
	TableBody is bodyNode: TableBody();
	ScrollView is bodyScroll: ScrollView(child: TableBody());
	Array of Int is computedColWidthsPx: Array();
	Int is hoverCol: -1;
	Int is hoverDividerCol: -1;
	Int is resizeCol: -1;
	Int is resizeStartX: 0;
	Float is resizeStartWPt: 0.0;
	Boolean is didResizeDrag: false;
	Boolean is hovered: false;
	Boolean is focused: false;

	replace Function is init(
		Array of String is columns: Array(),
		Array of Float is colWidthsPt: Array(),
		Array of Array of String is rows: Array(),
		Int is selectedIndex: -1,
		Int is sortColumn: -1,
		Boolean is sortAscending: true,
		Boolean is sortable: true,
		Boolean is autoSort: true,
		Boolean is expand: false,
		TextAlign is headerAlign: TextAlign:LEFT,
		Array of TextAlign is headerAligns: Array(),
		Array of Boolean is shrinkCols: Array(),
		Int is flexCol: -1,
		Int is maxCellLines: 1,
		String is emptyText: '',
		Float is rowHeightPt: 0.0,
		Float is minWidthPt: 240.0,
		Float is heightPt: 200.0,
		Function is onSelect: local Function(Int is _idx){},
		Function is onSelectMod: local Function(Int is _idx, Int is _mods){},
		Function is onDoubleClick: local Function(Int is _idx){},
		Function is onSort: local Function(Int is _col, Boolean is _asc){}
	){
		:columns: columns;
		:colWidthsPt: colWidthsPt;
		:rows: rows;
		:selectedIndex: selectedIndex;
		:sortColumn: sortColumn;
		:sortAscending: sortAscending;
		:sortable: sortable;
		:autoSort: autoSort;
		:expand: expand;
		:headerAlign: headerAlign;
		:headerAligns: headerAligns;
		:shrinkCols: shrinkCols;
		:flexCol: flexCol;
		:maxCellLines: maxCellLines;
		:emptyText: emptyText;
		:rowHeightPt: rowHeightPt;
		:minWidthPt: minWidthPt;
		:heightPt: heightPt;
		:onSelect: onSelect;
		:onSelectMod: onSelectMod;
		:onDoubleClick: onDoubleClick;
		:onSort: onSort;
		:cellWidgets: Array();
		:hasCellWidget: Array();
		:sortKeys: Array();
		:sortNums: Array();
		:hasSortNum: Array();
		:bodyNode: TableBody(
			onRowClick: local Function(Int is rIdx, Int is mods, Boolean is isDouble){
				:selectedIndex: rIdx;
				local Function is cb: :onSelect;
				cb(rIdx);
				local Function is mcb: :onSelectMod;
				mcb(rIdx, mods);
				if({ isDouble }, {
					local Function is dcb: :onDoubleClick;
					dcb(rIdx);
				});
				:invalidate();
			}
		);
		:bodyScroll: ScrollView(child: bodyNode);
		:syncBodyState();
	}

	local Function of Int is baseColWidthPx(Int is colIdx){
		local Int is baseW: activeScale:px(pt: 110.0);
		if({ colIdx >= 0 && colIdx < colWidthsPt:length() }, {
			local Float is wPt: colWidthsPt:get(index: colIdx);
			if({ wPt > 0.0 }, {
				local Int is px: activeScale:px(pt: wPt);
				baseW: if({ px < 36 }, { 36 }, { px });
			});
		});
		return baseW;
	}

	local Function of Int is shrinkColWidthPx(Int is colIdx){
		local Int is fontPx: activeScale:px(pt: activeTheme:baseTextPt);
		local Int is padX: activeScale:px(pt: activeTheme:paddingPt);
		local Int is rh: :rowHeightPx();
		local String is hdrStr: if({ colIdx >= 0 && colIdx < columns:length() }, { columns:get(index: colIdx) }, { '' });
		local Int is maxW: DrawContext:measureWidth(text: hdrStr, pixelHeight: fontPx) + fontPx / 3 + padX;
		local Int is ri: 0;
		while({ ri < rows:length() }, {
			local Boolean is hasWgt: false;
			if({ ri < hasCellWidget:length() }, {
				local Array of Boolean is hb: hasCellWidget:get(index: ri);
				if({ colIdx < hb:length() && hb:get(index: colIdx) }, { hasWgt: true; });
			});
			if({ hasWgt }, {
				local SewNode is cwgt: cellWidgets:get(index: ri):get(index: colIdx);
				cwgt:applyTheme(theme: activeTheme);
				cwgt:setScale(scale: activeScale);
				local Size is csz: cwgt:measure(c: Constraints(minW: 0, maxW: 1000, minH: 0, maxH: rh));
				local Int is ww: csz:width + 8;
				if({ ww > maxW }, { maxW: ww; });
			}, {
				local Array of String is r: rows:get(index: ri);
				if({ colIdx < r:length() }, {
					local String is ct: r:get(index: colIdx);
					if({ ct != '' }, {
						local Int is tw: DrawContext:measureWidth(text: ct, pixelHeight: fontPx) + padX;
						if({ tw > maxW }, { maxW: tw; });
					});
				});
			});
			ri: ri + 1;
		});
		return if({ maxW < 28 }, { 28 }, { maxW });
	}

	local Function is syncBodyState(Int is availInnerW: 0){
		:bodyNode:columns: columns;
		:bodyNode:rows: rows;
		:bodyNode:cellWidgets: cellWidgets;
		:bodyNode:hasCellWidget: hasCellWidget;
		:bodyNode:rowHeight: :rowHeightPx();
		:bodyNode:maxCellLines: maxCellLines;
		:bodyNode:selectedIndex: selectedIndex;
		:bodyNode:emptyText: emptyText;
		local Array of Int is cwPx: Array();
		local Int is otherW: 0;
		local Int is i: 0;
		while({ i < columns:length() }, {
			local Boolean is doShrink: (i < shrinkCols:length() && shrinkCols:get(index: i));
			local Int is w: if({ doShrink }, { :shrinkColWidthPx(colIdx: i) }, { :baseColWidthPx(colIdx: i) });
			cwPx:add(item: w);
			if({ i != flexCol }, { otherW: otherW + w; });
			i: i + 1;
		});
		if({ flexCol >= 0 && flexCol < cwPx:length() && availInnerW > 0 }, {
			local Int is remW: availInnerW - otherW;
			local Int is minFlexW: activeScale:px(pt: 60.0);
			cwPx:set(index: flexCol, item: if({ remW > minFlexW }, { remW }, { minFlexW }));
		});
		:computedColWidthsPx: cwPx;
		:bodyNode:colWidthsPx: cwPx;
	}

	replace Function is applyTheme(Theme is theme){
		:activeTheme: theme;
		bodyScroll:applyTheme(theme: theme);
	}

	replace Function is setScale(Scale is scale){
		:activeScale: scale;
		bodyScroll:setScale(scale: scale);
	}

	replace Function is bindDirty(Function is cb){
		:dirtyListeners: Array([cb]);
		bodyScroll:bindDirty(cb: cb);
	}

	Function is clearCellWidgets(){
		:cellWidgets: Array();
		:hasCellWidget: Array();
		:syncBodyState();
		:invalidate();
	}

	Function is setCellWidget(Int is row, Int is col, SewNode is widget){
		if({ row < 0 || col < 0 }, { return; });
		while({ cellWidgets:length() <= row }, {
			:cellWidgets:add(item: Array());
			:hasCellWidget:add(item: Array());
		});
		local Array of SewNode is rw: cellWidgets:get(index: row);
		local Array of Boolean is hb: hasCellWidget:get(index: row);
		while({ rw:length() <= col }, {
			rw:add(item: SewNode());
			hb:add(item: false);
		});
		widget:applyTheme(theme: activeTheme);
		widget:setScale(scale: activeScale);
		rw:set(index: col, item: widget);
		hb:set(index: col, item: true);
		:syncBodyState();
		:invalidate();
	}

	Function is setRows(Array of Array of String is next){
		:rows: next;
		:cellWidgets: Array();
		:hasCellWidget: Array();
		:sortKeys: Array();
		:sortNums: Array();
		:hasSortNum: Array();
		if({ selectedIndex >= rows:length() }, {
			:selectedIndex: rows:length() - 1;
		});
		:bodyNode:hoverRow: -1;
		:bodyNode:lastClickRow: -1;
		:bodyNode:lastClickMs: 0;
		:syncBodyState();
		:invalidate();
	}

	Function is setSortKeys(Array of Array of String is next){
		:sortKeys: next;
	}

	Function is setSortNums(Array of Array of Int is next, Array of Array of Boolean is hasMask){
		:sortNums: next;
		:hasSortNum: hasMask;
	}

	Function is setCellSortKey(Int is row, Int is col, String is key){
		if({ row < 0 || col < 0 }, { return; });
		while({ sortKeys:length() <= row }, {
			:sortKeys:add(item: Array());
		});
		local Array of String is kr: sortKeys:get(index: row);
		while({ kr:length() <= col }, {
			kr:add(item: '');
		});
		kr:set(index: col, item: key);
	}

	Function is setCellSortNum(Int is row, Int is col, Int is num){
		if({ row < 0 || col < 0 }, { return; });
		while({ sortNums:length() <= row }, {
			:sortNums:add(item: Array());
			:hasSortNum:add(item: Array());
		});
		local Array of Int is nr: sortNums:get(index: row);
		local Array of Boolean is hr: hasSortNum:get(index: row);
		while({ nr:length() <= col }, {
			nr:add(item: 0);
			hr:add(item: false);
		});
		nr:set(index: col, item: num);
		hr:set(index: col, item: true);
	}

	Function is setSelectedIndex(Int is index){
		if({ index < -1 || index >= rows:length() }, { return; });
		:selectedIndex: index;
		:bodyNode:selectedIndex: index;
		:invalidate();
	}

	local Function of Int is rowHeightPx(){
		if({ rowHeightPt > 0.0 }, {
			local Int is h: activeScale:px(pt: rowHeightPt);
			return if({ h < 18 }, { 18 }, { h });
		});
		local Int is fontPx: activeScale:px(pt: activeTheme:baseTextPt);
		local Int is padPx: activeScale:px(pt: activeTheme:paddingPt);
		local Int is h: fontPx + padPx;
		local Int is minH: activeScale:px(pt: activeTheme:buttonHeightPt * 0.9);
		return if({ h > minH }, { h }, { minH });
	}

	local Function of Int is colWidthPx(Int is colIdx){
		if({ colIdx >= 0 && colIdx < computedColWidthsPx:length() }, {
			return computedColWidthsPx:get(index: colIdx);
		});
		return :baseColWidthPx(colIdx: colIdx);
	}

	local Function of Int is dividerHitAt(Int is x, Int is y){
		local Rect is b: bounds();
		local Int is bw: activeTheme:panelBorderPx(scaleFactor: activeScale:factor);
		local Int is rh: :rowHeightPx();
		if({ y < b:y + bw || y >= b:y + bw + rh }, { return -1; });
		local Int is cx: b:x + bw - bodyScroll:scrollX;
		local Int is i: 0;
		while({ i < columns:length() }, {
			cx: cx + :colWidthPx(colIdx: i);
			local Int is dist: if({ x >= cx }, { x - cx }, { cx - x });
			if({ dist <= 4 }, { return i; });
			i: i + 1;
		});
		return -1;
	}

	local Function of Int is totalColsWidthPx(){
		local Int is total: 0;
		local Int is i: 0;
		while({ i < columns:length() }, {
			total: total + :colWidthPx(colIdx: i);
			i: i + 1;
		});
		return total;
	}

	local Function of Int is compareStrings(String is a, String is b){
		local String is la: a:toLower();
		local String is lb: b:toLower();
		local Int is na: la:runeCount();
		local Int is nb: lb:runeCount();
		local Int is minN: if({ na < nb }, { na }, { nb });
		local Int is i: 0;
		while({ i < minN }, {
			local Int is ca: la:codePointAtRune(runeIndex: i);
			local Int is cb: lb:codePointAtRune(runeIndex: i);
			if({ ca < cb }, { return -1; });
			if({ ca > cb }, { return 1; });
			i: i + 1;
		});
		if({ na < nb }, { return -1; });
		if({ na > nb }, { return 1; });
		return 0;
	}

	local Function of Boolean is cellHasNum(Int is rowIdx, Int is colIdx){
		if({ rowIdx < 0 || rowIdx >= hasSortNum:length() || rowIdx >= sortNums:length() }, { return false; });
		local Array of Boolean is hr: hasSortNum:get(index: rowIdx);
		local Array of Int is nr: sortNums:get(index: rowIdx);
		if({ colIdx < 0 || colIdx >= hr:length() || colIdx >= nr:length() }, { return false; });
		return hr:get(index: colIdx);
	}

	local Function of String is cellSortKey(Int is rowIdx, Int is colIdx){
		if({ rowIdx >= 0 && rowIdx < sortKeys:length() }, {
			local Array of String is kr: sortKeys:get(index: rowIdx);
			if({ colIdx >= 0 && colIdx < kr:length() }, {
				return kr:get(index: colIdx);
			});
		});
		if({ rowIdx >= 0 && rowIdx < rows:length() }, {
			local Array of String is dr: rows:get(index: rowIdx);
			if({ colIdx >= 0 && colIdx < dr:length() }, {
				return dr:get(index: colIdx);
			});
		});
		return '';
	}

	local Function of Int is compareCellsAt(Int is rowA, Int is rowB, Int is colIdx){
		local Boolean is aNum: :cellHasNum(rowIdx: rowA, colIdx: colIdx);
		local Boolean is bNum: :cellHasNum(rowIdx: rowB, colIdx: colIdx);
		if({ aNum && bNum }, {
			local Int is va: sortNums:get(index: rowA):get(index: colIdx);
			local Int is vb: sortNums:get(index: rowB):get(index: colIdx);
			if({ va < vb }, { return -1; });
			if({ va > vb }, { return 1; });
			return 0;
		});
		local String is ka: :cellSortKey(rowIdx: rowA, colIdx: colIdx);
		local String is kb: :cellSortKey(rowIdx: rowB, colIdx: colIdx);
		return :compareStrings(a: ka, b: kb);
	}

	local Function of Boolean is rowShouldSwap(Int is rowA, Int is rowB, Int is colIdx, Boolean is ascending){
		local Int is c: :compareCellsAt(rowA: rowA, rowB: rowB, colIdx: colIdx);
		if({ c == 0 && colIdx != 0 }, {
			local Int is tie: :compareCellsAt(rowA: rowA, rowB: rowB, colIdx: 0);
			return tie > 0;
		});
		return if({ ascending }, { c > 0 }, { c < 0 });
	}

	Function is sortBy(Int is colIdx, Boolean is ascending){
		if({ colIdx < 0 || colIdx >= columns:length() }, { return; });
		:sortColumn: colIdx;
		:sortAscending: ascending;
		local Int is n: rows:length();
		local Array of Int is order: Array();
		local Int is i: 0;
		while({ i < n }, {
			order:add(item: i);
			i: i + 1;
		});

		i: 1;
		while({ i < n }, {
			local Int is keyIdx: order:get(index: i);
			local Int is j: i - 1;
			local Boolean is shifting: true;
			while({ j >= 0 && shifting }, {
				local Int is cmpIdx: order:get(index: j);
				if({ :rowShouldSwap(rowA: cmpIdx, rowB: keyIdx, colIdx: colIdx, ascending: ascending) }, {
					order:set(index: j + 1, item: cmpIdx);
					j: j - 1;
				}, {
					shifting: false;
				});
			});
			order:set(index: j + 1, item: keyIdx);
			i: i + 1;
		});

		local Array of Array of String is nextRows: Array();
		local Array of Array of String is nextKeys: Array();
		local Array of Array of Int is nextNums: Array();
		local Array of Array of Boolean is nextHasNum: Array();
		local Array of Array of SewNode is nextWidgets: Array();
		local Array of Array of Boolean is nextHasWidget: Array();
		local Boolean is hasK: sortKeys:length() == n;
		local Boolean is hasN: sortNums:length() == n && hasSortNum:length() == n;
		local Boolean is hasW: cellWidgets:length() == n && hasCellWidget:length() == n;
		local Int is nextSel: -1;
		i: 0;
		while({ i < n }, {
			local Int is src: order:get(index: i);
			if({ src == selectedIndex }, { nextSel: i; });
			nextRows:add(item: rows:get(index: src));
			if({ hasK }, { nextKeys:add(item: sortKeys:get(index: src)); });
			if({ hasN }, {
				nextNums:add(item: sortNums:get(index: src));
				nextHasNum:add(item: hasSortNum:get(index: src));
			});
			if({ hasW }, {
				nextWidgets:add(item: cellWidgets:get(index: src));
				nextHasWidget:add(item: hasCellWidget:get(index: src));
			});
			i: i + 1;
		});
		:rows: nextRows;
		if({ hasK }, { :sortKeys: nextKeys; });
		if({ hasN }, {
			:sortNums: nextNums;
			:hasSortNum: nextHasNum;
		});
		if({ hasW }, {
			:cellWidgets: nextWidgets;
			:hasCellWidget: nextHasWidget;
		});
		:selectedIndex: nextSel;
		:syncBodyState();
		:invalidate();
	}

	local Function of Int is headerColAtX(Int is x){
		local Rect is b: bounds();
		local Int is bw: activeTheme:panelBorderPx(scaleFactor: activeScale:factor);
		local Int is relX: x - (b:x + bw) + bodyScroll:scrollX;
		if({ relX < 0 }, { return -1; });
		local Int is cx: 0;
		local Int is i: 0;
		while({ i < columns:length() }, {
			local Int is cw: :colWidthPx(colIdx: i);
			if({ relX >= cx && relX < cx + cw }, { return i; });
			cx: cx + cw;
			i: i + 1;
		});
		return -1;
	}

	Function of Int is rowAtPoint(Int is x, Int is y){
		return bodyNode:rowAtPoint(x: x, y: y);
	}

	replace Function of Size is measure(Constraints is c){
		:syncBodyState();
		local Int is bw: activeTheme:panelBorderPx(scaleFactor: activeScale:factor);
		local Int is rh: :rowHeightPx();
		local Int is colsW: :totalColsWidthPx() + bw * 2;
		local Int is minW: activeScale:px(pt: minWidthPt);
		local Int is prefW: if({ colsW > minW }, { colsW }, { minW });
		if({ expand && c:maxW < 100000 && c:maxW > prefW }, { prefW: c:maxW; });
		local Int is prefH: if({ expand && c:maxH < 100000 }, {
			c:maxH
		}, {
			if({ heightPt > 0.0 }, {
				activeScale:px(pt: heightPt)
			}, {
				(rows:length() + 1) * rh + bw * 2
			})
		});
		local Int is outW: c:clampW(w: prefW);
		local Int is outH: c:clampH(h: prefH);
		local Int is innerW: if({ outW > bw * 2 }, { outW - bw * 2 }, { 0 });
		local Int is bodyH: if({ outH > bw * 2 + rh }, { outH - bw * 2 - rh }, { 0 });
		bodyScroll:measure(c: Constraints(minW: innerW, maxW: innerW, minH: 0, maxH: bodyH));
		desiredSize: Size(width: outW, height: outH);
		return desiredSize;
	}

	replace Function is arrange(Rect is bounds){
		layoutBounds: bounds;
		local Int is bw: activeTheme:panelBorderPx(scaleFactor: activeScale:factor);
		local Int is rh: :rowHeightPx();
		local Int is innerX: bounds:x + bw;
		local Int is innerY: bounds:y + bw + rh;
		local Int is innerW: if({ bounds:width > bw * 2 }, { bounds:width - bw * 2 }, { 0 });
		local Int is innerH: if({ bounds:height > bw * 2 + rh }, { bounds:height - bw * 2 - rh }, { 0 });
		:syncBodyState(availInnerW: innerW);
		bodyScroll:measure(c: Constraints(minW: innerW, maxW: innerW, minH: 0, maxH: innerH));
		bodyScroll:arrange(bounds: Rect(x: innerX, y: innerY, width: innerW, height: innerH));
	}

	replace Function is paint(DrawContext is ctx){
		local Rect is b: bounds();
		if({ b:width <= 0 || b:height <= 0 }, { return; });
		local Int is bw: activeTheme:panelBorderPx(scaleFactor: activeScale:factor);
		local Int is divPx: activeTheme:dividerPx(scaleFactor: activeScale:factor);
		local Int is rad: activeScale:px(pt: activeTheme:panelCornerRadiusPt);

		ctx:drawStyledBox(
			x: b:x, y: b:y, w: b:width, h: b:height,
			bgColor: activeTheme:surfaceBg, borderColor: activeTheme:panelBorderColorArgb(),
			thickness: bw, radius: rad, style: activeTheme:panelBorderStyle
		);

		local Int is innerX: b:x + bw;
		local Int is innerY: b:y + bw;
		local Int is innerW: b:width - bw * 2;
		local Int is innerH: b:height - bw * 2;
		if({ innerW <= 0 || innerH <= 0 }, { return; });

		local Int is rh: :rowHeightPx();
		local Int is fontPx: activeScale:px(pt: activeTheme:baseTextPt);
		local Int is padX: activeScale:px(pt: activeTheme:paddingPt);

		:syncBodyState(availInnerW: innerW);
		ctx:setClip(x: innerX, y: innerY, w: innerW, h: innerH);

		# Sticky Header row
		local Int is hdrH: if({ rh < innerH }, { rh }, { innerH });
		local Int is bodyH: if({ innerH > hdrH }, { innerH - hdrH }, { 0 });
		bodyScroll:measure(c: Constraints(minW: innerW, maxW: innerW, minH: 0, maxH: bodyH));
		bodyScroll:arrange(bounds: Rect(x: innerX, y: innerY + hdrH, width: innerW, height: bodyH));
		ctx:fillRect(x: innerX, y: innerY, w: innerW, h: hdrH, color: activeTheme:hoverBg);
		local Int is cx: innerX - bodyScroll:scrollX;
		local Int is ci: 0;
		while({ ci < columns:length() }, {
			local Int is cw: :colWidthPx(colIdx: ci);
			if({ sortable && ci == hoverCol }, {
				ctx:fillRect(x: cx, y: innerY, w: cw, h: hdrH, color: activeTheme:activeBg);
			});
			local String is colText: columns:get(index: ci);
			if({ ci == sortColumn }, {
				local String is ind: if({ sortAscending }, { String:fromCodePoint(code: 9652) }, { String:fromCodePoint(code: 9662) });
				colText: colText . ' ' . ind;
			});
			local TextAlign is colAlign: if({ ci < headerAligns:length() }, { headerAligns:get(index: ci) }, { headerAlign });
			local Int is cellPad: padX / 2;
			local Int is textX: cx + cellPad;
			if({ colAlign != TextAlign:LEFT }, {
				local Int is hdrW: ctx:measureTextWidth(text: colText, pixelHeight: fontPx, bold: true);
				if({ colAlign == TextAlign:CENTER }, {
					local Int is centeredX: cx + (cw - hdrW) / 2;
					if({ centeredX > textX }, { textX: centeredX; });
				}, {
					local Int is rightX: cx + cw - cellPad - hdrW;
					if({ rightX > textX }, { textX: rightX; });
				});
			});
			ctx:setClip(x: cx, y: innerY, w: cw, h: hdrH);
			ctx:drawText(
				x: textX,
				y: innerY + (hdrH - fontPx) / 2,
				text: colText,
				color: activeTheme:textPrimary,
				pixelHeight: fontPx,
				bold: true,
				italic: false,
				mono: false
			);
			ctx:clearClip();
			if({ divPx > 0 && ci + 1 < columns:length() }, {
				ctx:drawDivider(
					x: cx + cw - divPx, y: innerY + 2, w: divPx, h: hdrH - 4,
					color: activeTheme:dividerColorArgb(), thickness: divPx, style: activeTheme:dividerStyle
				);
			});
			cx: cx + cw;
			ci: ci + 1;
		});
		if({ divPx > 0 && hdrH < innerH }, {
			ctx:drawDivider(
				x: innerX, y: innerY + hdrH - divPx, w: innerW, h: divPx,
				color: activeTheme:dividerColorArgb(), thickness: divPx, style: activeTheme:dividerStyle
			);
		});

		# Scrollable rows body via standard ScrollView
		bodyScroll:paint(ctx: ctx);

		ctx:clearClip();
		if({ focused && bw > 0 }, {
			ctx:drawStyledBox(
				x: b:x, y: b:y, w: b:width, h: b:height,
				bgColor: 0, borderColor: activeTheme:textAccent,
				thickness: bw, radius: rad, style: activeTheme:panelBorderStyle
			);
		});
	}

	replace Function of Boolean is onPointerMove(Int is x, Int is y){
		if({ !:containsPoint(x: x, y: y) }, {
			if({ hoverCol != -1 || hoverDividerCol != -1 || hovered }, {
				:hoverCol: -1;
				:hoverDividerCol: -1;
				:hovered: false;
				bodyScroll:clearHover();
				:invalidate();
			});
			return false;
		});
		:hovered: true;
		local Rect is b: bounds();
		local Int is bw: activeTheme:panelBorderPx(scaleFactor: activeScale:factor);
		local Int is rh: :rowHeightPx();
		local Int is hdrBot: b:y + bw + rh;
		local Int is nextCol: -1;
		local Int is nextDiv: :dividerHitAt(x: x, y: y);
		if({ y >= b:y + bw && y < hdrBot }, {
			if({ nextDiv < 0 }, { nextCol: :headerColAtX(x: x); });
			bodyScroll:clearHover();
		}, {
			bodyScroll:onPointerMove(x: x, y: y);
		});
		if({ nextCol != hoverCol || nextDiv != hoverDividerCol }, {
			:hoverCol: nextCol;
			:hoverDividerCol: nextDiv;
			:invalidate();
		});
		return true;
	}

	replace Function is clearHover(){
		bodyScroll:clearHover();
		if({ hoverCol != -1 || hoverDividerCol != -1 || hovered }, {
			:hoverCol: -1;
			:hoverDividerCol: -1;
			:hovered: false;
			:invalidate();
		});
	}

	replace Function of Boolean is onPointerDrag(Int is x, Int is y, Int is mods: 0){
		if({ resizeCol >= 0 }, {
			local Float is scf: if({ activeScale:factor > 0.0 }, { activeScale:factor }, { 1.0 });
			local Float is deltaPt: ((x - resizeStartX) as Float) / scf;
			local Float is nextPt: resizeStartWPt + deltaPt;
			if({ nextPt < 36.0 }, { nextPt: 36.0; });
			while({ colWidthsPt:length() <= resizeCol }, {
				:colWidthsPt:add(item: 110.0);
			});
			:colWidthsPt:set(index: resizeCol, item: nextPt);
			:didResizeDrag: true;
			:syncBodyState();
			:arrange(bounds: bounds());
			:invalidate();
			return true;
		});
		local Int is divHit: :dividerHitAt(x: x, y: y);
		if({ divHit >= 0 }, {
			:resizeCol: divHit;
			:resizeStartX: x;
			:resizeStartWPt: if({ divHit < colWidthsPt:length() && colWidthsPt:get(index: divHit) > 0.0 }, { colWidthsPt:get(index: divHit) }, { 110.0 });
			:didResizeDrag: false;
			return true;
		});
		return bodyScroll:onPointerDrag(x: x, y: y, mods: mods);
	}

	replace Function of Boolean is onPointerUp(Int is x, Int is y){
		if({ resizeCol >= 0 }, {
			:resizeCol: -1;
			return true;
		});
		return bodyScroll:onPointerUp(x: x, y: y);
	}

	replace Function of Boolean is onPointerClickMod(Int is x, Int is y, Int is mods: 0){
		if({ !:containsPoint(x: x, y: y) }, { return false; });
		if({ didResizeDrag }, {
			:didResizeDrag: false;
			return true;
		});
		if({ :dividerHitAt(x: x, y: y) >= 0 }, { return true; });
		local Rect is b: bounds();
		local Int is bw: activeTheme:panelBorderPx(scaleFactor: activeScale:factor);
		local Int is rh: :rowHeightPx();
		local Int is hdrBot: b:y + bw + rh;
		if({ y >= b:y + bw && y < hdrBot }, {
			if({ sortable }, {
				local Int is colIdx: :headerColAtX(x: x);
				if({ colIdx >= 0 }, {
					local Boolean is nextAsc: if({ sortColumn == colIdx }, { !sortAscending }, { true });
					if({ autoSort }, {
						:sortBy(colIdx: colIdx, ascending: nextAsc);
					}, {
						:sortColumn: colIdx;
						:sortAscending: nextAsc;
						:invalidate();
					});
					local Function is scb: :onSort;
					scb(colIdx, nextAsc);
				});
			});
			return true;
		});
		return bodyScroll:onPointerClickMod(x: x, y: y, mods: mods);
	}

	replace Function of Boolean is onScroll(Int is deltaY){
		return bodyScroll:onScroll(deltaY: deltaY);
	}

	replace Function of Boolean is onScrollX(Int is deltaX){
		return bodyScroll:onScrollX(deltaX: deltaX);
	}

	replace Function of Boolean is onKey(Int is key, Int is mods){
		if({ !focused || rows:length() == 0 }, { return false; });
		if({ KeyCode:isEnter(key: key) && selectedIndex >= 0 && selectedIndex < rows:length() }, {
			local Function is dcb: :onDoubleClick;
			dcb(selectedIndex);
			return true;
		});
		local Int is n: rows:length();
		local Int is next: selectedIndex;
		if({ key == KeyCode:UP }, {
			next: if({ selectedIndex > 0 }, { selectedIndex - 1 }, { 0 });
		}, {
		if({ key == KeyCode:DOWN }, {
			next: if({ selectedIndex + 1 < n }, { selectedIndex + 1 }, { n - 1 });
		}, {
		if({ key == KeyCode:HOME }, {
			next: 0;
		}, {
		if({ key == KeyCode:END }, {
			next: n - 1;
		}, {
		if({ key == KeyCode:PAGE_UP || key == KeyCode:PAGE_DOWN }, {
			local Int is bw: activeTheme:panelBorderPx(scaleFactor: activeScale:factor);
			local Int is rh: :rowHeightPx();
			local Int is bodyH: bounds():height - bw * 2 - rh;
			local Int is step: if({ rh > 0 && bodyH > 0 }, { bodyH / rh }, { 5 });
			if({ step < 1 }, { step: 1; });
			local Int is base: if({ selectedIndex < 0 }, { 0 }, { selectedIndex });
			next: if({ key == KeyCode:PAGE_UP }, { base - step }, { base + step });
			if({ next < 0 }, { next: 0; });
			if({ next >= n }, { next: n - 1; });
		}, {
			return false;
		}); }); }); }); });
		if({ next != selectedIndex }, {
			:selectedIndex: next;
			:bodyNode:selectedIndex: next;
			local Rect is sb: bodyScroll:bounds();
			local Int is rh: :rowHeightPx();
			local Int is viewH: sb:height;
			if({ viewH > 0 && rh > 0 }, {
				local Int is topY: next * rh;
				local Int is botY: topY + rh;
				local Int is curY: bodyScroll:scrollY;
				local Int is nextY: curY;
				if({ topY < curY }, {
					nextY: topY;
				}, {
					if({ botY > curY + viewH }, {
						nextY: botY - viewH;
					});
				});
				if({ nextY != curY }, {
					:bodyScroll:scrollY: nextY;
					:bodyScroll:arrange(bounds: sb);
				});
			});
			local Function is cb: :onSelect;
			cb(next);
			local Function is mcb: :onSelectMod;
			mcb(next, mods);
			:invalidate();
		});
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
		if({ !:containsPoint(x: x, y: y) }, { return CursorShape:DEFAULT; });
		if({ resizeCol >= 0 || hoverDividerCol >= 0 }, { return CursorShape:EW_RESIZE; });
		local Rect is b: bounds();
		local Int is bw: activeTheme:panelBorderPx(scaleFactor: activeScale:factor);
		local Int is rh: :rowHeightPx();
		if({ sortable && y >= b:y + bw && y < b:y + bw + rh && hoverCol >= 0 }, { return CursorShape:POINTER; });
		return bodyScroll:cursorAt(x: x, y: y);
	}
}
