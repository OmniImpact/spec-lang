#! Package specterm:model
#! Single monospace character cell in a [TerminalBuffer].

Class is TerminalCell{
	replace [String] is namespace: ['specterm', 'model'];

	String is ch: ' ';
	Boolean is hasCustomFg: false;
	Boolean is hasCustomBg: false;
	Int is fgArgb: 0;
	Int is bgArgb: 0;
	Boolean is bold: false;
	Boolean is dim: false;
	Boolean is inverse: false;
}
