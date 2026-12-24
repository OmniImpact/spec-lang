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
	Node is child: ();
	Float is paddingPt: 8.0;

	## Returns the semantic accessibility role (`CONTAINER`).
	replace Function of AccessibleRole is accessibleRole(){ return AccessibleRole:CONTAINER; }

	## Initializes a new [GroupBox] with [title], [child], and [paddingPt].
	replace Function is init(
		String is title: '',
		Node is child: (),
		Float is paddingPt: 8.0,
		Float is marginPt: 0.0
	){
		:title: title;
		:child: child;
		:paddingPt: paddingPt;
		setMarginPt(all: marginPt);
		addChild(child: child);
	}

	local Function of Int is titleBandPx(){
		local Float is uiSf: activeTheme:sizes:uiScaleFactor;
		local Int is ph: px(pt: activeTheme:sizes:baseTextPt * uiSf);
		local Int is th: DrawContext:measureHeight(pixelHeight: ph);
		return if({ title:length() > 0 }, { th }, { 0 });
	}

	## Measures the desired size of this node within [c].
	replace Function of Size is onMeasure(Constraints is c){
		local Float is uiSf: activeTheme:sizes:uiScaleFactor;
		local Int is pad: px(pt: paddingPt * uiSf);
		local Int is band: titleBandPx();
		local Int is topOff: if({ band > 0 }, { band + 2 }, { 1 });
		local Int is ph: px(pt: activeTheme:sizes:baseTextPt * uiSf);
		local Int is titleMinW: if({ title:length() > 0 }, {
			DrawContext:measureWidth(text: title, pixelHeight: ph, bold: true) + pad * 2 + 12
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
			local Int is tw: DrawContext:measureWidth(text: title, pixelHeight: ph, bold: true);
			local Int is afterX: tx + tw + gapPad;
			ctx:fillRect(x: leftX, y: topY, w: leadW, h: 1, color: borderCol);
			if { afterX < rightX } then {
				ctx:fillRect(x: afterX, y: topY, w: rightX - afterX + 1, h: 1, color: borderCol);
			}
			ctx:drawText(x: tx, y: bounds:y, text: title, color: fg, pixelHeight: ph, bold: true);
		} else {
			ctx:fillRect(x: leftX, y: topY, w: bounds:width, h: 1, color: borderCol);
		}
	}
}
