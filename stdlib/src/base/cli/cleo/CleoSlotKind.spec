#! Package base:cli:cleo
#! Discriminator for CleoSlot row types.

Enum of String is CleoSlotKind {
	replace [String] is namespace: ['base', 'cli', 'cleo'];
	LINE: 'LINE',
	THROBBER: 'THROBBER',
	SHAPE_THROBBER: 'SHAPE_THROBBER',
	PROGRESS: 'PROGRESS',
	IMAGE: 'IMAGE',
	ASCII: 'ASCII'
}
