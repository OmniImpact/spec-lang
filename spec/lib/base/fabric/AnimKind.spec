#! Package base:fabric
#! Standard animation channel kinds supported by [AnimState] and [SewNode].

Enum of Int is AnimKind{
	replace [String] is namespace: ['base', 'fabric'];

	SLIDE: 0,
	SCALE: 1,
	SCALE_H: 2,
	SCALE_V: 3,
	OPACITY: 4,
	BRIGHTNESS: 5,
	SATURATION: 6
}
