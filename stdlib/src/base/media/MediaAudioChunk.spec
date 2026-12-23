#! Package base:media
#! Result of reading an audio PCM chunk from a [MediaBackend].

Class is MediaAudioChunk{
	replace [String] is namespace: ['base', 'media'];

	## Positive byte count read, `0` on end-of-stream, or `-1` on error.
	Int is bytesRead: -1;
	Int is ptsMs: 0;
}
