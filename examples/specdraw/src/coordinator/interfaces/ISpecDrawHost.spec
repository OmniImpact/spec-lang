#! Package specdraw:coordinator:interfaces
#! Outbound host port for window-level cursor overrides driven by [SpecDrawCoordinator] / [PaletteCoordinator].

## Outbound port implemented by [DrawHostAdapter] for window-level cursor overrides.
Interface is ISpecDrawHost{
	replace [String] is namespace: ['specdraw', 'coordinator', 'interfaces'];

	## Activates a drop-swatch cursor generated from [payload].
	Function is setDropCursor(String is payload);

	## Clears any active drop-swatch cursor override.
	Function is clearDropCursor();
}

## Headless no-op [ISpecDrawHost] for unit tests.
Class of ISpecDrawHost is NoOpSpecDrawHost{
	replace [String] is namespace: ['specdraw', 'coordinator', 'interfaces'];

	replace Function is setDropCursor(String is _payload){}
	replace Function is clearDropCursor(){}
}
