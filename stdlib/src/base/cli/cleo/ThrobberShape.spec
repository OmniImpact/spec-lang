#! Package base:cli:cleo
#! Standard shape presets for Cleo shape throbbers.

Enum of String is ThrobberShape {
	replace [String] is namespace: ['base', 'cli', 'cleo'];
	DOT: 'DOT',
	CIRCLE: 'CIRCLE',
	CIRCLE_DOT: 'CIRCLE_DOT',
	DIAMOND: 'DIAMOND',
	SQUARE: 'SQUARE',
	STAR: 'STAR',
	TRIANGLE: 'TRIANGLE',
	ASCII_DOT: 'ASCII_DOT'
}
