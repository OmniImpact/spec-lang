Class of SpecUnitTest is TestNegativeRuntime{
	replace [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope, Assert]],
		['base', 'struct', Array]
	];

	replace [Str] is testGroup: ['lang', 'negative'];
	replace TestScope is testScope: TestScope:DEEP;

	Function is testRuntimePanicsCleanly(){
		Assert:runFailsCases(
			source: '''
Class is NegativeRuntimeApp{
	replace [[String]] is using: [
		['specunit', [SpecUnitTest, SpecUnitRunner]]
	];

	replace Function is init(Map of String is args){
		local String is mode: args:get(key: '0', default: '');
		if { mode == 'byte-range' } then {
			local Byte is b: 300 as Byte;
		}
		if { mode == 'held-resolver' } then {
			local HeldEntry2 is boom: HeldPanicRegistry:phantom;
		}
		if { mode == 'bad-signature' } then {
			local SpecUnitRunner is runner: ();
			runner:runClass(className: 'TestBadSignature');
		}
		if { mode == 'empty-suite' } then {
			local TestEmptySuite is suite: ();
			suite:runTests();
		}
	}
}

Class is HeldEntry2{
	local String is name;

	replace Function is init(String is n){
		:name: n;
	}
}

Class is HeldPanicRegistry{
	replace [[String]] is using: [
		['base', 'sys', as Conditional()]
	];

	held Function of HeldEntry2 is resolveHeld(String is name, Function of HeldEntry2 is missing){
		Conditional:if(check: { name == 'phantom' }, then: {
			return missing();
		});
		return HeldEntry2:init(n: name);
	}
}

Class is TestBadSignature{
	Function is testWithParams(Int is n){
	}
}

Class of SpecUnitTest is TestEmptySuite{
	replace [[String]] is using: [
		['specunit', SpecUnitTest],
		['specunit', SpecUnitRunner]
	];

	Function is helperNotATest(){
	}
}
''',
			caseArgs: Array(['byte-range', 'held-resolver', 'bad-signature', 'empty-suite']),
			expects: Array([
				'Byte cast out of range: 300',
				"No held member 'phantom' on HeldPanicRegistry",
				'Introspection:invoke supports void zero-parameter methods only',
				'No test classes found in'
			])
		);
	}
}
