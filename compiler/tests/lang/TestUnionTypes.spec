#! specunit: suite

Class of SpecUnitTest is TestUnionTypes{
	replace [String] is namespace: ['test', 'lang'];

	merge [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope, as Assert()]],
		['base', 'struct', Array],
		['base', 'signal', TextEmitter]
	];

	replace List of Str is testGroup: ['lang', 'types'];
	replace TestScope is testScope: TestScope:BEHAVIOR;

	String | Int is boxValue: 'default';

	local Function of String is describeBox(){
		return match(on: boxValue, when: [
			String: local Function of String(String is s){ return 'str:' . s; },
			Int: local Function of String(Int is n){ return "int:{{n}}"; }
		]);
	}

	local Function of String is formatProp(String | TextEmitter is prop: 'fallback'){
		return match(on: prop, when: [
			String: local Function of String(String is s){ return 'static:' . s; },
			TextEmitter: local Function of String(TextEmitter is em){ return 'emitter:' . em:current(); }
		]);
	}

	local Function of String is formatScalar(Boolean | Int | Float is v){
		return match(on: v, when: [
			Boolean: local Function of String(Boolean is b){ return if({ b }, { 'bool:true' }, { 'bool:false' }); },
			Int: local Function of String(Int is n){ return "int:{{n}}"; },
			Float: local Function of String(Float is f){ return "float:{{f as Int}}"; }
		]);
	}

	local Function of String | Int is makeUnion(Boolean is wantInt){
		if { wantInt } then { return 42; }
		return 'hello';
	}

	local Function of String is acceptOrderIndependent(Int | String is v){
		return match(on: v, when: [
			String: local Function of String(String is s){ return s; },
			Int: local Function of String(Int is n){ return (n as String); }
		]);
	}

	local Function of String is acceptWider(Boolean | Int | String is v){
		return match(on: v, when: [
			Boolean: local Function of String(Boolean is b){ return if({ b }, { 'T' }, { 'F' }); },
			Int: local Function of String(Int is n){ return "I:{{n}}"; },
			else: { 'OTHER' }
		]);
	}

	Function is testStringOrEmitterParamAndDefault(){
		Assert:areEqualString('static:fallback', :formatProp());
		Assert:areEqualString('static:hello', :formatProp(prop: 'hello'));
		local TextEmitter is em: (initial: 'live');
		Assert:areEqualString('emitter:live', :formatProp(prop: em));
		em:emit(value: 'updated');
		Assert:areEqualString('emitter:updated', :formatProp(prop: em));
	}

	Function is testScalarUnionMembers(){
		Assert:areEqualString('bool:true', :formatScalar(v: true));
		Assert:areEqualString('bool:false', :formatScalar(v: false));
		Assert:areEqualString('int:99', :formatScalar(v: 99));
		Assert:areEqualString('float:7', :formatScalar(v: 7.5));
	}

	Function is testLocalReassignmentAndReturn(){
		local String | Int is x: :makeUnion(wantInt: true);
		Assert:areEqualString('42', :acceptOrderIndependent(v: x));

		x: :makeUnion(wantInt: false);
		Assert:areEqualString('hello', :acceptOrderIndependent(v: x));

		x: 123;
		Assert:areEqualString('123', :acceptOrderIndependent(v: x));

		x: 'world';
		Assert:areEqualString('world', :acceptOrderIndependent(v: x));
	}

	Function is testUnionFieldsAndClassInit(){
		Assert:areEqualString('str:default', :describeBox());

		boxValue: 7;
		Assert:areEqualString('int:7', :describeBox());

		boxValue: 'changed';
		Assert:areEqualString('str:changed', :describeBox());

		boxValue: 15;
		Assert:areEqualString('int:15', :describeBox());
	}

	Function is testSubUnionWideningAndElseArm(){
		local String | Int is narrow: 55;
		Assert:areEqualString('I:55', :acceptWider(v: narrow));

		narrow: 'text';
		Assert:areEqualString('OTHER', :acceptWider(v: narrow));

		Assert:areEqualString('T', :acceptWider(v: true));
	}

	Function is testArrayOfUnion(){
		local Array of (String | Int) is items: Array(['alpha', 10, 'beta', 20]);
		Assert:areEqualInt(4, items:length());
		Assert:areEqualString('alpha', :acceptOrderIndependent(v: items:get(index: 0)));
		Assert:areEqualString('10', :acceptOrderIndependent(v: items:get(index: 1)));
		Assert:areEqualString('beta', :acceptOrderIndependent(v: items:get(index: 2)));
		Assert:areEqualString('20', :acceptOrderIndependent(v: items:get(index: 3)));
	}
}
