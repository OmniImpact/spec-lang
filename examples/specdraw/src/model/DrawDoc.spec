#! Package specdraw:model
#! Pure domain model for a SpecDraw vector drawing document.

## Domain state for a single open drawing document.
Class is DrawDoc{
	replace [String] is namespace: ['specdraw', 'model'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['specdraw', 'model', [DocUnit, DrawLayer, DrawShape, ShapeKind, ShapeNode]]
	];

	String is title: 'Untitled';
	String is filePath: '';
	Int is width: 800;
	Int is height: 600;
	DocUnit is unit: DocUnit:PIXELS;
	Int is backgroundColor: 0xFFFFFFFF;
	Boolean is gridEnabled: false;
	Boolean is snapToGrid: false;
	Int is gridSpacing: 20;
	Boolean is dirty: false;
	Array of DrawLayer is layers: Array();
	Int is activeLayerIndex: 0;
	Int is activeLayerId: 1;
	Int is nextLayerId: 2;
	Int is nextShapeId: 1;
	Array of String is undoStack: Array();
	Array of String is redoStack: Array();

	## Initializes a [DrawDoc] with optional [title], [filePath], [width], [height], [unit], [backgroundColor], and [dirty] state.
	replace Function is init(
		String is title: 'Untitled',
		String is filePath: '',
		Int is width: 800,
		Int is height: 600,
		DocUnit is unit: DocUnit:PIXELS,
		Int is backgroundColor: 0xFFFFFFFF,
		Boolean is gridEnabled: false,
		Boolean is snapToGrid: false,
		Int is gridSpacing: 20,
		Boolean is dirty: false
	){
		:title: title;
		:filePath: filePath;
		:width: width;
		:height: height;
		:unit: unit;
		:backgroundColor: backgroundColor;
		:gridEnabled: gridEnabled;
		:snapToGrid: snapToGrid;
		:gridSpacing: if({ gridSpacing < 4 }, { 4 }, { gridSpacing });
		:dirty: dirty;
		layers:add(item: DrawLayer(id: 1, name: 'Layer 1', visible: true));
		activeLayerId: 1;
		nextLayerId: 2;
	}

	## Assigns unique layer IDs to any layer or child group missing one.
	Function is ensureLayerIds(){
		local Array of DrawLayer is stack: Array();
		local Int is i: 0;
		while { i < layers:length() } {
			stack:add(item: layers:get(index: i));
			i: i + 1;
		}
		while { stack:length() > 0 } {
			local DrawLayer is cur: stack:get(index: stack:length() - 1);
			stack:removeAt(index: stack:length() - 1);
			if { cur:id <= 0 } then {
				cur:id: nextLayerId;
				nextLayerId: nextLayerId + 1;
			} else if { cur:id >= nextLayerId } then {
				nextLayerId: cur:id + 1;
			}
			local Int is ci: 0;
			while { ci < cur:children:length() } {
				stack:add(item: cur:children:get(index: ci));
				ci: ci + 1;
			}
		}
	}

	## Finds the [DrawLayer] with [layerId], or returns an empty layer (`id == 0`).
	Function of DrawLayer is findLayerById(Int is layerId){
		if { layerId <= 0 } then { return DrawLayer(); }
		local Int is i: 0;
		while { i < layers:length() } {
			local DrawLayer is found: layers:get(index: i):findLayerById(layerId: layerId);
			if { found:id > 0 } then { return found; }
			i: i + 1;
		}
		return DrawLayer();
	}

	## Returns the currently active [DrawLayer], creating a default layer if empty.
	Function of DrawLayer is activeLayer(){
		if { layers:length() == 0 } then {
			local Int is lid: nextLayerId;
			nextLayerId: nextLayerId + 1;
			layers:add(item: DrawLayer(id: lid, name: 'Layer 1', visible: true));
			activeLayerIndex: 0;
			activeLayerId: lid;
		}
		local DrawLayer is byId: findLayerById(layerId: activeLayerId);
		if { byId:id > 0 && !byId:isGroup } then { return byId; }
		if { activeLayerIndex < 0 || activeLayerIndex >= layers:length() } then {
			activeLayerIndex: 0;
		}
		local DrawLayer is root: layers:get(index: activeLayerIndex);
		if { !root:isGroup } then { return root; }
		local Array of DrawLayer is stack: Array([root]);
		while { stack:length() > 0 } {
			local DrawLayer is cur: stack:get(index: stack:length() - 1);
			stack:removeAt(index: stack:length() - 1);
			if { !cur:isGroup } then { return cur; }
			local Int is ci: cur:children:length() - 1;
			while { ci >= 0 } {
				stack:add(item: cur:children:get(index: ci));
				ci: ci - 1;
			}
		}
		return root;
	}

	## Collects all visible [DrawShape]s in bottom-to-top render order, respecting ancestor group visibility.
	Function is collectVisibleShapes(Array of DrawShape is out){
		local Array of DrawLayer is stack: Array();
		local Int is i: layers:length() - 1;
		while { i >= 0 } {
			stack:add(item: layers:get(index: i));
			i: i - 1;
		}
		while { stack:length() > 0 } {
			local DrawLayer is cur: stack:get(index: stack:length() - 1);
			stack:removeAt(index: stack:length() - 1);
			if { cur:visible } then {
				if { cur:isGroup } then {
					local Int is ci: cur:children:length() - 1;
					while { ci >= 0 } {
						stack:add(item: cur:children:get(index: ci));
						ci: ci - 1;
					}
				} else {
					local Int is si: 0;
					while { si < cur:shapes:length() } {
						local DrawShape is s: cur:shapes:get(index: si);
						if { s:visible } then { out:add(item: s); }
						si: si + 1;
					}
				}
			}
		}
	}

	## Returns the topmost visible [DrawShape] at ([px], [py]) across all layers, or an empty shape (`id == 0`).
	Function of DrawShape is hitTestTopVisibleShape(Int is px, Int is py){
		local Array of DrawShape is vis: Array();
		collectVisibleShapes(out: vis);
		local Int is i: vis:length() - 1;
		while { i >= 0 } {
			local DrawShape is s: vis:get(index: i);
			if { s:containsPoint(px: px, py: py) } then { return s; }
			i: i - 1;
		}
		return DrawShape();
	}

	## Appends a new [DrawShape] to the active layer and returns its assigned shape ID.
	Function of Int is addShape(
		ShapeKind is kind,
		Int is x,
		Int is y,
		Int is w,
		Int is h,
		Int is fillColor: 0xFF4C8BF5,
		Int is strokeColor: 0xFF1B3A70,
		Int is strokeWidth: 2
	){
		local Int is sid: nextShapeId;
		nextShapeId: nextShapeId + 1;
		activeLayer():shapes:add(item: DrawShape(
			id: sid, kind: kind, x: x, y: y, w: w, h: h,
			fillColor: fillColor, strokeColor: strokeColor, strokeWidth: strokeWidth
		));
		dirty: true;
		return sid;
	}

	## Appends a new node-based [DrawShape] (`POLYGON` or `CURVE`) to the active layer and returns its ID.
	Function of Int is addNodeShape(
		ShapeKind is kind,
		Array of ShapeNode is nodes,
		Boolean is closed: true,
		Int is fillColor: 0xFF4C8BF5,
		Int is strokeColor: 0xFF1B3A70,
		Int is strokeWidth: 2
	){
		local Int is sid: nextShapeId;
		nextShapeId: nextShapeId + 1;
		local DrawShape is shape: (
			id: sid, kind: kind, closed: closed,
			fillColor: fillColor, strokeColor: strokeColor, strokeWidth: strokeWidth,
			nodes: nodes
		);
		shape:recomputeBoundsFromNodes();
		activeLayer():shapes:add(item: shape);
		dirty: true;
		return sid;
	}

	## Finds a [DrawShape] by [shapeId] across layers, or returns an empty shape (`id == 0`).
	Function of DrawShape is findShapeById(Int is shapeId){
		if { shapeId <= 0 } then { return DrawShape(); }
		local Int is li: 0;
		while { li < layers:length() } {
			local DrawShape is found: layers:get(index: li):findShapeById(shapeId: shapeId);
			if { found:id > 0 } then { return found; }
			li: li + 1;
		}
		return DrawShape();
	}

	## Removes a [DrawShape] by [shapeId] from its layer, returning `true` if removed.
	Function of Boolean is removeShapeById(Int is shapeId){
		if { shapeId <= 0 } then { return false; }
		local Int is li: 0;
		while { li < layers:length() } {
			if { layers:get(index: li):removeShapeById(shapeId: shapeId) } then {
				dirty: true;
				return true;
			}
			li: li + 1;
		}
		return false;
	}

	## Returns the display label for tabs and window titles.
	Function of String is displayTitle(){
		if { dirty } then {
			return "{{title}}*";
		}
		return title;
	}

	## Returns a concise dimension summary string.
	Function of String is dimensionSummary(){
		local String is unitStr: if({ unit == DocUnit:POINTS }, { 'pt' }, { 'px' });
		return "{{width}} x {{height}} {{unitStr}}";
	}
}
