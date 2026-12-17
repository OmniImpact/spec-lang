#! Package cleopi:model
#! Pure data cell for a single position in the unit-circle [DomainGrid].

## Represents one cell's glyph and optional ANSI 256-color index (`-1` for uncolored).
Class is DomainCell{
	replace [String] is namespace: ['cleopi', 'model'];

	String is glyph: ' ';
	Int is colorCode: -1;
}
