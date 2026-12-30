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
		local Int is rc: Process:execute(command: 'bin/spec', args: Array(['--plugin', 'specobj', '--plugin', 'specstruct', '--quiet', '--debug', '--emit-llvm', llPath, '-i', srcPath, '-s', 'stdlib/src']));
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
		local Int is rc: Process:execute(command: 'bin/spec', args: Array(['--plugin', 'specobj', '--plugin', 'specstruct', '--quiet', '--emit-llvm', llPath, '-i', srcPath, '-s', 'stdlib/src']));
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

	Function is testStructByValueAllCategories(){
		if { Process:osName() != 'linux' } then { return; }
		local String is tmp: Uri:systemTempDir();
		local String is cPath: "{{tmp}}/spec_abi_struct_probe.c";
		local String is soPath: "{{tmp}}/libspec_abi_struct_probe.so";
		File:fileWrite(path: cPath, content: '''
typedef struct { double x; double y; } Pt;
typedef struct { double x; double y; double w; double h; } Rect;
typedef struct { int a; float b; int c; } Mixed12;
typedef struct { long long a; double b; } Mixed16;
typedef struct { long long v[6]; } Big48;

Rect rect_offset(Rect r, Pt d) {
	Rect out = { r.x + d.x, r.y + d.y, r.w, r.h };
	return out;
}
Mixed12 mixed12_scale(Mixed12 m, int k) {
	Mixed12 out = { m.a * k, m.b * (float)k, m.c + k };
	return out;
}
double mixed16_sum(Mixed16 m) {
	return (double)m.a + m.b;
}
Mixed16 mixed16_make(long long a, double b) {
	Mixed16 out = { a * 2, b + 0.5 };
	return out;
}
Big48 big48_add(Big48 a, long long delta) {
	Big48 out;
	for (int i = 0; i < 6; i++) out.v[i] = a.v[i] + delta;
	return out;
}
''');
		local Int is ccRc: Process:execute(command: 'clang', args: Array(['-O2', '-shared', '-fPIC', cPath, '-o', soPath]));
		Assert:areEqualInt(0, ccRc);

		local Int is lib: DynLib:open(path: soPath);
		Assert:isTrue(lib != 0);

		# 1. HFA / NSRect + NSPoint
		local Int is fnRectOff: DynLib:requireSym(handle: lib, name: 'rect_offset');
		local CStructBuf is rIn: (bytes: 32);
		rIn:setF64(offset: 0, val: 10.0);
		rIn:setF64(offset: 8, val: 20.0);
		rIn:setF64(offset: 16, val: 100.0);
		rIn:setF64(offset: 24, val: 50.0);
		local CStructBuf is ptIn: (bytes: 16);
		ptIn:setF64(offset: 0, val: 5.5);
		ptIn:setF64(offset: 8, val: -3.25);
		local CStructBuf is rOut: (bytes: 32);
		DynLib:callStruct(
			fnRectOff, rOut:addr(), 'f64,f64,f64,f64',
			DynLib:structVal(rIn:addr(), 'f64,f64,f64,f64'),
			DynLib:structVal(ptIn:addr(), 'f64,f64')
		);
		Assert:isTrue(rOut:getF64(offset: 0) > 15.49 && rOut:getF64(offset: 0) < 15.51);
		Assert:isTrue(rOut:getF64(offset: 8) > 16.74 && rOut:getF64(offset: 8) < 16.76);
		Assert:isTrue(rOut:getF64(offset: 16) > 99.99 && rOut:getF64(offset: 16) < 100.01);
		Assert:isTrue(rOut:getF64(offset: 24) > 49.99 && rOut:getF64(offset: 24) < 50.01);

		# 2. Mixed <=16B: {i32, f32, i32}
		local Int is fnM12: DynLib:requireSym(handle: lib, name: 'mixed12_scale');
		local CStructBuf is m12In: (bytes: 12);
		m12In:setI32(offset: 0, val: 7);
		m12In:setF32(offset: 4, val: 1.5);
		m12In:setI32(offset: 8, val: 10);
		local CStructBuf is m12Out: (bytes: 12);
		DynLib:callStruct(
			fnM12, m12Out:addr(), 'i32,f32,i32',
			DynLib:structVal(m12In:addr(), 'i32,f32,i32'),
			3 as Int32
		);
		Assert:areEqualInt(21, m12Out:getS32(offset: 0));
		# 4.5f in IEEE-754 f32 = 0x40900000 = 1083179008
		Assert:areEqualInt(1083179008, m12Out:getU32(offset: 4));
		Assert:areEqualInt(13, m12Out:getS32(offset: 8));

		# 3. Mixed <=16B: {i64, f64} passed to scalar-returning fn & returned from fn
		local Int is fnM16Sum: DynLib:requireSym(handle: lib, name: 'mixed16_sum');
		local Int is fnM16Make: DynLib:requireSym(handle: lib, name: 'mixed16_make');
		local CStructBuf is m16In: (bytes: 16);
		m16In:setI64(offset: 0, val: 40);
		m16In:setF64(offset: 8, val: 2.25);
		local Float is sum16: DynLib:callF64(fnM16Sum, DynLib:structVal(m16In:addr(), 'i64,f64'));
		Assert:isTrue(sum16 > 42.24 && sum16 < 42.26);
		local CStructBuf is m16Out: (bytes: 16);
		DynLib:callStruct(fnM16Make, m16Out:addr(), 'i64,f64', 11, 3.25);
		Assert:areEqualInt(22, m16Out:getI64(offset: 0));
		Assert:isTrue(m16Out:getF64(offset: 8) > 3.74 && m16Out:getF64(offset: 8) < 3.76);

		# 4. Large 48-byte struct via byVal + callSret
		local Int is fnBig48: DynLib:requireSym(handle: lib, name: 'big48_add');
		local CStructBuf is bIn: (bytes: 48);
		times 6 { (Int is i) bIn:setI64(offset: i * 8, val: (i + 1) * 10); }
		local CStructBuf is bOut: (bytes: 48);
		DynLib:callSret(fnBig48, bOut:addr(), 48, DynLib:byVal(bIn:addr(), 48), 5);
		times 6 { (Int is i)
			Assert:areEqualInt((i + 1) * 10 + 5, bOut:getI64(offset: i * 8));
		}

		DynLib:close(handle: lib);
		File:fileRemove(path: cPath);
		File:fileRemove(path: soPath);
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
