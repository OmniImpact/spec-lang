#! Package base:suit:layout
#! Axis-parameterized wrapping flow layout (`HORIZONTAL` or `VERTICAL`).

Class of Node is Flow{
	replace [String] is namespace: ['base', 'suit', 'layout'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'signal', [BoolEmitter, FloatEmitter]],
		['base', 'suit', AccessibleRole],
		['base', 'suit', 'layout', [Node, Size, Rect, Constraints, Axis]]
	];

	Axis is axis: Axis:HORIZONTAL;
	Float is mainGapPt: 6.0;
	Float is crossGapPt: 6.0;
	Boolean is stretchCross: false;

	## Returns the semantic accessibility role (`CONTAINER`).
	replace Function of AccessibleRole is accessibleRole(){ return AccessibleRole:CONTAINER; }

	## Initializes a new [Flow] instance with [axis], [children].
	replace Function is init(
		Axis is axis: Axis:HORIZONTAL,
		Array of Node is children: Array(),
		Float is mainGapPt: 6.0,
		Float is crossGapPt: 6.0,
		Boolean is stretchCross: false,
		Boolean | BoolEmitter is visible: true,
		Boolean | BoolEmitter is enabled: true,
		Float | FloatEmitter is marginPt: 0.0
	){
		:axis: axis;
		:mainGapPt: mainGapPt;
		:crossGapPt: crossGapPt;
		:stretchCross: stretchCross;
		bindVisible(prop: visible);
		bindEnabled(prop: enabled);
		bindMarginPt(prop: marginPt);
		setChildren(children: children);
	}

	## Replaces all children of this [Flow] layout with [children].
	Function is setChildren(Array of Node is children){
		clearChildren();
		local Int is i: 0;
		while { i < children:length() } {
			addChild(child: children:get(index: i));
			i: i + 1;
		}
		markLayoutDirty();
	}

	## Measures the desired size of this node within [c].
	replace Function of Size is onMeasure(Constraints is c){
		local Boolean is horiz: axis == Axis:HORIZONTAL;
		local Int is padX: px(pt: padLeftPt) + px(pt: padRightPt);
		local Int is padY: px(pt: padTopPt) + px(pt: padBottomPt);
		local Int is count: children:length();
		if { count == 0 } then { return Size(width: c:clampW(w: padX), height: c:clampH(h: padY)); }
		local Constraints is inner: c:deflate(dw: padX, dh: padY);
		local Int is mg: px(pt: mainGapPt);
		local Int is cg: px(pt: crossGapPt);
		local Boolean is bounded: if({ horiz }, { inner:isBoundedW() }, { inner:isBoundedH() });
		local Int is limitMain: if({ bounded }, { if({ horiz }, { inner:maxW }, { inner:maxH }) }, { Constraints:UNBOUNDED });
		local Constraints is loose: (minW: 0, maxW: inner:maxW, minH: 0, maxH: inner:maxH);

		local Int is curMain: 0;
		local Int is curCross: 0;
		local Int is maxMain: 0;
		local Int is totalCross: 0;
		local Int is lineCount: 0;
		local Int is i: 0;
		while { i < count } {
			local Node is ch: children:get(index: i);
			if { ch:visible } then {
				local Size is sz: ch:measure(c: loose);
				local Int is cm: if({ horiz }, { sz:width }, { sz:height });
				local Int is cc: if({ horiz }, { sz:height }, { sz:width });
				local Int is need: if({ lineCount > 0 }, { curMain + mg + cm }, { cm });
				if { lineCount > 0 && need > limitMain } then {
					if { curMain > maxMain } then { maxMain: curMain; }
					totalCross: totalCross + curCross + cg;
					curMain: cm;
					curCross: cc;
					lineCount: 1;
				} else {
					curMain: need;
					if { cc > curCross } then { curCross: cc; }
					lineCount: lineCount + 1;
				}
			}
			i: i + 1;
		}
		if { lineCount > 0 } then {
			if { curMain > maxMain } then { maxMain: curMain; }
			totalCross: totalCross + curCross;
		}
		local Int is w: if({ horiz }, { maxMain }, { totalCross }) + padX;
		local Int is h: if({ horiz }, { totalCross }, { maxMain }) + padY;
		return Size(width: c:clampW(w: w), height: c:clampH(h: h));
	}

	## Arranges this node and its children inside [bounds].
	replace Function is onArrange(Rect is bounds){
		local Boolean is horiz: axis == Axis:HORIZONTAL;
		local Int is count: children:length();
		if { count == 0 } then { return; }
		local Rect is inner: contentRect(bounds: bounds);
		local Int is mg: px(pt: mainGapPt);
		local Int is cg: px(pt: crossGapPt);
		local Int is limitMain: if({ horiz }, { inner:width }, { inner:height });
		local Int is availCross: if({ horiz }, { inner:height }, { inner:width });

		local Array of Node is visNodes: Array();
		local Array of Int is itemLine: Array();
		local Array of Int is itemPosMain: Array();
		local Array of Int is itemMain: Array();
		local Array of Int is itemCross: Array();
		local Array of Int is lineCrosses: Array();

		local Int is curMain: 0;
		local Int is curCross: 0;
		local Int is lineCount: 0;
		local Int is lineIdx: 0;
		local Int is i: 0;
		while { i < count } {
			local Node is ch: children:get(index: i);
			if { ch:visible } then {
				local Int is cm: if({ horiz }, { ch:desiredSize:width }, { ch:desiredSize:height });
				local Int is cc: if({ horiz }, { ch:desiredSize:height }, { ch:desiredSize:width });
				local Int is nextMain: if({ lineCount > 0 }, { curMain + mg + cm }, { cm });
				if { lineCount > 0 && nextMain > limitMain } then {
					lineCrosses:add(item: curCross);
					lineIdx: lineIdx + 1;
					curMain: 0;
					curCross: 0;
					lineCount: 0;
				}
				local Int is posMain: if({ lineCount > 0 }, { curMain + mg }, { 0 });
				visNodes:add(item: ch);
				itemLine:add(item: lineIdx);
				itemPosMain:add(item: posMain);
				itemMain:add(item: cm);
				itemCross:add(item: cc);
				curMain: posMain + cm;
				if { cc > curCross } then { curCross: cc; }
				lineCount: lineCount + 1;
			}
			i: i + 1;
		}
		if { lineCount > 0 } then {
			lineCrosses:add(item: curCross);
		}
		if { stretchCross && lineCrosses:length() == 1 && availCross > lineCrosses:get(index: 0) } then {
			lineCrosses:set(index: 0, item: availCross);
		}

		local Int is crossOff: 0;
		local Int is prevLine: 0;
		i: 0;
		while { i < visNodes:length() } {
			local Int is li: itemLine:get(index: i);
			if { li > prevLine } then {
				crossOff: crossOff + lineCrosses:get(index: prevLine) + cg;
				prevLine: li;
			}
			local Node is node: visNodes:get(index: i);
			local Int is pm: itemPosMain:get(index: i);
			local Int is m: itemMain:get(index: i);
			local Int is c: if({ stretchCross }, { lineCrosses:get(index: li) }, { itemCross:get(index: i) });
			if { horiz } then {
				node:arrange(bounds: Rect(x: inner:x + pm, y: inner:y + crossOff, width: m, height: c));
			} else {
				node:arrange(bounds: Rect(x: inner:x + crossOff, y: inner:y + pm, width: c, height: m));
			}
			i: i + 1;
		}
	}
}
