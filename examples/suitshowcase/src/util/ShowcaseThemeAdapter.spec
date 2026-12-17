#! Package suitshowcase:util
#! Concrete [IThemePort] adapter owning the live Suit [Theme] instance.

## Adapter bridging [IThemePort] domain operations to a live Suit [Theme].
Class of IThemePort is ShowcaseThemeAdapter{
	replace [String] is namespace: ['suitshowcase', 'util'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'fabric', [Color, FillStyle, SolidFill, StrokeStyle, ThemePreset]],
		['base', 'suit', [EffectConfig, Material, Theme]],
		['suitshowcase', 'model', ShowcaseThemeMode],
		['suitshowcase', 'coordinator', 'interfaces', IThemePort]
	];

	local Theme is theme: Theme:forPreset(preset: ThemePreset:LIGHT);
	local ShowcaseThemeMode is mode: ShowcaseThemeMode:LIGHT;
	local Array of StrokeStyle is curStyles: Array([
		StrokeStyle:SINGLE, StrokeStyle:DOUBLE, StrokeStyle:BEVEL,
		StrokeStyle:GROOVE, StrokeStyle:INSET, StrokeStyle:OUTSET
	]);

	## Returns the underlying Suit [Theme] for View binding.
	Function of Theme is getTheme(){ return theme; }

	## Returns all 9 [Material]s from [theme] for editor anchor choices.
	held Function of Array of Material is materialsForTheme(Theme is theme){
		return Array([
			theme:background, theme:panel, theme:surface,
			theme:button, theme:groove, theme:layer,
			theme:foreground, theme:highlight, theme:accent
		]);
	}

	## Returns all 9 [Material]s from the active [theme].
	Function of Array of Material is allThemeMaterials(){
		return ShowcaseThemeAdapter:materialsForTheme(theme: theme);
	}

	replace Function is applyMode(ShowcaseThemeMode is mode){
		:mode: mode;
		local ThemePreset is preset: if({ mode == ShowcaseThemeMode:DARK }, { ThemePreset:DARK }, { ThemePreset:LIGHT });
		theme:applyPreset(preset: preset);
	}

	replace Function of ShowcaseThemeMode is currentMode(){ return mode; }
	replace Function of Float is cursorWidthPt(){ return theme:cursor:getWidthPt(); }
	replace Function of Boolean is isCursorSecondaryColorSet(){ return theme:cursor:isSecondaryColorSet(); }

	replace Function of Int is cursorSecondaryColorArgb(Int is fallbackArgb){
		return if({ theme:cursor:isSecondaryColorSet() }, { theme:cursor:getSecondaryColor():toArgb() }, { fallbackArgb });
	}

	replace Function of Int is cursorStyleIndex(){
		local Int is idx: 0;
		times curStyles:length() { (Int is i)
			if { curStyles:get(index: i) == theme:cursor:style } then { idx: i; }
		}
		return idx;
	}

	replace Function is setCursorWidth(Float is v){
		theme:cursor:widthPt: v;
		theme:cursor:hasWidth: true;
	}

	replace Function is setCursorPrimaryColorArgb(Int is argb){
		theme:cursor:lineColor: Color:fromArgb(argb: argb);
		theme:cursor:hasColor: true;
	}

	replace Function is setCursorSecondaryColorArgb(Int is argb){
		theme:cursor:secondaryColor: Color:fromArgb(argb: argb);
		theme:cursor:hasSecondaryColor: true;
	}

	replace Function is setCursorSecondaryEnabled(Boolean is next, Int is fallbackArgb){
		theme:cursor:hasSecondaryColor: next;
		if { next && theme:cursor:secondaryColor:alpha() == 0 } then {
			theme:cursor:secondaryColor: Color:fromArgb(argb: fallbackArgb);
		}
	}

	replace Function is selectCursorStyle(Int is idx){
		if { idx >= 0 && idx < curStyles:length() } then {
			theme:cursor:style: curStyles:get(index: idx);
			theme:cursor:hasStyle: true;
		}
	}

	replace Function is setTintColorArgb(String is key, Int is argb){
		theme:tints:setByName(name: key, fill: SolidFill(colorA: Color:fromArgb(argb: argb)) as FillStyle);
	}

	replace Function is setBaseTextPt(Float is v){ theme:sizes:baseTextPt: v; }
	replace Function is setControlPaddingPt(Float is v){ theme:sizes:controlPaddingPt: v; }
	replace Function is setCompactControlPaddingPt(Float is v){ theme:sizes:compactControlPaddingPt: v; }
	replace Function is setScrollbarSizePt(Float is v){ theme:sizes:scrollbarSizePt: v; }
	replace Function is setCompactScrollbarSizePt(Float is v){ theme:sizes:compactScrollbarSizePt: v; }
	replace Function is setContainerSpacingPt(Float is v){ theme:sizes:containerSpacingPt: v; }
	replace Function is setContainerPaddingPt(Float is v){ theme:sizes:containerPaddingPt: v; }
	replace Function is setDividerRatio(Float is v){ theme:sizes:dividerRatio: v; }

	local Function of EffectConfig is effectForKey(String is effectKey){
		return match [
			{ effectKey == 'hover' }:  { theme:effects:hover },
			{ effectKey == 'focus' }:  { theme:effects:focus },
			{ effectKey == 'press' }:  { theme:effects:press },
			else:                      { theme:effects:active }
		];
	}

	replace Function is setEffectBrightness(String is effectKey, Float is v){
		effectForKey(effectKey: effectKey):brightness: v / 100.0;
	}

	replace Function is setEffectSaturation(String is effectKey, Float is v){
		effectForKey(effectKey: effectKey):saturationShift: v / 100.0;
	}

	replace Function is setEffectTint(String is effectKey, Float is v){
		effectForKey(effectKey: effectKey):tintShiftDeg: v;
	}

	replace Function of Int is hintTintArgb(){
		return theme:tints:hint:baseColorA():toArgb();
	}
}
