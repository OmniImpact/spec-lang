#! Package base:wardrobe
#! Severity/category enum for [Toast] banners.

Enum is ToastKind{
	replace [String] is namespace: ['base', 'wardrobe'];

	INFO,
	SUCCESS,
	WARNING,
	ERROR
}
