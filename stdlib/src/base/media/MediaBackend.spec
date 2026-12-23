#! Package base:media
#! Pure-Spec contract implemented by pluggable media decoding backends
#! (e.g. `pluginlib/stb_image`, `pluginlib/miniaudio`, `pluginlib/ffmpeg`,
#! or [HeadlessMediaBackend]).

Interface is MediaBackend{
	replace [String] is namespace: ['base', 'media'];

	merge [[String]] is using: [
		['base', 'fabric', PixelCanvas],
		['base', 'media', [
			MediaAudioChunk, MediaCapabilities, MediaCodecKind,
			MediaDecodedImage, MediaStreamInfo, MediaVideoResult
		]],
		['base', 'struct', List]
	];

	## Returns the unique name of this backend (e.g. `'stb_image'`, `'miniaudio'`, `'ffmpeg'`, `'headless'`).
	Function of String is backendName();

	## Returns supported codec names for [kind].
	Function of [String] is listCodecs(MediaCodecKind is kind);

	## Probes [path] and returns which media kinds this backend can decode.
	Function of MediaCapabilities is probeFile(String is path);

	## Decodes raster image [path] into an owned [PixelCanvas] wrapped in [MediaDecodedImage].
	Function of MediaDecodedImage is decodeImage(String is path);

	## Opens an audio/video stream at [path], returning [MediaStreamInfo].
	Function of MediaStreamInfo is streamOpen(String is path);

	## Seeks stream [handle] to [posMs] milliseconds.
	Function of Boolean is streamSeek(Int is handle, Int is posMs);

	## Appends up to [maxBytes] of S16LE PCM into [outPcm] and returns [MediaAudioChunk].
	Function of MediaAudioChunk is streamReadAudio(Int is handle, List of Byte is outPcm, Int is maxBytes);

	## Decodes the next ARGB32 video frame into [dstCanvas] and returns [MediaVideoResult].
	Function of MediaVideoResult is streamReadVideo(Int is handle, PixelCanvas is dstCanvas);

	## Closes stream [handle] and releases backend resources.
	Function is streamClose(Int is handle);
}
