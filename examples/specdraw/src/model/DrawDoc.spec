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
	Boolean is dirty: false;
	Array of DrawLayer is layers: Array();
	Int is activeLayerIndex: 0;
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
		Boolean is dirty: false
	){
		:title: title;
		:filePath: filePath;
		:width: width;
		:height: height;
		:unit: unit;
		:backgroundColor: backgroundColor;
		:dirty: dirty;
		layers:add(item: DrawLayer(name: 'Layer 1', visible: true));
	}

	## Returns the currently active [DrawLayer], creating a default layer if empty.
	Function of DrawLayer is activeLayer(){
		if { layers:length() == 0 } then {
			layers:add(item: DrawLayer(name: 'Layer 1', visible: true));
			activeLayerIndex: 0;
		}
		if { activeLayerIndex < 0 || activeLayerIndex >= layers:length() } then {
			activeLayerIndex: 0;
		}
		return layers:get(index: activeLayerIndex);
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
