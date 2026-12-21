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
	local FloatEmitter is pitchEm: (initial: 50.0);
	local TextEmitter is pitchTextEmVal: (initial: 'Pitch: 50%');
	local FloatEmitter is speedEm: (initial: 100.0);
	local TextEmitter is speedTextEmVal: (initial: 'Speed: 100%');
	local FloatEmitter is brightEm: (initial: 50.0);
	local TextEmitter is brightTextEmVal: (initial: 'Brightness: 50%');
	local FloatEmitter is contrastEm: (initial: 50.0);
	local TextEmitter is contrastTextEmVal: (initial: 'Contrast: 50%');
	local FloatEmitter is blurEm: (initial: 0.0);
	local TextEmitter is blurTextEmVal: (initial: 'Blur: 0%');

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
		bag:track(slot: 'pitch', emitter: delegate:pitchPctEm(), collector: delegate:pitchPctEm():collect(onEmit: {
			pitchEm:emit(value: delegate:pitchPctEm():current());
		}));
		bag:track(slot: 'pitchTxt', emitter: delegate:pitchTextEm(), collector: delegate:pitchTextEm():collect(onEmit: {
			pitchTextEmVal:emit(value: delegate:pitchTextEm():current());
		}));
		bag:track(slot: 'speed', emitter: delegate:speedPctEm(), collector: delegate:speedPctEm():collect(onEmit: {
			speedEm:emit(value: delegate:speedPctEm():current());
		}));
		bag:track(slot: 'speedTxt', emitter: delegate:speedTextEm(), collector: delegate:speedTextEm():collect(onEmit: {
			speedTextEmVal:emit(value: delegate:speedTextEm():current());
		}));
		bag:track(slot: 'bright', emitter: delegate:brightnessPctEm(), collector: delegate:brightnessPctEm():collect(onEmit: {
			brightEm:emit(value: delegate:brightnessPctEm():current());
		}));
		bag:track(slot: 'brightTxt', emitter: delegate:brightnessTextEm(), collector: delegate:brightnessTextEm():collect(onEmit: {
			brightTextEmVal:emit(value: delegate:brightnessTextEm():current());
		}));
		bag:track(slot: 'contrast', emitter: delegate:contrastPctEm(), collector: delegate:contrastPctEm():collect(onEmit: {
			contrastEm:emit(value: delegate:contrastPctEm():current());
		}));
		bag:track(slot: 'contrastTxt', emitter: delegate:contrastTextEm(), collector: delegate:contrastTextEm():collect(onEmit: {
			contrastTextEmVal:emit(value: delegate:contrastTextEm():current());
		}));
		bag:track(slot: 'blur', emitter: delegate:blurPctEm(), collector: delegate:blurPctEm():collect(onEmit: {
			blurEm:emit(value: delegate:blurPctEm():current());
		}));
		bag:track(slot: 'blurTxt', emitter: delegate:blurTextEm(), collector: delegate:blurTextEm():collect(onEmit: {
			blurTextEmVal:emit(value: delegate:blurTextEm():current());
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
		pitchEm:emit(value: delegate:pitchPctEm():current());
		pitchTextEmVal:emit(value: delegate:pitchTextEm():current());
		speedEm:emit(value: delegate:speedPctEm():current());
		speedTextEmVal:emit(value: delegate:speedTextEm():current());
		brightEm:emit(value: delegate:brightnessPctEm():current());
		brightTextEmVal:emit(value: delegate:brightnessTextEm():current());
		contrastEm:emit(value: delegate:contrastPctEm():current());
		contrastTextEmVal:emit(value: delegate:contrastTextEm():current());
		blurEm:emit(value: delegate:blurPctEm():current());
		blurTextEmVal:emit(value: delegate:blurTextEm():current());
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
	replace Function of FloatEmitter is pitchPctEm(){ pitchEm }
	replace Function of TextEmitter is pitchTextEm(){ pitchTextEmVal }
	replace Function of FloatEmitter is speedPctEm(){ speedEm }
	replace Function of TextEmitter is speedTextEm(){ speedTextEmVal }
	replace Function of FloatEmitter is brightnessPctEm(){ brightEm }
	replace Function of TextEmitter is brightnessTextEm(){ brightTextEmVal }
	replace Function of FloatEmitter is contrastPctEm(){ contrastEm }
	replace Function of TextEmitter is contrastTextEm(){ contrastTextEmVal }
	replace Function of FloatEmitter is blurPctEm(){ blurEm }
	replace Function of TextEmitter is blurTextEm(){ blurTextEmVal }
	replace Function is togglePlay(){ delegate:togglePlay(); }
	replace Function is seekSeconds(Float is sec){ delegate:seekSeconds(sec: sec); }
	replace Function is setPitchPercent(Float is pct){ delegate:setPitchPercent(pct: pct); }
	replace Function is setSpeedPercent(Float is pct){ delegate:setSpeedPercent(pct: pct); }
	replace Function is setBrightnessPercent(Float is pct){ delegate:setBrightnessPercent(pct: pct); }
	replace Function is setContrastPercent(Float is pct){ delegate:setContrastPercent(pct: pct); }
	replace Function is setBlurPercent(Float is pct){ delegate:setBlurPercent(pct: pct); }
	replace Function is tick(){ delegate:tick(); }
	replace Function of Boolean is stepFrame(){ delegate:stepFrame() }
	replace Function is close(){
		bag:clear();
		delegate: NoOpMediaPlayer();
		syncAll();
	}
}
