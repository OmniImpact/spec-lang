#! Package base:suit:layout
#! Unified axis-parameterized flex container (`HORIZONTAL` or `VERTICAL`) with gap, flex expansion, and cross-axis alignment.

Class of Node is Flex{
	replace [String] is namespace: ['base', 'suit', 'layout'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'suit', 'layout', [Node, Size, Rect, Constraints, Axis, Align]]
	];

	Axis is axis: Axis:VERTICAL;
	Align is crossAlign: Align:STRETCH;
	Float is gapPt: 0.0;
	Array of Boolean is flexFlags: Array();

	## Initializes a new [Flex] instance with [axis], [crossAlign], [children].
	replace Function is init(
		Axis is axis: Axis:VERTICAL,
		Align is crossAlign: Align:STRETCH,
		Array of Node is children: Array(),
		Float is gapPt: 0.0,
		Array of Boolean is flexFlags: Array()
	){
		:axis: axis;
		:crossAlign: crossAlign;
		:gapPt: gapPt;
		:flexFlags: Array();
		local Int is i: 0;
		while({ i < children:length() }, {
			local Boolean is isExp: i < flexFlags:length() && flexFlags:get(index: i, default: false);
			:addChildFlex(child: children:get(index: i), expand: isExp);
			i: i + 1;
		});
	}

	## Appends [child]; if [expand] is true, it shares remaining main-axis space.
	Function is addChildFlex(Node is child, Boolean is expand: false){
		:flexFlags:add(item: expand);
		:addChild(child: child);
	}

	## Replaces all children and flex flags, marking layout dirty.
	Function is setChildren(Array of Node is children, Array of Boolean is flexFlags: Array()){
		:clearChildren();
		:flexFlags: Array();
		local Int is i: 0;
		while({ i < children:length() }, {
			local Boolean is isExp: i < flexFlags:length() && flexFlags:get(index: i, default: false);
			:addChildFlex(child: children:get(index: i), expand: isExp);
			i: i + 1;
		});
		:markLayoutDirty();
	}

	local Function of Boolean is isFlexAt(Int is idx){
		return idx < :flexFlags:length() && :flexFlags:get(index: idx, default: false);
	}

	## Measures the desired size of this node within [c].
	replace Function of Size is onMeasure(Constraints is c){
		local Boolean is horiz: :axis == Axis:HORIZONTAL;
		local Int is padX: :px(pt: :padLeftPt) + :px(pt: :padRightPt);
		local Int is padY: :px(pt: :padTopPt) + :px(pt: :padBottomPt);
		local Constraints is inner: c:deflate(dw: padX, dh: padY);

		local Int is count: :children:length();
		local Int is gapPx: :px(pt: :gapPt);
		local Int is totalGap: if({ count > 1 }, { gapPx * (count - 1) }, { 0 });
		local Int is fixedMain: 0;
		local Int is flexCount: 0;
		local Int is maxCross: 0;

		local Constraints is loose: Constraints(minW: 0, maxW: inner:maxW, minH: 0, maxH: inner:maxH);
		local Int is i: 0;
		while({ i < count }, {
			if({ :isFlexAt(idx: i) }, {
				flexCount: flexCount + 1;
			}, {
				local Size is sz: :children:get(index: i):measure(c: loose);
				local Int is m: if({ horiz }, { sz:width }, { sz:height });
				local Int is cr: if({ horiz }, { sz:height }, { sz:width });
				fixedMain: fixedMain + m;
				if({ cr > maxCross }, { maxCross: cr; });
			});
			i: i + 1;
		});

		local Int is totalMain: fixedMain + totalGap;
		if({ flexCount > 0 }, {
			local Constraints is flexC: loose;
			local Boolean is bounded: if({ horiz }, { inner:isBoundedW() }, { inner:isBoundedH() });
			if({ bounded }, {
				local Int is maxMain: if({ horiz }, { inner:maxW }, { inner:maxH });
				local Int is rem: maxMain - fixedMain - totalGap;
				if({ rem < 0 }, { rem: 0; });
				local Int is eachMain: rem / flexCount;
				flexC: if({ horiz }, {
					Constraints(minW: eachMain, maxW: eachMain, minH: 0, maxH: inner:maxH)
				}, {
					Constraints(minW: 0, maxW: inner:maxW, minH: eachMain, maxH: eachMain)
				});
			});
			local Int is fi: 0;
			while({ fi < count }, {
				if({ :isFlexAt(idx: fi) }, {
					local Size is sz: :children:get(index: fi):measure(c: flexC);
					local Int is m: if({ horiz }, { sz:width }, { sz:height });
					local Int is cr: if({ horiz }, { sz:height }, { sz:width });
					totalMain: totalMain + m;
					if({ cr > maxCross }, { maxCross: cr; });
				});
				fi: fi + 1;
			});
		});

		local Int is outW: if({ horiz }, { totalMain + padX }, { maxCross + padX });
		local Int is outH: if({ horiz }, { maxCross + padY }, { totalMain + padY });
		return Size(width: c:clampW(w: outW), height: c:clampH(h: outH));
	}

	## Arranges this node and its children inside [bounds].
	replace Function is onArrange(Rect is bounds){
		local Boolean is horiz: :axis == Axis:HORIZONTAL;
		local Int is pl: :px(pt: :padLeftPt);
		local Int is pt: :px(pt: :padTopPt);
		local Int is pr: :px(pt: :padRightPt);
		local Int is pb: :px(pt: :padBottomPt);
		local Int is innerX: bounds:x + pl;
		local Int is innerY: bounds:y + pt;
		local Int is innerW: if({ bounds:width > pl + pr }, { bounds:width - pl - pr }, { 0 });
		local Int is innerH: if({ bounds:height > pt + pb }, { bounds:height - pt - pb }, { 0 });

		local Int is count: :children:length();
		local Int is gapPx: :px(pt: :gapPt);
		local Int is totalGap: if({ count > 1 }, { gapPx * (count - 1) }, { 0 });
		local Int is fixedMain: totalGap;
		local Int is flexCount: 0;

		local Int is i: 0;
		while({ i < count }, {
			if({ :isFlexAt(idx: i) }, {
				flexCount: flexCount + 1;
			}, {
				local Size is ds: :children:get(index: i):desiredSize;
				fixedMain: fixedMain + if({ horiz }, { ds:width }, { ds:height });
			});
			i: i + 1;
		});

		local Int is availMain: if({ horiz }, { innerW }, { innerH });
		local Int is availCross: if({ horiz }, { innerH }, { innerW });
		local Int is flexEach: 0;
		local Int is flexRem: 0;
		if({ flexCount > 0 }, {
			local Int is rem: availMain - fixedMain;
			if({ rem < 0 }, { rem: 0; });
			flexEach: rem / flexCount;
			flexRem: rem % flexCount;
		});

		local Int is cursor: 0;
		local Int is flexIdx: 0;
		local Int is j: 0;
		while({ j < count }, {
			local Node is ch: :children:get(index: j);
			local Int is cMain: 0;
			if({ :isFlexAt(idx: j) }, {
				cMain: flexEach + if({ flexIdx < flexRem }, { 1 }, { 0 });
				flexIdx: flexIdx + 1;
				ch:measure(c: if({ horiz }, {
					Constraints(minW: cMain, maxW: cMain, minH: 0, maxH: innerH)
				}, {
					Constraints(minW: 0, maxW: innerW, minH: cMain, maxH: cMain)
				}));
			}, {
				cMain: if({ horiz }, { ch:desiredSize:width }, { ch:desiredSize:height });
			});

			local Int is cCross: if({ :crossAlign == Align:STRETCH }, { availCross }, {
				if({ horiz }, { ch:desiredSize:height }, { ch:desiredSize:width })
			});
			if({ cCross > availCross }, { cCross: availCross; });

			local Int is crossOff: 0;
			if({ :crossAlign == Align:CENTER }, {
				crossOff: (availCross - cCross) / 2;
			}, {
				if({ :crossAlign == Align:END }, {
					crossOff: availCross - cCross;
				});
			});
			if({ crossOff < 0 }, { crossOff: 0; });

			if({ horiz }, {
				ch:arrange(bounds: Rect(x: innerX + cursor, y: innerY + crossOff, width: cMain, height: cCross));
			}, {
				ch:arrange(bounds: Rect(x: innerX + crossOff, y: innerY + cursor, width: cCross, height: cMain));
			});
			cursor: cursor + cMain + gapPx;
			j: j + 1;
		});
	}
}
