#! Package base:scrap
#! Drop zone wrapper ([Node]) that highlights when a [Draggable] hovers during a drag and fires [onDrop] on release.

Class of Node is DropTarget{
	replace [String] is namespace: ['base', 'scrap'];

	merge [[String]] is using: [
		['base', 'suit', InputEvent],
		['base', 'fabric', DrawContext],
		['base', 'suit', 'layout', [Node, Size, Rect, Constraints]],
		['base', 'scrap', [DragDropState, ParsedEvent]]
	];

	Node is child: Node();
	Function is onDrop: local Function(String is _payload){};
	Boolean is dragHover: false;

	## Initializes a new [DropTarget] instance with [child].
	replace Function is init(
		Node is child: Node(),
		Function is onDrop: local Function(String is _payload){},
		String is tooltip: ''
	){
		:child: child;
		:onDrop: onDrop;
		:dragHover: false;
		:tooltip: tooltip;
		:addChild(child: child);
	}

	## Measures the desired size of this node within [c].
	replace Function of Size is onMeasure(Constraints is c){
		local Size is cs: :child:measure(c: c);
		return Size(width: c:clampW(w: cs:width), height: c:clampH(h: cs:height));
	}

	## Arranges this node and its children inside [bounds].
	replace Function is onArrange(Rect is bounds){
		:child:arrange(bounds: bounds);
	}

	## Executes paint with [ctx].
	replace Function is paint(DrawContext is ctx){
		if({ !:visible }, { return; });
		local Int is i: 0;
		while({ i < :children:length() }, {
			:children:get(index: i):paint(ctx: ctx);
			i: i + 1;
		});
		if({ :dragHover && DragDropState:shared:active }, {
			local Int is bw: :px(pt: (:activeTheme:panel:resolvedEdge():thicknessPt * 2.0) * :activeTheme:sizes:uiScaleFactor);
			if({ bw < 2 }, { bw: 2; });
			local Int is radPx: :px(pt: :activeTheme:panel:resolvedEdge():cornerRadiusPt * :activeTheme:sizes:uiScaleFactor);
			local Int is col: :activeTheme:accent:resolvedBackground():fill:baseColorA():toArgb();
			ctx:strokeRoundRect(x: :bounds:x, y: :bounds:y, w: :bounds:width, h: :bounds:height, radius: radPx, color: col, thickness: bw);
		});
	}

	## Processes overlay input [ev] and returns `true` if handled.
	replace Function of Boolean is onOverlayEvent(InputEvent is ev){
		if({ !:visible }, { return false; });
		local Int is i: :children:length() - 1;
		while({ i >= 0 }, {
			if({ :children:get(index: i):onOverlayEvent(ev: ev) }, { return true; });
			i: i - 1;
		});
		local ParsedEvent is pe: ParsedEvent:from(ev: ev);
		if({ DragDropState:shared:active }, {
			if({ pe:kind == 1 }, {
				local Boolean is over: :containsPoint(x: pe:x, y: pe:y);
				if({ over }, {
					DragDropState:shared:setDropTarget(accepted: true, bounds: :bounds, handler: :onDrop);
				});
				:dragHover: over;
				return false;
			});
			if({ pe:kind == 2 && pe:isLeftButton() && !pe:pressed }, {
				:dragHover: false;
				return false;
			});
		}, {
			if({ :dragHover }, { :dragHover: false; });
		});
		return false;
	}
}
