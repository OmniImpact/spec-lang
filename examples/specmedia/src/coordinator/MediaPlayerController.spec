#! Package specmedia:coordinator
#! Controls audio/video playback, seeking, and frame updates for a single [MediaStream].

## Implementation of [IMediaPlayer] for one [MediaStream].
Class of IMediaPlayer is MediaPlayerController{
	replace [String] is namespace: ['specmedia', 'coordinator'];

	merge [[String]] is using: [
		['base', 'core', Result],
		['base', 'struct', List],
		['base', 'signal', [FloatEmitter, TextEmitter]],
		['base', 'sys', [as Defer(), as Mem(), as Process(), SpinLock]],
		['base', 'audio', Audio],
		['base', 'audio', as Audio()],
		['base', 'fabric', [Color, PixelCanvas]],
		['base', 'media', MediaStream],
		['specmedia', 'coordinator', 'interfaces', IMediaPlayer]
	];

	local MediaStream is stream: ();
	local PixelCanvas is videoFrameBuf: PixelCanvas:EMPTY;
	local Boolean is videoFrameReady: false;
	local Boolean is playing: false;
	local Boolean is atEof: false;
	local Function() is onInvalidate: local Function(){};
	local SpinLock is stateLock: ();

	local FloatEmitter is positionSecEmVal: (initial: 0.0);
	local FloatEmitter is durationSecEmVal: (initial: 1.0);
	local TextEmitter is timeTextEmVal: (initial: '00:00 / 00:00');
	local TextEmitter is playLabelEmVal: (initial: 'Play');
	local TextEmitter is hwAccelTextEmVal: (initial: 'HW Accel: No');
	local TextEmitter is fpsTextEmVal: (initial: 'FPS: 0');

	local Boolean is closing: false;
	local Int is currentPosMs: 0;
	local Int is lastTickMs: 0;
	local Int is fpsWindowStartMs: 0;
	local Int is fpsFrameCount: 0;
	local Int is audioQueuedMs: 0;
	local Boolean is hasAudioDev: false;
	local Audio is audioDev: ();
	local List of Byte is pcmBuf: (byteMode: true);

	## Initializes a controller for an opened [stream].
	replace Function is init(MediaStream is stream: ()){
		:stream: stream;
		if { stream:isOpen() && stream:hasVideo && stream:width > 0 && stream:height > 0 } then {
			videoFrameBuf: PixelCanvas(width: stream:width, height: stream:height);
			videoFrameBuf:clear(color: Color():toArgb());
			videoFrameReady: true;
			stream:readVideoFrame(dstCanvas: videoFrameBuf);
		}
		local Float is durSec: (stream:durationMs as Float) / 1000.0;
		if { durSec < 0.1 } then { durSec: 1.0; }
		durationSecEmVal:emit(value: durSec);
		hwAccelTextEmVal:emit(value: if({ stream:hwAccel }, { 'HW Accel: Yes' }, { 'HW Accel: No' }));
		fpsTextEmVal:emit(value: 'FPS: 0');
		updateTimeUi(posMs: 0);
	}

	replace Function of PixelCanvas is copyVideoFrame(PixelCanvas is dst){
		stateLock:lock();
		Defer:push(action: local Function(){ stateLock:unlock(); });
		if { closing || !videoFrameReady } then { return dst; }
		local Int is w: videoFrameBuf:width;
		local Int is h: videoFrameBuf:height;
		local PixelCanvas is out: dst;
		if { out:width != w || out:height != h } then {
			if { out:width > 0 && out:height > 0 } then { out:dispose(); }
			out: PixelCanvas(width: w, height: h);
		}
		local Int is srcAddr: videoFrameBuf:pixelsAddr();
		local Int is dstAddr: out:pixelsAddr();
		if { srcAddr != 0 && dstAddr != 0 } then {
			Mem:copy(dst: dstAddr, src: srcAddr, bytes: w * h * 4);
		}
		return out;
	}

	replace Function of Boolean is isPlaying(){
		stateLock:lock();
		Defer:push(action: local Function(){ stateLock:unlock(); });
		return playing && !closing;
	}

	replace Function is setOnInvalidate(Function() is fn){
		stateLock:lock();
		Defer:push(action: local Function(){ stateLock:unlock(); });
		onInvalidate: fn;
	}

	replace Function of FloatEmitter is durationSecEm(){ return durationSecEmVal; }
	replace Function of FloatEmitter is positionSecEm(){ return positionSecEmVal; }
	replace Function of TextEmitter is timeTextEm(){ return timeTextEmVal; }
	replace Function of TextEmitter is playLabelEm(){ return playLabelEmVal; }
	replace Function of TextEmitter is hwAccelTextEm(){ return hwAccelTextEmVal; }
	replace Function of TextEmitter is fpsTextEm(){ return fpsTextEmVal; }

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
	}

	local Function is seekLocked(Float is sec){
		local Int is targetMs: (sec * 1000.0) as Int;
		if { targetMs < 0 } then { targetMs: 0; }
		if { stream:durationMs > 0 && targetMs > stream:durationMs } then {
			targetMs: stream:durationMs;
		}
		stream:seek(posMs: targetMs);
		atEof: false;
		audioQueuedMs: 0;
		lastTickMs: Process:clockMs();
		if { videoFrameReady } then {
			stream:readVideoFrame(dstCanvas: videoFrameBuf);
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
		if { atEof || (stream:durationMs > 0 && currentPosMs >= stream:durationMs - 50) } then {
			seekLocked(sec: 0.0);
		}
		ensureAudioOpen();
		lastTickMs: Process:clockMs();
		fpsWindowStartMs: lastTickMs;
		fpsFrameCount: 0;
		audioQueuedMs: 0;
		atEof: false;
		playing: true;
		playLabelEmVal:emit(value: 'Pause');
		onInvalidate();
	}

	replace Function is seekSeconds(Float is sec){
		stateLock:lock();
		Defer:push(action: local Function(){ stateLock:unlock(); });
		if { closing || !stream:isOpen() } then { return; }
		seekLocked(sec: sec);
		onInvalidate();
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

		local Int is nextPosMs: currentPosMs + dtMs;
		local Boolean is reachedEnd: false;
		if { stream:hasAudio } then {
			audioQueuedMs: audioQueuedMs - dtMs;
			if { audioQueuedMs < 0 } then { audioQueuedMs: 0; }
			local Int is bps: stream:sampleRate * stream:channels * 2;
			if { bps <= 0 } then { bps: 176400; }
			while { audioQueuedMs < 80 } {
				local Int is n: stream:readAudioPcm(outPcm: pcmBuf, maxBytes: 4096);
				if { n > 0 } then {
					if { hasAudioDev && pcmBuf:length() > 0 } then {
						audioDev:write(samples: pcmBuf);
					}
					local Int is chunkMs: (n * 1000) / bps;
					if { chunkMs < 1 } then { chunkMs: 1; }
					audioQueuedMs: audioQueuedMs + chunkMs;
				} else {
					reachedEnd: true;
					audioQueuedMs: 100;
				}
			}
		}

		if { videoFrameReady && stream:lastVideoPtsMs <= nextPosMs } then {
			local Int is vr: stream:readVideoFrame(dstCanvas: videoFrameBuf);
			if { vr == 1 } then {
				fpsFrameCount: fpsFrameCount + 1;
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
			stopPlayback();
			return;
		}
		updateTimeUi(posMs: nextPosMs);
	}

	replace Function is close(){
		stateLock:lock();
		Defer:push(action: local Function(){ stateLock:unlock(); });
		closing: true;
		playing: false;
		onInvalidate: local Function(){};
		if { hasAudioDev } then {
			audioDev:close();
			hasAudioDev: false;
		}
		stream:close();
		if { videoFrameReady } then {
			videoFrameBuf:dispose();
			videoFrameBuf: PixelCanvas:EMPTY;
			videoFrameReady: false;
		}
	}
}
