#! Package specdraw:model
#! Pure JSON codec for [DrawDoc] files and recent file lists.

## Encodes and decodes [DrawDoc] documents and recent file path lists.
Class is DrawJsonCodec{
	replace [String] is namespace: ['specdraw', 'model'];

	merge [[String]] is using: [
		['base', 'core', SpecError],
		['base', 'struct', [Array, Map]],
		['base', 'data', [as Json(), JsonBool, JsonNumber]],
		['base', 'fabric', ThemePreset],
		['specdraw', 'model', [DocUnit, DrawDoc, DrawLayer, DrawShape, FillKind, ShapeKind, ShapeNode]]
	];

	## Encodes [doc] into formatted JSON text.
	Function of String is encodeDoc(DrawDoc is doc){
		local Map of Any is root: Map();
		root:set(key: 'version', value: JsonNumber(rawText: '1', isFloating: false));
		root:set(key: 'title', value: doc:title);
		root:set(key: 'width', value: JsonNumber(rawText: "{{doc:width}}", isFloating: false));
		root:set(key: 'height', value: JsonNumber(rawText: "{{doc:height}}", isFloating: false));
		local String is unitStr: if({ doc:unit == DocUnit:POINTS }, { 'pt' }, { 'px' });
		root:set(key: 'unit', value: unitStr);
		root:set(key: 'backgroundColor', value: JsonNumber(rawText: "{{doc:backgroundColor}}", isFloating: false));
		local Array of Any is layersArr: Array();
		doc:layers:each(action: local Function(DrawLayer is layer){
			layersArr:add(item: encodeLayer(layer: layer));
		});
		root:set(key: 'layers', value: layersArr);
		return format(value: root);
	}

	local Function of Map of Any is encodeLayer(DrawLayer is layer){
		local Map of Any is lMap: Map();
		lMap:set(key: 'name', value: layer:name);
		lMap:set(key: 'visible', value: JsonBool(value: layer:visible));
		lMap:set(key: 'isGroup', value: JsonBool(value: layer:isGroup));
		lMap:set(key: 'expanded', value: JsonBool(value: layer:expanded));
		local Array of Any is shapesArr: Array();
		layer:shapes:each(action: local Function(DrawShape is s){
			local Map of Any is sMap: Map();
			sMap:set(key: 'kind', value: encodeKind(kind: s:kind));
			sMap:set(key: 'visible', value: JsonBool(value: s:visible));
			sMap:set(key: 'x', value: JsonNumber(rawText: "{{s:x}}", isFloating: false));
			sMap:set(key: 'y', value: JsonNumber(rawText: "{{s:y}}", isFloating: false));
			sMap:set(key: 'w', value: JsonNumber(rawText: "{{s:w}}", isFloating: false));
			sMap:set(key: 'h', value: JsonNumber(rawText: "{{s:h}}", isFloating: false));
			sMap:set(key: 'cornerRadius', value: JsonNumber(rawText: "{{s:cornerRadius}}", isFloating: false));
			sMap:set(key: 'fillKind', value: encodeFillKind(fk: s:fillKind));
			sMap:set(key: 'fillColor', value: JsonNumber(rawText: "{{s:fillColor}}", isFloating: false));
			sMap:set(key: 'fillColor2', value: JsonNumber(rawText: "{{s:fillColor2}}", isFloating: false));
			sMap:set(key: 'gradAngleDeg', value: JsonNumber(rawText: "{{s:gradAngleDeg}}", isFloating: true));
			sMap:set(key: 'strokeColor', value: JsonNumber(rawText: "{{s:strokeColor}}", isFloating: false));
			sMap:set(key: 'strokeWidth', value: JsonNumber(rawText: "{{s:strokeWidth}}", isFloating: false));
			sMap:set(key: 'closed', value: JsonBool(value: s:closed));
			if { s:nodes:length() > 0 } then {
				local Array of Any is nodesArr: Array();
				s:nodes:each(action: local Function(ShapeNode is nd){
					local Map of Any is nMap: Map();
					nMap:set(key: 'x', value: JsonNumber(rawText: "{{nd:x}}", isFloating: true));
					nMap:set(key: 'y', value: JsonNumber(rawText: "{{nd:y}}", isFloating: true));
					nMap:set(key: 'cx1', value: JsonNumber(rawText: "{{nd:cx1}}", isFloating: true));
					nMap:set(key: 'cy1', value: JsonNumber(rawText: "{{nd:cy1}}", isFloating: true));
					nMap:set(key: 'cx2', value: JsonNumber(rawText: "{{nd:cx2}}", isFloating: true));
					nMap:set(key: 'cy2', value: JsonNumber(rawText: "{{nd:cy2}}", isFloating: true));
					nMap:set(key: 'smooth', value: JsonBool(value: nd:smooth));
					nodesArr:add(item: nMap);
				});
				sMap:set(key: 'nodes', value: nodesArr);
			}
			shapesArr:add(item: sMap);
		});
		lMap:set(key: 'shapes', value: shapesArr);
		if { layer:children:length() > 0 } then {
			local Array of Any is childArr: Array();
			local Int is ci: 0;
			while { ci < layer:children:length() } {
				childArr:add(item: encodeLayer(layer: layer:children:get(index: ci)));
				ci: ci + 1;
			}
			lMap:set(key: 'children', value: childArr);
		}
		return lMap;
	}

	## Decodes [jsonText] into a [DrawDoc], returning defaults for missing fields.
	Function of DrawDoc is decodeDoc(String is jsonText, String is fallbackTitle: 'Untitled', String is filePath: ''){
		local DrawDoc is doc: (title: fallbackTitle, filePath: filePath);
		if { jsonText:trim():length() == 0 } then { return doc; }
		try {
			local Map of Any is root: parseObjectText(text: jsonText);
			local String is t: getString(obj: root, key: 'title', default: fallbackTitle);
			if { t:length() > 0 } then { doc:title: t; }
			local Int is w: getInt(obj: root, key: 'width', default: 800);
			if { w > 0 } then { doc:width: w; }
			local Int is h: getInt(obj: root, key: 'height', default: 600);
			if { h > 0 } then { doc:height: h; }
			local String is uStr: getString(obj: root, key: 'unit', default: 'px');
			doc:unit: if({ uStr == 'pt' }, { DocUnit:POINTS }, { DocUnit:PIXELS });
			if { root:has(key: 'backgroundColor') } then {
				doc:backgroundColor: getInt(obj: root, key: 'backgroundColor', default: 0xFFFFFFFF);
			}
			if { root:has(key: 'layers') } then {
				local Array of Any is layersArr: root:get(key: 'layers', default: Array()) as Array;
				if { layersArr:length() > 0 } then {
					doc:layers:clear();
					layersArr:each(action: local Function(Any is lElem){
						doc:layers:add(item: decodeLayer(lMap: lElem as Map, doc: doc));
					});
					doc:ensureLayerIds();
				}
			}
			return doc;
		} guard { (SpecError is _err) of Any
			return doc;
		}
	}

	local Function of DrawLayer is decodeLayer(Map of Any is lMap, DrawDoc is doc){
		local Int is lid: doc:nextLayerId;
		doc:nextLayerId: doc:nextLayerId + 1;
		local DrawLayer is layer: (
			id: lid,
			name: getString(obj: lMap, key: 'name', default: 'Layer 1'),
			visible: getBool(obj: lMap, key: 'visible', default: true),
			isGroup: getBool(obj: lMap, key: 'isGroup', default: false),
			expanded: getBool(obj: lMap, key: 'expanded', default: true)
		);
		if { lMap:has(key: 'shapes') } then {
			local Array of Any is shapesArr: lMap:get(key: 'shapes', default: Array()) as Array;
			shapesArr:each(action: local Function(Any is sElem){
				local Map of Any is sMap: sElem as Map;
				local ShapeKind is k: decodeKind(kindStr: getString(obj: sMap, key: 'kind', default: 'rectangle'));
				local FillKind is fk: decodeFillKind(fkStr: getString(obj: sMap, key: 'fillKind', default: 'solid'));
				local Array of ShapeNode is shapeNodes: decodeNodes(sMap: sMap);
				local Int is sid: doc:nextShapeId;
				doc:nextShapeId: doc:nextShapeId + 1;
				local DrawShape is shape: (
					id: sid,
					kind: k,
					visible: getBool(obj: sMap, key: 'visible', default: true),
					x: getInt(obj: sMap, key: 'x', default: 0),
					y: getInt(obj: sMap, key: 'y', default: 0),
					w: getInt(obj: sMap, key: 'w', default: 40),
					h: getInt(obj: sMap, key: 'h', default: 40),
					cornerRadius: getInt(obj: sMap, key: 'cornerRadius', default: 0),
					fillKind: fk,
					fillColor: getInt(obj: sMap, key: 'fillColor', default: 0xFF4C8BF5),
					fillColor2: getInt(obj: sMap, key: 'fillColor2', default: 0xFF1E3A8A),
					gradAngleDeg: getFloat(obj: sMap, key: 'gradAngleDeg', default: 0.0),
					strokeColor: getInt(obj: sMap, key: 'strokeColor', default: 0xFF1B3A70),
					strokeWidth: getInt(obj: sMap, key: 'strokeWidth', default: 2),
					closed: getBool(obj: sMap, key: 'closed', default: true),
					nodes: shapeNodes
				);
				if { shapeNodes:length() > 0 } then { shape:recomputeBoundsFromNodes(); }
				layer:shapes:add(item: shape);
			});
		}
		if { lMap:has(key: 'children') } then {
			local Array of Any is childArr: lMap:get(key: 'children', default: Array()) as Array;
			local Int is ci: 0;
			while { ci < childArr:length() } {
				layer:children:add(item: decodeLayer(lMap: childArr:get(index: ci) as Map, doc: doc));
				ci: ci + 1;
			}
		}
		return layer;
	}

	local Function of String is encodeKind(ShapeKind is kind){
		if { kind == ShapeKind:CIRCLE } then { return 'circle'; }
		if { kind == ShapeKind:POLYGON } then { return 'polygon'; }
		if { kind == ShapeKind:CURVE } then { return 'curve'; }
		return 'rectangle';
	}

	local Function of ShapeKind is decodeKind(String is kindStr){
		if { kindStr == 'circle' } then { return ShapeKind:CIRCLE; }
		if { kindStr == 'polygon' } then { return ShapeKind:POLYGON; }
		if { kindStr == 'curve' } then { return ShapeKind:CURVE; }
		return ShapeKind:RECTANGLE;
	}

	local Function of String is encodeFillKind(FillKind is fk){
		if { fk == FillKind:LINEAR_GRADIENT } then { return 'linear'; }
		if { fk == FillKind:RADIAL_GRADIENT } then { return 'radial'; }
		return 'solid';
	}

	local Function of FillKind is decodeFillKind(String is fkStr){
		if { fkStr == 'linear' } then { return FillKind:LINEAR_GRADIENT; }
		if { fkStr == 'radial' } then { return FillKind:RADIAL_GRADIENT; }
		return FillKind:SOLID;
	}

	local Function of Array of ShapeNode is decodeNodes(Map of Any is sMap){
		local Array of ShapeNode is out: Array();
		if { !sMap:has(key: 'nodes') } then { return out; }
		local Array of Any is arr: sMap:get(key: 'nodes', default: Array()) as Array;
		arr:each(action: local Function(Any is nElem){
			local Map of Any is nMap: nElem as Map;
			out:add(item: ShapeNode(
				x: getFloat(obj: nMap, key: 'x', default: 0.0),
				y: getFloat(obj: nMap, key: 'y', default: 0.0),
				cx1: getFloat(obj: nMap, key: 'cx1', default: 0.0),
				cy1: getFloat(obj: nMap, key: 'cy1', default: 0.0),
				cx2: getFloat(obj: nMap, key: 'cx2', default: 0.0),
				cy2: getFloat(obj: nMap, key: 'cy2', default: 0.0),
				smooth: getBool(obj: nMap, key: 'smooth', default: false)
			));
		});
		return out;
	}

	## Encodes recent file paths into JSON text.
	Function of String is encodeRecent(Array of String is paths){
		local Map of Any is root: Map();
		local Array of Any is arr: Array();
		paths:each(action: local Function(String is p){
			arr:add(item: p);
		});
		root:set(key: 'recent', value: arr);
		return format(value: root);
	}

	## Decodes recent file paths from JSON text.
	Function of Array of String is decodeRecent(String is jsonText){
		local Array of String is out: Array();
		if { jsonText:trim():length() == 0 } then { return out; }
		try {
			local Map of Any is root: parseObjectText(text: jsonText);
			if { root:has(key: 'recent') } then {
				local Array of Any is arr: root:get(key: 'recent', default: Array()) as Array;
				arr:each(action: local Function(Any is elem){
					local String is s: elem as String;
					if { s:length() > 0 } then { out:add(item: s); }
				});
			}
			return out;
		} guard { (SpecError is _err) of Any
			return out;
		}
	}

	## Encodes [preset] into settings JSON text.
	Function of String is encodeTheme(ThemePreset is preset){
		local Map of Any is root: Map();
		local String is tStr: if({ preset == ThemePreset:LIGHT }, { 'light' }, { 'dark' });
		root:set(key: 'theme', value: tStr);
		return format(value: root);
	}

	## Decodes a [ThemePreset] from settings JSON text, defaulting to `ThemePreset:DARK`.
	Function of ThemePreset is decodeTheme(String is jsonText){
		if { jsonText:trim():length() == 0 } then { return ThemePreset:DARK; }
		try {
			local Map of Any is root: parseObjectText(text: jsonText);
			local String is tStr: getString(obj: root, key: 'theme', default: 'dark');
			if { tStr == 'light' } then { return ThemePreset:LIGHT; }
			return ThemePreset:DARK;
		} guard { (SpecError is _err) of Any
			return ThemePreset:DARK;
		}
	}
}
