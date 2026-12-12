#! Package base:wardrobe:canvas
#! Standard handle shapes and directional orientations for [CanvasOverlayPrimitives].

## Handle shape and orientation variants for embossed canvas overlay handles.
Enum is OverlayHandleKind{
	replace [String] is namespace: ['base', 'wardrobe', 'canvas'];

	SQUARE,
	CIRCLE,
	SPIKE,
	CORNER_TL,
	CORNER_TR,
	CORNER_BL,
	CORNER_BR,
	CORNER_T,
	CORNER_B,
	CORNER_L,
	CORNER_R,
	CURVE_TL,
	CURVE_TR,
	CURVE_BL,
	CURVE_BR,
	CURVE_T,
	CURVE_B,
	CURVE_L,
	CURVE_R,
	TRIANGLE_TL,
	TRIANGLE_TR,
	TRIANGLE_BL,
	TRIANGLE_BR,
	TRIANGLE_T,
	TRIANGLE_B,
	TRIANGLE_L,
	TRIANGLE_R
}
