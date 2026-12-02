#! Package base:suit
#! Blend mode used when compositing a [Material] background with its anchor material.

Enum is MaterialBlendMode{
	replace [String] is namespace: ['base', 'suit'];

	NONE,
	NORMAL,
	MULTIPLY,
	SCREEN,
	OVERLAY
}
