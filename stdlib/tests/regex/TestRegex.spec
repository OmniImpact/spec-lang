#! specunit: suite
#! Unit tests for base:regex (Arex compileResult, matching, replacement, and RegexError).

Class of SpecUnitTest is TestRegex{
	replace [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope]],
		['specunit', as Assert()],
		['base', 'core', [Result, SpecError]],
		['base', 'regex', [Arex, ArexPattern, RegexError]]
	];

	replace [Str] is testGroup: ['stdlib', 'regex'];
	replace TestScope is testScope: TestScope:SURFACE;

	Function is testCompileResultOkAndErr(){
		local Arex is rx: ();
		local Result[ArexPattern, RegexError] is okR: rx:compileResult(pattern: '[a-z]+-[0-9]+');
		Assert:isTrue(okR:isOk());

		local Result[ArexPattern, RegexError] is badR: rx:compileResult(pattern: '(unclosed');
		Assert:isTrue(badR:isErr());
		match badR when [
			Result:Ok: local Function of Void(ArexPattern is _p){},
			Result:Err: local Function of Void(SpecError of RegexError is e){
				Assert:isTrue(e:kind == RegexError:COMPILE_FAILED);
			}
		]
	}

	Function is testContainsAndReplaceAll(){
		local Arex is rx: ();
		local Boolean is matched: false;
		rx:rContains(
			pattern: 'spec-[0-9]+',
			input: 'hello spec-42 world',
			result: local Function(Boolean is hit){
				matched: hit;
			}
		);
		Assert:isTrue(matched);

		local Str is replaced: '';
		rx:rReplaceAll(
			pattern: '[0-9]+',
			input: 'a1 b22 c333',
			replacement: '#',
			result: local Function(Str is out){
				replaced: out;
			}
		);
		Assert:areEqualString('a# b# c#', replaced);
	}
}
