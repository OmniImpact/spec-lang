#! Package specdraw:view
#! Pure CIMV Toolbox panel with Select, Circle, and Rectangle buttons.

## Declarative Toolbox panel hoisted onto [IToolboxCoordinator].
Class is ToolboxView{
	replace [String] is namespace: ['specdraw', 'view'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'suit', 'layout', [FlowH, Node, Padding]],
		['base', 'scrap', IconButton],
		['specdraw', 'util', [SpecDrawIcons, SpecDrawStrings]],
		['specdraw', 'coordinator', 'interfaces', IToolboxCoordinator]
	];

	## Builds the Toolbox panel bound to [coord].
	Function of Node is build(IToolboxCoordinator is coord){
		return Padding(
			all: 8.0,
			child: FlowH(
				mainGapPt: 6.0,
				crossGapPt: 6.0,
				children: Array([
					IconButton(
						svg: SpecDrawIcons:TOOL_TOUCH,
						sizePt: 28.0,
						iconSizePt: 15.0,
						padPt: 6.0,
						selected: coord:isTouchActive(),
						tooltip: "{{SpecDrawStrings:TOOL_TOUCH}} (Pan canvas)",
						onClick: coord:chooseTouch
					),
					IconButton(
						svg: SpecDrawIcons:TOOL_SELECT,
						sizePt: 28.0,
						iconSizePt: 15.0,
						padPt: 6.0,
						selected: coord:isSelectActive(),
						tooltip: "{{SpecDrawStrings:TOOL_SELECT}} (Select & transform)",
						onClick: coord:chooseSelect
					),
					IconButton(
						svg: SpecDrawIcons:TOOL_MANIPULATE,
						sizePt: 28.0,
						iconSizePt: 15.0,
						padPt: 6.0,
						selected: coord:isManipulateActive(),
						tooltip: "{{SpecDrawStrings:TOOL_MANIPULATE}} (Edit nodes & handles)",
						onClick: coord:chooseManipulate
					),
					IconButton(
						svg: SpecDrawIcons:SHAPE_CIRCLE,
						sizePt: 28.0,
						iconSizePt: 15.0,
						padPt: 6.0,
						selected: coord:isCircleActive(),
						tooltip: SpecDrawStrings:TOOL_CIRCLE,
						onClick: coord:chooseCircle
					),
					IconButton(
						svg: SpecDrawIcons:SHAPE_RECT,
						sizePt: 28.0,
						iconSizePt: 15.0,
						padPt: 6.0,
						selected: coord:isRectangleActive(),
						tooltip: SpecDrawStrings:TOOL_RECTANGLE,
						onClick: coord:chooseRectangle
					),
					IconButton(
						svg: SpecDrawIcons:SHAPE_POLY,
						sizePt: 28.0,
						iconSizePt: 15.0,
						padPt: 6.0,
						selected: coord:isPolygonActive(),
						tooltip: SpecDrawStrings:TOOL_POLYGON,
						onClick: coord:choosePolygon
					),
					IconButton(
						svg: SpecDrawIcons:SHAPE_CURVE,
						sizePt: 28.0,
						iconSizePt: 15.0,
						padPt: 6.0,
						selected: coord:isCurveActive(),
						tooltip: SpecDrawStrings:TOOL_CURVE,
						onClick: coord:chooseCurve
					),
					IconButton(
						svg: SpecDrawIcons:SHAPE_IMAGE,
						sizePt: 28.0,
						iconSizePt: 15.0,
						padPt: 6.0,
						selected: coord:isImageActive(),
						tooltip: "{{SpecDrawStrings:TOOL_IMAGE}} (Insert image)",
						onClick: coord:chooseImage
					),
					IconButton(
						svg: SpecDrawIcons:SHAPE_TEXT,
						sizePt: 28.0,
						iconSizePt: 15.0,
						padPt: 6.0,
						selected: coord:isTextActive(),
						tooltip: "{{SpecDrawStrings:TOOL_TEXT}} (Point text)",
						onClick: coord:chooseText
					),
					IconButton(
						svg: SpecDrawIcons:SHAPE_TEXT_BOX,
						sizePt: 28.0,
						iconSizePt: 15.0,
						padPt: 6.0,
						selected: coord:isTextBoxActive(),
						tooltip: "{{SpecDrawStrings:TOOL_TEXT_BOX}} (Wrapped text box)",
						onClick: coord:chooseTextBox
					)
				])
			)
		);
	}
}
