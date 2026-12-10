#! Package base:cleolegacy
#! Character glyph sets for Cleo outer borders and inner dividers.

Class is BorderGlyphs{
	replace [String] is namespace: ['base', 'cleolegacy'];

	merge [[String]] is using: [
		['base', 'cleolegacy', BorderStyle]
	];

	String is topLeft: '';
	String is top: '';
	String is topRight: '';
	String is left: '';
	String is right: '';
	String is bottomLeft: '';
	String is bottom: '';
	String is bottomRight: '';
	String is divLeft: '';
	String is divMid: '';
	String is divRight: '';

	## Initializes a new [BorderGlyphs] instance.
	replace Function is init(){
	}

	## Computes/returns for style (`BorderGlyphs`) from [style].
	Function of BorderGlyphs is forStyle(BorderStyle is style){
		local BorderGlyphs is g: ();
		if { style == BorderStyle:ASCII } then {
			g:topLeft: '+';  g:top: '-';  g:topRight: '+';
			g:left: '|';                  g:right: '|';
			g:bottomLeft: '+'; g:bottom: '-'; g:bottomRight: '+';
			g:divLeft: '+';  g:divMid: '-'; g:divRight: '+';
			return g;
		}
		if { style == BorderStyle:THIN } then {
			g:topLeft: '┌';  g:top: '─';  g:topRight: '┐';
			g:left: '│';                  g:right: '│';
			g:bottomLeft: '└'; g:bottom: '─'; g:bottomRight: '┘';
			g:divLeft: '├';  g:divMid: '─'; g:divRight: '┤';
			return g;
		}
		if { style == BorderStyle:THICK } then {
			g:topLeft: '┏';  g:top: '━';  g:topRight: '┓';
			g:left: '┃';                  g:right: '┃';
			g:bottomLeft: '┗'; g:bottom: '━'; g:bottomRight: '┛';
			g:divLeft: '┣';  g:divMid: '━'; g:divRight: '┫';
			return g;
		}
		if { style == BorderStyle:DOUBLE } then {
			g:topLeft: '╔';  g:top: '═';  g:topRight: '╗';
			g:left: '║';                  g:right: '║';
			g:bottomLeft: '╚'; g:bottom: '═'; g:bottomRight: '╝';
			g:divLeft: '╠';  g:divMid: '═'; g:divRight: '╣';
			return g;
		}
		if { style == BorderStyle:ROUNDED } then {
			g:topLeft: '╭';  g:top: '─';  g:topRight: '╮';
			g:left: '│';                  g:right: '│';
			g:bottomLeft: '╰'; g:bottom: '─'; g:bottomRight: '╯';
			g:divLeft: '├';  g:divMid: '─'; g:divRight: '┤';
			return g;
		}
		if { style == BorderStyle:DASHED } then {
			g:topLeft: '┌';  g:top: '╌';  g:topRight: '┐';
			g:left: '┆';                  g:right: '┆';
			g:bottomLeft: '└'; g:bottom: '╌'; g:bottomRight: '┘';
			g:divLeft: '├';  g:divMid: '╌'; g:divRight: '┤';
			return g;
		}
		return g;
	}
}
