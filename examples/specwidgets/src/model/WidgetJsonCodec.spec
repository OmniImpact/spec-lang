#! Package specwidgets:model
#! Pure JSON codec for [WidgetDoc], recent file lists, and run-mode IPC state.

## Serializes and deserializes [WidgetDoc] and run-mode state to/from JSON.
Class is WidgetJsonCodec{
	replace [String] is namespace: ['specwidgets', 'model'];

	merge [[String]] is using: [
		['base', 'struct', [Array, Map]],
		['base', 'fabric', StrokeStyle],
		['base', 'data', [as Json(), JsonBool, JsonNumber]],
		['specwidgets', 'model', [ItemPlacement, SurfaceFillKind, WidgetAlign, WidgetDoc, WidgetItem, WidgetItemKind, WidgetTextAlign]]
	];

	## Serializes [doc] into pretty-formatted JSON text.
	Function of String is encodeDoc(WidgetDoc is doc){
		return format(value: docToMap(doc: doc));
	}

	## Encodes [doc] into a [Map] suitable for JSON serialization.
	Function of Map of Any is docToMap(WidgetDoc is doc){
		local Map of Any is root: Map();
		root:set(key: 'widgetName', value: doc:widgetName);
		root:set(key: 'widthPt', value: JsonNumber(rawText: "{{doc:widthPt}}", isFloating: false));
		root:set(key: 'heightPt', value: JsonNumber(rawText: "{{doc:heightPt}}", isFloating: false));
		root:set(key: 'gridSizePt', value: JsonNumber(rawText: "{{doc:gridSizePt}}", isFloating: false));
		root:set(key: 'gridOpacity', value: JsonNumber(rawText: "{{doc:gridOpacity}}", isFloating: false));
		root:set(key: 'snapEnabled', value: JsonBool(value: doc:snapEnabled));
		root:set(key: 'showGrid', value: JsonBool(value: doc:showGrid));
		root:set(key: 'nextItemId', value: JsonNumber(rawText: "{{doc:nextItemId}}", isFloating: false));

		local Array of Any is itemsArr: Array();
		doc:items:each(action: local Function(WidgetItem is item){
			itemsArr:add(item: itemToMap(item: item));
		});
		root:set(key: 'items', value: itemsArr);
		local Array of Any is varsArr: Array();
		doc:variables:each(action: local Function(String is vk){
			varsArr:add(item: vk);
		});
		root:set(key: 'variables', value: varsArr);
		return root;
	}

	## Parses JSON text into a [WidgetDoc], falling back to a default document on parse failure.
	Function of WidgetDoc is decodeDoc(String is jsonText){
		local WidgetDoc is doc: ();
		if { jsonText:trim():length() == 0 } then { return doc; }
		try {
			local Map of Any is root: parseObjectText(text: jsonText);
			return mapToDoc(root: root);
		} guard { (SpecError is _err) of Any
			return WidgetDoc();
		}
	}

	## Decodes a [Map] into a [WidgetDoc].
	Function of WidgetDoc is mapToDoc(Map of Any is root){
		local WidgetDoc is doc: ();
		doc:widgetName: getString(obj: root, key: 'widgetName', default: 'My Widget');
		doc:widthPt: getInt(obj: root, key: 'widthPt', default: 400);
		doc:heightPt: getInt(obj: root, key: 'heightPt', default: 300);
		doc:gridSizePt: getInt(obj: root, key: 'gridSizePt', default: 10);
		local Int is gOp: getInt(obj: root, key: 'gridOpacity', default: 64);
		if { gOp < 5 } then { gOp: 5; }
		if { gOp > 213 } then { gOp: 213; }
		doc:gridOpacity: gOp;
		doc:snapEnabled: getBool(obj: root, key: 'snapEnabled', default: true);
		doc:showGrid: getBool(obj: root, key: 'showGrid', default: true);
		doc:nextItemId: getInt(obj: root, key: 'nextItemId', default: 1);

		if { root:has(key: 'items') } then {
			local Array of Any is arr: root:get(key: 'items', default: Array()) as Array;
			local Int is maxId: doc:nextItemId;
			arr:each(action: local Function(Any is elem){
				local Map of Any is elemMap: elem as Map;
				local WidgetItem is item: mapToItem(m: elemMap);
				if { item:id >= maxId } then { maxId: item:id + 1; }
				doc:items:add(item: item);
			});
			doc:nextItemId: maxId;
		}
		if { root:has(key: 'variables') } then {
			local Array of Any is varArr: root:get(key: 'variables', default: Array()) as Array;
			varArr:each(action: local Function(Any is elem){
				doc:addVariable(rawKey: elem as String);
			});
		}
		return doc;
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

	## Encodes run-mode IPC state (`active`, `doc`, `texts`) into JSON text.
	Function of String is encodeRunState(Boolean is active, WidgetDoc is doc, Map of String is texts){
		local Map of Any is root: Map();
		root:set(key: 'active', value: JsonBool(value: active));
		root:set(key: 'doc', value: docToMap(doc: doc));
		local Map of Any is textMap: Map();
		texts:each(action: local Function(String is k, String is v){
			textMap:set(key: k, value: v);
		});
		root:set(key: 'texts', value: textMap);
		return format(value: root);
	}

	## Reads `active` flag from run-mode IPC JSON text.
	Function of Boolean is decodeRunActive(String is jsonText){
		if { jsonText:trim():length() == 0 } then { return false; }
		try {
			local Map of Any is root: parseObjectText(text: jsonText);
			return getBool(obj: root, key: 'active', default: false);
		} guard { (SpecError is _err) of Any
			return false;
		}
	}

	## Reads `doc` from run-mode IPC JSON text.
	Function of WidgetDoc is decodeRunDoc(String is jsonText){
		if { jsonText:trim():length() == 0 } then { return WidgetDoc(); }
		try {
			local Map of Any is root: parseObjectText(text: jsonText);
			if { root:has(key: 'doc') } then {
				return mapToDoc(root: root:get(key: 'doc', default: Map()) as Map);
			}
			return WidgetDoc();
		} guard { (SpecError is _err) of Any
			return WidgetDoc();
		}
	}

	## Reads `texts` map from run-mode IPC JSON text.
	Function of Map of String is decodeRunTexts(String is jsonText){
		local Map of String is out: Map();
		if { jsonText:trim():length() == 0 } then { return out; }
		try {
			local Map of Any is root: parseObjectText(text: jsonText);
			if { root:has(key: 'texts') } then {
				local Map of Any is tm: root:get(key: 'texts', default: Map()) as Map;
				tm:keys():each(action: local Function(String is k){
					out:set(key: k, value: getString(obj: tm, key: k));
				});
			}
			return out;
		} guard { (SpecError is _err) of Any
			return out;
		}
	}

	Function of Map of Any is itemToMap(WidgetItem is item){
		local Map of Any is m: Map();
		m:set(key: 'id', value: JsonNumber(rawText: "{{item:id}}", isFloating: false));
		m:set(key: 'kind', value: kindToString(kind: item:kind));
		m:set(key: 'name', value: item:name);

		local Array of Any is locs: Array();
		item:placements:each(action: local Function(ItemPlacement is p){
			local Map of Any is pm: Map();
			pm:set(key: 'x', value: JsonNumber(rawText: "{{p:x}}", isFloating: true));
			pm:set(key: 'y', value: JsonNumber(rawText: "{{p:y}}", isFloating: true));
			if { p:hasEnd } then {
				pm:set(key: 'hasEnd', value: JsonBool(value: true));
				pm:set(key: 'endX', value: JsonNumber(rawText: "{{p:endX}}", isFloating: true));
				pm:set(key: 'endY', value: JsonNumber(rawText: "{{p:endY}}", isFloating: true));
			}
			locs:add(item: pm);
		});
		m:set(key: 'placements', value: locs);

		m:set(key: 'width', value: JsonNumber(rawText: "{{item:width}}", isFloating: true));
		m:set(key: 'height', value: JsonNumber(rawText: "{{item:height}}", isFloating: true));
		m:set(key: 'cornerRadius', value: JsonNumber(rawText: "{{item:cornerRadius}}", isFloating: true));
		m:set(key: 'fillKind', value: fillKindToString(kind: item:fillKind));
		m:set(key: 'fillColorArgb', value: JsonNumber(rawText: "{{item:fillColorArgb}}", isFloating: false));
		m:set(key: 'gradientColorBArgb', value: JsonNumber(rawText: "{{item:gradientColorBArgb}}", isFloating: false));
		m:set(key: 'gradientAngleDeg', value: JsonNumber(rawText: "{{item:gradientAngleDeg}}", isFloating: true));
		m:set(key: 'gradientBlendWidth', value: JsonNumber(rawText: "{{item:gradientBlendWidth}}", isFloating: true));
		m:set(key: 'gradientReflected', value: JsonBool(value: item:gradientReflected));
		m:set(key: 'borderColorArgb', value: JsonNumber(rawText: "{{item:borderColorArgb}}", isFloating: false));
		m:set(key: 'borderWidth', value: JsonNumber(rawText: "{{item:borderWidth}}", isFloating: true));
		m:set(key: 'borderStyle', value: strokeStyleToString(style: item:borderStyle));
		m:set(key: 'shadowOffsetX', value: JsonNumber(rawText: "{{item:shadowOffsetX}}", isFloating: true));
		m:set(key: 'shadowOffsetY', value: JsonNumber(rawText: "{{item:shadowOffsetY}}", isFloating: true));
		m:set(key: 'shadowBlur', value: JsonNumber(rawText: "{{item:shadowBlur}}", isFloating: true));
		m:set(key: 'shadowSpread', value: JsonNumber(rawText: "{{item:shadowSpread}}", isFloating: true));
		m:set(key: 'shadowColorArgb', value: JsonNumber(rawText: "{{item:shadowColorArgb}}", isFloating: false));

		m:set(key: 'endX', value: JsonNumber(rawText: "{{item:endX}}", isFloating: true));
		m:set(key: 'endY', value: JsonNumber(rawText: "{{item:endY}}", isFloating: true));
		m:set(key: 'lineColorArgb', value: JsonNumber(rawText: "{{item:lineColorArgb}}", isFloating: false));
		m:set(key: 'lineThickness', value: JsonNumber(rawText: "{{item:lineThickness}}", isFloating: true));
		m:set(key: 'lineStyle', value: strokeStyleToString(style: item:lineStyle));

		m:set(key: 'text', value: item:text);
		m:set(key: 'fontSize', value: JsonNumber(rawText: "{{item:fontSize}}", isFloating: true));
		m:set(key: 'textColorArgb', value: JsonNumber(rawText: "{{item:textColorArgb}}", isFloating: false));
		m:set(key: 'bold', value: JsonBool(value: item:bold));
		m:set(key: 'textHAlign', value: hAlignToString(a: item:textHAlign));
		m:set(key: 'textVAlign', value: vAlignToString(a: item:textVAlign));
		m:set(key: 'textWrap', value: JsonBool(value: item:textWrap));
		m:set(key: 'textOutlinePt', value: JsonNumber(rawText: "{{item:textOutlinePt}}", isFloating: true));
		m:set(key: 'textOutlineColorArgb', value: JsonNumber(rawText: "{{item:textOutlineColorArgb}}", isFloating: false));
		m:set(key: 'textShadowOffsetX', value: JsonNumber(rawText: "{{item:textShadowOffsetX}}", isFloating: true));
		m:set(key: 'textShadowOffsetY', value: JsonNumber(rawText: "{{item:textShadowOffsetY}}", isFloating: true));
		m:set(key: 'textShadowBlur', value: JsonNumber(rawText: "{{item:textShadowBlur}}", isFloating: true));
		m:set(key: 'textShadowColorArgb', value: JsonNumber(rawText: "{{item:textShadowColorArgb}}", isFloating: false));
		m:set(key: 'controllable', value: JsonBool(value: item:controllable));
		m:set(key: 'controlKey', value: item:controlKey);
		m:set(key: 'prefixText', value: item:prefixText);
		m:set(key: 'prefixBold', value: JsonBool(value: item:prefixBold));
		m:set(key: 'prefixVarKey', value: item:prefixVarKey);
		m:set(key: 'suffixText', value: item:suffixText);
		m:set(key: 'suffixBold', value: JsonBool(value: item:suffixBold));
		m:set(key: 'suffixVarKey', value: item:suffixVarKey);
		return m;
	}

	Function of WidgetItem is mapToItem(Map of Any is m){
		local WidgetItem is item: ();
		item:id: getInt(obj: m, key: 'id', default: 1);
		item:kind: stringToKind(s: getString(obj: m, key: 'kind', default: 'surface'));
		item:name: getString(obj: m, key: 'name', default: 'Item');

		if { m:has(key: 'placements') } then {
			local Array of Any is arr: m:get(key: 'placements', default: Array()) as Array;
			arr:each(action: local Function(Any is elem){
				local Map of Any is pm: elem as Map;
				item:placements:add(item: ItemPlacement(
					x: getFloat(obj: pm, key: 'x', default: 0.0),
					y: getFloat(obj: pm, key: 'y', default: 0.0),
					hasEnd: getBool(obj: pm, key: 'hasEnd', default: false),
					endX: getFloat(obj: pm, key: 'endX', default: 160.0),
					endY: getFloat(obj: pm, key: 'endY', default: 150.0)
				));
			});
		}
		if { item:placements:length() == 0 } then {
			item:placements:add(item: ItemPlacement(x: 20.0, y: 20.0));
		}

		item:width: getFloat(obj: m, key: 'width', default: 140.0);
		item:height: getFloat(obj: m, key: 'height', default: 80.0);
		item:cornerRadius: getFloat(obj: m, key: 'cornerRadius', default: 8.0);
		item:fillKind: stringToFillKind(s: getString(obj: m, key: 'fillKind', default: 'solid'));
		item:fillColorArgb: getInt(obj: m, key: 'fillColorArgb', default: -13615272);
		item:gradientColorBArgb: getInt(obj: m, key: 'gradientColorBArgb', default: -10840341);
		item:gradientAngleDeg: getFloat(obj: m, key: 'gradientAngleDeg', default: 0.0);
		item:gradientBlendWidth: getFloat(obj: m, key: 'gradientBlendWidth', default: 0.5);
		item:gradientReflected: getBool(obj: m, key: 'gradientReflected', default: false);
		item:borderColorArgb: getInt(obj: m, key: 'borderColorArgb', default: -9799528);
		item:borderWidth: getFloat(obj: m, key: 'borderWidth', default: 1.0);
		item:borderStyle: stringToStrokeStyle(s: getString(obj: m, key: 'borderStyle', default: 'single'));
		item:shadowOffsetX: getFloat(obj: m, key: 'shadowOffsetX', default: 0.0);
		item:shadowOffsetY: getFloat(obj: m, key: 'shadowOffsetY', default: 0.0);
		item:shadowBlur: getFloat(obj: m, key: 'shadowBlur', default: 0.0);
		item:shadowSpread: getFloat(obj: m, key: 'shadowSpread', default: 0.0);
		item:shadowColorArgb: getInt(obj: m, key: 'shadowColorArgb', default: 1426063360);

		local ItemPlacement is p0: item:placements:get(index: 0);
		if { m:has(key: 'endX') } then {
			item:endX: getFloat(obj: m, key: 'endX', default: 160.0);
		} else {
			item:endX: p0:x + getFloat(obj: m, key: 'dx', default: 120.0);
		}
		if { m:has(key: 'endY') } then {
			item:endY: getFloat(obj: m, key: 'endY', default: 150.0);
		} else {
			item:endY: p0:y + getFloat(obj: m, key: 'dy', default: 0.0);
		}
		item:lineColorArgb: getInt(obj: m, key: 'lineColorArgb', default: -1);
		item:lineThickness: getFloat(obj: m, key: 'lineThickness', default: 2.0);
		item:lineStyle: stringToStrokeStyle(s: getString(obj: m, key: 'lineStyle', default: 'single'));

		item:text: getString(obj: m, key: 'text', default: 'Hello Widget');
		item:fontSize: getFloat(obj: m, key: 'fontSize', default: 16.0);
		item:textColorArgb: getInt(obj: m, key: 'textColorArgb', default: -1);
		item:bold: getBool(obj: m, key: 'bold', default: false);
		item:textHAlign: stringToHAlign(s: getString(obj: m, key: 'textHAlign', default: 'left'));
		item:textVAlign: stringToVAlign(s: getString(obj: m, key: 'textVAlign', default: 'start'));
		item:textWrap: getBool(obj: m, key: 'textWrap', default: true);
		item:textOutlinePt: getFloat(obj: m, key: 'textOutlinePt', default: 0.0);
		item:textOutlineColorArgb: getInt(obj: m, key: 'textOutlineColorArgb', default: -16777216);
		item:textShadowOffsetX: getFloat(obj: m, key: 'textShadowOffsetX', default: 0.0);
		item:textShadowOffsetY: getFloat(obj: m, key: 'textShadowOffsetY', default: 0.0);
		item:textShadowBlur: getFloat(obj: m, key: 'textShadowBlur', default: 0.0);
		item:textShadowColorArgb: getInt(obj: m, key: 'textShadowColorArgb', default: 1426063360);
		item:controllable: getBool(obj: m, key: 'controllable', default: false);
		item:controlKey: getString(obj: m, key: 'controlKey', default: 'label_1');
		item:prefixText: getString(obj: m, key: 'prefixText');
		item:prefixBold: getBool(obj: m, key: 'prefixBold', default: false);
		item:prefixVarKey: getString(obj: m, key: 'prefixVarKey');
		item:suffixText: getString(obj: m, key: 'suffixText');
		item:suffixBold: getBool(obj: m, key: 'suffixBold', default: false);
		item:suffixVarKey: getString(obj: m, key: 'suffixVarKey');
		return item;
	}

	Function of String is kindToString(WidgetItemKind is kind){
		match kind when [
			WidgetItemKind:SURFACE: { return 'surface'; },
			WidgetItemKind:LINE: { return 'line'; },
			WidgetItemKind:TEXT: { return 'text'; }
		]
	}

	Function of WidgetItemKind is stringToKind(String is s){
		match s when [
			'line': { return WidgetItemKind:LINE; },
			'text': { return WidgetItemKind:TEXT; },
			else: { return WidgetItemKind:SURFACE; }
		]
	}

	Function of String is fillKindToString(SurfaceFillKind is kind){
		match kind when [
			SurfaceFillKind:LINEAR: { return 'linear'; },
			SurfaceFillKind:RADIAL: { return 'radial'; },
			else: { return 'solid'; }
		]
	}

	Function of SurfaceFillKind is stringToFillKind(String is s){
		match s when [
			'linear': { return SurfaceFillKind:LINEAR; },
			'radial': { return SurfaceFillKind:RADIAL; },
			else: { return SurfaceFillKind:SOLID; }
		]
	}

	Function of String is strokeStyleToString(StrokeStyle is style){
		return style:value();
	}

	Function of StrokeStyle is stringToStrokeStyle(String is s){
		match s when [
			'none': { return StrokeStyle:NONE; },
			'dotted': { return StrokeStyle:DOTTED; },
			'double': { return StrokeStyle:DOUBLE; },
			'bevel': { return StrokeStyle:BEVEL; },
			'groove': { return StrokeStyle:GROOVE; },
			'inset': { return StrokeStyle:INSET; },
			'outset': { return StrokeStyle:OUTSET; },
			else: { return StrokeStyle:SINGLE; }
		]
	}

	Function of String is hAlignToString(WidgetTextAlign is a){
		match a when [
			WidgetTextAlign:CENTER: { return 'center'; },
			WidgetTextAlign:RIGHT: { return 'right'; },
			else: { return 'left'; }
		]
	}

	Function of WidgetTextAlign is stringToHAlign(String is s){
		match s when [
			'center': { return WidgetTextAlign:CENTER; },
			'right': { return WidgetTextAlign:RIGHT; },
			else: { return WidgetTextAlign:LEFT; }
		]
	}

	Function of String is vAlignToString(WidgetAlign is a){
		match a when [
			WidgetAlign:CENTER: { return 'center'; },
			WidgetAlign:END: { return 'end'; },
			else: { return 'start'; }
		]
	}

	Function of WidgetAlign is stringToVAlign(String is s){
		match s when [
			'center': { return WidgetAlign:CENTER; },
			'end': { return WidgetAlign:END; },
			else: { return WidgetAlign:START; }
		]
	}
}
