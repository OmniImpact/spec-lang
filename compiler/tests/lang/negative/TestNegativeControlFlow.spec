Class of SpecUnitTest is TestNegativeControlFlow{
	replace [[String]] is using: [
		['specunit', [SpecUnitTest, as Assert()]]
	];

	Function is testScopedRegionNoOpenSlot(){
		Assert:compilerRejects(
			source: '''
Class is App{
	replace [[String]] is using: [
		['base', 'sys', as Conditional()]
	];
	replace Function is init(Map of String to String is args){
		as: if(check: true, then: {});
	}
}
''',
			expect: 'has no open scope slot'
		);
	}

	Function is testValueBranchMismatch(){
		Assert:compilerRejects(
			source: '''
Class is App{
	replace [[String]] is using: [
		['base', 'sys', as Conditional()]
	];
	replace Function is init(Map of String to String is args){
		local String is x: if({ 1 > 0 }, { 'text' }, { 42 });
	}
}
''',
			expect: "Branch yields mismatched types: 'String' and 'Int'"
		);
	}

	Function is testCasesMatchForeignClassKey(){
		Assert:compilerRejects(
			source: '''
Class of Enum is Mode{
	held Mode is on: Mode:init();
	held Mode is off: Mode:init();
}
Class is Sink{
	held String is file: 'log.txt';
}
Class is App{
	replace [[String]] is using: [
		['base', 'sys', as Conditional()]
	];
	replace Function is init(Map of String to String is args){
		local Sink is s: Sink:file;
		local String is wrong: match(on: s, when: [
			Mode:on: { 'x' },
			else: { 'y' }
		]);
	}
}
''',
			expect: "is not a held member of 'Sink'"
		);
	}

	Function is testCasesMatchNonExhaustive(){
		Assert:compilerRejects(
			source: '''
Class of Enum is Mode{
	held Mode is on: Mode:init();
	held Mode is off: Mode:init();
}
Class is App{
	replace [[String]] is using: [
		['base', 'sys', as Conditional()]
	];
	replace Function is init(Map of String to String is args){
		local String is partial: match(on: Mode:on, when: [
			Mode:on: { 'on' }
		]);
	}
}
''',
			expect: 'Non-exhaustive match: missing arm(s) Mode:off'
		);
	}

	Function is testVoidEnumMatchNonExhaustive(){
		Assert:compilerRejects(
			source: '''
Class of Enum is Mode{
	held Mode is on: Mode:init();
	held Mode is off: Mode:init();
}
Class is App{
	replace [[String]] is using: [
		['base', 'sys', as Conditional()]
	];
	replace Function is init(Map of String to String is args){
		match(on: Mode:on, when: [
			Mode:on: {}
		]);
	}
}
''',
			expect: 'Non-exhaustive match: missing arm(s) Mode:off'
		);
	}

	Function is testRedundantElseOnEnumMatch(){
		Assert:compilerRejects(
			source: '''
Class of Enum is Mode{
	held Mode is on: Mode:init();
	held Mode is off: Mode:init();
}
Class is App{
	replace [[String]] is using: [
		['base', 'sys', as Conditional()]
	];
	replace Function is init(Map of String to String is args){
		local String is s: match(on: Mode:on, when: [
			Mode:on: { 'on' },
			Mode:off: { 'off' },
			else: { '?' }
		]);
	}
}
''',
			expect: "Redundant else arm in exhaustive match on 'Mode'"
		);
	}

	Function is testTaggedPayloadArityMismatch(){
		Assert:compilerRejects(
			source: '''
Enum is Shape{
	Circle(Int is r),
	Point
}
Class is App{
	replace [[String]] is using: [
		['base', 'sys', as Conditional()]
	];
	replace Function is init(Map of String to String is args){
		local Shape is sh: Shape:Circle(r: 5);
		local Int is x: match(on: sh, when: [
			Shape:Circle: local Function of Int(Int is r, Int is extra){ return r; },
			Shape:Point: { 0 }
		]);
	}
}
''',
			expect: 'binds 2 parameter(s), but the variant declares 1'
		);
	}

	Function is testTaggedPayloadTypeMismatch(){
		Assert:compilerRejects(
			source: '''
Enum is Shape{
	Circle(Int is r),
	Point
}
Class is App{
	replace [[String]] is using: [
		['base', 'sys', as Conditional()]
	];
	replace Function is init(Map of String to String is args){
		local Shape is sh: Shape:Circle(r: 5);
		local Int is x: match(on: sh, when: [
			Shape:Circle: local Function of Int(String is r){ return 1; },
			Shape:Point: { 0 }
		]);
	}
}
''',
			expect: "has type 'String', expected 'Int'"
		);
	}

	Function is testLoopVarsRequireLiterals(){
		Assert:compilerRejects(
			source: '''
Class is App{
	replace [[String]] is using: [
		['base', 'sys', as Loops()]
	];
	replace Function is init(Map of String to String is args){
		local Function of Boolean is cond: local Function of Boolean(){ return true; };
		local Function is body: local Function(){};
		while([Int is i: 0], cond, body);
	}
}
''',
			expect: 'requires inline literal closures'
		);
	}

	Function is testPredicateTableMustBeLiteral(){
		Assert:compilerRejects(
			source: '''
Class is App{
	replace [[String]] is using: [
		['base', 'sys', as Conditional()]
	];
	replace Function is init(Map of String to String is args){
		local Map of Any to Any is table: [:];
		match(when: table);
	}
}
''',
			expect: 'predicate match table is compile-time'
		);
	}

	Function is testPredicateArmsTakeNoParameters(){
		Assert:compilerRejects(
			source: '''
Class is App{
	replace [[String]] is using: [
		['base', 'sys', as Conditional()]
	];
	replace Function is init(Map of String to String is args){
		local Int is n: 5;
		match(when: [
			{ n > 1 }: local Function(Int is x){},
			else: {}
		]);
	}
}
''',
			expect: 'Predicate match arms take no parameters'
		);
	}

	Function is testTaggedPayloadNonExhaustive(){
		Assert:compilerRejects(
			source: '''
Enum is Shape{
	Circle(Int is r),
	Rect(Int is w, Int is h),
	Dot
}
Class is App{
	replace [[String]] is using: [
		['base', 'sys', as Conditional()]
	];
	replace Function is init(Map of String to String is args){
		local Shape is sh: Shape:Dot;
		local String is r: match(on: sh, when: [
			Shape:Circle: local Function(Int is r){ return 'circle'; },
			Shape:Rect:  local Function(Int is w, Int is h){ return 'rect'; }
		]);
	}
}
''',
			expect: 'Non-exhaustive match: missing arm(s) Shape:Dot'
		);
	}

	Function is testValuePredicateMatchRequiresElse(){
		Assert:compilerRejects(
			source: '''
Class is App{
	replace [[String]] is using: [
		['base', 'sys', as Conditional()]
	];
	replace Function is init(Map of String to String is args){
		local Int is score: 50;
		local String is r: match(when: [
			{ score >= 90 }: { 'excellent' },
			{ score >= 70 }: { 'good' }
		]);
	}
}
''',
			expect: 'A value-yielding predicate match requires an else arm'
		);
	}
}
