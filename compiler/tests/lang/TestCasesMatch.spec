#! SpecUnit sweep (from cases_match_test.spec): Cases:match — identity
#! dispatch over class instances, array keys, else fallbacks, statement
#! forms, the today's-enum bridge, and string-literal keys.

Class of SpecUnitTest is TestCasesMatch{

	replace [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope]],
		['specunit', as Assert()]
	];

	replace [Str] is testGroup: ['lang', 'syntax'];
	replace TestScope is testScope: TestScope:STRUCTURE;

	Function is testValueMatchOverEnum(){
		local MachineState is s: MachineState:running;
		local String is label: match(on: s, when: [
			idle:   { 'waiting' },
			MachineState:running: { 'go' },
			MachineState:failed: { 'down' }
		]);
		Assert:areEqualString('go', label);
	}

	Function is testHeldPathSubject(){
		local String is label2: match(on: MachineState:failed, when: [
			idle:   { 'waiting' },
			running: { 'go' },
			failed: { 'down' }
		]);
		Assert:areEqualString('down', label2);
	}

	Function is testArrayKeys(){
		local String is label3: match(on: MachineState:failed, when: [
			[idle, failed]: { 'not-going' },
			running: { 'go' }
		]);
		Assert:areEqualString('not-going', label3);
	}

	Function is testElseOverFreshInstance(){
		local MachineState is ghost: ();
		local String is label4: match(on: ghost, when: [
			idle: { 'waiting' },
			running: { 'go' },
			else: { '?' }
		]);
		Assert:areEqualString('?', label4);
	}

	Function is testNonEnumSubject(){
		local JobKind is j: JobKind:async;
		local String is kind: match(on: j, when: [
			JobKind:sync: { 'blocking' },
			JobKind:async: { 'queued' },
			else: { 'mixed' }
		]);
		Assert:areEqualString('queued', kind);
	}

	Function is testStatementForm(){
		local Int is hits: 0;
		match JobKind:sync when [
			JobKind:async: { hits: hits + 1; }
		]
		Assert:areEqualInt(0, hits);
		match JobKind:sync when [
			JobKind:sync: { hits: hits + 1; },
			JobKind:async: { hits: hits + 10; }
		]
		Assert:areEqualInt(1, hits);
	}

	Function is testLegacyEnumBridge(){
		local Legacy is lv: Legacy:B;
		local String is bl: match(on: lv, when: [
			Legacy:A: { 'ay' },
			B: { 'bee' }
		]);
		Assert:areEqualString('bee', bl);
	}

	Function is testStringLiteralKeys(){
		local String is esc: match(on: 'n', when: [
			'r': { 'carriage' },
			'n': { 'newline' },
			else: { 'plain' }
		]);
		Assert:areEqualString('newline', esc);
	}

	local Function of Boolean is matchArmReturnHelper(JobKind is kind, Boolean is early){
		match kind when [
			JobKind:sync: {
				if { early } then { return true; }
			},
			else: {}
		]
		return false;
	}

	Function is testStatementMatchArmReturnsFromEnclosingMethod(){
		Assert:isTrue(matchArmReturnHelper(kind: JobKind:sync, early: true));
		Assert:isFalse(matchArmReturnHelper(kind: JobKind:sync, early: false));
		Assert:isFalse(matchArmReturnHelper(kind: JobKind:async, early: true));
	}

	Function is testStatementMatchArmRejectsEmptyReturnInNonVoidMethod(){
		local String is src: '''
Class is BadMatchReturn{
	Function of Boolean is check(String is s){
		match s when [
			'a': { return; },
			else: {}
		]
		return true;
	}
}
''';
		Assert:compilerRejects(source: src, expect: 'found empty return');
	}
}
Class of Enum is MachineState{
	replace [String] is namespace: ['test'];

	held MachineState is idle: ();
	held MachineState is running: ();
	held MachineState is failed: ();

	replace Function of String is toString(){
		return 'MachineState';
	}
}

Class is JobKind{
	replace [String] is namespace: ['test'];

	held JobKind is sync: ();
	held JobKind is async: ();
	held String is label: 'jobs';
}

Enum of String is Legacy{
	replace [String] is namespace: ['test'];
	A: 'a',
	B: 'b'
}
