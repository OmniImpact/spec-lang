#! specunit: suite
#! Tests for flat C-ABI interop (`*:sysabi*` packages): direct extern calls,
#! zero-ARC flat C callbacks passed to libc `qsort`, atomic updates inside
#! C callbacks, and OS-gated `*:sysabi:{windows,macos,linux}` dead-branch elision.

Class of SpecUnitTest is TestSysAbi{
	merge [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope, Assert]],
		['base', 'struct', Array],
		['base', 'sys', [CallbackRegistry, CStructBuf, as DynLib(), as Mem(), as Process()]]
	];

	replace [Str] is testGroup: ['lang', 'sysabi'];
	replace TestScope is testScope: TestScope:BEHAVIOR;

	Function is testExternLibCCalls(){
		local Int32 is a: SysAbiLibC:abs(x: -42 as Int32);
		Assert:areEqualInt(42, a as Int);

		local Int is bufA: Mem:alloc(bytes: 8);
		local Int is bufB: Mem:alloc(bytes: 8);
		Mem:storeI64(ptr: bufA, byteOffset: 0, val: 123456);
		Mem:storeI64(ptr: bufB, byteOffset: 0, val: 123456);
		local Int32 is eq: SysAbiLibC:memcmp(n: 8, b: bufB as RawPtr, a: bufA as RawPtr);
		Assert:areEqualInt(0, eq as Int);
		Mem:free(ptr: bufA);
		Mem:free(ptr: bufB);
	}

	Function is testFlatCallbackWithQsort(){
		SysAbiCallbacks:callCount:set(value: 0);
		local Int is buf: Mem:alloc(bytes: 40);
		Mem:storeI64(ptr: buf, byteOffset: 0, val: 42);
		Mem:storeI64(ptr: buf, byteOffset: 8, val: -7);
		Mem:storeI64(ptr: buf, byteOffset: 16, val: 100);
		Mem:storeI64(ptr: buf, byteOffset: 24, val: 0);
		Mem:storeI64(ptr: buf, byteOffset: 32, val: 13);

		local RawPtr is cmpPtr: SysAbiCallbacks:cmpI64;
		SysAbiLibC:qsort(base: buf as RawPtr, nmemb: 5, size: 8, compar: cmpPtr);

		Assert:areEqualInt(-7, Mem:loadI64(ptr: buf, byteOffset: 0));
		Assert:areEqualInt(0, Mem:loadI64(ptr: buf, byteOffset: 8));
		Assert:areEqualInt(13, Mem:loadI64(ptr: buf, byteOffset: 16));
		Assert:areEqualInt(42, Mem:loadI64(ptr: buf, byteOffset: 24));
		Assert:areEqualInt(100, Mem:loadI64(ptr: buf, byteOffset: 32));
		Assert:isTrue(SysAbiCallbacks:callCount:get() >= 4);
		Mem:free(ptr: buf);
	}

	Function is testFlatCallbackCallingDynLib(){
		SysAbiCallbacks:helperFn:set(value: (SysAbiCallbacks:cmpHelper) as Int);
		local Int is buf: Mem:alloc(bytes: 24);
		Mem:storeI64(ptr: buf, byteOffset: 0, val: 30);
		Mem:storeI64(ptr: buf, byteOffset: 8, val: 10);
		Mem:storeI64(ptr: buf, byteOffset: 16, val: 20);

		local RawPtr is cmpPtr: SysAbiCallbacks:cmpViaDynLib;
		SysAbiLibC:qsort(base: buf as RawPtr, nmemb: 3, size: 8, compar: cmpPtr);

		Assert:areEqualInt(10, Mem:loadI64(ptr: buf, byteOffset: 0));
		Assert:areEqualInt(20, Mem:loadI64(ptr: buf, byteOffset: 8));
		Assert:areEqualInt(30, Mem:loadI64(ptr: buf, byteOffset: 16));
		Mem:free(ptr: buf);
	}

	Function is testCallbackRegistryGenerationalHandles(){
		local Int is h1: CallbackRegistry:register(target: 'first');
		Assert:isTrue(h1 > 0);
		Assert:isTrue(CallbackRegistry:isValid(handle: h1));
		Assert:areEqualString('first', CallbackRegistry:get(handle: h1, default: '') as String);

		Assert:isTrue(CallbackRegistry:unregister(handle: h1));
		Assert:isFalse(CallbackRegistry:isValid(handle: h1));
		Assert:areEqualString('gone', CallbackRegistry:get(handle: h1, default: 'gone') as String);

		# Reusing the freed slot must produce a different generation, so h1 stays stale.
		local Int is h2: CallbackRegistry:register(target: 'second');
		Assert:isTrue(h2 > 0 && h2 != h1);
		Assert:isFalse(CallbackRegistry:isValid(handle: h1));
		Assert:areEqualString('stale', CallbackRegistry:get(handle: h1, default: 'stale') as String);
		Assert:areEqualString('second', CallbackRegistry:get(handle: h2, default: '') as String);
		Assert:isTrue(CallbackRegistry:unregister(handle: h2));
	}

	Function is testManagedCallbackForeignThreadAndErrorContainment(){
		if { Process:osName() != 'linux' } then { return; }
		# 1. Invoke managed callback from a foreign OS thread via pthread_create.
		local Int is h: CallbackRegistry:register(target: 'hello-from-foreign-thread');
		local Int is libc: DynLib:open(path: 'libc.so.6');
		Assert:isTrue(libc != 0);
		local Int is fnPthreadCreate: DynLib:requireSym(handle: libc, name: 'pthread_create');
		local Int is fnPthreadJoin: DynLib:requireSym(handle: libc, name: 'pthread_join');

		local CStructBuf is tidBuf: (bytes: 8);
		local CStructBuf is retBuf: (bytes: 8);
		local RawPtr is entryPtr: ManagedCallbacks:foreignEntry;
		local Int is rc: DynLib:callI32(fnPthreadCreate, tidBuf:addr() as RawPtr, 0 as RawPtr, entryPtr, h as RawPtr);
		Assert:areEqualInt(0, rc);
		local Int is tid: tidBuf:getI64(offset: 0);
		Assert:areEqualInt(0, DynLib:callI32(fnPthreadJoin, tid, retBuf:addr() as RawPtr));
		Assert:areEqualInt(25, retBuf:getI64(offset: 0));
		CallbackRegistry:unregister(handle: h);
		DynLib:close(handle: libc);

		# 2. Uncaught SpecError inside a managed callback must be contained (returns 0, no leaked error).
		local Int is boomFn: (ManagedCallbacks:alwaysThrows) as Int;
		local Int is boomRet: DynLib:callI32(boomFn, 7 as Int32);
		Assert:areEqualInt(0, boomRet);
	}

	Function is testOsGatedSysAbiElision(){
		local String is os: Process:osName();
		local Array of String is lines: Array([
			'Class is FakeOsElide{',
			"\treplace [[String]] is using: [['base', 'sys', [as Output(), as Process()]]];",
			"\treplace Function is init(){",
			"\t\tlocal Int32 is res: 7 as Int32;"
		]);
		local Array of String is declLines: Array();
		if { os != 'windows' } then {
			lines:add(item: "\t\tif { Process:osName() == 'windows' && false } then { res: SysAbiFakeWin:nonexistentWinOnlySymbol(x: 1 as Int32); }");
			declLines:add(item: 'Class is SysAbiFakeWin{');
			declLines:add(item: "\treplace [String] is namespace: ['test', 'sysabi', 'windows'];");
			declLines:add(item: "\theld [String] is linkLibs: ['nonexistent_win_only_lib_xyz'];");
			declLines:add(item: "\theld Function of Int32 is nonexistentWinOnlySymbol(Int32 is x);");
			declLines:add(item: '}');
		}
		if { os != 'macos' } then {
			lines:add(item: "\t\tif { Process:osName() == 'macos' && false } then { res: SysAbiFakeMac:nonexistentMacOnlySymbol(x: 2 as Int32); }");
			declLines:add(item: 'Class is SysAbiFakeMac{');
			declLines:add(item: "\treplace [String] is namespace: ['test', 'sysabi', 'macos'];");
			declLines:add(item: "\theld [String] is linkFrameworks: ['NonexistentMacOnlyFrameworkXyz'];");
			declLines:add(item: "\theld Function of Int32 is nonexistentMacOnlySymbol(Int32 is x);");
			declLines:add(item: '}');
		}
		if { os != 'linux' } then {
			lines:add(item: "\t\tif { Process:osName() == 'linux' && false } then { res: SysAbiFakeLin:nonexistentLinOnlySymbol(x: 3 as Int32); }");
			declLines:add(item: 'Class is SysAbiFakeLin{');
			declLines:add(item: "\treplace [String] is namespace: ['test', 'sysabi', 'linux'];");
			declLines:add(item: "\theld [String] is linkLibs: ['nonexistent_lin_only_lib_xyz'];");
			declLines:add(item: "\theld Function of Int32 is nonexistentLinOnlySymbol(Int32 is x);");
			declLines:add(item: '}');
		}
		lines:add(item: "\t\tOutput:line(res as String);");
		lines:add(item: "\t}");
		lines:add(item: '}');
		each declLines { (String is dl) lines:add(item: dl); }
		local String is joined: lines:join(separator: "\n");
		Assert:runSucceeds(source: "{{joined}}\n", expect: '7');
	}
}

