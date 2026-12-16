#! Package specwidgets:model
#! Domain entity representing a surface, line, or text item with one or more placements.

## Represents a single widget element (Surface, Line, or Text) and its multi-location placements.
Class is WidgetItem{
	replace [String] is namespace: ['specwidgets', 'model'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'fabric', StrokeStyle],
		['base', 'suit', 'layout', Align],
		['base', 'wardrobe', TextAlign],
		['specwidgets', 'model', [ItemPlacement, SurfaceFillKind, WidgetItemKind]]
	];

	Int is id: 1;
	WidgetItemKind is kind: WidgetItemKind:SURFACE;
	String is name: 'Surface';
	Array of ItemPlacement is placements: Array();

	## Surface properties.
	Float is width: 140.0;
	Float is height: 80.0;
	Float is cornerRadius: 8.0;
	SurfaceFillKind is fillKind: SurfaceFillKind:SOLID;
	Int is fillColorArgb: -13615272;
	Int is gradientColorBArgb: -10840341;
	Float is gradientAngleDeg: 0.0;
	Float is gradientBlendWidth: 0.5;
	Boolean is gradientReflected: false;
	Int is borderColorArgb: -9799528;
	Float is borderWidth: 1.0;
	StrokeStyle is borderStyle: StrokeStyle:SINGLE;
	Float is shadowOffsetX: 0.0;
	Float is shadowOffsetY: 0.0;
	Float is shadowBlur: 0.0;
	Float is shadowSpread: 0.0;
	Int is shadowColorArgb: 1426063360;

	## Line properties (end point in widget coordinates; start point is each placement).
	Float is endX: 160.0;
	Float is endY: 150.0;
	Int is lineColorArgb: -1;
	Float is lineThickness: 2.0;
	StrokeStyle is lineStyle: StrokeStyle:SINGLE;

	## Text properties.
	String is text: 'Hello Widget';
	Float is fontSize: 16.0;
	Int is textColorArgb: -1;
	Boolean is bold: false;
	TextAlign is textHAlign: TextAlign:LEFT;
	Align is textVAlign: Align:START;
	Boolean is textWrap: true;
	Float is textOutlinePt: 0.0;
	Int is textOutlineColorArgb: -16777216;
	Float is textShadowOffsetX: 0.0;
	Float is textShadowOffsetY: 0.0;
	Float is textShadowBlur: 0.0;
	Int is textShadowColorArgb: 1426063360;
	Boolean is controllable: false;
	String is controlKey: 'label_1';
	String is prefixText: '';
	Boolean is prefixBold: false;
	String is prefixVarKey: '';
	String is suffixText: '';
	Boolean is suffixBold: false;
	String is suffixVarKey: '';

	## Returns the X endpoint for [p] (per-placement when [p:hasEnd], else offsetting [endX] by `p:x - p0:x`).
	Function of Float is lineEndXFor(ItemPlacement is p){
		if { p:hasEnd } then { return p:endX; }
		if { placements:length() == 0 } then { return endX; }
		local ItemPlacement is p0: placements:get(index: 0);
		return endX + (p:x - p0:x);
	}

	## Returns the Y endpoint for [p] (per-placement when [p:hasEnd], else offsetting [endY] by `p:y - p0:y`).
	Function of Float is lineEndYFor(ItemPlacement is p){
		if { p:hasEnd } then { return p:endY; }
		if { placements:length() == 0 } then { return endY; }
		local ItemPlacement is p0: placements:get(index: 0);
		return endY + (p:y - p0:y);
	}

	## Returns a deep copy of this item with [newId] and cloned placements.
	Function of WidgetItem is clone(Int is newId){
		local Array of ItemPlacement is clonedPlacements: Array();
		placements:each(action: local Function(ItemPlacement is p){
			clonedPlacements:add(item: p:clone());
		});
		return WidgetItem(
			id: newId,
			kind: kind,
			name: name,
			placements: clonedPlacements,
			width: width,
			height: height,
			cornerRadius: cornerRadius,
			fillKind: fillKind,
			fillColorArgb: fillColorArgb,
			gradientColorBArgb: gradientColorBArgb,
			gradientAngleDeg: gradientAngleDeg,
			gradientBlendWidth: gradientBlendWidth,
			gradientReflected: gradientReflected,
			borderColorArgb: borderColorArgb,
			borderWidth: borderWidth,
			borderStyle: borderStyle,
			shadowOffsetX: shadowOffsetX,
			shadowOffsetY: shadowOffsetY,
			shadowBlur: shadowBlur,
			shadowSpread: shadowSpread,
			shadowColorArgb: shadowColorArgb,
			endX: endX,
			endY: endY,
			lineColorArgb: lineColorArgb,
			lineThickness: lineThickness,
			lineStyle: lineStyle,
			text: text,
			fontSize: fontSize,
			textColorArgb: textColorArgb,
			bold: bold,
			textHAlign: textHAlign,
			textVAlign: textVAlign,
			textWrap: textWrap,
			textOutlinePt: textOutlinePt,
			textOutlineColorArgb: textOutlineColorArgb,
			textShadowOffsetX: textShadowOffsetX,
			textShadowOffsetY: textShadowOffsetY,
			textShadowBlur: textShadowBlur,
			textShadowColorArgb: textShadowColorArgb,
			controllable: controllable,
			controlKey: controlKey,
			prefixText: prefixText,
			prefixBold: prefixBold,
			prefixVarKey: prefixVarKey,
			suffixText: suffixText,
			suffixBold: suffixBold,
			suffixVarKey: suffixVarKey
		);
	}
}
