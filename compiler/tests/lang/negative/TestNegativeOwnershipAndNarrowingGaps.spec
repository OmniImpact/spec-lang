## Known soundness gaps in Phase C (narrowing) and Phase E (spawn ownership): each test describes
## code that MUST be rejected but currently compiles. Every test here fails until the checker is fixed;
## move each one into its sibling negative suite once it passes.
Class of SpecUnitTest is TestNegativeOwnershipAndNarrowingGaps{
	replace [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope, as Assert()]]
	];

	replace [Str] is testGroup: ['lang', 'negative', 'gaps'];
	replace TestScope is testScope: TestScope:BEHAVIOR;

	## Wraps [body] in a `ThreadScope:open` call inside a minimal app.
	local Function of String is spawnApp(String is body){
		return ```
Class is Box{
	Int is val: 0;
	Function is add(Int is n){ val: val + n; }
}
Class is Holder{
	Box is held: ();
	[Box] is items: [];
}
Class is App{
	replace [[String]] is using: [
		['base', 'sys', as Conditional()],
		['base', 'sys', as Loops()],
		['base', 'sys', 'thread', ThreadScope]
	];
	replace Function is init(Map of String is args){
		ThreadScope:open(
			body: { (ThreadScope is scope)
{{body}}
			},
			onError: { (SpecError is err) return false; }
		);
	}
}
```;
	}

	## Wraps [body] in an `init` with an `Animal` local `a` holding a `Dog`.
	local Function of String is animalApp(String is body){
		return ```
Class is Animal{
	Function of String is kind(){ 'animal' }
}
Class of Animal is Dog{
	Function of String is bark(){ 'woof' }
}
Class is App{
	replace [[String]] is using: [
		['base', 'sys', as Conditional()],
		['base', 'sys', as Loops()]
	];
	replace Function is init(Map of String is args){
		local Animal is a: Dog();
{{body}}
	}
}
```;
	}

	Function is testTransferOfLocalReadFromIndex(){
		Assert:compilerRejects(
			source: spawnApp(body: '''
				local Holder is h: ();
				h:items:push(item: Box());
				local Box is box: h:items:get(index: 0);
				scope:spawn(task: { box:add(n: 1); });
'''),
			expect: "Cannot transfer aliased mutable local 'box'"
		);
	}

	## Probe: a local stored into a container through a call argument is aliased too.
	Function is testTransferOfLocalStoredViaCallArgument(){
		Assert:compilerRejects(
			source: spawnApp(body: '''
				local Holder is h: ();
				local Box is box: (val: 1);
				h:items:push(item: box);
				scope:spawn(task: { box:add(n: 1); });
'''),
			expect: "Cannot transfer aliased mutable local 'box'"
		);
	}

	## Probe: a local placed in an array literal is aliased by that array.
	Function is testTransferOfLocalStoredInArrayLiteral(){
		Assert:compilerRejects(
			source: spawnApp(body: '''
				local Box is box: (val: 1);
				local [Box] is keep: [box];
				scope:spawn(task: { box:add(n: 1); });
'''),
			expect: "Cannot transfer aliased mutable local 'box'"
		);
	}

	Function is testTransferOfSelfField(){
		Assert:compilerRejects(
			source: '''
Class is Box{
	Int is val: 0;
}
Class is App{
	replace [[String]] is using: [
		['base', 'sys', as Conditional()],
		['base', 'sys', 'thread', ThreadScope]
	];
	Box is shared: ();
	replace Function is init(Map of String is args){
		ThreadScope:open(
			body: { (ThreadScope is scope)
				scope:spawn(task: { shared:val: 1; });
			},
			onError: { (SpecError is err) return false; }
		);
	}
}
''',
			expect: "Cannot capture mutable 'self'"
		);
	}

	## Probe: narrowing must not survive a back-edge reassignment inside a loop.
	Function is testNarrowingInvalidatedByReassignmentInLoop(){
		Assert:compilerRejects(
			source: animalApp(body: '''
		if { a is Dog } then {
			times 2 { (Int is i)
				local String is s: a:bark();
				a: Animal();
			}
		}
'''),
			expect: 'bark'
		);
	}

	## Probe: a closure may run after the guard's scope; narrowing must not survive a write in another closure.
	Function is testNarrowingInvalidatedByWriteInClosure(){
		Assert:compilerRejects(
			source: animalApp(body: '''
		local Function() is reset: { a: Animal(); };
		if { a is Dog } then {
			reset();
			local String is s: a:bark();
		}
'''),
			expect: 'bark'
		);
	}

	## Probe: a stored closure defined inside a loop runs outside the loop, so it cannot break it.
	Function is testBreakLoopInStoredClosure(){
		Assert:compilerRejects(
			source: animalApp(body: '''
		times 2 { (Int is i)
			local Function() is stop: { breakLoop(); };
			stop();
		}
'''),
			expect: "outside of a loop"
		);
	}
}
