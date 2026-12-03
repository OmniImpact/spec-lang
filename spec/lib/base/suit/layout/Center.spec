#! Package base:suit:layout
#! Centers its child horizontally and vertically within its bounds.

Class of Node is Center{
	replace [String] is namespace: ['base', 'suit', 'layout'];

	merge [[String]] is using: [
		['base', 'suit', 'layout', [Node, Size, Rect, Constraints]]
	];

	## Initializes a new [Center] instance with [child].
	replace Function is init(Node is child: Node()){
		:addChild(child: child);
	}

	## Measures the desired size of this node within [c].
	replace Function of Size is onMeasure(Constraints is c){
		if({ :children:length() == 0 }, {
			return Size(width: c:clampW(w: 0), height: c:clampH(h: 0));
		});
		local Constraints is loose: Constraints(minW: 0, maxW: c:maxW, minH: 0, maxH: c:maxH);
		local Size is cs: :children:get(index: 0):measure(c: loose);
		return Size(width: c:clampW(w: cs:width), height: c:clampH(h: cs:height));
	}

	## Arranges this node and its children inside [bounds].
	replace Function is onArrange(Rect is bounds){
		if({ :children:length() == 0 }, { return; });
		local Node is ch: :children:get(index: 0);
		local Size is cs: ch:desiredSize;
		local Int is cw: if({ cs:width < bounds:width }, { cs:width }, { bounds:width });
		local Int is chH: if({ cs:height < bounds:height }, { cs:height }, { bounds:height });
		local Int is x: bounds:x + ((bounds:width - cw) / 2);
		local Int is y: bounds:y + ((bounds:height - chH) / 2);
		ch:arrange(bounds: Rect(x: x, y: y, width: cw, height: chH));
	}
}
