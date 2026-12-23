#! Package base:media
#! Opened audio/video stream metadata returned by a [MediaBackend].

Class is MediaStreamInfo{
	replace [String] is namespace: ['base', 'media'];

	Int is handle: 0;
	Boolean is hasAudio: false;
	Boolean is hasVideo: false;
	Boolean is hwAccel: false;
	Int is sampleRate: 44100;
	Int is channels: 2;
	Int is width: 0;
	Int is height: 0;
	Int is durationMs: 0;

	## Returns `true` when [handle] is non-zero.
	Function of Boolean is isValid(){
		return handle != 0;
	}
}
