#! Package base:scrap
#! Container widget rendering [Theme:panel] behind its optional child, with optional fixed width/height in points.

Class of Node is Panel{
	replace [String] is namespace: ['base', 'scrap'];

	merge [[String]] is using: [
		['base', 'fabric', DrawContext],
		['base', 'suit', [AccessibleRole, InputEvent]],
		['base', 'suit', 'layout', [Node, Size, Constraints]]
	];

	Float is widthPt: 0.0;
	Float is heightPt: 0.0;

	## Returns the semantic accessibility role (`CONTAINER`).
	replace Function of AccessibleRole is accessibleRole(){ return AccessibleRole:CONTAINER; }

	## Initializes a new [Panel] instance with [child].
	replace Function is init(
		Node is child: (),
		Float is widthPt: 0.0,
		Float is heightPt: 0.0,
		Float is paddingPt: 8.0
	){
		:widthPt: widthPt;
		:heightPt: heightPt;
		setPaddingPt(all: paddingPt);
		addChild(child: child);
	}

	## Measures the desired size of this node within [c].
	replace Function of Size is onMeasure(Constraints is c){
		local Int is padX: px(pt: padLeftPt) + px(pt: padRightPt);
		local Int is padY: px(pt: padTopPt) + px(pt: padBottomPt);
		local Int is fw: if({ widthPt > 0.0 }, { px(pt: widthPt * activeTheme:sizes:uiScaleFactor) }, { 0 });
		local Int is fh: if({ heightPt > 0.0 }, { px(pt: heightPt * activeTheme:sizes:uiScaleFactor) }, { 0 });

		local Int is w: fw;
		local Int is h: fh;
		if { children:length() > 0 } then {
			local Constraints is inner: c:deflate(dw: padX, dh: padY);
			local Size is csz: children:get(index: 0):measure(c: inner);
			if { fw <= 0 } then { w: csz:width + padX; }
			if { fh <= 0 } then { h: csz:height + padY; }
		}
		return Size(width: c:clampW(w: w), height: c:clampH(h: h));
	}

	## Paints this node onto [ctx].
	replace Function is onPaint(DrawContext is ctx){
		local Float is sf: activeScale:factor * activeTheme:sizes:uiScaleFactor;
		activeTheme:panel:render(
			ctx: ctx,
			x: bounds:x,
			y: bounds:y,
			w: bounds:width,
			h: bounds:height,
			scaleFactor: sf
		);
	}

	replace Function of Boolean is onHandleEvent(InputEvent is ev){
		return consumePointerOrGesture(ev: ev, includeAxis: false);
	}
}
