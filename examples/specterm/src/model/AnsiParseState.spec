#! Package specterm:model
#! Parser state for [AnsiParser].

Enum is AnsiParseState{
	replace [String] is namespace: ['specterm', 'model'];

	NORMAL,
	ESC,
	ESC_INTERMEDIATE,
	CSI,
	OSC,
	OSC_ESC
}
