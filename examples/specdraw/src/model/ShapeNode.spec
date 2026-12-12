#! Package specdraw:model
#! Anchor node with optional cubic Bezier control handles for polygon and curve [DrawShape]s.

## Vertex or Bezier anchor point in document coordinates.
Class is ShapeNode{
	replace [String] is namespace: ['specdraw', 'model'];

	Int is x: 0;
	Int is y: 0;
	Int is cx1: 0;
	Int is cy1: 0;
	Int is cx2: 0;
	Int is cy2: 0;
	Boolean is smooth: false;

	## Initializes a [ShapeNode] at ([x], [y]) with optional incoming/outgoing cubic handles.
	replace Function is init(
		Int is x: 0,
		Int is y: 0,
		Int is cx1: 0,
		Int is cy1: 0,
		Int is cx2: 0,
		Int is cy2: 0,
		Boolean is smooth: false
	){
		:x: x;
		:y: y;
		:cx1: if({ smooth }, { cx1 }, { x });
		:cy1: if({ smooth }, { cy1 }, { y });
		:cx2: if({ smooth }, { cx2 }, { x });
		:cy2: if({ smooth }, { cy2 }, { y });
		:smooth: smooth;
	}

	## Translates this node and its control handles by ([dx], [dy]).
	Function is moveBy(Int is dx, Int is dy){
		x: x + dx;
		y: y + dy;
		cx1: cx1 + dx;
		cy1: cy1 + dy;
		cx2: cx2 + dx;
		cy2: cy2 + dy;
	}
}
