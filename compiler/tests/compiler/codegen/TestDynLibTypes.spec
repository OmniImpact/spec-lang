#! specunit: suite
#! Tests compile-time-typed indirect C-ABI calls in `base:sys:DynLib`
#! (`callI64`, `callI32`, `callU32`, `callI8`, `callU8`, `callF64`, `callF32`,
#! `callPtr`, `callVoid`) across mixed scalar and pointer signatures.

Class of SpecUnitTest is TestDynLibTypes{
	merge [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope, Assert]],
		['base', 'struct', Array],
		['base', 'sys', [CStructBuf, as DynLib(), as File(), as Mem(), as Process(), as Uri()]]
	];

	replace [Str] is testGroup: ['compiler', 'codegen', 'dynlib'];
	replace TestScope is testScope: TestScope:BEHAVIOR;

	Function is testMixedFloatAndIntArgs(){
		local Int is fnMixed: (DynLibTestTargets:mixF64) as Int;
		local Float is r: DynLib:callF64(fnMixed, 10 as Int32, 2.5, 4);
		Assert:isTrue(r > 16.49 && r < 16.51);

		local Int is fnF32: (DynLibTestTargets:addF32) as Int;
		local Float32 is f32: DynLib:callF32(fnF32, 1.25 as Float32, 2.75 as Float32);
		local Float is f64: f32 as Float;
		Assert:isTrue(f64 > 3.99 && f64 < 4.01);
	}

	Function is testSignedAndUnsignedReturnExtensions(){
		local Int is fnNeg32: (DynLibTestTargets:retNegOne32) as Int;
		Assert:areEqualInt(-1, DynLib:callI32(fnPtr: fnNeg32));
		Assert:areEqualInt(4294967295, DynLib:callU32(fnPtr: fnNeg32));

		local Int is fnNeg8: (DynLibTestTargets:retNegFive8) as Int;
		Assert:areEqualInt(-5, DynLib:callI8(fnPtr: fnNeg8));
		Assert:areEqualInt(251, DynLib:callU8(fnPtr: fnNeg8));
	}

	Function is testRawPtrAndVoidCalls(){
		local Int is buf: Mem:alloc(bytes: 8);
		Mem:storeI64(ptr: buf, byteOffset: 0, val: 0);

		local Int is fnWrite: (DynLibTestTargets:storeI32) as Int;
		DynLib:callVoid(fnWrite, buf as RawPtr, 12345 as Int32);
		Assert:areEqualInt(12345, Mem:loadS32(ptr: buf, byteOffset: 0));

		local Int is fnEcho: (DynLibTestTargets:echoPtr) as Int;
		local RawPtr is echoed: DynLib:callPtr(fnEcho, buf as RawPtr);
		Assert:areEqualInt(buf, echoed as Int);
		Mem:free(ptr: buf);
	}

	Function is testRejectsNonFlatArgAtCompileTime(){
		Assert:compilerRejects(
			source: '''
Class is BadDynLibCall{
	merge [[String]] is using: [
		['base', 'sys', as DynLib()]
	];
	replace Function is init(){
		DynLib:callI64(0, 'bad');
	}
}
''',
			expect: 'must be a flat C-ABI scalar or RawPtr'
		);
	}

	Function is testDebugModeNullFnPtrGuard(){
		local String is tmp: Uri:systemTempDir();
		local String is srcPath: "{{tmp}}/spec_dynlib_null_dbg_test.spec";
		local String is llPath: "{{tmp}}/spec_dynlib_null_dbg_test.ll";
		File:fileWrite(path: srcPath, content: '''
Class is NullDynLibDbg{
	merge [[String]] is using: [
		['base', 'sys', as DynLib()]
	];
	replace Function is init(){
		DynLib:callVoid(0);
	}
}
''');
		local Int is rc: Process:execute(command: 'bin/spec', args: Array(['--quiet', '--debug', '--emit-llvm', llPath, '-i', srcPath, '-s', 'stdlib/src']));
		Assert:areEqualInt(0, rc);
		local String is irText: File:fileRead(path: llPath, default: '');
		Assert:isTrue(irText:contains(needle: '@__spec_dynlib_check_fn'));
		File:fileRemove(path: srcPath);
		File:fileRemove(path: llPath);
	}

	Function is testVariadicCallIrAndRuntime(){
		if { Process:osName() != 'linux' } then { return; }
		local String is tmp: Uri:systemTempDir();
		local String is srcPath: "{{tmp}}/spec_dynlib_var_test.spec";
		local String is llPath: "{{tmp}}/spec_dynlib_var_test.ll";
		File:fileWrite(path: srcPath, content: '''
Class is VarDynLibTest{
	merge [[String]] is using: [
		['base', 'sys', as DynLib()]
	];
	replace Function is init(){
		DynLib:callVarI32(0, 2, 1 as Int32, 2, 3 as Int32);
	}
}
''');
		local Int is rc: Process:execute(command: 'bin/spec', args: Array(['--quiet', '--emit-llvm', llPath, '-i', srcPath, '-s', 'stdlib/src']));
		Assert:areEqualInt(0, rc);
		local String is irText: File:fileRead(path: llPath, default: '');
		Assert:isTrue(irText:contains(needle: 'call i32 (i32, i64, ...)'));
		File:fileRemove(path: srcPath);
		File:fileRemove(path: llPath);

		local Int is lib: DynLib:open(path: 'libc.so.6');
		Assert:isTrue(lib != 0);
		local Int is fnSnprintf: DynLib:requireSym(handle: lib, name: 'snprintf');
		local CStructBuf is out: (bytes: 64);
		local CStructBuf is fmt: CStructBuf:fromCStr(s: 'n=%d f=%.1f s=%s');
		local CStructBuf is word: CStructBuf:fromCStr(s: 'ok');
		local Int is n: DynLib:callVarI32(
			fnSnprintf, 3,
			out:addr() as RawPtr, 64, fmt:addr() as RawPtr,
			42 as Int32, 3.5 as Float32, word:addr() as RawPtr
		);
		DynLib:close(handle: lib);
		Assert:areEqualInt(15, n);
		local String is formatted: Mem:strFromBytes(srcAddr: out:addr(), len: n);
		Assert:areEqualString('n=42 f=3.5 s=ok', formatted);
	}
}

Class is DynLibTestTargets{
	replace [String] is namespace: ['test', 'sysabi'];

	merge [[String]] is using: [
		['base', 'sys', as Mem()]
	];

	held Function of Float is mixF64(Int32 is a, Float is b, Int is c){
		return (a as Float) + b + (c as Float);
	}

	held Function of Float32 is addF32(Float32 is a, Float32 is b){
		return a + b;
	}

	held Function of Int32 is retNegOne32(){
		return -1 as Int32;
	}

	held Function of Int8 is retNegFive8(){
		return -5 as Int8;
	}

	held Function is storeI32(RawPtr is p, Int32 is v){
		Mem:storeI32(ptr: p as Int, byteOffset: 0, val: v as Int);
	}

	held Function of RawPtr is echoPtr(RawPtr is p){
		return p;
	}
}
