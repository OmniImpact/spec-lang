#! Package specdraw:model
#! Anchor node with optional sub-pixel cubic Bezier control handles for polygon and curve [DrawShape]s.

## Vertex or Bezier anchor point in document coordinates (`Float` precision).
Class is ShapeNode{
	replace [String] is namespace: ['specdraw', 'model'];

	merge [[String]] is using: [
		['specdraw', 'model', NodeMode]
	];

	Float is x: 0.0;
	Float is y: 0.0;
	Float is cx1: 0.0;
	Float is cy1: 0.0;
	Float is cx2: 0.0;
	Float is cy2: 0.0;
	Boolean is smooth: false;
	# Node mode: 0 = Point (corner, no handles), 1 = Sharp (independent handles), 2 = Smooth (collinear handles)
	Int is mode: 0;

	## Initializes a [ShapeNode] at ([x], [y]) with optional incoming/outgoing cubic handles.
	replace Function is init(
		Float is x: 0.0,
		Float is y: 0.0,
		Float is cx1: 0.0,
		Float is cy1: 0.0,
		Float is cx2: 0.0,
		Float is cy2: 0.0,
		Boolean is smooth: false,
		Int is mode: -1
	){
		:x: x;
		:y: y;
		local Int is resolvedMode: mode;
		local Boolean is anyHandleNonZero: cx1 != 0.0 || cy1 != 0.0 || cx2 != 0.0 || cy2 != 0.0;
		local Boolean is anyHandleOffset: cx1 != x || cy1 != y || cx2 != x || cy2 != y;
		if { resolvedMode < 0 || resolvedMode > 2 } then {
			if { smooth } then {
				resolvedMode: 2;
			} else if { anyHandleNonZero && anyHandleOffset } then {
				resolvedMode: 1;
			} else {
				resolvedMode: 0;
			}
		}
		:mode: resolvedMode;
		:smooth: resolvedMode == 2;
		local Boolean is hasH: resolvedMode != 0;
		:cx1: if({ hasH }, { cx1 }, { x });
		:cy1: if({ hasH }, { cy1 }, { y });
		:cx2: if({ hasH }, { cx2 }, { x });
		:cy2: if({ hasH }, { cy2 }, { y });
	}

	## Returns the [NodeMode] enum corresponding to [mode].
	Function of NodeMode is nodeMode(){
		return NodeMode:fromInt(v: mode);
	}

	## Updates [mode] and [smooth] from [nm].
	Function is setNodeMode(NodeMode is nm){
		mode: nm:toInt();
		smooth: nm == NodeMode:SMOOTH;
	}

	## Returns `true` when this node exposes cubic Bezier control handles (`SHARP` or `SMOOTH`).
	Function of Boolean is hasHandles(){
		return nodeMode() != NodeMode:POINT || smooth;
	}

	## Translates this node and its control handles by ([dx], [dy]).
	Function is moveBy(Float is dx, Float is dy){
		x: x + dx;
		y: y + dy;
		cx1: cx1 + dx;
		cy1: cy1 + dy;
		cx2: cx2 + dx;
		cy2: cy2 + dy;
	}
}
