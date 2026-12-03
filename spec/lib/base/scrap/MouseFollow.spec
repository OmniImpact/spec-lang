#! Package base:scrap
#! Mouse-follow container primitive ([Node]) that tracks pointer position inside its bounds and paints an optional crosshair and follower badge.

Class of Node is MouseFollow{
	replace [String] is namespace: ['base', 'scrap'];

	merge [[String]] is using: [
		['base', 'suit', InputEvent],
		['base', 'fabric', DrawContext],
		['base', 'suit', 'layout', [Node, Size, Rect, Constraints]],
		['base', 'scrap', ParsedEvent]
	];

	Node is child: Node();
	String is badgeText: '';
	Boolean is showCrosshair: false;
	Function is onFollow: local Function(Int is _x, Int is _y){};

	Boolean is inside: false;
	Int is followX: -1;
	Int is followY: -1;

	## Initializes a new [MouseFollow] instance with [child].
	replace Function is init(
		Node is child: Node(),
		String is badgeText: '',
		Boolean is showCrosshair: false,
		Function is onFollow: local Function(Int is _x, Int is _y){}
	){
		:child: child;
		:badgeText: badgeText;
		:showCrosshair: showCrosshair;
		:onFollow: onFollow;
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
		if({ :inside && :followX >= :bounds:x && :followY >= :bounds:y }, {
			local Float is uiSf: :activeTheme:sizes:uiScaleFactor;
			local Float is sf: :activeScale:factor * uiSf;
			if({ :showCrosshair }, {
				local Int is linePx: :px(pt: (:activeTheme:sizes:baseTextPt * 0.1) * uiSf);
				if({ linePx < 1 }, { linePx: 1; });
				local Int is crossCol: :activeTheme:accent:resolvedBackground():fill:baseColorA():withAlpha(a: 0.45):toArgb();
				ctx:fillRect(x: :followX, y: :bounds:y, w: linePx, h: :bounds:height, color: crossCol);
				ctx:fillRect(x: :bounds:x, y: :followY, w: :bounds:width, h: linePx, color: crossCol);
			});
			if({ :badgeText != '' }, {
				local Int is fpx: :px(pt: :activeTheme:sizes:baseTextPt * uiSf);
				if({ fpx < 10 }, { fpx: 10; });
				local Int is padX: :px(pt: :activeTheme:sizes:controlPaddingPt * uiSf);
				local Int is padY: :px(pt: :activeTheme:sizes:compactControlPaddingPt * uiSf);
				local Int is tw: DrawContext:measureWidth(text: :badgeText, pixelHeight: fpx);
				local Int is th: DrawContext:measureHeight(pixelHeight: fpx);
				local Int is bw: tw + padX * 2;
				local Int is bh: th + padY * 2;
				local Int is bx: :followX + :px(pt: :activeTheme:sizes:baseTextPt * uiSf);
				local Int is by: :followY + :px(pt: (:activeTheme:sizes:baseTextPt * 1.2) * uiSf);
				if({ bx + bw > :bounds:x + :bounds:width - 2 }, { bx: :bounds:x + :bounds:width - bw - 2; });
				if({ by + bh > :bounds:y + :bounds:height - 2 }, { by: :followY - bh - :px(pt: :activeTheme:sizes:containerSpacingPt * uiSf); });
				if({ bx < :bounds:x + 2 }, { bx: :bounds:x + 2; });
				if({ by < :bounds:y + 2 }, { by: :bounds:y + 2; });
				:activeTheme:button:render(ctx: ctx, x: bx, y: by, w: bw, h: bh, scaleFactor: sf);
				local Int is fg: :activeTheme:foreground:background:fill:baseColorA():toArgb();
				ctx:drawText(x: bx + padX, y: by + padY, text: :badgeText, color: fg, pixelHeight: fpx);
			});
		});
	}

	## Processes input [ev] and returns `true` if handled.
	replace Function of Boolean is onEvent(InputEvent is ev){
		if({ !:visible }, { return false; });
		local ParsedEvent is pe: ParsedEvent:from(ev: ev);
		local Boolean is childHandled: :child:onEvent(ev: ev);
		if({ pe:kind == 1 }, {
			local Boolean is over: :containsPoint(x: pe:x, y: pe:y);
			if({ over }, {
				local Boolean is moved: (!:inside) || (:followX != pe:x) || (:followY != pe:y);
				:inside: true;
				:followX: pe:x;
				:followY: pe:y;
				if({ moved }, {
					local Function is cb: :onFollow;
					cb(pe:x - :bounds:x, pe:y - :bounds:y);
				});
			}, {
				:inside: false;
			});
		});
		return childHandled;
	}
}
