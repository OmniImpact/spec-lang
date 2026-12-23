#! Package specmedia:coordinator
#! Thin CIMV controller wrapping [base:media:MediaEffectCoordinator] for one [MediaStream].
#! All decoding, caching, 60fps video interpolation, spatial/audio effects, and ALSA output
#! run off the UI thread inside [MediaEffectCoordinator].

## Implementation of [IMediaPlayer] backed by [MediaEffectCoordinator].
Class of IMediaPlayer is MediaPlayerController{
	replace [String] is namespace: ['specmedia', 'coordinator'];

	merge [[String]] is using: [
		['base', 'audio', [AudioEffect, PitchShiftEffect, PlaybackSpeedEffect]],
		['base', 'fabric', [BrightnessEffect, ContrastEffect, GaussianBlurEffect, ImageEffect, PixelCanvas]],
		['base', 'math', as Math()],
		['base', 'media', [MediaEffectCoordinator, MediaStream, VideoEffect, VideoInterpolationEffect]],
		['base', 'signal', [FloatEmitter, IntEmitter, TextEmitter]],
		['specmedia', 'coordinator', 'interfaces', IMediaPlayer]
	];

	local MediaStream is stream: ();
	local PlaybackSpeedEffect is speedEffect: ();
	local PitchShiftEffect is pitchEffect: ();
	local VideoInterpolationEffect is interpEffect: ();
	local BrightnessEffect is brightEffect: ();
	local ContrastEffect is contrastEffect: ();
	local GaussianBlurEffect is blurEffect: ();
	local MediaEffectCoordinator is pipeline: ();

	local IntEmitter is frameRevisionEmVal: (initial: 0);
	local Int is lastSeenRev: 0;
	local Int is lastUiPosMs: -1000;
	local String is lastTimeText: '';
	local Int is lastSeenFps: -1;

	local FloatEmitter is positionSecEmVal: (initial: 0.0);
	local FloatEmitter is durationSecEmVal: (initial: 1.0);
	local TextEmitter is timeTextEmVal: (initial: '00:00 / 00:00');
	local TextEmitter is playLabelEmVal: (initial: 'Play');
	local TextEmitter is hwAccelTextEmVal: (initial: 'HW Accel: No');
	local TextEmitter is fpsTextEmVal: (initial: 'FPS: 0');
	local FloatEmitter is pitchPctEmVal: (initial: 50.0);
	local TextEmitter is pitchTextEmVal: (initial: 'Pitch: 50%');
	local FloatEmitter is speedPctEmVal: (initial: 100.0);
	local TextEmitter is speedTextEmVal: (initial: 'Speed: 100%');
	local FloatEmitter is brightPctEmVal: (initial: 50.0);
	local TextEmitter is brightTextEmVal: (initial: 'Brightness: 50%');
	local FloatEmitter is contrastPctEmVal: (initial: 50.0);
	local TextEmitter is contrastTextEmVal: (initial: 'Contrast: 50%');
	local FloatEmitter is blurPctEmVal: (initial: 0.0);
	local TextEmitter is blurTextEmVal: (initial: 'Blur: 0%');

	## Initializes a controller for an opened [stream] with the 3-thread [MediaEffectCoordinator].
	replace Function is init(MediaStream is stream: ()){
		:stream: stream;
		pipeline: MediaEffectCoordinator(stream: stream, speedEffect: speedEffect);
		pipeline:addAudioEffect(effect: speedEffect as AudioEffect);
		pipeline:addAudioEffect(effect: pitchEffect as AudioEffect);
		interpEffect:setTargetFps(fps: 60);
		interpEffect:setEnabled(enabled: true);
		pipeline:addVideoEffect(effect: interpEffect as VideoEffect);
		pipeline:addImageEffect(effect: brightEffect as ImageEffect);
		pipeline:addImageEffect(effect: contrastEffect as ImageEffect);
		pipeline:addImageEffect(effect: blurEffect as ImageEffect);
		pipeline:start();

		lastSeenRev: pipeline:frameRevision();
		frameRevisionEmVal:emit(value: lastSeenRev);

		local Float is durSec: (stream:durationMs as Float) / 1000.0;
		if { durSec < 0.1 } then { durSec: 1.0; }
		durationSecEmVal:emit(value: durSec);
		hwAccelTextEmVal:emit(value: if({ stream:hwAccel }, { 'HW Accel: Yes' }, { 'HW Accel: No' }));
		fpsTextEmVal:emit(value: 'FPS: 0');
		updateTimeUi(posMs: 0, force: true);
	}

	replace Function is withVideoFrame(Function(PixelCanvas) is fn){
		pipeline:withPresentFrame(fn: fn);
	}

	replace Function of Boolean is isPlaying(){
		return pipeline:isPlaying();
	}

	replace Function of IntEmitter is frameRevision(){ return frameRevisionEmVal; }
	replace Function of FloatEmitter is durationSecEm(){ return durationSecEmVal; }
	replace Function of FloatEmitter is positionSecEm(){ return positionSecEmVal; }
	replace Function of TextEmitter is timeTextEm(){ return timeTextEmVal; }
	replace Function of TextEmitter is playLabelEm(){ return playLabelEmVal; }
	replace Function of TextEmitter is hwAccelTextEm(){ return hwAccelTextEmVal; }
	replace Function of TextEmitter is fpsTextEm(){ return fpsTextEmVal; }
	replace Function of FloatEmitter is pitchPctEm(){ return pitchPctEmVal; }
	replace Function of TextEmitter is pitchTextEm(){ return pitchTextEmVal; }
	replace Function of FloatEmitter is speedPctEm(){ return speedPctEmVal; }
	replace Function of TextEmitter is speedTextEm(){ return speedTextEmVal; }
	replace Function of FloatEmitter is brightnessPctEm(){ return brightPctEmVal; }
	replace Function of TextEmitter is brightnessTextEm(){ return brightTextEmVal; }
	replace Function of FloatEmitter is contrastPctEm(){ return contrastPctEmVal; }
	replace Function of TextEmitter is contrastTextEm(){ return contrastTextEmVal; }
	replace Function of FloatEmitter is blurPctEm(){ return blurPctEmVal; }
	replace Function of TextEmitter is blurTextEm(){ return blurTextEmVal; }

	local Function of String is pad2(Int is n){
		return if({ n < 10 }, { "0{{n}}" }, { "{{n}}" });
	}

	local Function of String is fmtTime(Int is ms){
		local Int is totSec: if({ ms > 0 }, { ms / 1000 }, { 0 });
		return "{{pad2(n: totSec / 60)}}:{{pad2(n: totSec % 60)}}";
	}

	local Function is updateTimeUi(Int is posMs, Boolean is force: false){
		local Int is diff: posMs - lastUiPosMs;
		if { diff < 0 } then { diff: -diff; }
		if { force || diff >= 100 } then {
			lastUiPosMs: posMs;
			positionSecEmVal:emit(value: (posMs as Float) / 1000.0);
		}
		local String is txt: "{{fmtTime(ms: posMs)}} / {{fmtTime(ms: stream:durationMs)}}";
		if { force || txt != lastTimeText } then {
			lastTimeText: txt;
			timeTextEmVal:emit(value: txt);
		}
	}

	replace Function is togglePlay(){
		local Boolean is nextPlay: !pipeline:isPlaying();
		pipeline:setPlaying(play: nextPlay);
		playLabelEmVal:emit(value: if({ nextPlay }, { 'Pause' }, { 'Play' }));
		if { !nextPlay } then {
			lastSeenFps: 0;
			fpsTextEmVal:emit(value: 'FPS: 0');
		}
		frameRevisionEmVal:emit(value: frameRevisionEmVal:current() + 1);
	}

	replace Function is seekSeconds(Float is sec){
		local Int is targetMs: Math:toInt(value: sec * 1000.0);
		pipeline:seekMs(targetMs: targetMs);
		updateTimeUi(posMs: targetMs, force: true);
		frameRevisionEmVal:emit(value: frameRevisionEmVal:current() + 1);
	}

	replace Function is setPitchPercent(Float is pct){
		pitchEffect:setPitchPercent(pct: pct);
		local Int is rounded: Math:toInt(value: pitchEffect:pitchPercent() + 0.5);
		pitchPctEmVal:emit(value: pitchEffect:pitchPercent());
		pitchTextEmVal:emit(value: "Pitch: {{rounded}}%");
	}

	replace Function is setSpeedPercent(Float is pct){
		pipeline:setSpeedPercent(pct: pct);
		local Float is sp: speedEffect:speedPercent();
		local Int is rounded: if({ sp < 0.0 }, { Math:toInt(value: sp - 0.5) }, { Math:toInt(value: sp + 0.5) });
		speedPctEmVal:emit(value: sp);
		speedTextEmVal:emit(value: "Speed: {{rounded}}%");
	}

	replace Function is setBrightnessPercent(Float is pct){
		brightEffect:setBrightnessPercent(pct: pct);
		local Float is bp: brightEffect:brightnessPercent();
		local Int is rounded: Math:toInt(value: bp + 0.5);
		brightPctEmVal:emit(value: bp);
		brightTextEmVal:emit(value: "Brightness: {{rounded}}%");
		pipeline:notifyImageEffectsChanged();
		frameRevisionEmVal:emit(value: frameRevisionEmVal:current() + 1);
	}

	replace Function is setContrastPercent(Float is pct){
		contrastEffect:setContrastPercent(pct: pct);
		local Float is cp: contrastEffect:contrastPercent();
		local Int is rounded: Math:toInt(value: cp + 0.5);
		contrastPctEmVal:emit(value: cp);
		contrastTextEmVal:emit(value: "Contrast: {{rounded}}%");
		pipeline:notifyImageEffectsChanged();
		frameRevisionEmVal:emit(value: frameRevisionEmVal:current() + 1);
	}

	replace Function is setBlurPercent(Float is pct){
		blurEffect:setBlurPercent(pct: pct);
		local Float is bl: blurEffect:blurPercent();
		local Int is rounded: Math:toInt(value: bl + 0.5);
		blurPctEmVal:emit(value: bl);
		blurTextEmVal:emit(value: "Blur: {{rounded}}%");
		pipeline:notifyImageEffectsChanged();
		frameRevisionEmVal:emit(value: frameRevisionEmVal:current() + 1);
	}

	replace Function is tick(){
		local Int is rev: pipeline:frameRevision();
		if { rev != lastSeenRev } then {
			lastSeenRev: rev;
			frameRevisionEmVal:emit(value: rev);
		}
		local Int is fps: pipeline:currentFps();
		if { fps != lastSeenFps } then {
			lastSeenFps: fps;
			fpsTextEmVal:emit(value: "FPS: {{fps}}");
		}
		updateTimeUi(posMs: pipeline:currentPosMs());
		if { !pipeline:isPlaying() && playLabelEmVal:current() == 'Pause' } then {
			playLabelEmVal:emit(value: 'Play');
			lastSeenFps: 0;
			fpsTextEmVal:emit(value: 'FPS: 0');
		}
	}

	replace Function of Boolean is stepFrame(){
		tick();
		return pipeline:isPlaying() || pipeline:frameRevision() != lastSeenRev;
	}

	replace Function is close(){
		pipeline:close();
		frameRevisionEmVal:emit(value: frameRevisionEmVal:current() + 1);
	}
}
