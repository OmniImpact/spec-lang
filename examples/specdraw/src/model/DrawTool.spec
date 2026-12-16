#! Package specdraw:model
#! Active drawing tool selection enum.

## Tool modes available in the SpecDraw toolbox.
Enum is DrawTool{
	replace [String] is namespace: ['specdraw', 'model'];

	TOUCH,
	SELECT,
	MANIPULATE,
	RECTANGLE,
	CIRCLE,
	POLYGON,
	CURVE,
	IMAGE,
	TEXT,
	TEXT_BOX
}
