#! Package base:scrap
#! Classic titled container box that breaks its top border around the header label.

Class of Node is GroupBox{
	replace [String] is namespace: ['base', 'scrap'];

	merge [[String]] is using: [
		['base', 'fabric', DrawContext],
		['base', 'suit', AccessibleRole],
		['base', 'suit', 'layout', [Node, Size, Rect, Constraints]]
	];

	String is title: '';
	Node is titleTrailing: ();
	Node is child: ();
	Float is paddingPt: 8.0;
	local Boolean is autoTipSet: false;

	## Returns the semantic accessibility role (`CONTAINER`).
	replace Function of AccessibleRole is accessibleRole(){ return AccessibleRole:CONTAINER; }

	## Initializes a new [GroupBox] with [title], optional [titleTrailing], [child], and [paddingPt].
	replace Function is init(
		String is title: '',
		Node is child: (),
		Float is paddingPt: 8.0,
		Float is marginPt: 0.0,
		Node is titleTrailing: ()
	){
		:title: title;
		:child: child;
		:paddingPt: paddingPt;
		:titleTrailing: titleTrailing;
		setMarginPt(all: marginPt);
		addChild(child: child);
		addChild(child: titleTrailing);
	}

	local Function of Int is titleBandPx(){
		local Float is uiSf: activeTheme:sizes:uiScaleFactor;
		local Int is ph: px(pt: activeTheme:sizes:baseTextPt * uiSf);
		local Int is th: DrawContext:measureHeight(pixelHeight: ph);
		return if({ title:length() > 0 }, { th }, { 0 });
	}

	local Function of String is elideTitle(String is text, Int is maxW, Int is ph){
		if { maxW <= 0 } then { return ''; }
		if { DrawContext:measureWidth(text: text, pixelHeight: ph, bold: true) <= maxW } then {
			return text;
		}
		local String is dots: '…';
		if { DrawContext:measureWidth(text: dots, pixelHeight: ph, bold: true) > maxW } then {
			return '';
		}
		local Int is lo: 0;
		local Int is hi: text:length();
		while { lo < hi } {
			local Int is mid: (lo + hi + 1) / 2;
			local String is cand: "{{text:substring(start: 0, end: mid):trim()}}{{dots}}";
			if { DrawContext:measureWidth(text: cand, pixelHeight: ph, bold: true) <= maxW } then {
				lo: mid;
			} else {
				hi: mid - 1;
			}
		}
		if { lo <= 0 } then { return dots; }
		return "{{text:substring(start: 0, end: lo):trim()}}{{dots}}";
	}

	## Measures the desired size of this node within [c].
	replace Function of Size is onMeasure(Constraints is c){
		local Float is uiSf: activeTheme:sizes:uiScaleFactor;
		local Int is pad: px(pt: paddingPt * uiSf);
		local Int is band: titleBandPx();
		local Int is topOff: if({ band > 0 }, { band + 2 }, { 1 });
		local Int is ph: px(pt: activeTheme:sizes:baseTextPt * uiSf);
		local Int is th: DrawContext:measureHeight(pixelHeight: ph);
		local Int is tszW: titleTrailing:measure(c: Constraints(minW: 0, maxW: c:maxW, minH: 0, maxH: th)):width;
		local Int is trailW: if({ tszW > 0 }, { tszW + px(pt: 8.0 * uiSf) }, { 0 });
		local Int is titleMinW: if({ title:length() > 0 || tszW > 0 }, {
			trailW + pad * 2 + px(pt: 28.0 * uiSf)
		}, { 0 });
		local Constraints is inner: c:deflate(dw: pad * 2 + 2, dh: topOff + pad + 1);
		local Size is csz: child:measure(c: inner);
		local Int is prefW: csz:width + pad * 2 + 2;
		if { titleMinW > prefW } then { prefW: titleMinW; }
		local Int is prefH: csz:height + topOff + pad + 1;
		return Size(width: c:clampW(w: prefW), height: c:clampH(h: prefH));
	}

	## Arranges [child] inside the bordered content area.
	replace Function is onArrange(Rect is bounds){
		local Float is uiSf: activeTheme:sizes:uiScaleFactor;
		local Int is pad: px(pt: paddingPt * uiSf);
		local Int is band: titleBandPx();
		local Int is topOff: if({ band > 0 }, { band + 2 }, { 1 });
		local Int is ph: px(pt: activeTheme:sizes:baseTextPt * uiSf);
		local Int is th: DrawContext:measureHeight(pixelHeight: ph);
		local Int is leadW: px(pt: 10.0 * uiSf);
		local Int is gapPad: px(pt: 4.0 * uiSf);
		local Int is tszW: titleTrailing:measure(c: Constraints(minW: 0, maxW: bounds:width, minH: 0, maxH: th)):width;
		local Int is trailGap: if({ tszW > 0 }, { px(pt: 8.0 * uiSf) }, { 0 });
		local Int is tx: bounds:x + leadW + gapPad;
		local Int is maxTitleW: bounds:width - leadW - gapPad * 2 - trailGap - tszW - 1;
		local String is shown: if({ title:length() > 0 }, { elideTitle(text: title, maxW: maxTitleW, ph: ph) }, { '' });
		local Boolean is isCut: title:length() > 0 && shown != title;
		if { isCut } then {
			if { tooltip:length() == 0 || autoTipSet } then {
				tooltip: title;
				autoTipSet: true;
			}
		} else {
			if { autoTipSet } then {
				tooltip: '';
				autoTipSet: false;
			}
		}
		local Int is tw: if({ shown:length() > 0 }, { DrawContext:measureWidth(text: shown, pixelHeight: ph, bold: true) }, { 0 });
		if { tszW > 0 } then {
			local Int is trX: tx + tw + trailGap;
			titleTrailing:arrange(bounds: Rect(x: trX, y: bounds:y, width: tszW, height: th));
		}
		local Int is innerW: bounds:width - pad * 2 - 2;
		local Int is innerH: bounds:height - topOff - pad - 1;
		if { innerW < 0 } then { innerW: 0; }
		if { innerH < 0 } then { innerH: 0; }
		child:measure(c: Constraints(minW: innerW, maxW: innerW, minH: 0, maxH: innerH));
		child:arrange(bounds: Rect(x: bounds:x + pad + 1, y: bounds:y + topOff, width: innerW, height: innerH));
	}

	## Paints the titled border frame onto [ctx].
	replace Function is onPaint(DrawContext is ctx){
		if { bounds:width <= 2 || bounds:height <= 2 } then { return; }
		local Float is uiSf: activeTheme:sizes:uiScaleFactor;
		local Int is ph: px(pt: activeTheme:sizes:baseTextPt * uiSf);
		local Int is th: DrawContext:measureHeight(pixelHeight: ph);
		local Int is fg: activeTheme:foreground:background:fill:baseColorA():toArgb();
		local Int is borderCol: activeTheme:panel:edge:color:toArgb();
		local Int is topY: bounds:y + if({ title:length() > 0 }, { th / 2 }, { 0 });
		local Int is botY: bounds:y + bounds:height - 1;
		local Int is leftX: bounds:x;
		local Int is rightX: bounds:x + bounds:width - 1;
		local Int is boxH: botY - topY;
		if { boxH < 1 } then { return; }

		# Left, right, and bottom border strokes.
		ctx:fillRect(x: leftX, y: topY, w: 1, h: boxH + 1, color: borderCol);
		ctx:fillRect(x: rightX, y: topY, w: 1, h: boxH + 1, color: borderCol);
		ctx:fillRect(x: leftX, y: botY, w: bounds:width, h: 1, color: borderCol);

		if { title:length() > 0 } then {
			local Int is leadW: px(pt: 10.0 * uiSf);
			local Int is gapPad: px(pt: 4.0 * uiSf);
			local Int is tx: leftX + leadW + gapPad;
			local Int is tszW: titleTrailing:bounds:width;
			local Int is trailGap: if({ tszW > 0 }, { px(pt: 8.0 * uiSf) }, { 0 });
			local Int is maxTitleW: rightX - tx - gapPad - trailGap - tszW;
			local String is shown: elideTitle(text: title, maxW: maxTitleW, ph: ph);
			local Int is tw: if({ shown:length() > 0 }, { DrawContext:measureWidth(text: shown, pixelHeight: ph, bold: true) }, { 0 });
			local Int is afterX: tx + tw + trailGap + tszW + gapPad;
			ctx:fillRect(x: leftX, y: topY, w: leadW, h: 1, color: borderCol);
			if { afterX < rightX } then {
				ctx:fillRect(x: afterX, y: topY, w: rightX - afterX + 1, h: 1, color: borderCol);
			}
			if { shown:length() > 0 } then {
				ctx:drawText(x: tx, y: bounds:y, text: shown, color: fg, pixelHeight: ph, bold: true);
			}
		} else {
			ctx:fillRect(x: leftX, y: topY, w: bounds:width, h: 1, color: borderCol);
		}
	}
}
