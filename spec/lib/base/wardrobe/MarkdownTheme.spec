#! Package base:wardrobe
#! Optional style overrides for [MarkdownView], controlling typography scales,
#! spacing, code block options, and optional ARGB color overrides.

Class is MarkdownTheme{
	replace [String] is namespace: ['base', 'wardrobe'];

	Float is h1Scale: 1.75;
	Float is h2Scale: 1.45;
	Float is h3Scale: 1.25;
	Float is h4Scale: 1.1;
	Float is bodyScale: 1.0;
	Float is codeScale: 0.95;

	Float is paddingPt: 16.0;
	Float is blockGapPt: 8.0;
	Float is headingTopGapPt: 10.0;
	Float is listIndentPt: 16.0;
	Float is quoteIndentPt: 14.0;
	Float is codePadPt: 8.0;
	Float is codeLineGapPt: 2.0;

	Boolean is headingBold: true;
	Boolean is showHeadingRules: true;
	Boolean is showCodeLanguageHeader: true;
	Boolean is codeLineNumbers: false;
	Boolean is codeWrap: true;

	## Optional ARGB color overrides (0 = inherit from active [Theme]).
	Int is ruleColor: 0;
	Int is quoteBarColor: 0;

	## Initializes a new [MarkdownTheme] instance with [h1Scale], [h2Scale], [h3Scale], [h4Scale], ....
	replace Function is init(
		Float is h1Scale: 1.75,
		Float is h2Scale: 1.45,
		Float is h3Scale: 1.25,
		Float is h4Scale: 1.1,
		Float is bodyScale: 1.0,
		Float is codeScale: 0.95,
		Float is paddingPt: 16.0,
		Float is blockGapPt: 8.0,
		Float is headingTopGapPt: 10.0,
		Float is listIndentPt: 16.0,
		Float is quoteIndentPt: 14.0,
		Float is codePadPt: 8.0,
		Float is codeLineGapPt: 2.0,
		Boolean is headingBold: true,
		Boolean is showHeadingRules: true,
		Boolean is showCodeLanguageHeader: true,
		Boolean is codeLineNumbers: false,
		Boolean is codeWrap: true,
		Int is ruleColor: 0,
		Int is quoteBarColor: 0
	){
		:h1Scale: h1Scale;
		:h2Scale: h2Scale;
		:h3Scale: h3Scale;
		:h4Scale: h4Scale;
		:bodyScale: bodyScale;
		:codeScale: codeScale;
		:paddingPt: paddingPt;
		:blockGapPt: blockGapPt;
		:headingTopGapPt: headingTopGapPt;
		:listIndentPt: listIndentPt;
		:quoteIndentPt: quoteIndentPt;
		:codePadPt: codePadPt;
		:codeLineGapPt: codeLineGapPt;
		:headingBold: headingBold;
		:showHeadingRules: showHeadingRules;
		:showCodeLanguageHeader: showCodeLanguageHeader;
		:codeLineNumbers: codeLineNumbers;
		:codeWrap: codeWrap;
		:ruleColor: ruleColor;
		:quoteBarColor: quoteBarColor;
	}
}
