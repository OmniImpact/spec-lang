#! Package base:cli:cleo
#! Cohesive visual theme configuration for Cleo surfaces and sections.

Class is CleoTheme{
	replace [String] is namespace: ['base', 'cli', 'cleo'];

	merge [[String]] is using: [
		['base', 'cli', 'cleo', [BorderStyle, CleoColor, TitlePlacement]],
		['base', 'cli', 'cleo', as CleoColor()]
	];

	CleoColor is titleColor: CleoColor:default();
	CleoColor is titleBgColor: CleoColor:default();
	BorderStyle is outerBorder: BorderStyle:ROUNDED;
	BorderStyle is dividerBorder: BorderStyle:THIN;
	CleoColor is borderColor: CleoColor:default();
	CleoColor is dividerColor: CleoColor:default();
	CleoColor is fgColor: CleoColor:default();
	CleoColor is bgColor: CleoColor:default();
	CleoColor is sectionTitleColor: CleoColor:default();
	CleoColor is sectionTitleBgColor: CleoColor:default();
	TitlePlacement is sectionTitlePlacement: TitlePlacement:INLINE_BORDER;

	## Initializes a [CleoTheme] with explicit border and color settings.
	replace Function is init(
		CleoColor is titleColor: CleoColor:default(),
		CleoColor is titleBgColor: CleoColor:default(),
		BorderStyle is outerBorder: BorderStyle:ROUNDED,
		BorderStyle is dividerBorder: BorderStyle:THIN,
		CleoColor is borderColor: CleoColor:default(),
		CleoColor is dividerColor: CleoColor:default(),
		CleoColor is fgColor: CleoColor:default(),
		CleoColor is bgColor: CleoColor:default(),
		CleoColor is sectionTitleColor: CleoColor:default(),
		CleoColor is sectionTitleBgColor: CleoColor:default(),
		TitlePlacement is sectionTitlePlacement: TitlePlacement:INLINE_BORDER
	){
		:titleColor: titleColor;
		:titleBgColor: titleBgColor;
		:outerBorder: outerBorder;
		:dividerBorder: dividerBorder;
		:borderColor: borderColor;
		:dividerColor: dividerColor;
		:fgColor: fgColor;
		:bgColor: bgColor;
		:sectionTitleColor: sectionTitleColor;
		:sectionTitleBgColor: sectionTitleBgColor;
		:sectionTitlePlacement: sectionTitlePlacement;
	}

	## Default rounded theme with thin dividers.
	held Function of CleoTheme is rounded(){
		return CleoTheme();
	}

	## Borderless plain theme for unframed output.
	held Function of CleoTheme is plain(){
		return CleoTheme(outerBorder: BorderStyle:NONE, dividerBorder: BorderStyle:NONE);
	}

	## Standard grayscale rounded theme for Spec CLI tools.
	held Function of CleoTheme is tool(){
		return CleoTheme(
			titleColor: CleoColor:ansi(code: 255),
			titleBgColor: CleoColor:ansi(code: 236),
			outerBorder: BorderStyle:ROUNDED,
			dividerBorder: BorderStyle:THIN,
			borderColor: CleoColor:ansi(code: 240),
			dividerColor: CleoColor:ansi(code: 237),
			sectionTitleColor: CleoColor:ansi(code: 254),
			sectionTitleBgColor: CleoColor:ansi(code: 237),
			sectionTitlePlacement: TitlePlacement:INLINE_BORDER,
			fgColor: CleoColor:ansi(code: 250)
		);
	}
}
