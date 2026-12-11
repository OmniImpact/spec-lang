#! Package specwidgets:model
#! Kind of visual item in a [WidgetDoc].

## Enumerates supported widget item types.
Enum is WidgetItemKind{
	replace [String] is namespace: ['specwidgets', 'model'];

	SURFACE,
	LINE,
	TEXT
}
