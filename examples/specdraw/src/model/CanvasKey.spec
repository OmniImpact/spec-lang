#! Package specdraw:model
#! Pure keyboard intent enum for SpecDraw canvas interactions.

## UI-agnostic canvas keyboard action mapped from toolkit key codes in [DrawInputUtil].
Enum is CanvasKey{
	replace [String] is namespace: ['specdraw', 'model'];

	NONE,
	ESC,
	ENTER,
	DELETE,
	BACKSPACE,
	LEFT,
	RIGHT,
	HOME,
	END,
	Z
}
