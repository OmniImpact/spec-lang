#! Package suitshowcase:coordinator
#! Sub-Coordinator owning ThemeBuilderView edits to theme materials, cursor, tints, sizes, and effects.

Class of IThemeBuilderCoordinator is ThemeBuilderCoordinator{
	replace [String] is namespace: ['suitshowcase', 'coordinator'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'signal', TextEmitter],
		['base', 'fabric', [Color, FillStyle, SolidFill, StrokeStyle]],
		['base', 'suit', [Theme, Material, EffectConfig]],
		['suitshowcase', 'coordinator', 'interfaces', IThemeBuilderCoordinator]
	];

	Theme is theme: ();
	Function is onRedraw: local Function(){};

	local TextEmitter is curWidthEm: (initial: '');
	local Color is fallbackSecCol: (r: 220, g: 120, b: 60);
	local Array of StrokeStyle is curStyles: Array([
		StrokeStyle:SINGLE, StrokeStyle:DOUBLE, StrokeStyle:BEVEL,
		StrokeStyle:GROOVE, StrokeStyle:INSET, StrokeStyle:OUTSET
	]);

	replace Function is init(Theme is theme: (), Function is onRedraw: local Function(){}){
		:theme: theme;
		:onRedraw: onRedraw;
		curWidthEm:emit(value: "{{theme:cursor:getWidthPt()}} pt");
	}

	replace Function of Theme is getTheme(){ return theme; }

	replace Function of Array of Material is allThemeMaterials(){
		return Array([
			theme:background, theme:panel, theme:surface,
			theme:button, theme:groove, theme:layer,
			theme:foreground, theme:highlight, theme:accent
		]);
	}

	replace Function of TextEmitter is cursorWidthText(){ return curWidthEm; }

	replace Function of Color is initialSecondaryCursorColor(){
		return if({ theme:cursor:isSecondaryColorSet() }, { theme:cursor:getSecondaryColor() }, { fallbackSecCol });
	}

	replace Function of Int is initialCursorStyleIndex(){
		local Int is idx: 0;
		times curStyles:length() { (Int is i)
			if { curStyles:get(index: i) == theme:cursor:style } then { idx: i; }
		}
		return idx;
	}

	replace Function is onEdited(){ onRedraw(); }
	replace Function is onTabChanged(Int is _idx){ onRedraw(); }

	replace Function is setCursorWidth(Float is v){
		theme:cursor:widthPt: v;
		theme:cursor:hasWidth: true;
		curWidthEm:emit(value: "{{v}} pt");
	}

	replace Function is setCursorPrimaryColor(Color is nextCol){
		theme:cursor:lineColor: nextCol;
		theme:cursor:hasColor: true;
		onRedraw();
	}

	replace Function is setCursorSecondaryColor(Color is nextCol){
		theme:cursor:secondaryColor: nextCol;
		theme:cursor:hasSecondaryColor: true;
		onRedraw();
	}

	replace Function is setCursorSecondaryEnabled(Boolean is next){
		theme:cursor:hasSecondaryColor: next;
		if { next && theme:cursor:secondaryColor:alpha() == 0 } then {
			theme:cursor:secondaryColor: fallbackSecCol;
		}
		onRedraw();
	}

	replace Function is selectCursorStyle(Int is idx){
		if { idx >= 0 && idx < curStyles:length() } then {
			theme:cursor:style: curStyles:get(index: idx);
			theme:cursor:hasStyle: true;
			onRedraw();
		}
	}

	replace Function is setTintColor(String is key, Color is nextCol){
		theme:tints:setByName(name: key, fill: SolidFill(colorA: nextCol) as FillStyle);
		onRedraw();
	}

	replace Function is setTintPositive(Color is nextCol){ setTintColor(key: 'positive', nextCol: nextCol); }
	replace Function is setTintNegative(Color is nextCol){ setTintColor(key: 'negative', nextCol: nextCol); }
	replace Function is setTintNeutral(Color is nextCol){ setTintColor(key: 'neutral', nextCol: nextCol); }
	replace Function is setTintAlert(Color is nextCol){ setTintColor(key: 'alert', nextCol: nextCol); }
	replace Function is setTintHint(Color is nextCol){ setTintColor(key: 'hint', nextCol: nextCol); }
	replace Function is setTintPassive(Color is nextCol){ setTintColor(key: 'passive', nextCol: nextCol); }

	replace Function is setBaseTextPt(Float is v){ theme:sizes:baseTextPt: v; onRedraw(); }
	replace Function is setControlPaddingPt(Float is v){ theme:sizes:controlPaddingPt: v; onRedraw(); }
	replace Function is setCompactControlPaddingPt(Float is v){ theme:sizes:compactControlPaddingPt: v; onRedraw(); }
	replace Function is setScrollbarSizePt(Float is v){ theme:sizes:scrollbarSizePt: v; onRedraw(); }
	replace Function is setCompactScrollbarSizePt(Float is v){ theme:sizes:compactScrollbarSizePt: v; onRedraw(); }
	replace Function is setContainerSpacingPt(Float is v){ theme:sizes:containerSpacingPt: v; onRedraw(); }
	replace Function is setContainerPaddingPt(Float is v){ theme:sizes:containerPaddingPt: v; onRedraw(); }
	replace Function is setDividerRatio(Float is v){ theme:sizes:dividerRatio: v; onRedraw(); }

	local Function is setEffectBrightness(EffectConfig is cfg, Float is v){ cfg:brightness: v / 100.0; onRedraw(); }
	local Function is setEffectSaturation(EffectConfig is cfg, Float is v){ cfg:saturationShift: v / 100.0; onRedraw(); }
	local Function is setEffectTint(EffectConfig is cfg, Float is v){ cfg:tintShiftDeg: v; onRedraw(); }

	replace Function is setHoverBrightness(Float is v){ setEffectBrightness(cfg: theme:effects:hover, v: v); }
	replace Function is setHoverSaturation(Float is v){ setEffectSaturation(cfg: theme:effects:hover, v: v); }
	replace Function is setHoverTint(Float is v){ setEffectTint(cfg: theme:effects:hover, v: v); }

	replace Function is setFocusBrightness(Float is v){ setEffectBrightness(cfg: theme:effects:focus, v: v); }
	replace Function is setFocusSaturation(Float is v){ setEffectSaturation(cfg: theme:effects:focus, v: v); }
	replace Function is setFocusTint(Float is v){ setEffectTint(cfg: theme:effects:focus, v: v); }

	replace Function is setPressBrightness(Float is v){ setEffectBrightness(cfg: theme:effects:press, v: v); }
	replace Function is setPressSaturation(Float is v){ setEffectSaturation(cfg: theme:effects:press, v: v); }
	replace Function is setPressTint(Float is v){ setEffectTint(cfg: theme:effects:press, v: v); }

	replace Function is setActiveBrightness(Float is v){ setEffectBrightness(cfg: theme:effects:active, v: v); }
	replace Function is setActiveSaturation(Float is v){ setEffectSaturation(cfg: theme:effects:active, v: v); }
	replace Function is setActiveTint(Float is v){ setEffectTint(cfg: theme:effects:active, v: v); }
}
