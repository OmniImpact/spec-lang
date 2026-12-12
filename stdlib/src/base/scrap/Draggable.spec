#! Package base:scrap
#! Draggable wrapper ([Node]) that initiates a [DragDropState] mouse-follow drag with optional 6-dot grip indicator.

Class of Node is Draggable{
	replace [String] is namespace: ['base', 'scrap'];

	merge [[String]] is using: [
		['base', 'suit', InputEvent],
		['base', 'fabric', DrawContext],
		['base', 'suit', 'layout', [Node, Size, Rect, Constraints]],
		['base', 'scrap', [DragDropState, Gripper, ParsedEvent]]
	];

	Node is child: ();
	String is payload: '';
	String is dragLabel: '';
	Boolean is showGrip: true;
	Function is onDragStart: local Function(String is _payload){};
	Function is onDragEnd: local Function(String is _payload){};
	Function is onClick: local Function(String is _payload){};

	Boolean is dragging: false;
	Int is startX: 0;
	Int is startY: 0;
	Boolean is startedThreshold: false;

	## Initializes a new [Draggable] instance with [child].
	replace Function is init(
		Node is child: (),
		String is payload: '',
		String is dragLabel: '',
		Boolean is showGrip: true,
		Function is onDragStart: local Function(String is _payload){},
		Function is onDragEnd: local Function(String is _payload){},
		String is tooltip: '',
		Function is onClick: local Function(String is _payload){}
	){
		:child: child;
		:payload: payload;
		:dragLabel: dragLabel;
		:showGrip: showGrip;
		:onDragStart: onDragStart;
		:onDragEnd: onDragEnd;
		:tooltip: tooltip;
		:onClick: onClick;
		addChild(child: child);
	}

	local Function of Int is gripWidthPx(){
		if { !showGrip } then { return 0; }
		local Float is sf: activeScale:factor * activeTheme:sizes:uiScaleFactor;
		local Int is pad: px(pt: activeTheme:sizes:controlPaddingPt * activeTheme:sizes:uiScaleFactor);
		if { pad < 2 } then { pad: 2; }
		return Gripper:shared:gridWidthPx(cols: 2, baseTextPt: activeTheme:sizes:baseTextPt, scaleFactor: sf) + (pad * 2);
	}

	## Measures the desired size of this node within [c].
	replace Function of Size is onMeasure(Constraints is c){
		local Int is gw: gripWidthPx();
		local Int is availW: if({ c:isBoundedW() }, {
			if({ c:maxW > gw }, { c:maxW - gw }, { 0 })
		}, { Constraints:UNBOUNDED });
		local Size is cs: child:measure(c: Constraints(minW: 0, maxW: availW, minH: c:minH, maxH: c:maxH));
		return Size(width: c:clampW(w: cs:width + gw), height: c:clampH(h: cs:height));
	}

	## Arranges this node and its children inside [bounds].
	replace Function is onArrange(Rect is bounds){
		local Int is gw: gripWidthPx();
		local Int is cw: if({ bounds:width > gw }, { bounds:width - gw }, { 0 });
		child:arrange(bounds: Rect(x: bounds:x + gw, y: bounds:y, width: cw, height: bounds:height));
	}

	## Paints this node onto [ctx].
	replace Function is onPaint(DrawContext is ctx){
		if { showGrip } then {
			local Float is sf: activeScale:factor * activeTheme:sizes:uiScaleFactor;
			local Int is pad: px(pt: activeTheme:sizes:controlPaddingPt * activeTheme:sizes:uiScaleFactor);
			if { pad < 2 } then { pad: 2; }
			local Int is gx: bounds:x + pad;
			local Int is gy: bounds:y + ((bounds:height - Gripper:shared:gridHeightPx(rows: 3, baseTextPt: activeTheme:sizes:baseTextPt, scaleFactor: sf)) / 2);
			local Int is gCol: if({ dragging }, {
				activeTheme:accent:resolvedBackground():fill:baseColorA():toArgb()
			}, {
				activeTheme:foreground:edge:color:toArgb()
			});
			Gripper:shared:draw(ctx: ctx, x: gx, y: gy, color: gCol, baseTextPt: activeTheme:sizes:baseTextPt, scaleFactor: sf);
		}
	}

	## Executes paint overlay with [ctx].
	replace Function is paintOverlay(DrawContext is ctx){
		if { !visible } then { return; }
		local Int is i: 0;
		while { i < children:length() } {
			children:get(index: i):paintOverlay(ctx: ctx);
			i: i + 1;
		}
		if { startedThreshold && DragDropState:shared:active } then {
			DragDropState:shared:paintOverlay(ctx: ctx, theme: activeTheme, scale: activeScale);
		}
	}

	## Processes overlay input [ev] and returns `true` if handled.
	replace Function of Boolean is onOverlayEvent(InputEvent is ev){
		if { !visible } then { return false; }
		local Int is i: children:length() - 1;
		while { i >= 0 } {
			if { children:get(index: i):onOverlayEvent(ev: ev) } then { return true; }
			i: i - 1;
		}
		if { !dragging } then { return false; }
		local ParsedEvent is pe: ParsedEvent:from(ev: ev);
		if { pe:kind == 1 } then {
			if { !startedThreshold } then {
				local Int is dx: if({ pe:x >= startX }, { pe:x - startX }, { startX - pe:x });
				local Int is dy: if({ pe:y >= startY }, { pe:y - startY }, { startY - pe:y });
				local Int is thresh: px(pt: (activeTheme:sizes:baseTextPt * 0.4) * activeTheme:sizes:uiScaleFactor);
				if { thresh < 3 } then { thresh: 3; }
				if { dx + dy >= thresh } then {
					startedThreshold: true;
					local String is lbl: if({ dragLabel != '' }, { dragLabel }, { payload });
					DragDropState:shared:beginDrag(payload: payload, label: lbl, x: pe:x, y: pe:y);
					local Function is scb: onDragStart;
					scb(payload);
				}
			} else {
				DragDropState:shared:updatePointer(x: pe:x, y: pe:y);
			}
			return false;
		}
		if { pe:kind == 2 && pe:isLeftButton() && !pe:pressed } then {
			local Boolean is wasActive: startedThreshold;
			dragging: false;
			startedThreshold: false;
			if { wasActive } then {
				DragDropState:shared:finishDrag();
				local Function is ecb: onDragEnd;
				ecb(payload);
			} else if { containsPoint(x: pe:x, y: pe:y) } then {
				local Function is ccb: onClick;
				ccb(payload);
			}
			return true;
		}
		return false;
	}

	## Processes input [ev] and returns `true` if handled.
	replace Function of Boolean is onEvent(InputEvent is ev){
		if { !visible } then { return false; }
		local ParsedEvent is pe: ParsedEvent:from(ev: ev);
		if { pe:kind == 2 && pe:isLeftButton() && pe:pressed && containsPoint(x: pe:x, y: pe:y) } then {
			local Int is gw: gripWidthPx();
			if { gw > 0 && pe:x < bounds:x + gw } then {
				dragging: true;
				startX: pe:x;
				startY: pe:y;
				startedThreshold: false;
				return true;
			}
			if { child:onEvent(ev: ev) } then { return true; }
			dragging: true;
			startX: pe:x;
			startY: pe:y;
			startedThreshold: false;
			return true;
		}
		return child:onEvent(ev: ev);
	}
}
