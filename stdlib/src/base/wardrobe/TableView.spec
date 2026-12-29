#! Package base:wardrobe
#! Data grid / table widget with sticky sortable header, column resize dividers,
#! row selection, cell widgets, and a [ScrollView] body.

Class of Node is TableView{
	replace [String] is namespace: ['base', 'wardrobe'];

	merge [[String]] is using: [
		['base', 'signal', ListEmitter],
		['base', 'struct', Array],
		['base', 'suit', [InputEvent, KeyCode]],
		['base', 'fabric', [DrawContext]],
		['base', 'suit', [EffectConfig]],
		['base', 'suit', 'layout', [Node, Size, Rect, Constraints]],
		['base', 'scrap', [ScrollView, ParsedEvent, as Triangle()]],
		['base', 'wardrobe', [TableBody, TableRow, TextAlign]]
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
	Boolean is reorderable: false;
	TextAlign is headerAlign: TextAlign:LEFT;
	Array of TextAlign is headerAligns: Array();
	Int is flexCol: -1;
	Int is linkCol: -1;
	Int is maxCellLines: 1;
	String is emptyText: '';
	Float is rowHeightPt: 0.0;
	Float is minWidthPt: 240.0;
	Float is heightPt: 0.0;
	Function is onSelect: local Function(Int is _idx){};
	Function is onSelectKey: local Function(String is _key){};
	Function is onSelectMod: local Function(Int is _idx, Int is _mods){};
	Function is onDoubleClick: local Function(Int is _idx){};
	Function is onActivateKey: local Function(String is _key){};
	Function is onBadgeClickKey: local Function(String is _key){};
	Function is onRightClickRow: local Function(Int is _idx, Int is _x, Int is _y){};
	Function is onSort: local Function(Int is _col, Boolean is _asc){};
	Function is onReorder: local Function(Int is _from, Int is _to){};

	local Array of Array of Node is cellWidgets: Array();
	local Array of Array of Boolean is hasCellWidget: Array();
	local Array of Array of String is sortKeys: Array();
	local Array of Array of Int is sortNums: Array();
	local Array of Array of Boolean is hasSortNum: Array();
	local Array of String is rowKeys: Array();
	local String is selectedKey: '';
	local TableBody is bodyNode: ();
	local ScrollView is bodyScroll: ();
	local Array of Int is computedColWidthsPx: Array();
	local Int is hoverCol: -1;
	local Int is hoverDividerCol: -1;
	local Int is resizeCol: -1;
	local Int is resizeStartX: 0;
	local Float is resizeStartWPt: 0.0;
	local Boolean is userResized: false;
	local Boolean is userResizedTarget: false;
	local Boolean is didResizeDrag: false;
	local Boolean is focused: false;
	local Boolean is needsBodyArrange: false;

	## Initializes a new [TableView] instance with [columns].
	replace Function is init(
		Array of String is columns: Array(),
		Array of Float is colWidthsPt: Array(),
		Array of Array of String is rows: Array(),
		ListEmitter of Array of String is rowsEmitter: (),
		ListEmitter of TableRow is tableRowsEmitter: (),
		Int is selectedIndex: -1,
		Int is sortColumn: -1,
		Boolean is sortAscending: true,
		Boolean is sortable: true,
		Boolean is autoSort: true,
		Boolean is expand: false,
		Boolean is reorderable: false,
		TextAlign is headerAlign: TextAlign:LEFT,
		Array of TextAlign is headerAligns: Array(),
		Int is flexCol: -1,
		Int is linkCol: -1,
		Int is maxCellLines: 1,
		String is emptyText: '',
		Float is rowHeightPt: 0.0,
		Float is minWidthPt: 240.0,
		Float is heightPt: 0.0,
		Function is onSelect: local Function(Int is _idx){},
		Function is onSelectKey: local Function(String is _key){},
		Function is onSelectMod: local Function(Int is _idx, Int is _mods){},
		Function is onDoubleClick: local Function(Int is _idx){},
		Function is onActivateKey: local Function(String is _key){},
		Function is onBadgeClickKey: local Function(String is _key){},
		Function is onRightClickRow: local Function(Int is _idx, Int is _x, Int is _y){},
		Function is onSort: local Function(Int is _col, Boolean is _asc){},
		Function is onReorder: local Function(Int is _from, Int is _to){},
		String is tooltip: ''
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
		:reorderable: reorderable;
		:headerAlign: headerAlign;
		:headerAligns: headerAligns;
		:flexCol: flexCol;
		:linkCol: linkCol;
		:maxCellLines: maxCellLines;
		:emptyText: emptyText;
		:rowHeightPt: rowHeightPt;
		:minWidthPt: minWidthPt;
		:heightPt: heightPt;
		:onSelect: onSelect;
		:onSelectKey: onSelectKey;
		:onSelectMod: onSelectMod;
		:onDoubleClick: onDoubleClick;
		:onActivateKey: onActivateKey;
		:onBadgeClickKey: onBadgeClickKey;
		:onRightClickRow: onRightClickRow;
		:onSort: onSort;
		:onReorder: onReorder;
		:tooltip: tooltip;

		bodyNode: TableBody(
			onRowClick: local Function(Int is rIdx, Int is mods, Boolean is isDouble){
				:selectedIndex: rIdx;
				if { rIdx >= 0 && rIdx < rowKeys:length() } then {
					selectedKey: rowKeys:get(index: rIdx, default: '');
					local Function is kcb: :onSelectKey;
					kcb(selectedKey);
				}
				local Function is cb: :onSelect;
				cb(rIdx);
				local Function is mcb: :onSelectMod;
				mcb(rIdx, mods);
				if { isDouble } then {
					local Boolean is canAct: if({ rIdx >= 0 && rIdx < bodyNode:rowCanActivate:length() }, {
						bodyNode:rowCanActivate:get(index: rIdx, default: true)
					}, { true });
					if { canAct } then {
						local Function is dcb: :onDoubleClick;
						dcb(rIdx);
						if { rIdx >= 0 && rIdx < rowKeys:length() } then {
							local Function is akcb: :onActivateKey;
							akcb(rowKeys:get(index: rIdx, default: ''));
						}
					}
				}
			},
			onRowRightClick: local Function(Int is rIdx, Int is x, Int is y){
				:selectedIndex: rIdx;
				local Function is rcb: :onRightClickRow;
				rcb(rIdx, x, y);
			}
		);
		bodyNode:reorderable: reorderable;
		bodyNode:onBadgeClick: local Function(Int is rIdx){
			:selectedIndex: rIdx;
			if { rIdx >= 0 && rIdx < rowKeys:length() } then {
				selectedKey: rowKeys:get(index: rIdx, default: '');
				local Function is kcb: :onSelectKey;
				kcb(selectedKey);
				local Function is bcb: :onBadgeClickKey;
				bcb(selectedKey);
			}
			local Function is scb: :onSelect;
			scb(rIdx);
		};
		bodyNode:onReorder: local Function(Int is fromIdx, Int is toIdx){
			local Function is cb: onReorder;
			cb(fromIdx, toIdx);
		};
		bodyScroll: ScrollView(child: bodyNode, horizontal: true, compact: true, showEndCaps: true, showJumpButtons: true);
		:addChild(child: bodyScroll);
		bodyNode:rowTintKinds: Array();
		bodyNode:rowTextTintKinds: Array();
		bodyNode:cellTextTintKinds: Array();
		bodyNode:rowMuted: Array();
		bodyNode:rowCanActivate: Array();
		bodyNode:rowBadgeTexts: Array();
		bodyNode:rowBadgeClickables: Array();
		bodyNode:linkCol: linkCol;
		if { rows:length() == 0 } then {
			local [TableRow] is initTRows: tableRowsEmitter:current();
			if { initTRows:length() > 0 } then {
				setTableRows(next: Array(initTRows));
			} else {
				local [Array of String] is initRows: rowsEmitter:current();
				if { initRows:length() > 0 } then {
					:rows: Array(initRows);
				}
				:trackSignal(slot: 'rows', emitter: rowsEmitter, collector: rowsEmitter:collect(onEmit: local Function([Array of String] is next){
					setRows(next: Array(next));
					:invalidate();
				}));
			}
			:trackSignal(slot: 'tableRows', emitter: tableRowsEmitter, collector: tableRowsEmitter:collect(onEmit: local Function([TableRow] is next){
				setTableRows(next: Array(next));
				:invalidate();
			}));
		}
		if { autoSort && sortColumn >= 0 && sortColumn < columns:length() } then {
			:sortByColumn(col: sortColumn, ascending: sortAscending);
		}
		:syncBody();
	}

	## Enables or disables drag-to-reorder row grips.
	Function is setReorderable(Boolean is next){
		reorderable: next;
		bodyNode:reorderable: next;
		:invalidate();
	}

	## Returns `true` if this node can accept keyboard focus.
	replace Function of Boolean is canFocus(){ return visible; }
	## Returns `true` if this node currently holds keyboard focus.
	replace Function of Boolean is isFocused(){ return focused; }
	## Updates keyboard focus state to [next].
	replace Function is setFocused(Boolean is next){ focused: next; }

	local Function is syncBody(){
		bodyNode:columns: columns;
		bodyNode:rows: rows;
		bodyNode:cellWidgets: cellWidgets;
		bodyNode:hasCellWidget: hasCellWidget;
		bodyNode:selectedIndex: selectedIndex;
		bodyNode:maxCellLines: maxCellLines;
		bodyNode:emptyText: emptyText;
		bodyNode:rowHeight: :rowHeightPx();
	}

	## Replaces all table rows and clears cell widgets and sort metadata.
	Function is setRows(Array of Array of String is next){
		rows: next;
		cellWidgets: Array();
		hasCellWidget: Array();
		sortKeys: Array();
		sortNums: Array();
		hasSortNum: Array();
		rowKeys: Array();
		if { selectedIndex >= rows:length() } then {
			selectedIndex: rows:length() - 1;
		}
		bodyNode:rowTintKinds: Array();
		bodyNode:rowTextTintKinds: Array();
		bodyNode:cellTextTintKinds: Array();
		bodyNode:rowMuted: Array();
		bodyNode:rowBadgeTexts: Array();
		bodyNode:rowBadgeClickables: Array();
		if { autoSort && sortColumn >= 0 && sortColumn < columns:length() } then {
			:sortByColumn(col: sortColumn, ascending: sortAscending);
		}
		:syncBody();
		bodyNode:invalidateMeasureCache();
		bodyScroll:markLayoutDirty();
		needsBodyArrange: true;
		:markLayoutDirty();
	}

	## Replaces all table rows from structured [TableRow] payloads, applying numeric sort keys,
	## row tints, and restoring selection by [TableRow:rowKey] before sorting once.
	Function is setTableRows(Array of TableRow is next){
		local Array of Array of String is cellRows: Array();
		local Array of Array of Int is nextSortNums: Array();
		local Array of Array of Boolean is nextHasSort: Array();
		local Array of Int is nextTints: Array();
		local Array of String is nextKeys: Array();
		local Array of Boolean is nextCanAct: Array();
		local Array of String is nextBadgeTexts: Array();
		local Array of Boolean is nextBadgeClicks: Array();
		local Int is restoredIdx: -1;
		times next:length() { (Int is i)
			local TableRow is tr: next:get(index: i, default: TableRow());
			cellRows:add(item: tr:cells);
			nextSortNums:add(item: tr:sortNums);
			nextHasSort:add(item: tr:hasSortNum);
			nextTints:add(item: tr:rowTintKind);
			nextKeys:add(item: tr:rowKey);
			nextCanAct:add(item: tr:canActivate);
			nextBadgeTexts:add(item: tr:badgeText);
			nextBadgeClicks:add(item: tr:badgeClickable);
			if { selectedKey != '' && tr:rowKey == selectedKey } then {
				restoredIdx: i;
			}
		}
		rows: cellRows;
		cellWidgets: Array();
		hasCellWidget: Array();
		sortKeys: Array();
		sortNums: nextSortNums;
		hasSortNum: nextHasSort;
		rowKeys: nextKeys;
		bodyNode:rowTintKinds: nextTints;
		bodyNode:rowCanActivate: nextCanAct;
		bodyNode:rowBadgeTexts: nextBadgeTexts;
		bodyNode:rowBadgeClickables: nextBadgeClicks;
		bodyNode:linkCol: linkCol;
		bodyNode:rowTextTintKinds: Array();
		bodyNode:cellTextTintKinds: Array();
		bodyNode:rowMuted: Array();
		if { selectedKey != '' } then {
			selectedIndex: restoredIdx;
			if { restoredIdx < 0 } then { selectedKey: ''; }
		} else if { selectedIndex >= rows:length() } then {
			selectedIndex: rows:length() - 1;
		}
		if { autoSort && sortColumn >= 0 && sortColumn < columns:length() } then {
			:sortByColumn(col: sortColumn, ascending: sortAscending);
		}
		:syncBody();
		bodyNode:invalidateMeasureCache();
		bodyScroll:markLayoutDirty();
		needsBodyArrange: true;
		:markLayoutDirty();
	}

	## Returns the current row index containing [widget], or `-1` if not found.
	Function of Int is rowOfWidget(Node is widget){
		local Int is r: 0;
		while { r < cellWidgets:length() } {
			local Array of Node is rW: cellWidgets:get(index: r);
			local Array of Boolean is rH: hasCellWidget:get(index: r);
			local Int is c: 0;
			while { c < rW:length() && c < rH:length() } {
				if { rH:get(index: c) && rW:get(index: c) == widget } then {
					return r;
				}
				c: c + 1;
			}
			r: r + 1;
		}
		return -1;
	}

	## Sets an explicit string sort key for cell ([row], [col]), re-sorting if sorted by [col].
	Function is setCellSortKey(Int is row, Int is col, String is key){
		while { sortKeys:length() <= row } { sortKeys:add(item: Array()); }
		local Array of String is rk: sortKeys:get(index: row);
		while { rk:length() <= col } { rk:add(item: ''); }
		rk:set(index: col, item: key);
		if { autoSort && sortColumn == col } then {
			:sortByColumn(col: sortColumn, ascending: sortAscending);
		}
	}

	## Sets an explicit numeric sort value for cell ([row], [col]), re-sorting if sorted by [col].
	Function is setCellSortNum(Int is row, Int is col, Int is num){
		while { sortNums:length() <= row } {
			sortNums:add(item: Array());
			hasSortNum:add(item: Array());
		}
		local Array of Int is rn: sortNums:get(index: row);
		local Array of Boolean is rh: hasSortNum:get(index: row);
		while { rn:length() <= col } {
			rn:add(item: 0);
			rh:add(item: false);
		}
		rn:set(index: col, item: num);
		rh:set(index: col, item: true);
		if { autoSort && sortColumn == col } then {
			:sortByColumn(col: sortColumn, ascending: sortAscending);
		}
	}

	## Updates numeric sort metadata for the row currently holding [widget] and re-sorts if needed.
	Function is setCellSortNumForWidget(Node is widget, Int is col, Int is num){
		local Int is row: :rowOfWidget(widget: widget);
		if { row >= 0 } then { :setCellSortNum(row: row, col: col, num: num); }
	}

	## Updates string sort metadata for the row currently holding [widget] and re-sorts if needed.
	Function is setCellSortKeyForWidget(Node is widget, Int is col, String is key){
		local Int is row: :rowOfWidget(widget: widget);
		if { row >= 0 } then { :setCellSortKey(row: row, col: col, key: key); }
	}

	## Attaches a custom [Node] widget to cell ([row], [col]) with optional sort metadata.
	Function is setCellWidget(Int is row, Int is col, Node is widget, String is sortKey: '', Int is sortNum: 0, Boolean is hasSortNum: false){
		while { cellWidgets:length() <= row } {
			cellWidgets:add(item: Array());
			hasCellWidget:add(item: Array());
		}
		local Array of Node is rW: cellWidgets:get(index: row);
		local Array of Boolean is rH: hasCellWidget:get(index: row);
		while { rW:length() <= col } {
			rW:add(item: Node());
			rH:add(item: false);
		}
		rW:set(index: col, item: widget);
		rH:set(index: col, item: true);
		bodyNode:invalidateMeasureCache();
		bodyScroll:markLayoutDirty();
		needsBodyArrange: true;
		:markLayoutDirty();
		if { sortKey != '' } then { :setCellSortKey(row: row, col: col, key: sortKey); }
		if { hasSortNum } then { :setCellSortNum(row: row, col: col, num: sortNum); }
		widget:applyTheme(theme: activeTheme);
		widget:setScale(scale: activeScale);
		bodyNode:rowTintKinds: Array();
		bodyNode:rowTextTintKinds: Array();
		bodyNode:cellTextTintKinds: Array();
		bodyNode:rowMuted: Array();
		bodyNode:rowBadgeTexts: Array();
		bodyNode:rowBadgeClickables: Array();
		if { autoSort && sortColumn >= 0 && sortColumn < columns:length() } then {
			:sortByColumn(col: sortColumn, ascending: sortAscending);
		}
		:syncBody();
		bodyNode:invalidateMeasureCache();
		bodyScroll:markLayoutDirty();
		needsBodyArrange: true;
		:markLayoutDirty();
	}

	## Sets faint semantic row tinting (`0` = none, `1` = positive, `2` = neutral, `3` = alert, `-1` = negative) for [row].
	Function is setRowTintKind(Int is row, Int is tintKind){
		if { row < 0 } then { return; }
		while { bodyNode:rowTintKinds:length() <= row } { bodyNode:rowTintKinds:add(item: 0); }
		bodyNode:rowTintKinds:set(index: row, item: tintKind);
	}

	## Sets semantic row text coloring (`0` = default, `1` = positive, `2` = neutral, `3` = alert, `-1` = negative) for [row].
	Function is setRowTextTintKind(Int is row, Int is tintKind){
		if { row < 0 } then { return; }
		while { bodyNode:rowTextTintKinds:length() <= row } { bodyNode:rowTextTintKinds:add(item: 0); }
		bodyNode:rowTextTintKinds:set(index: row, item: tintKind);
	}

	## Sets semantic per-cell text coloring (`0` = default, `1` = positive, `2` = neutral, `3` = alert, `-1` = negative) for ([row], [col]).
	Function is setCellTextTintKind(Int is row, Int is col, Int is tintKind){
		if { row < 0 || col < 0 } then { return; }
		while { bodyNode:cellTextTintKinds:length() <= row } { bodyNode:cellTextTintKinds:add(item: Array()); }
		local Array of Int is rCells: bodyNode:cellTextTintKinds:get(index: row);
		while { rCells:length() <= col } { rCells:add(item: 0); }
		rCells:set(index: col, item: tintKind);
	}

	## Sets faded/muted text state for [row].
	Function is setRowMuted(Int is row, Boolean is muted){
		if { row < 0 } then { return; }
		while { bodyNode:rowMuted:length() <= row } { bodyNode:rowMuted:add(item: false); }
		bodyNode:rowMuted:set(index: row, item: muted);
	}

	## Updates [selectedIndex] and syncs [TableBody].
	Function is setSelectedIndex(Int is index){
		if { index < -1 || index >= rows:length() } then { return; }
		selectedIndex: index;
		bodyNode:selectedIndex: index;
	}

	local Function of Int is compareStrings(String is a, String is b){
		local String is la: a:toLower();
		local String is lb: b:toLower();
		local Int is na: la:runeCount();
		local Int is nb: lb:runeCount();
		local Int is minN: if({ na < nb }, { na }, { nb });
		local Int is i: 0;
		while { i < minN } {
			local Int is ca: la:codePointAtRune(runeIndex: i);
			local Int is cb: lb:codePointAtRune(runeIndex: i);
			if { ca < cb } then { return -1; }
			if { ca > cb } then { return 1; }
			i: i + 1;
		}
		if { na < nb } then { return -1; }
		if { na > nb } then { return 1; }
		return 0;
	}

	local Function of Boolean is cellHasNum(Int is rowIdx, Int is colIdx){
		if { rowIdx < 0 || rowIdx >= hasSortNum:length() || rowIdx >= sortNums:length() } then { return false; }
		local Array of Boolean is hr: hasSortNum:get(index: rowIdx);
		if { colIdx < 0 || colIdx >= hr:length() } then { return false; }
		return hr:get(index: colIdx);
	}

	local Function of Int is cellSortNumAt(Int is rowIdx, Int is colIdx){
		return sortNums:get(index: rowIdx):get(index: colIdx);
	}

	local Function of String is cellSortKeyAt(Int is rowIdx, Int is colIdx){
		if { rowIdx >= 0 && rowIdx < sortKeys:length() } then {
			local Array of String is rk: sortKeys:get(index: rowIdx);
			if { colIdx >= 0 && colIdx < rk:length() && rk:get(index: colIdx) != '' } then {
				return rk:get(index: colIdx);
			}
		}
		local Array of String is r: rows:get(index: rowIdx);
		return if({ colIdx >= 0 && colIdx < r:length() }, { r:get(index: colIdx) }, { '' });
	}

	local Function of Int is compareRowsAt(Int is rowA, Int is rowB, Int is colIdx){
		if { :cellHasNum(rowIdx: rowA, colIdx: colIdx) && :cellHasNum(rowIdx: rowB, colIdx: colIdx) } then {
			local Int is na: :cellSortNumAt(rowIdx: rowA, colIdx: colIdx);
			local Int is nb: :cellSortNumAt(rowIdx: rowB, colIdx: colIdx);
			if { na < nb } then { return -1; }
			if { na > nb } then { return 1; }
			return 0;
		}
		return :compareStrings(a: :cellSortKeyAt(rowIdx: rowA, colIdx: colIdx), b: :cellSortKeyAt(rowIdx: rowB, colIdx: colIdx));
	}

	local Function is swapRowData(Int is i, Int is j){
		local Array of String is ri: rows:get(index: i);
		rows:set(index: i, item: rows:get(index: j));
		rows:set(index: j, item: ri);
		if { i < cellWidgets:length() && j < cellWidgets:length() } then {
			local Array of Node is wi: cellWidgets:get(index: i);
			cellWidgets:set(index: i, item: cellWidgets:get(index: j));
			cellWidgets:set(index: j, item: wi);
			local Array of Boolean is hi: hasCellWidget:get(index: i);
			hasCellWidget:set(index: i, item: hasCellWidget:get(index: j));
			hasCellWidget:set(index: j, item: hi);
		}
		if { i < sortKeys:length() && j < sortKeys:length() } then {
			local Array of String is ki: sortKeys:get(index: i);
			sortKeys:set(index: i, item: sortKeys:get(index: j));
			sortKeys:set(index: j, item: ki);
		}
		if { i < sortNums:length() && j < sortNums:length() } then {
			local Array of Int is ni: sortNums:get(index: i);
			sortNums:set(index: i, item: sortNums:get(index: j));
			sortNums:set(index: j, item: ni);
			local Array of Boolean is nhi: hasSortNum:get(index: i);
			hasSortNum:set(index: i, item: hasSortNum:get(index: j));
			hasSortNum:set(index: j, item: nhi);
		}
		if { i < bodyNode:rowTintKinds:length() && j < bodyNode:rowTintKinds:length() } then {
			local Int is ti: bodyNode:rowTintKinds:get(index: i);
			bodyNode:rowTintKinds:set(index: i, item: bodyNode:rowTintKinds:get(index: j));
			bodyNode:rowTintKinds:set(index: j, item: ti);
		}
		if { i < rowKeys:length() && j < rowKeys:length() } then {
			local String is ki: rowKeys:get(index: i);
			rowKeys:set(index: i, item: rowKeys:get(index: j));
			rowKeys:set(index: j, item: ki);
		}
		if { i < bodyNode:rowCanActivate:length() && j < bodyNode:rowCanActivate:length() } then {
			local Boolean is ai: bodyNode:rowCanActivate:get(index: i);
			bodyNode:rowCanActivate:set(index: i, item: bodyNode:rowCanActivate:get(index: j));
			bodyNode:rowCanActivate:set(index: j, item: ai);
		}
		if { i < bodyNode:rowBadgeTexts:length() && j < bodyNode:rowBadgeTexts:length() } then {
			local String is bt: bodyNode:rowBadgeTexts:get(index: i);
			bodyNode:rowBadgeTexts:set(index: i, item: bodyNode:rowBadgeTexts:get(index: j));
			bodyNode:rowBadgeTexts:set(index: j, item: bt);
		}
		if { i < bodyNode:rowBadgeClickables:length() && j < bodyNode:rowBadgeClickables:length() } then {
			local Boolean is bc: bodyNode:rowBadgeClickables:get(index: i);
			bodyNode:rowBadgeClickables:set(index: i, item: bodyNode:rowBadgeClickables:get(index: j));
			bodyNode:rowBadgeClickables:set(index: j, item: bc);
		}
		if { selectedIndex == i } then { selectedIndex: j; } else {
			if { selectedIndex == j } then { selectedIndex: i; }
		}
	}

	## Sorts rows by column [col] (using numeric/key metadata when present) when [autoSort] is enabled.
	Function is sortByColumn(Int is col, Boolean is ascending){
		if { col < 0 || col >= columns:length() } then { return; }
		sortColumn: col;
		sortAscending: ascending;
		if { autoSort && rows:length() > 1 } then {
			local Int is n: rows:length();
			while { cellWidgets:length() > 0 && cellWidgets:length() < n } {
				cellWidgets:add(item: Array());
				hasCellWidget:add(item: Array());
			}
			while { sortKeys:length() > 0 && sortKeys:length() < n } { sortKeys:add(item: Array()); }
			while { sortNums:length() > 0 && sortNums:length() < n } {
				sortNums:add(item: Array());
				hasSortNum:add(item: Array());
			}
			while { bodyNode:rowTintKinds:length() > 0 && bodyNode:rowTintKinds:length() < n } {
				bodyNode:rowTintKinds:add(item: 0);
			}
			while { rowKeys:length() > 0 && rowKeys:length() < n } {
				rowKeys:add(item: '');
			}
			local Int is i: 0;
			while { i < n - 1 } {
				local Int is j: i + 1;
				while { j < n } {
					local Int is cmp: :compareRowsAt(rowA: i, rowB: j, colIdx: col);
					local Boolean is swap: if({ ascending }, { cmp > 0 }, { cmp < 0 });
					if { swap } then {
						:swapRowData(i: i, j: j);
					}
					j: j + 1;
				}
				i: i + 1;
			}
			bodyNode:rowTextTintKinds: Array();
			bodyNode:cellTextTintKinds: Array();
			bodyNode:rowMuted: Array();
			:syncBody();
			bodyNode:layoutDirty: true;
			layoutDirty: true;
		}
	}

	local Function of Int is rowHeightPx(){
		local Float is uiSf: activeTheme:sizes:uiScaleFactor;
		if { rowHeightPt > 0.0 } then {
			local Int is h: :px(pt: rowHeightPt * uiSf);
			return if({ h < 18 }, { 18 }, { h });
		}
		local Int is fpx: :px(pt: activeTheme:sizes:baseTextPt * uiSf);
		local Int is pad: :px(pt: activeTheme:sizes:compactControlPaddingPt * uiSf);
		local Int is h: fpx + pad * 2 + 4;
		return if({ h < 20 }, { 20 }, { h });
	}

	local Function of Int is headerHeightPx(){
		local Int is h: :rowHeightPx() + 2;
		return if({ h < 22 }, { 22 }, { h });
	}

	local Function of Array of Int is computeColWidths(Int is availW){
		local Float is uiSf: activeTheme:sizes:uiScaleFactor;
		local Int is n: columns:length();
		local Array of Int is out: Array();
		if { n == 0 } then { return out; }
		local Int is padX: :px(pt: activeTheme:sizes:controlPaddingPt * uiSf) * 2 + 8;
		local Int is fpx: :px(pt: activeTheme:sizes:baseTextPt * uiSf);
		local Int is sumW: 0;
		local Int is i: 0;
		while { i < n } {
			local Int is cw: if({ i < colWidthsPt:length() && colWidthsPt:get(index: i) > 0.0 }, {
				:px(pt: colWidthsPt:get(index: i) * uiSf)
			}, {
				DrawContext:measureWidth(text: columns:get(index: i), pixelHeight: fpx) + padX + 12
			});
			if { cw < 36 } then { cw: 36; }
			out:add(item: cw);
			sumW: sumW + cw;
			i: i + 1;
		}
		if { availW > 0 } then {
			local Int is emPx: :px(pt: activeTheme:sizes:baseTextPt * uiSf);
			local Int is fitW: availW - emPx;
			if { fitW < 0 } then { fitW: 0; }
			local Int is targetCol: if({ flexCol >= 0 && flexCol < n }, { flexCol }, { n - 1 });
			if { fitW > sumW } then {
				local Int is extra: fitW - sumW;
				out:set(index: targetCol, item: out:get(index: targetCol) + extra);
				if { resizeCol != targetCol } then { userResizedTarget: false; }
			} else {
				if { !userResizedTarget && resizeCol != targetCol && fitW < sumW } then {
					local Int is minFlexW: :px(pt: 90.0 * uiSf);
					local Int is curW: out:get(index: targetCol);
					local Int is nextW: curW - (sumW - fitW);
					if { nextW < minFlexW } then { nextW: minFlexW; }
					if { nextW < curW } then { out:set(index: targetCol, item: nextW); }
				}
			}
		}
		return out;
	}

	## Measures the desired size of this node within [c].
	replace Function of Size is onMeasure(Constraints is c){
		local Float is uiSf: activeTheme:sizes:uiScaleFactor;
		local Int is minW: :px(pt: minWidthPt * uiSf);
		local Array of Int is cws: :computeColWidths(availW: 0);
		local Int is sumW: 2;
		local Int is i: 0;
		while { i < cws:length() } {
			sumW: sumW + cws:get(index: i);
			i: i + 1;
		}
		if { cws:length() > 0 } then {
			sumW: sumW + :px(pt: activeTheme:sizes:baseTextPt * uiSf);
		}
		local Int is prefW: if({ sumW > minW }, { sumW }, { minW });
		local Int is hdrH: :headerHeightPx();
		local Int is prefH: if({ heightPt > 0.0 }, { :px(pt: heightPt * uiSf) }, { hdrH + rows:length() * :rowHeightPx() + 4 });
		return Size(width: c:clampW(w: prefW), height: c:clampH(h: prefH));
	}

	## Arranges this node and its children inside [bounds].
	replace Function is onArrange(Rect is bounds){
		needsBodyArrange: false;
		local Int is ins: 1;
		local Int is hdrH: :headerHeightPx();
		local Int is innerW: bounds:width - ins * 2;
		local Int is innerH: bounds:height - ins * 2 - hdrH;
		if { innerW < 0 } then { innerW: 0; }
		if { innerH < 0 } then { innerH: 0; }
		local Int is emPx: if({ columns:length() > 0 }, { :px(pt: activeTheme:sizes:baseTextPt * activeTheme:sizes:uiScaleFactor) }, { 0 });
		computedColWidthsPx: :computeColWidths(availW: innerW);
		bodyNode:colWidthsPx: computedColWidthsPx;
		bodyNode:trailingPadPx: emPx;
		bodyNode:rowHeight: :rowHeightPx();
		local Size is bsz: bodyNode:measure(c: Constraints(minW: 0, maxW: Constraints:UNBOUNDED, minH: 0, maxH: Constraints:UNBOUNDED));
		bodyNode:layoutDirty: true;
		local Int is visW: innerW;
		if { bsz:height > innerH } then {
			local Int is sbW: bodyScroll:scrollbarSizePx();
			visW: innerW - sbW;
			if { visW < 0 } then { visW: 0; }
			computedColWidthsPx: :computeColWidths(availW: visW);
			bodyNode:colWidthsPx: computedColWidthsPx;
		}
		if { resizeCol >= 0 && columns:length() > 0 } then {
			local Int is colSum: 0;
			local Int is ci: 0;
			while { ci < computedColWidthsPx:length() } {
				colSum: colSum + computedColWidthsPx:get(index: ci);
				ci: ci + 1;
			}
			local Int is keepPad: (bodyScroll:scrollX + visW) - colSum;
			bodyNode:trailingPadPx: if({ keepPad > emPx }, { keepPad }, { emPx });
		}
		bodyScroll:measure(c: Constraints(minW: innerW, maxW: innerW, minH: innerH, maxH: innerH));
		bodyNode:layoutDirty: true;
		bodyScroll:layoutDirty: true;
		bodyScroll:arrange(bounds: Rect(x: bounds:x + ins, y: bounds:y + ins + hdrH, width: innerW, height: innerH));
	}

	## Paints this node onto [ctx].
	replace Function is onPaint(DrawContext is ctx){
		if { bounds:width <= 0 || bounds:height <= 0 } then { return; }
		if { needsBodyArrange } then { :onArrange(bounds: bounds); }
		local Float is uiSf: activeTheme:sizes:uiScaleFactor;
		local Float is sf: activeScale:factor * uiSf;
		local EffectConfig is fx: if({ focused }, { activeTheme:effects:containerFocus }, { EffectConfig() });
		activeTheme:surface:render(ctx: ctx, x: bounds:x, y: bounds:y, w: bounds:width, h: bounds:height, scaleFactor: sf, effect: fx);

		local Int is ins: 1;
		local Int is hdrH: :headerHeightPx();
		local Int is hx: bounds:x + ins;
		local Int is hy: bounds:y + ins;
		local Int is hw: bounds:width - ins * 2;
		if { hw <= 0 } then { return; }

		activeTheme:panel:render(ctx: ctx, x: hx, y: hy, w: hw, h: hdrH, scaleFactor: sf);

		local Int is fpx: :px(pt: activeTheme:sizes:baseTextPt * uiSf);
		local Int is th: DrawContext:measureHeight(pixelHeight: fpx);
		local Int is padX: :px(pt: activeTheme:sizes:controlPaddingPt * uiSf) + 2;
		local Int is fg: activeTheme:foreground:background:fill:baseColorA():toArgb();
		local Int is divCol: activeTheme:foreground:background:fill:baseColorA():withAlphaByte(a: 45):toArgb();

		ctx:setClip(x: hx, y: hy, w: hw, h: hdrH);
		local Int is cx: hx - bodyScroll:scrollX;
		local Int is i: 0;
		while { i < columns:length() && i < computedColWidthsPx:length() } {
			local Int is cw: computedColWidthsPx:get(index: i);
			if { i == hoverCol && sortable } then {
				activeTheme:highlight:render(ctx: ctx, x: cx, y: hy, w: cw, h: hdrH, scaleFactor: sf);
			}
			local String is title: columns:get(index: i);
			local Int is tw: DrawContext:measureWidth(text: title, pixelHeight: fpx);
			local TextAlign is al: if({ i < headerAligns:length() }, { headerAligns:get(index: i) }, { headerAlign });
			local Int is tx: match(on: al, when: [
				TextAlign:CENTER: { cx + (cw - tw) / 2 },
				TextAlign:RIGHT:  { cx + cw - padX - tw },
				else:             { cx + padX }
			]);
			ctx:drawText(x: tx, y: hy + (hdrH - th) / 2, text: title, color: fg, pixelHeight: fpx, bold: true);

			if { sortable && i == sortColumn } then {
				local Int is aw: :px(pt: 6.0 * uiSf);
				if { aw < 6 } then { aw: 6; }
				local Int is ah: :px(pt: 4.0 * uiSf);
				if { ah < 4 } then { ah: 4; }
				local Int is dir: if({ sortAscending }, { Triangle:UP }, { Triangle:DOWN });
				Triangle:draw(ctx: ctx, x: cx + cw - padX - aw, y: hy + (hdrH - ah) / 2, w: aw, h: ah, color: fg, direction: dir);
			}

			if { i < columns:length() } then {
				ctx:fillRect(x: cx + cw - 1, y: hy + 3, w: 1, h: hdrH - 6, color: divCol);
			}
			cx: cx + cw;
			i: i + 1;
		}
		ctx:fillRect(x: hx, y: hy + hdrH - 1, w: hw, h: 1, color: divCol);
		ctx:clearClip();
	}

	local Function of Int is dividerAtX(Int is mx){
		if { mx < bounds:x + 1 || mx >= bounds:x + bounds:width - 1 } then { return -1; }
		local Int is cx: bounds:x + 1 - bodyScroll:scrollX;
		local Int is i: 0;
		while { i < computedColWidthsPx:length() } {
			cx: cx + computedColWidthsPx:get(index: i);
			if { mx >= cx - 4 && mx <= cx + 4 } then { return i; }
			i: i + 1;
		}
		return -1;
	}

	local Function of Int is colAtX(Int is mx){
		if { mx < bounds:x + 1 || mx >= bounds:x + bounds:width - 1 } then { return -1; }
		local Int is cx: bounds:x + 1 - bodyScroll:scrollX;
		local Int is i: 0;
		while { i < computedColWidthsPx:length() } {
			local Int is cw: computedColWidthsPx:get(index: i);
			if { mx >= cx && mx < cx + cw } then { return i; }
			cx: cx + cw;
			i: i + 1;
		}
		return -1;
	}

	## Computes/returns cursor at (`Int`) from [x], [y].
	replace Function of Int is cursorAt(Int is x, Int is y){
		if { !visible || !:containsPoint(x: x, y: y) } then { return 0; }
		if { resizeCol >= 0 || hoverDividerCol >= 0 } then { return 3; }
		local Int is hy: bounds:y + 1;
		local Int is hdrH: :headerHeightPx();
		if { y >= hy && y < hy + hdrH && :dividerAtX(mx: x) >= 0 } then { return 3; }
		return bodyScroll:cursorAt(x: x, y: y);
	}

	## Captures active column-resize pointer events before forwarding to the body [ScrollView].
	replace Function of Boolean is onEvent(InputEvent is ev){
		if { !visible } then { return false; }
		if { resizeCol >= 0 } then {
			local ParsedEvent is pe: ParsedEvent:from(ev: ev);
			if { pe:kind == 1 || (pe:kind == 2 && pe:isLeftButton()) } then {
				return :onHandleEvent(ev: ev);
			}
		}
		local Int is i: children:length() - 1;
		while { i >= 0 } {
			if { children:get(index: i):onEvent(ev: ev) } then { return true; }
			i: i - 1;
		}
		return :onHandleEvent(ev: ev);
	}

	local Function is beginHeaderResize(Int is divC, Int is mouseX){
		local Float is uiSf: activeTheme:sizes:uiScaleFactor;
		local Float is divScale: activeScale:factor * uiSf;
		if { divScale > 0.0 } then {
			local Int is ci: 0;
			while { ci < computedColWidthsPx:length() } {
				while { colWidthsPt:length() <= ci } { colWidthsPt:add(item: 80.0); }
				colWidthsPt:set(index: ci, item: (:computedColWidthsPx:get(index: ci) as Float) / divScale);
				ci: ci + 1;
			}
			userResized: true;
		}
		resizeCol: divC;
		resizeStartX: mouseX;
		didResizeDrag: false;
		local Int is curPx: if({ divC < computedColWidthsPx:length() }, { computedColWidthsPx:get(index: divC) }, { 80 });
		resizeStartWPt: (curPx as Float) / divScale;
	}

	## Handles the handle event callback with [ev].
	replace Function of Boolean is onHandleEvent(InputEvent is ev){
		local ParsedEvent is pe: ParsedEvent:from(ev: ev);
		local Int is ins: 1;
		local Int is hdrH: :headerHeightPx();
		local Int is hy: bounds:y + ins;

		if { pe:kind == 1 } then {
			if { resizeCol >= 0 } then {
				local Float is uiSf: activeTheme:sizes:uiScaleFactor;
				local Int is dx: pe:x - resizeStartX;
				local Float is dxPt: (dx as Float) / (activeScale:factor * uiSf);
				local Float is nextW: resizeStartWPt + dxPt;
				if { nextW < 36.0 } then { nextW: 36.0; }
				while { colWidthsPt:length() <= resizeCol } {
					colWidthsPt:add(item: 80.0);
				}
				colWidthsPt:set(index: resizeCol, item: nextW);
				didResizeDrag: true;
				layoutDirty: true;
				:onArrange(bounds: bounds);
				return true;
			}
			if { bounds:contains(px: pe:x, py: pe:y) && pe:y >= hy && pe:y < hy + hdrH } then {
				local Int is divC: :dividerAtX(mx: pe:x);
				hoverDividerCol: divC;
				hoverCol: if({ divC >= 0 }, { -1 }, { :colAtX(mx: pe:x) });
				return true;
			}
			local Boolean is hadHov: hoverCol >= 0 || hoverDividerCol >= 0;
			hoverCol: -1;
			hoverDividerCol: -1;
			return hadHov;
		}

		if { pe:kind == 2 && pe:isLeftButton() && pe:pressed } then {
			if { bounds:contains(px: pe:x, py: pe:y) && pe:y >= hy && pe:y < hy + hdrH } then {
				local Int is divC: :dividerAtX(mx: pe:x);
				if { divC >= 0 } then {
					beginHeaderResize(divC: divC, mouseX: pe:x);
					return true;
				}
			}
		}

		if { pe:kind == 2 && pe:isLeftButton() && !pe:pressed } then {
			if { resizeCol >= 0 } then {
				local Int is finishedCol: resizeCol;
				resizeCol: -1;
				if { didResizeDrag } then {
					didResizeDrag: false;
					local Int is targetCol: if({ flexCol >= 0 && flexCol < columns:length() }, { flexCol }, { columns:length() - 1 });
					if { finishedCol == targetCol } then {
						local Int is colSum: 0;
						local Int is ci: 0;
						while { ci < computedColWidthsPx:length() } {
							colSum: colSum + computedColWidthsPx:get(index: ci);
							ci: ci + 1;
						}
						local Int is emPx: :px(pt: activeTheme:sizes:baseTextPt * activeTheme:sizes:uiScaleFactor);
						local Int is innerW: bounds:width - 2;
						local Int is sbW: if({ bodyNode:bounds:height > bounds:height - 2 - hdrH }, { bodyScroll:scrollbarSizePx() }, { 0 });
						userResizedTarget: colSum > (innerW - sbW - emPx);
					}
					layoutDirty: true;
					:onArrange(bounds: bounds);
					return true;
				}
			}
			if { sortable && bounds:contains(px: pe:x, py: pe:y) && pe:y >= hy && pe:y < hy + hdrH } then {
				local Int is col: :colAtX(mx: pe:x);
				if { col >= 0 } then {
					local Boolean is nextAsc: if({ sortColumn == col }, { !sortAscending }, { true });
					:sortByColumn(col: col, ascending: nextAsc);
					local Function is scb: onSort;
					scb(col, nextAsc);
					return true;
				}
			}
		}

		if { pe:kind == 4 && pe:pressed && focused && rows:length() > 0 } then {
			local Int is n: rows:length();
			if { pe:key == KeyCode:UP } then {
				local Int is next: if({ selectedIndex <= 0 }, { 0 }, { selectedIndex - 1 });
				:setSelectedIndex(index: next);
				local Function is cb: onSelect;
				cb(next);
				return true;
			}
			if { pe:key == KeyCode:DOWN } then {
				local Int is next: if({ selectedIndex < 0 }, { 0 }, { if({ selectedIndex >= n - 1 }, { n - 1 }, { selectedIndex + 1 }) });
				:setSelectedIndex(index: next);
				local Function is cb: onSelect;
				cb(next);
				return true;
			}
		}
		return :consumePointerOrGesture(ev: ev, includeAxis: true);
	}
}
