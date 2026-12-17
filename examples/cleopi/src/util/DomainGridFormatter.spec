#! Package cleopi:util
#! Formats pure [DomainCell] rows into ANSI-colored terminal strings.

## Converts [DomainCell] arrays into ANSI 256-color strings for [CleoDashboard].
Class is DomainGridFormatter{
	replace [String] is namespace: ['cleopi', 'util'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'sys', as Ansi()],
		['cleopi', 'model', DomainCell]
	];

	## Formats a single row of [cells] using ANSI 256-color sequences.
	##
	## @param cells: Ordered [DomainCell] entries for one grid row.
	## @return: ANSI-formatted row string.
	Function of String is formatRow(Array of DomainCell is cells){
		local String is buf: '';
		times cells:length() { (Int is i)
			local DomainCell is cell: cells:get(index: i);
			if { cell:colorCode >= 0 } then {
				buf: buf . color256(code: cell:colorCode, text: cell:glyph);
			} else {
				buf: buf . cell:glyph;
			}
		}
		return buf;
	}
}
