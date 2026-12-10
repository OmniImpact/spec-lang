#! Package base:suit:layout
#! Axis-parameterized wrapping flow layout (`HORIZONTAL` or `VERTICAL`).

Class of Node is Flow{
	replace [String] is namespace: ['base', 'suit', 'layout'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'suit', 'layout', [Node, Size, Rect, Constraints, Axis]]
	];

	Axis is axis: Axis:HORIZONTAL;
	Float is mainGapPt: 6.0;
	Float is crossGapPt: 6.0;

	## Initializes a new [Flow] instance with [axis], [children].
	replace Function is init(
		Axis is axis: Axis:HORIZONTAL,
		Array of Node is children: Array(),
		Float is mainGapPt: 6.0,
		Float is crossGapPt: 6.0
	){
		:axis: axis;
		:mainGapPt: mainGapPt;
		:crossGapPt: crossGapPt;
		local Int is i: 0;
		while { i < children:length() } {
			addChild(child: children:get(index: i));
			i: i + 1;
		}
	}

	## Measures the desired size of this node within [c].
	replace Function of Size is onMeasure(Constraints is c){
		local Boolean is horiz: axis == Axis:HORIZONTAL;
		local Int is count: children:length();
		if { count == 0 } then { return Size(width: c:clampW(w: 0), height: c:clampH(h: 0)); }
		local Int is mg: px(pt: mainGapPt);
		local Int is cg: px(pt: crossGapPt);
		local Boolean is bounded: if({ horiz }, { c:isBoundedW() }, { c:isBoundedH() });
		local Int is limitMain: if({ bounded }, { if({ horiz }, { c:maxW }, { c:maxH }) }, { Constraints:UNBOUNDED });
		local Constraints is loose: (minW: 0, maxW: c:maxW, minH: 0, maxH: c:maxH);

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
		local Int is w: if({ horiz }, { maxMain }, { totalCross });
		local Int is h: if({ horiz }, { totalCross }, { maxMain });
		return Size(width: c:clampW(w: w), height: c:clampH(h: h));
	}

	## Arranges this node and its children inside [bounds].
	replace Function is onArrange(Rect is bounds){
		local Boolean is horiz: axis == Axis:HORIZONTAL;
		local Int is count: children:length();
		if { count == 0 } then { return; }
		local Int is mg: px(pt: mainGapPt);
		local Int is cg: px(pt: crossGapPt);
		local Int is limitMain: if({ horiz }, { bounds:width }, { bounds:height });

		local Int is curMain: 0;
		local Int is curCross: 0;
		local Int is crossOff: 0;
		local Int is lineCount: 0;
		local Int is i: 0;
		while { i < count } {
			local Node is ch: children:get(index: i);
			if { ch:visible } then {
				local Int is cm: if({ horiz }, { ch:desiredSize:width }, { ch:desiredSize:height });
				local Int is cc: if({ horiz }, { ch:desiredSize:height }, { ch:desiredSize:width });
				local Int is nextMain: if({ lineCount > 0 }, { curMain + mg + cm }, { cm });
				if { lineCount > 0 && nextMain > limitMain } then {
					crossOff: crossOff + curCross + cg;
					curMain: 0;
					curCross: 0;
					lineCount: 0;
				}
				local Int is posMain: if({ lineCount > 0 }, { curMain + mg }, { 0 });
				if { horiz } then {
					ch:arrange(bounds: Rect(x: bounds:x + posMain, y: bounds:y + crossOff, width: cm, height: cc));
				} else {
					ch:arrange(bounds: Rect(x: bounds:x + crossOff, y: bounds:y + posMain, width: cc, height: cm));
				}
				curMain: posMain + cm;
				if { cc > curCross } then { curCross: cc; }
				lineCount: lineCount + 1;
			}
			i: i + 1;
		}
	}
}
