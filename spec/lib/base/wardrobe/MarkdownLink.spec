#! Package base:wardrobe
#! Clickable underlined inline link or monospace argument-reference widget used by [MarkdownView].

Class of Node is MarkdownLink{
	replace [String] is namespace: ['base', 'wardrobe'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'fabric', [Color, DrawContext]],
		['base', 'suit', InputEvent],
		['base', 'suit', 'layout', [Node, Size, Constraints]],
		['base', 'scrap', ParsedEvent]
	];

	String is text: '';
	String is target: '';
	Float is sizeMultiplier: 1.0;
	Boolean is bold: false;
	Boolean is mono: false;
	Function is onClick: local Function(){};
	Function is onHover: local Function(Boolean is _inside){};

	local Boolean is hovered: false;
	local Boolean is pressed: false;

	## Initializes a new [MarkdownLink] instance with [text], [target], [sizeMultiplier], [bold], ....
	replace Function is init(
		String is text: '',
		String is target: '',
		Float is sizeMultiplier: 1.0,
		Boolean is bold: false,
		Boolean is mono: false,
		String is tooltip: '',
		Function is onClick: local Function(){},
		Function is onHover: local Function(Boolean is _inside){}
	){
		:text: text;
		:target: target;
		:sizeMultiplier: sizeMultiplier;
		:bold: bold;
		:mono: mono;
		:tooltip: tooltip;
		:onClick: onClick;
		:onHover: onHover;
	}

	local Function of Int is pixelHeight(){
		local Int is ph: :px(pt: :activeTheme:sizes:baseTextPt * :activeTheme:sizes:uiScaleFactor * :sizeMultiplier);
		return if({ ph < 8 }, { 8 }, { ph });
	}

	## Measures the desired size of this node within [c].
	replace Function of Size is onMeasure(Constraints is c){
		local Int is ph: :pixelHeight();
		local Int is lineH: DrawContext:measureHeight(pixelHeight: ph);
		local Int is w: DrawContext:measureWidth(text: :text, pixelHeight: ph, bold: :bold, italic: false, mono: :mono);
		local Int is padX: if({ :mono }, { 6 }, { 0 });
		return Size(width: c:clampW(w: w + padX), height: c:clampH(h: lineH + 2));
	}

	## Paints this node onto [ctx].
	replace Function is onPaint(DrawContext is ctx){
		if({ :text == '' }, { return; });
		local Int is ph: :pixelHeight();
		local Color is bg: :activeTheme:panel:background:fill:baseColorA();
		local Color is baseTint: :activeTheme:tints:passive:baseColorA();
		local Color is linkCol: if({ bg:luminance() > 0.5 }, {
			baseTint:darken(amount: if({ :hovered }, { 0.25 }, { 0.40 }))
		}, {
			baseTint:lighten(amount: if({ :hovered }, { 0.30 }, { 0.15 }))
		});
		local Int is argb: linkCol:toArgb();

		if({ :mono }, {
			local Color is pillBg: if({ :hovered }, {
				baseTint:withAlphaByte(a: 60)
			}, {
				:activeTheme:foreground:background:fill:baseColorA():withAlphaByte(a: 22)
			});
			ctx:fillRoundRect(x: :bounds:x, y: :bounds:y, w: :bounds:width, h: :bounds:height, radius: 4, color: pillBg:toArgb());
			ctx:drawText(
				x: :bounds:x + 3,
				y: :bounds:y,
				text: :text,
				color: argb,
				pixelHeight: ph,
				bold: :bold,
				italic: false,
				mono: true
			);
			return;
		});

		ctx:drawText(
			x: :bounds:x,
			y: :bounds:y,
			text: :text,
			color: argb,
			pixelHeight: ph,
			bold: :bold,
			italic: false,
			mono: false
		);

		local Int is lineH: DrawContext:measureHeight(pixelHeight: ph);
		local Int is tw: DrawContext:measureWidth(text: :text, pixelHeight: ph, bold: :bold, italic: false, mono: false);
		local Int is uy: :bounds:y + lineH - 1;
		ctx:drawLine(x0: :bounds:x, y0: uy, x1: :bounds:x + tw, y1: uy, color: argb, thickness: 1.0);
	}

	## Handles the handle event callback with [ev].
	replace Function of Boolean is onHandleEvent(InputEvent is ev){
		local ParsedEvent is pe: ParsedEvent:from(ev: ev);
		if({ pe:kind == 1 }, {
			local Boolean is inside: :containsPoint(x: pe:x, y: pe:y);
			if({ inside != :hovered }, {
				:hovered: inside;
				:onHover(inside);
			});
			if({ !inside && :pressed }, {
				:pressed: false;
			});
			return false;
		});
		if({ pe:kind == 2 && pe:isLeftButton() }, {
			local Boolean is inside: :containsPoint(x: pe:x, y: pe:y);
			if({ pe:pressed && inside }, {
				:pressed: true;
				return true;
			});
			if({ !pe:pressed && :pressed }, {
				:pressed: false;
				if({ inside }, { :onClick(); });
				return true;
			});
		});
		return false;
	}
}