Class is SysAbiLibC{
	replace [String] is namespace: ['test', 'sysabi', 'c'];

	held Function of Int32 is abs(Int32 is x);
	held Function of Int is strlen(RawPtr is s);
	held Function of Int32 is memcmp(RawPtr is a, RawPtr is b, Int is n);
	held Function is qsort(RawPtr is base, Int is nmemb, Int is size, RawPtr is compar);
}

Class is SysAbiCallbacks{
	replace [String] is namespace: ['test', 'sysabi', 'c'];

	merge [[String]] is using: [
		['base', 'sys', [as DynLib(), as Mem()]]
	];

	held |Int| is callCount: 0;
	held |Int| is helperFn: 0;

	held Function of Int32 is cmpHelper(Int is va, Int is vb){
		if { va < vb } then { return -1 as Int32; }
		if { va > vb } then { return 1 as Int32; }
		return 0 as Int32;
	}

	held Function of Int32 is cmpViaDynLib(RawPtr is a, RawPtr is b){
		local Int is va: Mem:loadI64(ptr: a as Int, byteOffset: 0);
		local Int is vb: Mem:loadI64(ptr: b as Int, byteOffset: 0);
		local Int is fn: SysAbiCallbacks:helperFn:get();
		local Int is r: DynLib:callI32(fn, va, vb);
		if { r < 0 } then { return -1 as Int32; }
		if { r > 0 } then { return 1 as Int32; }
		return 0 as Int32;
	}

	held Function of Int32 is cmpI64(RawPtr is a, RawPtr is b){
		SysAbiCallbacks:callCount:add(delta: 1);
		local Int is va: Mem:loadI64(ptr: a as Int, byteOffset: 0);
		local Int is vb: Mem:loadI64(ptr: b as Int, byteOffset: 0);
		if { va < vb } then { return -1 as Int32; }
		if { va > vb } then { return 1 as Int32; }
		return 0 as Int32;
	}
}

Class is ManagedCallbacks{
	replace [String] is namespace: ['test', 'sysabi', 'c'];

	merge [[String]] is using: [
		['base', 'core', SpecError],
		['base', 'sys', [CallbackRegistry, Control]]
	];

	held Boolean is managedCallbacks: true;

	held Function of RawPtr is foreignEntry(RawPtr is userData){
		local String is msg: CallbackRegistry:get(handle: userData as Int, default: '') as String;
		local String is copy: "{{msg}}";
		return copy:length() as RawPtr;
	}

	held Function of Int32 is alwaysThrows(Int32 is x){
		if { (x as Int) > 0 } then {
			Control():raiseError(error: SpecError(kind: 'ManagedCbErr', description: 'contained inside C boundary'));
		}
		return x;
	}
}
