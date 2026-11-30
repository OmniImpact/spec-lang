#! Package base:sew
#! Vertical layout container stacking children top-to-bottom with optional point gap.

Class of MultiChildNode is Column{
	replace [String] is namespace: ['base', 'sew'];

	merge [[String]] is using: [];

	Array of Boolean is flexFlags: Array();
	Float is gapPt: 0.0;

	replace Function is init(Array of SewNode is children: Array(), Float is gapPt: 0.0, Array of Boolean is flexFlags: Array()){
		:children: children;
		:gapPt: gapPt;
		if({ flexFlags:length() == children:length() }, {
			:flexFlags: flexFlags;
		}, {
			:flexFlags: Array();
			repeat(count: children:length(), worker: {
				:flexFlags:add(item: false);
			});
		});
	}

	## Appends a child node; if [expand] is true, it fills remaining vertical space.
	Function is addChild(SewNode is child, Boolean is expand: false){
		children:add(item: child);
		flexFlags:add(item: expand);
	}

	replace Function of Size is measure(Constraints is c){
		local Int is count: children:length();
		local Int is gapPx: activeScale:px(pt: gapPt);
		local Int is totalGap: if({ count > 1 }, { gapPx * (count - 1) }, { 0 });
		local Int is fixedH: 0;
		local Int is flexCount: 0;
		local Int is maxW: 0;
		local Constraints is loose: Constraints(minW: 0, maxW: c:maxW, minH: 0, maxH: c:maxH);
		times(count: count, worker: local Function(Int is i){
			local Boolean is isFlex: i < flexFlags:length() && flexFlags:get(index: i);
			if({ isFlex }, {
				flexCount: flexCount + 1;
			}, {
				local Size is sz: children:get(index: i):measure(c: loose);
				fixedH: fixedH + sz:height;
				if({ sz:width > maxW }, { maxW: sz:width; });
			});
		});
		local Int is totalH: fixedH + totalGap;
		if({ flexCount > 0 }, {
			local Constraints is flexC: loose;
			if({ c:isBoundedH() }, {
				local Int is remH: c:maxH - fixedH - totalGap;
				if({ remH < 0 }, { remH: 0; });
				local Int is eachH: remH / flexCount;
				flexC: Constraints(minW: 0, maxW: c:maxW, minH: eachH, maxH: eachH);
			});
			times(count: count, worker: local Function(Int is i){
				if({ i < flexFlags:length() && flexFlags:get(index: i) }, {
					local Size is sz: children:get(index: i):measure(c: flexC);
					totalH: totalH + sz:height;
					if({ sz:width > maxW }, { maxW: sz:width; });
				});
			});
		});
		desiredSize: Size(width: c:clampW(w: maxW), height: c:clampH(h: totalH));
		return desiredSize;
	}

	replace Function is arrange(Rect is bounds){
		layoutBounds: bounds;
		local Int is count: children:length();
		local Int is gapPx: activeScale:px(pt: gapPt);
		local Int is totalGap: if({ count > 1 }, { (count - 1) * gapPx }, { 0 });
		local Int is fixedH: totalGap;
		local Int is flexCount: 0;
		times(count: count, worker: local Function(Int is i){
			if({ flexFlags:get(index: i) }, {
				flexCount: flexCount + 1;
			}, {
				local SewNode is ch: children:get(index: i);
				fixedH: fixedH + ch:desiredSize:height;
			});
		});

		local Int is remH: if({ bounds:height > fixedH }, { bounds:height - fixedH }, { 0 });
		local Int is flexH: if({ flexCount > 0 }, { remH / flexCount }, { 0 });
		local Int is curY: bounds:y;

		times(count: count, worker: local Function(Int is i){
			local SewNode is ch: children:get(index: i);
			local Int is h: if({ flexFlags:get(index: i) }, { flexH }, { ch:desiredSize:height });
			ch:arrange(bounds: Rect(x: bounds:x, y: curY, width: bounds:width, height: h));
			curY: curY + h + gapPx;
		});
	}
}
