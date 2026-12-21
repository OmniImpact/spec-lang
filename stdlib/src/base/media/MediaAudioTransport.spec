#! Package base:media
#! Stream transport over [MediaStream] supporting seamless forward reads and
#! chunked reverse PCM reading (via `seek` + in-place frame reversal).

Class is MediaAudioTransport{
	replace [String] is namespace: ['base', 'media'];

	merge [[String]] is using: [
		['base', 'media', MediaStream],
		['base', 'struct', List]
	];

	local List of Byte is revBuf: (byteMode: true);
	local Int is revOffset: 0;
	local Int is revCursorMs: 0;
	local Boolean is lastReverse: false;
	local List of Byte is tmpRead: (byteMode: true);

	## Resets reverse chunk buffers and syncs the reverse cursor to [posMs].
	Function is syncPosition(Int is posMs){
		revBuf:clear();
		revOffset: 0;
		revCursorMs: if({ posMs > 0 }, { posMs }, { 0 });
	}

	local Function is reverseFramesInPlace(List of Byte is buf, Int is bpf){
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

	local Function is refillReverseChunk(MediaStream is stream){
		revBuf:clear();
		revOffset: 0;
		if { revCursorMs <= 0 } then { return; }
		local Int is sr: if({ stream:sampleRate > 0 }, { stream:sampleRate }, { 44100 });
		local Int is ch: if({ stream:channels > 0 }, { stream:channels }, { 2 });
		local Int is bpf: ch * 2;
		local Int is chunkMs: 800;
		local Int is startMs: revCursorMs - chunkMs;
		if { startMs < 0 } then { startMs: 0; }
		local Int is durMs: revCursorMs - startMs;
		if { durMs <= 0 } then { return; }

		if { !stream:seek(posMs: startMs) } then {
			revCursorMs: 0;
			return;
		}
		# Keyframe-based containers (e.g. AVI/MP4 via FFmpeg) land at or before startMs;
		# discard audio frames prior to startMs so we reverse the true [startMs..revCursorMs] window.
		local Int is skipGuard: 0;
		local Boolean is primed: false;
		while { skipGuard < 250 && !primed } {
			local Int is sn: stream:readAudioPcm(outPcm: tmpRead, maxBytes: 16384);
			if { sn <= 0 } then {
				revCursorMs: 0;
				return;
			}
			skipGuard++;
			if { stream:lastAudioPtsMs >= startMs - 20 } then {
				primed: true;
			}
		}

		local Int is targetBytes: ((durMs * sr) / 1000) * bpf;
		if { targetBytes < bpf } then { targetBytes: bpf; }

		local Int is gathered: 0;
		if { primed && tmpRead:length() > 0 } then {
			local Int is pLen: tmpRead:length();
			local Int is takeFirst: if({ pLen > targetBytes }, { targetBytes }, { pLen });
			local Int is pi: 0;
			while { pi < takeFirst } {
				revBuf:push(item: tmpRead:get(index: pi, default: 0 as Byte));
				pi++;
			}
			gathered: takeFirst;
		}
		local Boolean is eof: false;
		while { gathered < targetBytes && !eof } {
			local Int is want: targetBytes - gathered;
			if { want > 16384 } then { want: 16384; }
			local Int is n: stream:readAudioPcm(outPcm: tmpRead, maxBytes: want);
			if { n <= 0 } then {
				eof: true;
			} else {
				local Int is takeN: if({ n > targetBytes - gathered }, { targetBytes - gathered }, { n });
				local Int is bi: 0;
				while { bi < takeN } {
					revBuf:push(item: tmpRead:get(index: bi, default: 0 as Byte));
					bi++;
				}
				gathered: gathered + takeN;
			}
		}
		local Int is aligned: (revBuf:length() / bpf) * bpf;
		while { revBuf:length() > aligned } {
			revBuf:pop();
		}
		reverseFramesInPlace(buf: revBuf, bpf: bpf);
		revCursorMs: startMs;
	}

	## Reads up to [maxBytes] of S16LE PCM into [outPcm], advancing forward or in reverse.
	## Returns bytes read (`>0`), `0` at start/end boundary, or `-1` on error.
	Function of Int is readPcm(
		MediaStream is stream,
		List of Byte is outPcm,
		Int is maxBytes,
		Boolean is reverse,
		Int is currentPosMs
	){
		outPcm:clear();
		if { !stream:isOpen() || !stream:hasAudio || maxBytes <= 0 } then { return -1; }
		if { reverse != lastReverse } then {
			lastReverse: reverse;
			syncPosition(posMs: currentPosMs);
			if { !reverse } then {
				stream:seek(posMs: currentPosMs);
			}
		}
		if { !reverse } then {
			return stream:readAudioPcm(outPcm: outPcm, maxBytes: maxBytes);
		}
		if { revOffset >= revBuf:length() } then {
			refillReverseChunk(stream: stream);
		}
		local Int is avail: revBuf:length() - revOffset;
		if { avail <= 0 } then { return 0; }
		local Int is take: if({ avail < maxBytes }, { avail }, { maxBytes });
		local Int is i: 0;
		while { i < take } {
			outPcm:push(item: revBuf:get(index: revOffset + i, default: 0 as Byte));
			i++;
		}
		revOffset: revOffset + take;
		return take;
	}
}
