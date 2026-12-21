#! Package base:media
#! Headless dummy [MediaBackend] that logs operations to stdout for development and testing
#! without native media libraries.

Class of MediaBackend is HeadlessMediaBackend{
	replace [String] is namespace: ['base', 'media'];

	merge [[String]] is using: [
		['base', 'fabric', PixelCanvas],
		['base', 'media', [
			MediaAudioChunk, MediaBackend, MediaCapabilities, MediaCodecKind,
			MediaDecodedImage, MediaFrameStatus, MediaStreamInfo, MediaVideoResult
		]],
		['base', 'struct', List],
		['base', 'sys', as Output()]
	];

	local Function of String is kindLabel(MediaCodecKind is kind){
		if { kind == MediaCodecKind:IMAGE } then { return 'image'; }
		if { kind == MediaCodecKind:AUDIO } then { return 'audio'; }
		return 'video';
	}

	replace Function of String is backendName(){
		return 'headless';
	}

	replace Function of [String] is listCodecs(MediaCodecKind is kind){
		Output:line("[media:headless] listCodecs(kind: {{kindLabel(kind: kind)}})");
		return [];
	}

	replace Function of MediaCapabilities is probeFile(String is path){
		Output:line("[media:headless] probeFile(path: '{{path}}')");
		return MediaCapabilities();
	}

	replace Function of MediaDecodedImage is decodeImage(String is path){
		Output:line("[media:headless] decodeImage(path: '{{path}}')");
		return MediaDecodedImage();
	}

	replace Function of MediaStreamInfo is streamOpen(String is path){
		Output:line("[media:headless] streamOpen(path: '{{path}}')");
		return MediaStreamInfo();
	}

	replace Function of Boolean is streamSeek(Int is handle, Int is posMs){
		Output:line("[media:headless] streamSeek(handle: {{handle}}, posMs: {{posMs}})");
		return false;
	}

	replace Function of MediaAudioChunk is streamReadAudio(Int is handle, List of Byte is outPcm, Int is maxBytes){
		Output:line("[media:headless] streamReadAudio(handle: {{handle}}, maxBytes: {{maxBytes}})");
		return MediaAudioChunk(bytesRead: 0, ptsMs: 0);
	}

	replace Function of MediaVideoResult is streamReadVideo(Int is handle, PixelCanvas is dstCanvas){
		Output:line("[media:headless] streamReadVideo(handle: {{handle}}, dstW: {{dstCanvas:width}}, dstH: {{dstCanvas:height}})");
		return MediaVideoResult(status: MediaFrameStatus:EOF, ptsMs: 0);
	}

	replace Function is streamClose(Int is handle){
		Output:line("[media:headless] streamClose(handle: {{handle}})");
	}
}
