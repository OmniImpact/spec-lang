#! Package base:suit:layout
#! Uniform multi-column grid layout container with configurable column/row gaps.

Class of Node is Grid{
	replace [String] is namespace: ['base', 'suit', 'layout'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'signal', [BoolEmitter, FloatEmitter]],
		['base', 'suit', AccessibleRole],
		['base', 'suit', 'layout', [Node, Size, Rect, Constraints]]
	];

	Int is columns: 2;
	Float is colGapPt: 6.0;
	Float is rowGapPt: 6.0;
	Boolean is fitColumns: false;
	local Array of Int is cachedColWidths: Array();

	## Returns the semantic accessibility role (`CONTAINER`).
	replace Function of AccessibleRole is accessibleRole(){ return AccessibleRole:CONTAINER; }

	## Initializes a new [Grid] instance with [children].
	replace Function is init(
		Array of Node is children: Array(),
		Int is columns: 2,
		Float is colGapPt: 6.0,
		Float is rowGapPt: 6.0,
		Boolean is fitColumns: false,
		Boolean | BoolEmitter is visible: true,
		Boolean | BoolEmitter is enabled: true,
		Float | FloatEmitter is marginPt: 0.0
	){
		:columns: if({ columns < 1 }, { 1 }, { columns });
		:colGapPt: colGapPt;
		:rowGapPt: rowGapPt;
		:fitColumns: fitColumns;
		bindVisible(prop: visible);
		bindEnabled(prop: enabled);
		bindMarginPt(prop: marginPt);
		local Int is i: 0;
		while { i < children:length() } {
			addChild(child: children:get(index: i));
			i: i + 1;
		}
	}

	## Replaces all child nodes with [children] and marks layout dirty.
	Function is setChildren(Array of Node is children){
		clearChildren();
		local Int is i: 0;
		while { i < children:length() } {
			addChild(child: children:get(index: i));
			i: i + 1;
		}
		markLayoutDirty();
	}

	local Function of Array of Node is visibleChildren(){
		local Array of Node is vis: Array();
		local Int is i: 0;
		while { i < children:length() } {
			local Node is ch: children:get(index: i);
			if { ch:visible } then { vis:add(item: ch); }
			i: i + 1;
		}
		return vis;
	}

	## Measures the desired size of this node within [c].
	replace Function of Size is onMeasure(Constraints is c){
		local Int is padX: px(pt: padLeftPt) + px(pt: padRightPt);
		local Int is padY: px(pt: padTopPt) + px(pt: padBottomPt);
		local Array of Node is vis: visibleChildren();
		local Int is count: vis:length();
		if { count == 0 } then { return Size(width: c:clampW(w: padX), height: c:clampH(h: padY)); }
		local Constraints is inner: c:deflate(dw: padX, dh: padY);
		local Int is cols: if({ columns < 1 }, { 1 }, { columns });
		local Int is cg: px(pt: colGapPt);
		local Int is rg: px(pt: rowGapPt);
		if { fitColumns } then {
			local Array of Int is colWidths: Array();
			local Int is ci: 0;
			while { ci < cols } {
				colWidths:add(item: 0);
				ci: ci + 1;
			}
			local Constraints is freeC: (minW: 0, maxW: Constraints:UNBOUNDED, minH: 0, maxH: inner:maxH);
			local Int is rows: (count + cols - 1) / cols;
			local Int is totalH: 0;
			local Int is r: 0;
			while { r < rows } {
				local Int is rowH: 0;
				local Int is col: 0;
				while { col < cols } {
					local Int is idx: r * cols + col;
					if { idx < count } then {
						local Size is sz: vis:get(index: idx):measure(c: freeC);
						if { sz:height > rowH } then { rowH: sz:height; }
						if { sz:width > colWidths:get(index: col) } then { colWidths:set(index: col, item: sz:width); }
					}
					col: col + 1;
				}
				totalH: totalH + rowH;
				if { r > 0 } then { totalH: totalH + rg; }
				r: r + 1;
			}
			local Int is totalW: cg * (cols - 1);
			ci: 0;
			while { ci < cols } {
				totalW: totalW + colWidths:get(index: ci);
				ci: ci + 1;
			}
			cachedColWidths: colWidths;
			return Size(width: c:clampW(w: totalW + padX), height: c:clampH(h: totalH + padY));
		}
		local Int is cellW: 0;
		if { inner:isBoundedW() } then {
			local Int is remW: inner:maxW - cg * (cols - 1);
			if { remW < 0 } then { remW: 0; }
			cellW: remW / cols;
		}
		local Constraints is cellC: if({ cellW > 0 }, {
			Constraints(minW: cellW, maxW: cellW, minH: 0, maxH: inner:maxH)
		}, {
			Constraints(minW: 0, maxW: inner:maxW, minH: 0, maxH: inner:maxH)
		});

		local Int is rows: (count + cols - 1) / cols;
		local Int is totalH: 0;
		local Int is maxColW: cellW;
		local Int is r: 0;
		while { r < rows } {
			local Int is rowH: 0;
			local Int is col: 0;
			while { col < cols } {
				local Int is idx: r * cols + col;
				if { idx < count } then {
					local Size is sz: vis:get(index: idx):measure(c: cellC);
					if { sz:height > rowH } then { rowH: sz:height; }
					if { sz:width > maxColW } then { maxColW: sz:width; }
				}
				col: col + 1;
			}
			totalH: totalH + rowH;
			if { r > 0 } then { totalH: totalH + rg; }
			r: r + 1;
		}
		local Int is totalW: maxColW * cols + cg * (cols - 1);
		return Size(width: c:clampW(w: totalW + padX), height: c:clampH(h: totalH + padY));
	}

	local Function of Array of Int is computeColWidthsFromDesired(Array of Node is vis, Int is cols){
		local Array of Int is colWidths: Array();
		local Int is ci: 0;
		while { ci < cols } {
			colWidths:add(item: 0);
			ci: ci + 1;
		}
		local Int is count: vis:length();
		local Int is rows: (count + cols - 1) / cols;
		local Int is r: 0;
		while { r < rows } {
			local Int is c: 0;
			while { c < cols } {
				local Int is idx: r * cols + c;
				if { idx < count } then {
					local Int is w: vis:get(index: idx):desiredSize:width;
					if { w > colWidths:get(index: c) } then { colWidths:set(index: c, item: w); }
				}
				c: c + 1;
			}
			r: r + 1;
		}
		return colWidths;
	}

	## Arranges this node and its children inside [bounds].
	replace Function is onArrange(Rect is bounds){
		local Array of Node is vis: visibleChildren();
		local Int is count: vis:length();
		if { count == 0 } then { return; }
		local Rect is inner: contentRect(bounds: bounds);
		local Int is cols: if({ columns < 1 }, { 1 }, { columns });
		local Int is cg: px(pt: colGapPt);
		local Int is rg: px(pt: rowGapPt);
		if { fitColumns } then {
			local Array of Int is colWidths: if({ cachedColWidths:length() == cols }, { cachedColWidths }, {
				computeColWidthsFromDesired(vis: vis, cols: cols)
			});
			local Int is sumW: cg * (cols - 1);
			local Int is si: 0;
			while { si < cols } {
				sumW: sumW + colWidths:get(index: si);
				si: si + 1;
			}
			if { sumW < inner:width && cols > 0 } then {
				local Int is lastIdx: cols - 1;
				colWidths:set(index: lastIdx, item: colWidths:get(index: lastIdx) + (inner:width - sumW));
			} else if { sumW > inner:width && cols > 0 } then {
				local Int is lastIdx: cols - 1;
				local Int is shrunk: colWidths:get(index: lastIdx) - (sumW - inner:width);
				colWidths:set(index: lastIdx, item: if({ shrunk > 24 }, { shrunk }, { 24 }));
			}
			local Array of Int is colX: Array();
			local Int is curX: 0;
			local Int is ci: 0;
			while { ci < cols } {
				colX:add(item: curX);
				curX: curX + colWidths:get(index: ci) + cg;
				ci: ci + 1;
			}
			local Int is rows: (count + cols - 1) / cols;
			local Int is yOff: 0;
			local Int is r: 0;
			while { r < rows } {
				local Int is rowH: 0;
				local Int is col: 0;
				while { col < cols } {
					local Int is idx: r * cols + col;
					if { idx < count } then {
						local Int is chH: vis:get(index: idx):desiredSize:height;
						if { chH > rowH } then { rowH: chH; }
					}
					col: col + 1;
				}
				col: 0;
				while { col < cols } {
					local Int is idx: r * cols + col;
					if { idx < count } then {
						local Node is ch: vis:get(index: idx);
						local Size is sz: ch:desiredSize;
						local Int is cy: inner:y + yOff + (rowH - sz:height) / 2;
						ch:arrange(bounds: Rect(x: inner:x + colX:get(index: col), y: cy, width: sz:width, height: sz:height));
					}
					col: col + 1;
				}
				yOff: yOff + rowH + rg;
				r: r + 1;
			}
			return;
		}
		local Int is availW: inner:width - cg * (cols - 1);
		if { availW < 0 } then { availW: 0; }
		local Int is cellW: availW / cols;
		local Int is rows: (count + cols - 1) / cols;
		local Int is yOff: 0;
		local Int is r: 0;
		while { r < rows } {
			local Int is rowH: 0;
			local Int is col: 0;
			while { col < cols } {
				local Int is idx: r * cols + col;
				if { idx < count } then {
					local Size is sz: vis:get(index: idx):measure(c: Constraints(minW: cellW, maxW: cellW, minH: 0, maxH: inner:height));
					if { sz:height > rowH } then { rowH: sz:height; }
				}
				col: col + 1;
			}
			col: 0;
			while { col < cols } {
				local Int is idx: r * cols + col;
				if { idx < count } then {
					vis:get(index: idx):arrange(bounds: Rect(x: inner:x + col * (cellW + cg), y: inner:y + yOff, width: cellW, height: rowH));
				}
				col: col + 1;
			}
			yOff: yOff + rowH + rg;
			r: r + 1;
		}
	}
}
