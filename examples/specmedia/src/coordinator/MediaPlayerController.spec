#! Package specmedia:coordinator
#! Controls audio/video playback, seeking, and frame updates for a single [MediaStream].

## Implementation of [IMediaPlayer] for one [MediaStream].
Class of IMediaPlayer is MediaPlayerController{
	replace [String] is namespace: ['specmedia', 'coordinator'];

	merge [[String]] is using: [
		['base', 'core', Result],
		['base', 'math', as Math()],
		['base', 'struct', List],
		['base', 'signal', [FloatEmitter, IntEmitter, TextEmitter]],
		['base', 'sys', [as Defer(), as Mem(), as Process(), SpinLock]],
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
	local Float is currentPosMsF: 0.0;
	local Int is lastTickMs: 0;
	local Int is fpsWindowStartMs: 0;
	local Int is fpsFrameCount: 0;
	local Float is audioQueuedMs: 0.0;
	local Int is lastUiPosMs: -1000;
	local String is lastTimeText: '';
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
	local [PixelCanvas] is revFrames: [];
	local [Int] is revFramePts: [];
	local Int is revFrameCount: 0;
	local Int is revFrameIdx: -1;
	local Int is revLastShownIdx: -1;
	local Int is revWinStartMs: -1;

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

	local Function is updateTimeUi(Int is posMs, Boolean is force: false){
		currentPosMs: posMs;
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

	local Function is clearRevVideoCache(){
		revFrameCount: 0;
		revFrameIdx: -1;
		revLastShownIdx: -1;
		revWinStartMs: -1;
	}

	local Function is disposeRevVideoCache(){
		local Int is i: 0;
		while { i < revFrames:length() } {
			revFrames:get(index: i):dispose();
			i++;
		}
		revFrames: [];
		revFramePts: [];
		clearRevVideoCache();
	}

	local Function is fillRevVideoWindow(Int is endMs){
		clearRevVideoCache();
		if { !videoFrameReady || endMs < 0 } then { return; }
		local Int is winMs: 800;
		local Int is startMs: if({ endMs > winMs }, { endMs - winMs }, { 0 });
		if { !stream:seek(posMs: startMs) } then { return; }

		local Int is maxCap: 40;
		local Int is guard: 0;
		local Boolean is done: false;
		while { guard < 240 && revFrameCount < maxCap && !done } {
			local Int is vr: stream:readVideoFrame(dstCanvas: videoFrameBuf);
			if { vr != 1 } then {
				done: true;
			} else {
				guard++;
				local Int is pts: stream:lastVideoPtsMs;
				if { pts >= startMs - 20 && pts <= endMs + 40 } then {
					if { revFrameCount >= revFrames:length() } then {
						revFrames:push(item: PixelCanvas(width: stream:width, height: stream:height));
						revFramePts:push(item: pts);
					} else {
						revFramePts:set(index: revFrameCount, item: pts);
					}
					local PixelCanvas is slot: revFrames:get(index: revFrameCount);
					local Int is bytes: stream:width * stream:height * 4;
					if { slot:pixelsAddr() != 0 && videoFrameBuf:pixelsAddr() != 0 && bytes > 0 } then {
						Mem:copy(dst: slot:pixelsAddr(), src: videoFrameBuf:pixelsAddr(), bytes: bytes);
					}
					revFrameCount++;
				} else if { pts > endMs + 40 } then {
					done: true;
				}
			}
		}
		revWinStartMs: startMs;
		revFrameIdx: revFrameCount - 1;
	}

	local Function is seekLocked(Float is sec){
		clearRevVideoCache();
		local Int is targetMs: Math:toInt(value: sec * 1000.0);
		if { targetMs < 0 } then { targetMs: 0; }
		if { stream:durationMs > 0 && targetMs > stream:durationMs } then {
			targetMs: stream:durationMs;
		}
		stream:seek(posMs: targetMs);
		audioTransport:syncPosition(posMs: targetMs);
		effectStack:reset();
		atEof: false;
		audioQueuedMs: 0.0;
		lastTickMs: Process:clockMs();

		local Int is landedMs: targetMs;
		if { videoFrameReady } then {
			local Int is vSkip: 0;
			local Boolean is vGot: false;
			while { vSkip < 180 } {
				local Int is vr: stream:readVideoFrame(dstCanvas: videoFrameBuf);
				if { vr != 1 } then {
					vSkip: 180;
				} else {
					vGot: true;
					vSkip++;
					if { stream:lastVideoPtsMs >= targetMs - 40 } then {
						vSkip: 180;
					}
				}
			}
			if { vGot } then {
				landedMs: stream:lastVideoPtsMs;
				bumpFrameRevision();
			}
		}
		if { stream:hasAudio && !speedEffect:isReverse() } then {
			local Int is aSkip: 0;
			while { aSkip < 200 } {
				local Int is an: stream:readAudioPcm(outPcm: pcmBuf, maxBytes: 16384);
				if { an <= 0 } then {
					aSkip: 200;
				} else {
					aSkip++;
					if { stream:lastAudioPtsMs >= landedMs - 40 } then {
						aSkip: 200;
					}
				}
			}
			if { !videoFrameReady && stream:lastAudioPtsMs > 0 } then {
				landedMs: stream:lastAudioPtsMs;
			}
		}
		currentPosMsF: landedMs as Float;
		updateTimeUi(posMs: landedMs, force: true);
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
		audioQueuedMs: 0.0;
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
			clearRevVideoCache();
			audioTransport:syncPosition(posMs: currentPosMs);
			effectStack:reset();
			if { !speedEffect:isReverse() && stream:isOpen() } then {
				seekLocked(sec: (currentPosMs as Float) / 1000.0);
			}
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
		audioQueuedMs: audioQueuedMs - (dtMs as Float);
		if { audioQueuedMs < 0.0 } then { audioQueuedMs: 0.0; }
		local Int is sr: if({ stream:sampleRate > 0 }, { stream:sampleRate }, { 44100 });
		local Int is ch: if({ stream:channels > 0 }, { stream:channels }, { 2 });
		local Float is bps: (sr * ch * 2) as Float;
		local Boolean is rev: speedEffect:isReverse();
		local Boolean is reachedEnd: false;
		local Int is reads: 0;
		while { audioQueuedMs < 70.0 && reads < 3 && !reachedEnd } {
			local Int is n: audioTransport:readPcm(
				stream: stream, outPcm: pcmBuf, maxBytes: 16384,
				reverse: rev, currentPosMs: currentPosMs
			);
			reads++;
			if { n > 0 } then {
				effectStack:processPcm16(inPcm: pcmBuf, outPcm: fxOutBuf, sampleRate: sr, channels: ch);
				if { fxOutBuf:length() > 0 } then {
					local Int is wt0: Process:clockMs();
					if { hasAudioDev } then {
						audioDev:write(samples: fxOutBuf);
					}
					local Int is wtMs: Process:clockMs() - wt0;
					local Float is chunkMs: ((fxOutBuf:length() as Float) * 1000.0) / bps;
					audioQueuedMs: audioQueuedMs + chunkMs;
					# If the audio backend blocked, stop queuing more chunks this UI tick.
					if { wtMs >= 10 } then { reads: 3; }
				}
			} else {
				reachedEnd: true;
				audioQueuedMs: 100.0;
			}
		}
		return reachedEnd;
	}

	local Function of Boolean is pumpVideoTick(Int is nextPosMs, Boolean is rev){
		if { !videoFrameReady } then { return false; }
		if { rev } then {
			if { revFrameCount == 0 || revFrameIdx < 0 || nextPosMs < revWinStartMs } then {
				fillRevVideoWindow(endMs: nextPosMs);
			}
			if { revFrameCount <= 0 } then { return false; }
			while { revFrameIdx > 0 && revFramePts:get(index: revFrameIdx) > nextPosMs } {
				revFrameIdx--;
			}
			if { revFrameIdx != revLastShownIdx } then {
				revLastShownIdx: revFrameIdx;
				local PixelCanvas is src: revFrames:get(index: revFrameIdx);
				local Int is bytes: stream:width * stream:height * 4;
				if { src:pixelsAddr() != 0 && videoFrameBuf:pixelsAddr() != 0 && bytes > 0 } then {
					Mem:copy(dst: videoFrameBuf:pixelsAddr(), src: src:pixelsAddr(), bytes: bytes);
				}
				fpsFrameCount: fpsFrameCount + 1;
				bumpFrameRevision();
			}
			return false;
		}
		local Int is vReads: 0;
		local Boolean is drewFrame: false;
		local Boolean is vEof: false;
		while { stream:lastVideoPtsMs <= nextPosMs && vReads < 8 && !vEof } {
			local Int is vr: stream:readVideoFrame(dstCanvas: videoFrameBuf);
			vReads++;
			if { vr == 1 } then {
				fpsFrameCount: fpsFrameCount + 1;
				drewFrame: true;
			} else if { vr < 0 || (vr == 0 && !stream:hasAudio) } then {
				vEof: true;
			} else {
				vReads: 8;
			}
		}
		if { drewFrame } then { bumpFrameRevision(); }
		return vEof;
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
		local Float is scaledDt: (dtMs as Float) * speedEffect:speedMagnitude();
		currentPosMsF: if({ rev }, { currentPosMsF - scaledDt }, { currentPosMsF + scaledDt });
		if { currentPosMsF < 0.0 } then { currentPosMsF: 0.0; }
		if { stream:durationMs > 0 && currentPosMsF > (stream:durationMs as Float) } then {
			currentPosMsF: stream:durationMs as Float;
		}
		local Int is nextPosMs: Math:toInt(value: currentPosMsF);

		local Boolean is reachedEnd: pumpAudioTick(dtMs: dtMs);
		if { rev && nextPosMs <= 0 } then { reachedEnd: true; }
		if { !reachedEnd && pumpVideoTick(nextPosMs: nextPosMs, rev: rev) } then {
			reachedEnd: true;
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
			updateTimeUi(posMs: nextPosMs, force: true);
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
		disposeRevVideoCache();
		if { videoFrameReady } then {
			videoFrameBuf:dispose();
			videoFrameBuf: PixelCanvas:EMPTY;
			filteredFrameBuf:dispose();
			filteredFrameBuf: PixelCanvas:EMPTY;
			videoFrameReady: false;
		}
	}
}
