#! Package base:data
#! Deterministic reflection-driven JSON auto-mapper.
#! Maps parsed JSON objects onto typed Spec model instances using [Introspection]
#! field metadata: fields without defaults (or listed in `required`) must be present,
#! JSON `null` is rejected on typed fields, field-name overrides are authoritative
#! (no magic aliasing), and strict violations (such as unknown keys) report via callback.

Class is JsonMapper{
	replace [String] is namespace: ['base', 'data'];

	merge [[String]] is using: [
		['base', 'core', [Result, SpecError]],
		['base', 'data', [Json, JsonBool, JsonError, JsonMapOptions, JsonModel, JsonNumber]],
		['base', 'struct', [Array, List, Map]],
		['base', 'sys', as Introspection()],
		['base', 'sys', as Mem()]
	];

	local Json is json: ();

	## Parses [text] as a JSON object and deterministically maps it onto [target].
	Function of Result[Boolean, JsonError] is deserializeInto(
		String is text,
		Any is target,
		JsonMapOptions is options: ()
	){
		local Result[Map of Any, JsonError] is parsed: json:parseMapResult(text: text);
		local Map of Any is rootObj: Map();
		local SpecError of JsonError is parseErr: (kind: JsonError:SYNTAX_ERROR, description: '');
		local Boolean is hasErr: false;
		match parsed when [
			Result:Ok: local Function of Void(Map of Any is m){
				rootObj: m;
			},
			Result:Err: local Function of Void(SpecError of JsonError is e){
				parseErr: e;
				hasErr: true;
			}
		]
		if { hasErr } then {
			return Result:Err(error: parseErr);
		}
		return :mapObject(obj: rootObj, target: target, options: options, path: '$', isRoot: true);
	}

	## Deterministically maps an already-parsed JSON [obj] onto [target].
	Function of Result[Boolean, JsonError] is deserializeMapInto(
		Map of Any is obj,
		Any is target,
		JsonMapOptions is options: ()
	){
		return :mapObject(obj: obj, target: target, options: options, path: '$', isRoot: true);
	}

	## Converts a typed Spec model [source] into a JSON-ready [Map of Any], applying
	## `jsonFieldNames()` / `options:fieldNames` overrides and skipping `local` and ignored fields.
	Function of Map of Any is toMap(Any is source, JsonMapOptions is options: ()){
		return :objectToMap(source: source, options: options, isRoot: true);
	}

	## Serializes a typed Spec model [source] into a compact JSON string.
	Function of String is serialize(Any is source, JsonMapOptions is options: ()){
		return json:stringify(value: :toMap(source: source, options: options));
	}

	## Serializes a typed Spec model [source] into a pretty-printed JSON string.
	Function of String is serializePretty(Any is source, Int is indent: 2, JsonMapOptions is options: ()){
		return json:format(value: :toMap(source: source, options: options), indent: indent);
	}

	local Function of Map of Any is objectToMap(Any is source, JsonMapOptions is options, Boolean is isRoot){
		local Map of Any is out: Map();
		if { Mem:objToAddr(obj: source) < 4096 } then { return out; }

		local Map of String is fieldOverrides: Map();
		local [String] is ignList: [];
		local String is srcCls: Introspection:typeIdentity(obj: source);
		if { srcCls != '' && Introspection:extendsClass(className: srcCls, baseName: 'JsonModel') } then {
			local JsonModel is jm: source as JsonModel;
			local Map of String is mNames: jm:jsonFieldNames();
			mNames:keys():each(action: local Function(String is fk){
				fieldOverrides:set(key: fk, value: mNames:get(key: fk, default: ''));
			});
			local [String] is mIgn: jm:jsonIgnored();
			times mIgn:length() { (Int is ii)
				ignList:push(item: mIgn:get(index: ii));
			}
		}
		if { isRoot } then {
			options:fieldNames:keys():each(action: local Function(String is fk){
				fieldOverrides:set(key: fk, value: options:fieldNames:get(key: fk, default: ''));
			});
			times options:ignored:length() { (Int is ii)
				ignList:push(item: options:ignored:get(index: ii));
			}
		}

		local Array of String is allFields: Introspection:fieldNames(obj: source);
		times allFields:length() { (Int is fi)
			local String is fname: allFields:get(index: fi, default: '');
			if { fname != '' && !Introspection:isLocalField(obj: source, name: fname) && !:listContains(list: ignList, needle: fname) } then {
				local String is jkey: if({ fieldOverrides:has(key: fname) }, { fieldOverrides:get(key: fname, default: fname) }, { fname });
				local Any is jval: :readFieldAsJsonValue(source: source, fname: fname, options: options);
				out:set(key: jkey, value: jval);
			}
		}
		return out;
	}

	local Function of Any is readFieldAsJsonValue(Any is source, String is fname, JsonMapOptions is options){
		local String is fullType: Introspection:fieldTypeFull(obj: source, name: fname);
		local String is baseType: Introspection:fieldType(obj: source, name: fname);
		if { baseType == 'String' || baseType == 'Str' } then {
			local Any is sv: Introspection:getField(obj: source, name: fname);
			if { Mem:objToAddr(obj: sv) < 4096 } then { return ''; }
			return (sv as String):copy();
		}
		if { baseType == 'Boolean' } then {
			return json:bool(b: Introspection:getBoolField(obj: source, name: fname));
		}
		if { baseType == 'Int' } then {
			return json:number(n: Introspection:getIntField(obj: source, name: fname));
		}
		if { baseType == 'Float' } then {
			return json:numberFloat(f: Introspection:getFloatField(obj: source, name: fname));
		}
		local Any is raw: Introspection:getField(obj: source, name: fname);
		if { baseType == 'Any' } then { return raw; }
		if { baseType == 'Array' } then {
			return :arrayToJsonArray(raw: raw, fullType: fullType, options: options);
		}
		if { baseType == 'List' } then {
			return :listToJsonArray(raw: raw, fullType: fullType, options: options);
		}
		if { baseType == 'Map' } then {
			return :mapToJsonMap(raw: raw, fullType: fullType, options: options);
		}
		return :objectToMap(source: raw, options: options, isRoot: false);
	}

	local Function of Array is arrayToJsonArray(Any is raw, String is fullType, JsonMapOptions is options){
		local Array of Any is out: Array();
		if { Mem:objToAddr(obj: raw) < 4096 } then { return out; }
		local String is elemType: :extractSingleTypeParam(fullType: fullType, baseName: 'Array');
		if { elemType == '' || elemType == 'Any' } then {
			return raw as Array;
		}
		if { elemType == 'String' || elemType == 'Str' } then {
			local Array of String is arr: raw as Array;
			times arr:length() { (Int is i)
				out:add(item: arr:get(index: i, default: ''));
			}
			return out;
		}
		if { elemType == 'Int' } then {
			local Array of Int is arr: raw as Array;
			times arr:length() { (Int is i)
				out:add(item: json:number(n: arr:get(index: i, default: 0)));
			}
			return out;
		}
		if { elemType == 'Float' } then {
			local Array of Float is arr: raw as Array;
			times arr:length() { (Int is i)
				out:add(item: json:numberFloat(f: arr:get(index: i, default: 0.0)));
			}
			return out;
		}
		if { elemType == 'Boolean' } then {
			local Array of Boolean is arr: raw as Array;
			times arr:length() { (Int is i)
				out:add(item: json:bool(b: arr:get(index: i, default: false)));
			}
			return out;
		}
		local Array of Any is arr: raw as Array;
		times arr:length() { (Int is i)
			out:add(item: :objectToMap(source: arr:get(index: i), options: options, isRoot: false));
		}
		return out;
	}

	local Function of Array is listToJsonArray(Any is raw, String is fullType, JsonMapOptions is options){
		local Array of Any is out: Array();
		if { Mem:objToAddr(obj: raw) < 4096 } then { return out; }
		local String is elemType: :extractSingleTypeParam(fullType: fullType, baseName: 'List');
		if { elemType == 'String' || elemType == 'Str' } then {
			local [String] is list: raw as List;
			times list:length() { (Int is i)
				out:add(item: list:get(index: i));
			}
			return out;
		}
		if { elemType == 'Int' } then {
			local [Int] is list: raw as List;
			times list:length() { (Int is i)
				out:add(item: json:number(n: list:get(index: i)));
			}
			return out;
		}
		if { elemType == 'Float' } then {
			local [Float] is list: raw as List;
			times list:length() { (Int is i)
				out:add(item: json:numberFloat(f: list:get(index: i)));
			}
			return out;
		}
		if { elemType == 'Boolean' } then {
			local [Boolean] is list: raw as List;
			times list:length() { (Int is i)
				out:add(item: json:bool(b: list:get(index: i)));
			}
			return out;
		}
		local [Any] is list: raw as List;
		times list:length() { (Int is i)
			if { elemType == '' || elemType == 'Any' } then {
				out:add(item: list:get(index: i));
			} else {
				out:add(item: :objectToMap(source: list:get(index: i), options: options, isRoot: false));
			}
		}
		return out;
	}

	local Function of Map of Any is mapToJsonMap(Any is raw, String is fullType, JsonMapOptions is options){
		local Map of Any is out: Map();
		if { Mem:objToAddr(obj: raw) < 4096 } then { return out; }
		local String is valType: :extractMapValueType(fullType: fullType);
		if { valType == '' || valType == 'Any' } then {
			return raw as Map;
		}
		if { valType == 'String' || valType == 'Str' } then {
			local Map of String is src: raw as Map;
			src:keys():each(action: local Function(String is k){
				out:set(key: k, value: src:get(key: k, default: ''));
			});
			return out;
		}
		if { valType == 'Int' } then {
			local Map of Int is src: raw as Map;
			src:keys():each(action: local Function(String is k){
				out:set(key: k, value: json:number(n: src:get(key: k, default: 0)));
			});
			return out;
		}
		if { valType == 'Float' } then {
			local Map of Float is src: raw as Map;
			src:keys():each(action: local Function(String is k){
				out:set(key: k, value: json:numberFloat(f: src:get(key: k, default: 0.0)));
			});
			return out;
		}
		if { valType == 'Boolean' } then {
			local Map of Boolean is src: raw as Map;
			src:keys():each(action: local Function(String is k){
				out:set(key: k, value: json:bool(b: src:get(key: k, default: false)));
			});
			return out;
		}
		local Map of Any is src: raw as Map;
		src:keys():each(action: local Function(String is k){
			out:set(key: k, value: :objectToMap(source: src:get(key: k, default: ''), options: options, isRoot: false));
		});
		return out;
	}

	local Function of Boolean is listContains([String] is list, String is needle){
		local Int is i: 0;
		while { i < list:length() } {
			if { list:get(index: i) == needle } then { return true; }
			i: i + 1;
		}
		return false;
	}

	local Function of String is extractSingleTypeParam(String is fullType, String is baseName){
		local String is ofPrefix: "{{baseName}} of ";
		if { fullType:startsWith(prefix: ofPrefix) } then {
			return fullType:substring(start: ofPrefix:length(), end: fullType:length()):trim();
		}
		local String is monoPrefix: "{{baseName}}__";
		if { fullType:startsWith(prefix: monoPrefix) } then {
			return fullType:substring(start: monoPrefix:length(), end: fullType:length()):trim();
		}
		return '';
	}

	local Function of String is extractMapValueType(String is fullType){
		if { fullType:startsWith(prefix: 'Map of ') } then {
			return fullType:substring(start: 7, end: fullType:length()):trim();
		}
		if { fullType:startsWith(prefix: 'Map[') && fullType:endsWith(suffix: ']') } then {
			local Int is comma: fullType:indexOf(search: ',', default: -1);
			if { comma >= 0 && comma + 1 < fullType:length() - 1 } then {
				return fullType:substring(start: comma + 1, end: fullType:length() - 1):trim();
			}
		}
		if { fullType:startsWith(prefix: 'Map__') } then {
			local String is rest: fullType:substring(start: 5, end: fullType:length());
			local Int is sep: rest:indexOf(search: '__', default: -1);
			if { sep >= 0 && sep + 2 < rest:length() } then {
				return rest:substring(start: sep + 2, end: rest:length()):trim();
			}
			return rest:trim();
		}
		return '';
	}

	local Function of Boolean is isJsonBool(Any is v){
		local String is t: Introspection:typeIdentity(obj: v);
		return t == 'base:data:JsonBool' || t == 'JsonBool';
	}

	local Function of Boolean is isJsonNumber(Any is v){
		local String is t: Introspection:typeIdentity(obj: v);
		return t == 'base:data:JsonNumber' || t == 'JsonNumber';
	}

	local Function of Result[Boolean, JsonError] is errType(String is path, String is expected, Any is actual){
		local String is actTy: Introspection:typeIdentity(obj: actual);
		if { actTy == '' } then { actTy: 'unknown'; }
		return Result:Err(error: SpecError(
			kind: JsonError:TYPE_MISMATCH,
			description: "{{path}}: expected {{expected}}, got {{actTy}}"
		));
	}

	local Function of Result[Boolean, JsonError] is mapObject(
		Map of Any is obj,
		Any is target,
		JsonMapOptions is options,
		String is path,
		Boolean is isRoot
	){
		local Map of String is fieldOverrides: Map();
		local [String] is reqList: [];
		local [String] is ignList: [];
		local Boolean is strictMode: options:strict;

		local String is targetCls: Introspection:typeIdentity(obj: target);
		if { targetCls != '' && Introspection:extendsClass(className: targetCls, baseName: 'JsonModel') } then {
			local JsonModel is jm: target as JsonModel;
			local Map of String is mNames: jm:jsonFieldNames();
			mNames:keys():each(action: local Function(String is fk){
				fieldOverrides:set(key: fk, value: mNames:get(key: fk, default: ''));
			});
			local [String] is mReq: jm:jsonRequired();
			times mReq:length() { (Int is ri)
				reqList:push(item: mReq:get(index: ri));
			}
			local [String] is mIgn: jm:jsonIgnored();
			times mIgn:length() { (Int is ii)
				ignList:push(item: mIgn:get(index: ii));
			}
			if { !jm:jsonStrict() } then { strictMode: false; }
		}

		if { isRoot } then {
			options:fieldNames:keys():each(action: local Function(String is fk){
				fieldOverrides:set(key: fk, value: options:fieldNames:get(key: fk, default: ''));
			});
			times options:required:length() { (Int is ri)
				reqList:push(item: options:required:get(index: ri));
			}
			times options:ignored:length() { (Int is ii)
				ignList:push(item: options:ignored:get(index: ii));
			}
		}

		local Array of String is allFields: Introspection:fieldNames(obj: target);
		local Array of String is mappedFields: Array();
		local Map of String is keyToField: Map();
		local Map of String is fieldToKey: Map();
		times allFields:length() { (Int is fi)
			local String is fname: allFields:get(index: fi, default: '');
			if { fname != '' && !Introspection:isLocalField(obj: target, name: fname) && !:listContains(list: ignList, needle: fname) } then {
				local String is jkey: if({ fieldOverrides:has(key: fname) }, { fieldOverrides:get(key: fname, default: fname) }, { fname });
				mappedFields:add(item: fname);
				keyToField:set(key: jkey, value: fname);
				fieldToKey:set(key: fname, value: jkey);
			}
		}

		# Strict unknown-key check (non-blocking callback unless failOnStrictViolation is true).
		if { strictMode } then {
			local Array of String is objKeys: obj:keys();
			local Int is ki: 0;
			while { ki < objKeys:length() } {
				local String is k: objKeys:get(index: ki, default: '');
				if { !keyToField:has(key: k) } then {
					local String is kPath: "{{path}}.{{k}}";
					local String is msg: "{{kPath}}: unknown key '{{k}}'";
					local Function is cb: options:onStrictViolation;
					cb(kPath, k, msg);
					if { options:failOnStrictViolation } then {
						return Result:Err(error: SpecError(kind: JsonError:UNKNOWN_KEY, description: msg));
					}
				}
				ki: ki + 1;
			}
		}

		# Map every declared public field and enforce required keys.
		local Int is mi: 0;
		while { mi < mappedFields:length() } {
			local String is fname: mappedFields:get(index: mi, default: '');
			local String is jkey: fieldToKey:get(key: fname, default: fname);
			local String is fPath: "{{path}}.{{jkey}}";
			if { obj:has(key: jkey) } then {
				local Any is rawVal: obj:get(key: jkey, default: '');
				local Result[Boolean, JsonError] is r: :assignField(
					target: target,
					fname: fname,
					rawVal: rawVal,
					options: options,
					path: fPath
				);
				if { r:isErr() } then { return r; }
			} else {
				local Boolean is mustHave: !Introspection:fieldHasDefault(obj: target, name: fname)
					|| :listContains(list: reqList, needle: fname);
				if { mustHave } then {
					return Result:Err(error: SpecError(
						kind: JsonError:MISSING_KEY,
						description: "{{fPath}}: missing required key '{{jkey}}'"
					));
				}
			}
			mi: mi + 1;
		}
		return Result:Ok(value: true);
	}

	local Function of Result[Boolean, JsonError] is assignField(
		Any is target,
		String is fname,
		Any is rawVal,
		JsonMapOptions is options,
		String is path
	){
		local String is fullType: Introspection:fieldTypeFull(obj: target, name: fname);
		local String is baseType: Introspection:fieldType(obj: target, name: fname);

		if { baseType == 'Any' } then {
			Introspection:setField(obj: target, name: fname, value: rawVal);
			return Result:Ok(value: true);
		}
		if { json:isNull(value: rawVal) } then {
			return Result:Err(error: SpecError(
				kind: JsonError:TYPE_MISMATCH,
				description: "{{path}}: null is not allowed for field '{{fname}}' of type '{{fullType}}'"
			));
		}
		if { baseType == 'String' || baseType == 'Str' } then {
			if { Introspection:typeIdentity(obj: rawVal) != 'String' } then {
				return :errType(path: path, expected: 'String', actual: rawVal);
			}
			Introspection:setField(obj: target, name: fname, value: (rawVal as String):copy());
			return Result:Ok(value: true);
		}
		if { baseType == 'Boolean' } then {
			if { !:isJsonBool(v: rawVal) } then {
				return :errType(path: path, expected: 'Boolean', actual: rawVal);
			}
			Introspection:setBoolField(obj: target, name: fname, value: (rawVal as JsonBool):value());
			return Result:Ok(value: true);
		}
		if { baseType == 'Int' } then {
			if { !:isJsonNumber(v: rawVal) } then {
				return :errType(path: path, expected: 'Int', actual: rawVal);
			}
			local JsonNumber is jn: rawVal as JsonNumber;
			if { jn:isFloating() } then {
				return Result:Err(error: SpecError(
					kind: JsonError:TYPE_MISMATCH,
					description: "{{path}}: expected Int, got floating-point number '{{jn:toString()}}'"
				));
			}
			Introspection:setIntField(obj: target, name: fname, value: jn:toInt(default: 0));
			return Result:Ok(value: true);
		}
		if { baseType == 'Float' } then {
			if { !:isJsonNumber(v: rawVal) } then {
				return :errType(path: path, expected: 'Float', actual: rawVal);
			}
			local JsonNumber is jn: rawVal as JsonNumber;
			Introspection:setFloatField(obj: target, name: fname, value: jn:toFloat(default: 0.0));
			return Result:Ok(value: true);
		}
		if { baseType == 'Array' } then {
			return :assignArrayField(target: target, fname: fname, fullType: fullType, rawVal: rawVal, options: options, path: path);
		}
		if { baseType == 'List' } then {
			return :assignListField(target: target, fname: fname, fullType: fullType, rawVal: rawVal, options: options, path: path);
		}
		if { baseType == 'Map' } then {
			return :assignMapField(target: target, fname: fname, fullType: fullType, rawVal: rawVal, options: options, path: path);
		}
		# Nested model object
		if { Introspection:typeIdentity(obj: rawVal) != 'Map' } then {
			return :errType(path: path, expected: "object ({{baseType}})", actual: rawVal);
		}
		local Any is nested: Introspection:getField(obj: target, name: fname);
		if { Mem:objToAddr(obj: nested) < 4096 } then {
			nested: Introspection:instantiate(className: baseType);
			if { Mem:objToAddr(obj: nested) < 4096 } then {
				return Result:Err(error: SpecError(
					kind: JsonError:TYPE_MISMATCH,
					description: "{{path}}: cannot instantiate model class '{{baseType}}'"
				));
			}
			Introspection:setField(obj: target, name: fname, value: nested);
		}
		return :mapObject(obj: rawVal as Map, target: nested, options: options, path: path, isRoot: false);
	}

	local Function of Result[Boolean, JsonError] is assignArrayField(
		Any is target,
		String is fname,
		String is fullType,
		Any is rawVal,
		JsonMapOptions is options,
		String is path
	){
		if { Introspection:typeIdentity(obj: rawVal) != 'Array' } then {
			return :errType(path: path, expected: fullType, actual: rawVal);
		}
		local Array is src: rawVal as Array;
		local String is elemType: :extractSingleTypeParam(fullType: fullType, baseName: 'Array');
		if { elemType == '' || elemType == 'Any' } then {
			Introspection:setField(obj: target, name: fname, value: src);
			return Result:Ok(value: true);
		}
		if { elemType == 'String' || elemType == 'Str' } then {
			local Array of String is out: Array();
			local Int is i: 0;
			while { i < src:length() } {
				local Any is el: src:get(index: i);
				if { Introspection:typeIdentity(obj: el) != 'String' } then {
					return :errType(path: "{{path}}[{{i}}]", expected: 'String', actual: el);
				}
				out:add(item: (el as String):copy());
				i: i + 1;
			}
			Introspection:setField(obj: target, name: fname, value: out);
			return Result:Ok(value: true);
		}
		if { elemType == 'Int' } then {
			local Array of Int is out: Array();
			local Int is i: 0;
			while { i < src:length() } {
				local Any is el: src:get(index: i);
				if { !:isJsonNumber(v: el) || (el as JsonNumber):isFloating() } then {
					return :errType(path: "{{path}}[{{i}}]", expected: 'Int', actual: el);
				}
				out:add(item: (el as JsonNumber):toInt(default: 0));
				i: i + 1;
			}
			Introspection:setField(obj: target, name: fname, value: out);
			return Result:Ok(value: true);
		}
		if { elemType == 'Float' } then {
			local Array of Float is out: Array();
			local Int is i: 0;
			while { i < src:length() } {
				local Any is el: src:get(index: i);
				if { !:isJsonNumber(v: el) } then {
					return :errType(path: "{{path}}[{{i}}]", expected: 'Float', actual: el);
				}
				out:add(item: (el as JsonNumber):toFloat(default: 0.0));
				i: i + 1;
			}
			Introspection:setField(obj: target, name: fname, value: out);
			return Result:Ok(value: true);
		}
		if { elemType == 'Boolean' } then {
			local Array of Boolean is out: Array();
			local Int is i: 0;
			while { i < src:length() } {
				local Any is el: src:get(index: i);
				if { !:isJsonBool(v: el) } then {
					return :errType(path: "{{path}}[{{i}}]", expected: 'Boolean', actual: el);
				}
				out:add(item: (el as JsonBool):value());
				i: i + 1;
			}
			Introspection:setField(obj: target, name: fname, value: out);
			return Result:Ok(value: true);
		}
		# Array of nested model class
		local Array of Any is out: Array();
		local Int is i: 0;
		while { i < src:length() } {
			local Any is el: src:get(index: i);
			local String is elPath: "{{path}}[{{i}}]";
			if { Introspection:typeIdentity(obj: el) != 'Map' } then {
				return :errType(path: elPath, expected: "object ({{elemType}})", actual: el);
			}
			local Any is inst: Introspection:instantiate(className: elemType);
			if { Mem:objToAddr(obj: inst) < 4096 } then {
				return Result:Err(error: SpecError(
					kind: JsonError:TYPE_MISMATCH,
					description: "{{elPath}}: cannot instantiate model class '{{elemType}}'"
				));
			}
			local Result[Boolean, JsonError] is r: :mapObject(obj: el as Map, target: inst, options: options, path: elPath, isRoot: false);
			if { r:isErr() } then { return r; }
			out:add(item: inst);
			i: i + 1;
		}
		Introspection:setField(obj: target, name: fname, value: out);
		return Result:Ok(value: true);
	}

	local Function of Result[Boolean, JsonError] is assignListField(
		Any is target,
		String is fname,
		String is fullType,
		Any is rawVal,
		JsonMapOptions is options,
		String is path
	){
		if { Introspection:typeIdentity(obj: rawVal) != 'Array' } then {
			return :errType(path: path, expected: fullType, actual: rawVal);
		}
		local Array is src: rawVal as Array;
		local String is elemType: :extractSingleTypeParam(fullType: fullType, baseName: 'List');
		if { elemType == 'String' || elemType == 'Str' } then {
			local [String] is out: [];
			local Int is i: 0;
			while { i < src:length() } {
				local Any is el: src:get(index: i);
				if { Introspection:typeIdentity(obj: el) != 'String' } then {
					return :errType(path: "{{path}}[{{i}}]", expected: 'String', actual: el);
				}
				out:push(item: (el as String):copy());
				i: i + 1;
			}
			Introspection:setField(obj: target, name: fname, value: out);
			return Result:Ok(value: true);
		}
		if { elemType == 'Int' } then {
			local [Int] is out: [];
			local Int is i: 0;
			while { i < src:length() } {
				local Any is el: src:get(index: i);
				if { !:isJsonNumber(v: el) || (el as JsonNumber):isFloating() } then {
					return :errType(path: "{{path}}[{{i}}]", expected: 'Int', actual: el);
				}
				out:push(item: (el as JsonNumber):toInt(default: 0));
				i: i + 1;
			}
			Introspection:setField(obj: target, name: fname, value: out);
			return Result:Ok(value: true);
		}
		if { elemType == 'Float' } then {
			local [Float] is out: [];
			local Int is i: 0;
			while { i < src:length() } {
				local Any is el: src:get(index: i);
				if { !:isJsonNumber(v: el) } then {
					return :errType(path: "{{path}}[{{i}}]", expected: 'Float', actual: el);
				}
				out:push(item: (el as JsonNumber):toFloat(default: 0.0));
				i: i + 1;
			}
			Introspection:setField(obj: target, name: fname, value: out);
			return Result:Ok(value: true);
		}
		if { elemType == 'Boolean' } then {
			local [Boolean] is out: [];
			local Int is i: 0;
			while { i < src:length() } {
				local Any is el: src:get(index: i);
				if { !:isJsonBool(v: el) } then {
					return :errType(path: "{{path}}[{{i}}]", expected: 'Boolean', actual: el);
				}
				out:push(item: (el as JsonBool):value());
				i: i + 1;
			}
			Introspection:setField(obj: target, name: fname, value: out);
			return Result:Ok(value: true);
		}
		local [Any] is out: [];
		local Int is i: 0;
		while { i < src:length() } {
			local Any is el: src:get(index: i);
			if { elemType == '' || elemType == 'Any' } then {
				out:push(item: el);
			} else {
				local String is elPath: "{{path}}[{{i}}]";
				if { Introspection:typeIdentity(obj: el) != 'Map' } then {
					return :errType(path: elPath, expected: "object ({{elemType}})", actual: el);
				}
				local Any is inst: Introspection:instantiate(className: elemType);
				if { Mem:objToAddr(obj: inst) < 4096 } then {
					return Result:Err(error: SpecError(
						kind: JsonError:TYPE_MISMATCH,
						description: "{{elPath}}: cannot instantiate model class '{{elemType}}'"
					));
				}
				local Result[Boolean, JsonError] is r: :mapObject(obj: el as Map, target: inst, options: options, path: elPath, isRoot: false);
				if { r:isErr() } then { return r; }
				out:push(item: inst);
			}
			i: i + 1;
		}
		Introspection:setField(obj: target, name: fname, value: out);
		return Result:Ok(value: true);
	}

	local Function of Result[Boolean, JsonError] is assignMapField(
		Any is target,
		String is fname,
		String is fullType,
		Any is rawVal,
		JsonMapOptions is options,
		String is path
	){
		if { Introspection:typeIdentity(obj: rawVal) != 'Map' } then {
			return :errType(path: path, expected: fullType, actual: rawVal);
		}
		local Map of Any is src: rawVal as Map;
		local String is valType: :extractMapValueType(fullType: fullType);
		if { valType == '' || valType == 'Any' } then {
			Introspection:setField(obj: target, name: fname, value: src);
			return Result:Ok(value: true);
		}
		local Array of String is ks: src:keys();
		if { valType == 'String' || valType == 'Str' } then {
			local Map of String is out: Map();
			local Int is i: 0;
			while { i < ks:length() } {
				local String is k: ks:get(index: i, default: '');
				local Any is v: src:get(key: k, default: '');
				if { Introspection:typeIdentity(obj: v) != 'String' } then {
					return :errType(path: "{{path}}.{{k}}", expected: 'String', actual: v);
				}
				out:set(key: k, value: (v as String):copy());
				i: i + 1;
			}
			Introspection:setField(obj: target, name: fname, value: out);
			return Result:Ok(value: true);
		}
		if { valType == 'Int' } then {
			local Map of Int is out: Map();
			local Int is i: 0;
			while { i < ks:length() } {
				local String is k: ks:get(index: i, default: '');
				local Any is v: src:get(key: k, default: '');
				if { !:isJsonNumber(v: v) || (v as JsonNumber):isFloating() } then {
					return :errType(path: "{{path}}.{{k}}", expected: 'Int', actual: v);
				}
				out:set(key: k, value: (v as JsonNumber):toInt(default: 0));
				i: i + 1;
			}
			Introspection:setField(obj: target, name: fname, value: out);
			return Result:Ok(value: true);
		}
		if { valType == 'Float' } then {
			local Map of Float is out: Map();
			local Int is i: 0;
			while { i < ks:length() } {
				local String is k: ks:get(index: i, default: '');
				local Any is v: src:get(key: k, default: '');
				if { !:isJsonNumber(v: v) } then {
					return :errType(path: "{{path}}.{{k}}", expected: 'Float', actual: v);
				}
				out:set(key: k, value: (v as JsonNumber):toFloat(default: 0.0));
				i: i + 1;
			}
			Introspection:setField(obj: target, name: fname, value: out);
			return Result:Ok(value: true);
		}
		if { valType == 'Boolean' } then {
			local Map of Boolean is out: Map();
			local Int is i: 0;
			while { i < ks:length() } {
				local String is k: ks:get(index: i, default: '');
				local Any is v: src:get(key: k, default: '');
				if { !:isJsonBool(v: v) } then {
					return :errType(path: "{{path}}.{{k}}", expected: 'Boolean', actual: v);
				}
				out:set(key: k, value: (v as JsonBool):value());
				i: i + 1;
			}
			Introspection:setField(obj: target, name: fname, value: out);
			return Result:Ok(value: true);
		}
		# Map of nested model class
		local Map of Any is out: Map();
		local Int is i: 0;
		while { i < ks:length() } {
			local String is k: ks:get(index: i, default: '');
			local Any is v: src:get(key: k, default: '');
			local String is vPath: "{{path}}.{{k}}";
			if { Introspection:typeIdentity(obj: v) != 'Map' } then {
				return :errType(path: vPath, expected: "object ({{valType}})", actual: v);
			}
			local Any is inst: Introspection:instantiate(className: valType);
			if { Mem:objToAddr(obj: inst) < 4096 } then {
				return Result:Err(error: SpecError(
					kind: JsonError:TYPE_MISMATCH,
					description: "{{vPath}}: cannot instantiate model class '{{valType}}'"
				));
			}
			local Result[Boolean, JsonError] is r: :mapObject(obj: v as Map, target: inst, options: options, path: vPath, isRoot: false);
			if { r:isErr() } then { return r; }
			out:set(key: k, value: inst);
			i: i + 1;
		}
		Introspection:setField(obj: target, name: fname, value: out);
		return Result:Ok(value: true);
	}
}
