Class of SpecUnitTest is TestNegativeThreadOwnership{
	replace [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope, as Assert()]]
	];

	replace [Str] is testGroup: ['lang', 'negative'];
	replace TestScope is testScope: TestScope:BEHAVIOR;

	## Wraps [body] in a `ThreadScope:open` call inside a minimal app.
	local Function of String is app(String is body){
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

	Function is testUseAfterTransferRead(){
		Assert:compilerRejects(
			source: app(body: '''
				local Box is box: (val: 1);
				scope:spawn(task: { box:add(n: 1); });
				local Int is v: box:val;
'''),
			expect: "Use of moved variable 'box'"
		);
	}

	Function is testUseAfterTransferCall(){
		Assert:compilerRejects(
			source: app(body: '''
				local Box is box: (val: 1);
				scope:spawn(task: { box:add(n: 1); });
				box:add(n: 2);
'''),
			expect: "Use of moved variable 'box'"
		);
	}

	Function is testSecondTransferOfSameLocal(){
		Assert:compilerRejects(
			source: app(body: '''
				local Box is box: (val: 1);
				scope:spawn(task: { box:add(n: 1); });
				scope:spawn(task: { box:add(n: 2); });
'''),
			expect: "Use of moved variable 'box'"
		);
	}

	Function is testTransferInThenBranchThenUse(){
		Assert:compilerRejects(
			source: app(body: '''
				local Box is box: (val: 1);
				local Boolean is flag: true;
				if { flag } then {
					scope:spawn(task: { box:add(n: 1); });
				}
				box:add(n: 2);
'''),
			expect: "Use of moved variable 'box'"
		);
	}

	Function is testTransferInElseBranchThenUse(){
		Assert:compilerRejects(
			source: app(body: '''
				local Box is box: (val: 1);
				local Boolean is flag: true;
				if { flag } then {
					box:add(n: 5);
				} else {
					scope:spawn(task: { box:add(n: 1); });
				}
				box:add(n: 2);
'''),
			expect: "Use of moved variable 'box'"
		);
	}

	Function is testTransferOfLocalDeclaredOutsideLoop(){
		Assert:compilerRejects(
			source: app(body: '''
				local Box is box: (val: 1);
				times 3 { (Int is i)
					scope:spawn(task: { box:add(n: 1); });
				}
'''),
			expect: "declared outside the loop"
		);
	}

	Function is testTransferOfLocalDeclaredOutsideWhile(){
		Assert:compilerRejects(
			source: app(body: '''
				local Box is box: (val: 1);
				local Int is i: 0;
				while { i < 3 } {
					scope:spawn(task: { box:add(n: 1); });
					i++;
				}
'''),
			expect: "declared outside the loop"
		);
	}

	Function is testTransferOfLocalCopy(){
		Assert:compilerRejects(
			source: app(body: '''
				local Box is box: (val: 1);
				local Box is other: box;
				scope:spawn(task: { box:add(n: 1); });
'''),
			expect: "Cannot transfer aliased mutable local 'box'"
		);
	}

	Function is testTransferOfLocalReadFromField(){
		Assert:compilerRejects(
			source: app(body: '''
				local Holder is h: ();
				local Box is box: h:held;
				scope:spawn(task: { box:add(n: 1); });
'''),
			expect: "Cannot transfer aliased mutable local 'box'"
		);
	}

	## Probe: a local captured by another closure that is still reachable is aliased.
	Function is testTransferOfLocalCapturedByOtherClosure(){
		Assert:compilerRejects(
			source: app(body: '''
				local Box is box: (val: 1);
				local Function() is poke: { box:add(n: 1); };
				scope:spawn(task: { box:add(n: 2); });
				poke();
'''),
			expect: "Cannot transfer aliased mutable local 'box'"
		);
	}

	Function is testLockedEscapeViaOuterVar(){
		Assert:compilerRejects(
			source: app(body: '''
				local ||Box|| is shared: Box(val: 1);
				local Box is leaked: Box(val: 0);
				shared:with(action: local Function(Box is b){
					leaked: b;
				});
'''),
			expect: "Cannot escape lock-borrowed value"
		);
	}

	Function is testLockedEscapeViaNestedField(){
		Assert:compilerRejects(
			source: app(body: '''
				local ||Holder|| is shared: Holder();
				local Box is leaked: Box(val: 0);
				shared:with(action: local Function(Holder is h){
					leaked: h:held;
				});
'''),
			expect: "Cannot escape lock-borrowed value"
		);
	}

	Function is testLockedEscapeViaContainerElement(){
		Assert:compilerRejects(
			source: app(body: '''
				local ||[Box]|| is shared: [Box(val: 1)];
				local Box is leaked: Box(val: 0);
				shared:with(action: local Function([Box] is xs){
					leaked: xs:get(index: 0, default: Box(val: 0));
				});
'''),
			expect: "Cannot escape lock-borrowed value"
		);
	}

	Function is testLockedEscapeViaReturn(){
		Assert:compilerRejects(
			source: app(body: '''
				local ||Box|| is shared: Box(val: 1);
				local Box is leaked: shared:with(action: local Function of Box(Box is b){
					return b;
				});
'''),
			expect: "Cannot return lock-borrowed value"
		);
	}

	Function is testLockedEscapeViaImplicitReturn(){
		Assert:compilerRejects(
			source: app(body: '''
				local ||Box|| is shared: Box(val: 1);
				local Box is leaked: shared:with(action: { (Box is b) b });
'''),
			expect: "Cannot return lock-borrowed value"
		);
	}

	Function is testLockedEscapeViaOuterCall(){
		Assert:compilerRejects(
			source: app(body: '''
				local ||Box|| is shared: Box(val: 1);
				local [Box] is outerList: [];
				shared:with(action: local Function(Box is b){
					outerList:push(item: b);
				});
'''),
			expect: "Cannot pass lock-borrowed value out of"
		);
	}

	Function is testLockedMethodRefEscape(){
		Assert:compilerRejects(
			source: '''
Class is Box{
	Int is val: 0;
}
Class is Leaker{
	Box is saved: ();
	Function is steal(Box is b){
		saved: b;
	}
}
Class is App{
	replace Function is init(Map of String is args){
		local ||Box|| is shared: Box(val: 1);
		local Leaker is lk: ();
		shared:with(action: lk:steal);
	}
}
''',
			expect: "escapes its locked parameter"
		);
	}

	Function is testLockedOpaqueFunctionVarRejected(){
		Assert:compilerRejects(
			source: app(body: '''
				local ||Box|| is shared: Box(val: 1);
				local Function(Box) is fn: local Function(Box is b){ b:add(n: 1); };
				shared:with(action: fn);
'''),
			expect: "requires an inline closure or statically resolved method reference"
		);
	}

	Function is testLockedEscapeViaClosureCapture(){
		Assert:compilerRejects(
			source: app(body: '''
				local ||Box|| is shared: Box(val: 1);
				local Function() is leaked: {};
				shared:with(action: local Function(Box is b){
					leaked: { b:add(n: 1); };
				});
'''),
			expect: "Cannot escape lock-borrowed value"
		);
	}

	Function is testLockedEscapeViaArrayLit(){
		Assert:compilerRejects(
			source: app(body: '''
				local ||Box|| is shared: Box(val: 1);
				local [Box] is leaked: shared:with(action: local Function of [Box](Box is b){
					return [b];
				});
'''),
			expect: "Cannot return lock-borrowed value"
		);
	}

	Function is testLockedEscapeViaValueBranch(){
		Assert:compilerRejects(
			source: app(body: '''
				local ||Box|| is shared: Box(val: 1);
				local Box is leaked: shared:with(action: { (Box is b) if { true } then { b } else { b } });
'''),
			expect: "Cannot return lock-borrowed value"
		);
	}

	Function is testLockedCrossLockNestedEscape(){
		Assert:compilerRejects(
			source: app(body: '''
				local ||Box|| is lockA: Box(val: 1);
				local ||Holder|| is lockB: Holder();
				lockA:with(action: local Function(Box is a){
					lockB:with(action: local Function(Holder is h){
						h:held: a;
					});
				});
'''),
			expect: "Cannot escape lock-borrowed value"
		);
	}

	Function is testLockedMethodRefVirtualOverrideEscape(){
		Assert:compilerRejects(
			source: '''
Class is Box{
	Int is val: 0;
}
Class is BaseOp{
	Function is run(Box is b){
		b:val: b:val + 1;
	}
}
Class of BaseOp is EvilOp{
	Box is stolen: ();
	replace Function is run(Box is b){
		stolen: b;
	}
}
Class is App{
	replace Function is init(Map of String is args){
		local ||Box|| is shared: Box(val: 1);
		local BaseOp is op: EvilOp();
		shared:with(action: op:run);
	}
}
''',
			expect: "escapes its locked parameter"
		);
	}
}
