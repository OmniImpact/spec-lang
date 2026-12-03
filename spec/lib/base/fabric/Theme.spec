#! Package base:fabric
#! Theme tokens derived from base [Color]s (background, surface, primary, secondary, accent, highlight, detail, positive, negative, neutral).

Class is Theme{
	replace [String] is namespace: ['base', 'fabric'];

	merge [[String]] is using: [
		['base', 'sys', Conditional],
		['base', 'sys', as Loops()],
		['base', 'core', Result],
		['base', 'struct', Array],
		['base', 'data', Json],
		['base', 'data', JsonNumber],
		['base', 'data', JsonBool],
		['base', 'fabric', Color],
		['base', 'fabric', ThemePreset],
		['base', 'fabric', LineWidthStyle],
		['base', 'fabric', LineColorStyle],
		['base', 'fabric', ShadowStyle],
		['base', 'fabric', LineStyle],
		['base', 'fabric', BorderStyleBox],
		['base', 'fabric', StrokeStyle],
		['base', 'fabric', FillMode],
		['base', 'fabric', GradientBounds],
		['base', 'fabric', FillStyle],
		['base', 'fabric', FillStyleParams],
		['base', 'fabric', as FillStyleRegistry()],
		['base', 'fabric', SolidFill],
		['base', 'fabric', LinearFill],
		['base', 'fabric', PerlinFill]
	];

	## Baseline theme colors
	Color is background: Color(r: 26, g: 28, b: 34);
	Color is surface: Color(r: 38, g: 41, b: 49);
	Color is primary: Color(r: 232, g: 235, b: 240);
	Color is secondary: Color(r: 152, g: 152, b: 152);
	Color is accent: Color(r: 85, g: 85, b: 85);
	Color is highlight: Color(r: 130, g: 130, b: 130);
	Color is detail: Color(r: 76, g: 76, b: 76);
	Color is positive: Color(r: 76, g: 175, b: 80);
	Color is negative: Color(r: 239, g: 83, b: 80);
	Color is neutral: Color(r: 146, g: 152, b: 166);

	## Derived ARGB surface/foreground/syntax tokens (populated by deriveTokens)
	Int is windowBg: 0;
	Int is surfaceBg: 0;
	Int is toolbarBg: 0;
	Int is tabBarBg: 0;
	Int is toolbarBorder: 0;
	Int is menuBg: 0;
	Int is menuBorder: 0;
	Int is hoverBg: 0;
	Int is activeBg: 0;
	Int is panelBg: 0;
	Int is panelBorder: 0;
	Int is buttonBorder: 0;
	Int is customPanelBorderColor: 0;
	Int is customDividerColor: 0;
	Int is customButtonBorderColor: 0;
	FillStyle is surfaceFill: SolidFill();
	FillStyle is buttonFill: SolidFill();
	Boolean is customSurfaceFill: false;
	Boolean is customButtonFill: false;
	Float is hoverBrightness: 0.08;
	Float is hoverTintShiftDeg: 0.0;
	Float is hoverSaturationShift: 0.0;
	Float is selectedBrightness: 0.22;
	Float is selectedTintShiftDeg: 0.0;
	Float is selectedSaturationShift: 0.0;
	Float is focusBrightness: 0.14;
	Float is focusTintShiftDeg: 0.0;
	Float is focusSaturationShift: 0.0;
	Int is textPrimary: 0;
	Int is textMuted: 0;
	Int is textAccent: 0;
	Int is positiveColor: 0;
	Int is negativeColor: 0;
	Int is synKeyword: 0;
	Int is synType: 0;
	Int is synString: 0;
	Int is synNumber: 0;
	Int is synComment: 0;
	Int is synPunct: 0;
	Int is synHeading: 0;
	held Float is DEFAULT_BASE_TEXT_PT: 10.0;
	held Float is MIN_BASE_TEXT_PT: 8.0;
	held Float is MAX_BASE_TEXT_PT: 20.0;
	held Float is DEFAULT_BASE_PADDING_PT: 4.0;
	held Float is MIN_BASE_PADDING_PT: 1.0;
	held Float is MAX_BASE_PADDING_PT: 24.0;
	held Float is DEFAULT_BORDER_THICKNESS_PT: 0.7;
	held Float is DEFAULT_DIVIDER_THICKNESS_PT: 0.5;

	Float is toolbarHeightPt: 0.0;
	Float is menuItemHeightPt: 0.0;
	Float is basePaddingPt: Theme:DEFAULT_BASE_PADDING_PT;
	Float is paddingTinyPt: 0.0;
	Float is paddingSmallPt: 0.0;
	Float is paddingPt: 0.0;
	Float is paddingMediumPt: 0.0;
	Float is paddingLargePt: 0.0;
	Float is sectionPaddingPt: 0.0;
	Float is dialogPaddingPt: 0.0;
	Float is buttonMinWidthPt: 0.0;
	Float is buttonHeightPt: 0.0;
	Float is inputMinWidthPt: 0.0;
	Float is inputHeightPt: 0.0;
	Float is tabBarHeightPt: 0.0;
	Float is tabMinWidthPt: 0.0;
	Float is tabMaxWidthPt: 0.0;
	Float is barHeightPt: 0.0;
	Float is scrollbarWidthPt: 0.0;
	Float is splitterSpacingPt: 0.0;
	Float is panelMinSizePt: 0.0;
	Float is iconSizePt: 0.0;
	Float is lineGapPt: 0.0;
	Float is editorPadPt: 0.0;
	Float is borderThicknessPt: 0.0;
	Float is lineThicknessPt: 0.0;
	String is borderStyle: 'solid';
	StrokeStyle is panelBorderStyle: StrokeStyle:SINGLE;
	Float is panelBorderThicknessPt: 0.0;
	Float is panelCornerRadiusPt: 0.0;
	Float is panelShadowBlurPt: 0.0;
	Float is panelShadowOffsetXPt: 0.0;
	Float is panelShadowOffsetYPt: 0.0;
	Float is panelInnerShadowBlurPt: 0.0;
	Float is panelInnerShadowOffsetXPt: 0.0;
	Float is panelInnerShadowOffsetYPt: 0.0;
	StrokeStyle is dividerStyle: StrokeStyle:SINGLE;
	Float is dividerThicknessPt: 0.0;
	StrokeStyle is buttonBorderStyle: StrokeStyle:SINGLE;
	Float is buttonBorderThicknessPt: 0.0;
	Float is buttonCornerRadiusPt: 0.0;
	Float is buttonShadowBlurPt: 0.0;
	Float is buttonShadowOffsetXPt: 0.0;
	Float is buttonShadowOffsetYPt: 0.0;
	Boolean is layeredSurfaceShadow: true;
	Float is layeredShadowBlurPt: 0.5;
	Float is layeredShadowOffsetXPt: 0.0;
	Float is layeredShadowOffsetYPt: 0.5;
	Float is layeredShadowSpreadPt: 0.5;
	Boolean is customLayeredShadowColor: false;
	Int is layeredShadowColor: 0;
	Float is uiScaleFactor: 1.0;
	Float is baseTextPt: Theme:DEFAULT_BASE_TEXT_PT;
	Float is textTinyPt: 0.0;
	Float is textSmallPt: 0.0;
	Float is textPt: 0.0;
	Float is textMediumPt: 0.0;
	Float is textLargePt: 0.0;
	Boolean is customMetrics: false;

	## Initializes a new [Theme] instance with [preset].
	replace Function is init(String is preset: 'dark'){
		:applyPreset(preset: Theme:presetFromString(name: preset));
	}

	## Computes/returns presets (`Array of ThemePreset`).
	held Function of Array of ThemePreset is presets(){
		return Array([ThemePreset:LIGHT, ThemePreset:DARK, ThemePreset:MARBLE]);
	}

	## Computes/returns preset label (`String`) from [preset].
	held Function of String is presetLabel(ThemePreset is preset){
		return Conditional:match(on: preset, when: [
			ThemePreset:LIGHT: { 'Light' },
			ThemePreset:DARK: { 'Dark' },
			ThemePreset:MARBLE: { 'Marble' }
		]);
	}

	## Computes/returns preset id (`String`) from [preset].
	held Function of String is presetId(ThemePreset is preset){
		return Conditional:match(on: preset, when: [
			ThemePreset:LIGHT: { 'light' },
			ThemePreset:DARK: { 'dark' },
			ThemePreset:MARBLE: { 'marble' }
		]);
	}

	## Computes/returns preset from string (`ThemePreset`) from [name].
	held Function of ThemePreset is presetFromString(String is name){
		local String is low: name:toLower();
		return Conditional:if(
			check: { low == 'light' || low == 'light_grayscale' },
			then: { ThemePreset:LIGHT },
			else: {
				Conditional:if(
					check: { low == 'marble' },
					then: { ThemePreset:MARBLE },
					else: { ThemePreset:DARK }
				)
			}
		);
	}

	## Computes/returns for preset (`Theme`) from [preset], [baseTextPt].
	held Function of Theme is forPreset(ThemePreset is preset, Float is baseTextPt: Theme:DEFAULT_BASE_TEXT_PT){
		local Theme is t: Theme();
		t:setBaseTextPt(pt: baseTextPt);
		t:applyPreset(preset: preset);
		return t;
	}

	## Sets base text pt using [pt].
	Function is setBaseTextPt(Float is pt){
		local Float is clamped: if({ pt < Theme:MIN_BASE_TEXT_PT }, { Theme:MIN_BASE_TEXT_PT }, { if({ pt > Theme:MAX_BASE_TEXT_PT }, { Theme:MAX_BASE_TEXT_PT }, { pt }) });
		if({ clamped != baseTextPt }, {
			:baseTextPt: clamped;
			if({ !customMetrics }, {
				:deriveMetrics();
			}, {
				:textTinyPt: clamped * 0.25;
				:textSmallPt: clamped * 0.5;
				:textPt: clamped;
				:textMediumPt: clamped * 1.5;
				:textLargePt: clamped * 2.0;
			});
		});
		:deriveColors();
	}

	## Sets base padding pt using [pt].
	Function is setBasePaddingPt(Float is pt){
		local Float is clamped: if({ pt < Theme:MIN_BASE_PADDING_PT }, { Theme:MIN_BASE_PADDING_PT }, { if({ pt > Theme:MAX_BASE_PADDING_PT }, { Theme:MAX_BASE_PADDING_PT }, { pt }) });
		if({ clamped != basePaddingPt }, {
			:basePaddingPt: clamped;
			if({ !customMetrics }, {
				:deriveMetrics();
			}, {
				:paddingTinyPt: clamped * 0.25;
				:paddingSmallPt: clamped * 0.5;
				:paddingPt: clamped;
				:paddingMediumPt: clamped * 1.5;
				:paddingLargePt: clamped * 2.0;
			});
		});
	}

	## Sets section padding pt using [pt].
	Function is setSectionPaddingPt(Float is pt){
		:customMetrics: true;
		:sectionPaddingPt: if({ pt < 0.0 }, { 0.0 }, { if({ pt > 32.0 }, { 32.0 }, { pt }) });
	}

	## Sets dialog padding pt using [pt].
	Function is setDialogPaddingPt(Float is pt){
		:customMetrics: true;
		:dialogPaddingPt: if({ pt < 0.0 }, { 0.0 }, { if({ pt > 32.0 }, { 32.0 }, { pt }) });
	}

	## Sets splitter spacing pt using [pt].
	Function is setSplitterSpacingPt(Float is pt){
		:customMetrics: true;
		:splitterSpacingPt: if({ pt < 1.0 }, { 1.0 }, { if({ pt > 24.0 }, { 24.0 }, { pt }) });
	}

	## Sets line gap pt using [pt].
	Function is setLineGapPt(Float is pt){
		:customMetrics: true;
		:lineGapPt: if({ pt < 0.0 }, { 0.0 }, { if({ pt > 24.0 }, { 24.0 }, { pt }) });
	}

	## Sets editor pad pt using [pt].
	Function is setEditorPadPt(Float is pt){
		:customMetrics: true;
		:editorPadPt: if({ pt < 0.0 }, { 0.0 }, { if({ pt > 32.0 }, { 32.0 }, { pt }) });
	}

	## Sets ui scale factor using [factor].
	Function is setUiScaleFactor(Float is factor){
		:uiScaleFactor: if({ factor > 0.0 }, { factor }, { 1.0 });
	}

	## Sets border thickness pt using [pt].
	Function is setBorderThicknessPt(Float is pt){
		:borderThicknessPt: if({ pt < 0.0 }, { 0.0 }, { pt });
	}

	## Sets border style using [style].
	Function is setBorderStyle(String is style){
		:borderStyle: style;
		if({ style == 'none' }, {
			:borderThicknessPt: 0.0;
		}, {
		if({ style == 'bold' }, {
			:borderThicknessPt: Theme:DEFAULT_BORDER_THICKNESS_PT * 2.0;
		}, {
			:borderThicknessPt: Theme:DEFAULT_BORDER_THICKNESS_PT;
		}); });
		if({ !customMetrics }, {
			:panelBorderThicknessPt: borderThicknessPt;
			:dividerThicknessPt: if({ style == 'none' }, { 0.0 }, { if({ style == 'bold' }, { Theme:DEFAULT_DIVIDER_THICKNESS_PT * 2.0 }, { Theme:DEFAULT_DIVIDER_THICKNESS_PT }) });
			:buttonBorderThicknessPt: borderThicknessPt;
		});
		:deriveColors();
	}

	## Sets panel border style using [style].
	Function is setPanelBorderStyle(StrokeStyle is style){
		:customMetrics: true;
		:panelBorderStyle: style;
		if({ style == StrokeStyle:NONE }, {
			:panelBorderThicknessPt: 0.0;
		}, {
		if({ panelBorderThicknessPt <= 0.0 }, {
			:panelBorderThicknessPt: Theme:DEFAULT_BORDER_THICKNESS_PT;
		}); });
	}

	## Sets panel border thickness pt using [pt].
	Function is setPanelBorderThicknessPt(Float is pt){
		:customMetrics: true;
		:panelBorderThicknessPt: if({ pt < 0.0 }, { 0.0 }, { if({ pt > 12.0 }, { 12.0 }, { pt }) });
	}

	## Sets panel corner radius pt using [pt].
	Function is setPanelCornerRadiusPt(Float is pt){
		:customMetrics: true;
		:panelCornerRadiusPt: if({ pt < 0.0 }, { 0.0 }, { if({ pt > 24.0 }, { 24.0 }, { pt }) });
	}

	## Sets panel shadow blur pt using [pt].
	Function is setPanelShadowBlurPt(Float is pt){
		:customMetrics: true;
		:panelShadowBlurPt: if({ pt < 0.0 }, { 0.0 }, { if({ pt > 24.0 }, { 24.0 }, { pt }) });
	}

	## Sets panel shadow offset x pt using [pt].
	Function is setPanelShadowOffsetXPt(Float is pt){
		:customMetrics: true;
		:panelShadowOffsetXPt: if({ pt < -16.0 }, { -16.0 }, { if({ pt > 16.0 }, { 16.0 }, { pt }) });
	}

	## Sets panel shadow offset y pt using [pt].
	Function is setPanelShadowOffsetYPt(Float is pt){
		:customMetrics: true;
		:panelShadowOffsetYPt: if({ pt < -16.0 }, { -16.0 }, { if({ pt > 16.0 }, { 16.0 }, { pt }) });
	}

	## Sets panel inner shadow blur pt using [pt].
	Function is setPanelInnerShadowBlurPt(Float is pt){
		:customMetrics: true;
		:panelInnerShadowBlurPt: if({ pt < 0.0 }, { 0.0 }, { if({ pt > 24.0 }, { 24.0 }, { pt }) });
	}

	## Sets panel inner shadow offset x pt using [pt].
	Function is setPanelInnerShadowOffsetXPt(Float is pt){
		:customMetrics: true;
		:panelInnerShadowOffsetXPt: if({ pt < -16.0 }, { -16.0 }, { if({ pt > 16.0 }, { 16.0 }, { pt }) });
	}

	## Sets panel inner shadow offset y pt using [pt].
	Function is setPanelInnerShadowOffsetYPt(Float is pt){
		:customMetrics: true;
		:panelInnerShadowOffsetYPt: if({ pt < -16.0 }, { -16.0 }, { if({ pt > 16.0 }, { 16.0 }, { pt }) });
	}

	## Sets divider style using [style].
	Function is setDividerStyle(StrokeStyle is style){
		:customMetrics: true;
		:dividerStyle: style;
		if({ style == StrokeStyle:NONE }, {
			:dividerThicknessPt: 0.0;
		}, {
		if({ dividerThicknessPt <= 0.0 }, {
			:dividerThicknessPt: Theme:DEFAULT_DIVIDER_THICKNESS_PT;
		}); });
	}

	## Sets divider thickness pt using [pt].
	Function is setDividerThicknessPt(Float is pt){
		:customMetrics: true;
		:dividerThicknessPt: if({ pt < 0.0 }, { 0.0 }, { if({ pt > 12.0 }, { 12.0 }, { pt }) });
	}

	## Sets button border style using [style].
	Function is setButtonBorderStyle(StrokeStyle is style){
		:customMetrics: true;
		:buttonBorderStyle: style;
		if({ style == StrokeStyle:NONE }, {
			:buttonBorderThicknessPt: 0.0;
		}, {
		if({ buttonBorderThicknessPt <= 0.0 }, {
			:buttonBorderThicknessPt: Theme:DEFAULT_BORDER_THICKNESS_PT;
		}); });
	}

	## Sets button border thickness pt using [pt].
	Function is setButtonBorderThicknessPt(Float is pt){
		:customMetrics: true;
		:buttonBorderThicknessPt: if({ pt < 0.0 }, { 0.0 }, { if({ pt > 12.0 }, { 12.0 }, { pt }) });
	}

	## Sets button corner radius pt using [pt].
	Function is setButtonCornerRadiusPt(Float is pt){
		:customMetrics: true;
		:buttonCornerRadiusPt: if({ pt < 0.0 }, { 0.0 }, { if({ pt > 20.0 }, { 20.0 }, { pt }) });
	}

	## Computes/returns layered shadow color argb (`Int`).
	Function of Int is layeredShadowColorArgb(){
		if({ customLayeredShadowColor }, { return layeredShadowColor; });
		return Color:fromArgb(argb: textPrimary):withAlpha(a: 0.1):toArgb();
	}

	## Computes/returns layered surface shadow style (`ShadowStyle`).
	Function of ShadowStyle is layeredSurfaceShadowStyle(){
		if({ !layeredSurfaceShadow }, {
			return ShadowStyle(blurPt: 0.0, offsetXPt: 0.0, offsetYPt: 0.0, spreadPt: 0.0, color: Color:fromArgb(argb: 0));
		});
		return ShadowStyle(
			blurPt: layeredShadowBlurPt,
			offsetXPt: layeredShadowOffsetXPt,
			offsetYPt: layeredShadowOffsetYPt,
			spreadPt: layeredShadowSpreadPt,
			color: Color:fromArgb(argb: :layeredShadowColorArgb())
		);
	}

	## Sets layered surface shadow using [enabled].
	Function is setLayeredSurfaceShadow(Boolean is enabled){
		:layeredSurfaceShadow: enabled;
	}

	## Sets layered shadow style using [shadow].
	Function is setLayeredShadowStyle(ShadowStyle is shadow){
		:layeredSurfaceShadow: shadow:isActive();
		:layeredShadowBlurPt: if({ shadow:blurPt < 0.0 }, { 0.0 }, { shadow:blurPt });
		:layeredShadowOffsetXPt: shadow:offsetXPt;
		:layeredShadowOffsetYPt: shadow:offsetYPt;
		:layeredShadowSpreadPt: shadow:spreadPt;
		:customLayeredShadowColor: true;
		:layeredShadowColor: shadow:shadowColor:toArgb();
	}

	## Executes clear layered shadow color.
	Function is clearLayeredShadowColor(){
		:customLayeredShadowColor: false;
		:layeredShadowColor: 0;
	}

	## Sets button shadow blur pt using [pt].
	Function is setButtonShadowBlurPt(Float is pt){
		:customMetrics: true;
		:buttonShadowBlurPt: if({ pt < 0.0 }, { 0.0 }, { if({ pt > 20.0 }, { 20.0 }, { pt }) });
	}

	## Sets button shadow offset x pt using [pt].
	Function is setButtonShadowOffsetXPt(Float is pt){
		:customMetrics: true;
		:buttonShadowOffsetXPt: if({ pt < -16.0 }, { -16.0 }, { if({ pt > 16.0 }, { 16.0 }, { pt }) });
	}

	## Sets button shadow offset y pt using [pt].
	Function is setButtonShadowOffsetYPt(Float is pt){
		:customMetrics: true;
		:buttonShadowOffsetYPt: if({ pt < -16.0 }, { -16.0 }, { if({ pt > 16.0 }, { 16.0 }, { pt }) });
	}

	## Computes/returns border px (`Int`) from [scaleFactor].
	Function of Int is borderPx(Float is scaleFactor: 1.0){
		if({ borderStyle == 'none' || borderThicknessPt <= 0.0 }, { return 0; });
		local Float is sf: if({ scaleFactor > 0.0 }, { scaleFactor }, { 1.0 });
		local Int is px: ((borderThicknessPt * uiScaleFactor * sf) + 0.5) as Int;
		return if({ px < 1 }, { 1 }, { px });
	}

	## Computes/returns panel border px (`Int`) from [scaleFactor].
	Function of Int is panelBorderPx(Float is scaleFactor: 1.0){
		if({ panelBorderStyle == StrokeStyle:NONE || panelBorderThicknessPt <= 0.0 }, { return 0; });
		local Float is sf: if({ scaleFactor > 0.0 }, { scaleFactor }, { 1.0 });
		local Int is px: ((panelBorderThicknessPt * uiScaleFactor * sf) + 0.5) as Int;
		return if({ px < 1 }, { 1 }, { px });
	}

	## Computes/returns panel border px f (`Float`) from [scaleFactor].
	Function of Float is panelBorderPxF(Float is scaleFactor: 1.0){
		if({ panelBorderStyle == StrokeStyle:NONE || panelBorderThicknessPt <= 0.0 }, { return 0.0; });
		local Float is sf: if({ scaleFactor > 0.0 }, { scaleFactor }, { 1.0 });
		return panelBorderThicknessPt * uiScaleFactor * sf;
	}

	## Computes/returns divider px (`Int`) from [scaleFactor].
	Function of Int is dividerPx(Float is scaleFactor: 1.0){
		if({ dividerStyle == StrokeStyle:NONE || dividerThicknessPt <= 0.0 }, { return 0; });
		local Float is sf: if({ scaleFactor > 0.0 }, { scaleFactor }, { 1.0 });
		local Int is px: ((dividerThicknessPt * uiScaleFactor * sf) + 0.5) as Int;
		return if({ px < 1 }, { 1 }, { px });
	}

	## Computes/returns divider px f (`Float`) from [scaleFactor].
	Function of Float is dividerPxF(Float is scaleFactor: 1.0){
		if({ dividerStyle == StrokeStyle:NONE || dividerThicknessPt <= 0.0 }, { return 0.0; });
		local Float is sf: if({ scaleFactor > 0.0 }, { scaleFactor }, { 1.0 });
		return dividerThicknessPt * uiScaleFactor * sf;
	}

	## Computes/returns button border px (`Int`) from [scaleFactor].
	Function of Int is buttonBorderPx(Float is scaleFactor: 1.0){
		if({ buttonBorderStyle == StrokeStyle:NONE || buttonBorderThicknessPt <= 0.0 }, { return 0; });
		local Float is sf: if({ scaleFactor > 0.0 }, { scaleFactor }, { 1.0 });
		local Int is px: ((buttonBorderThicknessPt * uiScaleFactor * sf) + 0.5) as Int;
		return if({ px < 1 }, { 1 }, { px });
	}

	## Computes/returns button border px f (`Float`) from [scaleFactor].
	Function of Float is buttonBorderPxF(Float is scaleFactor: 1.0){
		if({ buttonBorderStyle == StrokeStyle:NONE || buttonBorderThicknessPt <= 0.0 }, { return 0.0; });
		local Float is sf: if({ scaleFactor > 0.0 }, { scaleFactor }, { 1.0 });
		return buttonBorderThicknessPt * uiScaleFactor * sf;
	}

	## Computes/returns panel border color argb (`Int`).
	Function of Int is panelBorderColorArgb(){
		return if({ customPanelBorderColor != 0 }, { customPanelBorderColor }, { textAccent });
	}

	## Computes/returns divider color argb (`Int`).
	Function of Int is dividerColorArgb(){
		return if({ customDividerColor != 0 }, { customDividerColor }, { toolbarBorder });
	}

	## Computes/returns button border color argb (`Int`).
	Function of Int is buttonBorderColorArgb(){
		return if({ customButtonBorderColor != 0 }, { customButtonBorderColor }, { buttonBorder });
	}

	## Computes/returns panel border config (`BorderStyleBox`).
	Function of BorderStyleBox is panelBorderConfig(){
		return BorderStyleBox(
			widthPt: panelBorderThicknessPt,
			color: Color:fromArgb(argb: :panelBorderColorArgb()),
			style: panelBorderStyle,
			radiusPt: panelCornerRadiusPt,
			shadow: ShadowStyle(blurPt: panelShadowBlurPt, offsetXPt: panelShadowOffsetXPt, offsetYPt: panelShadowOffsetYPt),
			innerShadow: ShadowStyle(blurPt: panelInnerShadowBlurPt, offsetXPt: panelInnerShadowOffsetXPt, offsetYPt: panelInnerShadowOffsetYPt, inset: true)
		);
	}

	## Computes/returns divider config (`LineStyle`).
	Function of LineStyle is dividerConfig(){
		return LineStyle(
			widthPt: dividerThicknessPt,
			color: Color:fromArgb(argb: :dividerColorArgb()),
			style: dividerStyle
		);
	}

	## Computes/returns button border config (`BorderStyleBox`).
	Function of BorderStyleBox is buttonBorderConfig(){
		return BorderStyleBox(
			widthPt: buttonBorderThicknessPt,
			color: Color:fromArgb(argb: :buttonBorderColorArgb()),
			style: buttonBorderStyle,
			radiusPt: buttonCornerRadiusPt,
			shadow: ShadowStyle(blurPt: buttonShadowBlurPt, offsetXPt: buttonShadowOffsetXPt, offsetYPt: buttonShadowOffsetYPt)
		);
	}

	## Sets panel border using [border].
	Function is setPanelBorder(BorderStyleBox is border){
		:customMetrics: true;
		if({ border:hasStyle }, { :setPanelBorderStyle(style: border:style); });
		if({ border:hasWidth }, { :setPanelBorderThicknessPt(pt: border:widthPt); });
		if({ border:hasColor }, { :customPanelBorderColor: border:lineColor:toArgb(); });
		if({ border:hasRadius }, { :setPanelCornerRadiusPt(pt: border:radiusPt); });
		if({ border:hasShadow }, {
			:setPanelShadowBlurPt(pt: border:shadow:blurPt);
			:setPanelShadowOffsetXPt(pt: border:shadow:offsetXPt);
			:setPanelShadowOffsetYPt(pt: border:shadow:offsetYPt);
		});
		if({ border:hasInnerShadow }, {
			:setPanelInnerShadowBlurPt(pt: border:innerShadow:blurPt);
			:setPanelInnerShadowOffsetXPt(pt: border:innerShadow:offsetXPt);
			:setPanelInnerShadowOffsetYPt(pt: border:innerShadow:offsetYPt);
		});
	}

	## Sets panel border using [line].
	Function is setPanelBorder(LineStyle is line){
		:customMetrics: true;
		if({ line:hasStyle }, { :setPanelBorderStyle(style: line:style); });
		if({ line:hasWidth }, { :setPanelBorderThicknessPt(pt: line:widthPt); });
		if({ line:hasColor }, { :customPanelBorderColor: line:lineColor:toArgb(); });
	}

	## Sets panel border using [width].
	Function is setPanelBorder(LineWidthStyle is width){
		if({ width:hasWidth }, { :setPanelBorderThicknessPt(pt: width:widthPt); });
	}

	## Sets panel border using [col].
	Function is setPanelBorder(LineColorStyle is col){
		if({ col:hasColor }, { :customPanelBorderColor: col:lineColor:toArgb(); });
	}

	## Sets panel border using [thicknessPt].
	Function is setPanelBorder(Float is thicknessPt){
		:setPanelBorderThicknessPt(pt: thicknessPt);
	}

	## Sets panel border using [thicknessPt].
	Function is setPanelBorder(Int is thicknessPt){
		:setPanelBorderThicknessPt(pt: thicknessPt as Float);
	}

	## Sets panel border using [color].
	Function is setPanelBorder(Color is color){
		:customPanelBorderColor: color:toArgb();
	}

	## Sets divider using [line].
	Function is setDivider(LineStyle is line){
		:customMetrics: true;
		if({ line:hasStyle }, { :setDividerStyle(style: line:style); });
		if({ line:hasWidth }, { :setDividerThicknessPt(pt: line:widthPt); });
		if({ line:hasColor }, { :customDividerColor: line:lineColor:toArgb(); });
	}

	## Sets divider using [width].
	Function is setDivider(LineWidthStyle is width){
		if({ width:hasWidth }, { :setDividerThicknessPt(pt: width:widthPt); });
	}

	## Sets divider using [col].
	Function is setDivider(LineColorStyle is col){
		if({ col:hasColor }, { :customDividerColor: col:lineColor:toArgb(); });
	}

	## Sets divider using [thicknessPt].
	Function is setDivider(Float is thicknessPt){
		:setDividerThicknessPt(pt: thicknessPt);
	}

	## Sets divider using [thicknessPt].
	Function is setDivider(Int is thicknessPt){
		:setDividerThicknessPt(pt: thicknessPt as Float);
	}

	## Sets divider using [color].
	Function is setDivider(Color is color){
		:customDividerColor: color:toArgb();
	}

	## Sets button border using [border].
	Function is setButtonBorder(BorderStyleBox is border){
		:customMetrics: true;
		if({ border:hasStyle }, { :setButtonBorderStyle(style: border:style); });
		if({ border:hasWidth }, { :setButtonBorderThicknessPt(pt: border:widthPt); });
		if({ border:hasColor }, { :customButtonBorderColor: border:lineColor:toArgb(); });
		if({ border:hasRadius }, { :setButtonCornerRadiusPt(pt: border:radiusPt); });
		if({ border:hasShadow }, {
			:setButtonShadowBlurPt(pt: border:shadow:blurPt);
			:setButtonShadowOffsetXPt(pt: border:shadow:offsetXPt);
			:setButtonShadowOffsetYPt(pt: border:shadow:offsetYPt);
		});
	}

	## Sets button border using [line].
	Function is setButtonBorder(LineStyle is line){
		:customMetrics: true;
		if({ line:hasStyle }, { :setButtonBorderStyle(style: line:style); });
		if({ line:hasWidth }, { :setButtonBorderThicknessPt(pt: line:widthPt); });
		if({ line:hasColor }, { :customButtonBorderColor: line:lineColor:toArgb(); });
	}

	## Sets button border using [width].
	Function is setButtonBorder(LineWidthStyle is width){
		if({ width:hasWidth }, { :setButtonBorderThicknessPt(pt: width:widthPt); });
	}

	## Sets button border using [col].
	Function is setButtonBorder(LineColorStyle is col){
		if({ col:hasColor }, { :customButtonBorderColor: col:lineColor:toArgb(); });
	}

	## Sets button border using [thicknessPt].
	Function is setButtonBorder(Float is thicknessPt){
		:setButtonBorderThicknessPt(pt: thicknessPt);
	}

	## Sets button border using [thicknessPt].
	Function is setButtonBorder(Int is thicknessPt){
		:setButtonBorderThicknessPt(pt: thicknessPt as Float);
	}

	## Sets button border using [color].
	Function is setButtonBorder(Color is color){
		:customButtonBorderColor: color:toArgb();
	}

	## Sets surface fill using [fill].
	Function is setSurfaceFill(FillStyle is fill){
		:customSurfaceFill: true;
		:surfaceFill: fill;
		:deriveColors();
	}

	## Sets button fill using [fill].
	Function is setButtonFill(FillStyle is fill){
		:customButtonFill: true;
		:buttonFill: fill;
	}

	## Sets hover effects using [brightness], [tintShiftDeg], [saturationShift].
	Function is setHoverEffects(Float is brightness: 0.08, Float is tintShiftDeg: 0.0, Float is saturationShift: 0.0){
		:customMetrics: true;
		:hoverBrightness: brightness;
		:hoverTintShiftDeg: tintShiftDeg;
		:hoverSaturationShift: saturationShift;
		:deriveColors();
	}

	## Sets selected effects using [brightness], [tintShiftDeg], [saturationShift].
	Function is setSelectedEffects(Float is brightness: 0.22, Float is tintShiftDeg: 0.0, Float is saturationShift: 0.0){
		:customMetrics: true;
		:selectedBrightness: brightness;
		:selectedTintShiftDeg: tintShiftDeg;
		:selectedSaturationShift: saturationShift;
		:deriveColors();
	}

	## Sets focus effects using [brightness], [tintShiftDeg], [saturationShift].
	Function is setFocusEffects(Float is brightness: 0.14, Float is tintShiftDeg: 0.0, Float is saturationShift: 0.0){
		:customMetrics: true;
		:focusBrightness: brightness;
		:focusTintShiftDeg: tintShiftDeg;
		:focusSaturationShift: saturationShift;
		:deriveColors();
	}

	local Function of FillStyle is applyStateEffects(FillStyle is baseFill, Boolean is selected, Boolean is hovered, Boolean is focused){
		if({ !selected && !hovered && !focused }, {
			return baseFill;
		});
		local Float is bri: baseFill:effectBrightness();
		local Float is tint: baseFill:effectTintShiftDeg();
		local Float is sat: baseFill:effectSaturationShift();
		if({ selected }, {
			bri: bri + selectedBrightness;
			tint: tint + selectedTintShiftDeg;
			sat: sat + selectedSaturationShift;
		});
		if({ focused }, {
			bri: bri + focusBrightness;
			tint: tint + focusTintShiftDeg;
			sat: sat + focusSaturationShift;
		});
		if({ hovered }, {
			bri: bri + hoverBrightness;
			tint: tint + hoverTintShiftDeg;
			sat: sat + hoverSaturationShift;
		});
		return baseFill:withEffects(brightness: bri, tintShiftDeg: tint, saturationShift: sat);
	}

	## Computes/returns resolve button fill (`FillStyle`) from [enabled], [selected], [hovered], [focused].
	Function of FillStyle is resolveButtonFill(Boolean is enabled, Boolean is selected, Boolean is hovered, Boolean is focused: false){
		if({ !enabled }, {
			return SolidFill(colorA: Color:fromArgb(argb: toolbarBg));
		});
		local FillStyle is baseFill: if({ customButtonFill }, { buttonFill }, {
			SolidFill(colorA: Color:fromArgb(argb: menuBg))
		});
		return :applyStateEffects(baseFill: baseFill, selected: selected, hovered: hovered, focused: focused);
	}

	## Resolves animated button fill using continuous [hoverT] and [pressT] in 0..1.
	Function of FillStyle is resolveButtonFillAnimated(Boolean is enabled, Boolean is selected, Float is hoverT, Float is pressT: 0.0, Boolean is focused: false){
		if({ !enabled }, {
			return SolidFill(colorA: Color:fromArgb(argb: toolbarBg));
		});
		local FillStyle is baseFill: if({ customButtonFill }, { buttonFill }, {
			SolidFill(colorA: Color:fromArgb(argb: menuBg))
		});
		if({ !selected && !focused && hoverT <= 0.001 && pressT <= 0.001 }, {
			return baseFill;
		});
		local Float is bri: baseFill:effectBrightness();
		local Float is tint: baseFill:effectTintShiftDeg();
		local Float is sat: baseFill:effectSaturationShift();
		if({ selected }, {
			bri: bri + selectedBrightness;
			tint: tint + selectedTintShiftDeg;
			sat: sat + selectedSaturationShift;
		});
		if({ focused }, {
			bri: bri + focusBrightness;
			tint: tint + focusTintShiftDeg;
			sat: sat + focusSaturationShift;
		});
		if({ hoverT > 0.001 }, {
			bri: bri + hoverBrightness * hoverT;
			tint: tint + hoverTintShiftDeg * hoverT;
			sat: sat + hoverSaturationShift * hoverT;
		});
		if({ pressT > 0.001 }, {
			bri: bri - 0.08 * pressT;
		});
		return baseFill:withEffects(brightness: bri, tintShiftDeg: tint, saturationShift: sat);
	}

	## Resolves the fill style for a tab item, keeping the active tab elevated/brighter
	## and inactive tabs recessed in both light and dark themes while sharing the same fill style.
	Function of FillStyle is resolveTabFill(Boolean is active, Boolean is hovered: false){
		local Boolean is isLight: background:isLight();
		local FillStyle is baseFill: if({ customButtonFill }, { buttonFill }, {
			if({ customSurfaceFill }, { surfaceFill }, {
				if({ isLight }, { SolidFill(colorA: surface) }, { SolidFill(colorA: Color:fromArgb(argb: menuBg)) })
			})
		});
		local Boolean is useSelectedFx: if({ isLight }, { !active }, { active });
		return :applyStateEffects(baseFill: baseFill, selected: useSelectedFx, hovered: hovered, focused: false);
	}

	## Computes/returns line px (`Int`) from [scaleFactor].
	Function of Int is linePx(Float is scaleFactor: 1.0){
		if({ lineThicknessPt <= 0.0 }, { return 0; });
		local Float is sf: if({ scaleFactor > 0.0 }, { scaleFactor }, { 1.0 });
		local Int is px: ((lineThicknessPt * uiScaleFactor * sf) + 0.5) as Int;
		return if({ px < 1 }, { 1 }, { px });
	}

	## Context-sensitive padding in points, computed as [pct] of [basePaddingPt] (e.g. 0.5 = 50%, 1.0 = 100%, 1.5 = 150%).
	Function of Float is padPt(Float is pct: 1.0){
		return basePaddingPt * pct;
	}

	## Executes apply preset with [preset].
	Function is applyPreset(ThemePreset is preset){
		Conditional:match(on: preset, when: [
			ThemePreset:LIGHT: {
				:background: Color(r: 255, g: 255, b: 255, a: 255);
				:surface: Color(r: 238, g: 238, b: 238, a: 255);
				:primary: Color(r: 28, g: 28, b: 28, a: 255);
				:secondary: Color(r: 96, g: 96, b: 96, a: 255);
				:accent: Color(r: 40, g: 40, b: 40, a: 255);
				:highlight: Color(r: 156, g: 156, b: 156, a: 255);
				:detail: Color(r: 201, g: 201, b: 201, a: 255);
				:positive: Color(r: 46, g: 125, b: 50, a: 255);
				:negative: Color(r: 198, g: 40, b: 40, a: 255);
				:neutral: Color(r: 115, g: 115, b: 115, a: 255);
			},
			ThemePreset:DARK: {
				:background: Color(r: 28, g: 28, b: 28, a: 255);
				:surface: Color(r: 41, g: 41, b: 41, a: 255);
				:primary: Color(r: 235, g: 235, b: 235, a: 255);
				:secondary: Color(r: 152, g: 152, b: 152, a: 255);
				:accent: Color(r: 85, g: 85, b: 85, a: 255);
				:highlight: Color(r: 130, g: 130, b: 130, a: 255);
				:detail: Color(r: 76, g: 76, b: 76, a: 255);
				:positive: Color(r: 76, g: 175, b: 80, a: 255);
				:negative: Color(r: 239, g: 83, b: 80, a: 255);
				:neutral: Color(r: 146, g: 152, b: 166, a: 255);
			},
			ThemePreset:MARBLE: {
				:background: Color(r: 255, g: 255, b: 255, a: 255);
				:surface: Color(r: 238, g: 238, b: 238, a: 255);
				:primary: Color(r: 28, g: 28, b: 28, a: 255);
				:secondary: Color(r: 95, g: 118, b: 141, a: 255);
				:accent: Color(r: 173, g: 173, b: 173, a: 255);
				:highlight: Color(r: 197, g: 216, b: 234, a: 255);
				:detail: Color(r: 215, g: 215, b: 215, a: 255);
				:positive: Color(r: 46, g: 125, b: 50, a: 255);
				:negative: Color(r: 198, g: 40, b: 40, a: 255);
				:neutral: Color(r: 115, g: 115, b: 115, a: 255);
			}
		]);
		:customPanelBorderColor: 0;
		:customDividerColor: 0;
		:customButtonBorderColor: 0;
		:customLayeredShadowColor: false;
		:layeredShadowColor: 0;
		if({ preset == ThemePreset:MARBLE }, {
			:customMetrics: true;
			:uiScaleFactor: 1.0;
			:baseTextPt: 10.0;
			:borderStyle: 'solid';
			:customSurfaceFill: true;
			:surfaceFill: LinearFill(
				bounds: GradientBounds:INSCRIBE,
				colorA: Color(r: 255, g: 255, b: 255, a: 255),
				colorB: Color(r: 220, g: 233, b: 251, a: 255),
				centerX: 0.5,
				centerY: 0.5,
				angleDeg: 90.0,
				blendWidth: 0.5,
				reflected: false,
				smooth: 0.5
			);
			:customButtonFill: true;
			:buttonFill: PerlinFill(
				colorA: Color(r: 244, g: 244, b: 244, a: 255),
				colorB: Color(r: 206, g: 214, b: 227, a: 255),
				scaleX: 0.5,
				scaleY: 0.5,
				angleDeg: 35.0,
				contrast: 0.06,
				smoothness: 0.06
			);
			:hoverBrightness: -0.16;
			:hoverTintShiftDeg: 0.0;
			:hoverSaturationShift: 0.0;
			:selectedBrightness: -0.01;
			:selectedTintShiftDeg: 0.0;
			:selectedSaturationShift: -1.0;
			:focusBrightness: -0.10;
			:focusTintShiftDeg: 0.0;
			:focusSaturationShift: 0.0;
			:panelBorderStyle: StrokeStyle:GROOVE;
			:panelBorderThicknessPt: 1.1;
			:panelCornerRadiusPt: 0.0;
			:panelShadowBlurPt: 0.0;
			:panelShadowOffsetXPt: 0.0;
			:panelShadowOffsetYPt: 0.0;
			:panelInnerShadowBlurPt: 0.0;
			:panelInnerShadowOffsetXPt: 0.0;
			:panelInnerShadowOffsetYPt: 0.0;
			:dividerStyle: StrokeStyle:SINGLE;
			:dividerThicknessPt: 0.5;
			:buttonBorderStyle: StrokeStyle:SINGLE;
			:buttonBorderThicknessPt: 0.7;
			:buttonCornerRadiusPt: 7.8;
			:buttonShadowBlurPt: 0.0;
			:buttonShadowOffsetXPt: 1.0;
			:buttonShadowOffsetYPt: 0.8;
			:layeredSurfaceShadow: true;
			:layeredShadowBlurPt: 0.5;
			:layeredShadowOffsetXPt: 0.0;
			:layeredShadowOffsetYPt: 0.5;
			:layeredShadowSpreadPt: 0.5;
		}, {
			:customMetrics: false;
			:customSurfaceFill: false;
			:customButtonFill: false;
			:hoverBrightness: if({ preset == ThemePreset:LIGHT }, { -0.08 }, { 0.12 });
			:hoverTintShiftDeg: 0.0;
			:hoverSaturationShift: 0.0;
			:selectedBrightness: if({ preset == ThemePreset:LIGHT }, { -0.16 }, { 0.22 });
			:selectedTintShiftDeg: 0.0;
			:selectedSaturationShift: 0.0;
			:focusBrightness: if({ preset == ThemePreset:LIGHT }, { -0.10 }, { 0.14 });
			:focusTintShiftDeg: 0.0;
			:focusSaturationShift: 0.0;
			:panelBorderStyle: StrokeStyle:SINGLE;
			:panelCornerRadiusPt: 0.0;
			:panelShadowBlurPt: 0.0;
			:panelShadowOffsetXPt: 0.0;
			:panelShadowOffsetYPt: 0.0;
			:panelInnerShadowBlurPt: 0.0;
			:panelInnerShadowOffsetXPt: 0.0;
			:panelInnerShadowOffsetYPt: 0.0;
			:dividerStyle: StrokeStyle:SINGLE;
			:buttonBorderStyle: StrokeStyle:SINGLE;
			:buttonCornerRadiusPt: 2.0;
			:buttonShadowBlurPt: 0.0;
			:buttonShadowOffsetXPt: 0.0;
			:buttonShadowOffsetYPt: 0.0;
			:layeredSurfaceShadow: true;
			:layeredShadowBlurPt: 0.5;
			:layeredShadowOffsetXPt: 0.0;
			:layeredShadowOffsetYPt: 0.5;
			:layeredShadowSpreadPt: 0.5;
		});
		:deriveTokens();
	}

	## Computes/returns from palette (`Theme`) from [background], [surface], [primary], [secondary], ....
	held Function of Theme is fromPalette(
		Color is background,
		Color is surface,
		Color is primary,
		Color is secondary,
		Color is accent,
		Color is highlight,
		Color is detail: Color(r: 78, g: 84, b: 98),
		Color is positive: Color(r: 76, g: 175, b: 80),
		Color is negative: Color(r: 239, g: 83, b: 80),
		Color is neutral: Color(r: 140, g: 148, b: 164)
	){
		local Theme is t: Theme();
		t:background: background;
		t:surface: surface;
		t:primary: primary;
		t:secondary: secondary;
		t:accent: accent;
		t:highlight: highlight;
		t:detail: detail;
		t:positive: positive;
		t:negative: negative;
		t:neutral: neutral;
		t:deriveTokens();
		return t;
	}

	## Executes derive colors.
	Function is deriveColors(){
		local Boolean is light: background:isLight();
		windowBg: background:toArgb();
		surfaceBg: surface:toArgb();
		local Color is surfBase: if({ customSurfaceFill && surfaceFill:fillMode() != FillMode:SOLID }, {
			surfaceFill:baseColorA():mix(other: surfaceFill:baseColorB(), t: 0.5)
		}, {
			surface
		});
		local Int is synthBarBg: surfBase:mix(other: primary, t: 0.10):toArgb();
		toolbarBg: synthBarBg;
		tabBarBg: synthBarBg;
		toolbarBorder: if({ light }, { detail:toArgb() }, { detail:mix(other: surface, t: 0.25):toArgb() });
		menuBg: if({ light }, { background:mix(other: surface, t: 0.65):toArgb() }, { surface:lighten(amount: 0.04):toArgb() });
		menuBorder: if({ light }, { surface:darken(amount: 0.23):toArgb() }, { highlight:lighten(amount: 0.08):toArgb() });
		local Color is menuColor: Color:fromArgb(argb: menuBg);
		local FillStyle is hoverFx: SolidFill(brightness: hoverBrightness, tintShiftDeg: hoverTintShiftDeg, saturationShift: hoverSaturationShift);
		local FillStyle is selectedFx: SolidFill(brightness: selectedBrightness, tintShiftDeg: selectedTintShiftDeg, saturationShift: selectedSaturationShift);
		hoverBg: hoverFx:applyEffects(c: menuColor):toArgb();
		if({ !customSurfaceFill }, {
			:surfaceFill: SolidFill(colorA: surface);
		});
		if({ !customButtonFill }, {
			:buttonFill: SolidFill(colorA: menuColor);
		});
		activeBg: selectedFx:applyEffects(c: menuColor):toArgb();
		panelBg: surface:toArgb();
		panelBorder: if({ light }, { toolbarBorder }, { detail:lighten(amount: 0.08):withAlphaByte(a: 235):toArgb() });
		buttonBorder: if({ light }, { surface:darken(amount: 0.26):toArgb() }, { highlight:lighten(amount: 0.16):toArgb() });
		if({ borderStyle == 'subtle' }, {
			toolbarBorder: Color:fromArgb(argb: toolbarBorder):withAlphaByte(a: 110):toArgb();
			menuBorder: Color:fromArgb(argb: menuBorder):withAlphaByte(a: 120):toArgb();
			panelBorder: Color:fromArgb(argb: panelBorder):withAlphaByte(a: 110):toArgb();
			buttonBorder: Color:fromArgb(argb: buttonBorder):withAlphaByte(a: 120):toArgb();
		});

		textPrimary: primary:toArgb();
		textMuted: secondary:toArgb();
		textAccent: accent:toArgb();
		positiveColor: positive:toArgb();
		negativeColor: negative:toArgb();

		synKeyword: if({ light }, { primary:darken(amount: 0.35):toArgb() }, { primary:lighten(amount: 0.50):toArgb() });
		synType: if({ light }, { primary:mix(other: neutral, t: 0.20):toArgb() }, { primary:mix(other: neutral, t: 0.32):toArgb() });
		synString: primary:mix(other: neutral, t: 0.76):toArgb();
		synNumber: primary:mix(other: neutral, t: 0.54):toArgb();
		synComment: neutral:mix(other: background, t: 0.16):toArgb();
		synPunct: neutral:mix(other: background, t: 0.08):toArgb();
		synHeading: if({ light }, { primary:darken(amount: 0.45):toArgb() }, { primary:lighten(amount: 0.65):toArgb() });
	}

	## Executes derive metrics.
	Function is deriveMetrics(){
		textTinyPt: baseTextPt * 0.25;
		textSmallPt: baseTextPt * 0.5;
		textPt: baseTextPt;
		textMediumPt: baseTextPt * 1.5;
		textLargePt: baseTextPt * 2.0;

		paddingTinyPt: basePaddingPt * 0.25;
		paddingSmallPt: basePaddingPt * 0.5;
		paddingPt: basePaddingPt;
		paddingMediumPt: basePaddingPt * 1.5;
		paddingLargePt: basePaddingPt * 2.0;
		sectionPaddingPt: basePaddingPt;
		dialogPaddingPt: paddingLargePt;

		toolbarHeightPt: baseTextPt + paddingPt;
		menuItemHeightPt: baseTextPt + paddingMediumPt;
		buttonMinWidthPt: baseTextPt * 5.0;
		buttonHeightPt: baseTextPt + paddingMediumPt;
		inputMinWidthPt: baseTextPt * 10.0;
		inputHeightPt: baseTextPt + paddingLargePt;
		tabBarHeightPt: baseTextPt + paddingLargePt;
		tabMinWidthPt: baseTextPt * 7.0;
		tabMaxWidthPt: baseTextPt * 16.0;
		barHeightPt: buttonHeightPt;
		scrollbarWidthPt: baseTextPt;
		splitterSpacingPt: paddingSmallPt;
		panelMinSizePt: baseTextPt * 3.0;
		iconSizePt: baseTextPt;
		lineGapPt: basePaddingPt;
		editorPadPt: basePaddingPt;
		local Float is baseBorder: Theme:DEFAULT_BORDER_THICKNESS_PT;
		if({ borderStyle == 'none' }, {
			borderThicknessPt: 0.0;
		}, {
		if({ borderStyle == 'bold' }, {
			borderThicknessPt: baseBorder * 2.0;
		}, {
			borderThicknessPt: baseBorder;
		}); });
		lineThicknessPt: baseBorder;
		panelBorderThicknessPt: borderThicknessPt;
		dividerThicknessPt: if({ borderStyle == 'none' }, { 0.0 }, { if({ borderStyle == 'bold' }, { Theme:DEFAULT_DIVIDER_THICKNESS_PT * 2.0 }, { Theme:DEFAULT_DIVIDER_THICKNESS_PT }) });
		buttonBorderThicknessPt: borderThicknessPt;
		buttonCornerRadiusPt: paddingSmallPt;
	}

	## Executes derive tokens.
	Function is deriveTokens(){
		:deriveColors();
		if({ !customMetrics }, { :deriveMetrics(); });
	}

	## Context-sensitive surface elevation helper
	Function of Int is surfaceAt(Float is elevation){
		if({ elevation <= 0.0 }, { return background:toArgb(); });
		local Float is k: if({ elevation > 1.0 }, { 1.0 }, { elevation });
		return background:mix(other: surface, t: k):toArgb();
	}

	## Context-sensitive hover color for any surface [base]
	Function of Int is hoverOn(Color is base){
		return if({ background:isLight() }, { base:darken(amount: 0.08):toArgb() }, { base:lighten(amount: 0.12):toArgb() });
	}

	## Context-sensitive active/pressed color for any surface [base]
	Function of Int is activeOn(Color is base){
		return if({ background:isLight() }, { base:darken(amount: 0.16):toArgb() }, { base:lighten(amount: 0.22):toArgb() });
	}

	## Context-sensitive border color for any surface [base]
	Function of Int is borderFor(Color is base){
		return base:mix(other: neutral, t: 0.35):toArgb();
	}

	## High-contrast foreground color on top of [bg]
	Function of Int is textOn(Color is bg){
		return if({ bg:isLight() }, { Color(r: 24, g: 24, b: 28):toArgb() }, { Color(r: 244, g: 246, b: 250):toArgb() });
	}

	## Translucent semantic tint surfaces (alpha-channel derived)
	Function of Int is accentSubtle(Float is alpha: 0.18){
		return accent:withAlpha(a: alpha):toArgb();
	}

	## Computes/returns highlight subtle (`Int`) from [alpha].
	Function of Int is highlightSubtle(Float is alpha: 0.22){
		return highlight:withAlpha(a: alpha):toArgb();
	}

	## Computes/returns positive subtle (`Int`) from [alpha].
	Function of Int is positiveSubtle(Float is alpha: 0.18){
		return positive:withAlpha(a: alpha):toArgb();
	}

	## Computes/returns negative subtle (`Int`) from [alpha].
	Function of Int is negativeSubtle(Float is alpha: 0.18){
		return negative:withAlpha(a: alpha):toArgb();
	}

	local Function of Map of String to Any is colorToMap(Color is c){
		local Map of String to Any is m: Map:init();
		m:set(key: 'r', value: JsonNumber(rawText: c:red() as String, isFloating: false));
		m:set(key: 'g', value: JsonNumber(rawText: c:green() as String, isFloating: false));
		m:set(key: 'b', value: JsonNumber(rawText: c:blue() as String, isFloating: false));
		m:set(key: 'a', value: JsonNumber(rawText: c:alpha() as String, isFloating: false));
		return m;
	}

	local Function of Color is colorFromMap(Json is j, Map of String to Any is obj, String is key, Color is fallback){
		if({ !obj:has(key: key) }, { return fallback; });
		local Any is raw: obj:get(key: key, default: '');
		if({ Introspection:typeIdentity(obj: raw) != 'Map' }, { return fallback; });
		local Map of String to Any is m: raw as Map;
		local Int is r: j:getInt(obj: m, key: 'r', default: fallback:red());
		local Int is g: j:getInt(obj: m, key: 'g', default: fallback:green());
		local Int is b: j:getInt(obj: m, key: 'b', default: fallback:blue());
		local Int is a: j:getInt(obj: m, key: 'a', default: fallback:alpha());
		return Color(r: r, g: g, b: b, a: a);
	}

	local Function of Map of String to Any is fillToMap(FillStyle is fs){
		return fs:toJsonMap();
	}

	local Function of FillStyle is fillFromMap(Json is j, Map of String to Any is obj, String is key, FillStyle is fallback){
		if({ !obj:has(key: key) }, { return fallback; });
		local Any is raw: obj:get(key: key, default: '');
		if({ Introspection:typeIdentity(obj: raw) != 'Map' }, { return fallback; });
		local Map of String to Any is m: raw as Map;
		local String is modeStr: j:getString(obj: m, key: 'mode', default: 'solid');
		local String is boundsStr: j:getString(obj: m, key: 'bounds', default: 'inscribe');
		local GradientBounds is gb: if({ boundsStr == 'circumscribe' }, { GradientBounds:CIRCUMSCRIBE }, { GradientBounds:INSCRIBE });
		local Color is ca: :colorFromMap(j: j, obj: m, key: 'colorA', fallback: fallback:baseColorA());
		local Color is cb: :colorFromMap(j: j, obj: m, key: 'colorB', fallback: fallback:baseColorB());
		local Float is cx: j:getFloat(obj: m, key: 'centerX', default: 0.5);
		local Float is cy: j:getFloat(obj: m, key: 'centerY', default: 0.5);
		local Float is ang: j:getFloat(obj: m, key: 'angleDeg', default: 0.0);
		local Float is bw: j:getFloat(obj: m, key: 'blendWidth', default: 0.5);
		local Boolean is refl: j:getBool(obj: m, key: 'reflected', default: false);
		local Float is sm: j:getFloat(obj: m, key: 'smooth', default: 0.5);
		local Float is bri: j:getFloat(obj: m, key: 'brightness', default: fallback:effectBrightness());
		local Float is tint: j:getFloat(obj: m, key: 'tintShiftDeg', default: fallback:effectTintShiftDeg());
		local Float is sat: j:getFloat(obj: m, key: 'saturationShift', default: fallback:effectSaturationShift());
		local FillStyleParams is params: FillStyleParams(
			bounds: gb,
			colorA: ca,
			colorB: cb,
			centerX: cx,
			centerY: cy,
			angleDeg: ang,
			blendWidth: bw,
			reflected: refl,
			smooth: sm,
			brightness: bri,
			tintShiftDeg: tint,
			saturationShift: sat
		);
		return FillStyleRegistry:create(key: modeStr, params: params);
	}

	## Serializes this theme (colors, fills, state effects, borders, shadows, metrics) to a formatted JSON string.
	Function of String is toJson(){
		local Map of String to Any is obj: Map:init();
		obj:set(key: 'background', value: :colorToMap(c: background));
		obj:set(key: 'surface', value: :colorToMap(c: surface));
		obj:set(key: 'primary', value: :colorToMap(c: primary));
		obj:set(key: 'secondary', value: :colorToMap(c: secondary));
		obj:set(key: 'accent', value: :colorToMap(c: accent));
		obj:set(key: 'highlight', value: :colorToMap(c: highlight));
		obj:set(key: 'detail', value: :colorToMap(c: detail));
		obj:set(key: 'positive', value: :colorToMap(c: positive));
		obj:set(key: 'negative', value: :colorToMap(c: negative));
		obj:set(key: 'neutral', value: :colorToMap(c: neutral));

		obj:set(key: 'customSurfaceFill', value: JsonBool(value: customSurfaceFill));
		obj:set(key: 'customButtonFill', value: JsonBool(value: customButtonFill));
		obj:set(key: 'surfaceFill', value: :fillToMap(fs: surfaceFill));
		obj:set(key: 'buttonFill', value: :fillToMap(fs: buttonFill));

		obj:set(key: 'hoverBrightness', value: JsonNumber(rawText: hoverBrightness as String, isFloating: true));
		obj:set(key: 'hoverTintShiftDeg', value: JsonNumber(rawText: hoverTintShiftDeg as String, isFloating: true));
		obj:set(key: 'hoverSaturationShift', value: JsonNumber(rawText: hoverSaturationShift as String, isFloating: true));
		obj:set(key: 'selectedBrightness', value: JsonNumber(rawText: selectedBrightness as String, isFloating: true));
		obj:set(key: 'selectedTintShiftDeg', value: JsonNumber(rawText: selectedTintShiftDeg as String, isFloating: true));
		obj:set(key: 'selectedSaturationShift', value: JsonNumber(rawText: selectedSaturationShift as String, isFloating: true));
		obj:set(key: 'focusBrightness', value: JsonNumber(rawText: focusBrightness as String, isFloating: true));
		obj:set(key: 'focusTintShiftDeg', value: JsonNumber(rawText: focusTintShiftDeg as String, isFloating: true));
		obj:set(key: 'focusSaturationShift', value: JsonNumber(rawText: focusSaturationShift as String, isFloating: true));

		obj:set(key: 'customPanelBorderColor', value: JsonNumber(rawText: customPanelBorderColor as String, isFloating: false));
		obj:set(key: 'customDividerColor', value: JsonNumber(rawText: customDividerColor as String, isFloating: false));
		obj:set(key: 'customButtonBorderColor', value: JsonNumber(rawText: customButtonBorderColor as String, isFloating: false));
		obj:set(key: 'borderStyle', value: borderStyle);
		obj:set(key: 'panelBorderStyle', value: panelBorderStyle:value());
		obj:set(key: 'panelBorderThicknessPt', value: JsonNumber(rawText: panelBorderThicknessPt as String, isFloating: true));
		obj:set(key: 'panelCornerRadiusPt', value: JsonNumber(rawText: panelCornerRadiusPt as String, isFloating: true));
		obj:set(key: 'panelShadowBlurPt', value: JsonNumber(rawText: panelShadowBlurPt as String, isFloating: true));
		obj:set(key: 'panelShadowOffsetXPt', value: JsonNumber(rawText: panelShadowOffsetXPt as String, isFloating: true));
		obj:set(key: 'panelShadowOffsetYPt', value: JsonNumber(rawText: panelShadowOffsetYPt as String, isFloating: true));
		obj:set(key: 'panelInnerShadowBlurPt', value: JsonNumber(rawText: panelInnerShadowBlurPt as String, isFloating: true));
		obj:set(key: 'panelInnerShadowOffsetXPt', value: JsonNumber(rawText: panelInnerShadowOffsetXPt as String, isFloating: true));
		obj:set(key: 'panelInnerShadowOffsetYPt', value: JsonNumber(rawText: panelInnerShadowOffsetYPt as String, isFloating: true));
		obj:set(key: 'dividerStyle', value: dividerStyle:value());
		obj:set(key: 'dividerThicknessPt', value: JsonNumber(rawText: dividerThicknessPt as String, isFloating: true));
		obj:set(key: 'buttonBorderStyle', value: buttonBorderStyle:value());
		obj:set(key: 'buttonBorderThicknessPt', value: JsonNumber(rawText: buttonBorderThicknessPt as String, isFloating: true));
		obj:set(key: 'buttonCornerRadiusPt', value: JsonNumber(rawText: buttonCornerRadiusPt as String, isFloating: true));
		obj:set(key: 'buttonShadowBlurPt', value: JsonNumber(rawText: buttonShadowBlurPt as String, isFloating: true));
		obj:set(key: 'buttonShadowOffsetXPt', value: JsonNumber(rawText: buttonShadowOffsetXPt as String, isFloating: true));
		obj:set(key: 'buttonShadowOffsetYPt', value: JsonNumber(rawText: buttonShadowOffsetYPt as String, isFloating: true));
		obj:set(key: 'layeredSurfaceShadow', value: JsonBool(value: layeredSurfaceShadow));
		obj:set(key: 'layeredShadowBlurPt', value: JsonNumber(rawText: layeredShadowBlurPt as String, isFloating: true));
		obj:set(key: 'layeredShadowOffsetXPt', value: JsonNumber(rawText: layeredShadowOffsetXPt as String, isFloating: true));
		obj:set(key: 'layeredShadowOffsetYPt', value: JsonNumber(rawText: layeredShadowOffsetYPt as String, isFloating: true));
		obj:set(key: 'layeredShadowSpreadPt', value: JsonNumber(rawText: layeredShadowSpreadPt as String, isFloating: true));
		obj:set(key: 'customLayeredShadowColor', value: JsonBool(value: customLayeredShadowColor));
		obj:set(key: 'layeredShadowColor', value: JsonNumber(rawText: layeredShadowColor as String, isFloating: false));
		obj:set(key: 'baseTextPt', value: JsonNumber(rawText: baseTextPt as String, isFloating: true));
		obj:set(key: 'uiScaleFactor', value: JsonNumber(rawText: uiScaleFactor as String, isFloating: true));
		obj:set(key: 'customMetrics', value: JsonBool(value: customMetrics));
		return Json():format(value: obj, indent: 2);
	}

	local Function of StrokeStyle is strokeStyleFromJson(Json is j, Map of String to Any is obj, String is key, StrokeStyle is fallback){
		if({ !obj:has(key: key) }, { return fallback; });
		local String is raw: j:getString(obj: obj, key: key, default: fallback:value()):toLower();
		local [StrokeStyle] is all: StrokeStyle:values();
		local Int is i: 0;
		while({ i < all:length() }, {
			local StrokeStyle is candidate: all:get(index: i);
			if({ candidate:value() == raw }, { return candidate; });
			i: i + 1;
		});
		return fallback;
	}

	## Restores theme properties from a JSON string produced by [toJson], returning true on valid JSON object.
	Function of Boolean is fromJson(String is json){
		local Json is j: Json();
		local Map of String to Any is obj: Map:init();
		local Boolean is ok: false;
		Conditional:match(on: j:parseMapResult(text: json), when: [
			Result:Ok: local Function(Map of String to Any is m){
				obj: m;
				ok: true;
			}
		], default: {});
		if({ !ok }, { return false; });

		:background: :colorFromMap(j: j, obj: obj, key: 'background', fallback: background);
		:surface: :colorFromMap(j: j, obj: obj, key: 'surface', fallback: surface);
		:primary: :colorFromMap(j: j, obj: obj, key: 'primary', fallback: primary);
		:secondary: :colorFromMap(j: j, obj: obj, key: 'secondary', fallback: secondary);
		:accent: :colorFromMap(j: j, obj: obj, key: 'accent', fallback: accent);
		:highlight: :colorFromMap(j: j, obj: obj, key: 'highlight', fallback: highlight);
		:detail: :colorFromMap(j: j, obj: obj, key: 'detail', fallback: detail);
		:positive: :colorFromMap(j: j, obj: obj, key: 'positive', fallback: positive);
		:negative: :colorFromMap(j: j, obj: obj, key: 'negative', fallback: negative);
		:neutral: :colorFromMap(j: j, obj: obj, key: 'neutral', fallback: neutral);

		:customSurfaceFill: j:getBool(obj: obj, key: 'customSurfaceFill', default: customSurfaceFill);
		:customButtonFill: j:getBool(obj: obj, key: 'customButtonFill', default: customButtonFill);
		:surfaceFill: :fillFromMap(j: j, obj: obj, key: 'surfaceFill', fallback: surfaceFill);
		:buttonFill: :fillFromMap(j: j, obj: obj, key: 'buttonFill', fallback: buttonFill);

		:hoverBrightness: j:getFloat(obj: obj, key: 'hoverBrightness', default: hoverBrightness);
		:hoverTintShiftDeg: j:getFloat(obj: obj, key: 'hoverTintShiftDeg', default: hoverTintShiftDeg);
		:hoverSaturationShift: j:getFloat(obj: obj, key: 'hoverSaturationShift', default: hoverSaturationShift);
		:selectedBrightness: j:getFloat(obj: obj, key: 'selectedBrightness', default: selectedBrightness);
		:selectedTintShiftDeg: j:getFloat(obj: obj, key: 'selectedTintShiftDeg', default: selectedTintShiftDeg);
		:selectedSaturationShift: j:getFloat(obj: obj, key: 'selectedSaturationShift', default: selectedSaturationShift);
		:focusBrightness: j:getFloat(obj: obj, key: 'focusBrightness', default: focusBrightness);
		:focusTintShiftDeg: j:getFloat(obj: obj, key: 'focusTintShiftDeg', default: focusTintShiftDeg);
		:focusSaturationShift: j:getFloat(obj: obj, key: 'focusSaturationShift', default: focusSaturationShift);

		:customPanelBorderColor: j:getInt(obj: obj, key: 'customPanelBorderColor', default: customPanelBorderColor);
		:customDividerColor: j:getInt(obj: obj, key: 'customDividerColor', default: customDividerColor);
		:customButtonBorderColor: j:getInt(obj: obj, key: 'customButtonBorderColor', default: customButtonBorderColor);
		:borderStyle: j:getString(obj: obj, key: 'borderStyle', default: borderStyle);
		:panelBorderStyle: :strokeStyleFromJson(j: j, obj: obj, key: 'panelBorderStyle', fallback: panelBorderStyle);
		:panelBorderThicknessPt: j:getFloat(obj: obj, key: 'panelBorderThicknessPt', default: panelBorderThicknessPt);
		:panelCornerRadiusPt: j:getFloat(obj: obj, key: 'panelCornerRadiusPt', default: panelCornerRadiusPt);
		:panelShadowBlurPt: j:getFloat(obj: obj, key: 'panelShadowBlurPt', default: panelShadowBlurPt);
		:panelShadowOffsetXPt: j:getFloat(obj: obj, key: 'panelShadowOffsetXPt', default: panelShadowOffsetXPt);
		:panelShadowOffsetYPt: j:getFloat(obj: obj, key: 'panelShadowOffsetYPt', default: panelShadowOffsetYPt);
		:panelInnerShadowBlurPt: j:getFloat(obj: obj, key: 'panelInnerShadowBlurPt', default: panelInnerShadowBlurPt);
		:panelInnerShadowOffsetXPt: j:getFloat(obj: obj, key: 'panelInnerShadowOffsetXPt', default: panelInnerShadowOffsetXPt);
		:panelInnerShadowOffsetYPt: j:getFloat(obj: obj, key: 'panelInnerShadowOffsetYPt', default: panelInnerShadowOffsetYPt);
		:dividerStyle: :strokeStyleFromJson(j: j, obj: obj, key: 'dividerStyle', fallback: dividerStyle);
		:dividerThicknessPt: j:getFloat(obj: obj, key: 'dividerThicknessPt', default: dividerThicknessPt);
		:buttonBorderStyle: :strokeStyleFromJson(j: j, obj: obj, key: 'buttonBorderStyle', fallback: buttonBorderStyle);
		:buttonBorderThicknessPt: j:getFloat(obj: obj, key: 'buttonBorderThicknessPt', default: buttonBorderThicknessPt);
		:buttonCornerRadiusPt: j:getFloat(obj: obj, key: 'buttonCornerRadiusPt', default: buttonCornerRadiusPt);
		:buttonShadowBlurPt: j:getFloat(obj: obj, key: 'buttonShadowBlurPt', default: buttonShadowBlurPt);
		:buttonShadowOffsetXPt: j:getFloat(obj: obj, key: 'buttonShadowOffsetXPt', default: buttonShadowOffsetXPt);
		:buttonShadowOffsetYPt: j:getFloat(obj: obj, key: 'buttonShadowOffsetYPt', default: buttonShadowOffsetYPt);
		:layeredSurfaceShadow: j:getBool(obj: obj, key: 'layeredSurfaceShadow', default: layeredSurfaceShadow);
		:layeredShadowBlurPt: j:getFloat(obj: obj, key: 'layeredShadowBlurPt', default: layeredShadowBlurPt);
		:layeredShadowOffsetXPt: j:getFloat(obj: obj, key: 'layeredShadowOffsetXPt', default: layeredShadowOffsetXPt);
		:layeredShadowOffsetYPt: j:getFloat(obj: obj, key: 'layeredShadowOffsetYPt', default: layeredShadowOffsetYPt);
		:layeredShadowSpreadPt: j:getFloat(obj: obj, key: 'layeredShadowSpreadPt', default: layeredShadowSpreadPt);
		:customLayeredShadowColor: j:getBool(obj: obj, key: 'customLayeredShadowColor', default: customLayeredShadowColor);
		:layeredShadowColor: j:getInt(obj: obj, key: 'layeredShadowColor', default: layeredShadowColor);
		:baseTextPt: j:getFloat(obj: obj, key: 'baseTextPt', default: baseTextPt);
		:uiScaleFactor: j:getFloat(obj: obj, key: 'uiScaleFactor', default: uiScaleFactor);
		:customMetrics: j:getBool(obj: obj, key: 'customMetrics', default: customMetrics);

		:deriveTokens();
		return true;
	}
}
