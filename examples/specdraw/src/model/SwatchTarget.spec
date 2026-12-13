#! Package specdraw:model
#! Armed color-property swatch target enum.

## Which color property receives the next clicked palette swatch.
Enum is SwatchTarget{
	replace [String] is namespace: ['specdraw', 'model'];

	NONE,
	PAGE_BG,
	BORDER,
	FILL1,
	FILL2,
	GRAD_STOP
}
