#! Package base:suit
#! Edge line and corner configuration for a [Material].

Class is MaterialEdge{
	replace [String] is namespace: ['base', 'suit'];

	merge [[String]] is using: [
		['base', 'fabric', [Color, StrokeStyle]]
	];

	StrokeStyle is style: StrokeStyle:NONE;
	Float is thicknessPt: 1.0;
	Color is color: Color(r: 180, g: 180, b: 180, a: 255);
	Color is secondaryColor: Color(r: 0, g: 0, b: 0, a: 0);
	Boolean is hasSecondaryColor: false;
	Float is cornerRadiusPt: 0.0;
	Boolean is inheritFromAnchor: false;

	## Initializes a new [MaterialEdge] instance with [style], [thicknessPt], [color].
	replace Function is init(
		StrokeStyle is style: StrokeStyle:NONE,
		Float is thicknessPt: 1.0,
		Color is color: Color(r: 180, g: 180, b: 180, a: 255),
		Color is secondaryColor: Color(r: 0, g: 0, b: 0, a: 0),
		Boolean is hasSecondaryColor: false,
		Float is cornerRadiusPt: 0.0,
		Boolean is inheritFromAnchor: false
	){
		:style: style;
		:thicknessPt: thicknessPt;
		:color: color;
		:secondaryColor: secondaryColor;
		:hasSecondaryColor: hasSecondaryColor || secondaryColor:alpha() > 0;
		:cornerRadiusPt: cornerRadiusPt;
		:inheritFromAnchor: inheritFromAnchor;
	}
}
