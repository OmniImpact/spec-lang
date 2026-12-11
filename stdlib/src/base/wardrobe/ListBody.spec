#! Package base:wardrobe
#! Scrollable row body node used inside [ListView] (wrapped in a compact [ScrollView]).

Class of Node is ListBody{
	replace [String] is namespace: ['base', 'wardrobe'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'suit', InputEvent],
		['base', 'fabric', [Color, DrawContext, AnimTrack]],
		['base', 'suit', 'layout', [Node, Size, Constraints]],
		['base', 'scrap', ParsedEvent]
	];

	Array of String is items: Array();
	Int is selectedIndex: -1;
	Boolean is reorderable: false;
	Int is rowHeight: 22;
	Int is hoverIdx: -1;
	local Int is dragIdx: -1;
	local Int is dragTargetIdx: -1;
	local Array of AnimTrack is rowOffsets: Array();
	local Int is dragStartY: 0;
	local Boolean is dragMoved: false;

	Function is onRowSelect: local Function(Int is _idx){};
	Function is onRowReorder: local Function(Int is _from, Int is _to){};
	Function is onRowRightClick: local Function(Int is _idx, Int is _x, Int is _y){};

	## Initializes a new [ListBody] instance with [onRowSelect].
	replace Function is init(
		Function is onRowSelect: local Function(Int is _idx){},
		Function is onRowReorder: local Function(Int is _from, Int is _to){},
		Function is onRowRightClick: local Function(Int is _idx, Int is _x, Int is _y){}
	){
		:onRowSelect: onRowSelect;
		:onRowReorder: onRowReorder;
		:onRowRightClick: onRowRightClick;
	}

	local Function of Int is rowAtLocalY(Int is relY){
		if { relY < 0 || rowHeight <= 0 } then { return -1; }
		local Int is idx: relY / rowHeight;
		if { idx < 0 || idx >= items:length() } then { return -1; }
		return idx;
	}

	local Function is moveItem(Int is fromIdx, Int is toIdx){
		local Int is n: items:length();
		if { fromIdx < 0 || fromIdx >= n || toIdx < 0 || toIdx >= n || fromIdx == toIdx } then { return; }
		local String is moved: items:get(index: fromIdx);
		local Array of String is without: Array();
		local Int is i: 0;
		while { i < n } {
			if { i != fromIdx } then { without:add(item: items:get(index: i)); }
			i: i + 1;
		}
		local Array of String is finalItems: Array();
		local Int is j: 0;
		local Boolean is inserted: false;
		while { j < without:length() } {
			if { j == toIdx } then {
				finalItems:add(item: moved);
				inserted: true;
			}
			finalItems:add(item: without:get(index: j));
			j: j + 1;
		}
		if { !inserted } then { finalItems:add(item: moved); }

		i: 0;
		while { i < n } {
			items:set(index: i, item: finalItems:get(index: i));
			i: i + 1;
		}

		if { selectedIndex == fromIdx } then {
			selectedIndex: toIdx;
		} else {
			if { fromIdx < selectedIndex && toIdx >= selectedIndex } then {
				selectedIndex: selectedIndex - 1;
			} else {
				if { fromIdx > selectedIndex && toIdx <= selectedIndex } then {
					selectedIndex: selectedIndex + 1;
				}
			}
		}

		local Array of AnimTrack is nextOffs: Array();
		local Int is ai: 0;
		while { ai < n } {
			local AnimTrack is tr: ();
			local Int is oldPos: ai;
			if { ai == toIdx } then {
				oldPos: fromIdx;
			} else {
				if { fromIdx < toIdx && ai >= fromIdx && ai < toIdx } then {
					oldPos: ai + 1;
				} else {
					if { fromIdx > toIdx && ai > toIdx && ai <= fromIdx } then {
						oldPos: ai - 1;
					}
				}
			}
			local Float is dy: ((oldPos - ai) * :rowHeight) as Float;
			if { dy != 0.0 } then {
				tr:animate(startVal: dy, endVal: 0.0, durationMs: 180);
			}
			nextOffs:add(item: tr);
			ai: ai + 1;
		}
		rowOffsets: nextOffs;
	}

	## Advances active animations to [nowMs], returning `true` while still animating.
	replace Function of Boolean is stepAnimations(Int is nowMs){
		local Boolean is changed: false;
		local Int is i: 0;
		while { i < rowOffsets:length() } {
			if { rowOffsets:get(index: i):step(nowMs: nowMs) } then { changed: true; }
			i: i + 1;
		}
		return changed;
	}

	## Measures the desired size of this node within [c].
	Int is cachedMeasureLen: -1;
	Int is cachedMeasureFpx: -1;
	Int is cachedMaxW: 0;

	replace Function of Size is onMeasure(Constraints is c){
		local Float is uiSf: activeTheme:sizes:uiScaleFactor;
		local Int is fpx: px(pt: activeTheme:sizes:baseTextPt * uiSf);
		local Int is padX: px(pt: activeTheme:sizes:controlPaddingPt * uiSf) * 2 + 4;
		local Int is gripSpace: if({ reorderable }, { px(pt: 16.0 * uiSf) }, { 0 });
		if { cachedMeasureLen != items:length() || cachedMeasureFpx != fpx } then {
			local Int is maxW: 0;
			local Int is i: 0;
			while { i < items:length() } {
				local Int is tw: DrawContext:measureWidth(text: items:get(index: i), pixelHeight: fpx) + padX + gripSpace;
				if { tw > maxW } then { maxW: tw; }
				i: i + 1;
			}
			cachedMeasureLen: items:length();
			cachedMeasureFpx: fpx;
			cachedMaxW: maxW;
		}
		local Int is totalH: items:length() * rowHeight;
		return Size(width: c:clampW(w: cachedMaxW), height: c:clampH(h: totalH));
	}

	## Paints this node onto [ctx].
	replace Function is onPaint(DrawContext is ctx){
		if { bounds:width <= 0 || bounds:height <= 0 } then { return; }
		local Float is uiSf: activeTheme:sizes:uiScaleFactor;
		local Float is sf: activeScale:factor * uiSf;
		local Int is rh: rowHeight;
		local Int is fpx: px(pt: activeTheme:sizes:baseTextPt * uiSf);
		local Int is th: DrawContext:measureHeight(pixelHeight: fpx);
		local Int is padX: px(pt: activeTheme:sizes:controlPaddingPt * uiSf) + 2;
		local Int is gripW: if({ reorderable }, { px(pt: 14.0 * uiSf) }, { 0 });
		local Int is fg: activeTheme:foreground:background:fill:baseColorA():toArgb();
		local Int is muted: activeTheme:foreground:background:fill:baseColorA():withAlphaByte(a: 150):toArgb();
		local Color is accCol: activeTheme:accent:background:fill:baseColorA();
		local Int is accArgb: accCol:toArgb();
		local Int is accTextCol: if({ accCol:luminance() > 0.55 }, { Color(r: 20, g: 22, b: 26):toArgb() }, { Color(r: 255, g: 255, b: 255):toArgb() });

		local Int is startIdx: 0;
		local Int is endIdx: items:length() - 1;
		if { rh > 0 && rowOffsets:length() == 0 && dragIdx < 0 } then {
			local Int is minY: if({ ctx:hasClip }, { ctx:clipY }, { bounds:y });
			local Int is maxY: if({ ctx:hasClip }, { ctx:clipY + ctx:clipH }, { bounds:y + bounds:height });
			startIdx: (minY - bounds:y) / rh;
			if { startIdx < 0 } then { startIdx: 0; }
			endIdx: ((maxY - bounds:y) / rh) + 1;
			if { endIdx >= items:length() } then { endIdx: items:length() - 1; }
		}

		local Int is i: startIdx;
		while { i <= endIdx } {
			local Int is animDy: if({ i < rowOffsets:length() }, { rowOffsets:get(index: i):current as Int }, { 0 });
			local Int is ry: bounds:y + i * rh + animDy;
			local Boolean is isSel: i == selectedIndex;
			local Boolean is isHov: i == hoverIdx && !isSel;
			if { isSel } then {
				ctx:fillRect(x: bounds:x, y: ry, w: bounds:width, h: rh, color: accArgb);
			} else {
				if { isHov } then {
					activeTheme:highlight:render(ctx: ctx, x: bounds:x, y: ry, w: bounds:width, h: rh, scaleFactor: sf);
				}
			}

			if { reorderable } then {
				local Int is dotCol: if({ isSel }, { accTextCol }, { muted });
				local Int is gx: bounds:x + padX;
				local Int is gy: ry + (rh - 8) / 2;
				local Int is r: 0;
				while { r < 3 } {
					ctx:fillRect(x: gx, y: gy + r * 3, w: 2, h: 2, color: dotCol);
					ctx:fillRect(x: gx + 4, y: gy + r * 3, w: 2, h: 2, color: dotCol);
					r: r + 1;
				}
			}

			local Int is textCol: if({ isSel }, { accTextCol }, { fg });
			local Int is tx: bounds:x + padX + gripW;
			ctx:drawText(x: tx, y: ry + (rh - th) / 2, text: items:get(index: i), color: textCol, pixelHeight: fpx);
			i: i + 1;
		}

		if { dragIdx >= 0 && dragMoved && dragTargetIdx >= 0 } then {
			local Int is lineY: bounds:y + dragTargetIdx * rh;
			if { dragTargetIdx > dragIdx } then { lineY: lineY + rh; }
			ctx:fillRect(x: bounds:x + 2, y: lineY - 1, w: bounds:width - 4, h: 2, color: accArgb);
		}
	}

	## Handles the handle event callback with [ev].
	replace Function of Boolean is onHandleEvent(InputEvent is ev){
		local ParsedEvent is pe: ParsedEvent:from(ev: ev);
		if { pe:kind == 1 } then {
			local Boolean is inside: bounds:contains(px: pe:x, py: pe:y);
			if { dragIdx >= 0 && reorderable } then {
				local Int is dy: pe:y - dragStartY;
				if { dy < 0 } then { dy: -dy; }
				if { dy > 3 } then { dragMoved: true; }
				local Int is tgt: rowAtLocalY(relY: pe:y - bounds:y);
				if { tgt >= 0 } then { dragTargetIdx: tgt; }
				return true;
			}
			local Int is nextHov: if({ inside }, { rowAtLocalY(relY: pe:y - bounds:y) }, { -1 });
			local Boolean is ch: nextHov != hoverIdx;
			hoverIdx: nextHov;
			return ch;
		}
		if { pe:kind == 2 && pe:isLeftButton() && pe:pressed && bounds:contains(px: pe:x, py: pe:y) } then {
			local Int is idx: rowAtLocalY(relY: pe:y - bounds:y);
			if { idx >= 0 } then {
				if { reorderable } then {
					dragIdx: idx;
					dragTargetIdx: idx;
					dragStartY: pe:y;
					dragMoved: false;
				}
				return true;
			}
		}
		if { pe:kind == 2 && pe:isRightButton() && pe:pressed && bounds:contains(px: pe:x, py: pe:y) } then {
			local Int is rIdx: rowAtLocalY(relY: pe:y - bounds:y);
			if { rIdx >= 0 } then {
				selectedIndex: rIdx;
				local Function is rccb: onRowRightClick;
				rccb(rIdx, pe:x, pe:y);
				return true;
			}
		}
		if { pe:kind == 2 && pe:isLeftButton() && !pe:pressed } then {
			if { dragIdx >= 0 && dragMoved } then {
				local Int is fromIdx: dragIdx;
				local Int is toIdx: dragTargetIdx;
				dragIdx: -1;
				dragTargetIdx: -1;
				dragMoved: false;
				if { toIdx >= 0 && toIdx != fromIdx } then {
					moveItem(fromIdx: fromIdx, toIdx: toIdx);
					local Function is rcb: onRowReorder;
					rcb(fromIdx, toIdx);
				}
				return true;
			}
			dragIdx: -1;
			dragTargetIdx: -1;
			dragMoved: false;
			if { bounds:contains(px: pe:x, py: pe:y) } then {
				local Int is idx: rowAtLocalY(relY: pe:y - bounds:y);
				if { idx >= 0 } then {
					selectedIndex: idx;
					local Function is scb: onRowSelect;
					scb(idx);
					return true;
				}
			}
		}
		return false;
	}
}
