#! Package base:suit
#! Consistent sizing and scale configuration for a [Theme].

Class is ThemeSizes{
	replace [String] is namespace: ['base', 'suit'];

	Float is baseTextPt: 10.0;
	Float is uiScaleFactor: 1.0;
	Float is controlPaddingPt: 3.0;
	Float is compactControlPaddingPt: 3.0;
	Float is scrollbarSizePt: 14.0;
	Float is compactScrollbarSizePt: 9.0;
	Float is containerSpacingPt: 6.0;
	Float is containerPaddingPt: 8.0;
	Float is dividerRatio: 0.5;
	Int is scrollStickyDelayMs: 750;

	## Initializes a new [ThemeSizes] instance with [baseTextPt], [uiScaleFactor], [controlPaddingPt], [compactControlPaddingPt], ....
	replace Function is init(
		Float is baseTextPt: 10.0,
		Float is uiScaleFactor: 1.0,
		Float is controlPaddingPt: 3.0,
		Float is compactControlPaddingPt: 3.0,
		Float is scrollbarSizePt: 14.0,
		Float is compactScrollbarSizePt: 9.0,
		Float is containerSpacingPt: 6.0,
		Float is containerPaddingPt: 8.0,
		Float is dividerRatio: 0.5,
		Int is scrollStickyDelayMs: 750
	){
		:baseTextPt: baseTextPt;
		:uiScaleFactor: uiScaleFactor;
		:controlPaddingPt: controlPaddingPt;
		:compactControlPaddingPt: compactControlPaddingPt;
		:scrollbarSizePt: scrollbarSizePt;
		:compactScrollbarSizePt: compactScrollbarSizePt;
		:containerSpacingPt: containerSpacingPt;
		:containerPaddingPt: containerPaddingPt;
		:dividerRatio: dividerRatio;
		:scrollStickyDelayMs: scrollStickyDelayMs;
	}

	## Converts a point measurement [pt] to physical pixels using [uiScaleFactor] and [windowScale].
	Function of Int is px(Float is pt, Float is windowScale: 1.0){
		local Float is v: pt * uiScaleFactor * windowScale;
		if({ v <= 0.0 }, { return 0; });
		return (v + 0.5) as Int;
	}
}
