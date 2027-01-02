#! Package base:plugin:specnative
#! Computes per-block loop nesting depth (via back-edge intervals), cold-block
#! flags (IR `isCold` or noreturn panic calls), and leaf-function classification.

Class of INativePass is NativeLoopAndColdPass{
	replace [String] is namespace: ['base', 'plugin', 'specnative'];

	merge [[String]] is using: [
		['base', 'compiler', 'ir', [IrBlock, IrFunction, IrInst, IrType, RuntimeSymbols]],
		['base', 'plugin', 'specnative', [INativePass, NativeFnPlan]],
		['base', 'struct', [Array, Map]]
	];

	Map of Boolean is noReturnFns: Map();

	replace Function of String is name(){
		return 'native-loop-cold';
	}

	replace Function of Int is order(){
		return 10;
	}

	local Function of String is stripAt(String is sym){
		if { sym:startsWith(prefix: '@') } then {
			return sym:substring(start: 1, end: sym:length());
		}
		return sym;
	}

	## True when [bareCallee] is lowered inline without emitting an x86-64 `call` instruction.
	held Function of Boolean is isInlinedZeroCallIntrinsic(String is bareCallee, Int is argc){
		if { argc == 0 && (bareCallee == 'spec_pool_frame' || bareCallee == '__spec_mem_is_multithreaded') } then {
			return true;
		}
		if { argc == 1 && (bareCallee == '__spec_mem_obj_to_addr' || bareCallee == '__spec_mem_addr_to_obj' || bareCallee == '__spec_mem_check_ptr' || bareCallee == '__spec_mem_check_ptr_nz' || bareCallee == 'sqrt' || bareCallee == 'fabs') } then {
			return true;
		}
		if { argc == 2 && (bareCallee == '__spec_mem_load_i64' || bareCallee == '__spec_mem_load_ptr' || bareCallee == '__spec_mem_load_byte' || bareCallee == '__spec_mem_load_u32' || bareCallee == '__spec_mem_load_i32' || bareCallee == '__spec_mem_load_s32' || bareCallee == 'fmin' || bareCallee == 'fmax') } then {
			return true;
		}
		if { argc == 3 && (bareCallee == '__spec_mem_store_i64' || bareCallee == '__spec_mem_store_ptr' || bareCallee == '__spec_mem_store_byte' || bareCallee == '__spec_mem_store_i32') } then {
			return true;
		}
		return false;
	}

	local Function is markBackEdge(
		String is targetLabel,
		Int is srcIdx,
		Map of Int is labelToIdx,
		Array of Int is depths
	){
		if { !labelToIdx:has(key: targetLabel) } then { return; }
		local Int is dstIdx: labelToIdx:get(key: targetLabel, default: -1);
		if { dstIdx < 0 || dstIdx > srcIdx } then { return; }
		local Int is k: dstIdx;
		while { k <= srcIdx } {
			local Int is d: depths:get(index: k, default: 0) + 1;
			if { d > 4 } then { d: 4; }
			depths:set(index: k, item: d);
			k++;
		}
	}

	replace Function is runOnFunction(IrFunction is fn, NativeFnPlan is plan, Boolean is _debugMode){
		local Int is nb: fn:blocks:length();
		local Map of Int is labelToIdx: Map();
		plan:blockLoopDepths: Array();
		plan:blockIsCold: Array();
		times nb { (Int is bi)
			labelToIdx:set(key: fn:blocks:get(index: bi):label, value: bi);
			plan:blockLoopDepths:add(item: 0);
			plan:blockIsCold:add(item: false);
		}
		local Boolean is leaf: true;
		local Boolean is hasAnyCall: false;
		times nb { (Int is bi)
			local IrBlock is blk: fn:blocks:get(index: bi);
			local Boolean is cold: blk:isCold;
			times blk:insts:length() { (Int is ii)
				match blk:insts:get(index: ii) when [
					IrInst:Br: local Function(String is target){
						markBackEdge(targetLabel: target, srcIdx: bi, labelToIdx: labelToIdx, depths: plan:blockLoopDepths);
					},
					IrInst:CondBr: local Function(String is _c, String is thenLabel, String is elseLabel){
						markBackEdge(targetLabel: thenLabel, srcIdx: bi, labelToIdx: labelToIdx, depths: plan:blockLoopDepths);
						markBackEdge(targetLabel: elseLabel, srcIdx: bi, labelToIdx: labelToIdx, depths: plan:blockLoopDepths);
					},
					IrInst:IrCall: local Function(String is _d, Boolean is _h, IrType is _r, String is callee, [IrType] is _at, [String] is args){
						local String is bare: stripAt(sym: callee);
						local Boolean is isTrap: RuntimeSymbols:isPanic(callee: bare) || noReturnFns:has(key: bare);
						if { isTrap } then {
							cold: true;
						}
						if { !NativeLoopAndColdPass:isInlinedZeroCallIntrinsic(bareCallee: bare, argc: args:length()) } then {
							hasAnyCall: true;
							if { !isTrap } then {
								leaf: false;
							}
						}
					},
					IrInst:IrCallVariadic: local Function(String is _d, Boolean is _h, IrType is _r, String is _c, [IrType] is _ft, [IrType] is _at, [String] is _args){
						leaf: false;
					},
					IrInst:IndirectCall: local Function(String is _d, Boolean is _h, IrType is _r, String is _fp, [IrType] is _at, [String] is _args){
						leaf: false;
					},
					IrInst:IndirectCallVariadic: local Function(String is _d, Boolean is _h, IrType is _r, String is _fp, [IrType] is _ft, [IrType] is _at, [String] is _args){
						leaf: false;
					},
					IrInst:IndirectCallAbi: local Function(String is _d, Boolean is _h, String is _ra, String is _ro, String is _fp, [String] is _aa, [String] is _args){
						leaf: false;
					},
					IrInst:AllocObj: local Function(String is _d, String is _s, String is _df){
						leaf: false;
					},
					IrInst:InitStackObj: local Function(String is _d, String is _s){
						leaf: false;
					},
					IrInst:Retain: local Function(String is _v){
						leaf: false;
					},
					IrInst:Release: local Function(String is _v){
						leaf: false;
					},
					IrInst:BinOp: local Function(String is _d, String is op, String is _l, String is _r, IrType is ty){
						if { op == '%' && (ty == IrType:F64 || ty == IrType:F32) } then {
							leaf: false;
						}
					},
					else: {}
				]
			}
			if { cold } then {
				plan:blockIsCold:set(index: bi, item: true);
			}
		}
		plan:isLeaf: leaf;
		plan:hasAnyCall: hasAnyCall || !leaf;
	}
}
