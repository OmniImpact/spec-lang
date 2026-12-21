#! specunit: suite
#! Negative compile-time tests for `*:sysabi*` flat C-ABI subset enforcement.

Class of SpecUnitTest is TestNegativeSysAbi{
	replace [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope, as Assert()]]
	];

	replace [Str] is testGroup: ['lang', 'negative'];
	replace TestScope is testScope: TestScope:BEHAVIOR;

	Function is testRejectsStringParamInSysAbi(){
		Assert:compilerRejects(
			source: '''
Class is BadAbi{
	replace [String] is namespace: ['test', 'sysabi', 'c'];
	held Function of Int32 is badFn(String is s);
}
Class is App{
	replace Function is init(Map of String is args){}
}
''',
			expect: "must be a flat C-ABI scalar or RawPtr"
		);
	}

	Function is testRejectsArrayReturnInSysAbi(){
		Assert:compilerRejects(
			source: '''
Class is BadAbi{
	replace [String] is namespace: ['test', 'sysabi', 'c'];
	held Function of Array of Int is badRet();
}
Class is App{
	replace Function is init(Map of String is args){}
}
''',
			expect: "must be a flat C-ABI scalar, RawPtr, or Void"
		);
	}

	Function is testRejectsStringAllocInCallback(){
		Assert:compilerRejects(
			source: '''
Class is BadCb{
	replace [String] is namespace: ['test', 'sysabi', 'c'];
	held Function of Int32 is cb(Int32 is x){
		local String is s: 'nope';
		return x;
	}
}
Class is App{
	replace Function is init(Map of String is args){}
}
''',
			expect: "must be a flat scalar, RawPtr, or atomic scalar"
		);
	}

	Function is testRejectsArrayLitInCallback(){
		Assert:compilerRejects(
			source: '''
Class is BadCb{
	replace [String] is namespace: ['test', 'sysabi', 'c'];
	held Function of Int32 is cb(Int32 is x){
		local [Int] is xs: [1, 2];
		return x;
	}
}
Class is App{
	replace Function is init(Map of String is args){}
}
''',
			expect: "cannot allocate Array/List literals"
		);
	}

	Function is testRejectsRaiseErrorInCallback(){
		Assert:compilerRejects(
			source: '''
Class is BadCb{
	replace [String] is namespace: ['test', 'sysabi', 'c'];
	merge [[String]] is using: [
		['base', 'core', SpecError]
	];
	held Function of Int32 is cb(Int32 is x){
		raiseError(error: SpecError(kind: 'E', description: 'no'));
		return x;
	}
}
Class is App{
	replace Function is init(Map of String is args){}
}
''',
			expect: "cannot call non-flat method 'raiseError'"
		);
	}

	Function is testRejectsDynLibOpenInCallback(){
		Assert:compilerRejects(
			source: '''
Class is BadCb{
	replace [String] is namespace: ['test', 'sysabi', 'c'];
	merge [[String]] is using: [
		['base', 'sys', as DynLib()]
	];
	held Function of Int32 is cb(Int32 is x){
		DynLib:open(path: 'libc.so.6');
		return x;
	}
}
Class is App{
	replace Function is init(Map of String is args){}
}
''',
			expect: "cannot call non-flat method 'open'"
		);
	}
}
