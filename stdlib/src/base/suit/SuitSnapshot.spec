#! Package base:suit
#! Headless offscreen renderer capturing any Suit/Stitch [Node] tree to a [SuitCanvas] or PNG file.

## Renders a widget tree headlessly with a chosen [Theme], viewport size, and DPI scale.
Class is SuitSnapshot{
	replace [String] is namespace: ['base', 'suit'];

	merge [[String]] is using: [
		['base', 'fabric', [DrawContext, PngCodec]],
		['base', 'suit', [SuitCanvas, Theme]],
		['base', 'suit', 'layout', [Constraints, Node, Rect, Scale]],
		['base', 'sys', as Time()]
	];

	## Measures, arranges, and paints [root] onto a fresh [SuitCanvas] without opening a window.
	held Function of SuitCanvas is render(
		Node is root,
		Theme is theme,
		Int is width: 800,
		Int is height: 540,
		Float is scale: 1.0,
		Int is warmupTicks: 0
	){
		local Int is w: if({ width > 0 }, { width }, { 1 });
		local Int is h: if({ height > 0 }, { height }, { 1 });
		local Float is sf: if({ scale > 0.0 }, { scale }, { 1.0 });
		local SuitCanvas is canvas: (width: w, height: h);
		local DrawContext is ctx: (canvas: canvas);
		root:applyTheme(theme: theme);
		root:setScale(scale: Scale(factor: sf));
		theme:background:render(ctx: ctx, x: 0, y: 0, w: w, h: h, scaleFactor: sf);
		root:measure(c: Constraints(minW: w, maxW: w, minH: h, maxH: h));
		root:arrange(bounds: Rect(x: 0, y: 0, width: w, height: h));
		if { warmupTicks > 0 } then {
			local Int is baseMs: Time:monotonicMs();
			times warmupTicks { (Int is i)
				root:stepAnimations(nowMs: baseMs + (i + 1) * 16);
			}
		}
		root:paint(ctx: ctx);
		root:paintOverlay(ctx: ctx);
		return canvas;
	}

	## Renders [root] headlessly and saves the result as an 8-bit RGBA PNG at [path].
	held Function of Boolean is savePng(
		Node is root,
		Theme is theme,
		String is path,
		Int is width: 800,
		Int is height: 540,
		Float is scale: 1.0,
		Int is warmupTicks: 0
	){
		local SuitCanvas is canvas: SuitSnapshot:render(
			root: root, theme: theme, width: width, height: height, scale: scale, warmupTicks: warmupTicks
		);
		local Boolean is ok: PngCodec:writeCanvas(canvas: canvas, path: path, premultiplied: true);
		canvas:dispose();
		return ok;
	}
}
