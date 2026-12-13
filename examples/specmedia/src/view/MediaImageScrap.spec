#! Package specmedia:view
#! Declarative [Node] displaying a decoded [MediaImage] scaled to fit its bounds.

## [Node] rendering a decoded [MediaImage] scaled to fit its bounds.
Class of Node is MediaImageScrap{
	replace [String] is namespace: ['specmedia', 'view'];

	merge [[String]] is using: [
		['base', 'fabric', DrawContext],
		['base', 'media', MediaImage],
		['base', 'suit', 'layout', [Constraints, Node, Size]],
		['specmedia', 'view', MediaFitBlit]
	];

	MediaImage is image: ();

	## Initializes an image viewport bound to [image].
	replace Function is init(MediaImage is image){
		:image: image;
	}

	replace Function of Size is onMeasure(Constraints is c){
		local Int is w: if({ c:isBoundedW() }, { c:maxW }, { 320 });
		local Int is h: if({ c:isBoundedH() }, { c:maxH }, { 240 });
		return Size(width: c:clampW(w: w), height: c:clampH(h: h));
	}

	replace Function is onPaint(DrawContext is ctx){
		if { image:valid } then {
			MediaFitBlit:drawFit(ctx: ctx, src: image:canvas, bounds: bounds);
		}
	}
}
