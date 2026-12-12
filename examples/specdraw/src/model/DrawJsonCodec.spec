#! Package specdraw:model
#! Pure JSON codec for [DrawDoc] files and recent file lists.

## Encodes and decodes [DrawDoc] documents and recent file path lists.
Class is DrawJsonCodec{
	replace [String] is namespace: ['specdraw', 'model'];

	merge [[String]] is using: [
		['base', 'core', SpecError],
		['base', 'struct', [Array, Map]],
		['base', 'data', [as Json(), JsonBool, JsonNumber]],
		['specdraw', 'model', [DocUnit, DrawDoc, DrawLayer, DrawShape, ShapeKind]]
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
			local Map of Any is lMap: Map();
			lMap:set(key: 'name', value: layer:name);
			lMap:set(key: 'visible', value: JsonBool(value: layer:visible));
			local Array of Any is shapesArr: Array();
			layer:shapes:each(action: local Function(DrawShape is s){
				local Map of Any is sMap: Map();
				local String is kindStr: if({ s:kind == ShapeKind:CIRCLE }, { 'circle' }, { 'rectangle' });
				sMap:set(key: 'kind', value: kindStr);
				sMap:set(key: 'x', value: JsonNumber(rawText: "{{s:x}}", isFloating: false));
				sMap:set(key: 'y', value: JsonNumber(rawText: "{{s:y}}", isFloating: false));
				sMap:set(key: 'w', value: JsonNumber(rawText: "{{s:w}}", isFloating: false));
				sMap:set(key: 'h', value: JsonNumber(rawText: "{{s:h}}", isFloating: false));
				sMap:set(key: 'fillColor', value: JsonNumber(rawText: "{{s:fillColor}}", isFloating: false));
				sMap:set(key: 'strokeColor', value: JsonNumber(rawText: "{{s:strokeColor}}", isFloating: false));
				sMap:set(key: 'strokeWidth', value: JsonNumber(rawText: "{{s:strokeWidth}}", isFloating: false));
				shapesArr:add(item: sMap);
			});
			lMap:set(key: 'shapes', value: shapesArr);
			layersArr:add(item: lMap);
		});
		root:set(key: 'layers', value: layersArr);
		return format(value: root);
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
				}
			}
			return doc;
		} guard { (SpecError is _err) of Any
			return doc;
		}
	}

	local Function of DrawLayer is decodeLayer(Map of Any is lMap, DrawDoc is doc){
		local DrawLayer is layer: (
			name: getString(obj: lMap, key: 'name', default: 'Layer 1'),
			visible: getBool(obj: lMap, key: 'visible', default: true)
		);
		if { !lMap:has(key: 'shapes') } then { return layer; }
		local Array of Any is shapesArr: lMap:get(key: 'shapes', default: Array()) as Array;
		shapesArr:each(action: local Function(Any is sElem){
			local Map of Any is sMap: sElem as Map;
			local String is kStr: getString(obj: sMap, key: 'kind', default: 'rectangle');
			local ShapeKind is k: if({ kStr == 'circle' }, { ShapeKind:CIRCLE }, { ShapeKind:RECTANGLE });
			local Int is sid: doc:nextShapeId;
			doc:nextShapeId: doc:nextShapeId + 1;
			layer:shapes:add(item: DrawShape(
				id: sid,
				kind: k,
				x: getInt(obj: sMap, key: 'x', default: 0),
				y: getInt(obj: sMap, key: 'y', default: 0),
				w: getInt(obj: sMap, key: 'w', default: 40),
				h: getInt(obj: sMap, key: 'h', default: 40),
				fillColor: getInt(obj: sMap, key: 'fillColor', default: 0xFF4C8BF5),
				strokeColor: getInt(obj: sMap, key: 'strokeColor', default: 0xFF1B3A70),
				strokeWidth: getInt(obj: sMap, key: 'strokeWidth', default: 2)
			));
		});
		return layer;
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
}
