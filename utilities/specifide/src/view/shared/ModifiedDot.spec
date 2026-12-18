#! Package specifide:view:shared
#! Compact anti-aliased tinted circular indicator dot for modified form fields.

## Pure [Node] drawing a small solid circle in the active theme's [tint] color when [visible].
Class of Node is ModifiedDot{
	replace [String] is namespace: ['specifide', 'view', 'shared'];

	merge [[String]] is using: [
		['base', 'fabric', [Color, DrawContext]],
		['base', 'fabric', 'svg', SvgRenderer],
		['base', 'signal', BoolEmitter],
		['base', 'stitch', StitchBind],
		['base', 'suit', EffectConfig],
		['base', 'suit', 'layout', [Constraints, Node, Size]]
	];

	held String is DOT_SVG: "<svg viewBox=\"0 0 16 16\"><circle cx=\"8\" cy=\"8\" r=\"7\" fill=\"#ffffff\"/></svg>";

	Float is sizePt: 6.0;
	String is tint: 'alert';

	## Initializes a [ModifiedDot] bound to [dirty], drawn with [sizePt] diameter and theme [tint].
	replace Function is init(BoolEmitter is dirty, Float is sizePt: 6.0, String is tint: 'alert'){
		:sizePt: sizePt;
		:tint: tint;
		pointerTransparent: true;
		tooltip: 'Modified';
		visible: StitchBind:bool(prop: dirty, onUpdate: local Function(Boolean is v){
			visible: v;
			markLayoutDirty();
			invalidate();
		});
	}

	replace Function of Size is onMeasure(Constraints is c){
		local Int is dPx: px(pt: sizePt * activeTheme:sizes:uiScaleFactor);
		if { dPx < 4 } then { dPx: 4; }
		return Size(width: c:clampW(w: dPx), height: c:clampH(h: dPx));
	}

	replace Function is onPaint(DrawContext is ctx){
		local Color is base: activeTheme:tints:byName(name: tint):baseColorA();
		local Color is col: EffectConfig(brightness: 0.25, saturationShift: 0.6):applyToColor(c: base);
		local Int is sz: if({ bounds:width < bounds:height }, { bounds:width }, { bounds:height });
		if { sz < 4 } then { sz: 4; }
		SvgRenderer:shared:draw(
			ctx: ctx,
			svgSrc: ModifiedDot:DOT_SVG,
			x: bounds:x + ((bounds:width - sz) / 2),
			y: bounds:y + ((bounds:height - sz) / 2),
			widthPx: sz,
			heightPx: sz,
			tintColor: col:toArgb(),
			useTint: true
		);
	}
}
