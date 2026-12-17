#! Package specdraw:model
#! Pure menu item kind enum for SpecDraw's menu bar descriptors.

## Kind of a [DrawMenuItem] entry.
Enum is DrawMenuItemKind{
	replace [String] is namespace: ['specdraw', 'model'];

	ACTION,
	SEPARATOR,
	RADIO
}
