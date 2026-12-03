#! Package base:scrap
#! Compact status/count badge pill styled with `theme:button` or a custom accent color.

Class of Node is Badge{
	replace [String] is namespace: ['base', 'scrap'];

	merge [[String]] is using: [
		['base', 'suit', InputEvent],
		['base', 'fabric', [Color, DrawContext, FillStyle, SolidFill]],
		['base', 'suit', [EffectConfig, Material, MaterialBackground, MaterialEdge]],
		['base', 'suit', 'layout', [Node, Size, Constraints]],
		['base', 'scrap', ParsedEvent]
	];

	String is text: '';
	Color is accentColor: Color(r: 0, g: 0, b: 0, a: 0);
	String is tint: '';
	Boolean is accent: false;
	Boolean is closable: false;
	Function is onClose: local Function(){};
	local Boolean is hoveredClose: false;

	## Initializes a new [Badge] instance with [text], [accentColor].
	replace Function is init(
		String is text: '',
		Color is accentColor: Color(r: 0, g: 0, b: 0, a: 0),
		String is tint: '',
		Boolean is accent: false,
		Boolean is closable: false,
		String is tooltip: '',
		Function is onClose: local Function(){}
	){
		:text: text;
		:accentColor: accentColor;
		:tint: tint;
		:accent: accent;
		:closable: closable;
		:tooltip: tooltip;
		:onClose: onClose;
		:pointerTransparent: !closable;
	}

	## Sets text using [next].
	Function is setText(String is next){
		if({ :text != next }, {
			:text: next;
			:markLayoutDirty();
		});
	}

	local Function of Int is fontPx(){
		local Int is px: :px(pt: (:activeTheme:sizes:baseTextPt * 0.85) * :activeTheme:sizes:uiScaleFactor);
		return if({ px < 9 }, { 9 }, { px });
	}

	local Function of Int is closeZoneW(){
		if({ !:closable }, { return 0; });
		return :px(pt: (:activeTheme:sizes:baseTextPt + :activeTheme:sizes:compactControlPaddingPt) * :activeTheme:sizes:uiScaleFactor);
	}

	## Measures the desired size of this node within [c].
	replace Function of Size is onMeasure(Constraints is c){
		local Float is uiSf: :activeTheme:sizes:uiScaleFactor;
		local Int is ph: :fontPx();
		local Int is tw: DrawContext:measureWidth(text: :text, pixelHeight: ph, bold: :accent || :accentColor:alpha() > 0);
		local Int is th: DrawContext:measureHeight(pixelHeight: ph);
		local Int is padX: :px(pt: :activeTheme:sizes:controlPaddingPt * uiSf);
		local Int is padY: :px(pt: :activeTheme:sizes:compactControlPaddingPt * uiSf);
		local Int is cw: :closeZoneW();
		return Size(width: c:clampW(w: tw + (padX * 2) + cw), height: c:clampH(h: th + (padY * 2)));
	}

	## Paints this node onto [ctx].
	replace Function is onPaint(DrawContext is ctx){
		local Float is uiSf: :activeTheme:sizes:uiScaleFactor;
		local Float is sf: :activeScale:factor * uiSf;
		local Material is btn: :activeTheme:button;
		local MaterialEdge is btnEd: btn:resolvedEdge();
		local Float is pillRadPt: if({ sf > 0.0 }, { ((:bounds:height as Float) * 0.5) / sf }, { (:bounds:height as Float) * 0.5 });

		if({ :tint != '' }, {
			local FillStyle is tf: :activeTheme:tints:byName(name: :tint);
			local Material is tintMat: Material(
				name: 'badgeTint',
				background: MaterialBackground(fill: tf),
				edge: MaterialEdge(style: btnEd:style, thicknessPt: btnEd:thicknessPt, color: btnEd:color, cornerRadiusPt: pillRadPt),
				layer: btn:resolvedLayer()
			);
			tintMat:render(ctx: ctx, x: :bounds:x, y: :bounds:y, w: :bounds:width, h: :bounds:height, scaleFactor: sf, useCache: false);
		}, {
		if({ :accentColor:alpha() > 0 }, {
			local Material is accMat: Material(
				name: 'badgeAccent',
				background: MaterialBackground(fill: SolidFill(colorA: :accentColor)),
				edge: MaterialEdge(style: btnEd:style, thicknessPt: btnEd:thicknessPt, color: :accentColor, cornerRadiusPt: pillRadPt),
				layer: btn:resolvedLayer()
			);
			accMat:render(ctx: ctx, x: :bounds:x, y: :bounds:y, w: :bounds:width, h: :bounds:height, scaleFactor: sf, useCache: false);
		}, {
			local Material is pillMat: Material(
				name: 'badgePill',
				background: btn:resolvedBackground(),
				edge: MaterialEdge(style: btnEd:style, thicknessPt: btnEd:thicknessPt, color: btnEd:color, cornerRadiusPt: pillRadPt),
				layer: btn:resolvedLayer()
			);
			if({ btn:hasAnchor() }, { pillMat:setAnchor(anchor: btn:anchorMaterial()); });
			local EffectConfig is fx: if({ :accent }, { :activeTheme:effects:active }, { EffectConfig() });
			pillMat:render(ctx: ctx, x: :bounds:x, y: :bounds:y, w: :bounds:width, h: :bounds:height, scaleFactor: sf, effect: fx, useCache: false);
		}); });

		local Int is ph: :fontPx();
		local Int is th: DrawContext:measureHeight(pixelHeight: ph);
		local Int is padX: :px(pt: :activeTheme:sizes:controlPaddingPt * uiSf);
		local Int is fg: if({ :accentColor:alpha() > 0 }, {
			Color(r: 255, g: 255, b: 255, a: 255):toArgb()
		}, {
			:activeTheme:foreground:background:fill:baseColorA():toArgb()
		});
		ctx:drawText(
			x: :bounds:x + padX,
			y: :bounds:y + ((:bounds:height - th) / 2),
			text: :text,
			color: fg,
			pixelHeight: ph,
			bold: :accent || :accentColor:alpha() > 0
		);
		if({ :closable }, {
			local Int is cw: :closeZoneW();
			local Int is xW: DrawContext:measureWidth(text: 'x', pixelHeight: ph);
			local Int is xCol: if({ :hoveredClose }, { :activeTheme:effects:hover:applyToColor(c: Color:fromArgb(argb: fg)):toArgb() }, { fg });
			ctx:drawText(
				x: :bounds:x + :bounds:width - (padX / 2) - (cw / 2) - (xW / 2),
				y: :bounds:y + ((:bounds:height - th) / 2),
				text: 'x',
				color: xCol,
				pixelHeight: ph
			);
		});
	}

	## Handles the handle event callback with [ev].
	replace Function of Boolean is onHandleEvent(InputEvent is ev){
		if({ !:closable }, { return false; });
		local ParsedEvent is pe: ParsedEvent:from(ev: ev);
		local Int is cw: :closeZoneW() + :px(pt: :activeTheme:sizes:compactControlPaddingPt * :activeTheme:sizes:uiScaleFactor);
		if({ pe:kind == 1 }, {
			local Boolean is overX: :containsPoint(x: pe:x, y: pe:y) && pe:x >= :bounds:x + :bounds:width - cw;
			if({ overX != :hoveredClose }, { :hoveredClose: overX; });
			return false;
		});
		if({ pe:kind == 2 && pe:isLeftButton() && !pe:pressed && :containsPoint(x: pe:x, y: pe:y) }, {
			if({ pe:x >= :bounds:x + :bounds:width - cw }, {
				:onClose();
				return true;
			});
		});
		return false;
	}
}