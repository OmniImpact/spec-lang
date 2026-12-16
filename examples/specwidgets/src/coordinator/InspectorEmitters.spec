#! Package specwidgets:coordinator
#! Emitter-collection sub-object holding reactive emitters for [IInspectorCoordinator].

## Holds reactive emitters for the right-hand property inspector (logic lives in [SpecWidgetsCoordinator]).
Class is InspectorEmitters{
	replace [String] is namespace: ['specwidgets', 'coordinator'];

	merge [[String]] is using: [
		['base', 'signal', [BoolEmitter, FloatEmitter, IntEmitter, StringListEmitter, TextEmitter]]
	];

	BoolEmitter is showWidgetProps: (initial: true);
	BoolEmitter is showWidgetVars: (initial: false);
	BoolEmitter is showItemProps: (initial: false);
	BoolEmitter is showSurfaceProps: (initial: false);
	BoolEmitter is showGradientProps: (initial: false);
	BoolEmitter is showLineProps: (initial: false);
	BoolEmitter is showTextProps: (initial: false);
	BoolEmitter is showControlKeyProp: (initial: false);

	TextEmitter is docWidgetName: (initial: 'My Widget');
	FloatEmitter is docWidthPt: (initial: 400.0);
	FloatEmitter is docHeightPt: (initial: 300.0);
	FloatEmitter is docGridSizePt: (initial: 10.0);
	BoolEmitter is docSnapEnabled: (initial: true);
	BoolEmitter is docShowGrid: (initial: true);
	FloatEmitter is docGridOpacity: (initial: 64.0);
	TextEmitter is docGridOpacityText: (initial: '25%');

	StringListEmitter is variableKeys: ();
	IntEmitter is selectedVarRow: (initial: -1);
	TextEmitter is newVarKey: (initial: '');
	StringListEmitter is varDropdownOptions: (initial: ['(None)']);
	BoolEmitter is showVarDropdowns: (initial: false);

	TextEmitter is itemName: (initial: '');
	TextEmitter is placementSummary: (initial: '1 / 1');
	FloatEmitter is placementX: (initial: 0.0);
	FloatEmitter is placementY: (initial: 0.0);

	FloatEmitter is surfWidth: (initial: 140.0);
	FloatEmitter is surfHeight: (initial: 80.0);
	FloatEmitter is surfRadius: (initial: 8.0);
	IntEmitter is surfFillKindIdx: (initial: 0);
	IntEmitter is surfFillColor: (initial: -13615272);
	IntEmitter is surfGradColorB: (initial: -10840341);
	FloatEmitter is surfGradAngle: (initial: 0.0);
	TextEmitter is surfGradAngleText: (initial: '0°');
	FloatEmitter is surfGradBlend: (initial: 0.5);
	TextEmitter is surfGradBlendText: (initial: '0.50');
	BoolEmitter is surfGradReflected: (initial: false);
	IntEmitter is surfBorderColor: (initial: -9799528);
	FloatEmitter is surfBorderWidth: (initial: 1.0);
	IntEmitter is surfBorderStyleIdx: (initial: 1);
	FloatEmitter is surfShadowX: (initial: 0.0);
	FloatEmitter is surfShadowY: (initial: 0.0);
	FloatEmitter is surfShadowBlur: (initial: 0.0);
	FloatEmitter is surfShadowSpread: (initial: 0.0);
	IntEmitter is surfShadowColor: (initial: 1426063360);

	FloatEmitter is lineDx: (initial: 120.0);
	FloatEmitter is lineDy: (initial: 0.0);
	IntEmitter is lineColor: (initial: -1);
	FloatEmitter is lineThickness: (initial: 2.0);
	IntEmitter is lineStyleIdx: (initial: 1);

	TextEmitter is textContent: (initial: 'Hello Widget');
	FloatEmitter is textWidth: (initial: 160.0);
	FloatEmitter is textHeight: (initial: 48.0);
	FloatEmitter is textFontSize: (initial: 16.0);
	IntEmitter is textColor: (initial: -1);
	BoolEmitter is textBold: (initial: false);
	IntEmitter is textHAlignIdx: (initial: 0);
	IntEmitter is textVAlignIdx: (initial: 0);
	BoolEmitter is textWrap: (initial: true);
	BoolEmitter is textControllable: (initial: false);
	TextEmitter is textControlKey: (initial: 'label_1');
	TextEmitter is textPrefix: (initial: '');
	BoolEmitter is textPrefixBold: (initial: false);
	IntEmitter is textPrefixVarIdx: (initial: 0);
	TextEmitter is textSuffix: (initial: '');
	BoolEmitter is textSuffixBold: (initial: false);
	IntEmitter is textSuffixVarIdx: (initial: 0);
	FloatEmitter is textOutlinePx: (initial: 0.0);
	IntEmitter is textOutlineColor: (initial: -16777216);
	FloatEmitter is textShadowX: (initial: 0.0);
	FloatEmitter is textShadowY: (initial: 0.0);
	FloatEmitter is textShadowBlur: (initial: 0.0);
	IntEmitter is textShadowColor: (initial: 1426063360);
}
