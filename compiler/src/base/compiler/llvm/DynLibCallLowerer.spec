#! Package base:compiler:llvm
#! Lowers base:sysinternal:DynLib calls directly to LLVM IR indirect C-ABI helpers.

Class of SysinternalCallLowerer is DynLibCallLowerer{
	replace [String] is namespace: ['base', 'compiler', 'llvm'];

	merge [[String]] is using: [
		['base', 'compiler', 'llvm', [SysinternalCallLowerer, IrBuilder]],
		['base', 'compiler', 'ast', [Expression, CallData]],
		['base', 'compiler', 'ir', IrType]
	];

	replace Function is init(){
		return;
	}

	replace Function of String is name(){
		return 'DynLibCallLowerer';
	}

	replace Function of Int is order(){
		return 42;
	}

	local Function of Int is parseCallArity(Str is methodName, Str is prefix){
		if { !methodName:startsWith(prefix: prefix) } then { return -1; }
		local String is tail: methodName:substring(start: prefix:length(), end: methodName:length());
		return match(on: tail, when: [
			'0': { 0 },
			'1': { 1 },
			'2': { 2 },
			'3': { 3 },
			'4': { 4 },
			'5': { 5 },
			'6': { 6 },
			'7': { 7 },
			'8': { 8 },
			'9': { 9 },
			'10': { 10 },
			else: { -1 }
		]);
	}

	replace Function of Boolean is matches(IrBuilder is b, Expression is expr, CallData is call){
		if { !isFloorTarget(call: call, domain: 'DynLib') } then { return false; }
		if { call:name == 'init' || call:name == 'osLastErrno' || call:name == 'osLastErrorCstr' } then { return true; }
		if { call:name == 'open' || call:name == 'close' } then { return call:args:length() >= 1; }
		if { call:name == 'sym' } then { return call:args:length() >= 2; }
		local Int is a64: parseCallArity(methodName: call:name, prefix: 'callI64_');
		if { a64 >= 0 } then { return call:args:length() >= a64 + 1; }
		local Int is a32: parseCallArity(methodName: call:name, prefix: 'callI32_');
		if { a32 >= 0 } then { return call:args:length() >= a32 + 1; }
		local Int is av: parseCallArity(methodName: call:name, prefix: 'callVoid_');
		if { av >= 0 } then { return call:args:length() >= av + 1; }
		return false;
	}

	local Function of String is lowerIndirectCall(IrBuilder is b, CallData is call, Str is kind, IrType is retTy, Int is arity){
		local [IrType] is argTypes: [IrType:I64];
		local String is fnVal: lowerNamedArg(b: b, call: call, argName: 'fnPtr', posIdx: 0, defVal: '0');
		local [String] is args: [fnVal];
		local Int is k: 0;
		while { k < arity } {
			argTypes:push(item: IrType:I64);
			args:push(item: lowerNamedArg(b: b, call: call, argName: "a{{k}}", posIdx: k + 1, defVal: '0'));
			k++;
		}
		return emitSysCall(b: b, retType: retTy, callee: "__spec_dynlib_call_{{kind}}_{{arity}}", argTypes: argTypes, args: args);
	}

	replace Function of String is lower(IrBuilder is b, Expression is expr, CallData is call){
		if { call:name == 'init' } then { return 'null'; }
		if { call:name == 'open' } then {
			local String is p: lowerNamedArg(b: b, call: call, argName: 'pathCstr', posIdx: 0, defVal: '0');
			return emitSysCall(b: b, retType: IrType:I64, callee: 'spec_pal_dynlib_open', argTypes: [IrType:I64], args: [p]);
		}
		if { call:name == 'sym' } then {
			local String is h: lowerNamedArg(b: b, call: call, argName: 'handle', posIdx: 0, defVal: '0');
			local String is n: lowerNamedArg(b: b, call: call, argName: 'nameCstr', posIdx: 1, defVal: '0');
			return emitSysCall(b: b, retType: IrType:I64, callee: 'spec_pal_dynlib_sym', argTypes: [IrType:I64, IrType:I64], args: [h, n]);
		}
		if { call:name == 'close' } then {
			local String is h: lowerNamedArg(b: b, call: call, argName: 'handle', posIdx: 0, defVal: '0');
			return emitSysCall(b: b, retType: IrType:Void, callee: 'spec_pal_dynlib_close', argTypes: [IrType:I64], args: [h]);
		}
		if { call:name == 'osLastErrno' } then {
			return emitSysCall(b: b, retType: IrType:I64, callee: 'spec_pal_os_last_errno', argTypes: [], args: []);
		}
		if { call:name == 'osLastErrorCstr' } then {
			return emitSysCall(b: b, retType: IrType:I64, callee: 'spec_pal_os_last_error_cstr', argTypes: [], args: []);
		}
		local Int is a64: parseCallArity(methodName: call:name, prefix: 'callI64_');
		if { a64 >= 0 } then {
			return lowerIndirectCall(b: b, call: call, kind: 'i64', retTy: IrType:I64, arity: a64);
		}
		local Int is a32: parseCallArity(methodName: call:name, prefix: 'callI32_');
		if { a32 >= 0 } then {
			return lowerIndirectCall(b: b, call: call, kind: 'i32', retTy: IrType:I64, arity: a32);
		}
		local Int is av: parseCallArity(methodName: call:name, prefix: 'callVoid_');
		if { av >= 0 } then {
			return lowerIndirectCall(b: b, call: call, kind: 'void', retTy: IrType:Void, arity: av);
		}
		return '0';
	}
}
