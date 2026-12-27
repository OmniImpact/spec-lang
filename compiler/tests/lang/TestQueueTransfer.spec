#! Package testqueuetransfer
#! SpecUnit tests for Phase 3 generalized single-transfer move checking (`>>T<<:transfer`).

Class of SpecUnitTest is TestQueueTransfer{
	replace [String] is namespace: ['testqueuetransfer'];

	merge [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope, as Assert()]]
	];

	replace [Str] is testGroup: ['lang', 'concurrency'];
	replace TestScope is testScope: TestScope:SURFACE;

	Function is testTransferMovesAndAllowsReassignment(){
		local >>TransferBox<< is q: ();
		local TransferBox is b: (val: 42);
		q:transfer(item: b);
		b: TransferBox(val: 99);
		Assert:areEqualInt(99, b:val);
		local TransferBox is out: q:pop(default: TransferBox(val: 0));
		Assert:areEqualInt(42, out:val);
	}

	Function is testUseAfterQueueTransferRejected(){
		local String is src: '''
Class is Box{
	Int is val: 0;
}
Class is App{
	replace Function is init(){
		local >>Box<< is q: ();
		local Box is b: (val: 7);
		q:transfer(item: b);
		local Int is x: b:val;
	}
}
''';
		Assert:compilerRejects(source: src, expect: "Use of moved variable 'b' (ownership was transferred to 'SyncQueue:transfer'");
	}

	Function is testMutableFieldQueueTransferRejected(){
		local String is src: '''
Class is Box{
	Int is val: 0;
}
Class is App{
	Box is shared: ();
	replace Function is init(){
		local >>Box<< is q: ();
		q:transfer(item: shared);
	}
}
''';
		Assert:compilerRejects(source: src, expect: "Cannot transfer mutable field 'shared' into 'SyncQueue:transfer'");
	}
}

Class is TransferBox{
	replace [String] is namespace: ['testqueuetransfer'];

	Int is val: 0;
}
