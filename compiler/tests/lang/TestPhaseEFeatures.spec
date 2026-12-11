#! specunit: suite

Class of SpecUnitTest is TestPhaseEFeatures {
	merge [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope, as Assert()]],
		['base', 'sys', 'thread', [ThreadScope, Task]],
		['base', 'sys', as Conditional()],
		['base', 'sys', as Loops()]
	];

	replace [Str] is testGroup: ['compiler', 'lang'];
	replace TestScope is testScope: TestScope:BEHAVIOR;

	Function is testDirectSingleTransferOwnership(){
		local >>Int<< is out: ();
		ThreadScope:open(
			body: { (ThreadScope is scope)
				local PhaseEBox is box: PhaseEBox(val: 10);
				box:add(n: 5);
				scope:spawn(task: {
					box:add(n: 27);
					out:push(item: box:val);
				});
			},
			onError: { (SpecError is err) return false; }
		);
		Assert:areEqualInt(42, out:pop(default: 0));
	}

	Function is testLoopLocalTransfer(){
		local >>Int<< is out: ();
		ThreadScope:open(
			body: { (ThreadScope is scope)
				times 4 { (Int is i)
					local PhaseEBox is item: PhaseEBox(val: i * 10);
					scope:spawn(task: {
						item:add(n: 1);
						out:push(item: item:val);
					});
				}
			},
			onError: { (SpecError is err) return false; }
		);
		local Int is total: 0;
		times 4 { (Int is _k)
			total: total + out:pop(default: 0);
		}
		Assert:areEqualInt(64, total);
	}

	Function is testReassignRestoresOwnership(){
		local >>Int<< is out: ();
		ThreadScope:open(
			body: { (ThreadScope is scope)
				local PhaseEBox is box: PhaseEBox(val: 10);
				scope:spawn(task: {
					box:add(n: 1);
					out:push(item: box:val);
				});
				box: PhaseEBox(val: 100);
				box:add(n: 2);
				scope:spawn(task: {
					out:push(item: box:val);
				});
			},
			onError: { (SpecError is err) return false; }
		);
		local Int is total: out:pop(default: 0) + out:pop(default: 0);
		Assert:areEqualInt(113, total);
	}

	Function is testBranchExclusiveMove(){
		local >>Int<< is out: ();
		local Boolean is takeSpawn: false;
		local Int is localResult: 0;
		ThreadScope:open(
			body: { (ThreadScope is scope)
				local PhaseEBox is box: PhaseEBox(val: 7);
				if { takeSpawn } then {
					scope:spawn(task: {
						box:add(n: 3);
						out:push(item: box:val);
					});
				} else {
					box:add(n: 5);
					localResult: box:val;
				}
			},
			onError: { (SpecError is err) return false; }
		);
		Assert:areEqualInt(12, localResult);
	}
}

Class is PhaseEBox{
	Int is val: 0;

	replace Function is init(Int is val: 0){
		:val: val;
	}

	Function is add(Int is n){
		:val: :val + n;
	}
}
