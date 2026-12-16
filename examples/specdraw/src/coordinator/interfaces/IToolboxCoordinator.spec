#! Package specdraw:coordinator:interfaces
#! Capability contract for the SpecDraw Toolbox panel.

## Interface driving [ToolboxView] (Select, Circle, Rectangle tools).
Interface is IToolboxCoordinator{
	replace [String] is namespace: ['specdraw', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['base', 'signal', BoolEmitter]
	];

	## Whether the Touch (pan/zoom) tool is active.
	Function of BoolEmitter is isTouchActive();

	## Whether the Select tool is active.
	Function of BoolEmitter is isSelectActive();

	## Whether the Manipulate (node editing) tool is active.
	Function of BoolEmitter is isManipulateActive();

	## Whether the Circle tool is active.
	Function of BoolEmitter is isCircleActive();

	## Whether the Rectangle tool is active.
	Function of BoolEmitter is isRectangleActive();

	## Whether the Polygon tool is active.
	Function of BoolEmitter is isPolygonActive();

	## Whether the Curve tool is active.
	Function of BoolEmitter is isCurveActive();

	## Whether the Image tool is active.
	Function of BoolEmitter is isImageActive();

	## Whether the Text tool is active.
	Function of BoolEmitter is isTextActive();

	## Whether the Text Box tool is active.
	Function of BoolEmitter is isTextBoxActive();

	## Activates the Touch (pan/zoom) tool.
	Function is chooseTouch();

	## Activates the Select tool.
	Function is chooseSelect();

	## Activates the Manipulate (node editing) tool.
	Function is chooseManipulate();

	## Activates the Circle drawing tool.
	Function is chooseCircle();

	## Activates the Rectangle drawing tool.
	Function is chooseRectangle();

	## Activates the Polygon drawing tool.
	Function is choosePolygon();

	## Activates the Curve drawing tool.
	Function is chooseCurve();

	## Opens an image file dialog and activates the Image placement tool.
	Function is chooseImage();

	## Activates the point Text tool.
	Function is chooseText();

	## Activates the wrapped Text Box tool.
	Function is chooseTextBox();
}
