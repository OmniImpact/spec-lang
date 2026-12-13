#! Package specdraw:model
#! Pure vector layer containing ordered [DrawShape] primitives.

## A named, toggleable drawing layer in a [DrawDoc].
Class is DrawLayer{
	replace [String] is namespace: ['specdraw', 'model'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['specdraw', 'model', DrawShape]
	];

	Int is id: 0;
	String is name: 'Layer 1';
	Boolean is visible: true;
	Boolean is isGroup: false;
	Boolean is expanded: true;
	Array of DrawShape is shapes: Array();
	Array of DrawLayer is children: Array();

	## Initializes a [DrawLayer] with [id], [name], [visible], [isGroup], and [expanded].
	replace Function is init(
		Int is id: 0,
		String is name: 'Layer 1',
		Boolean is visible: true,
		Boolean is isGroup: false,
		Boolean is expanded: true
	){
		:id: id;
		:name: name;
		:visible: visible;
		:isGroup: isGroup;
		:expanded: expanded;
	}

	## Returns the index of the topmost visible shape containing ([px], [py]), or `-1` if none.
	Function of Int is hitTestTopShape(Int is px, Int is py){
		if { !visible } then { return -1; }
		local Int is i: shapes:length() - 1;
		while { i >= 0 } {
			local DrawShape is s: shapes:get(index: i);
			if { s:visible && s:containsPoint(px: px, py: py) } then {
				return i;
			}
			i: i - 1;
		}
		return -1;
	}

	## Finds the [DrawShape] with [shapeId] in this layer or any descendant group, or returns an empty shape (`id == 0`).
	Function of DrawShape is findShapeById(Int is shapeId){
		local DrawLayer is selfLayer: :;
		local Array of DrawLayer is stack: Array([selfLayer]);
		while { stack:length() > 0 } {
			local DrawLayer is cur: stack:get(index: stack:length() - 1);
			stack:removeAt(index: stack:length() - 1);
			local Int is i: 0;
			while { i < cur:shapes:length() } {
				local DrawShape is s: cur:shapes:get(index: i);
				if { s:id == shapeId } then { return s; }
				i: i + 1;
			}
			local Int is ci: 0;
			while { ci < cur:children:length() } {
				stack:add(item: cur:children:get(index: ci));
				ci: ci + 1;
			}
		}
		return DrawShape();
	}

	## Removes the [DrawShape] with [shapeId] from this layer or any descendant group, returning `true` if removed.
	Function of Boolean is removeShapeById(Int is shapeId){
		local DrawLayer is selfLayer: :;
		local Array of DrawLayer is stack: Array([selfLayer]);
		while { stack:length() > 0 } {
			local DrawLayer is cur: stack:get(index: stack:length() - 1);
			stack:removeAt(index: stack:length() - 1);
			local Int is i: 0;
			while { i < cur:shapes:length() } {
				if { cur:shapes:get(index: i):id == shapeId } then {
					cur:shapes:removeAt(index: i);
					return true;
				}
				i: i + 1;
			}
			local Int is ci: 0;
			while { ci < cur:children:length() } {
				stack:add(item: cur:children:get(index: ci));
				ci: ci + 1;
			}
		}
		return false;
	}

	## Finds the [DrawLayer] with [layerId] in this subtree, or returns an empty layer (`id == 0`).
	Function of DrawLayer is findLayerById(Int is layerId){
		local DrawLayer is selfLayer: :;
		local Array of DrawLayer is stack: Array([selfLayer]);
		while { stack:length() > 0 } {
			local DrawLayer is cur: stack:get(index: stack:length() - 1);
			stack:removeAt(index: stack:length() - 1);
			if { cur:id == layerId } then { return cur; }
			local Int is ci: 0;
			while { ci < cur:children:length() } {
				stack:add(item: cur:children:get(index: ci));
				ci: ci + 1;
			}
		}
		return DrawLayer();
	}
}
