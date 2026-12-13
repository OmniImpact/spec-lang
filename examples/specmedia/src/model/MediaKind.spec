#! Package specmedia:model
#! Media decoder tab kind for [MediaTabEntry].

## Supported decoder tab kinds in SpecMedia.
Enum is MediaKind{
	replace [String] is namespace: ['specmedia', 'model'];

	IMAGE,
	VIDEO,
	AUDIO
}
