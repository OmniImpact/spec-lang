#! Package base:theo
#! Overridable theme defining colors and border styles for Theo apps and widgets.

Class is TheoTheme{
	replace [String] is namespace: ['base', 'theo'];

	replace [[String]] is using: [
		['base', 'theo', [TheoColor, SyntaxTheme]]
	];

	TheoColor is foreground: TheoColor:ansi(code: 252);
	TheoColor is background: TheoColor:none();
	TheoColor is borderColor: TheoColor:ansi(code: 240);
	TheoColor is focusBorderColor: TheoColor:ansi(code: 255);
	Boolean is roundedBorders: true;
	TheoColor is titleColor: TheoColor:ansi(code: 255);
	TheoColor is titleBarFg: TheoColor:ansi(code: 16);
	TheoColor is titleBarBg: TheoColor:ansi(code: 252);
	TheoColor is surfaceBg: TheoColor:ansi(code: 235);
	TheoColor is accentColor: TheoColor:ansi(code: 220);
	TheoColor is mutedColor: TheoColor:ansi(code: 245);
	TheoColor is buttonFg: TheoColor:ansi(code: 252);
	TheoColor is buttonBg: TheoColor:ansi(code: 237);
	TheoColor is buttonFocusFg: TheoColor:ansi(code: 16);
	TheoColor is buttonFocusBg: TheoColor:ansi(code: 255);
	TheoColor is buttonHoverFg: TheoColor:ansi(code: 255);
	TheoColor is buttonHoverBg: TheoColor:ansi(code: 242);
	TheoColor is scrollTrackColor: TheoColor:ansi(code: 240);
	TheoColor is scrollThumbColor: TheoColor:ansi(code: 250);
	SyntaxTheme is syntaxTheme: SyntaxTheme();

	## Initializes a new [TheoTheme] instance with [foreground].
	replace Function is init(
		TheoColor is foreground: TheoColor:ansi(code: 252),
		TheoColor is background: TheoColor:none(),
		TheoColor is borderColor: TheoColor:ansi(code: 240),
		TheoColor is focusBorderColor: TheoColor:ansi(code: 255),
		Boolean is roundedBorders: true,
		TheoColor is titleColor: TheoColor:ansi(code: 255),
		TheoColor is titleBarFg: TheoColor:ansi(code: 16),
		TheoColor is titleBarBg: TheoColor:ansi(code: 252),
		TheoColor is surfaceBg: TheoColor:ansi(code: 235),
		TheoColor is accentColor: TheoColor:ansi(code: 220),
		TheoColor is mutedColor: TheoColor:ansi(code: 245),
		TheoColor is buttonFg: TheoColor:ansi(code: 252),
		TheoColor is buttonBg: TheoColor:ansi(code: 237),
		TheoColor is buttonFocusFg: TheoColor:ansi(code: 16),
		TheoColor is buttonFocusBg: TheoColor:ansi(code: 255),
		TheoColor is buttonHoverFg: TheoColor:ansi(code: 255),
		TheoColor is buttonHoverBg: TheoColor:ansi(code: 242),
		TheoColor is scrollTrackColor: TheoColor:ansi(code: 240),
		TheoColor is scrollThumbColor: TheoColor:ansi(code: 250),
		SyntaxTheme is syntaxTheme: SyntaxTheme()
	){
		:foreground: foreground;
		:background: background;
		:borderColor: borderColor;
		:focusBorderColor: focusBorderColor;
		:roundedBorders: roundedBorders;
		:titleColor: titleColor;
		:titleBarFg: titleBarFg;
		:titleBarBg: titleBarBg;
		:surfaceBg: surfaceBg;
		:accentColor: accentColor;
		:mutedColor: mutedColor;
		:buttonFg: buttonFg;
		:buttonBg: buttonBg;
		:buttonFocusFg: buttonFocusFg;
		:buttonFocusBg: buttonFocusBg;
		:buttonHoverFg: buttonHoverFg;
		:buttonHoverBg: buttonHoverBg;
		:scrollTrackColor: scrollTrackColor;
		:scrollThumbColor: scrollThumbColor;
		:syntaxTheme: syntaxTheme;
	}
}
