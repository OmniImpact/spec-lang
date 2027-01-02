#! Package base:compiler:opt
#! Pattern-matched counted-loop lowering to arbitrary-length tiered SIMD span
#! kernels (`spec_simd_span_f64_*` and `spec_simd_fill_span_i32`), guarded by a
#! fast non-overlap check with fallback to the original scalar loop.

Class of SpecOptimizer is IrSimdLoopPass{
	replace [String] is namespace: ['base', 'compiler', 'opt'];

	merge [[String]] is using: [
		['base', 'compiler', 'opt', [SpecOptimizer, IrLoopInfo]],
		['base', 'compiler', 'opt', as IrLoopAnalysis()],
		['base', 'compiler', 'ir', [IrModule, IrFunction, IrBlock, IrInst, IrType]],
		['base', 'struct', Map],
		['base', 'sys', 'thread', ThreadScope]
	];

	local Int is maxSafeCount: 1073741824;

	replace Function is init(){
		return;
	}

	replace Function of String is name(){
		return 'ir-simd-loop';
	}

	replace Function of Int is order(){
		return 42;
	}

	replace Function is runOnModuleScoped(IrModule is mod, ThreadScope is scope, Int is threads: 1){
		runParallelFunctions(mod: mod, scope: scope, threads: threads);
	}

	local Function of String is stripAt(String is sym){
		if { sym:startsWith(prefix: '@') } then {
			return sym:substring(start: 1, end: sym:length());
		}
		return sym;
	}

	## Returns true if [reg] is defined outside [lp] (not in [loopDefs]).
	local Function of Boolean is isInv(String is reg, Map of Boolean is loopDefs){
		return reg != '' && !loopDefs:has(key: reg);
	}

	## Checks if preheader's last store to [ivSlot] is constant 0.
	local Function of Boolean is preheaderInitZero(IrBlock is pre, String is ivSlot, Map of Int is constInts){
		local Int is pi: pre:insts:length() - 1;
		while { pi >= 0 } {
			local Boolean is sawSlot: false;
			local Boolean is isZero: false;
			match pre:insts:get(index: pi) when [
				IrInst:Store: local Function(String is slot, String is val, IrType is ty){
					if { slot == ivSlot && ty == IrType:I64 } then {
						sawSlot: true;
						if { constInts:has(key: val) && constInts:get(key: val, default: -1) == 0 } then {
							isZero: true;
						}
					}
				},
				else: {}
			];
			if { sawSlot } then { return isZero; }
			pi--;
		}
		return false;
	}

	## Emits an overflow-safe unsigned non-overlap check between [dstPtr] and [srcPtr] over [bytesReg] bytes.
	## Branches to [okLabel] iff `dst == src || ((dst - src) u>= bytes && (src - dst) u>= bytes)`, else [fallbackLabel].
	local Function is emitOverlapGuard(
		IrFunction is fn,
		IrBlock is curBlk,
		String is pfx,
		String is dstPtr,
		String is srcPtr,
		String is bytesReg,
		String is okLabel,
		String is fallbackLabel
	){
		local String is eqR: "{{pfx}}_eq";
		local String is neLbl: "{{pfx}}_ne";
		curBlk:append(inst: IrInst:Cmp(dst: eqR, op: '==', lhs: dstPtr, rhs: srcPtr, ty: IrType:I64));
		curBlk:append(inst: IrInst:CondBr(cond: eqR, thenLabel: okLabel, elseLabel: neLbl));

		local IrBlock is neBlk: fn:addBlock(label: neLbl);
		local String is d1: "{{pfx}}_d1";
		local String is d2: "{{pfx}}_d2";
		local String is c1: "{{pfx}}_c1";
		local String is c2: "{{pfx}}_c2";
		local String is ok: "{{pfx}}_ok";
		neBlk:append(inst: IrInst:BinOp(dst: d1, op: '-', lhs: dstPtr, rhs: srcPtr, ty: IrType:I64));
		neBlk:append(inst: IrInst:BinOp(dst: d2, op: '-', lhs: srcPtr, rhs: dstPtr, ty: IrType:I64));
		neBlk:append(inst: IrInst:Cmp(dst: c1, op: 'u>=', lhs: d1, rhs: bytesReg, ty: IrType:I64));
		neBlk:append(inst: IrInst:Cmp(dst: c2, op: 'u>=', lhs: d2, rhs: bytesReg, ty: IrType:I64));
		neBlk:append(inst: IrInst:BinOp(dst: ok, op: '&', lhs: c1, rhs: c2, ty: IrType:I1));
		neBlk:append(inst: IrInst:CondBr(cond: ok, thenLabel: okLabel, elseLabel: fallbackLabel));
	}

	## Emits the guarded fast-path dispatch blocks and rewires [pre] -> guard -> fast / [hdrLabel].
	local Function is emitSimdDispatch(
		IrFunction is fn,
		IrBlock is pre,
		String is hdrLabel,
		String is exitLabel,
		String is ivSlot,
		String is countReg,
		String is kind,
		String is dstPtr,
		String is aPtr,
		String is bPtr,
		String is scalarVal,
		String is accSlot,
		Int is siteId
	){
		local String is pfx: "%simd{{siteId}}";
		local String is guardLbl: "simd_guard_{{siteId}}";
		local String is fastLbl: "simd_fast_{{siteId}}";
		local Int is preLast: pre:insts:length() - 1;
		pre:insts:set(index: preLast, item: IrInst:Br(target: guardLbl));

		local IrBlock is gBlk: fn:addBlock(label: guardLbl);
		local String is cZero: "{{pfx}}_z";
		local String is cMax: "{{pfx}}_max";
		local String is gt0: "{{pfx}}_gt0";
		local String is leMax: "{{pfx}}_lemax";
		local String is rngOk: "{{pfx}}_rng";
		local String is chkLbl: "simd_chk_{{siteId}}";
		gBlk:append(inst: IrInst:ConstInt(dst: cZero, value: 0));
		gBlk:append(inst: IrInst:ConstInt(dst: cMax, value: maxSafeCount));
		gBlk:append(inst: IrInst:Cmp(dst: gt0, op: '>', lhs: countReg, rhs: cZero, ty: IrType:I64));
		gBlk:append(inst: IrInst:Cmp(dst: leMax, op: '<=', lhs: countReg, rhs: cMax, ty: IrType:I64));
		gBlk:append(inst: IrInst:BinOp(dst: rngOk, op: '&', lhs: gt0, rhs: leMax, ty: IrType:I1));
		local Boolean is needsGuardA: kind == 'scale' || kind == 'add' || kind == 'sub' || kind == 'mul';
		local Boolean is needsGuardB: kind == 'add' || kind == 'sub' || kind == 'mul';
		gBlk:append(inst: IrInst:CondBr(cond: rngOk, thenLabel: if({ needsGuardA }, { chkLbl }, { fastLbl }), elseLabel: hdrLabel));

		if { needsGuardA } then {
			local IrBlock is chkBlk: fn:addBlock(label: chkLbl);
			local String is c3: "{{pfx}}_sh3";
			local String is bytesR: "{{pfx}}_bytes";
			chkBlk:append(inst: IrInst:ConstInt(dst: c3, value: 3));
			chkBlk:append(inst: IrInst:BinOp(dst: bytesR, op: '<<', lhs: countReg, rhs: c3, ty: IrType:I64));
			if { needsGuardB } then {
				local String is chkBLbl: "simd_chkb_{{siteId}}";
				emitOverlapGuard(
					fn: fn, curBlk: chkBlk, pfx: "{{pfx}}_ga",
					dstPtr: dstPtr, srcPtr: aPtr, bytesReg: bytesR,
					okLabel: chkBLbl, fallbackLabel: hdrLabel
				);
				local IrBlock is chkBBlk: fn:addBlock(label: chkBLbl);
				emitOverlapGuard(
					fn: fn, curBlk: chkBBlk, pfx: "{{pfx}}_gb",
					dstPtr: dstPtr, srcPtr: bPtr, bytesReg: bytesR,
					okLabel: fastLbl, fallbackLabel: hdrLabel
				);
			} else {
				emitOverlapGuard(
					fn: fn, curBlk: chkBlk, pfx: "{{pfx}}_ga",
					dstPtr: dstPtr, srcPtr: aPtr, bytesReg: bytesR,
					okLabel: fastLbl, fallbackLabel: hdrLabel
				);
			}
		}

		local IrBlock is fastBlk: fn:addBlock(label: fastLbl);
		if { kind == 'fill_f64' } then {
			fastBlk:append(inst: IrInst:IrCall(
				dst: '', hasDst: false, retType: IrType:Void, callee: 'spec_simd_span_f64_fill',
				argTypes: [IrType:I64, IrType:I64, IrType:F64], args: [dstPtr, countReg, scalarVal]
			));
		} else if { kind == 'fill_i32' } then {
			fastBlk:append(inst: IrInst:IrCall(
				dst: '', hasDst: false, retType: IrType:Void, callee: 'spec_simd_fill_span_i32',
				argTypes: [IrType:I64, IrType:I64, IrType:I64], args: [dstPtr, countReg, scalarVal]
			));
		} else if { kind == 'scale' } then {
			fastBlk:append(inst: IrInst:IrCall(
				dst: '', hasDst: false, retType: IrType:Void, callee: 'spec_simd_span_f64_scale',
				argTypes: [IrType:I64, IrType:I64, IrType:I64, IrType:F64], args: [dstPtr, aPtr, countReg, scalarVal]
			));
		} else if { kind == 'add' || kind == 'sub' || kind == 'mul' } then {
			fastBlk:append(inst: IrInst:IrCall(
				dst: '', hasDst: false, retType: IrType:Void, callee: "spec_simd_span_f64_{{kind}}",
				argTypes: [IrType:I64, IrType:I64, IrType:I64, IrType:I64], args: [dstPtr, aPtr, bPtr, countReg]
			));
		} else if { kind == 'sum' || kind == 'dot' } then {
			local String is redRes: "{{pfx}}_red";
			local String is oldAcc: "{{pfx}}_oacc";
			local String is newAcc: "{{pfx}}_nacc";
			if { kind == 'sum' } then {
				fastBlk:append(inst: IrInst:IrCall(
					dst: redRes, hasDst: true, retType: IrType:F64, callee: 'spec_simd_span_f64_sum',
					argTypes: [IrType:I64, IrType:I64], args: [aPtr, countReg]
				));
			} else {
				fastBlk:append(inst: IrInst:IrCall(
					dst: redRes, hasDst: true, retType: IrType:F64, callee: 'spec_simd_span_f64_dot',
					argTypes: [IrType:I64, IrType:I64, IrType:I64], args: [aPtr, bPtr, countReg]
				));
			}
			fastBlk:append(inst: IrInst:Load(dst: oldAcc, slot: accSlot, ty: IrType:F64));
			fastBlk:append(inst: IrInst:BinOp(dst: newAcc, op: '+', lhs: oldAcc, rhs: redRes, ty: IrType:F64));
			fastBlk:append(inst: IrInst:Store(slot: accSlot, val: newAcc, ty: IrType:F64));
		}
		fastBlk:append(inst: IrInst:Store(slot: ivSlot, val: countReg, ty: IrType:I64));
		fastBlk:append(inst: IrInst:Br(target: exitLabel));
	}

	local Function of Boolean is isScaledIv(
		String is op,
		String is lhs,
		String is rhs,
		Map of Boolean is ivLoads,
		Map of Int is constInts,
		Int is mulConst,
		Int is shConst
	){
		local Boolean is lIv: ivLoads:has(key: lhs);
		local Boolean is rIv: ivLoads:has(key: rhs);
		if { op == '*' } then {
			return (lIv && constInts:get(key: rhs, default: 0) == mulConst)
				|| (rIv && constInts:get(key: lhs, default: 0) == mulConst);
		}
		return op == '<<' && lIv && constInts:get(key: rhs, default: 0) == shConst;
	}

	## Matches the classified body ops against canonical SIMD span shapes and emits dispatch if matched.
	local Function of Boolean is matchAndEmitSimdShape(
		IrFunction is fn,
		IrBlock is pre,
		String is hdrLabel,
		String is exitLbl,
		String is ivSlot,
		String is countReg,
		Map of Boolean is loopDefs,
		[String] is loadF64Dsts,
		[String] is loadF64Ptrs,
		Int is storeCount,
		String is storeKind,
		String is storePtr,
		String is storeVal,
		Int is accStoreCount,
		String is accSlot,
		String is accLoadDst,
		String is accStoreVal,
		Map of String is f64BinOp,
		Map of String is f64BinLhs,
		Map of String is f64BinRhs,
		Int is f64BinCount,
		Int is siteId
	){
		local Int is nLoads: loadF64Dsts:length();
		if { storeCount == 1 && accStoreCount == 0 && nLoads == 0 && f64BinCount == 0 && isInv(reg: storeVal, loopDefs: loopDefs) } then {
			local String is k: if({ storeKind == 'f64' }, { 'fill_f64' }, { 'fill_i32' });
			emitSimdDispatch(
				fn: fn, pre: pre, hdrLabel: hdrLabel, exitLabel: exitLbl, ivSlot: ivSlot, countReg: countReg,
				kind: k, dstPtr: storePtr, aPtr: '', bPtr: '', scalarVal: storeVal, accSlot: '', siteId: siteId
			);
			return true;
		}
		local Boolean is isScale: storeCount == 1 && storeKind == 'f64' && accStoreCount == 0 && nLoads == 1
			&& f64BinCount == 1 && f64BinOp:get(key: storeVal, default: '') == '*';
		if { isScale } then {
			local String is l0: f64BinLhs:get(key: storeVal, default: '');
			local String is r0: f64BinRhs:get(key: storeVal, default: '');
			local String is ld0: loadF64Dsts:get(index: 0);
			local String is sVal: '';
			if { l0 == ld0 && isInv(reg: r0, loopDefs: loopDefs) } then { sVal: r0; }
			else if { r0 == ld0 && isInv(reg: l0, loopDefs: loopDefs) } then { sVal: l0; }
			if { sVal != '' } then {
				emitSimdDispatch(
					fn: fn, pre: pre, hdrLabel: hdrLabel, exitLabel: exitLbl, ivSlot: ivSlot, countReg: countReg,
					kind: 'scale', dstPtr: storePtr, aPtr: loadF64Ptrs:get(index: 0), bPtr: '',
					scalarVal: sVal, accSlot: '', siteId: siteId
				);
				return true;
			}
		}
		if { storeCount == 1 && storeKind == 'f64' && accStoreCount == 0 && nLoads == 2 && f64BinCount == 1 && f64BinOp:has(key: storeVal) } then {
			local String is op: f64BinOp:get(key: storeVal, default: '');
			local String is l0: f64BinLhs:get(key: storeVal, default: '');
			local String is r0: f64BinRhs:get(key: storeVal, default: '');
			local String is ld0: loadF64Dsts:get(index: 0);
			local String is ld1: loadF64Dsts:get(index: 1);
			local String is k: if({ op == '+' }, { 'add' }, { if({ op == '-' }, { 'sub' }, { 'mul' }) });
			if { l0 == ld0 && r0 == ld1 } then {
				emitSimdDispatch(
					fn: fn, pre: pre, hdrLabel: hdrLabel, exitLabel: exitLbl, ivSlot: ivSlot, countReg: countReg,
					kind: k, dstPtr: storePtr, aPtr: loadF64Ptrs:get(index: 0), bPtr: loadF64Ptrs:get(index: 1),
					scalarVal: '', accSlot: '', siteId: siteId
				);
				return true;
			}
			if { l0 == ld1 && r0 == ld0 && (op == '+' || op == '*') } then {
				emitSimdDispatch(
					fn: fn, pre: pre, hdrLabel: hdrLabel, exitLabel: exitLbl, ivSlot: ivSlot, countReg: countReg,
					kind: k, dstPtr: storePtr, aPtr: loadF64Ptrs:get(index: 1), bPtr: loadF64Ptrs:get(index: 0),
					scalarVal: '', accSlot: '', siteId: siteId
				);
				return true;
			}
		}
		if { storeCount == 0 && accStoreCount == 1 && accSlot != '' && nLoads == 1 && f64BinCount == 1 && f64BinOp:get(key: accStoreVal, default: '') == '+' } then {
			local String is l0: f64BinLhs:get(key: accStoreVal, default: '');
			local String is r0: f64BinRhs:get(key: accStoreVal, default: '');
			local String is ld0: loadF64Dsts:get(index: 0);
			if { (l0 == accLoadDst && r0 == ld0) || (r0 == accLoadDst && l0 == ld0) } then {
				emitSimdDispatch(
					fn: fn, pre: pre, hdrLabel: hdrLabel, exitLabel: exitLbl, ivSlot: ivSlot, countReg: countReg,
					kind: 'sum', dstPtr: '', aPtr: loadF64Ptrs:get(index: 0), bPtr: '',
					scalarVal: '', accSlot: accSlot, siteId: siteId
				);
				return true;
			}
		}
		if { storeCount == 0 && accStoreCount == 1 && accSlot != '' && nLoads == 2 && f64BinCount == 2 && f64BinOp:get(key: accStoreVal, default: '') == '+' } then {
			local String is l0: f64BinLhs:get(key: accStoreVal, default: '');
			local String is r0: f64BinRhs:get(key: accStoreVal, default: '');
			local String is prodReg: if({ l0 == accLoadDst }, { r0 }, { if({ r0 == accLoadDst }, { l0 }, { '' }) });
			if { prodReg != '' && f64BinOp:get(key: prodReg, default: '') == '*' } then {
				local String is pl: f64BinLhs:get(key: prodReg, default: '');
				local String is pr: f64BinRhs:get(key: prodReg, default: '');
				local String is ld0: loadF64Dsts:get(index: 0);
				local String is ld1: loadF64Dsts:get(index: 1);
				if { (pl == ld0 && pr == ld1) || (pl == ld1 && pr == ld0) } then {
					emitSimdDispatch(
						fn: fn, pre: pre, hdrLabel: hdrLabel, exitLabel: exitLbl, ivSlot: ivSlot, countReg: countReg,
						kind: 'dot', dstPtr: '', aPtr: loadF64Ptrs:get(index: 0), bPtr: loadF64Ptrs:get(index: 1),
						scalarVal: '', accSlot: accSlot, siteId: siteId
					);
					return true;
				}
			}
		}
		return false;
	}

	local Function of Boolean is verifyIvIncrement(
		IrBlock is body,
		Int is ivStoreIdx,
		String is ivStoreVal,
		Map of Boolean is ivLoads,
		Map of Int is constInts
	){
		local Boolean is incOk: false;
		times ivStoreIdx { (Int is ii)
			match body:insts:get(index: ii) when [
				IrInst:BinOp: local Function(String is dst, String is op, String is lhs, String is rhs, IrType is ty){
					if { dst == ivStoreVal && op == '+' && ty == IrType:I64 } then {
						local Boolean is lOk: ivLoads:has(key: lhs) && constInts:get(key: rhs, default: 0) == 1;
						local Boolean is rOk: ivLoads:has(key: rhs) && constInts:get(key: lhs, default: 0) == 1;
						if { lOk || rOk } then { incOk: true; }
					}
				},
				else: {}
			];
		}
		return incOk;
	}

	## Inspects [body] instructions and dispatches to [matchAndEmitSimdShape] if eligible.
	local Function of Boolean is scanAndLowerBody(
		IrFunction is fn,
		IrBlock is pre,
		IrBlock is hdr,
		IrBlock is body,
		String is exitLbl,
		String is ivSlot,
		String is countReg,
		Map of Boolean is loopDefs,
		Map of IrType is allocTy,
		Map of Boolean is escaped,
		Map of Int is constInts,
		Int is siteId
	){
		local Map of Boolean is ivLoads: Map();
		local Map of Boolean is off8Regs: Map();
		local Map of Boolean is off4Regs: Map();
		local [String] is loadF64Dsts: [];
		local [String] is loadF64Ptrs: [];
		local String is storeKind: '';
		local String is storePtr: '';
		local String is storeVal: '';
		local Int is storeCount: 0;
		local Int is ivStoreCount: 0;
		local Int is ivStoreIdx: -1;
		local String is ivStoreVal: '';
		local String is accSlot: '';
		local String is accLoadDst: '';
		local String is accStoreVal: '';
		local Int is accStoreCount: 0;
		local Map of String is f64BinOp: Map();
		local Map of String is f64BinLhs: Map();
		local Map of String is f64BinRhs: Map();
		local Int is f64BinCount: 0;
		local Boolean is bodyOk: true;

		times body:insts:length() - 1 { (Int is ii)
			match body:insts:get(index: ii) when [
				IrInst:ConstInt: local Function(String is _d, Int is _v){},
				IrInst:ConstFloat: local Function(String is _d, String is _t){},
				IrInst:Load: local Function(String is dst, String is slot, IrType is ty){
					if { slot == ivSlot && ty == IrType:I64 } then {
						if { ivStoreCount > 0 } then { bodyOk: false; }
						ivLoads:set(key: dst, value: true);
					} else if { ty == IrType:F64 && allocTy:has(key: slot) && !escaped:has(key: slot) && accLoadDst == '' } then {
						accSlot: slot;
						accLoadDst: dst;
					} else {
						bodyOk: false;
					}
				},
				IrInst:Store: local Function(String is slot, String is val, IrType is ty){
					if { slot == ivSlot && ty == IrType:I64 } then {
						ivStoreCount++;
						ivStoreIdx: ii;
						ivStoreVal: val;
					} else if { ty == IrType:F64 && slot == accSlot && accSlot != '' } then {
						accStoreCount++;
						accStoreVal: val;
					} else {
						bodyOk: false;
					}
				},
				IrInst:BinOp: local Function(String is dst, String is op, String is lhs, String is rhs, IrType is ty){
					if { ty == IrType:I64 } then {
						local Boolean is lIv: ivLoads:has(key: lhs);
						local Boolean is rIv: ivLoads:has(key: rhs);
						local Boolean is isInc: op == '+' && ((lIv && constInts:get(key: rhs, default: 0) == 1) || (rIv && constInts:get(key: lhs, default: 0) == 1));
						if { isInc } then {
							# induction increment checked below
						} else if { isScaledIv(op: op, lhs: lhs, rhs: rhs, ivLoads: ivLoads, constInts: constInts, mulConst: 8, shConst: 3) } then {
							off8Regs:set(key: dst, value: true);
						} else if { isScaledIv(op: op, lhs: lhs, rhs: rhs, ivLoads: ivLoads, constInts: constInts, mulConst: 4, shConst: 2) } then {
							off4Regs:set(key: dst, value: true);
						} else {
							bodyOk: false;
						}
					} else if { ty == IrType:F64 && (op == '+' || op == '-' || op == '*') } then {
						f64BinOp:set(key: dst, value: op);
						f64BinLhs:set(key: dst, value: lhs);
						f64BinRhs:set(key: dst, value: rhs);
						f64BinCount++;
					} else {
						bodyOk: false;
					}
				},
				IrInst:IrCall: local Function(
					String is dst, Boolean is hasDst, IrType is _rt, String is callee, [IrType] is _at, [String] is args
				){
					local String is bare: stripAt(sym: callee);
					local String is p0: if({ args:length() > 0 }, { args:get(index: 0) }, { '' });
					local String is p1: if({ args:length() > 1 }, { args:get(index: 1) }, { '' });
					if { bare == '__spec_mem_load_f64' && hasDst && args:length() == 2 && isInv(reg: p0, loopDefs: loopDefs) && off8Regs:has(key: p1) } then {
						loadF64Dsts:push(item: dst);
						loadF64Ptrs:push(item: p0);
					} else if { bare == '__spec_mem_store_f64' && args:length() == 3 && isInv(reg: p0, loopDefs: loopDefs) && off8Regs:has(key: p1) } then {
						storeCount++;
						storeKind: 'f64';
						storePtr: p0;
						storeVal: args:get(index: 2);
					} else if { bare == '__spec_mem_store_i32' && args:length() == 3 && isInv(reg: p0, loopDefs: loopDefs) && off4Regs:has(key: p1) } then {
						storeCount++;
						storeKind: 'i32';
						storePtr: p0;
						storeVal: args:get(index: 2);
					} else {
						bodyOk: false;
					}
				},
				else: { bodyOk: false; }
			];
		}
		if { !bodyOk || ivStoreCount != 1 || ivStoreIdx < 0 } then { return false; }
		if { !verifyIvIncrement(body: body, ivStoreIdx: ivStoreIdx, ivStoreVal: ivStoreVal, ivLoads: ivLoads, constInts: constInts) } then { return false; }
		return matchAndEmitSimdShape(
			fn: fn, pre: pre, hdrLabel: hdr:label, exitLbl: exitLbl, ivSlot: ivSlot, countReg: countReg,
			loopDefs: loopDefs, loadF64Dsts: loadF64Dsts, loadF64Ptrs: loadF64Ptrs,
			storeCount: storeCount, storeKind: storeKind, storePtr: storePtr, storeVal: storeVal,
			accStoreCount: accStoreCount, accSlot: accSlot, accLoadDst: accLoadDst, accStoreVal: accStoreVal,
			f64BinOp: f64BinOp, f64BinLhs: f64BinLhs, f64BinRhs: f64BinRhs, f64BinCount: f64BinCount, siteId: siteId
		);
	}

	## Returns true if any block outside [lp] reads an SSA register defined inside [lp].
	local Function of Boolean is hasOutsideLoopDefUse(IrFunction is fn, IrLoopInfo is lp, Map of Boolean is loopDefs){
		local Int is bi: 0;
		while { bi < fn:blocks:length() } {
			if { bi >= lp:inLoop:length() || !lp:inLoop:get(index: bi) } then {
				local IrBlock is blk: fn:blocks:get(index: bi);
				local Int is ii: 0;
				while { ii < blk:insts:length() } {
					if { instUsesAny(inst: blk:insts:get(index: ii), regSet: loopDefs) } then {
						return true;
					}
					ii++;
				}
			}
			bi++;
		}
		return false;
	}

	## Attempts to match and lower [lp] to a SIMD span kernel. Returns true if transformed.
	local Function of Boolean is tryLowerLoop(
		IrFunction is fn,
		IrLoopInfo is lp,
		Map of Int is labelIdx,
		Map of IrType is allocTy,
		Map of Boolean is escaped,
		Map of Int is constInts,
		Int is siteId
	){
		if { lp:bodyBlocks:length() != 2 || lp:latches:length() != 1 } then { return false; }
		local Int is bodyIdx: lp:latches:get(index: 0);
		if { bodyIdx == lp:headerIdx } then { return false; }
		local IrBlock is hdr: fn:blocks:get(index: lp:headerIdx);
		local IrBlock is body: fn:blocks:get(index: bodyIdx);
		local IrBlock is pre: fn:blocks:get(index: lp:preheaderIdx);
		if { hdr:insts:length() < 2 || body:insts:length() < 3 } then { return false; }

		local String is condReg: '';
		local String is thenLbl: '';
		local String is exitLbl: '';
		match hdr:insts:get(index: hdr:insts:length() - 1) when [
			IrInst:CondBr: local Function(String is c, String is tl, String is el){
				condReg: c;
				thenLbl: tl;
				exitLbl: el;
			},
			else: {}
		];
		if { condReg == '' || thenLbl != body:label } then { return false; }
		local Int is exitIdx: labelIdx:get(key: exitLbl, default: -1);
		if { exitIdx < 0 || lp:inLoop:get(index: exitIdx) } then { return false; }

		local Boolean is bodyBrHdr: match(on: body:insts:get(index: body:insts:length() - 1), when: [
			IrInst:Br: local Function of Boolean(String is target){ return target == hdr:label; },
			else: { return false; }
		]);
		if { !bodyBrHdr } then { return false; }

		local Map of Boolean is loopDefs: Map();
		local Map of String is hdrLoads: Map();
		local String is ivSlot: '';
		local String is countReg: '';
		local Boolean is hdrOk: true;
		times hdr:insts:length() - 1 { (Int is ii)
			local IrInst is inst: hdr:insts:get(index: ii);
			local String is d: instDst(inst: inst);
			if { d != '' } then { loopDefs:set(key: d, value: true); }
			match inst when [
				IrInst:ConstInt: local Function(String is _d, Int is _v){},
				IrInst:Load: local Function(String is dst, String is slot, IrType is ty){
					if { ty == IrType:I64 && allocTy:has(key: slot) && !escaped:has(key: slot) } then {
						hdrLoads:set(key: dst, value: slot);
					} else {
						hdrOk: false;
					}
				},
				IrInst:Cmp: local Function(String is dst, String is op, String is lhs, String is rhs, IrType is ty){
					if { dst == condReg && op == '<' && ty == IrType:I64 && hdrLoads:has(key: lhs) } then {
						ivSlot: hdrLoads:get(key: lhs, default: '');
						countReg: rhs;
					} else {
						hdrOk: false;
					}
				},
				else: { hdrOk: false; }
			];
		}
		if { !hdrOk || ivSlot == '' || !isInv(reg: countReg, loopDefs: loopDefs) } then { return false; }
		if { !preheaderInitZero(pre: pre, ivSlot: ivSlot, constInts: constInts) } then { return false; }

		times body:insts:length() { (Int is ii)
			local String is d: instDst(inst: body:insts:get(index: ii));
			if { d != '' } then { loopDefs:set(key: d, value: true); }
		}
		if { hasOutsideLoopDefUse(fn: fn, lp: lp, loopDefs: loopDefs) } then { return false; }
		return scanAndLowerBody(
			fn: fn, pre: pre, hdr: hdr, body: body, exitLbl: exitLbl, ivSlot: ivSlot, countReg: countReg,
			loopDefs: loopDefs, allocTy: allocTy, escaped: escaped, constInts: constInts, siteId: siteId
		);
	}

	replace Function is runOnFunction(IrFunction is fn){
		if { fn:blocks:length() < 3 } then { return; }
		local Map of Int is labelIdx: buildLabelMap(fn: fn);
		local [[Int]] is preds: buildPreds(fn: fn, labelIdx: labelIdx);
		local [Boolean] is reach: computeReachable(fn: fn, labelIdx: labelIdx);
		local [[Boolean]] is dom: computeDominators(fn: fn, preds: preds, reach: reach);
		local [IrLoopInfo] is loops: findNaturalLoops(fn: fn, dom: dom, preds: preds, reach: reach);
		if { loops:length() == 0 } then { return; }

		local Map of IrType is allocTy: Map();
		local Map of Boolean is escaped: Map();
		collectAllocasAndEscapes(fn: fn, allocTy: allocTy, escaped: escaped, i64Only: false);
		if { allocTy:length() == 0 } then { return; }

		local Map of Int is constInts: Map();
		times fn:blocks:length() { (Int is bi)
			local IrBlock is blk: fn:blocks:get(index: bi);
			times blk:insts:length() { (Int is ii)
				match blk:insts:get(index: ii) when [
					IrInst:ConstInt: local Function(String is dst, Int is val){
						constInts:set(key: dst, value: val);
					},
					else: {}
				];
			}
		}

		local Int is siteId: 0;
		times loops:length() { (Int is li)
			if { tryLowerLoop(
				fn: fn, lp: loops:get(index: li), labelIdx: labelIdx,
				allocTy: allocTy, escaped: escaped, constInts: constInts, siteId: siteId
			) } then {
				siteId++;
			}
		}
	}
}
