#! Package base:scrap
#! Compact standalone horizontal bar supporting text slots, borders, and embedded child widgets.

Class of Node is Bar{
	replace [String] is namespace: ['base', 'scrap'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'suit', [AccessibleRole, InputEvent]],
		['base', 'fabric', DrawContext],
		['base', 'suit', 'layout', [Node, Size, Rect, Constraints, Axis, Align, Flex]],
		['base', 'scrap', ParsedEvent]
	];

	String is leftText: '';

	## Returns the semantic accessibility role (`CONTAINER`).
	replace Function of AccessibleRole is accessibleRole(){ return AccessibleRole:CONTAINER; }
	String is centerText: '';
	String is rightText: '';
	Boolean is drawTopBorder: false;
	Boolean is drawBottomBorder: true;
	Boolean is compact: true;
	Boolean is rightInteractive: false;
	Function is onRightClick: local Function(Int is _x, Int is _y){};

	local Array of Node is leftWidgets: Array();
	local Array of Node is centerWidgets: Array();
	local Array of Node is rightWidgets: Array();
	local Flex is leftRow: (axis: Axis:HORIZONTAL, crossAlign: Align:CENTER, gapPt: 6.0);
	local Flex is centerRow: (axis: Axis:HORIZONTAL, crossAlign: Align:CENTER, gapPt: 6.0);
	local Flex is rightRow: (axis: Axis:HORIZONTAL, crossAlign: Align:CENTER, gapPt: 6.0);

	## Initializes a new [Bar] instance with [leftText], [centerText], [rightText], [leftWidgets].
	replace Function is init(
		String is leftText: '',
		String is centerText: '',
		String is rightText: '',
		Array of Node is leftWidgets: Array(),
		Array of Node is centerWidgets: Array(),
		Array of Node is rightWidgets: Array(),
		Boolean is drawTopBorder: false,
		Boolean is drawBottomBorder: true,
		Boolean is compact: true,
		Boolean is rightInteractive: false,
		Function is onRightClick: local Function(Int is _x, Int is _y){}
	){
		:leftText: leftText;
		:centerText: centerText;
		:rightText: rightText;
		:drawTopBorder: drawTopBorder;
		:drawBottomBorder: drawBottomBorder;
		:compact: compact;
		:rightInteractive: rightInteractive;
		:onRightClick: onRightClick;
		:leftWidgets: leftWidgets;
		:centerWidgets: centerWidgets;
		:rightWidgets: rightWidgets;
		leftRow: Flex(axis: Axis:HORIZONTAL, crossAlign: Align:CENTER, gapPt: 4.0);
		centerRow: Flex(axis: Axis:HORIZONTAL, crossAlign: Align:CENTER, gapPt: 4.0);
		rightRow: Flex(axis: Axis:HORIZONTAL, crossAlign: Align:CENTER, gapPt: 4.0);

		local Int is i: 0;
		while { i < leftWidgets:length() } {
			leftRow:addChild(child: leftWidgets:get(index: i));
			i: i + 1;
		}
		local Int is ci: 0;
		while { ci < centerWidgets:length() } {
			centerRow:addChild(child: centerWidgets:get(index: ci));
			ci: ci + 1;
		}
		local Int is j: 0;
		while { j < rightWidgets:length() } {
			rightRow:addChild(child: rightWidgets:get(index: j));
			j: j + 1;
		}
		addChild(child: leftRow);
		addChild(child: centerRow);
		addChild(child: rightRow);
	}

	## Sets left text using [next].
	Function is setLeftText(String is next){ leftText: next; }
	## Sets center text using [next].
	Function is setCenterText(String is next){ centerText: next; }
	## Sets right text using [next].
	Function is setRightText(String is next){ rightText: next; }

	local Function of Int is barH(){
		local Float is uiSf: activeTheme:sizes:uiScaleFactor;
		local Int is ph: px(pt: activeTheme:sizes:baseTextPt * uiSf);
		local Float is vPadPt: if({ compact }, { activeTheme:sizes:compactControlPaddingPt }, { activeTheme:sizes:controlPaddingPt });
		local Int is baseH: DrawContext:measureHeight(pixelHeight: ph) + px(pt: vPadPt * 2.0 * uiSf);
		return if({ baseH < 22 }, { 22 }, { baseH });
	}

	## Measures the desired size of this node within [c].
	replace Function of Size is onMeasure(Constraints is c){
		local Float is uiSf: activeTheme:sizes:uiScaleFactor;
		local Int is padX: px(pt: activeTheme:sizes:controlPaddingPt * uiSf);
		local Int is padY: px(pt: (if({ compact }, { activeTheme:sizes:compactControlPaddingPt }, { activeTheme:sizes:controlPaddingPt })) * uiSf);
		local Size is lsz: leftRow:measure(c: Constraints(minW: 0, maxW: c:maxW, minH: 0, maxH: c:maxH));
		local Size is csz: centerRow:measure(c: Constraints(minW: 0, maxW: c:maxW, minH: 0, maxH: c:maxH));
		local Size is rsz: rightRow:measure(c: Constraints(minW: 0, maxW: c:maxW, minH: 0, maxH: c:maxH));
		local Int is maxH: barH();
		if { lsz:height + (padY * 2) > maxH } then { maxH: lsz:height + (padY * 2); }
		if { csz:height + (padY * 2) > maxH } then { maxH: csz:height + (padY * 2); }
		if { rsz:height + (padY * 2) > maxH } then { maxH: rsz:height + (padY * 2); }

		local Int is ph: px(pt: activeTheme:sizes:baseTextPt * uiSf);
		local Int is minW: lsz:width + csz:width + rsz:width + (padX * 2);
		if { leftText != '' } then { minW: minW + DrawContext:measureWidth(text: leftText, pixelHeight: ph) + padX; }
		if { centerText != '' } then { minW: minW + DrawContext:measureWidth(text: centerText, pixelHeight: ph) + padX; }
		if { rightText != '' } then { minW: minW + DrawContext:measureWidth(text: rightText, pixelHeight: ph) + padX; }
		local Int is w: if({ c:isBoundedW() && c:maxW > minW }, { c:maxW }, { minW });
		return Size(width: c:clampW(w: w), height: c:clampH(h: maxH));
	}

	## Arranges this node and its children inside [bounds].
	replace Function is onArrange(Rect is bounds){
		local Float is uiSf: activeTheme:sizes:uiScaleFactor;
		local Int is padX: px(pt: activeTheme:sizes:controlPaddingPt * uiSf);
		local Size is lsz: leftRow:measure(c: Constraints(minW: 0, maxW: bounds:width, minH: 0, maxH: bounds:height));
		local Int is availRight: bounds:width - (padX * 2) - (if({ lsz:width > 0 }, { lsz:width + padX }, { 0 }));
		if { availRight < 0 } then { availRight: 0; }
		local Size is csz: centerRow:measure(c: Constraints(minW: 0, maxW: bounds:width, minH: 0, maxH: bounds:height));
		local Size is rsz: rightRow:measure(c: Constraints(minW: 0, maxW: availRight, minH: 0, maxH: bounds:height));
		local Int is ly: bounds:y + ((bounds:height - lsz:height) / 2);
		local Int is cy: bounds:y + ((bounds:height - csz:height) / 2);
		local Int is ry: bounds:y + ((bounds:height - rsz:height) / 2);
		leftRow:arrange(bounds: Rect(x: bounds:x + padX, y: ly, width: lsz:width, height: lsz:height));
		centerRow:arrange(bounds: Rect(x: bounds:x + ((bounds:width - csz:width) / 2), y: cy, width: csz:width, height: csz:height));
		rightRow:arrange(bounds: Rect(x: bounds:x + bounds:width - padX - rsz:width, y: ry, width: rsz:width, height: rsz:height));
	}

	## Paints this node onto [ctx].
	replace Function is onPaint(DrawContext is ctx){
		local Float is uiSf: activeTheme:sizes:uiScaleFactor;
		local Float is sf: activeScale:factor * uiSf;
		activeTheme:panel:render(ctx: ctx, x: bounds:x, y: bounds:y, w: bounds:width, h: bounds:height, scaleFactor: sf);
		if { drawTopBorder } then {
			activeTheme:groove:render(ctx: ctx, x: bounds:x, y: bounds:y, w: bounds:width, h: 1, scaleFactor: sf);
		}
		if { drawBottomBorder } then {
			activeTheme:groove:render(ctx: ctx, x: bounds:x, y: bounds:y + bounds:height - 1, w: bounds:width, h: 1, scaleFactor: sf);
		}

		local Int is ph: px(pt: activeTheme:sizes:baseTextPt * uiSf);
		local Int is th: DrawContext:measureHeight(pixelHeight: ph);
		local Int is ty: bounds:y + ((bounds:height - th) / 2);
		local Int is padX: px(pt: activeTheme:sizes:controlPaddingPt * uiSf);
		local Int is fg: activeTheme:foreground:background:fill:baseColorA():toArgb();

		if { leftText != '' } then {
			local Int is lx: bounds:x + padX + (if({ leftRow:bounds:width > 0 }, { leftRow:bounds:width + padX }, { 0 }));
			ctx:drawText(x: lx, y: ty, text: leftText, color: fg, pixelHeight: ph);
		}
		if { centerText != '' } then {
			local Int is cw: DrawContext:measureWidth(text: centerText, pixelHeight: ph);
			ctx:drawText(x: bounds:x + ((bounds:width - cw) / 2), y: ty, text: centerText, color: fg, pixelHeight: ph);
		}
		if { rightText != '' } then {
			local Int is rw: DrawContext:measureWidth(text: rightText, pixelHeight: ph);
			local Int is rx: bounds:x + bounds:width - padX - rw - (if({ rightRow:bounds:width > 0 }, { rightRow:bounds:width + padX }, { 0 }));
			ctx:drawText(x: rx, y: ty, text: rightText, color: fg, pixelHeight: ph);
		}
	}

	## Handles the handle event callback with [ev].
	replace Function of Boolean is onHandleEvent(InputEvent is ev){
		if { !rightInteractive } then { return false; }
		local ParsedEvent is pe: ParsedEvent:from(ev: ev);
		if { pe:kind == 2 && pe:isRightButton() && !pe:pressed && containsPoint(x: pe:x, y: pe:y) } then {
			local Function is cb: onRightClick;
			cb(pe:x, pe:y);
			return true;
		}
		if { pe:kind == 2 && pe:isLeftButton() && !pe:pressed && rightText != '' && containsPoint(x: pe:x, y: pe:y) } then {
			local Float is uiSf: activeTheme:sizes:uiScaleFactor;
			local Int is ph: px(pt: activeTheme:sizes:baseTextPt * uiSf);
			local Int is padX: px(pt: activeTheme:sizes:controlPaddingPt * uiSf);
			local Int is rw: DrawContext:measureWidth(text: rightText, pixelHeight: ph);
			local Int is rx: bounds:x + bounds:width - padX - rw - (if({ rightRow:bounds:width > 0 }, { rightRow:bounds:width + padX }, { 0 }));
			if { pe:x >= rx - padX } then {
				local Function is cb: onRightClick;
				cb(pe:x, pe:y);
				return true;
			}
		}
		return false;
	}
}
