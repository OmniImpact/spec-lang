#! Package base:wardrobe:highlighter
#! Syntax color palette derived from a [suit2:Theme] for [Highlighter] implementations.

Class is SyntaxTheme{
	replace [String] is namespace: ['base', 'wardrobe', 'highlighter'];

	merge [[String]] is using: [
		['base', 'sys', as Conditional()],
		['base', 'fabric', Color],
		['base', 'suit', Theme]
	];

	Int is textPrimary: -15132391;
	Int is textMuted: -9868951;
	Int is synKeyword: -13611010;
	Int is synType: -14059660;
	Int is synString: -5941720;
	Int is synNumber: -4042710;
	Int is synComment: -8947849;
	Int is synPunct: -10526881;
	Int is synHeading: -13611010;

	## Computes/returns from suit2 theme (`SyntaxTheme`) from [t].
	held Function of SyntaxTheme is fromSuit2Theme(Theme is t){
		local SyntaxTheme is out: SyntaxTheme();
		local Color is fg: t:foreground:background:fill:baseColorA();
		local Color is bg: t:panel:background:fill:baseColorA();
		local Boolean is light: bg:luminance() > 0.5;
		local Color is kwTint: t:tints:passive:baseColorA():mix(other: t:tints:hint:baseColorA(), t: 0.5);
		local Color is typeTint: t:tints:positive:baseColorA():mix(other: t:tints:passive:baseColorA(), t: 0.5);
		local Color is strTint: t:tints:alert:baseColorA():mix(other: t:tints:neutral:baseColorA(), t: 0.5);
		local Color is numTint: t:tints:negative:baseColorA():mix(other: t:tints:alert:baseColorA(), t: 0.5);
		local Color is headTint: t:tints:hint:baseColorA():mix(other: t:tints:positive:baseColorA(), t: 0.5);
		out:textPrimary: fg:toArgb();
		out:textMuted: fg:withAlphaByte(a: 150):toArgb();
		out:synKeyword: Conditional:if({ light }, { kwTint:darken(amount: 0.45):toArgb() }, { kwTint:lighten(amount: 0.15):toArgb() });
		out:synType: Conditional:if({ light }, { typeTint:darken(amount: 0.45):toArgb() }, { typeTint:lighten(amount: 0.15):toArgb() });
		out:synString: Conditional:if({ light }, { strTint:darken(amount: 0.45):toArgb() }, { strTint:lighten(amount: 0.15):toArgb() });
		out:synNumber: Conditional:if({ light }, { numTint:darken(amount: 0.40):toArgb() }, { numTint:lighten(amount: 0.15):toArgb() });
		out:synComment: fg:mix(other: bg, t: 0.48):toArgb();
		out:synPunct: fg:withAlphaByte(a: 190):toArgb();
		out:synHeading: Conditional:if({ light }, { headTint:darken(amount: 0.45):toArgb() }, { headTint:lighten(amount: 0.15):toArgb() });
		return out;
	}
}
