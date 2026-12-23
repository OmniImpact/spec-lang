#! Package base:media
#! Result of reading a decoded video frame into a [PixelCanvas].

Class is MediaVideoResult{
	replace [String] is namespace: ['base', 'media'];

	merge [[String]] is using: [
		['base', 'media', MediaFrameStatus]
	];

	MediaFrameStatus is status: MediaFrameStatus:ERROR;
	Int is ptsMs: 0;
}
