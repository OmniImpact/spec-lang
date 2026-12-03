#! Package base:scrap
#! Shared mouse-follow and draggable/droppable coordination state rendered above the widget tree.

Class is DragDropState{
	replace [String] is namespace: ['base', 'scrap'];

	merge [[String]] is using: [
		['base', 'fabric', [Color, DrawContext, StrokeStyle]],
		['base', 'suit', [Theme, EffectConfig, Material, MaterialEdge, MaterialLayer]],
		['base', 'suit', 'layout', [Rect, Scale]]
	];

	held DragDropState is shared: DragDropState();

	Boolean is active: false;
	String is payload: '';
	String is label: '';
	Int is ptrX: -1;
	Int is ptrY: -1;
	Boolean is dropAccepted: false;
	Rect is dropBounds: Rect();
	Function is activeDropHandler: local Function(String is _payload){};

	## Executes begin drag with [payload], [label], [x], [y].
	Function is beginDrag(String is payload, String is label, Int is x, Int is y){
		:active: true;
		:payload: payload;
		:label: label;
		:ptrX: x;
		:ptrY: y;
		:dropAccepted: false;
		:dropBounds: Rect();
		:activeDropHandler: local Function(String is _payload){};
	}

	## Sets drop target using [accepted], [bounds], [handler].
	Function is setDropTarget(Boolean is accepted, Rect is bounds, Function is handler){
		:dropAccepted: accepted;
		:dropBounds: bounds;
		:activeDropHandler: handler;
	}

	## Executes update pointer with [x], [y].
	Function is updatePointer(Int is x, Int is y){
		:ptrX: x;
		:ptrY: y;
		if({ :dropAccepted && !:dropBounds:contains(px: x, py: y) }, {
			:dropAccepted: false;
			:dropBounds: Rect();
			:activeDropHandler: local Function(String is _payload){};
		});
	}

	## Executes finish drag.
	Function is finishDrag(){
		if({ :active && :dropAccepted }, {
			local Function is cb: :activeDropHandler;
			cb(:payload);
		});
		:active: false;
		:payload: '';
		:label: '';
		:dropAccepted: false;
		:dropBounds: Rect();
		:activeDropHandler: local Function(String is _payload){};
	}

	## Executes paint overlay with [ctx], [theme], [scale], [winW], ....
	Function is paintOverlay(DrawContext is ctx, Theme is theme, Scale is scale, Int is winW: 0, Int is winH: 0){
		if({ !:active || :label == '' || :ptrX < 0 || :ptrY < 0 }, { return; });
		local Float is uiSf: theme:sizes:uiScaleFactor;
		local Float is sf: scale:factor * uiSf;
		local Int is fpx: scale:px(pt: theme:sizes:baseTextPt * uiSf);
		if({ fpx < 10 }, { fpx: 10; });
		local Int is padX: scale:px(pt: theme:sizes:controlPaddingPt * 2.0 * uiSf);
		local Int is padY: scale:px(pt: theme:sizes:compactControlPaddingPt * 2.0 * uiSf);
		local Int is tw: DrawContext:measureWidth(text: :label, pixelHeight: fpx);
		local Int is th: DrawContext:measureHeight(pixelHeight: fpx);
		local Int is bw: tw + padX * 2;
		local Int is bh: th + padY * 2;
		local Int is gx: :ptrX + scale:px(pt: (theme:sizes:baseTextPt * 1.2) * uiSf);
		local Int is gy: :ptrY + scale:px(pt: (theme:sizes:baseTextPt * 1.2) * uiSf);
		if({ winW > 0 && gx + bw > winW - 2 }, { gx: winW - bw - 2; });
		if({ winH > 0 && gy + bh > winH - 2 }, { gy: winH - bh - 2; });
		if({ gx < 2 }, { gx: 2; });
		if({ gy < 2 }, { gy: 2; });

		local Material is btn: theme:button;
		local MaterialEdge is ed: btn:resolvedEdge();
		local Color is borderCol: if({ :dropAccepted }, {
			theme:accent:resolvedBackground():fill:baseColorA()
		}, { ed:color });
		local Material is badgeMat: Material(
			name: 'dragBadge',
			background: btn:resolvedBackground(),
			edge: MaterialEdge(style: ed:style, thicknessPt: if({ ed:thicknessPt > 0.0 }, { ed:thicknessPt }, { 1.0 }), color: borderCol, cornerRadiusPt: ed:cornerRadiusPt),
			layer: theme:layer:resolvedLayer()
		);
		if({ btn:hasAnchor() }, { badgeMat:setAnchor(anchor: btn:anchorMaterial()); });
		badgeMat:render(ctx: ctx, x: gx, y: gy, w: bw, h: bh, scaleFactor: sf, effect: theme:effects:active, useCache: false);
		local Int is fg: theme:foreground:background:fill:baseColorA():toArgb();
		ctx:drawText(x: gx + padX, y: gy + padY, text: :label, color: fg, pixelHeight: fpx);
	}
}
