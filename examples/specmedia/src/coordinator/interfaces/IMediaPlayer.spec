#! Package specmedia:coordinator:interfaces
#! Playback controller contract consumed by [SpecMediaView] and [MediaVideoScrap].

## Interface for an active audio/video stream playback controller.
Interface is IMediaPlayer{
	replace [String] is namespace: ['specmedia', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['base', 'signal', [FloatEmitter, IntEmitter, TextEmitter]],
		['base', 'fabric', PixelCanvas]
	];

	## Invokes [fn] with the active decoded video frame while holding the player lock.
	## Note: [PixelCanvas] is retained here because [base:media:MediaStream:readVideoFrame] decodes directly into it.
	Function is withVideoFrame(Function(PixelCanvas) is fn);

	## Returns `true` while playback is active.
	Function of Boolean is isPlaying();

	## Emits an incrementing revision counter when a frame or playback state change requires repaint.
	Function of IntEmitter is frameRevision();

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

	## Steps one animation tick and returns `true` while playback or frame updates are active.
	Function of Boolean is stepFrame();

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
	local IntEmitter is zeroInt: (initial: 0);
	local TextEmitter is emptyText: (initial: '');

	replace Function is withVideoFrame(Function(PixelCanvas) is fn){}
	replace Function of Boolean is isPlaying(){ return false; }
	replace Function of IntEmitter is frameRevision(){ return zeroInt; }
	replace Function of FloatEmitter is durationSecEm(){ return zeroFloat; }
	replace Function of FloatEmitter is positionSecEm(){ return zeroFloat; }
	replace Function of TextEmitter is timeTextEm(){ return emptyText; }
	replace Function of TextEmitter is playLabelEm(){ return emptyText; }
	replace Function of TextEmitter is hwAccelTextEm(){ return emptyText; }
	replace Function of TextEmitter is fpsTextEm(){ return emptyText; }
	replace Function is togglePlay(){}
	replace Function is seekSeconds(Float is sec){}
	replace Function is tick(){}
	replace Function of Boolean is stepFrame(){ return false; }
	replace Function is close(){}
}
