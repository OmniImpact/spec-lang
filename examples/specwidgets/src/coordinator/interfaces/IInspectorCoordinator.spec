#! Package specwidgets:coordinator:interfaces
#! Cohesive CIMV interface for the right-hand property inspector.

## Capability contract for inspecting and mutating widget and item properties.
Interface is IInspectorCoordinator{
	replace [String] is namespace: ['specwidgets', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['base', 'fabric', Color],
		['base', 'signal', [BoolEmitter, FloatEmitter, IntEmitter, StringListEmitter, TextEmitter]]
	];

	## Visibility flags for inspector sections.
	Function of BoolEmitter is showWidgetProps();
	Function of BoolEmitter is showWidgetVars();
	Function of BoolEmitter is showItemProps();
	Function of BoolEmitter is showSurfaceProps();
	Function of BoolEmitter is showGradientProps();
	Function of BoolEmitter is showLineProps();
	Function of BoolEmitter is showTextProps();
	Function of BoolEmitter is showControlKeyProp();

	## Widget Properties emitters & mutators.
	Function of TextEmitter is docWidgetName();
	Function of FloatEmitter is docWidthPt();
	Function of FloatEmitter is docHeightPt();
	Function of FloatEmitter is docGridSizePt();
	Function of BoolEmitter is docSnapEnabled();
	Function of BoolEmitter is docShowGrid();
	Function of FloatEmitter is docGridOpacity();
	Function of TextEmitter is docGridOpacityText();

	Function is setDocWidgetName(String is v);
	Function is setDocWidth(Float is v);
	Function is setDocHeight(Float is v);
	Function is setDocGridSize(Float is v);
	Function is setDocSnap(Boolean is v);
	Function is setDocShowGrid(Boolean is v);
	Function is setDocGridOpacity(Float is v);

	## Widget Variables emitters & mutators.
	Function of StringListEmitter is variableKeys();
	Function of IntEmitter is selectedVarRow();
	Function of TextEmitter is newVarKey();
	Function of StringListEmitter is varDropdownOptions();
	Function of BoolEmitter is showVarDropdowns();

	Function is setNewVarKey(String is v);
	Function is submitNewVarKey(String is v);
	Function is addVariable();
	Function is selectVariableRow(Int is idx);
	Function is removeSelectedVariable();

	## Common item & placement emitters & mutators.
	Function of TextEmitter is itemName();
	Function of TextEmitter is placementSummary();
	Function of FloatEmitter is placementX();
	Function of FloatEmitter is placementY();

	Function is setItemName(String is v);
	Function is setPlacementX(Float is v);
	Function is setPlacementY(Float is v);
	Function is prevPlacement();
	Function is nextPlacement();
	Function is removePlacement();

	## Surface emitters & mutators.
	Function of FloatEmitter is surfWidth();
	Function of FloatEmitter is surfHeight();
	Function of FloatEmitter is surfRadius();
	Function of IntEmitter is surfFillKindIdx();
	Function of IntEmitter is surfFillColor();
	Function of IntEmitter is surfGradColorB();
	Function of FloatEmitter is surfGradAngle();
	Function of TextEmitter is surfGradAngleText();
	Function of FloatEmitter is surfGradBlend();
	Function of TextEmitter is surfGradBlendText();
	Function of BoolEmitter is surfGradReflected();
	Function of IntEmitter is surfBorderColor();
	Function of FloatEmitter is surfBorderWidth();
	Function of IntEmitter is surfBorderStyleIdx();
	Function of FloatEmitter is surfShadowX();
	Function of FloatEmitter is surfShadowY();
	Function of FloatEmitter is surfShadowBlur();
	Function of FloatEmitter is surfShadowSpread();
	Function of IntEmitter is surfShadowColor();

	Function is setSurfWidth(Float is v);
	Function is setSurfHeight(Float is v);
	Function is setSurfRadius(Float is v);
	Function is setSurfFillKindIdx(Int is idx);
	Function is setSurfFillColor(Color is c);
	Function is setSurfGradColorB(Color is c);
	Function is setSurfGradAngle(Float is v);
	Function is setSurfGradBlend(Float is v);
	Function is setSurfGradReflected(Boolean is v);
	Function is setSurfBorderColor(Color is c);
	Function is setSurfBorderWidth(Float is v);
	Function is setSurfBorderStyleIdx(Int is idx);
	Function is setSurfShadowX(Float is v);
	Function is setSurfShadowY(Float is v);
	Function is setSurfShadowBlur(Float is v);
	Function is setSurfShadowSpread(Float is v);
	Function is setSurfShadowColor(Color is c);

	## Line emitters & mutators.
	Function of FloatEmitter is lineDx();
	Function of FloatEmitter is lineDy();
	Function of IntEmitter is lineColor();
	Function of FloatEmitter is lineThickness();
	Function of IntEmitter is lineStyleIdx();

	Function is setLineDx(Float is v);
	Function is setLineDy(Float is v);
	Function is setLineColor(Color is c);
	Function is setLineThickness(Float is v);
	Function is setLineStyleIdx(Int is idx);

	## Text emitters & mutators.
	Function of TextEmitter is textContent();
	Function of FloatEmitter is textWidth();
	Function of FloatEmitter is textHeight();
	Function of FloatEmitter is textFontSize();
	Function of IntEmitter is textColor();
	Function of BoolEmitter is textBold();
	Function of IntEmitter is textHAlignIdx();
	Function of IntEmitter is textVAlignIdx();
	Function of BoolEmitter is textWrap();
	Function of BoolEmitter is textControllable();
	Function of TextEmitter is textControlKey();
	Function of TextEmitter is textPrefix();
	Function of BoolEmitter is textPrefixBold();
	Function of IntEmitter is textPrefixVarIdx();
	Function of TextEmitter is textSuffix();
	Function of BoolEmitter is textSuffixBold();
	Function of IntEmitter is textSuffixVarIdx();
	Function of FloatEmitter is textOutlinePx();
	Function of IntEmitter is textOutlineColor();
	Function of FloatEmitter is textShadowX();
	Function of FloatEmitter is textShadowY();
	Function of FloatEmitter is textShadowBlur();
	Function of IntEmitter is textShadowColor();

	Function is setTextContent(String is v);
	Function is setTextWidth(Float is v);
	Function is setTextHeight(Float is v);
	Function is setTextFontSize(Float is v);
	Function is setTextColor(Color is c);
	Function is setTextBold(Boolean is v);
	Function is setTextHAlignIdx(Int is idx);
	Function is setTextVAlignIdx(Int is idx);
	Function is setTextWrap(Boolean is v);
	Function is setTextControllable(Boolean is v);
	Function is setTextControlKey(String is v);
	Function is setTextPrefix(String is v);
	Function is setTextPrefixBold(Boolean is v);
	Function is setTextPrefixVarIdx(Int is idx);
	Function is setTextSuffix(String is v);
	Function is setTextSuffixBold(Boolean is v);
	Function is setTextSuffixVarIdx(Int is idx);
	Function is setTextOutlinePx(Float is v);
	Function is setTextOutlineColor(Color is c);
	Function is setTextShadowX(Float is v);
	Function is setTextShadowY(Float is v);
	Function is setTextShadowBlur(Float is v);
	Function is setTextShadowColor(Color is c);
}
