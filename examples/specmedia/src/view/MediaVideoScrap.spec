#! Package specmedia:view
#! Declarative [Node] displaying video frames from [IMediaPlayer] scaled to fit its bounds.

## [Node] rendering decoded video frames from an [IMediaPlayer].
Class of Node is MediaVideoScrap{
	replace [String] is namespace: ['specmedia', 'view'];

	merge [[String]] is using: [
		['base', 'fabric', [DrawContext, PixelCanvas]],
		['base', 'suit', 'layout', [Constraints, Node, Size]],
		['specmedia', 'coordinator', 'interfaces', [IMediaPlayer, NoOpMediaPlayer]],
		['specmedia', 'view', MediaFitBlit]
	];

	IMediaPlayer is player: NoOpMediaPlayer();
	local PixelCanvas is cachedFrame: PixelCanvas:EMPTY;

	## Initializes a video viewport bound to [player].
	replace Function is init(IMediaPlayer is player){
		:player: player;
		:player:setOnInvalidate(fn: local Function(){
			invalidate();
		});
	}

	replace Function of Size is onMeasure(Constraints is c){
		local Int is w: if({ c:isBoundedW() }, { c:maxW }, { 320 });
		local Int is h: if({ c:isBoundedH() }, { c:maxH }, { 240 });
		return Size(width: c:clampW(w: w), height: c:clampH(h: h));
	}

	replace Function of Boolean is stepAnimations(Int is _nowMs){
		if { !player:isPlaying() } then { return false; }
		player:tick();
		return player:isPlaying();
	}

	replace Function is onDispose(){
		if { cachedFrame:width > 0 && cachedFrame:height > 0 } then {
			cachedFrame:dispose();
			cachedFrame: PixelCanvas:EMPTY;
		}
	}

	replace Function is onPaint(DrawContext is ctx){
		cachedFrame: player:copyVideoFrame(dst: cachedFrame);
		if { cachedFrame:width > 0 && cachedFrame:height > 0 } then {
			MediaFitBlit:drawFit(ctx: ctx, src: cachedFrame, bounds: bounds);
		}
	}
}
