#! Package specwidgets:model
#! Pure directional navigation key enum for SpecWidgets canvas nudging.

## UI-agnostic directional key mapped from toolkit key codes in [WidgetInputUtil].
Enum is WidgetNavKey{
	replace [String] is namespace: ['specwidgets', 'model'];

	NONE,
	LEFT,
	RIGHT,
	UP,
	DOWN
}
