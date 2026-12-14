#! Package base:compiler:opt
#! Constant-folding pass over basic blocks for integer BinOp and Cmp.

Class of SpecOptimizer is ConstantFoldPass{
	replace [String] is namespace: ['base', 'compiler', 'opt'];

	merge [[String]] is using: [
		['base', 'compiler', 'opt', SpecOptimizer],
		['base', 'compiler', 'ir', [IrModule, IrFunction, IrBlock, IrInst, IrType, RuntimeSymbols]],
		['base', 'struct', Map],
		['base', 'sys', 'thread', ThreadScope]
	];

	Boolean is foldSimdTrue: false;

	replace Function is init(){
		return;
	}

	replace Function of String is name(){
		return 'constant-fold';
	}

	replace Function of Int is order(){
		return 10;
	}

	replace Function is runOnModuleScoped(IrModule is mod, ThreadScope is scope, Int is threads: 1){
		runParallelFunctions(mod: mod, scope: scope, threads: threads);
	}

	replace Function is runOnFunction(IrFunction is fn){
		local Int is bi: 0;
		while { bi < fn:blocks:length() } {
			local IrBlock is blk: fn:blocks:get(index: bi);
			foldBlock(blk: blk);
			bi++;
		}
	}

	local Function is foldBlock(IrBlock is blk){
		local Map of Int is intConsts: Map();
		local Map of Boolean is hasIntConst: Map();
		local [IrInst] is out: [];

		local Int is ii: 0;
		while { ii < blk:insts:length() } {
			local IrInst is inst: blk:insts:get(index: ii);
			local IrInst is nextInst: match(on: inst, when: [
				IrInst:ConstInt: local Function of IrInst(String is dst, Int is value){
					intConsts:set(key: dst, value: value);
					hasIntConst:set(key: dst, value: true);
					return inst;
				},
				IrInst:IrCall: local Function of IrInst(String is dst, Boolean is hasDst, IrType is retType, String is callee, [IrType] is argTypes, [String] is args){
					if { foldSimdTrue && hasDst && callee == RuntimeSymbols:PAL_CPU_HAS_SIMD } then {
						intConsts:set(key: dst, value: 1);
						hasIntConst:set(key: dst, value: true);
						return IrInst:ConstInt(dst: dst, value: 1);
					}
					return inst;
				},
				IrInst:BinOp: local Function of IrInst(String is dst, String is op, String is lhs, String is rhs, IrType is ty){
					if { hasIntConst:get(key: lhs, default: false) && hasIntConst:get(key: rhs, default: false) } then {
						local Int is a: intConsts:get(key: lhs, default: 0);
						local Int is b: intConsts:get(key: rhs, default: 0);
						local Boolean is folded: true;
						local Int is res: 0;
						if { op == '+' } then { res: a + b; } else {
							if { op == '-' } then { res: a - b; } else {
								if { op == '*' } then { res: a * b; } else {
									if { op == '/' && b != 0 } then { res: a / b; } else {
										if { op == '%' && b != 0 } then { res: a % b; } else {
											if { op == '&' } then { res: a & b; } else {
												if { op == '|' } then { res: a | b; } else {
													if { op == '^' } then { res: a ^ b; } else {
														folded: false;
													}
												}
											}
										}
									}
								}
							}
						}
						if { folded } then {
							intConsts:set(key: dst, value: res);
							hasIntConst:set(key: dst, value: true);
							return IrInst:ConstInt(dst: dst, value: res);
						}
					}
					return inst;
				},
				IrInst:Cmp: local Function of IrInst(String is dst, String is op, String is lhs, String is rhs, IrType is ty){
					if { hasIntConst:get(key: lhs, default: false) && hasIntConst:get(key: rhs, default: false) } then {
						local Int is a: intConsts:get(key: lhs, default: 0);
						local Int is b: intConsts:get(key: rhs, default: 0);
						local Boolean is folded: true;
						local Boolean is res: false;
						if { op == '==' } then { res: a == b; } else {
							if { op == '!=' } then { res: a != b; } else {
								if { op == '<' } then { res: a < b; } else {
									if { op == '<=' } then { res: a <= b; } else {
										if { op == '>' } then { res: a > b; } else {
											if { op == '>=' } then { res: a >= b; } else {
												folded: false;
											}
										}
									}
								}
							}
						}
						if { folded } then {
							return IrInst:ConstBool(dst: dst, value: res);
						}
					}
					return inst;
				}
			], default: {
				return inst;
			});
			out:push(item: nextInst);
			ii++;
		}
		blk:insts: out;
	}
}
