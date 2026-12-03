#! Package base:suit
#! Standard set of typographic roles for a [Theme], mirroring [TextStyle] with percentage-based sizes.

Class is ThemeTextStyles{
	replace [String] is namespace: ['base', 'suit'];

	merge [[String]] is using: [
		['base', 'sys', as Conditional()],
		['base', 'struct', Array],
		['base', 'fabric', [Color, TextStyle]],
		['base', 'suit', [TextStyleSpec, Material]]
	];

	TextStyleSpec is display: TextStyleSpec(name: 'Display', sizePercent: 200.0, bold: true);
	TextStyleSpec is h1: TextStyleSpec(name: 'H1', sizePercent: 160.0, bold: true);
	TextStyleSpec is h2: TextStyleSpec(name: 'H2', sizePercent: 135.0, bold: true);
	TextStyleSpec is h3: TextStyleSpec(name: 'H3', sizePercent: 115.0, bold: true);
	TextStyleSpec is subtitle: TextStyleSpec(name: 'Subtitle', sizePercent: 110.0, color: Color(r: 96, g: 96, b: 96, a: 230));
	TextStyleSpec is body: TextStyleSpec(name: 'Body', sizePercent: 100.0);
	TextStyleSpec is caption: TextStyleSpec(name: 'Caption', sizePercent: 85.0, color: Color(r: 96, g: 96, b: 96, a: 220));
	TextStyleSpec is overline: TextStyleSpec(name: 'Overline', sizePercent: 80.0, bold: true, color: Color(r: 96, g: 96, b: 96, a: 220));
	TextStyleSpec is code: TextStyleSpec(name: 'Code', sizePercent: 95.0, mono: true);

	## Initializes a new [ThemeTextStyles] instance.
	replace Function is init(){
		local Color is fgCol: Color(r: 28, g: 28, b: 28, a: 255);
		local Color is mutedCol: Color(r: 96, g: 96, b: 96, a: 225);
		:display: TextStyleSpec(name: 'Display', sizePercent: 200.0, bold: true, color: fgCol, material: Material(name: 'display'));
		:h1: TextStyleSpec(name: 'H1', sizePercent: 160.0, bold: true, color: fgCol, material: Material(name: 'h1'));
		:h2: TextStyleSpec(name: 'H2', sizePercent: 135.0, bold: true, color: fgCol, material: Material(name: 'h2'));
		:h3: TextStyleSpec(name: 'H3', sizePercent: 115.0, bold: true, color: fgCol, material: Material(name: 'h3'));
		:subtitle: TextStyleSpec(name: 'Subtitle', sizePercent: 110.0, color: mutedCol, material: Material(name: 'subtitle'));
		:body: TextStyleSpec(name: 'Body', sizePercent: 100.0, color: fgCol, material: Material(name: 'body'));
		:caption: TextStyleSpec(name: 'Caption', sizePercent: 85.0, color: mutedCol, material: Material(name: 'caption'));
		:overline: TextStyleSpec(name: 'Overline', sizePercent: 80.0, bold: true, color: mutedCol, material: Material(name: 'overline'));
		:code: TextStyleSpec(name: 'Code', sizePercent: 95.0, mono: true, color: fgCol, material: Material(name: 'code'));
	}

	## Looks up the [TextStyleSpec] corresponding to [style].
	Function of TextStyleSpec is forStyle(TextStyle is style){
		return Conditional:match(on: style, when: [
			TextStyle:DISPLAY:  { :display },
			TextStyle:H1:       { :h1 },
			TextStyle:H2:       { :h2 },
			TextStyle:H3:       { :h3 },
			TextStyle:SUBTITLE: { :subtitle },
			TextStyle:CAPTION:  { :caption },
			TextStyle:OVERLINE: { :overline },
			TextStyle:CODE:     { :code },
			else:               { :body }
		]);
	}

	## Returns all 9 standard text styles in hierarchical order.
	Function of Array of TextStyleSpec is all(){
		return Array([:display, :h1, :h2, :h3, :subtitle, :body, :caption, :overline, :code]);
	}
}