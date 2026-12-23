#! Package specmedia:view
#! Invisible animation ticker [Node] driving [IMediaPlayer:stepFrame] on audio-only tabs.

Class of Node is MediaTickerScrap{
	replace [String] is namespace: ['specmedia', 'view'];

	merge [[String]] is using: [
		['base', 'fabric', DrawContext],
		['base', 'signal', SignalBag],
		['base', 'suit', 'layout', [Constraints, Node, Size]],
		['specmedia', 'coordinator', 'interfaces', [IMediaPlayer, NoOpMediaPlayer]]
	];

	IMediaPlayer is player: NoOpMediaPlayer();
	local SignalBag is bag: ();

	## Initializes a playback ticker bound to [player].
	replace Function is init(IMediaPlayer is player){
		:player: player;
		local MediaTickerScrap is selfRef: :;
		bag:track(slot: 'frameRev', emitter: player:frameRevision(), collector: player:frameRevision():collect(onEmit: {
			selfRef:invalidate();
		}));
	}

	replace Function is onDispose(){
		bag:clear();
	}

	replace Function of Size is onMeasure(Constraints is c){
		return Size(width: 0, height: 0);
	}

	replace Function of Boolean is stepAnimations(Int is _nowMs){
		player:stepFrame();
	}

	replace Function is onPaint(DrawContext is ctx){
	}
}
