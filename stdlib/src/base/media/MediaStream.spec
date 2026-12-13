#! Package base:media
#! Audio/video decoding stream backed by an opt-in third-party library (`miniaudio` or `ffmpeg`).

Class is MediaStream{
	replace [String] is namespace: ['base', 'media'];

	merge [[String]] is using: [
		['base', 'struct', [Array, List]],
		['base', 'sys', [MediaPal, as Mem()]],
		['base', 'fabric', PixelCanvas],
		['base', 'media', MediaRegistry]
	];

	String is lib: '';
	Int is handle: 0;
	Boolean is hasAudio: false;
	Boolean is hasVideo: false;
	Boolean is hwAccel: false;
	Int is sampleRate: 44100;
	Int is channels: 2;
	Int is width: 0;
	Int is height: 0;
	Int is durationMs: 0;
	Int is lastAudioPtsMs: 0;
	Int is lastVideoPtsMs: 0;

	local Int is pcmScratch: 0;
	local Int is pcmScratchCap: 0;
	local Int is ptsScratch: 0;

	## Opens [path] using backend [lib] (`'miniaudio'` or `'ffmpeg'`).
	held Function of MediaStream is open(String is lib, String is path, String is appName: 'specmedia'){
		MediaRegistry:shared:ensureBundledLibsExtracted(appName: appName);
		local MediaStream is s: ();
		local Array of Int is info: MediaPal():streamOpen(lib: lib, path: path);
		if { info:length() < 8 } then { return s; }
		s:lib: lib;
		s:handle: info:get(index: 0);
		s:hasAudio: info:get(index: 1) != 0;
		s:hasVideo: info:get(index: 2) != 0;
		s:hwAccel: (info:get(index: 2) & 2) != 0;
		s:sampleRate: info:get(index: 3);
		s:channels: info:get(index: 4);
		s:width: info:get(index: 5);
		s:height: info:get(index: 6);
		s:durationMs: info:get(index: 7);
		s:ptsScratch: Mem:alloc(bytes: 8);
		return s;
	}

	## Returns `true` when the stream is open.
	Function of Boolean is isOpen(){
		return handle != 0;
	}

	## Seeks to [posMs] milliseconds.
	Function of Boolean is seek(Int is posMs){
		if { handle == 0 } then { return false; }
		local Boolean is ok: MediaPal():streamSeek(lib: lib, handle: handle, posMs: posMs);
		if { ok } then {
			lastAudioPtsMs: posMs;
			lastVideoPtsMs: posMs;
		}
		return ok;
	}

	## Reads up to [maxBytes] of S16LE PCM into [outPcm]; returns bytes read, `0` on EOF, or `-1` on error.
	Function of Int is readAudioPcm(List of Byte is outPcm, Int is maxBytes: 8192){
		outPcm:clear();
		if { handle == 0 || !hasAudio || maxBytes <= 0 } then { return -1; }
		if { pcmScratch == 0 || pcmScratchCap < maxBytes } then {
			if { pcmScratch != 0 } then { Mem:free(ptr: pcmScratch); }
			pcmScratch: Mem:alloc(bytes: maxBytes);
			pcmScratchCap: maxBytes;
		}
		if { pcmScratch == 0 } then { return -1; }
		if { ptsScratch != 0 } then { Mem:storeI64(ptr: ptsScratch, byteOffset: 0, val: 0); }
		local Int is n: MediaPal():streamReadAudio(
			lib: lib, handle: handle, pcmPtr: pcmScratch, maxBytes: maxBytes, ptsOutPtr: ptsScratch
		);
		if { ptsScratch != 0 && n > 0 } then {
			lastAudioPtsMs: Mem:loadI64(ptr: ptsScratch, byteOffset: 0);
		}
		if { n > 0 } then {
			local Int is i: 0;
			while { i < n } {
				outPcm:push(item: Mem:loadByte(ptr: pcmScratch, byteOffset: i) as Byte);
				i: i + 1;
			}
		}
		return n;
	}

	## Reads the next video frame into [dstCanvas] (ARGB32); returns `1` on frame, `0` on EOF, `-1` on error.
	Function of Int is readVideoFrame(PixelCanvas is dstCanvas){
		if { handle == 0 || !hasVideo || dstCanvas:pixelsAddr() == 0 } then { return -1; }
		if { ptsScratch != 0 } then { Mem:storeI64(ptr: ptsScratch, byteOffset: 0, val: 0); }
		local Int is res: MediaPal():streamReadVideo(
			lib: lib, handle: handle,
			argbPtr: dstCanvas:pixelsAddr(), w: dstCanvas:width, h: dstCanvas:height,
			ptsOutPtr: ptsScratch
		);
		if { ptsScratch != 0 && res > 0 } then {
			lastVideoPtsMs: Mem:loadI64(ptr: ptsScratch, byteOffset: 0);
		}
		return res;
	}

	## Closes the native stream and releases scratch buffers.
	Function is close(){
		if { handle != 0 } then {
			MediaPal():streamClose(lib: lib, handle: handle);
			handle: 0;
		}
		if { pcmScratch != 0 } then {
			Mem:free(ptr: pcmScratch);
			pcmScratch: 0;
			pcmScratchCap: 0;
		}
		if { ptsScratch != 0 } then {
			Mem:free(ptr: ptsScratch);
			ptsScratch: 0;
		}
	}
}
