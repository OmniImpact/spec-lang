#! Package base:fabric
#! Composable line style (width, color, stroke style: single/double/bevel/groove/inset/outset/none).

Class is LineStyle{
	replace [String] is namespace: ['base', 'fabric'];

	merge [[String]] is using: [
		['base', 'fabric', [Color, StrokeStyle]]
	];

	Float is widthPt: 0.7;
	Boolean is hasWidth: false;
	Color is lineColor: Color(r: 120, g: 130, b: 150);
	Boolean is hasColor: false;
	Color is secondaryColor: Color(r: 0, g: 0, b: 0, a: 0);
	Boolean is hasSecondaryColor: false;
	StrokeStyle is style: StrokeStyle:SINGLE;
	Boolean is hasStyle: false;

	## Initializes a new [LineStyle] instance with [widthPt], [color].
	replace Function is init(
		Float is widthPt: -1.0,
		Color is color: Color(r: 0, g: 0, b: 0, a: 0),
		Color is secondaryColor: Color(r: 0, g: 0, b: 0, a: 0),
		StrokeStyle is style: StrokeStyle:SINGLE,
		Boolean is hasStyle: false
	){
		if { widthPt >= 0.0 } then {
			:widthPt: widthPt;
			hasWidth: true;
		} else {
			:widthPt: 0.7;
			hasWidth: false;
		}
		if { color:alpha() > 0 } then {
			lineColor: color;
			hasColor: true;
		} else {
			lineColor: Color(r: 120, g: 130, b: 150);
			hasColor: false;
		}
		if { secondaryColor:alpha() > 0 } then {
			:secondaryColor: secondaryColor;
			hasSecondaryColor: true;
		} else {
			:secondaryColor: Color(r: 0, g: 0, b: 0, a: 0);
			hasSecondaryColor: false;
		}
		:style: style;
		:hasStyle: hasStyle || style != StrokeStyle:SINGLE;
	}

	## Returns width pt.
	Function of Float is getWidthPt(){
		return widthPt;
	}
	## Returns `true` when is width set.
	Function of Boolean is isWidthSet(){
		return hasWidth;
	}
	## Returns line color.
	Function of Color is getLineColor(){
		return lineColor;
	}
	## Returns `true` when is color set.
	Function of Boolean is isColorSet(){
		return hasColor;
	}
	## Returns secondary color.
	Function of Color is getSecondaryColor(){
		return secondaryColor;
	}
	## Returns `true` when is secondary color set.
	Function of Boolean is isSecondaryColorSet(){
		return hasSecondaryColor;
	}
}
