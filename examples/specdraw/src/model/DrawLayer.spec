#! Package specdraw:model
#! Pure vector layer containing ordered [DrawShape] primitives.

## A named, toggleable drawing layer in a [DrawDoc].
Class is DrawLayer{
	replace [String] is namespace: ['specdraw', 'model'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['specdraw', 'model', DrawShape]
	];

	String is name: 'Layer 1';
	Boolean is visible: true;
	Array of DrawShape is shapes: Array();

	## Initializes a [DrawLayer] with [name] and [visible].
	replace Function is init(String is name: 'Layer 1', Boolean is visible: true){
		:name: name;
		:visible: visible;
	}

	## Returns the index of the topmost shape containing ([px], [py]), or `-1` if none.
	Function of Int is hitTestTopShape(Int is px, Int is py){
		if { !visible } then { return -1; }
		local Int is i: shapes:length() - 1;
		while { i >= 0 } {
			if { shapes:get(index: i):containsPoint(px: px, py: py) } then {
				return i;
			}
			i: i - 1;
		}
		return -1;
	}

	## Finds the [DrawShape] with [shapeId], or returns an empty shape (`id == 0`).
	Function of DrawShape is findShapeById(Int is shapeId){
		local Int is i: 0;
		while { i < shapes:length() } {
			local DrawShape is s: shapes:get(index: i);
			if { s:id == shapeId } then { return s; }
			i: i + 1;
		}
		return DrawShape();
	}

	## Removes the [DrawShape] with [shapeId], returning `true` if removed.
	Function of Boolean is removeShapeById(Int is shapeId){
		local Int is i: 0;
		while { i < shapes:length() } {
			if { shapes:get(index: i):id == shapeId } then {
				shapes:removeAt(index: i);
				return true;
			}
			i: i + 1;
		}
		return false;
	}
}
