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

	## Whether the Circle tool is active.
	Function of BoolEmitter is isCircleActive();

	## Whether the Rectangle tool is active.
	Function of BoolEmitter is isRectangleActive();

	## Activates the Touch (pan/zoom) tool.
	Function is chooseTouch();

	## Activates the Select tool.
	Function is chooseSelect();

	## Activates the Circle drawing tool.
	Function is chooseCircle();

	## Activates the Rectangle drawing tool.
	Function is chooseRectangle();
}
