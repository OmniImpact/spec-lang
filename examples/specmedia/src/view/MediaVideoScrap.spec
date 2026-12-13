#! Package specmedia:view
#! Declarative [Node] displaying video frames from [MediaPlayerController] scaled to fit its bounds.

Class of Node is MediaVideoScrap{
	replace [String] is namespace: ['specmedia', 'view'];

	merge [[String]] is using: [
		['base', 'fabric', DrawContext],
		['base', 'suit', 'layout', [Constraints, Node, Size]],
		['specmedia', 'coordinator', MediaPlayerController],
		['specmedia', 'view', MediaFitBlit]
	];

	MediaPlayerController is player: ();

	replace Function is init(MediaPlayerController is player){
		:player: player;
		:player:onInvalidate: local Function(){
			invalidate();
		};
	}

	replace Function of Size is onMeasure(Constraints is c){
		local Int is w: if({ c:isBoundedW() }, { c:maxW }, { 320 });
		local Int is h: if({ c:isBoundedH() }, { c:maxH }, { 240 });
		return Size(width: c:clampW(w: w), height: c:clampH(h: h));
	}

	replace Function is onPaint(DrawContext is ctx){
		player:tick();
		if { player:hasVideoFrame } then {
			MediaFitBlit:drawFit(ctx: ctx, src: player:videoFrame, bounds: bounds);
		}
		if { player:playing } then {
			invalidate();
		}
	}
}
