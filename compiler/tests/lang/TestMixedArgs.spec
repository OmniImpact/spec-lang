#! specunit: suite
#! Tests for mixed named and unnamed argument calls:
#! named args bind first, then unnamed args slot left-to-right into the first
#! available unbound parameter of matching type; exact count required (no defaults).

Class of SpecUnitTest is TestMixedArgs{
	merge [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope, as Assert()]]
	];

	replace [Str] is testGroup: ['lang', 'calls'];
	replace TestScope is testScope: TestScope:SURFACE;

	Function of String is format(Int is a, String is b, Int is c){
		return "{{a}}|{{b}}|{{c}}";
	}

	Function of String is pick(String is label, Int is count, Boolean is flag){
		return "{{label}}:{{count}}:{{flag}}";
	}

	Function is testNamedFirstThenUnnamedByType(){
		Assert:areEqualString('10|hi|20', format(10, b: 'hi', 20));
		Assert:areEqualString('10|hi|20', format(b: 'hi', 10, 20));
		Assert:areEqualString('10|hi|20', format(c: 20, 10, 'hi'));
		Assert:areEqualString('20|hi|10', format(a: 20, 'hi', 10));
	}

	Function is testUnnamedSkipsOccupiedAndMismatchedSlots(){
		Assert:areEqualString('ok:7:true', pick(true, 7, label: 'ok'));
		Assert:areEqualString('ok:7:true', pick(count: 7, true, 'ok'));
		Assert:areEqualString('ok:7:true', pick('ok', flag: true, 7));
	}
}
