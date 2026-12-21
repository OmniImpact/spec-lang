#! Package base:media
#! Typed file decoding capabilities returned by [MediaBackend:probeFile].

Class is MediaCapabilities{
	replace [String] is namespace: ['base', 'media'];

	Boolean is image: false;
	Boolean is audio: false;
	Boolean is video: false;

	## Returns `true` when at least one media kind is supported.
	Function of Boolean is isSupported(){
		return image || audio || video;
	}
}
