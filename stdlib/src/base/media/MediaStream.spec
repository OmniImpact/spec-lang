#! Package base:media
#! Audio/video decoding stream backed by a registered [MediaBackend] (`miniaudio` or `ffmpeg`).

Class is MediaStream{
	replace [String] is namespace: ['base', 'media'];

	merge [[String]] is using: [
		['base', 'struct', List],
		['base', 'fabric', PixelCanvas],
		['base', 'media', [MediaAudioChunk, MediaFrameStatus, MediaRegistry, MediaStreamInfo, MediaVideoResult]]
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

	## Opens [path] using backend [lib] (`'miniaudio'` or `'ffmpeg'`).
	held Function of MediaStream is open(String is lib, String is path, String is appName: 'specmedia'){
		local MediaStream is s: ();
		local MediaStreamInfo is info: MediaRegistry:shared:streamOpen(lib: lib, path: path, appName: appName);
		if { !info:isValid() } then { return s; }
		s:lib: lib;
		s:handle: info:handle;
		s:hasAudio: info:hasAudio;
		s:hasVideo: info:hasVideo;
		s:hwAccel: info:hwAccel;
		s:sampleRate: info:sampleRate;
		s:channels: info:channels;
		s:width: info:width;
		s:height: info:height;
		s:durationMs: info:durationMs;
		return s;
	}

	## Returns `true` when the stream is open.
	Function of Boolean is isOpen(){
		return handle != 0;
	}

	## Seeks to [posMs] milliseconds.
	Function of Boolean is seek(Int is posMs){
		if { handle == 0 } then { return false; }
		local Boolean is ok: MediaRegistry:shared:streamSeek(lib: lib, handle: handle, posMs: posMs);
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
		local MediaAudioChunk is chunk: MediaRegistry:shared:streamReadAudio(
			lib: lib, handle: handle, outPcm: outPcm, maxBytes: maxBytes
		);
		if { chunk:bytesRead > 0 } then {
			lastAudioPtsMs: chunk:ptsMs;
		}
		return chunk:bytesRead;
	}

	## Reads the next video frame into [dstCanvas] (ARGB32); returns `1` on frame, `0` on EOF, `-1` on error.
	Function of Int is readVideoFrame(PixelCanvas is dstCanvas){
		if { handle == 0 || !hasVideo || dstCanvas:pixelsAddr() == 0 } then { return -1; }
		local MediaVideoResult is res: MediaRegistry:shared:streamReadVideo(
			lib: lib, handle: handle, dstCanvas: dstCanvas
		);
		if { res:status == MediaFrameStatus:FRAME } then {
			lastVideoPtsMs: res:ptsMs;
			return 1;
		}
		if { res:status == MediaFrameStatus:EOF } then {
			return 0;
		}
		return -1;
	}

	## Closes the stream and releases backend resources.
	Function is close(){
		if { handle != 0 } then {
			MediaRegistry:shared:streamClose(lib: lib, handle: handle);
			handle: 0;
		}
	}
}
