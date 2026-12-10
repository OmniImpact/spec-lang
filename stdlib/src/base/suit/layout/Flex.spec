#! Package base:suit:layout
#! Unified axis-parameterized flex container (`HORIZONTAL` or `VERTICAL`) with gap, flex expansion, and cross-axis alignment.

Class of Node is Flex{
	replace [String] is namespace: ['base', 'suit', 'layout'];

	merge [[String]] is using: [
		['base', 'sys', as Mem()],
		['base', 'struct', Array],
		['base', 'signal', [BoolEmitter, FloatEmitter]],
		['base', 'suit', AccessibleRole],
		['base', 'suit', 'layout', [Node, Size, Rect, Constraints, Axis, Align]]
	];

	Axis is axis: Axis:VERTICAL;
	Align is crossAlign: Align:STRETCH;
	Float is gapPt: 0.0;
	Array of Boolean is flexFlags: Array();

	## Returns the semantic accessibility role (`CONTAINER`).
	replace Function of AccessibleRole is accessibleRole(){ return AccessibleRole:CONTAINER; }

	## Initializes a new [Flex] instance with [axis], [crossAlign], [children].
	replace Function is init(
		Axis is axis: Axis:VERTICAL,
		Align is crossAlign: Align:STRETCH,
		Array of Node is children: Array(),
		Float is gapPt: 0.0,
		Array of Boolean is flexFlags: Array(),
		Boolean | BoolEmitter is visible: true,
		Boolean | BoolEmitter is enabled: true,
		Float | FloatEmitter is marginPt: 0.0
	){
		:axis: axis;
		:crossAlign: crossAlign;
		:gapPt: gapPt;
		:flexFlags: Array();
		bindVisible(prop: visible);
		bindEnabled(prop: enabled);
		bindMarginPt(prop: marginPt);
		local Int is i: 0;
		while { i < children:length() } {
			local Boolean is isExp: i < flexFlags:length() && flexFlags:get(index: i, default: false);
			addChildFlex(child: children:get(index: i), expand: isExp);
			i: i + 1;
		}
	}

	## Appends [child]; if [expand] is true, it shares remaining main-axis space.
	Function is addChildFlex(Node is child, Boolean is expand: false){
		flexFlags:add(item: expand);
		addChild(child: child);
	}

	## Removes all children and flex flags, marking layout dirty.
	replace Function is clearChildren(){
		local Int is i: 0;
		while { i < children:length() } {
			children:get(index: i):clearParent();
			i: i + 1;
		}
		children:clear();
		flexFlags:clear();
		markLayoutDirty();
	}

	## Detaches [child] by identity and removes its matching flex flag. Returns `true` if removed.
	replace Function of Boolean is removeChild(Node is child){
		local Int is targetAddr: Mem:objToAddr(obj: child);
		local Int is i: 0;
		while { i < children:length() } {
			if { Mem:objToAddr(obj: children:get(index: i)) == targetAddr } then {
				children:get(index: i):clearParent();
				children:removeAt(index: i);
				if { i < flexFlags:length() } then {
					flexFlags:removeAt(index: i);
				}
				markLayoutDirty();
				return true;
			}
			i: i + 1;
		}
		return false;
	}

	## Replaces all children and flex flags, marking layout dirty.
	Function is setChildren(Array of Node is children, Array of Boolean is flexFlags: Array()){
		clearChildren();
		local Int is i: 0;
		while { i < children:length() } {
			local Boolean is isExp: i < flexFlags:length() && flexFlags:get(index: i, default: false);
			addChildFlex(child: children:get(index: i), expand: isExp);
			i: i + 1;
		}
		markLayoutDirty();
	}

	local Function of Boolean is isFlexAt(Int is idx){
		return idx < flexFlags:length() && flexFlags:get(index: idx, default: false);
	}

	## Measures the desired size of this node within [c].
	replace Function of Size is onMeasure(Constraints is c){
		local Boolean is horiz: axis == Axis:HORIZONTAL;
		local Int is padX: px(pt: padLeftPt) + px(pt: padRightPt);
		local Int is padY: px(pt: padTopPt) + px(pt: padBottomPt);
		local Constraints is inner: c:deflate(dw: padX, dh: padY);

		local Int is count: children:length();
		local Int is gapPx: px(pt: gapPt);
		local Int is visCount: 0;
		local Int is fixedMain: 0;
		local Int is flexCount: 0;
		local Int is maxCross: 0;

		local Constraints is loose: (minW: 0, maxW: inner:maxW, minH: 0, maxH: inner:maxH);
		local Int is i: 0;
		while { i < count } {
			local Node is ch: children:get(index: i);
			if { ch:visible } then {
				visCount: visCount + 1;
				if { isFlexAt(idx: i) } then {
					flexCount: flexCount + 1;
				} else {
					local Size is sz: ch:measure(c: loose);
					local Int is m: if({ horiz }, { sz:width }, { sz:height });
					local Int is cr: if({ horiz }, { sz:height }, { sz:width });
					fixedMain: fixedMain + m;
					if { cr > maxCross } then { maxCross: cr; }
				}
			}
			i: i + 1;
		}

		local Int is totalGap: if({ visCount > 1 }, { gapPx * (visCount - 1) }, { 0 });
		local Int is totalMain: fixedMain + totalGap;
		if { flexCount > 0 } then {
			local Constraints is flexC: loose;
			local Boolean is bounded: if({ horiz }, { inner:isBoundedW() }, { inner:isBoundedH() });
			if { bounded } then {
				local Int is maxMain: if({ horiz }, { inner:maxW }, { inner:maxH });
				local Int is rem: maxMain - fixedMain - totalGap;
				if { rem < 0 } then { rem: 0; }
				local Int is eachMain: rem / flexCount;
				flexC: if({ horiz }, {
					Constraints(minW: eachMain, maxW: eachMain, minH: 0, maxH: inner:maxH)
				}, {
					Constraints(minW: 0, maxW: inner:maxW, minH: eachMain, maxH: eachMain)
				});
			}
			local Int is fi: 0;
			while { fi < count } {
				local Node is ch: children:get(index: fi);
				if { ch:visible && isFlexAt(idx: fi) } then {
					local Size is sz: ch:measure(c: flexC);
					local Int is m: if({ horiz }, { sz:width }, { sz:height });
					local Int is cr: if({ horiz }, { sz:height }, { sz:width });
					totalMain: totalMain + m;
					if { cr > maxCross } then { maxCross: cr; }
				}
				fi: fi + 1;
			}
		}

		local Int is outW: if({ horiz }, { totalMain + padX }, { maxCross + padX });
		local Int is outH: if({ horiz }, { maxCross + padY }, { totalMain + padY });
		return Size(width: c:clampW(w: outW), height: c:clampH(h: outH));
	}

	## Arranges this node and its children inside [bounds].
	replace Function is onArrange(Rect is bounds){
		local Boolean is horiz: axis == Axis:HORIZONTAL;
		local Int is pl: px(pt: padLeftPt);
		local Int is pt: px(pt: padTopPt);
		local Int is pr: px(pt: padRightPt);
		local Int is pb: px(pt: padBottomPt);
		local Int is innerX: bounds:x + pl;
		local Int is innerY: bounds:y + pt;
		local Int is innerW: if({ bounds:width > pl + pr }, { bounds:width - pl - pr }, { 0 });
		local Int is innerH: if({ bounds:height > pt + pb }, { bounds:height - pt - pb }, { 0 });

		local Int is count: children:length();
		local Int is gapPx: px(pt: gapPt);
		local Int is visCount: 0;
		local Int is fixedMain: 0;
		local Int is flexCount: 0;

		local Int is i: 0;
		while { i < count } {
			local Node is ch: children:get(index: i);
			if { ch:visible } then {
				visCount: visCount + 1;
				if { isFlexAt(idx: i) } then {
					flexCount: flexCount + 1;
				} else {
					local Size is ds: ch:desiredSize;
					fixedMain: fixedMain + if({ horiz }, { ds:width }, { ds:height });
				}
			}
			i: i + 1;
		}
		local Int is totalGap: if({ visCount > 1 }, { gapPx * (visCount - 1) }, { 0 });
		fixedMain: fixedMain + totalGap;

		local Int is availMain: if({ horiz }, { innerW }, { innerH });
		local Int is availCross: if({ horiz }, { innerH }, { innerW });
		local Int is flexEach: 0;
		local Int is flexRem: 0;
		if { flexCount > 0 } then {
			local Int is rem: availMain - fixedMain;
			if { rem < 0 } then { rem: 0; }
			flexEach: rem / flexCount;
			flexRem: rem % flexCount;
		}

		local Int is cursor: 0;
		local Int is flexIdx: 0;
		local Int is placed: 0;
		local Int is j: 0;
		while { j < count } {
			local Node is ch: children:get(index: j);
			if { ch:visible } then {
				if { placed > 0 } then { cursor: cursor + gapPx; }
				local Int is cMain: 0;
				if { isFlexAt(idx: j) } then {
					cMain: flexEach + if({ flexIdx < flexRem }, { 1 }, { 0 });
					flexIdx: flexIdx + 1;
					ch:measure(c: if({ horiz }, {
						Constraints(minW: cMain, maxW: cMain, minH: 0, maxH: innerH)
					}, {
						Constraints(minW: 0, maxW: innerW, minH: cMain, maxH: cMain)
					}));
				} else {
					cMain: if({ horiz }, { ch:desiredSize:width }, { ch:desiredSize:height });
				}

				local Int is cCross: if({ crossAlign == Align:STRETCH }, { availCross }, {
					if({ horiz }, { ch:desiredSize:height }, { ch:desiredSize:width })
				});
				if { cCross > availCross } then { cCross: availCross; }

				local Int is crossOff: 0;
				if { crossAlign == Align:CENTER } then {
					crossOff: (availCross - cCross) / 2;
				} else {
					if { crossAlign == Align:END } then {
						crossOff: availCross - cCross;
					}
				}
				if { crossOff < 0 } then { crossOff: 0; }

				if { horiz } then {
					ch:arrange(bounds: Rect(x: innerX + cursor, y: innerY + crossOff, width: cMain, height: cCross));
				} else {
					ch:arrange(bounds: Rect(x: innerX + crossOff, y: innerY + cursor, width: cCross, height: cMain));
				}
				cursor: cursor + cMain;
				placed: placed + 1;
			}
			j: j + 1;
		}
	}
}
