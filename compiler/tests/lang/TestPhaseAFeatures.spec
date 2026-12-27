#! specunit: suite

Class of SpecUnitTest is TestPhaseAFeatures {
	merge [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope, as Assert()]],
		['base', 'math', 'crypto', [CryptoError, as Base64Url(), as Sha256()]],
		['base', 'struct', [Array, List, Map]]
	];

	replace [Str] is testGroup: ['compiler', 'lang'];
	replace TestScope is testScope: TestScope:BEHAVIOR;

	local Int is selfHits: 0;

	local Function is bumpSelf(){
		selfHits: selfHits + 1;
	}

	## Verifies A1: multiline method chaining and non-chaining after block close.
	Function is testMultilineMethodChaining(){
		local PhaseAChainBuilder is b: PhaseAChainBuilder()
			:add(part: 'alpha')
			:add(part: '-')
			:add(part: 'beta')
			:add(part: '-gamma');
		Assert:areEqualString('alpha-beta-gamma', b:text);

		if { b:text != '' } then {
			bumpSelf();
		}
		:bumpSelf();
		Assert:areEqualInt(2, selfHits);
	}

	## Verifies A2: grouped instance imports (`[Type, as Helper1(), as Helper2()]`).
	Function is testGroupedAsImports(){
		local String is enc: Base64Url:encodeString(text: 'spec');
		Assert:areEqualString('spec', Base64Url:decodeString(text: enc));
		local String is hx: Sha256:toHex(bytes: Array([10, 255]));
		Assert:areEqualString('0aff', hx);
		local CryptoError is err: CryptoError:INVALID_FORMAT;
		Assert:isTrue(err == CryptoError:INVALID_FORMAT);
	}

	## Verifies A3: parameterized types in `as` casts (`Map of String`, `[String]`, `Array of Int`).
	Function is testParameterizedAsCasts(){
		local Map of Any is bag: Map();
		local Map of String is inner: (table: ['k': 'val']);
		local [String] is names: ['a', 'b', 'c'];
		local Array of Int is nums: Array([10, 20, 30]);
		bag:set(key: 'm', value: inner);
		bag:set(key: 'l', value: names);
		bag:set(key: 'a', value: nums);

		local Map of String is mOut: bag:get(key: 'm', default: Map()) as Map of String;
		Assert:areEqualString('val', mOut:get(key: 'k', default: ''));

		local [String] is lOut: bag:get(key: 'l', default: []) as [String];
		Assert:areEqualInt(3, lOut:length());
		Assert:areEqualString('b', lOut:get(index: 1));

		local Array of Int is aOut: bag:get(key: 'a', default: Array()) as Array of Int;
		Assert:areEqualInt(30, aOut:get(index: 2, default: 0));
	}

	## Verifies A4: value enum (`Enum of String`) with user-defined methods keeps `:value()` and `:of()`.
	Function is testValueEnumWithMethods(){
		local PhaseAMime is m: PhaseAMime:JSON;
		Assert:areEqualString('application/json', m:value());
		Assert:areEqualString('JSON', m:name());
		Assert:areEqualInt(1, m:ordinal());
		Assert:isTrue(m:isJson());
		Assert:isFalse(PhaseAMime:HTML:isJson());
		Assert:areEqualString('application/json; charset=utf-8', m:withUtf8());

		local PhaseAMime is lookedUp: PhaseAMime:of(v: 'text/plain');
		Assert:isTrue(lookedUp == PhaseAMime:PLAIN);
		Assert:areEqualInt(3, PhaseAMime:values():length());

		local String is matched: match m when [
			PhaseAMime:HTML: { 'h' },
			PhaseAMime:JSON: { 'j' },
			PhaseAMime:PLAIN: { 'p' }
		];
		Assert:areEqualString('j', matched);
	}
}

Enum of String is PhaseAMime {
	HTML: 'text/html',
	JSON: 'application/json',
	PLAIN: 'text/plain',

	## Returns true when this MIME type is JSON.
	Function of Boolean is isJson(){
		return : == PhaseAMime:JSON;
	}

	## Returns a Content-Type header with UTF-8 charset.
	Function of String is withUtf8(){
		return "{{value()}}; charset=utf-8";
	}
}

Class is PhaseAChainBuilder {
	String is text: '';

	Function of PhaseAChainBuilder is add(String is part){
		text: text . part;
		return :;
	}
}
