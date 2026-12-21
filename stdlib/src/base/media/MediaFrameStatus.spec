#! Package base:media
#! Video frame read status returned by [MediaBackend:streamReadVideo].

Enum is MediaFrameStatus{
	replace [String] is namespace: ['base', 'media'];

	FRAME,
	EOF,
	ERROR
}
