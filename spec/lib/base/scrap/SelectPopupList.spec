#! Package base:scrap
#! Scrollable option-list body node rendered inside [SelectDropdown]'s compact [ScrollView].

Class of Node is SelectPopupList{
	replace [String] is namespace: ['base', 'scrap'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'suit', InputEvent],
		['base', 'fabric', DrawContext],
		['base', 'suit', EffectConfig],
		['base', 'suit', 'layout', [Node, Size, Constraints]],
		['base', 'scrap', ParsedEvent]
	];

	Array of String is options: Array();
	Int is selectedIndex: 0;
	Int is hoverIndex: -1;
	Float is itemHeightPt: -1.0;
	Function is onPick: local Function(Int is idx){};

	replace Function is init(Function is onPick: local Function(Int is idx){}){
		:onPick: onPick;
	}

	local Function of Float is effItemHeightPt(){
		if({ :itemHeightPt >= 0.0 }, { return :itemHeightPt; });
		return :activeTheme:sizes:baseTextPt + (:activeTheme:sizes:compactControlPaddingPt * 2.0);
	}

	replace Function of Size is onMeasure(Constraints is c){
		local Float is uiSf: :activeTheme:sizes:uiScaleFactor;
		local Int is itemH: :px(pt: :effItemHeightPt() * uiSf);
		local Int is totalH: :options:length() * itemH;
		local Int is w: if({ c:maxW < 1000000 }, { c:maxW }, { c:minW });
		return Size(width: c:clampW(w: w), height: c:clampH(h: totalH));
	}

	replace Function is onPaint(DrawContext is ctx){
		local Float is uiSf: :activeTheme:sizes:uiScaleFactor;
		local Float is sf: :activeScale:factor * uiSf;
		local Int is itemH: :px(pt: :effItemHeightPt() * uiSf);
		local Int is ph: :px(pt: :activeTheme:sizes:baseTextPt * uiSf);
		local Int is th: DrawContext:measureHeight(pixelHeight: ph);
		local Int is fg: :activeTheme:foreground:background:fill:baseColorA():toArgb();

		local Int is minY: if({ ctx:hasClip }, { ctx:clipY }, { :bounds:y });
		local Int is maxY: if({ ctx:hasClip }, { ctx:clipY + ctx:clipH }, { :bounds:y + :bounds:height });
		local Int is startIdx: if({ itemH > 0 }, { (minY - :bounds:y) / itemH }, { 0 });
		if({ startIdx < 0 }, { startIdx: 0; });
		local Int is endIdx: if({ itemH > 0 }, { ((maxY - :bounds:y) / itemH) + 1 }, { :options:length() - 1 });
		if({ endIdx >= :options:length() }, { endIdx: :options:length() - 1; });

		local Int is i: startIdx;
		while({ i <= endIdx }, {
			local Int is iy: :bounds:y + (i * itemH);
			if({ i == :selectedIndex || i == :hoverIndex }, {
				local EffectConfig is fx: if({ i == :selectedIndex }, { :activeTheme:effects:active }, { :activeTheme:effects:hover });
				:activeTheme:button:render(ctx: ctx, x: :bounds:x, y: iy, w: :bounds:width, h: itemH, scaleFactor: sf, effect: fx);
			});
			ctx:drawText(
				x: :bounds:x + 6,
				y: iy + ((itemH - th) / 2),
				text: :options:get(index: i, default: ''),
				color: fg,
				pixelHeight: ph
			);
			i: i + 1;
		});
	}

	replace Function of Boolean is onHandleEvent(InputEvent is ev){
		local ParsedEvent is pe: ParsedEvent:from(ev: ev);
		local Int is itemH: :px(pt: :effItemHeightPt() * :activeTheme:sizes:uiScaleFactor);
		if({ itemH <= 0 }, { return false; });
		if({ pe:kind == 1 }, {
			local Int is prevHover: :hoverIndex;
			if({ :bounds:contains(px: pe:x, py: pe:y) }, {
				local Int is idx: (pe:y - :bounds:y) / itemH;
				:hoverIndex: if({ idx >= 0 && idx < :options:length() }, { idx }, { -1 });
			}, {
				:hoverIndex: -1;
			});
			return :hoverIndex != prevHover;
		});
		if({ pe:kind == 2 && pe:isLeftButton() && !pe:pressed && :bounds:contains(px: pe:x, py: pe:y) }, {
			local Int is idx: (pe:y - :bounds:y) / itemH;
			if({ idx >= 0 && idx < :options:length() }, {
				:onPick(idx);
				return true;
			});
		});
		return false;
	}
}
