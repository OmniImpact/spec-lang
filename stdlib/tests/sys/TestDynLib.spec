#! specunit: suite
#! Tests base:sys:DynLib dynamic library loading, indirect C-ABI calls, unified OS errors, and CStructBuf.

Class of SpecUnitTest is TestDynLib{
	replace [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope]],
		['specunit', as Assert()],
		['base', 'core', SpecError],
		['base', 'sys', [CStructBuf, as Control(), as DynLib(), as Mem(), as Process()]]
	];

	replace [Str] is testGroup: ['stdlib', 'sys', 'dynlib'];
	replace TestScope is testScope: TestScope:SURFACE;

	Function is testDynLibOpenSymCallAndClose(){
		if { Process:osName() != 'linux' } then { return; }
		local Int is lib: DynLib:open(path: 'libc.so.6');
		Assert:isTrue(condition: lib != 0);
		local Int is fnStrlen: DynLib:sym(handle: lib, name: 'strlen');
		local Int is fnAbs: DynLib:sym(handle: lib, name: 'abs');
		Assert:isTrue(condition: fnStrlen != 0);
		Assert:isTrue(condition: fnAbs != 0);

		local Int is sPtr: CStructBuf:allocCStr(s: 'hello spec');
		local Int is len: DynLib:callI64_1(fnPtr: fnStrlen, a0: sPtr);
		Mem:free(ptr: sPtr);
		Assert:areEqualInt(expected: 10, actual: len);

		local Int is absVal: DynLib:callI32_1(fnPtr: fnAbs, a0: -42);
		Assert:areEqualInt(expected: 42, actual: absVal);

		DynLib:close(handle: lib);
	}

	Function is testDynLibMissingErrorCaptured(){
		local Int is bad: DynLib:open(path: 'libspec_definitely_does_not_exist_12345.so');
		Assert:areEqualInt(expected: 0, actual: bad);
		Assert:isTrue(condition: DynLib:osLastError():length() > 0);
	}

	Function is testCStructBufReadWriteAndFloat32(){
		local CStructBuf is buf: (bytes: 32);
		Assert:isTrue(condition: buf:addr() != 0);
		buf:setI64(offset: 0, val: 1234567890123);
		buf:setI32(offset: 8, val: -77);
		buf:setF32(offset: 12, val: 1.5);
		buf:setF32(offset: 16, val: -0.25);
		buf:setF64(offset: 24, val: 3.14159);

		Assert:areEqualInt(expected: 1234567890123, actual: buf:getI64(offset: 0));
		Assert:areEqualInt(expected: -77, actual: buf:getS32(offset: 8));
		# IEEE-754 f32: 1.5 = 0x3FC00000 (1069547520), -0.25 = 0xBE800000 (3196059648)
		Assert:areEqualInt(expected: 1069547520, actual: buf:getU32(offset: 12));
		Assert:areEqualInt(expected: 3196059648, actual: buf:getU32(offset: 16));
		Assert:areClose(expected: 3.14159, actual: buf:getF64(offset: 24), tolerance: 0.00001);
		buf:free();
		# Double-free must be a safe idempotent no-op.
		buf:free();
		Assert:isFalse(condition: buf:isValid());
		Assert:areEqualInt(expected: 0, actual: buf:size());
	}

	Function is testCStructBufBoundsAndFromCStr(){
		local CStructBuf is cstr: CStructBuf:fromCStr(s: 'spec');
		Assert:isTrue(condition: cstr:isValid());
		Assert:areEqualInt(expected: 5, actual: cstr:size());
		Assert:areEqualInt(expected: 115, actual: cstr:getByte(offset: 0));
		Assert:areEqualInt(expected: 0, actual: cstr:getByte(offset: 4));

		local Boolean is caughtOob: false;
		try {
			cstr:getI64(offset: 0);
		} guard { (SpecError is e)
			caughtOob: e:kind == 'BoundsError';
		}
		Assert:isTrue(condition: caughtOob);

		local Boolean is caughtAfterFree: false;
		cstr:free();
		try {
			cstr:getByte(offset: 0);
		} guard { (SpecError is e)
			caughtAfterFree: e:kind == 'BoundsError';
		}
		Assert:isTrue(condition: caughtAfterFree);
	}

	Function is testDynLibRequireSymRaisesOnMissing(){
		if { Process:osName() != 'linux' } then { return; }
		local Int is lib: DynLib:open(path: 'libc.so.6');
		Assert:isTrue(condition: lib != 0);
		local Int is fnAbs: DynLib:requireSym(handle: lib, name: 'abs');
		Assert:isTrue(condition: fnAbs != 0);

		local Boolean is caught: false;
		local String is desc: '';
		try {
			DynLib:requireSym(handle: lib, name: 'spec_nonexistent_sym_xyz_999');
		} guard { (SpecError is e)
			caught: e:kind == 'DynLibError';
			desc: e:description;
		}
		DynLib:close(handle: lib);
		Assert:isTrue(condition: caught);
		Assert:isTrue(condition: desc:contains(needle: 'spec_nonexistent_sym_xyz_999'));
	}
}
