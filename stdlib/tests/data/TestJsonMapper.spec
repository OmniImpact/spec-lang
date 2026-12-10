#! specunit: suite
#! Unit tests for base:data:JsonMapper (reflection-driven deterministic JSON deserialization).

Class of SpecUnitTest is TestJsonMapper{
	replace [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope]],
		['specunit', as Assert()],
		['base', 'core', [Result, SpecError]],
		['base', 'data', [JsonError, JsonMapOptions, JsonMapper]],
		['base', 'struct', Array]
	];

	replace [Str] is testGroup: ['stdlib', 'data'];
	replace TestScope is testScope: TestScope:STRUCTURE;

	local Function of JsonError is errKind(Result[Boolean, JsonError] is r){
		local JsonError is k: JsonError:SYNTAX_ERROR;
		match r when [
			Result:Ok: local Function of Void(Boolean is _v){},
			Result:Err: local Function of Void(SpecError of JsonError is e){
				k: e:kind;
			}
		]
		return k;
	}

	local Function of String is errDesc(Result[Boolean, JsonError] is r){
		local String is d: '';
		match r when [
			Result:Ok: local Function of Void(Boolean is _v){},
			Result:Err: local Function of Void(SpecError of JsonError is e){
				d: e:description;
			}
		]
		return d;
	}

	Function is testFullTypedModelAndNestedCollections(){
		local String is raw: '''
{
	"name": "demo",
	"port": 8080,
	"scale": 1.5,
	"enabled": true,
	"tags": ["alpha", "beta"],
	"scores": [10, 20],
	"limits": {"cpu": 4, "mem": 512},
	"nested": {"label": "core", "retries": 5},
	"items": [
		{"src": "a.txt", "dest": "out/a.txt"},
		{"src": "b.txt"}
	]
}
''';
		local SampleConfig is cfg: (name: '');
		local Result[Boolean, JsonError] is res: JsonMapper():deserializeInto(text: raw, target: cfg);
		Assert:isTrue(res:isOk());
		Assert:areEqualString('demo', cfg:name);
		Assert:areEqualString('0.1.0', cfg:version);
		Assert:areEqualInt(8080, cfg:port);
		Assert:isTrue(cfg:scale > 1.49 && cfg:scale < 1.51);
		Assert:isTrue(cfg:enabled);
		Assert:areEqualInt(2, cfg:tags:length());
		Assert:areEqualString('beta', cfg:tags:get(index: 1));
		Assert:areEqualInt(2, cfg:scores:length());
		Assert:areEqualInt(20, cfg:scores:get(index: 1));
		Assert:areEqualInt(512, cfg:limits:get(key: 'mem', default: 0));
		Assert:areEqualString('core', cfg:nested:label);
		Assert:areEqualInt(5, cfg:nested:retries);
		Assert:areEqualInt(2, cfg:items:length());
		Assert:areEqualString('out/a.txt', cfg:items:get(index: 0):dest);
		Assert:areEqualString('default.txt', cfg:items:get(index: 1):dest);
		Assert:areEqualString('untouched', cfg:secretValue());
	}

	Function is testRequiredFieldsAndDefaultOptionality(){
		# Missing field without default ('name') fails with MISSING_KEY
		local SampleConfig is c1: (name: '');
		local Result[Boolean, JsonError] is r1: JsonMapper():deserializeInto(text: '{"port": 80}', target: c1);
		Assert:isTrue(r1:isErr());
		Assert:isTrue(errKind(r: r1) == JsonError:MISSING_KEY);
		Assert:isTrue(errDesc(r: r1):contains(needle: '$.name'));

		# Defaulted field ('version') becomes required when listed in options:required
		local SampleConfig is c2: (name: '');
		local JsonMapOptions is opts: (required: ['version']);
		local Result[Boolean, JsonError] is r2: JsonMapper():deserializeInto(text: '{"name": "app"}', target: c2, options: opts);
		Assert:isTrue(r2:isErr());
		Assert:isTrue(errKind(r: r2) == JsonError:MISSING_KEY);
		Assert:isTrue(errDesc(r: r2):contains(needle: '$.version'));
	}

	Function is testAuthoritativeFieldNameOverrideNoMagicAliasing(){
		# OverriddenModel maps 'sourceDirs' -> 'source_dirs' and requires 'source'
		local OverriddenModel is okModel: ();
		local Result[Boolean, JsonError] is rOk: JsonMapper():deserializeInto(
			text: '{"source": "src/Main.spec", "source_dirs": ["src"]}',
			target: okModel
		);
		Assert:isTrue(rOk:isOk());
		Assert:areEqualString('src/Main.spec', okModel:source);
		Assert:areEqualInt(1, okModel:sourceDirs:length());
		Assert:areEqualString('src', okModel:sourceDirs:get(index: 0));

		# Supplying the original Spec field name 'sourceDirs' is NOT accepted when overridden!
		local OverriddenModel is badModel: ();
		local Array of String is violations: Array();
		local JsonMapOptions is opts: (
			onStrictViolation: local Function(String is path, String is key, String is _msg){
				violations:add(item: "{{path}}:{{key}}");
			}
		);
		local Result[Boolean, JsonError] is rOrig: JsonMapper():deserializeInto(
			text: '{"source": "src/Main.spec", "sourceDirs": ["src"]}',
			target: badModel,
			options: opts
		);
		Assert:isTrue(rOrig:isOk());
		Assert:areEqualInt(0, badModel:sourceDirs:length());
		Assert:areEqualInt(1, violations:length());
		Assert:areEqualString('$.sourceDirs:sourceDirs', violations:get(index: 0));
	}

	Function is testStrictTypeChecksAndNullRejection(){
		# Explicit null on optional field with default is rejected with TYPE_MISMATCH
		local SampleConfig is cNull: (name: '');
		local Result[Boolean, JsonError] is rNull: JsonMapper():deserializeInto(
			text: '{"name": "app", "version": null}',
			target: cNull
		);
		Assert:isTrue(rNull:isErr());
		Assert:isTrue(errKind(r: rNull) == JsonError:TYPE_MISMATCH);
		Assert:isTrue(errDesc(r: rNull):contains(needle: '$.version'));

		# Float into Int field is rejected
		local SampleConfig is cFloat: (name: '');
		local Result[Boolean, JsonError] is rFloat: JsonMapper():deserializeInto(
			text: '{"name": "app", "port": 3.14}',
			target: cFloat
		);
		Assert:isTrue(rFloat:isErr());
		Assert:isTrue(errKind(r: rFloat) == JsonError:TYPE_MISMATCH);

		# Wrong element type inside Array of String is rejected with indexed path
		local SampleConfig is cArr: (name: '');
		local Result[Boolean, JsonError] is rArr: JsonMapper():deserializeInto(
			text: '{"name": "app", "tags": ["ok", 42]}',
			target: cArr
		);
		Assert:isTrue(rArr:isErr());
		Assert:isTrue(errKind(r: rArr) == JsonError:TYPE_MISMATCH);
		Assert:isTrue(errDesc(r: rArr):contains(needle: '$.tags[1]'));
	}

	Function is testStrictViolationCallbackAndFailMode(){
		local SampleConfig is cWarn: (name: '');
		local Array of String is seenKeys: Array();
		local JsonMapOptions is warnOpts: (
			onStrictViolation: local Function(String is _path, String is key, String is _msg){
				seenKeys:add(item: key);
			}
		);
		local Result[Boolean, JsonError] is rWarn: JsonMapper():deserializeInto(
			text: '{"name": "app", "extraKey": 123}',
			target: cWarn,
			options: warnOpts
		);
		Assert:isTrue(rWarn:isOk());
		Assert:areEqualInt(1, seenKeys:length());
		Assert:areEqualString('extraKey', seenKeys:get(index: 0));

		# failOnStrictViolation turns unknown key into JsonError:UNKNOWN_KEY
		local SampleConfig is cFail: (name: '');
		local JsonMapOptions is failOpts: (failOnStrictViolation: true);
		local Result[Boolean, JsonError] is rFail: JsonMapper():deserializeInto(
			text: '{"name": "app", "typoField": true}',
			target: cFail,
			options: failOpts
		);
		Assert:isTrue(rFail:isErr());
		Assert:isTrue(errKind(r: rFail) == JsonError:UNKNOWN_KEY);
		Assert:isTrue(errDesc(r: rFail):contains(needle: '$.typoField'));
	}

	Function is testSerializeAndRoundTripWithOverrides(){
		local SampleConfig is src: (name: 'roundtrip');
		src:version: '2.4.0';
		src:port: 9090;
		src:scale: 1.25;
		src:enabled: true;
		src:tags: Array(['x', 'y']);
		src:scores: [7, 14];
		src:limits:set(key: 'threads', value: 8);
		src:nested:label: 'sub';
		src:nested:retries: 3;
		src:items:add(item: NestedItem(src: 'a.spec', dest: 'b.spec'));

		local JsonMapper is mapper: ();
		local String is compact: mapper:serialize(source: src);
		Assert:isFalse(compact:contains(needle: 'internalSecret'));

		local SampleConfig is dst: (name: '');
		local Result[Boolean, JsonError] is r1: mapper:deserializeInto(text: compact, target: dst);
		Assert:isTrue(r1:isOk());
		Assert:areEqualString('roundtrip', dst:name);
		Assert:areEqualString('2.4.0', dst:version);
		Assert:areEqualInt(9090, dst:port);
		Assert:isTrue(dst:scale > 1.24 && dst:scale < 1.26);
		Assert:isTrue(dst:enabled);
		Assert:areEqualString('y', dst:tags:get(index: 1));
		Assert:areEqualInt(14, dst:scores:get(index: 1));
		Assert:areEqualInt(8, dst:limits:get(key: 'threads', default: 0));
		Assert:areEqualString('sub', dst:nested:label);
		Assert:areEqualInt(3, dst:nested:retries);
		Assert:areEqualString('b.spec', dst:items:get(index: 0):dest);

		# Verify jsonFieldNames() override is honored in serializePretty() too
		local OverriddenModel is om: ();
		om:source: 'src/App.spec';
		om:sourceDirs:add(item: 'src');
		local String is pretty: mapper:serializePretty(source: om);
		Assert:isTrue(pretty:contains(needle: '"source_dirs"'));
		Assert:isFalse(pretty:contains(needle: '"sourceDirs"'));
		local OverriddenModel is om2: ();
		Assert:isTrue(mapper:deserializeInto(text: pretty, target: om2):isOk());
		Assert:areEqualString('src', om2:sourceDirs:get(index: 0));
	}
}

Class is NestedItem{
	String is src;
	String is dest: 'default.txt';
}

Class is NestedSection{
	String is label: 'none';
	Int is retries: 1;
}

Class is SampleConfig{
	merge [[String]] is using: [
		['base', 'struct', [Array, Map]]
	];

	String is name;
	String is version: '0.1.0';
	Int is port: 80;
	Float is scale: 1.0;
	Boolean is enabled: false;
	Array of String is tags: Array();
	[Int] is scores: [];
	Map of Int is limits: Map();
	NestedSection is nested: ();
	Array of NestedItem is items: Array();
	local String is internalSecret: 'untouched';

	Function of String is secretValue(){ return internalSecret; }
}

Class of JsonModel is OverriddenModel{
	merge [[String]] is using: [
		['base', 'data', JsonModel],
		['base', 'struct', [Array, Map]]
	];

	String is source: '';
	Array of String is sourceDirs: Array();

	replace Function of Map of String is jsonFieldNames(){
		local Map of String is m: Map();
		m:set(key: 'sourceDirs', value: 'source_dirs');
		return m;
	}

	replace Function of [String] is jsonRequired(){
		return ['source'];
	}
}
