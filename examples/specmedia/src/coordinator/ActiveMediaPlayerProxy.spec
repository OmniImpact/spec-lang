#! Package specmedia:coordinator
#! Proxy [IMediaPlayer] delegating to whichever media stream tab is currently active.

## Reactive proxy forwarding [IMediaPlayer] emitters and intents to the active tab's player.
Class of IMediaPlayer is ActiveMediaPlayerProxy{
	replace [String] is namespace: ['specmedia', 'coordinator'];

	merge [[String]] is using: [
		['base', 'fabric', PixelCanvas],
		['base', 'signal', [FloatEmitter, IntEmitter, SignalBag, TextEmitter]],
		['specmedia', 'coordinator', 'interfaces', [IMediaPlayer, NoOpMediaPlayer]]
	];

	local IMediaPlayer is delegate: NoOpMediaPlayer();
	local SignalBag is bag: ();

	local IntEmitter is frameRevEm: (initial: 0);
	local FloatEmitter is durationEm: (initial: 1.0);
	local FloatEmitter is positionEm: (initial: 0.0);
	local TextEmitter is timeEm: (initial: '00:00 / 00:00');
	local TextEmitter is playEm: (initial: 'Play');
	local TextEmitter is hwAccelEm: (initial: 'HW Accel: No');
	local TextEmitter is fpsEm: (initial: 'FPS: 0');

	## Switches the active delegate to [next] and re-binds all forwarded emitters.
	Function is setDelegate(IMediaPlayer is next){
		bag:clear();
		delegate: next;
		syncAll();
		bag:track(slot: 'frameRev', emitter: delegate:frameRevision(), collector: delegate:frameRevision():collect(onEmit: {
			frameRevEm:emit(value: frameRevEm:current() + 1);
		}));
		bag:track(slot: 'dur', emitter: delegate:durationSecEm(), collector: delegate:durationSecEm():collect(onEmit: {
			durationEm:emit(value: delegate:durationSecEm():current());
		}));
		bag:track(slot: 'pos', emitter: delegate:positionSecEm(), collector: delegate:positionSecEm():collect(onEmit: {
			positionEm:emit(value: delegate:positionSecEm():current());
		}));
		bag:track(slot: 'time', emitter: delegate:timeTextEm(), collector: delegate:timeTextEm():collect(onEmit: {
			timeEm:emit(value: delegate:timeTextEm():current());
		}));
		bag:track(slot: 'play', emitter: delegate:playLabelEm(), collector: delegate:playLabelEm():collect(onEmit: {
			playEm:emit(value: delegate:playLabelEm():current());
		}));
		bag:track(slot: 'hw', emitter: delegate:hwAccelTextEm(), collector: delegate:hwAccelTextEm():collect(onEmit: {
			hwAccelEm:emit(value: delegate:hwAccelTextEm():current());
		}));
		bag:track(slot: 'fps', emitter: delegate:fpsTextEm(), collector: delegate:fpsTextEm():collect(onEmit: {
			fpsEm:emit(value: delegate:fpsTextEm():current());
		}));
	}

	local Function is syncAll(){
		frameRevEm:emit(value: frameRevEm:current() + 1);
		durationEm:emit(value: delegate:durationSecEm():current());
		positionEm:emit(value: delegate:positionSecEm():current());
		timeEm:emit(value: delegate:timeTextEm():current());
		playEm:emit(value: delegate:playLabelEm():current());
		hwAccelEm:emit(value: delegate:hwAccelTextEm():current());
		fpsEm:emit(value: delegate:fpsTextEm():current());
	}

	replace Function is withVideoFrame(Function(PixelCanvas) is fn){ delegate:withVideoFrame(fn: fn); }
	replace Function of Boolean is isPlaying(){ delegate:isPlaying() }
	replace Function of IntEmitter is frameRevision(){ frameRevEm }
	replace Function of FloatEmitter is durationSecEm(){ durationEm }
	replace Function of FloatEmitter is positionSecEm(){ positionEm }
	replace Function of TextEmitter is timeTextEm(){ timeEm }
	replace Function of TextEmitter is playLabelEm(){ playEm }
	replace Function of TextEmitter is hwAccelTextEm(){ hwAccelEm }
	replace Function of TextEmitter is fpsTextEm(){ fpsEm }
	replace Function is togglePlay(){ delegate:togglePlay(); }
	replace Function is seekSeconds(Float is sec){ delegate:seekSeconds(sec: sec); }
	replace Function is tick(){ delegate:tick(); }
	replace Function of Boolean is stepFrame(){ delegate:stepFrame() }
	replace Function is close(){
		bag:clear();
		delegate: NoOpMediaPlayer();
		syncAll();
	}
}
