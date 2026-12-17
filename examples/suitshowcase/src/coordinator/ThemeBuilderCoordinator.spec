#! Package suitshowcase:coordinator
#! Sub-Coordinator owning ThemeBuilderView edits to theme materials, cursor, tints, sizes, and effects.

Class of IThemeBuilderCoordinator is ThemeBuilderCoordinator{
	replace [String] is namespace: ['suitshowcase', 'coordinator'];

	merge [[String]] is using: [
		['base', 'signal', TextEmitter],
		['base', 'fabric', Color],
		['suitshowcase', 'coordinator', 'interfaces', [IThemeBuilderCoordinator, IThemePort, NoOpThemePort]]
	];

	IThemePort is themePort: NoOpThemePort();
	Function is onRedraw: local Function(){};

	local TextEmitter is curWidthEm: (initial: '');
	local Color is fallbackSecCol: (r: 220, g: 120, b: 60);

	replace Function is init(IThemePort is themePort: NoOpThemePort(), Function is onRedraw: local Function(){}){
		:themePort: themePort;
		:onRedraw: onRedraw;
		curWidthEm:emit(value: "{{themePort:cursorWidthPt()}} pt");
	}

	replace Function of TextEmitter is cursorWidthText(){ return curWidthEm; }

	replace Function of Color is initialSecondaryCursorColor(){
		return Color:fromArgb(argb: themePort:cursorSecondaryColorArgb(fallbackArgb: fallbackSecCol:toArgb()));
	}

	replace Function of Int is initialCursorStyleIndex(){
		return themePort:cursorStyleIndex();
	}

	replace Function is onEdited(){ onRedraw(); }
	replace Function is onTabChanged(Int is _idx){ onRedraw(); }

	replace Function is setCursorWidth(Float is v){
		themePort:setCursorWidth(v: v);
		curWidthEm:emit(value: "{{v}} pt");
	}

	replace Function is setCursorPrimaryColor(Color is nextCol){
		themePort:setCursorPrimaryColorArgb(argb: nextCol:toArgb());
		onRedraw();
	}

	replace Function is setCursorSecondaryColor(Color is nextCol){
		themePort:setCursorSecondaryColorArgb(argb: nextCol:toArgb());
		onRedraw();
	}

	replace Function is setCursorSecondaryEnabled(Boolean is next){
		themePort:setCursorSecondaryEnabled(next: next, fallbackArgb: fallbackSecCol:toArgb());
		onRedraw();
	}

	replace Function is selectCursorStyle(Int is idx){
		themePort:selectCursorStyle(idx: idx);
		onRedraw();
	}

	replace Function is setTintColor(String is key, Color is nextCol){
		themePort:setTintColorArgb(key: key, argb: nextCol:toArgb());
		onRedraw();
	}

	replace Function is setTintPositive(Color is nextCol){ setTintColor(key: 'positive', nextCol: nextCol); }
	replace Function is setTintNegative(Color is nextCol){ setTintColor(key: 'negative', nextCol: nextCol); }
	replace Function is setTintNeutral(Color is nextCol){ setTintColor(key: 'neutral', nextCol: nextCol); }
	replace Function is setTintAlert(Color is nextCol){ setTintColor(key: 'alert', nextCol: nextCol); }
	replace Function is setTintHint(Color is nextCol){ setTintColor(key: 'hint', nextCol: nextCol); }
	replace Function is setTintPassive(Color is nextCol){ setTintColor(key: 'passive', nextCol: nextCol); }

	replace Function is setBaseTextPt(Float is v){ themePort:setBaseTextPt(v: v); onRedraw(); }
	replace Function is setControlPaddingPt(Float is v){ themePort:setControlPaddingPt(v: v); onRedraw(); }
	replace Function is setCompactControlPaddingPt(Float is v){ themePort:setCompactControlPaddingPt(v: v); onRedraw(); }
	replace Function is setScrollbarSizePt(Float is v){ themePort:setScrollbarSizePt(v: v); onRedraw(); }
	replace Function is setCompactScrollbarSizePt(Float is v){ themePort:setCompactScrollbarSizePt(v: v); onRedraw(); }
	replace Function is setContainerSpacingPt(Float is v){ themePort:setContainerSpacingPt(v: v); onRedraw(); }
	replace Function is setContainerPaddingPt(Float is v){ themePort:setContainerPaddingPt(v: v); onRedraw(); }
	replace Function is setDividerRatio(Float is v){ themePort:setDividerRatio(v: v); onRedraw(); }

	local Function is setEffectBrightness(String is effectKey, Float is v){ themePort:setEffectBrightness(effectKey: effectKey, v: v); onRedraw(); }
	local Function is setEffectSaturation(String is effectKey, Float is v){ themePort:setEffectSaturation(effectKey: effectKey, v: v); onRedraw(); }
	local Function is setEffectTint(String is effectKey, Float is v){ themePort:setEffectTint(effectKey: effectKey, v: v); onRedraw(); }

	replace Function is setHoverBrightness(Float is v){ setEffectBrightness(effectKey: 'hover', v: v); }
	replace Function is setHoverSaturation(Float is v){ setEffectSaturation(effectKey: 'hover', v: v); }
	replace Function is setHoverTint(Float is v){ setEffectTint(effectKey: 'hover', v: v); }

	replace Function is setFocusBrightness(Float is v){ setEffectBrightness(effectKey: 'focus', v: v); }
	replace Function is setFocusSaturation(Float is v){ setEffectSaturation(effectKey: 'focus', v: v); }
	replace Function is setFocusTint(Float is v){ setEffectTint(effectKey: 'focus', v: v); }

	replace Function is setPressBrightness(Float is v){ setEffectBrightness(effectKey: 'press', v: v); }
	replace Function is setPressSaturation(Float is v){ setEffectSaturation(effectKey: 'press', v: v); }
	replace Function is setPressTint(Float is v){ setEffectTint(effectKey: 'press', v: v); }

	replace Function is setActiveBrightness(Float is v){ setEffectBrightness(effectKey: 'active', v: v); }
	replace Function is setActiveSaturation(Float is v){ setEffectSaturation(effectKey: 'active', v: v); }
	replace Function is setActiveTint(Float is v){ setEffectTint(effectKey: 'active', v: v); }
}
