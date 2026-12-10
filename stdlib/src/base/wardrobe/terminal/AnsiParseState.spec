#! Package base:wardrobe:terminal
#! Parser state for [AnsiParser].

Enum is AnsiParseState{
	replace [String] is namespace: ['base', 'wardrobe', 'terminal'];

	NORMAL,
	ESC,
	ESC_INTERMEDIATE,
	CSI,
	OSC,
	OSC_ESC
}
