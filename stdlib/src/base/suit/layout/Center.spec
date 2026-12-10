#! Package base:suit:layout
#! Centers its child horizontally and vertically within its bounds.

Class of Node is Center{
	replace [String] is namespace: ['base', 'suit', 'layout'];

	merge [[String]] is using: [
		['base', 'signal', [BoolEmitter, FloatEmitter]],
		['base', 'suit', AccessibleRole],
		['base', 'suit', 'layout', [Node, Size, Rect, Constraints]]
	];

	## Returns the semantic accessibility role (`CONTAINER`).
	replace Function of AccessibleRole is accessibleRole(){ return AccessibleRole:CONTAINER; }

	## Initializes a new [Center] instance with [child].
	replace Function is init(
		Node is child: (),
		Boolean | BoolEmitter is visible: true,
		Boolean | BoolEmitter is enabled: true,
		Float | FloatEmitter is marginPt: 0.0
	){
		bindVisible(prop: visible);
		bindEnabled(prop: enabled);
		bindMarginPt(prop: marginPt);
		addChild(child: child);
	}

	## Measures the desired size of this node within [c].
	replace Function of Size is onMeasure(Constraints is c){
		local Int is padX: px(pt: padLeftPt) + px(pt: padRightPt);
		local Int is padY: px(pt: padTopPt) + px(pt: padBottomPt);
		if { children:length() == 0 } then {
			return Size(width: c:clampW(w: padX), height: c:clampH(h: padY));
		}
		local Constraints is inner: c:deflate(dw: padX, dh: padY);
		local Constraints is loose: (minW: 0, maxW: inner:maxW, minH: 0, maxH: inner:maxH);
		local Size is cs: children:get(index: 0):measure(c: loose);
		return Size(width: c:clampW(w: cs:width + padX), height: c:clampH(h: cs:height + padY));
	}

	## Arranges this node and its children inside [bounds].
	replace Function is onArrange(Rect is bounds){
		if { children:length() == 0 } then { return; }
		local Rect is inner: contentRect(bounds: bounds);
		local Node is ch: children:get(index: 0);
		local Size is cs: ch:desiredSize;
		local Int is cw: if({ cs:width < inner:width }, { cs:width }, { inner:width });
		local Int is chH: if({ cs:height < inner:height }, { cs:height }, { inner:height });
		local Int is x: inner:x + ((inner:width - cw) / 2);
		local Int is y: inner:y + ((inner:height - chH) / 2);
		ch:arrange(bounds: Rect(x: x, y: y, width: cw, height: chH));
	}
}
