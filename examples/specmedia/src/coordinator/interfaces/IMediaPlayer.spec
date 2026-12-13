#! Package specmedia:coordinator:interfaces
#! Playback controller contract consumed by [SpecMediaView] and [MediaVideoScrap].

## Interface for an active audio/video stream playback controller.
Interface is IMediaPlayer{
	replace [String] is namespace: ['specmedia', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['base', 'signal', [FloatEmitter, TextEmitter]],
		['base', 'fabric', PixelCanvas]
	];

	## Copies the latest decoded video frame into [dst] (reallocating if dimensions changed),
	## returning the resulting [PixelCanvas] (or [dst] unchanged if unavailable).
	Function of PixelCanvas is copyVideoFrame(PixelCanvas is dst);

	## Returns `true` while playback is active.
	Function of Boolean is isPlaying();

	## Registers [fn] to be invoked when a frame or state change requires repaint.
	Function is setOnInvalidate(Function() is fn);

	## Emits total media duration in seconds.
	Function of FloatEmitter is durationSecEm();

	## Emits current playback position in seconds.
	Function of FloatEmitter is positionSecEm();

	## Emits formatted `MM:SS / MM:SS` playback time text.
	Function of TextEmitter is timeTextEm();

	## Emits the play/pause button label.
	Function of TextEmitter is playLabelEm();

	## Emits the hardware acceleration status text.
	Function of TextEmitter is hwAccelTextEm();

	## Emits the current measured video FPS text.
	Function of TextEmitter is fpsTextEm();

	## Toggles play/pause state.
	Function is togglePlay();

	## Seeks playback to [sec] seconds.
	Function is seekSeconds(Float is sec);

	## Advances playback by one tick while playing.
	Function is tick();

	## Stops playback and closes native stream, audio device, and frame canvas resources.
	Function is close();
}

## Null-object [IMediaPlayer] implementation for tabs without active playback.
Class of IMediaPlayer is NoOpMediaPlayer{
	replace [String] is namespace: ['specmedia', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['specmedia', 'coordinator', 'interfaces', IMediaPlayer]
	];

	local FloatEmitter is zeroFloat: (initial: 0.0);
	local TextEmitter is emptyText: (initial: '');

	replace Function of PixelCanvas is copyVideoFrame(PixelCanvas is dst){ return dst; }
	replace Function of Boolean is isPlaying(){ return false; }
	replace Function is setOnInvalidate(Function() is fn){}
	replace Function of FloatEmitter is durationSecEm(){ return zeroFloat; }
	replace Function of FloatEmitter is positionSecEm(){ return zeroFloat; }
	replace Function of TextEmitter is timeTextEm(){ return emptyText; }
	replace Function of TextEmitter is playLabelEm(){ return emptyText; }
	replace Function of TextEmitter is hwAccelTextEm(){ return emptyText; }
	replace Function of TextEmitter is fpsTextEm(){ return emptyText; }
	replace Function is togglePlay(){}
	replace Function is seekSeconds(Float is sec){}
	replace Function is tick(){}
	replace Function is close(){}
}
