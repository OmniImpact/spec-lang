#! Package base:media
#! Media codec category for [MediaBackend] capability and codec queries.

Enum is MediaCodecKind{
	replace [String] is namespace: ['base', 'media'];

	IMAGE,
	AUDIO,
	VIDEO
}
