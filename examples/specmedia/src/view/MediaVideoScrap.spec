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
	local Int is lastFrameRev: 0;

	## Initializes a video viewport bound to [player].
	replace Function is init(IMediaPlayer is player){
		:player: player;
		lastFrameRev: player:frameRevision():current();
	}

	replace Function of Size is onMeasure(Constraints is c){
		local Int is w: if({ c:isBoundedW() }, { c:maxW }, { 320 });
		local Int is h: if({ c:isBoundedH() }, { c:maxH }, { 240 });
		return Size(width: c:clampW(w: w), height: c:clampH(h: h));
	}

	replace Function of Boolean is stepAnimations(Int is _nowMs){
		local Int is rev: player:frameRevision():current();
		local Boolean is changed: rev != lastFrameRev;
		if { changed } then {
			lastFrameRev: rev;
			invalidate();
		}
		if { !player:isPlaying() } then { return changed; }
		player:tick();
		local Int is afterRev: player:frameRevision():current();
		if { afterRev != lastFrameRev } then {
			lastFrameRev: afterRev;
			invalidate();
			changed: true;
		}
		return player:isPlaying() || changed;
	}

	replace Function is onPaint(DrawContext is ctx){
		player:withVideoFrame(fn: local Function(PixelCanvas is frame){
			MediaFitBlit:drawFit(ctx: ctx, src: frame, bounds: bounds);
		});
	}
}
