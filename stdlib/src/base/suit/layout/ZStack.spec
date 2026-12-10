#! Package base:suit:layout
#! Overlays all children inside the same bounds, sizing to the largest child.

Class of Node is ZStack{
	replace [String] is namespace: ['base', 'suit', 'layout'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'signal', [BoolEmitter, FloatEmitter]],
		['base', 'suit', AccessibleRole],
		['base', 'suit', 'layout', [Node, Size, Rect, Constraints]]
	];

	## Returns the semantic accessibility role (`CONTAINER`).
	replace Function of AccessibleRole is accessibleRole(){ return AccessibleRole:CONTAINER; }

	## Initializes a new [ZStack] instance with [children].
	replace Function is init(
		Array of Node is children: Array(),
		Boolean | BoolEmitter is visible: true,
		Boolean | BoolEmitter is enabled: true,
		Float | FloatEmitter is marginPt: 0.0
	){
		bindVisible(prop: visible);
		bindEnabled(prop: enabled);
		bindMarginPt(prop: marginPt);
		local Int is i: 0;
		while { i < children:length() } {
			addChild(child: children:get(index: i));
			i: i + 1;
		}
	}

	## Measures the desired size of this node within [c].
	replace Function of Size is onMeasure(Constraints is c){
		local Int is padX: px(pt: padLeftPt) + px(pt: padRightPt);
		local Int is padY: px(pt: padTopPt) + px(pt: padBottomPt);
		local Constraints is inner: c:deflate(dw: padX, dh: padY);
		local Int is maxW: 0;
		local Int is maxH: 0;
		local Int is i: 0;
		while { i < children:length() } {
			local Size is sz: children:get(index: i):measure(c: inner);
			if { sz:width > maxW } then { maxW: sz:width; }
			if { sz:height > maxH } then { maxH: sz:height; }
			i: i + 1;
		}
		return Size(width: c:clampW(w: maxW + padX), height: c:clampH(h: maxH + padY));
	}

	## Arranges this node and its children inside [bounds].
	replace Function is onArrange(Rect is bounds){
		local Rect is inner: contentRect(bounds: bounds);
		local Int is i: 0;
		while { i < children:length() } {
			children:get(index: i):arrange(bounds: inner);
			i: i + 1;
		}
	}
}
