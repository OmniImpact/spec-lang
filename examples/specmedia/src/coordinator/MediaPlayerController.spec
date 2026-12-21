#! Package specmedia:coordinator
#! Controls audio/video playback, seeking, and frame updates for a single [MediaStream].

## Implementation of [IMediaPlayer] for one [MediaStream].
Class of IMediaPlayer is MediaPlayerController{
	replace [String] is namespace: ['specmedia', 'coordinator'];

	merge [[String]] is using: [
		['base', 'core', Result],
		['base', 'struct', List],
		['base', 'signal', [FloatEmitter, IntEmitter, TextEmitter]],
		['base', 'sys', [as Defer(), as Process(), SpinLock]],
		['base', 'audio', [Audio, AudioEffect, AudioEffectStack, PitchShiftEffect, PlaybackSpeedEffect]],
		['base', 'audio', as Audio()],
		['base', 'fabric', [BrightnessEffect, ContrastEffect, ImageEffect, ImageEffectStack, PixelCanvas]],
		['base', 'media', [MediaAudioTransport, MediaStream]],
		['specmedia', 'coordinator', 'interfaces', IMediaPlayer]
	];

	local MediaStream is stream: ();
	local PixelCanvas is videoFrameBuf: PixelCanvas:EMPTY;
	local PixelCanvas is filteredFrameBuf: PixelCanvas:EMPTY;
	local Boolean is videoFrameReady: false;
	local Boolean is playing: false;
	local Boolean is atEof: false;
	local SpinLock is stateLock: ();

	local IntEmitter is frameRevisionEmVal: (initial: 0);
	local Int is frameRevCounter: 0;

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

	local Boolean is closing: false;
	local Int is currentPosMs: 0;
	local Int is lastTickMs: 0;
	local Int is fpsWindowStartMs: 0;
	local Int is fpsFrameCount: 0;
	local Int is audioQueuedMs: 0;
	local Boolean is hasAudioDev: false;
	local Audio is audioDev: ();
	local List of Byte is pcmBuf: (byteMode: true);
	local List of Byte is fxOutBuf: (byteMode: true);
	local MediaAudioTransport is audioTransport: ();
	local AudioEffectStack is effectStack: ();
	local PlaybackSpeedEffect is speedEffect: ();
	local PitchShiftEffect is pitchEffect: ();
	local ImageEffectStack is imageEffectStack: ();
	local BrightnessEffect is brightEffect: ();
	local ContrastEffect is contrastEffect: ();

	## Initializes a controller for an opened [stream].
	replace Function is init(MediaStream is stream: ()){
		:stream: stream;
		effectStack:add(effect: speedEffect as AudioEffect);
		effectStack:add(effect: pitchEffect as AudioEffect);
		imageEffectStack:add(effect: brightEffect as ImageEffect);
		imageEffectStack:add(effect: contrastEffect as ImageEffect);
		audioTransport:syncPosition(posMs: 0);
		if { stream:isOpen() && stream:hasVideo && stream:width > 0 && stream:height > 0 } then {
			videoFrameBuf: PixelCanvas(width: stream:width, height: stream:height);
			videoFrameBuf:clear(color: 0);
			filteredFrameBuf: PixelCanvas(width: stream:width, height: stream:height);
			filteredFrameBuf:clear(color: 0);
			videoFrameReady: true;
			stream:readVideoFrame(dstCanvas: videoFrameBuf);
			bumpFrameRevision();
		}
		local Float is durSec: (stream:durationMs as Float) / 1000.0;
		if { durSec < 0.1 } then { durSec: 1.0; }
		durationSecEmVal:emit(value: durSec);
		hwAccelTextEmVal:emit(value: if({ stream:hwAccel }, { 'HW Accel: Yes' }, { 'HW Accel: No' }));
		fpsTextEmVal:emit(value: 'FPS: 0');
		updateTimeUi(posMs: 0);
	}

	replace Function is withVideoFrame(Function(PixelCanvas) is fn){
		stateLock:lock();
		Defer:push(action: local Function(){ stateLock:unlock(); });
		if { !closing && videoFrameReady } then {
			if { imageEffectStack:isAllBypassed() } then {
				fn(videoFrameBuf);
			} else {
				imageEffectStack:applyCopy(src: videoFrameBuf, dst: filteredFrameBuf);
				fn(filteredFrameBuf);
			}
		}
	}

	replace Function of Boolean is isPlaying(){
		stateLock:lock();
		Defer:push(action: local Function(){ stateLock:unlock(); });
		return playing && !closing;
	}

	replace Function of IntEmitter is frameRevision(){ return frameRevisionEmVal; }

	local Function is bumpFrameRevision(){
		frameRevCounter: frameRevCounter + 1;
		frameRevisionEmVal:emit(value: frameRevCounter);
	}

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

	local Function of String is pad2(Int is n){
		return if({ n < 10 }, { "0{{n}}" }, { "{{n}}" });
	}

	local Function of String is fmtTime(Int is ms){
		local Int is totSec: if({ ms > 0 }, { ms / 1000 }, { 0 });
		return "{{pad2(n: totSec / 60)}}:{{pad2(n: totSec % 60)}}";
	}

	local Function is updateTimeUi(Int is posMs){
		currentPosMs: posMs;
		positionSecEmVal:emit(value: (posMs as Float) / 1000.0);
		timeTextEmVal:emit(value: "{{fmtTime(ms: posMs)}} / {{fmtTime(ms: stream:durationMs)}}");
	}

	local Function is ensureAudioOpen(){
		if { hasAudioDev || !stream:hasAudio } then { return; }
		match Audio:open(sampleRate: stream:sampleRate, channels: stream:channels, format: 1) when [
			Result:Ok: local Function(Audio is dev){
				audioDev: dev;
				hasAudioDev: true;
			},
			Result:Err: local Function(Any is _e){}
		];
	}

	local Function is stopPlayback(){
		playing: false;
		playLabelEmVal:emit(value: 'Play');
		fpsFrameCount: 0;
		fpsTextEmVal:emit(value: 'FPS: 0');
		bumpFrameRevision();
	}

	local Function is seekLocked(Float is sec){
		local Int is targetMs: (sec * 1000.0) as Int;
		if { targetMs < 0 } then { targetMs: 0; }
		if { stream:durationMs > 0 && targetMs > stream:durationMs } then {
			targetMs: stream:durationMs;
		}
		stream:seek(posMs: targetMs);
		audioTransport:syncPosition(posMs: targetMs);
		effectStack:reset();
		atEof: false;
		audioQueuedMs: 0;
		lastTickMs: Process:clockMs();
		if { videoFrameReady } then {
			stream:readVideoFrame(dstCanvas: videoFrameBuf);
			bumpFrameRevision();
		}
		updateTimeUi(posMs: targetMs);
	}

	replace Function is togglePlay(){
		stateLock:lock();
		Defer:push(action: local Function(){ stateLock:unlock(); });
		if { closing || !stream:isOpen() } then { return; }
		if { playing } then {
			stopPlayback();
			return;
		}
		if { speedEffect:isReverse() } then {
			if { atEof || currentPosMs <= 50 } then {
				seekLocked(sec: (stream:durationMs as Float) / 1000.0);
			}
		} else {
			if { atEof || (stream:durationMs > 0 && currentPosMs >= stream:durationMs - 50) } then {
				seekLocked(sec: 0.0);
			}
		}
		ensureAudioOpen();
		lastTickMs: Process:clockMs();
		fpsWindowStartMs: lastTickMs;
		fpsFrameCount: 0;
		audioQueuedMs: 0;
		atEof: false;
		playing: true;
		playLabelEmVal:emit(value: 'Pause');
		bumpFrameRevision();
	}

	replace Function is seekSeconds(Float is sec){
		stateLock:lock();
		Defer:push(action: local Function(){ stateLock:unlock(); });
		if { closing || !stream:isOpen() } then { return; }
		seekLocked(sec: sec);
	}

	replace Function is setPitchPercent(Float is pct){
		stateLock:lock();
		Defer:push(action: local Function(){ stateLock:unlock(); });
		pitchEffect:setPitchPercent(pct: pct);
		local Int is rounded: (pitchEffect:pitchPercent() + 0.5) as Int;
		pitchPctEmVal:emit(value: pitchEffect:pitchPercent());
		pitchTextEmVal:emit(value: "Pitch: {{rounded}}%");
	}

	replace Function is setSpeedPercent(Float is pct){
		stateLock:lock();
		Defer:push(action: local Function(){ stateLock:unlock(); });
		local Boolean is prevRev: speedEffect:isReverse();
		speedEffect:setSpeedPercent(pct: pct);
		local Float is sp: speedEffect:speedPercent();
		local Int is rounded: if({ sp < 0.0 }, { (sp - 0.5) as Int }, { (sp + 0.5) as Int });
		speedPctEmVal:emit(value: sp);
		speedTextEmVal:emit(value: "Speed: {{rounded}}%");
		if { prevRev != speedEffect:isReverse() } then {
			audioTransport:syncPosition(posMs: currentPosMs);
			effectStack:reset();
		}
	}

	replace Function is setBrightnessPercent(Float is pct){
		stateLock:lock();
		Defer:push(action: local Function(){ stateLock:unlock(); });
		brightEffect:setBrightnessPercent(pct: pct);
		local Float is bp: brightEffect:brightnessPercent();
		local Int is rounded: (bp + 0.5) as Int;
		brightPctEmVal:emit(value: bp);
		brightTextEmVal:emit(value: "Brightness: {{rounded}}%");
		bumpFrameRevision();
	}

	replace Function is setContrastPercent(Float is pct){
		stateLock:lock();
		Defer:push(action: local Function(){ stateLock:unlock(); });
		contrastEffect:setContrastPercent(pct: pct);
		local Float is cp: contrastEffect:contrastPercent();
		local Int is rounded: (cp + 0.5) as Int;
		contrastPctEmVal:emit(value: cp);
		contrastTextEmVal:emit(value: "Contrast: {{rounded}}%");
		bumpFrameRevision();
	}

	local Function of Boolean is pumpAudioTick(Int is dtMs){
		if { !stream:hasAudio } then { return false; }
		audioQueuedMs: audioQueuedMs - dtMs;
		if { audioQueuedMs < 0 } then { audioQueuedMs: 0; }
		local Int is sr: if({ stream:sampleRate > 0 }, { stream:sampleRate }, { 44100 });
		local Int is ch: if({ stream:channels > 0 }, { stream:channels }, { 2 });
		local Int is bps: sr * ch * 2;
		local Boolean is rev: speedEffect:isReverse();
		local Boolean is reachedEnd: false;
		local Int is reads: 0;
		while { audioQueuedMs < 80 && reads < 8 && !reachedEnd } {
			local Int is n: audioTransport:readPcm(
				stream: stream, outPcm: pcmBuf, maxBytes: 4096,
				reverse: rev, currentPosMs: currentPosMs
			);
			reads++;
			if { n > 0 } then {
				effectStack:processPcm16(inPcm: pcmBuf, outPcm: fxOutBuf, sampleRate: sr, channels: ch);
				if { fxOutBuf:length() > 0 } then {
					if { hasAudioDev } then {
						audioDev:write(samples: fxOutBuf);
					}
					local Int is chunkMs: (fxOutBuf:length() * 1000) / bps;
					if { chunkMs < 1 } then { chunkMs: 1; }
					audioQueuedMs: audioQueuedMs + chunkMs;
				}
			} else {
				reachedEnd: true;
				audioQueuedMs: 100;
			}
		}
		return reachedEnd;
	}

	replace Function is tick(){
		stateLock:lock();
		Defer:push(action: local Function(){ stateLock:unlock(); });
		if { !playing || closing || !stream:isOpen() } then { return; }
		local Int is nowMs: Process:clockMs();
		local Int is dtMs: nowMs - lastTickMs;
		lastTickMs: nowMs;
		if { dtMs < 0 } then { dtMs: 0; }
		if { dtMs > 100 } then { dtMs: 100; }
		if { speedEffect:isPausedSpeed() } then { return; }

		local Boolean is rev: speedEffect:isReverse();
		local Int is scaledDt: ((dtMs as Float) * speedEffect:speedMagnitude()) as Int;
		local Int is nextPosMs: if({ rev }, { currentPosMs - scaledDt }, { currentPosMs + scaledDt });
		if { nextPosMs < 0 } then { nextPosMs: 0; }
		if { stream:durationMs > 0 && nextPosMs > stream:durationMs } then { nextPosMs: stream:durationMs; }

		local Boolean is reachedEnd: pumpAudioTick(dtMs: dtMs);
		if { rev && nextPosMs <= 0 } then { reachedEnd: true; }

		if { videoFrameReady && !rev && stream:lastVideoPtsMs <= nextPosMs } then {
			local Int is vr: stream:readVideoFrame(dstCanvas: videoFrameBuf);
			if { vr == 1 } then {
				fpsFrameCount: fpsFrameCount + 1;
				bumpFrameRevision();
			} else if { vr < 0 || (vr == 0 && !stream:hasAudio) } then {
				reachedEnd: true;
			}
		}
		local Int is fpsElapsedMs: nowMs - fpsWindowStartMs;
		if { fpsElapsedMs >= 500 } then {
			local Int is fpsVal: (fpsFrameCount * 1000) / fpsElapsedMs;
			fpsTextEmVal:emit(value: "FPS: {{fpsVal}}");
			fpsFrameCount: 0;
			fpsWindowStartMs: nowMs;
		}

		if { reachedEnd } then {
			atEof: true;
			updateTimeUi(posMs: nextPosMs);
			stopPlayback();
			return;
		}
		updateTimeUi(posMs: nextPosMs);
	}

	replace Function of Boolean is stepFrame(){
		if { !isPlaying() } then { return false; }
		tick();
		return isPlaying();
	}

	replace Function is close(){
		stateLock:lock();
		Defer:push(action: local Function(){ stateLock:unlock(); });
		closing: true;
		playing: false;
		bumpFrameRevision();
		if { hasAudioDev } then {
			audioDev:close();
			hasAudioDev: false;
		}
		stream:close();
		if { videoFrameReady } then {
			videoFrameBuf:dispose();
			videoFrameBuf: PixelCanvas:EMPTY;
			filteredFrameBuf:dispose();
			filteredFrameBuf: PixelCanvas:EMPTY;
			videoFrameReady: false;
		}
	}
}
