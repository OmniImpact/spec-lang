#! Package specmedia:view
#! Declarative [Node] displaying a decoded [MediaImage] scaled to fit its bounds.

## [Node] rendering a decoded [MediaImage] scaled to fit its bounds.
Class of Node is MediaImageScrap{
	replace [String] is namespace: ['specmedia', 'view'];

	merge [[String]] is using: [
		['base', 'fabric', DrawContext],
		['base', 'media', MediaImage],
		['base', 'signal', [EnumEmitter, SignalBag]],
		['base', 'suit', 'layout', [Constraints, Node, Size]],
		['specmedia', 'view', MediaFitBlit]
	];

	MediaImage is image: ();
	local SignalBag is bag: ();

	## Initializes an image viewport bound to [image].
	replace Function is init(MediaImage | EnumEmitter of MediaImage is image: MediaImage()){
		local MediaImageScrap is selfRef: :;
		match image when [
			MediaImage: local Function(MediaImage is img){
				:image: img;
			},
			EnumEmitter: local Function(EnumEmitter of MediaImage is em){
				:image: em:current();
				bag:track(slot: 'image', emitter: em, collector: em:collect(onEmit: {
					selfRef:setImage(next: em:current());
				}));
			}
		];
	}

	Function is setImage(MediaImage is next){
		image: next;
		invalidate();
	}

	replace Function is onDispose(){
		bag:clear();
	}

	replace Function of Size is onMeasure(Constraints is c){
		local Int is w: if({ c:isBoundedW() }, { c:maxW }, { 320 });
		local Int is h: if({ c:isBoundedH() }, { c:maxH }, { 240 });
		return Size(width: c:clampW(w: w), height: c:clampH(h: h));
	}

	replace Function is onPaint(DrawContext is ctx){
		MediaFitBlit:drawFit(ctx: ctx, src: image:canvas, bounds: bounds);
	}
}
