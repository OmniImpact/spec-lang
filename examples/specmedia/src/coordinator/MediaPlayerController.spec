#! Package specmedia:coordinator
#! Controls audio/video playback, seeking, and frame updates for a single [MediaStream].

Class is MediaPlayerController{
	replace [String] is namespace: ['specmedia', 'coordinator'];

	merge [[String]] is using: [
		['base', 'core', Result],
		['base', 'struct', List],
		['base', 'signal', [BoolEmitter, FloatEmitter, TextEmitter]],
		['base', 'sys', as Process()],
		['base', 'audio', Audio],
		['base', 'audio', as Audio()],
		['base', 'fabric', PixelCanvas],
		['base', 'media', MediaStream]
	];

	String is lib: '';
	MediaStream is stream: ();
	PixelCanvas is videoFrame: (width: 1, height: 1);
	Boolean is hasVideoFrame: false;
	Boolean is playing: false;
	Function is onInvalidate: local Function(){};

	BoolEmitter is playingEm: (initial: false);
	FloatEmitter is positionSecEm: (initial: 0.0);
	FloatEmitter is durationSecEm: (initial: 1.0);
	TextEmitter is timeTextEm: (initial: '00:00 / 00:00');
	TextEmitter is playLabelEm: (initial: 'Play');
	TextEmitter is hwAccelTextEm: (initial: 'HW Accel: No');
	TextEmitter is fpsTextEm: (initial: 'FPS: 0');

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
	replace Function is init(MediaStream is stream: (), String is lib: ''){
		:stream: stream;
		:lib: lib;
		if { stream:isOpen() && stream:hasVideo && stream:width > 0 && stream:height > 0 } then {
			videoFrame: PixelCanvas(width: stream:width, height: stream:height);
			videoFrame:clear(color: -16777216);
			hasVideoFrame: true;
			stream:readVideoFrame(dstCanvas: videoFrame);
		}
		local Float is durSec: (stream:durationMs as Float) / 1000.0;
		if { durSec < 0.1 } then { durSec: 1.0; }
		durationSecEm:emit(value: durSec);
		hwAccelTextEm:emit(value: if({ stream:hwAccel }, { 'HW Accel: Yes' }, { 'HW Accel: No' }));
		fpsTextEm:emit(value: 'FPS: 0');
		updateTimeUi(posMs: 0);
	}

	local Function of String is fmtTime(Int is ms){
		local Int is totSec: if({ ms > 0 }, { ms / 1000 }, { 0 });
		local Int is m: totSec / 60;
		local Int is s: totSec % 60;
		local String is mStr: if({ m < 10 }, { "0{{m}}" }, { "{{m}}" });
		local String is sStr: if({ s < 10 }, { "0{{s}}" }, { "{{s}}" });
		return "{{mStr}}:{{sStr}}";
	}

	local Function is updateTimeUi(Int is posMs){
		currentPosMs: posMs;
		positionSecEm:emit(value: (posMs as Float) / 1000.0);
		timeTextEm:emit(value: "{{fmtTime(ms: posMs)}} / {{fmtTime(ms: stream:durationMs)}}");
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

	## Toggles play/pause state.
	Function is togglePlay(){
		if { closing || !stream:isOpen() } then { return; }
		if { playing } then {
			playing: false;
			playingEm:emit(value: false);
			playLabelEm:emit(value: 'Play');
			fpsFrameCount: 0;
			fpsTextEm:emit(value: 'FPS: 0');
			return;
		}
		if { stream:durationMs > 0 && currentPosMs >= stream:durationMs - 50 } then {
			seekSeconds(sec: 0.0);
		}
		ensureAudioOpen();
		lastTickMs: Process:clockMs();
		fpsWindowStartMs: lastTickMs;
		fpsFrameCount: 0;
		audioQueuedMs: 0;
		playing: true;
		playingEm:emit(value: true);
		playLabelEm:emit(value: 'Pause');
		onInvalidate();
	}

	## Seeks playback to [sec] seconds.
	Function is seekSeconds(Float is sec){
		if { closing || !stream:isOpen() } then { return; }
		local Int is targetMs: (sec * 1000.0) as Int;
		if { targetMs < 0 } then { targetMs: 0; }
		stream:seek(posMs: targetMs);
		audioQueuedMs: 0;
		lastTickMs: Process:clockMs();
		if { hasVideoFrame } then {
			stream:readVideoFrame(dstCanvas: videoFrame);
		}
		updateTimeUi(posMs: targetMs);
		onInvalidate();
	}

	## Advances playback by one UI frame tick while [playing] is true.
	Function is tick(){
		if { !playing || closing || !stream:isOpen() } then { return; }
		local Int is nowMs: Process:clockMs();
		local Int is dtMs: nowMs - lastTickMs;
		lastTickMs: nowMs;
		if { dtMs < 0 } then { dtMs: 0; }
		if { dtMs > 100 } then { dtMs: 100; }

		local Int is nextPosMs: currentPosMs + dtMs;
		local Boolean is eof: false;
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
					eof: true;
					audioQueuedMs: 100;
				}
			}
		}

		if { hasVideoFrame && stream:lastVideoPtsMs <= nextPosMs } then {
			local Int is vr: stream:readVideoFrame(dstCanvas: videoFrame);
			if { vr == 1 } then {
				fpsFrameCount: fpsFrameCount + 1;
			}
			if { vr == 0 && !stream:hasAudio } then { eof: true; }
		}
		local Int is fpsElapsedMs: nowMs - fpsWindowStartMs;
		if { fpsElapsedMs >= 500 } then {
			local Int is fpsVal: (fpsFrameCount * 1000) / fpsElapsedMs;
			fpsTextEm:emit(value: "FPS: {{fpsVal}}");
			fpsFrameCount: 0;
			fpsWindowStartMs: nowMs;
		}

		if { eof } then {
			playing: false;
			playingEm:emit(value: false);
			playLabelEm:emit(value: 'Play');
			fpsFrameCount: 0;
			fpsTextEm:emit(value: 'FPS: 0');
			return;
		}
		updateTimeUi(posMs: nextPosMs);
	}

	## Stops playback and closes native stream, audio device, and frame canvas resources.
	Function is close(){
		closing: true;
		playing: false;
		if { hasAudioDev } then {
			audioDev:close();
			hasAudioDev: false;
		}
		stream:close();
		if { hasVideoFrame } then {
			videoFrame:dispose();
			hasVideoFrame: false;
		}
	}
}
