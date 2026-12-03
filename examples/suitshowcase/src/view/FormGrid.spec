#! Package suitshowcase:view
#! Two-column form layout that right-aligns labels in column 0 and stretches controls in column 1.

Class of Node is FormGrid{
	replace [String] is namespace: ['suitshowcase', 'view'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'suit', 'layout', [Node, Size, Rect, Constraints]]
	];

	Float is colGapPt: 8.0;
	Float is rowGapPt: 8.0;

	local Array of Node is labels: Array();
	local Array of Node is controls: Array();
	local Int is cachedLabelW: 0;

	replace Function is init(Float is colGapPt: 8.0, Float is rowGapPt: 8.0){
		:colGapPt: colGapPt;
		:rowGapPt: rowGapPt;
		:labels: Array();
		:controls: Array();
		:cachedLabelW: 0;
	}

	Function is addRow(Node is label, Node is control){
		:labels:add(item: label);
		:controls:add(item: control);
		:addChild(child: label);
		:addChild(child: control);
	}

	replace Function of Size is onMeasure(Constraints is c){
		local Int is count: :labels:length();
		if({ count == 0 }, { return Size(width: c:clampW(w: 0), height: c:clampH(h: 0)); });
		local Int is cg: :px(pt: :colGapPt);
		local Int is rg: :px(pt: :rowGapPt);
		local Constraints is loose: Constraints(minW: 0, maxW: c:maxW, minH: 0, maxH: c:maxH);

		local Int is maxLabelW: 0;
		times(count: count, worker: local Function(Int is i){
			local Size is lsz: :labels:get(index: i):measure(c: loose);
			if({ lsz:width > maxLabelW }, { maxLabelW: lsz:width; });
		});
		:cachedLabelW: maxLabelW;

		local Constraints is ctrlC: if({ c:isBoundedW() }, {
			local Int is cw: c:maxW - maxLabelW - cg;
			if({ cw < 0 }, { cw: 0; });
			Constraints(minW: cw, maxW: cw, minH: 0, maxH: c:maxH)
		}, {
			loose
		});

		local Int is maxCtrlW: 0;
		local Int is totalH: 0;
		times(count: count, worker: local Function(Int is i){
			local Size is lsz2: :labels:get(index: i):desiredSize;
			local Size is csz: :controls:get(index: i):measure(c: ctrlC);
			if({ csz:width > maxCtrlW }, { maxCtrlW: csz:width; });
			local Int is rh: if({ lsz2:height > csz:height }, { lsz2:height }, { csz:height });
			totalH: totalH + rh;
		});
		if({ count > 1 }, { totalH: totalH + rg * (count - 1); });
		local Int is totalW: maxLabelW + cg + maxCtrlW;
		return Size(width: c:clampW(w: totalW), height: c:clampH(h: totalH));
	}

	replace Function is onArrange(Rect is bounds){
		local Int is count: :labels:length();
		if({ count == 0 }, { return; });
		local Int is cg: :px(pt: :colGapPt);
		local Int is rg: :px(pt: :rowGapPt);
		local Int is labelColW: :cachedLabelW;
		local Int is ctrlX: bounds:x + labelColW + cg;
		local Int is ctrlW: bounds:width - labelColW - cg;
		if({ ctrlW < 0 }, { ctrlW: 0; });

		local Int is curY: bounds:y;
		times(count: count, worker: local Function(Int is i){
			local Node is lbl: :labels:get(index: i);
			local Node is ctrl: :controls:get(index: i);
			local Int is lw: lbl:desiredSize:width;
			local Int is lh: lbl:desiredSize:height;
			local Int is ch: ctrl:desiredSize:height;
			local Int is rh: if({ lh > ch }, { lh }, { ch });
			lbl:arrange(bounds: Rect(
				x: bounds:x + labelColW - lw,
				y: curY + ((rh - lh) / 2),
				width: lw,
				height: lh
			));
			ctrl:arrange(bounds: Rect(
				x: ctrlX,
				y: curY + ((rh - ch) / 2),
				width: ctrlW,
				height: ch
			));
			curY: curY + rh + rg;
		});
	}
}
