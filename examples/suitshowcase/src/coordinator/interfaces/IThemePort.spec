#! Package suitshowcase:coordinator:interfaces
#! Narrow outbound port abstracting live theme mutations away from coordinators.

## Port interface for reading and mutating active theme configuration without importing UI [Theme] types.
Interface is IThemePort{
	replace [String] is namespace: ['suitshowcase', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['suitshowcase', 'model', ShowcaseThemeMode]
	];

	## Applies [mode] to the underlying theme.
	Function is applyMode(ShowcaseThemeMode is mode);

	## Returns the active [ShowcaseThemeMode].
	Function of ShowcaseThemeMode is currentMode();

	## Returns the active cursor width in points.
	Function of Float is cursorWidthPt();

	## Returns `true` when the secondary cursor color is explicitly set.
	Function of Boolean is isCursorSecondaryColorSet();

	## Returns the secondary cursor color as ARGB int, or [fallbackArgb] when unset.
	Function of Int is cursorSecondaryColorArgb(Int is fallbackArgb);

	## Returns the active cursor stroke style index (`0..5`).
	Function of Int is cursorStyleIndex();

	## Updates cursor width in points.
	Function is setCursorWidth(Float is v);

	## Updates cursor primary color as ARGB int.
	Function is setCursorPrimaryColorArgb(Int is argb);

	## Updates cursor secondary color as ARGB int.
	Function is setCursorSecondaryColorArgb(Int is argb);

	## Enables or disables secondary cursor color, seeding [fallbackArgb] if transparent.
	Function is setCursorSecondaryEnabled(Boolean is next, Int is fallbackArgb);

	## Selects cursor stroke style by index (`0..5`).
	Function is selectCursorStyle(Int is idx);

	## Updates a semantic tint color by [key] as ARGB int.
	Function is setTintColorArgb(String is key, Int is argb);

	## Updates `sizes:baseTextPt`.
	Function is setBaseTextPt(Float is v);

	## Updates `sizes:controlPaddingPt`.
	Function is setControlPaddingPt(Float is v);

	## Updates `sizes:compactControlPaddingPt`.
	Function is setCompactControlPaddingPt(Float is v);

	## Updates `sizes:scrollbarSizePt`.
	Function is setScrollbarSizePt(Float is v);

	## Updates `sizes:compactScrollbarSizePt`.
	Function is setCompactScrollbarSizePt(Float is v);

	## Updates `sizes:containerSpacingPt`.
	Function is setContainerSpacingPt(Float is v);

	## Updates `sizes:containerPaddingPt`.
	Function is setContainerPaddingPt(Float is v);

	## Updates `sizes:dividerRatio`.
	Function is setDividerRatio(Float is v);

	## Updates brightness (`-100..100`) for [effectKey] (`hover`, `focus`, `press`, `active`).
	Function is setEffectBrightness(String is effectKey, Float is v);

	## Updates saturation (`-100..100`) for [effectKey] (`hover`, `focus`, `press`, `active`).
	Function is setEffectSaturation(String is effectKey, Float is v);

	## Updates tint shift in degrees for [effectKey] (`hover`, `focus`, `press`, `active`).
	Function is setEffectTint(String is effectKey, Float is v);

	## Returns the hint semantic tint base color as ARGB int.
	Function of Int is hintTintArgb();
}

## No-op [IThemePort] fallback for headless or isolated coordinator tests.
Class of IThemePort is NoOpThemePort{
	replace [String] is namespace: ['suitshowcase', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['suitshowcase', 'coordinator', 'interfaces', IThemePort]
	];

	local ShowcaseThemeMode is mode: ShowcaseThemeMode:LIGHT;

	replace Function is applyMode(ShowcaseThemeMode is mode){ :mode: mode; }
	replace Function of ShowcaseThemeMode is currentMode(){ return mode; }
	replace Function of Float is cursorWidthPt(){ return 1.0; }
	replace Function of Boolean is isCursorSecondaryColorSet(){ return false; }
	replace Function of Int is cursorSecondaryColorArgb(Int is fallbackArgb){ return fallbackArgb; }
	replace Function of Int is cursorStyleIndex(){ return 0; }
	replace Function is setCursorWidth(Float is v){}
	replace Function is setCursorPrimaryColorArgb(Int is argb){}
	replace Function is setCursorSecondaryColorArgb(Int is argb){}
	replace Function is setCursorSecondaryEnabled(Boolean is next, Int is fallbackArgb){}
	replace Function is selectCursorStyle(Int is idx){}
	replace Function is setTintColorArgb(String is key, Int is argb){}
	replace Function is setBaseTextPt(Float is v){}
	replace Function is setControlPaddingPt(Float is v){}
	replace Function is setCompactControlPaddingPt(Float is v){}
	replace Function is setScrollbarSizePt(Float is v){}
	replace Function is setCompactScrollbarSizePt(Float is v){}
	replace Function is setContainerSpacingPt(Float is v){}
	replace Function is setContainerPaddingPt(Float is v){}
	replace Function is setDividerRatio(Float is v){}
	replace Function is setEffectBrightness(String is effectKey, Float is v){}
	replace Function is setEffectSaturation(String is effectKey, Float is v){}
	replace Function is setEffectTint(String is effectKey, Float is v){}
	replace Function of Int is hintTintArgb(){ return 0; }
}
