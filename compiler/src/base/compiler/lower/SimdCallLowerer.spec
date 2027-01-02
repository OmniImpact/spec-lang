#! Package base:compiler:lower
#! Lowers base:sysinternal:Simd calls to portable LLVM `<4 x double>` runtime helpers.

Class of SysinternalCallLowerer is SimdCallLowerer{
	replace [String] is namespace: ['base', 'compiler', 'lower'];

	merge [[String]] is using: [
		['base', 'compiler', 'lower', [SysinternalCallLowerer, IrBuilder]],
		['base', 'compiler', 'ast', [Expression, CallData]],
		['base', 'compiler', 'ir', IrType]
	];

	replace Function is init(){
		return;
	}

	replace Function of String is name(){
		return 'SimdCallLowerer';
	}

	replace Function of Int is order(){
		return 44;
	}

	replace Function of Boolean is matches(IrBuilder is b, Expression is expr, CallData is call){
		if { !isFloorTarget(call: call, domain: 'Simd') } then { return false; }
		local Int is argc: call:args:length();
		local Boolean is ok: false;
		match call:name when [
			'init': { ok: true; },
			['sum4']: { ok: argc >= 1; },
			['fill4', 'dot4', 'sqrt4', 'abs4', 'spanF64Sum']: { ok: argc >= 2; },
			['add4', 'sub4', 'mul4', 'scale4', 'min4', 'max4', 'fillSpanI32', 'blendSpanConstArgb', 'blitSpanSrcOver', 'spanF64Fill', 'spanF64Dot']: { ok: argc >= 3; },
			['fma4', 'axpy4', 'clamp4', 'blendSpanAlphaCov', 'spanF64Add', 'spanF64Sub', 'spanF64Mul', 'spanF64Scale']: { ok: argc >= 4; },
			['spanF64Axpy', 'spanF64Clamp']: { ok: argc >= 5; }
		]
		return ok;
	}

	local Function of String is lowerSpanF64(IrBuilder is b, CallData is call, String is nm){
		local String is res: '0';
		match nm when [
			'spanF64Fill': {
				local String is d: lowerNamedArg(b: b, call: call, argName: 'dst', posIdx: 0, defVal: '0');
				local String is c: lowerNamedArg(b: b, call: call, argName: 'count', posIdx: 1, defVal: '0');
				local String is v: lowerNamedArg(b: b, call: call, argName: 'val', posIdx: 2, defVal: '0.0');
				res: emitSysCall(
					b: b, retType: IrType:Void, callee: 'spec_simd_span_f64_fill',
					argTypes: [IrType:I64, IrType:I64, IrType:F64], args: [d, c, v]
				);
			},
			'spanF64Add': {
				local String is d: lowerNamedArg(b: b, call: call, argName: 'dst', posIdx: 0, defVal: '0');
				local String is a: lowerNamedArg(b: b, call: call, argName: 'a', posIdx: 1, defVal: '0');
				local String is bArg: lowerNamedArg(b: b, call: call, argName: 'b', posIdx: 2, defVal: '0');
				local String is c: lowerNamedArg(b: b, call: call, argName: 'count', posIdx: 3, defVal: '0');
				res: emitSysCall(
					b: b, retType: IrType:Void, callee: 'spec_simd_span_f64_add',
					argTypes: [IrType:I64, IrType:I64, IrType:I64, IrType:I64], args: [d, a, bArg, c]
				);
			},
			'spanF64Sub': {
				local String is d: lowerNamedArg(b: b, call: call, argName: 'dst', posIdx: 0, defVal: '0');
				local String is a: lowerNamedArg(b: b, call: call, argName: 'a', posIdx: 1, defVal: '0');
				local String is bArg: lowerNamedArg(b: b, call: call, argName: 'b', posIdx: 2, defVal: '0');
				local String is c: lowerNamedArg(b: b, call: call, argName: 'count', posIdx: 3, defVal: '0');
				res: emitSysCall(
					b: b, retType: IrType:Void, callee: 'spec_simd_span_f64_sub',
					argTypes: [IrType:I64, IrType:I64, IrType:I64, IrType:I64], args: [d, a, bArg, c]
				);
			},
			'spanF64Mul': {
				local String is d: lowerNamedArg(b: b, call: call, argName: 'dst', posIdx: 0, defVal: '0');
				local String is a: lowerNamedArg(b: b, call: call, argName: 'a', posIdx: 1, defVal: '0');
				local String is bArg: lowerNamedArg(b: b, call: call, argName: 'b', posIdx: 2, defVal: '0');
				local String is c: lowerNamedArg(b: b, call: call, argName: 'count', posIdx: 3, defVal: '0');
				res: emitSysCall(
					b: b, retType: IrType:Void, callee: 'spec_simd_span_f64_mul',
					argTypes: [IrType:I64, IrType:I64, IrType:I64, IrType:I64], args: [d, a, bArg, c]
				);
			},
			'spanF64Scale': {
				local String is d: lowerNamedArg(b: b, call: call, argName: 'dst', posIdx: 0, defVal: '0');
				local String is a: lowerNamedArg(b: b, call: call, argName: 'a', posIdx: 1, defVal: '0');
				local String is c: lowerNamedArg(b: b, call: call, argName: 'count', posIdx: 2, defVal: '0');
				local String is s: lowerNamedArg(b: b, call: call, argName: 'scalar', posIdx: 3, defVal: '0.0');
				res: emitSysCall(
					b: b, retType: IrType:Void, callee: 'spec_simd_span_f64_scale',
					argTypes: [IrType:I64, IrType:I64, IrType:I64, IrType:F64], args: [d, a, c, s]
				);
			},
			'spanF64Axpy': {
				local String is d: lowerNamedArg(b: b, call: call, argName: 'dst', posIdx: 0, defVal: '0');
				local String is a: lowerNamedArg(b: b, call: call, argName: 'a', posIdx: 1, defVal: '0');
				local String is bArg: lowerNamedArg(b: b, call: call, argName: 'b', posIdx: 2, defVal: '0');
				local String is c: lowerNamedArg(b: b, call: call, argName: 'count', posIdx: 3, defVal: '0');
				local String is s: lowerNamedArg(b: b, call: call, argName: 'scalar', posIdx: 4, defVal: '0.0');
				res: emitSysCall(
					b: b, retType: IrType:Void, callee: 'spec_simd_span_f64_axpy',
					argTypes: [IrType:I64, IrType:I64, IrType:I64, IrType:I64, IrType:F64], args: [d, a, bArg, c, s]
				);
			},
			'spanF64Clamp': {
				local String is d: lowerNamedArg(b: b, call: call, argName: 'dst', posIdx: 0, defVal: '0');
				local String is a: lowerNamedArg(b: b, call: call, argName: 'a', posIdx: 1, defVal: '0');
				local String is c: lowerNamedArg(b: b, call: call, argName: 'count', posIdx: 2, defVal: '0');
				local String is lo: lowerNamedArg(b: b, call: call, argName: 'lo', posIdx: 3, defVal: '0.0');
				local String is hi: lowerNamedArg(b: b, call: call, argName: 'hi', posIdx: 4, defVal: '1.0');
				res: emitSysCall(
					b: b, retType: IrType:Void, callee: 'spec_simd_span_f64_clamp',
					argTypes: [IrType:I64, IrType:I64, IrType:I64, IrType:F64, IrType:F64], args: [d, a, c, lo, hi]
				);
			},
			'spanF64Sum': {
				local String is a: lowerNamedArg(b: b, call: call, argName: 'a', posIdx: 0, defVal: '0');
				local String is c: lowerNamedArg(b: b, call: call, argName: 'count', posIdx: 1, defVal: '0');
				res: emitSysCall(b: b, retType: IrType:F64, callee: 'spec_simd_span_f64_sum', argTypes: [IrType:I64, IrType:I64], args: [a, c]);
			},
			'spanF64Dot': {
				local String is a: lowerNamedArg(b: b, call: call, argName: 'a', posIdx: 0, defVal: '0');
				local String is bArg: lowerNamedArg(b: b, call: call, argName: 'b', posIdx: 1, defVal: '0');
				local String is c: lowerNamedArg(b: b, call: call, argName: 'count', posIdx: 2, defVal: '0');
				res: emitSysCall(b: b, retType: IrType:F64, callee: 'spec_simd_span_f64_dot', argTypes: [IrType:I64, IrType:I64, IrType:I64], args: [a, bArg, c]);
			}
		]
		return res;
	}

	replace Function of String is lower(IrBuilder is b, Expression is expr, CallData is call){
		local String is nm: call:name;
		if { nm:startsWith(prefix: 'spanF64') } then {
			return lowerSpanF64(b: b, call: call, nm: nm);
		}
		local String is res: '0';
		match nm when [
			'init': { res: 'null'; },
			'fill4': {
				local String is d: lowerNamedArg(b: b, call: call, argName: 'dst', posIdx: 0, defVal: '0');
				local String is v: lowerNamedArg(b: b, call: call, argName: 'val', posIdx: 1, defVal: '0.0');
				res: emitSysCall(b: b, retType: IrType:Void, callee: 'spec_simd_fill4', argTypes: [IrType:I64, IrType:F64], args: [d, v]);
			},
			'add4': {
				local String is d: lowerNamedArg(b: b, call: call, argName: 'dst', posIdx: 0, defVal: '0');
				local String is a: lowerNamedArg(b: b, call: call, argName: 'a', posIdx: 1, defVal: '0');
				local String is bArg: lowerNamedArg(b: b, call: call, argName: 'b', posIdx: 2, defVal: '0');
				res: emitSysCall(b: b, retType: IrType:Void, callee: 'spec_simd_add4', argTypes: [IrType:I64, IrType:I64, IrType:I64], args: [d, a, bArg]);
			},
			'sub4': {
				local String is d: lowerNamedArg(b: b, call: call, argName: 'dst', posIdx: 0, defVal: '0');
				local String is a: lowerNamedArg(b: b, call: call, argName: 'a', posIdx: 1, defVal: '0');
				local String is bArg: lowerNamedArg(b: b, call: call, argName: 'b', posIdx: 2, defVal: '0');
				res: emitSysCall(b: b, retType: IrType:Void, callee: 'spec_simd_sub4', argTypes: [IrType:I64, IrType:I64, IrType:I64], args: [d, a, bArg]);
			},
			'mul4': {
				local String is d: lowerNamedArg(b: b, call: call, argName: 'dst', posIdx: 0, defVal: '0');
				local String is a: lowerNamedArg(b: b, call: call, argName: 'a', posIdx: 1, defVal: '0');
				local String is bArg: lowerNamedArg(b: b, call: call, argName: 'b', posIdx: 2, defVal: '0');
				res: emitSysCall(b: b, retType: IrType:Void, callee: 'spec_simd_mul4', argTypes: [IrType:I64, IrType:I64, IrType:I64], args: [d, a, bArg]);
			},
			'scale4': {
				local String is d: lowerNamedArg(b: b, call: call, argName: 'dst', posIdx: 0, defVal: '0');
				local String is a: lowerNamedArg(b: b, call: call, argName: 'a', posIdx: 1, defVal: '0');
				local String is s: lowerNamedArg(b: b, call: call, argName: 'scalar', posIdx: 2, defVal: '0.0');
				res: emitSysCall(b: b, retType: IrType:Void, callee: 'spec_simd_scale4', argTypes: [IrType:I64, IrType:I64, IrType:F64], args: [d, a, s]);
			},
			'fma4': {
				local String is d: lowerNamedArg(b: b, call: call, argName: 'dst', posIdx: 0, defVal: '0');
				local String is a: lowerNamedArg(b: b, call: call, argName: 'a', posIdx: 1, defVal: '0');
				local String is bArg: lowerNamedArg(b: b, call: call, argName: 'b', posIdx: 2, defVal: '0');
				local String is c: lowerNamedArg(b: b, call: call, argName: 'c', posIdx: 3, defVal: '0');
				res: emitSysCall(b: b, retType: IrType:Void, callee: 'spec_simd_fma4', argTypes: [IrType:I64, IrType:I64, IrType:I64, IrType:I64], args: [d, a, bArg, c]);
			},
			'dot4': {
				local String is a: lowerNamedArg(b: b, call: call, argName: 'a', posIdx: 0, defVal: '0');
				local String is bArg: lowerNamedArg(b: b, call: call, argName: 'b', posIdx: 1, defVal: '0');
				res: emitSysCall(b: b, retType: IrType:F64, callee: 'spec_simd_dot4', argTypes: [IrType:I64, IrType:I64], args: [a, bArg]);
			},
			'clamp4': {
				local String is d: lowerNamedArg(b: b, call: call, argName: 'dst', posIdx: 0, defVal: '0');
				local String is a: lowerNamedArg(b: b, call: call, argName: 'a', posIdx: 1, defVal: '0');
				local String is lo: lowerNamedArg(b: b, call: call, argName: 'lo', posIdx: 2, defVal: '0.0');
				local String is hi: lowerNamedArg(b: b, call: call, argName: 'hi', posIdx: 3, defVal: '1.0');
				res: emitSysCall(b: b, retType: IrType:Void, callee: 'spec_simd_clamp4', argTypes: [IrType:I64, IrType:I64, IrType:F64, IrType:F64], args: [d, a, lo, hi]);
			},
			'axpy4': {
				local String is d: lowerNamedArg(b: b, call: call, argName: 'dst', posIdx: 0, defVal: '0');
				local String is a: lowerNamedArg(b: b, call: call, argName: 'a', posIdx: 1, defVal: '0');
				local String is s: lowerNamedArg(b: b, call: call, argName: 'scalar', posIdx: 2, defVal: '0.0');
				local String is c: lowerNamedArg(b: b, call: call, argName: 'c', posIdx: 3, defVal: '0');
				res: emitSysCall(b: b, retType: IrType:Void, callee: 'spec_simd_axpy4', argTypes: [IrType:I64, IrType:I64, IrType:F64, IrType:I64], args: [d, a, s, c]);
			},
			'sum4': {
				local String is a: lowerNamedArg(b: b, call: call, argName: 'a', posIdx: 0, defVal: '0');
				res: emitSysCall(b: b, retType: IrType:F64, callee: 'spec_simd_sum4', argTypes: [IrType:I64], args: [a]);
			},
			'sqrt4': {
				local String is d: lowerNamedArg(b: b, call: call, argName: 'dst', posIdx: 0, defVal: '0');
				local String is a: lowerNamedArg(b: b, call: call, argName: 'a', posIdx: 1, defVal: '0');
				res: emitSysCall(b: b, retType: IrType:Void, callee: 'spec_simd_sqrt4', argTypes: [IrType:I64, IrType:I64], args: [d, a]);
			},
			'abs4': {
				local String is d: lowerNamedArg(b: b, call: call, argName: 'dst', posIdx: 0, defVal: '0');
				local String is a: lowerNamedArg(b: b, call: call, argName: 'a', posIdx: 1, defVal: '0');
				res: emitSysCall(b: b, retType: IrType:Void, callee: 'spec_simd_abs4', argTypes: [IrType:I64, IrType:I64], args: [d, a]);
			},
			'min4': {
				local String is d: lowerNamedArg(b: b, call: call, argName: 'dst', posIdx: 0, defVal: '0');
				local String is a: lowerNamedArg(b: b, call: call, argName: 'a', posIdx: 1, defVal: '0');
				local String is bArg: lowerNamedArg(b: b, call: call, argName: 'b', posIdx: 2, defVal: '0');
				res: emitSysCall(b: b, retType: IrType:Void, callee: 'spec_simd_min4', argTypes: [IrType:I64, IrType:I64, IrType:I64], args: [d, a, bArg]);
			},
			'max4': {
				local String is d: lowerNamedArg(b: b, call: call, argName: 'dst', posIdx: 0, defVal: '0');
				local String is a: lowerNamedArg(b: b, call: call, argName: 'a', posIdx: 1, defVal: '0');
				local String is bArg: lowerNamedArg(b: b, call: call, argName: 'b', posIdx: 2, defVal: '0');
				res: emitSysCall(b: b, retType: IrType:Void, callee: 'spec_simd_max4', argTypes: [IrType:I64, IrType:I64, IrType:I64], args: [d, a, bArg]);
			},
			'fillSpanI32': {
				local String is d: lowerNamedArg(b: b, call: call, argName: 'dst', posIdx: 0, defVal: '0');
				local String is c: lowerNamedArg(b: b, call: call, argName: 'count', posIdx: 1, defVal: '0');
				local String is v: lowerNamedArg(b: b, call: call, argName: 'argb', posIdx: 2, defVal: '0');
				res: emitSysCall(b: b, retType: IrType:Void, callee: 'spec_simd_fill_span_i32', argTypes: [IrType:I64, IrType:I64, IrType:I64], args: [d, c, v]);
			},
			'blendSpanConstArgb': {
				local String is d: lowerNamedArg(b: b, call: call, argName: 'dst', posIdx: 0, defVal: '0');
				local String is c: lowerNamedArg(b: b, call: call, argName: 'count', posIdx: 1, defVal: '0');
				local String is v: lowerNamedArg(b: b, call: call, argName: 'argb', posIdx: 2, defVal: '0');
				res: emitSysCall(b: b, retType: IrType:Void, callee: 'spec_simd_blend_span_const_argb', argTypes: [IrType:I64, IrType:I64, IrType:I64], args: [d, c, v]);
			},
			'blendSpanAlphaCov': {
				local String is d: lowerNamedArg(b: b, call: call, argName: 'dst', posIdx: 0, defVal: '0');
				local String is cp: lowerNamedArg(b: b, call: call, argName: 'covPtr', posIdx: 1, defVal: '0');
				local String is c: lowerNamedArg(b: b, call: call, argName: 'count', posIdx: 2, defVal: '0');
				local String is v: lowerNamedArg(b: b, call: call, argName: 'argb', posIdx: 3, defVal: '0');
				res: emitSysCall(
					b: b, retType: IrType:Void, callee: 'spec_simd_blend_span_alpha_cov',
					argTypes: [IrType:I64, IrType:I64, IrType:I64, IrType:I64], args: [d, cp, c, v]
				);
			},
			'blitSpanSrcOver': {
				local String is d: lowerNamedArg(b: b, call: call, argName: 'dst', posIdx: 0, defVal: '0');
				local String is s: lowerNamedArg(b: b, call: call, argName: 'src', posIdx: 1, defVal: '0');
				local String is c: lowerNamedArg(b: b, call: call, argName: 'count', posIdx: 2, defVal: '0');
				res: emitSysCall(b: b, retType: IrType:Void, callee: 'spec_simd_blit_span_src_over', argTypes: [IrType:I64, IrType:I64, IrType:I64], args: [d, s, c]);
			}
		]
		return res;
	}
}
