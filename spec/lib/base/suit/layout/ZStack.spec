#! Package base:suit:layout
#! Overlays all children inside the same bounds, sizing to the largest child.

Class of Node is ZStack{
	replace [String] is namespace: ['base', 'suit', 'layout'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'suit', 'layout', [Node, Size, Rect, Constraints]]
	];

	## Initializes a new [ZStack] instance with [children].
	replace Function is init(Array of Node is children: Array()){
		local Int is i: 0;
		while({ i < children:length() }, {
			:addChild(child: children:get(index: i));
			i: i + 1;
		});
	}

	## Measures the desired size of this node within [c].
	replace Function of Size is onMeasure(Constraints is c){
		local Int is maxW: 0;
		local Int is maxH: 0;
		local Int is i: 0;
		while({ i < :children:length() }, {
			local Size is sz: :children:get(index: i):measure(c: c);
			if({ sz:width > maxW }, { maxW: sz:width; });
			if({ sz:height > maxH }, { maxH: sz:height; });
			i: i + 1;
		});
		return Size(width: c:clampW(w: maxW), height: c:clampH(h: maxH));
	}

	## Arranges this node and its children inside [bounds].
	replace Function is onArrange(Rect is bounds){
		local Int is i: 0;
		while({ i < :children:length() }, {
			:children:get(index: i):arrange(bounds: bounds);
			i: i + 1;
		});
	}
}
