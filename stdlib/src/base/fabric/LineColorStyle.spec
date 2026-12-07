#! Package base:fabric
#! Reusable line-color style component.

Class is LineColorStyle{
	replace [String] is namespace: ['base', 'fabric'];

	merge [[String]] is using: [
		['base', 'fabric', Color]
	];

	Color is lineColor: Color(r: 120, g: 130, b: 150);
	Boolean is hasColor: false;

	## Initializes a new [LineColorStyle] instance with [color].
	replace Function is init(Color is color: Color(r: 0, g: 0, b: 0, a: 0), Boolean is hasColor: false){
		if { hasColor || color:alpha() > 0 } then {
			lineColor: color;
			:hasColor: true;
		} else {
			lineColor: Color(r: 120, g: 130, b: 150);
			:hasColor: false;
		}
	}

	## Returns line color.
	Function of Color is getLineColor(){ return lineColor; }
	## Returns `true` when is color set.
	Function of Boolean is isColorSet(){ return hasColor; }
}
