#! Package base:wardrobe:highlighter
#! Syntax color palette derived from a [suit:Theme] for [Highlighter] implementations.

Class is SyntaxTheme{
	replace [String] is namespace: ['base', 'wardrobe', 'highlighter'];

	merge [[String]] is using: [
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

	## Computes/returns from suit theme (`SyntaxTheme`) from [t].
	held Function of SyntaxTheme is fromSuitTheme(Theme is t){
		local SyntaxTheme is out: ();
		local Color is fg: t:foreground:background:fill:baseColorA();
		local Color is bg: t:panel:background:fill:baseColorA();
		local Boolean is light: bg:luminance() > 0.5;
		local Color is kwTint: t:tints:passive:baseColorA():mix(other: t:tints:hint:baseColorA(), t: 0.5):saturate(amount: 0.50);
		local Color is typeTint: t:tints:positive:baseColorA():mix(other: t:tints:passive:baseColorA(), t: 0.5):saturate(amount: 0.50);
		local Color is strTint: t:tints:alert:baseColorA():mix(other: t:tints:neutral:baseColorA(), t: 0.5):saturate(amount: 0.50);
		local Color is numTint: t:tints:negative:baseColorA():mix(other: t:tints:alert:baseColorA(), t: 0.5):saturate(amount: 0.50);
		local Color is headTint: t:tints:hint:baseColorA():mix(other: t:tints:positive:baseColorA(), t: 0.5):saturate(amount: 0.50);
		out:textPrimary: fg:toArgb();
		out:textMuted: fg:withAlphaByte(a: 150):toArgb();
		out:synKeyword: Conditional:if(
			{ light },
			{ kwTint:darken(amount: 0.46):saturate(amount: 0.25):toArgb() },
			{ kwTint:lighten(amount: 0.52):saturate(amount: 0.40):toArgb() }
		);
		out:synType: Conditional:if(
			{ light },
			{ typeTint:darken(amount: 0.46):saturate(amount: 0.25):toArgb() },
			{ typeTint:lighten(amount: 0.52):saturate(amount: 0.40):toArgb() }
		);
		out:synString: Conditional:if(
			{ light },
			{ strTint:darken(amount: 0.46):saturate(amount: 0.25):toArgb() },
			{ strTint:lighten(amount: 0.52):saturate(amount: 0.40):toArgb() }
		);
		out:synNumber: Conditional:if(
			{ light },
			{ numTint:darken(amount: 0.42):saturate(amount: 0.25):toArgb() },
			{ numTint:lighten(amount: 0.52):saturate(amount: 0.40):toArgb() }
		);
		out:synComment: Conditional:if({ light }, { fg:mix(other: bg, t: 0.48):toArgb() }, { fg:mix(other: bg, t: 0.36):toArgb() });
		out:synPunct: Conditional:if({ light }, { fg:withAlphaByte(a: 190):toArgb() }, { fg:withAlphaByte(a: 215):toArgb() });
		out:synHeading: Conditional:if(
			{ light },
			{ headTint:darken(amount: 0.46):saturate(amount: 0.25):toArgb() },
			{ headTint:lighten(amount: 0.52):saturate(amount: 0.40):toArgb() }
		);
		return out;
	}

	## Returns an independent copy of this syntax theme for worker threads.
	Function of SyntaxTheme is clone(){
		local SyntaxTheme is out: ();
		out:textPrimary: textPrimary;
		out:textMuted: textMuted;
		out:synKeyword: synKeyword;
		out:synType: synType;
		out:synString: synString;
		out:synNumber: synNumber;
		out:synComment: synComment;
		out:synPunct: synPunct;
		out:synHeading: synHeading;
		return out;
	}
}
