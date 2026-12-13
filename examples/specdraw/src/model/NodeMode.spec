#! Package specdraw:model
#! Node interpolation mode for polygon and curve [ShapeNode] vertices.

## Vertex interpolation mode (`POINT` = corner, `SHARP` = independent Bezier handles, `SMOOTH` = collinear handles).
Enum is NodeMode{
	replace [String] is namespace: ['specdraw', 'model'];

	POINT,
	SHARP,
	SMOOTH,

	## Converts a persisted integer (`0..2`) to [NodeMode].
	held Function of NodeMode is fromInt(Int is v){
		if { v == 1 } then { return NodeMode:SHARP; }
		if { v == 2 } then { return NodeMode:SMOOTH; }
		return NodeMode:POINT;
	}

	## Converts [NodeMode] to its persisted integer (`0..2`).
	Function of Int is toInt(){
		return match(on: :, when: [
			NodeMode:SHARP: { 1 },
			NodeMode:SMOOTH: { 2 },
			else: { 0 }
		]);
	}

	## Cycles `POINT -> SHARP -> SMOOTH -> POINT`.
	Function of NodeMode is next(){
		return match(on: :, when: [
			NodeMode:POINT: { NodeMode:SHARP },
			NodeMode:SHARP: { NodeMode:SMOOTH },
			else: { NodeMode:POINT }
		]);
	}
}
