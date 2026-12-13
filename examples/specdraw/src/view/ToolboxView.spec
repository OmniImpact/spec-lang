#! Package specdraw:view
#! Pure CIMV Toolbox panel with Select, Circle, and Rectangle buttons.

## Declarative Toolbox panel hoisted onto [IToolboxCoordinator].
Class is ToolboxView{
	replace [String] is namespace: ['specdraw', 'view'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'suit', 'layout', [Column, Node, Padding]],
		['base', 'stitch', Button],
		['specdraw', 'util', SpecDrawStrings],
		['specdraw', 'coordinator', 'interfaces', IToolboxCoordinator]
	];

	## Builds the Toolbox panel bound to [coord].
	Function of Node is build(IToolboxCoordinator is coord){
		return Padding(
			all: 8.0,
			child: Column(
				gapPt: 6.0,
				children: Array([
					Button(
						label: SpecDrawStrings:TOOL_TOUCH,
						selected: coord:isTouchActive(),
						expand: true,
						onClick: coord:chooseTouch
					),
						Button(
							label: SpecDrawStrings:TOOL_SELECT,
							selected: coord:isSelectActive(),
							expand: true,
							onClick: coord:chooseSelect
						),
						Button(
							label: SpecDrawStrings:TOOL_MANIPULATE,
							selected: coord:isManipulateActive(),
							expand: true,
							onClick: coord:chooseManipulate
						),
						Button(
							label: SpecDrawStrings:TOOL_CIRCLE,
							selected: coord:isCircleActive(),
							expand: true,
							onClick: coord:chooseCircle
						),
						Button(
							label: SpecDrawStrings:TOOL_RECTANGLE,
							selected: coord:isRectangleActive(),
							expand: true,
							onClick: coord:chooseRectangle
						),
						Button(
							label: SpecDrawStrings:TOOL_POLYGON,
							selected: coord:isPolygonActive(),
							expand: true,
							onClick: coord:choosePolygon
						),
						Button(
							label: SpecDrawStrings:TOOL_CURVE,
							selected: coord:isCurveActive(),
							expand: true,
							onClick: coord:chooseCurve
						)
				])
			)
		);
	}
}
