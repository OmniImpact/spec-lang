#! Package base:media
#! Unified 3-thread A/V/Time media pipeline coordinator managing:
#! - Thread 1 (Demux/Decode + Sliding Cache): owns [MediaStream], sizes cache to `max(effect:requiredCacheMs())`,
#!   and fills both forward and reverse A/V windows without seek contention.
#! - Thread 2 (Audio Effect Stack + Output): runs [AudioEffectStack] (dispatching `preferDedicatedThread()` effects
#!   to [DedicatedAudioStage]) and writes directly to [Audio].
#! - Thread 3 (Video Effect Stack + Presentation): runs temporal [VideoEffect]s (e.g. 60fps [VideoInterpolationEffect])
#!   and spatial [ImageEffectStack] (dispatching `preferDedicatedThread()` effects such as [GaussianBlurEffect] to
#!   [DedicatedImageStage]), swapping the finished [PixelCanvas] for zero-blocking UI presentation.

Class is MediaEffectCoordinator{
	replace [String] is namespace: ['base', 'media'];

	merge [[String]] is using: [
		['base', 'audio', [Audio, AudioEffect, AudioEffectStack, PlaybackSpeedEffect]],
		['base', 'audio', as Audio()],
		['base', 'core', Result],
		['base', 'fabric', [ImageEffect, ImageEffectStack, PixelCanvas]],
		['base', 'math', as Math()],
		['base', 'media', [
			DedicatedAudioStage, DedicatedImageStage, MediaCachedAudio, MediaCachedFrame,
			MediaStream, VideoEffect
		]],
		['base', 'struct', List],
		['base', 'sys', [as Mem(), as Process(), as Thread(), as Time()]],
		['base', 'sys', 'thread', [Mutex, ThreadScope]]
	];

	local MediaStream is stream: ();
	local AudioEffectStack is audioStack: ();
	local ImageEffectStack is imageStack: ();
	local [VideoEffect] is videoEffects: [];
	local [DedicatedAudioStage] is audioStages: [];
	local [DedicatedImageStage] is imageStages: [];
	local PlaybackSpeedEffect is speedEffect: ();

	local Mutex is mtx: ();
	local Int is cvDemux: 0;
	local Int is cvAudio: 0;
	local Int is cvVideo: 0;
	local Int is cvStop: 0;

	local Boolean is started: false;
	local Boolean is closing: false;
	local Boolean is demuxExited: true;
	local Boolean is audioExited: true;
	local Boolean is videoExited: true;

	local Boolean is playing: false;
	local Boolean is atEof: false;
	local Boolean is audioEof: false;
	local Boolean is videoEof: false;
	local Int is generation: 1;

	local Boolean is seekPending: false;
	local Int is seekTargetMs: 0;

	local Float is clockAnchorMediaMs: 0.0;
	local Int is clockAnchorWallMs: 0;
	local Float is mediaPosMs: 0.0;
	local Int is revWinCursorMs: 0;

	local [MediaCachedAudio] is audioQueue: [];
	local Int is audioHead: 0;
	local [MediaCachedFrame] is videoQueue: [];
	local Int is videoHead: 0;
	local [PixelCanvas] is framePool: [];
	local Boolean is hasVideoSurface: false;

	local Mutex is presentMtx: ();
	local PixelCanvas is rawPausedCanvas: PixelCanvas:EMPTY;
	local PixelCanvas is interpPrevCanvas: PixelCanvas:EMPTY;
	local PixelCanvas is interpNextCanvas: PixelCanvas:EMPTY;
	local Int is cachedPrevPts: -1;
	local Int is cachedNextPts: -1;
	local Int is cachedPairGen: -1;
	local PixelCanvas is workCanvas: PixelCanvas:EMPTY;
	local PixelCanvas is presentCanvas: PixelCanvas:EMPTY;
	local Int is presentRevision: 0;
	local Boolean is imageDirty: false;
	local Int is fpsCounter: 0;
	local Int is fpsWindowStartMs: 0;
	local Int is currentFpsVal: 0;

	local Boolean is hasAudioDev: false;
	local Audio is audioDev: ();

	## Creates a coordinator bound to an opened [stream] and its timeline [speedEffect].
	replace Function is init(MediaStream is stream: (), PlaybackSpeedEffect is speedEffect: ()){
		:stream: stream;
		:speedEffect: speedEffect;
		cvDemux: Thread:condCreate();
		cvAudio: Thread:condCreate();
		cvVideo: Thread:condCreate();
		cvStop: Thread:condCreate();
		if { stream:isOpen() && stream:hasVideo && stream:width > 0 && stream:height > 0 } then {
			rawPausedCanvas: PixelCanvas(width: stream:width, height: stream:height);
			rawPausedCanvas:clear(color: 0);
			interpPrevCanvas: PixelCanvas(width: stream:width, height: stream:height);
			interpPrevCanvas:clear(color: 0);
			interpNextCanvas: PixelCanvas(width: stream:width, height: stream:height);
			interpNextCanvas:clear(color: 0);
			workCanvas: PixelCanvas(width: stream:width, height: stream:height);
			workCanvas:clear(color: 0);
			presentCanvas: PixelCanvas(width: stream:width, height: stream:height);
			presentCanvas:clear(color: 0);
			hasVideoSurface: true;
			if { stream:readVideoFrame(dstCanvas: rawPausedCanvas) == 1 } then {
				copyCanvas(src: rawPausedCanvas, dst: presentCanvas);
				presentRevision: 1;
			}
		}
		clockAnchorWallMs: Process:clockMs();
		fpsWindowStartMs: clockAnchorWallMs;
	}

	local Function is copyCanvas(PixelCanvas is src, PixelCanvas is dst){
		local Int is bytes: src:width * src:height * 4;
		if { bytes <= 0 || src:pixelsAddr() == 0 || dst:pixelsAddr() == 0 } then { return; }
		if { src:width != dst:width || src:height != dst:height } then { return; }
		Mem:copy(dst: dst:pixelsAddr(), src: src:pixelsAddr(), bytes: bytes);
	}

	## Registers an [AudioEffect] in the pipeline; effects with `preferDedicatedThread()` get a [DedicatedAudioStage].
	Function is addAudioEffect(AudioEffect is effect){
		audioStack:add(effect: effect);
		if { effect:preferDedicatedThread() } then {
			local DedicatedAudioStage is stage: (effect: effect);
			audioStages:push(item: stage);
			if { started } then { stage:start(); }
		}
	}

	## Registers a temporal [VideoEffect] (such as [VideoInterpolationEffect]) in the pipeline.
	Function is addVideoEffect(VideoEffect is effect){
		videoEffects:push(item: effect);
	}

	## Registers a spatial [ImageEffect]; effects with `preferDedicatedThread()` (such as [GaussianBlurEffect])
	## automatically run on their own [DedicatedImageStage] worker thread.
	Function is addImageEffect(ImageEffect is effect){
		imageStack:add(effect: effect);
		if { effect:preferDedicatedThread() } then {
			local DedicatedImageStage is stage: (effect: effect);
			imageStages:push(item: stage);
			if { started } then { stage:start(); }
		}
	}

	## Computes the maximum cache window in milliseconds required by all active effects.
	Function of Int is requiredCacheMs(){
		local Int is best: speedEffect:requiredCacheMs();
		local Int is aReq: audioStack:maxRequiredCacheMs();
		if { aReq > best } then { best: aReq; }
		local Int is i: 0;
		while { i < videoEffects:length() } {
			local VideoEffect is vfx: videoEffects:get(index: i);
			if { !vfx:isBypassed() } then {
				local Int is vReq: vfx:requiredCacheMs();
				if { vReq > best } then { best: vReq; }
			}
			i++;
		}
		return best;
	}

	local Function of Int is targetVideoFps(){
		local Int is fps: 0;
		local Int is i: 0;
		while { i < videoEffects:length() } {
			local VideoEffect is vfx: videoEffects:get(index: i);
			if { !vfx:isBypassed() } then {
				local Int is tf: vfx:targetFps();
				if { tf > fps } then { fps: tf; }
			}
			i++;
		}
		return if({ fps > 0 }, { fps }, { 30 });
	}

	local Function of PixelCanvas is borrowCanvas(){
		if { framePool:length() > 0 } then {
			local Int is lastIdx: framePool:length() - 1;
			local PixelCanvas is c: framePool:get(index: lastIdx);
			framePool:pop();
			return c;
		}
		return PixelCanvas(width: stream:width, height: stream:height);
	}

	local Function is recycleCanvas(PixelCanvas is c){
		if { c:pixelsAddr() == 0 } then { return; }
		if { framePool:length() < 96 } then {
			framePool:push(item: c);
		} else {
			c:dispose();
		}
	}

	local Function of Int is audioQueueLenLocked(){
		return audioQueue:length() - audioHead;
	}

	local Function of Int is videoQueueLenLocked(){
		return videoQueue:length() - videoHead;
	}

	local Function of MediaCachedAudio is popAudioLocked(){
		local MediaCachedAudio is item: audioQueue:get(index: audioHead);
		audioHead++;
		if { audioHead >= audioQueue:length() } then {
			audioQueue: [];
			audioHead: 0;
		} else if { audioHead >= 16 } then {
			local [MediaCachedAudio] is next: [];
			local Int is i: audioHead;
			while { i < audioQueue:length() } {
				next:push(item: audioQueue:get(index: i));
				i++;
			}
			audioQueue: next;
			audioHead: 0;
		}
		return item;
	}

	local Function is dropFrontVideoLocked(){
		recycleCanvas(c: videoQueue:get(index: videoHead):canvas);
		videoHead++;
		if { videoHead >= videoQueue:length() } then {
			videoQueue: [];
			videoHead: 0;
		} else if { videoHead >= 16 } then {
			local [MediaCachedFrame] is next: [];
			local Int is i: videoHead;
			while { i < videoQueue:length() } {
				next:push(item: videoQueue:get(index: i));
				i++;
			}
			videoQueue: next;
			videoHead: 0;
		}
	}

	local Function is clearQueuesLocked(){
		audioQueue: [];
		audioHead: 0;
		local Int is i: videoHead;
		while { i < videoQueue:length() } {
			recycleCanvas(c: videoQueue:get(index: i):canvas);
			i++;
		}
		videoQueue: [];
		videoHead: 0;
		audioEof: false;
		videoEof: false;
	}

	local Function of Float is computeLiveMediaPosLocked(){
		if { !playing || speedEffect:isPausedSpeed() } then {
			return mediaPosMs;
		}
		local Int is nowMs: Process:clockMs();
		local Int is dtMs: nowMs - clockAnchorWallMs;
		if { dtMs < 0 } then { dtMs: 0; }
		local Float is delta: (dtMs as Float) * speedEffect:speedMagnitude();
		local Float is pos: if({ speedEffect:isReverse() }, {
			clockAnchorMediaMs - delta
		}, {
			clockAnchorMediaMs + delta
		});
		if { pos < 0.0 } then { pos: 0.0; }
		if { stream:durationMs > 0 && pos > (stream:durationMs as Float) } then {
			pos: stream:durationMs as Float;
		}
		return pos;
	}

	local Function is anchorClockLocked(Float is posMs){
		mediaPosMs: posMs;
		clockAnchorMediaMs: posMs;
		clockAnchorWallMs: Process:clockMs();
	}

	## Starts the 3 pipeline worker threads and any dedicated per-effect worker stages.
	Function is start(){
		local Boolean is shouldSpawn: false;
		mtx:withLock(body: local Function(){
			if { !started && !closing && stream:isOpen() && ThreadScope:inScope() } then {
				started: true;
				demuxExited: false;
				audioExited: false;
				videoExited: false;
				shouldSpawn: true;
			}
		});
		if { !shouldSpawn } then { return; }

		local Int is ai: 0;
		while { ai < audioStages:length() } {
			audioStages:get(index: ai):start();
			ai++;
		}
		local Int is ii: 0;
		while { ii < imageStages:length() } {
			imageStages:get(index: ii):start();
			ii++;
		}

		local MediaEffectCoordinator is selfRef: :;
		ThreadScope:dispatch(task: local Function(){ selfRef:demuxLoop(); });
		ThreadScope:dispatch(task: local Function(){ selfRef:audioLoop(); });
		ThreadScope:dispatch(task: local Function(){ selfRef:videoLoop(); });
	}

	## Starts or pauses playback.
	Function is setPlaying(Boolean is play){
		if { play && !started } then { start(); }
		mtx:withLock(body: local Function(){
			if { !closing && stream:isOpen() } then {
				if { play } then {
					if { speedEffect:isReverse() } then {
						if { atEof || mediaPosMs <= 50.0 } then {
							seekTargetMs: stream:durationMs;
							seekPending: true;
							generation++;
							clearQueuesLocked();
							anchorClockLocked(posMs: stream:durationMs as Float);
							revWinCursorMs: stream:durationMs;
						}
					} else if { atEof || (stream:durationMs > 0 && mediaPosMs >= (stream:durationMs - 50) as Float) } then {
						seekTargetMs: 0;
						seekPending: true;
						generation++;
						clearQueuesLocked();
						anchorClockLocked(posMs: 0.0);
					}
					atEof: false;
					anchorClockLocked(posMs: mediaPosMs);
					playing: true;
					fpsWindowStartMs: Process:clockMs();
					fpsCounter: 0;
				} else {
					anchorClockLocked(posMs: computeLiveMediaPosLocked());
					playing: false;
					currentFpsVal: 0;
				}
				Thread:condBroadcast(cond: cvDemux);
				Thread:condBroadcast(cond: cvAudio);
				Thread:condBroadcast(cond: cvVideo);
			}
		});
	}

	## Returns `true` while playback is active.
	Function of Boolean is isPlaying(){
		mtx:lock();
		local Boolean is p: playing && !closing;
		mtx:unlock();
		return p;
	}

	## Returns `true` when playback reached the start (reverse) or end (forward) boundary.
	Function of Boolean is isAtEof(){
		mtx:lock();
		local Boolean is e: atEof;
		mtx:unlock();
		return e;
	}

	## Requests an accurate A/V seek to [targetMs] milliseconds.
	Function is seekMs(Int is targetMs){
		if { !started } then { start(); }
		local Int is clamped: targetMs;
		if { clamped < 0 } then { clamped: 0; }
		if { stream:durationMs > 0 && clamped > stream:durationMs } then {
			clamped: stream:durationMs;
		}
		mtx:lock();
		seekTargetMs: clamped;
		seekPending: true;
		atEof: false;
		generation++;
		clearQueuesLocked();
		anchorClockLocked(posMs: clamped as Float);
		revWinCursorMs: clamped;
		Thread:condBroadcast(cond: cvDemux);
		Thread:condBroadcast(cond: cvAudio);
		Thread:condBroadcast(cond: cvVideo);
		mtx:unlock();
	}

	## Updates playback speed (`-100..200%`), handling forward/reverse transitions atomically.
	Function is setSpeedPercent(Float is pct){
		mtx:lock();
		local Float is curPos: computeLiveMediaPosLocked();
		local Boolean is prevRev: speedEffect:isReverse();
		speedEffect:setSpeedPercent(pct: pct);
		anchorClockLocked(posMs: curPos);
		if { prevRev != speedEffect:isReverse() } then {
			local Int is curMs: Math:toInt(value: curPos);
			seekTargetMs: curMs;
			seekPending: true;
			atEof: false;
			generation++;
			clearQueuesLocked();
			revWinCursorMs: curMs;
		}
		Thread:condBroadcast(cond: cvDemux);
		Thread:condBroadcast(cond: cvAudio);
		Thread:condBroadcast(cond: cvVideo);
		mtx:unlock();
	}

	## Notifies the video worker to re-run spatial image effects on the current frame (e.g. while paused).
	Function is notifyImageEffectsChanged(){
		mtx:lock();
		imageDirty: true;
		Thread:condSignal(cond: cvVideo);
		mtx:unlock();
	}

	## Returns the current playback position in milliseconds.
	Function of Int is currentPosMs(){
		mtx:lock();
		local Int is pos: Math:toInt(value: computeLiveMediaPosLocked());
		mtx:unlock();
		return pos;
	}

	## Returns the monotonically increasing presentation frame revision counter.
	Function of Int is frameRevision(){
		presentMtx:lock();
		local Int is rev: presentRevision;
		presentMtx:unlock();
		return rev;
	}

	## Returns the measured video presentation FPS.
	Function of Int is currentFps(){
		presentMtx:lock();
		local Int is f: currentFpsVal;
		presentMtx:unlock();
		return f;
	}

	## Invokes [fn] with the latest ready-to-present [PixelCanvas] under a brief lock.
	Function is withPresentFrame(Function(PixelCanvas) is fn){
		presentMtx:lock();
		if { hasVideoSurface && presentCanvas:pixelsAddr() != 0 } then {
			fn(presentCanvas);
		}
		presentMtx:unlock();
	}

	local Function is applySpatialEffects(PixelCanvas is canvas){
		local [ImageEffect] is list: imageStack:effects();
		local Int is i: 0;
		while { i < list:length() } {
			local ImageEffect is fx: list:get(index: i);
			if { !fx:isBypassed() } then {
				if { fx:preferDedicatedThread() } then {
					local Int is si: 0;
					local Boolean is ran: false;
					while { si < imageStages:length() && !ran } {
						if { imageStages:get(index: si):effect:effectName() == fx:effectName() } then {
							imageStages:get(index: si):apply(canvas: canvas);
							ran: true;
						}
						si++;
					}
					if { !ran } then { fx:apply(canvas: canvas); }
				} else {
					fx:apply(canvas: canvas);
				}
			}
			i++;
		}
	}

	local Function is applyAudioEffectsPcm16(List of Byte is inPcm, List of Byte is outPcm, Int is sr, Int is ch){
		outPcm:clear();
		local Int is nBytes: inPcm:length();
		if { nBytes < 2 } then { return; }
		if { audioStack:isAllBypassed() } then {
			local Int is pi: 0;
			while { pi < nBytes } {
				outPcm:push(item: inPcm:get(index: pi, default: 0 as Byte));
				pi++;
			}
			return;
		}
		local List of Float is bufA: [];
		local List of Float is bufB: [];
		local Int is bi: 0;
		while { bi + 1 < nBytes } {
			local Int is lo: (inPcm:get(index: bi, default: 0 as Byte) as Int) & 255;
			local Int is hi: (inPcm:get(index: bi + 1, default: 0 as Byte) as Int) & 255;
			local Int is s16: lo | (hi << 8);
			if { s16 >= 32768 } then { s16: s16 - 65536; }
			bufA:push(item: (s16 as Float) / 32768.0);
			bi: bi + 2;
		}
		local [AudioEffect] is list: audioStack:effects();
		local Int is ei: 0;
		while { ei < list:length() } {
			local AudioEffect is fx: list:get(index: ei);
			if { !fx:isBypassed() } then {
				bufB:clear();
				if { fx:preferDedicatedThread() } then {
					local Int is si: 0;
					local Boolean is ran: false;
					while { si < audioStages:length() && !ran } {
						if { audioStages:get(index: si):effect:effectName() == fx:effectName() } then {
							audioStages:get(index: si):process(inSamples: bufA, outSamples: bufB, sampleRate: sr, channels: ch);
							ran: true;
						}
						si++;
					}
					if { !ran } then { fx:process(inSamples: bufA, outSamples: bufB, sampleRate: sr, channels: ch); }
				} else {
					fx:process(inSamples: bufA, outSamples: bufB, sampleRate: sr, channels: ch);
				}
				local List of Float is tmp: bufA;
				bufA: bufB;
				bufB: tmp;
			}
			ei++;
		}
		local Int is fi: 0;
		while { fi < bufA:length() } {
			local Float is fv: bufA:get(index: fi, default: 0.0);
			if { fv > 1.0 } then { fv: 1.0; }
			if { fv < -1.0 } then { fv: -1.0; }
			local Int is iv: Math:toInt(value: fv * 32767.0);
			if { iv > 32767 } then { iv: 32767; }
			if { iv < -32768 } then { iv: -32768; }
			outPcm:push(item: (iv & 255) as Byte);
			outPcm:push(item: ((iv >> 8) & 255) as Byte);
			fi++;
		}
	}

	local Function is reversePcmFramesInPlace(List of Byte is buf, Int is bpf){
		if { bpf <= 0 || buf:length() < bpf * 2 } then { return; }
		local Int is nFrames: buf:length() / bpf;
		local Int is lo: 0;
		local Int is hi: nFrames - 1;
		while { lo < hi } {
			local Int is offLo: lo * bpf;
			local Int is offHi: hi * bpf;
			local Int is k: 0;
			while { k < bpf } {
				local Byte is a: buf:get(index: offLo + k, default: 0 as Byte);
				local Byte is b: buf:get(index: offHi + k, default: 0 as Byte);
				buf:set(index: offLo + k, item: b);
				buf:set(index: offHi + k, item: a);
				k++;
			}
			lo++;
			hi--;
		}
	}

	local Function is publishWorkCanvas(){
		presentMtx:lock();
		local PixelCanvas is tmp: presentCanvas;
		presentCanvas: workCanvas;
		workCanvas: tmp;
		presentRevision++;
		fpsCounter++;
		local Int is nowMs: Process:clockMs();
		local Int is elapsed: nowMs - fpsWindowStartMs;
		if { elapsed >= 500 } then {
			currentFpsVal: (fpsCounter * 1000) / elapsed;
			fpsCounter: 0;
			fpsWindowStartMs: nowMs;
		}
		presentMtx:unlock();
	}

	local Function is performSeekDemux(Int is targetMs, Int is gen, Boolean is rev){
		stream:seek(posMs: targetMs);
		audioStack:reset();
		local Int is landedMs: targetMs;
		if { hasVideoSurface } then {
			local PixelCanvas is seekBuf: PixelCanvas:EMPTY;
			mtx:withLock(body: local Function(){ seekBuf: borrowCanvas(); });
			local Int is vSkip: 0;
			local Boolean is gotV: false;
			while { vSkip < 180 } {
				local Int is vr: stream:readVideoFrame(dstCanvas: seekBuf);
				if { vr != 1 } then {
					vSkip: 180;
				} else {
					gotV: true;
					vSkip++;
					if { stream:lastVideoPtsMs >= targetMs - 40 } then {
						vSkip: 180;
					}
				}
			}
			mtx:withLock(body: local Function(){
				if { gotV && generation == gen && !closing } then {
					landedMs: stream:lastVideoPtsMs;
					copyCanvas(src: seekBuf, dst: rawPausedCanvas);
					imageDirty: true;
				}
				recycleCanvas(c: seekBuf);
			});
		}
		if { stream:hasAudio && !rev } then {
			local List of Byte is discard: (byteMode: true);
			local Int is aSkip: 0;
			while { aSkip < 200 } {
				local Int is an: stream:readAudioPcm(outPcm: discard, maxBytes: 16384);
				if { an <= 0 } then {
					aSkip: 200;
				} else {
					aSkip++;
					if { stream:lastAudioPtsMs >= landedMs - 40 } then {
						aSkip: 200;
					}
				}
			}
			if { !hasVideoSurface && stream:lastAudioPtsMs > 0 } then {
				landedMs: stream:lastAudioPtsMs;
			}
		}
		mtx:lock();
		if { generation == gen } then {
			anchorClockLocked(posMs: landedMs as Float);
			revWinCursorMs: landedMs;
		}
		Thread:condBroadcast(cond: cvAudio);
		Thread:condBroadcast(cond: cvVideo);
		mtx:unlock();
	}

	local Function is demuxReverseAudio(Int is startMs, Int is endMs, Int is sr, Int is bpf, List of Byte is revPcm){
		local List of Byte is tmpA: (byteMode: true);
		local Int is targetBytes: (((endMs - startMs) * sr) / 1000) * bpf;
		if { targetBytes < bpf } then { targetBytes: bpf; }
		local Int is aGuard: 0;
		local Boolean is primed: false;
		while { aGuard < 250 && !primed } {
			local Int is sn: stream:readAudioPcm(outPcm: tmpA, maxBytes: 16384);
			if { sn <= 0 } then { aGuard: 250; } else {
				aGuard++;
				if { stream:lastAudioPtsMs >= startMs - 20 } then { primed: true; }
			}
		}
		if { primed } then {
			local Int is pi: 0;
			while { pi < tmpA:length() && revPcm:length() < targetBytes } {
				revPcm:push(item: tmpA:get(index: pi, default: 0 as Byte));
				pi++;
			}
			local Boolean is aDone: false;
			while { revPcm:length() < targetBytes && !aDone } {
				local Int is an: stream:readAudioPcm(outPcm: tmpA, maxBytes: 16384);
				if { an <= 0 } then { aDone: true; } else {
					local Int is bi: 0;
					while { bi < an && revPcm:length() < targetBytes } {
						revPcm:push(item: tmpA:get(index: bi, default: 0 as Byte));
						bi++;
					}
				}
			}
		}
		local Int is aligned: (revPcm:length() / bpf) * bpf;
		while { revPcm:length() > aligned } { revPcm:pop(); }
		reversePcmFramesInPlace(buf: revPcm, bpf: bpf);
	}

	local Function is demuxReverseWindow(Int is endMs, Int is gen){
		if { endMs <= 0 } then {
			mtx:withLock(body: local Function(){
				if { generation == gen } then {
					audioEof: true;
					videoEof: true;
					Thread:condBroadcast(cond: cvAudio);
					Thread:condBroadcast(cond: cvVideo);
				}
			});
			return;
		}
		local Int is winMs: requiredCacheMs();
		if { winMs < 600 } then { winMs: 600; }
		local Int is startMs: if({ endMs > winMs }, { endMs - winMs }, { 0 });
		if { !stream:seek(posMs: startMs) } then {
			mtx:withLock(body: local Function(){
				if { generation == gen } then { audioEof: true; videoEof: true; }
			});
			return;
		}

		local Boolean is atEndBoundary: stream:durationMs > 0 && endMs >= stream:durationMs - 20;
		local [MediaCachedFrame] is vBatch: [];
		if { hasVideoSurface } then {
			local Int is guard: 0;
			local Boolean is vDone: false;
			while { guard < 900 && vBatch:length() < 160 && !vDone } {
				local PixelCanvas is c: PixelCanvas:EMPTY;
				mtx:withLock(body: local Function(){ c: borrowCanvas(); });
				local Int is vr: stream:readVideoFrame(dstCanvas: c);
				if { vr != 1 } then {
					mtx:withLock(body: local Function(){ recycleCanvas(c: c); });
					vDone: true;
				} else {
					guard++;
					local Int is pts: stream:lastVideoPtsMs;
					local Boolean is inUpper: if({ atEndBoundary }, { pts <= endMs + 40 }, { pts < endMs });
					if { pts >= startMs && inUpper } then {
						vBatch:push(item: MediaCachedFrame(canvas: c, ptsMs: pts, gen: gen));
					} else {
						mtx:withLock(body: local Function(){ recycleCanvas(c: c); });
						if { !inUpper } then { vDone: true; }
					}
				}
			}
		}

		local List of Byte is revPcm: (byteMode: true);
		local Int is sr: if({ stream:sampleRate > 0 }, { stream:sampleRate }, { 44100 });
		local Int is ch: if({ stream:channels > 0 }, { stream:channels }, { 2 });
		local Int is bpf: ch * 2;
		if { stream:hasAudio } then {
			demuxReverseAudio(startMs: startMs, endMs: endMs, sr: sr, bpf: bpf, revPcm: revPcm);
		}

		mtx:withLock(body: local Function(){
			if { generation != gen || closing } then {
				local Int is ri: 0;
				while { ri < vBatch:length() } {
					recycleCanvas(c: vBatch:get(index: ri):canvas);
					ri++;
				}
			} else {
				local Int is tailPts: if({ videoQueueLenLocked() > 0 }, {
					videoQueue:get(index: videoQueue:length() - 1):ptsMs
				}, {
					2147483647
				});
				local Int is vi: vBatch:length() - 1;
				while { vi >= 0 } {
					local MediaCachedFrame is mf: vBatch:get(index: vi);
					if { mf:ptsMs < tailPts } then {
						videoQueue:push(item: mf);
						tailPts: mf:ptsMs;
					} else {
						recycleCanvas(c: mf:canvas);
					}
					vi--;
				}
				local Int is off: 0;
				local Int is totalLen: revPcm:length();
				local Int is bps: sr * bpf;
				while { off < totalLen } {
					local Int is take: if({ totalLen - off > 8192 }, { 8192 }, { totalLen - off });
					local MediaCachedAudio is chunk: (ptsMs: endMs - (off * 1000) / bps, gen: gen);
					local Int is ci: 0;
					while { ci < take } {
						chunk:pcm:push(item: revPcm:get(index: off + ci, default: 0 as Byte));
						ci++;
					}
					audioQueue:push(item: chunk);
					off: off + take;
				}
				revWinCursorMs: startMs;
				if { startMs <= 0 } then {
					audioEof: true;
					videoEof: true;
				}
				Thread:condBroadcast(cond: cvAudio);
				Thread:condBroadcast(cond: cvVideo);
			}
		});
	}

	local Function is demuxForwardStep(Int is gen, Boolean is needAudio, Boolean is needVideo){
		if { needAudio && stream:hasAudio && !audioEof } then {
			local MediaCachedAudio is chunk: (gen: gen);
			local Int is n: stream:readAudioPcm(outPcm: chunk:pcm, maxBytes: 16384);
			mtx:lock();
			if { generation == gen && !closing } then {
				if { n > 0 } then {
					chunk:ptsMs: stream:lastAudioPtsMs;
					audioQueue:push(item: chunk);
					Thread:condSignal(cond: cvAudio);
				} else {
					audioEof: true;
					Thread:condBroadcast(cond: cvAudio);
				}
			}
			mtx:unlock();
		}
		if { needVideo && hasVideoSurface && !videoEof } then {
			mtx:lock();
			local PixelCanvas is c: borrowCanvas();
			mtx:unlock();
			local Int is vr: stream:readVideoFrame(dstCanvas: c);
			mtx:lock();
			if { generation == gen && !closing && vr == 1 } then {
				videoQueue:push(item: MediaCachedFrame(canvas: c, ptsMs: stream:lastVideoPtsMs, gen: gen));
				Thread:condSignal(cond: cvVideo);
			} else {
				recycleCanvas(c: c);
				if { generation == gen && vr <= 0 } then {
					videoEof: true;
					Thread:condBroadcast(cond: cvVideo);
				}
			}
			mtx:unlock();
		}
	}

	local Function is demuxLoop(){
		local Boolean is alive: true;
		while { alive } {
			local Int is action: 0;
			local Int is tMs: 0;
			local Int is endMs: 0;
			local Int is g: 0;
			local Boolean is rev: false;
			local Boolean is needA: false;
			local Boolean is needV: false;
			mtx:withLock(body: local Function(){
				rev: speedEffect:isReverse();
				local Int is maxV: if({ rev }, { 40 }, { 12 });
				needA: stream:hasAudio && !audioEof && audioQueueLenLocked() < 12;
				needV: hasVideoSurface && !videoEof && videoQueueLenLocked() < maxV;
				local Boolean is needRevWin: rev && (!audioEof || !videoEof) &&
					((stream:hasAudio && audioQueueLenLocked() < 8) || (hasVideoSurface && videoQueueLenLocked() < 18));
				while { !closing && !seekPending && (!playing || (!rev && !needA && !needV) || (rev && !needRevWin)) } {
					Thread:condWait(cond: cvDemux, mutex: mtx:rawHandle());
					rev: speedEffect:isReverse();
					maxV: if({ rev }, { 40 }, { 12 });
					needA: stream:hasAudio && !audioEof && audioQueueLenLocked() < 12;
					needV: hasVideoSurface && !videoEof && videoQueueLenLocked() < maxV;
					needRevWin: rev && (!audioEof || !videoEof) &&
						((stream:hasAudio && audioQueueLenLocked() < 8) || (hasVideoSurface && videoQueueLenLocked() < 18));
				}
				if { closing } then {
					alive: false;
				} else if { seekPending } then {
					action: 1;
					tMs: seekTargetMs;
					g: generation;
					seekPending: false;
				} else if { rev } then {
					action: 2;
					endMs: revWinCursorMs;
					g: generation;
				} else {
					action: 3;
					g: generation;
				}
			});
			if { action == 1 } then {
				performSeekDemux(targetMs: tMs, gen: g, rev: rev);
			} else if { action == 2 } then {
				demuxReverseWindow(endMs: endMs, gen: g);
			} else if { action == 3 } then {
				demuxForwardStep(gen: g, needAudio: needA, needVideo: needV);
			}
		}
		mtx:withLock(body: local Function(){
			demuxExited: true;
			Thread:condBroadcast(cond: cvStop);
		});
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

	local Function is audioLoop(){
		local List of Byte is fxOut: (byteMode: true);
		local Boolean is alive: true;
		while { alive } {
			local Boolean is hasChunk: false;
			local MediaCachedAudio is chunk: ();
			local Int is g: 0;
			local Int is sr: 44100;
			local Int is ch: 2;
			mtx:withLock(body: local Function(){
				local Boolean is waitedForBuf: false;
				while { !closing && (!playing || !stream:hasAudio || speedEffect:isPausedSpeed() ||
					(audioQueueLenLocked() == 0 && !audioEof)) } {
					if { playing && audioQueueLenLocked() == 0 && !audioEof } then { waitedForBuf: true; }
					Thread:condWait(cond: cvAudio, mutex: mtx:rawHandle());
				}
				if { closing } then {
					alive: false;
				} else if { audioQueueLenLocked() == 0 && audioEof } then {
					atEof: true;
					playing: false;
					Thread:condBroadcast(cond: cvVideo);
				} else {
					chunk: popAudioLocked();
					if { waitedForBuf } then {
						anchorClockLocked(posMs: chunk:ptsMs as Float);
					}
					g: generation;
					sr: if({ stream:sampleRate > 0 }, { stream:sampleRate }, { 44100 });
					ch: if({ stream:channels > 0 }, { stream:channels }, { 2 });
					hasChunk: true;
					Thread:condSignal(cond: cvDemux);
				}
			});
			if { hasChunk && chunk:gen == g } then {
				ensureAudioOpen();
				applyAudioEffectsPcm16(inPcm: chunk:pcm, outPcm: fxOut, sr: sr, ch: ch);
				if { fxOut:length() > 0 && hasAudioDev } then {
					audioDev:write(samples: fxOut) as Void;
				}
				mtx:withLock(body: local Function(){
					if { generation == g && playing } then {
						local Float is livePos: computeLiveMediaPosLocked();
						local Float is drift: livePos - (chunk:ptsMs as Float);
						if { drift < 0.0 } then { drift: -drift; }
						if { drift > 80.0 } then {
							anchorClockLocked(posMs: chunk:ptsMs as Float);
						}
					}
				});
			}
		}
		if { hasAudioDev } then {
			audioDev:close();
			hasAudioDev: false;
		}
		mtx:withLock(body: local Function(){
			audioExited: true;
			Thread:condBroadcast(cond: cvStop);
		});
	}

	local Function is videoLoop(){
		local Boolean is alive: true;
		while { alive } {
			local Int is mode: 0;
			local Int is pts0: 0;
			local Int is pts1: 0;
			local Float is targetPts: 0.0;
			local Int is sleepMs: 16;
			mtx:withLock(body: local Function(){
				while { !closing && !imageDirty && (!playing || !hasVideoSurface || speedEffect:isPausedSpeed()) } {
					Thread:condWait(cond: cvVideo, mutex: mtx:rawHandle());
				}
				if { closing } then {
					alive: false;
				} else if { imageDirty && !playing } then {
					imageDirty: false;
					mode: 1;
				} else {
					local Boolean is rev: speedEffect:isReverse();
					local Float is livePos: computeLiveMediaPosLocked();
					local Int is latMs: audioStack:totalLatencyMs();
					targetPts: if({ rev }, { livePos + (latMs as Float) }, { livePos - (latMs as Float) });
					if { targetPts < 0.0 } then { targetPts: 0.0; }

					if { rev } then {
						while { videoQueueLenLocked() > 2 && (videoQueue:get(index: videoHead + 1):ptsMs as Float) >= targetPts } {
							dropFrontVideoLocked();
						}
					} else {
						while { videoQueueLenLocked() > 2 && (videoQueue:get(index: videoHead + 1):ptsMs as Float) <= targetPts } {
							dropFrontVideoLocked();
						}
					}

					local Boolean is vFinished: videoQueueLenLocked() == 0 && videoEof && !stream:hasAudio;
					sleepMs: 1000 / targetVideoFps();
					if { sleepMs < 4 } then { sleepMs: 4; }
					imageDirty: false;

					if { vFinished || (rev && livePos <= 0.0 && !stream:hasAudio) } then {
						atEof: true;
						playing: false;
					} else if { videoQueueLenLocked() >= 1 } then {
						local MediaCachedFrame is f0: videoQueue:get(index: videoHead);
						local MediaCachedFrame is f1: if({ videoQueueLenLocked() > 1 }, { videoQueue:get(index: videoHead + 1) }, { f0 });
						pts0: f0:ptsMs;
						pts1: f1:ptsMs;
						local Int is g: generation;
						if { cachedPairGen != g || cachedPrevPts != pts0 || cachedNextPts != pts1 } then {
							copyCanvas(src: f0:canvas, dst: interpPrevCanvas);
							copyCanvas(src: f1:canvas, dst: interpNextCanvas);
							copyCanvas(src: f0:canvas, dst: rawPausedCanvas);
							cachedPairGen: g;
							cachedPrevPts: pts0;
							cachedNextPts: pts1;
						}
						Thread:condSignal(cond: cvDemux);
						mode: 2;
					} else {
						# Freeze clock progression while waiting for demux refill so video never skips past underrun.
						if { !stream:hasAudio && !videoEof } then {
							clockAnchorWallMs: Process:clockMs();
						}
						Thread:condSignal(cond: cvDemux);
						mode: 3;
					}
				}
			});
			if { mode == 1 } then {
				if { hasVideoSurface } then {
					copyCanvas(src: rawPausedCanvas, dst: workCanvas);
					applySpatialEffects(canvas: workCanvas);
					publishWorkCanvas();
				}
			} else if { mode == 2 } then {
				local Int is frameStartMs: Process:clockMs();
				local Boolean is appliedVideoFx: false;
				local Int is vi: 0;
				while { vi < videoEffects:length() } {
					local VideoEffect is vfx: videoEffects:get(index: vi);
					if { !vfx:isBypassed() } then {
						vfx:applyFrame(
							prevFrame: interpPrevCanvas, nextFrame: interpNextCanvas,
							prevPtsMs: pts0, nextPtsMs: pts1,
							targetPtsMs: targetPts, outFrame: workCanvas
						);
						appliedVideoFx: true;
					}
					vi++;
				}
				if { !appliedVideoFx } then {
					copyCanvas(src: interpPrevCanvas, dst: workCanvas);
				}
				applySpatialEffects(canvas: workCanvas);
				publishWorkCanvas();
				local Int is remMs: sleepMs - (Process:clockMs() - frameStartMs);
				if { remMs > 0 } then {
					Time:sleepMs(ms: remMs);
				}
			} else if { mode == 3 } then {
				Time:sleepMs(ms: 8);
			}
		}
		mtx:withLock(body: local Function(){
			videoExited: true;
			Thread:condBroadcast(cond: cvStop);
		});
	}

	## Stops all worker threads and dedicated effect stages, then disposes cached surfaces.
	Function is close(){
		mtx:lock();
		closing: true;
		playing: false;
		Thread:condBroadcast(cond: cvDemux);
		Thread:condBroadcast(cond: cvAudio);
		Thread:condBroadcast(cond: cvVideo);
		while { !demuxExited || !audioExited || !videoExited } {
			Thread:condWait(cond: cvStop, mutex: mtx:rawHandle());
		}
		clearQueuesLocked();
		local Int is pi: 0;
		while { pi < framePool:length() } {
			framePool:get(index: pi):dispose();
			pi++;
		}
		framePool: [];
		mtx:unlock();

		local Int is ai: 0;
		while { ai < audioStages:length() } {
			audioStages:get(index: ai):stop();
			ai++;
		}
		local Int is ii: 0;
		while { ii < imageStages:length() } {
			imageStages:get(index: ii):stop();
			ii++;
		}

		presentMtx:lock();
		rawPausedCanvas:dispose();
		rawPausedCanvas: PixelCanvas:EMPTY;
		interpPrevCanvas:dispose();
		interpPrevCanvas: PixelCanvas:EMPTY;
		interpNextCanvas:dispose();
		interpNextCanvas: PixelCanvas:EMPTY;
		workCanvas:dispose();
		workCanvas: PixelCanvas:EMPTY;
		presentCanvas:dispose();
		presentCanvas: PixelCanvas:EMPTY;
		hasVideoSurface: false;
		presentMtx:unlock();

		stream:close();
	}

	replace Function is destroy(){
		:close();
		if { cvDemux != 0 } then { Thread:condDestroy(handle: cvDemux); cvDemux: 0; }
		if { cvAudio != 0 } then { Thread:condDestroy(handle: cvAudio); cvAudio: 0; }
		if { cvVideo != 0 } then { Thread:condDestroy(handle: cvVideo); cvVideo: 0; }
		if { cvStop != 0 } then { Thread:condDestroy(handle: cvStop); cvStop: 0; }
	}
}
