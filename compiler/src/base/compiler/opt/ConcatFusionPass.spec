#! Package base:compiler:opt
#! Structural multi-buffer concatenation fusion pass.
#! Recognizes pure-Spec 2-buffer concat functions by IR shape (2 Ptr params ->
#! Ptr return, >= 2 Mem_loadI64, >= 2 Mem_copy, >= 1 Mem_strFromBytes, non-recursive)
#! and fuses chains of >= 2 calls into a single pre-sized buffer write.

Class of SpecOptimizer is ConcatFusionPass{
	replace [String] is namespace: ['base', 'compiler', 'opt'];

	merge [[String]] is using: [
		['base', 'compiler', 'opt', SpecOptimizer],
		['base', 'compiler', 'ir', [IrModule, IrFunction, IrBlock, IrInst, IrType, RuntimeSymbols]],
		['base', 'struct', Map],
		['base', 'sys', as Process()],
		['base', 'sys', 'thread', [ThreadScope, Task]],
		['base', 'iterator']
	];

	replace Function is init(){
		return;
	}

	replace Function of String is name(){
		return 'concat-fusion';
	}

	replace Function of Int is order(){
		return 32;
	}

	replace Function is runOnFunction(IrFunction is fn){
		return;
	}

	local Function of Boolean is isBufferConcatFn(IrFunction is fn){
		if { fn:isExternal || fn:retType != IrType:Ptr || fn:params:length() != 2 } then {
			return false;
		}
		if { fn:params:get(index: 0):ty != IrType:Ptr || fn:params:get(index: 1):ty != IrType:Ptr } then {
			return false;
		}
		local Int is loadCount: 0;
		local Int is copyCount: 0;
		local Int is strFromCount: 0;
		local Int is bi: 0;
		while { bi < fn:blocks:length() } {
			local IrBlock is blk: fn:blocks:get(index: bi);
			local Int is ii: 0;
			while { ii < blk:insts:length() } {
				local Boolean is rec: match(on: blk:insts:get(index: ii), when: [
					IrInst:IrCall: local Function of Boolean(String is dst, Boolean is hasDst, IrType is retType, String is callee, [IrType] is argTypes, [String] is args){
						if { callee == fn:name } then { return true; }
						if { callee == RuntimeSymbols:MEM_LOAD_I64 } then { loadCount++; }
						if { callee == RuntimeSymbols:MEM_COPY || callee == 'memcpy' } then { copyCount++; }
						if { callee == RuntimeSymbols:MEM_STR_FROM_BYTES || callee == RuntimeSymbols:STRING_FROM_BYTES } then { strFromCount++; }
						return false;
					},
					else: { return false; }
				]);
				if { rec } then { return false; }
				ii++;
			}
			bi++;
		}
		return loadCount >= 2 && copyCount >= 2 && strFromCount >= 1;
	}

	## Structurally detects pure-Spec base-10 signed integer-to-string functions
	## (params [Ptr, I64] -> Ptr, non-recursive, uses ConstInt(10), ConstInt(48),
	## '/' and '%', and MEM_STR_FROM_BYTES / STRING_FROM_BYTES).
	local Function of Boolean is isIntToStrFn(IrFunction is fn){
		if { fn:isExternal || fn:retType != IrType:Ptr || fn:params:length() != 2 } then {
			return false;
		}
		if { fn:params:get(index: 0):ty != IrType:Ptr || fn:params:get(index: 1):ty != IrType:I64 } then {
			return false;
		}
		local Boolean is has10: false;
		local Boolean is has48: false;
		local Boolean is hasDiv: false;
		local Boolean is hasMod: false;
		local Boolean is hasStrFrom: false;
		local Int is bi: 0;
		while { bi < fn:blocks:length() } {
			local IrBlock is blk: fn:blocks:get(index: bi);
			local Int is ii: 0;
			while { ii < blk:insts:length() } {
				local Boolean is rec: match(on: blk:insts:get(index: ii), when: [
					IrInst:ConstInt: local Function of Boolean(String is _d, Int is v){
						if { v == 10 } then { has10: true; }
						if { v == 48 } then { has48: true; }
						return false;
					},
					IrInst:BinOp: local Function of Boolean(String is _d, String is op, String is _l, String is _r, IrType is _ty){
						if { op == '/' } then { hasDiv: true; }
						if { op == '%' } then { hasMod: true; }
						return false;
					},
					IrInst:IrCall: local Function of Boolean(String is _d, Boolean is _hd, IrType is _rt, String is callee, [IrType] is _at, [String] is _args){
						if { callee == fn:name } then { return true; }
						if { callee == RuntimeSymbols:MEM_STR_FROM_BYTES || callee == RuntimeSymbols:STRING_FROM_BYTES } then {
							hasStrFrom: true;
						}
						return false;
					},
					else: { return false; }
				]);
				if { rec } then { return false; }
				ii++;
			}
			bi++;
		}
		return has10 && has48 && hasDiv && hasMod && hasStrFrom;
	}

	local Function is bumpUse(Map of Int is uses, String is v){
		if { v == '' || v == 'null' || !v:startsWith(prefix: '%') } then { return; }
		uses:set(key: v, value: uses:get(key: v, default: 0) + 1);
	}

	local Function of Map of Int is countUses(IrFunction is fn){
		local Map of Int is uses: Map();
		times fn:blocks:length() { (Int is bi)
			local IrBlock is blk: fn:blocks:get(index: bi);
			times blk:insts:length() { (Int is ii)
				match blk:insts:get(index: ii) when [
					IrInst:Load: local Function(String is dst, String is slot, IrType is ty){
						bumpUse(uses: uses, v: slot);
					},
					IrInst:Store: local Function(String is slot, String is val, IrType is ty){
						bumpUse(uses: uses, v: val);
					},
					IrInst:BinOp: local Function(String is dst, String is op, String is lhs, String is rhs, IrType is ty){
						bumpUse(uses: uses, v: lhs);
						bumpUse(uses: uses, v: rhs);
					},
					IrInst:UnaryOp: local Function(String is dst, String is op, String is operand, IrType is ty){
						bumpUse(uses: uses, v: operand);
					},
					IrInst:Cmp: local Function(String is dst, String is op, String is lhs, String is rhs, IrType is ty){
						bumpUse(uses: uses, v: lhs);
						bumpUse(uses: uses, v: rhs);
					},
					IrInst:IrCall: local Function(String is dst, Boolean is hasDst, IrType is retType, String is callee, [IrType] is argTypes, [String] is args){
						times args:length() { (Int is ai)
							bumpUse(uses: uses, v: args:get(index: ai, default: ''));
						}
					},
					IrInst:IndirectCall: local Function(String is dst, Boolean is hasDst, IrType is retType, String is fnPtr, [IrType] is argTypes, [String] is args){
						bumpUse(uses: uses, v: fnPtr);
						times args:length() { (Int is ai)
							bumpUse(uses: uses, v: args:get(index: ai, default: ''));
						}
					},
					IrInst:IndirectCallVariadic: local Function(
						String is dst, Boolean is hasDst, IrType is retType, String is fnPtr,
						[IrType] is fixedTypes, [IrType] is argTypes, [String] is args
					){
						bumpUse(uses: uses, v: fnPtr);
						times args:length() { (Int is ai)
							bumpUse(uses: uses, v: args:get(index: ai, default: ''));
						}
					},
					IrInst:IndirectCallAbi: local Function(
						String is _d, Boolean is _hd, String is _ra, String is retOutPtr,
						String is fnPtr, [String] is _aa, [String] is args
					){
						if { retOutPtr != '' } then { bumpUse(uses: uses, v: retOutPtr); }
						bumpUse(uses: uses, v: fnPtr);
						times args:length() { (Int is ai)
							bumpUse(uses: uses, v: args:get(index: ai, default: ''));
						}
					},
					IrInst:FieldPtr: local Function(String is dst, String is objPtr, String is structName, Int is fieldIndex){
						bumpUse(uses: uses, v: objPtr);
					},
					IrInst:PtrElem: local Function(String is dst, String is basePtr, Int is index){
						bumpUse(uses: uses, v: basePtr);
					},
					IrInst:IrCast: local Function(String is dst, String is val, IrType is fromType, IrType is toType){
						bumpUse(uses: uses, v: val);
					},
					IrInst:IrCastU: local Function(String is dst, String is val, IrType is fromType, IrType is toType){
						bumpUse(uses: uses, v: val);
					},
					IrInst:Retain: local Function(String is val){
						bumpUse(uses: uses, v: val);
					},
					IrInst:Release: local Function(String is val){
						bumpUse(uses: uses, v: val);
					},
					IrInst:Ret: local Function(Boolean is hasVal, String is val, IrType is ty){
						if { hasVal } then { bumpUse(uses: uses, v: val); }
					},
					IrInst:CondBr: local Function(String is cond, String is thenLabel, String is elseLabel){
						bumpUse(uses: uses, v: cond);
					},
					else: {}
				]
			}
		}
		return uses;
	}

	local Function of IrFunction is buildConcatHelper(String is sig){
		local Int is k: sig:length();
		local IrFunction is fn: (name: '__spec_concat_' . sig, retType: IrType:Ptr);
		local Int is i: 0;
		while { i < k } {
			local String is ch: sig:substring(start: i, end: i + 1);
			if { ch == 'i' } then {
				fn:addParam(name: "%p{{i}}", ty: IrType:I64);
			} else {
				fn:addParam(name: "%p{{i}}", ty: IrType:Ptr);
			}
			i++;
		}

		local IrBlock is entry: fn:addBlock(label: 'entry');
		local [String] is lenSlots: [];
		local [String] is dataSlots: [];
		times k { (Int is ti)
			local String is iStr: ti as String;
			local String is ls: '%len_slot_' . iStr;
			local String is ds: '%data_slot_' . iStr;
			local String is ch: sig:substring(start: ti, end: ti + 1);
			if { ch == 'p' } then {
				entry:append(inst: IrInst:Alloca(slot: ls, ty: IrType:I64));
				entry:append(inst: IrInst:Alloca(slot: ds, ty: IrType:Ptr));
			}
			lenSlots:push(item: ls);
			dataSlots:push(item: ds);
		}
		local String is zeroI64: '%zero_i64';
		local String is c20I64: '%c20_i64';
		local String is offSlot: '%off_slot';
		entry:append(inst: IrInst:ConstInt(dst: zeroI64, value: 0));
		entry:append(inst: IrInst:ConstInt(dst: c20I64, value: 20));
		entry:append(inst: IrInst:Alloca(slot: offSlot, ty: IrType:I64));
		entry:append(inst: IrInst:Store(slot: offSlot, val: zeroI64, ty: IrType:I64));
		entry:append(inst: IrInst:Br(target: 'chk_0'));

		times k { (Int is ti)
			local String is iStr: ti as String;
			local String is nextLbl: if({ ti + 1 < k }, { "chk_{{ti + 1}}" }, { 'alloc_buf' });
			local IrBlock is chkBlk: fn:addBlock(label: 'chk_' . iStr);
			local String is ch: sig:substring(start: ti, end: ti + 1);
			if { ch == 'i' } then {
				chkBlk:append(inst: IrInst:Br(target: nextLbl));
			} else {
				local String is p: '%p' . iStr;
				local String is pAddr: '%p_addr_' . iStr;
				local String is isNull: '%is_null_' . iStr;
				chkBlk:append(inst: IrInst:IrCast(dst: pAddr, val: p, fromType: IrType:Ptr, toType: IrType:I64));
				chkBlk:append(inst: IrInst:Cmp(dst: isNull, op: '==', lhs: pAddr, rhs: zeroI64, ty: IrType:I64));
				chkBlk:append(inst: IrInst:CondBr(cond: isNull, thenLabel: 'null_' . iStr, elseLabel: 'ok_' . iStr));

				local IrBlock is nullBlk: fn:addBlock(label: 'null_' . iStr);
				nullBlk:append(inst: IrInst:Store(slot: lenSlots:get(index: ti), val: zeroI64, ty: IrType:I64));
				nullBlk:append(inst: IrInst:Store(slot: dataSlots:get(index: ti), val: 'null', ty: IrType:Ptr));
				nullBlk:append(inst: IrInst:Br(target: nextLbl));

				local IrBlock is okBlk: fn:addBlock(label: 'ok_' . iStr);
				local String is lp: '%lp_' . iStr;
				local String is lv: '%lv_' . iStr;
				local String is dp: '%dp_' . iStr;
				local String is dv: '%dv_' . iStr;
				okBlk:append(inst: IrInst:PtrElem(dst: lp, basePtr: p, index: 1));
				okBlk:append(inst: IrInst:Load(dst: lv, slot: lp, ty: IrType:I64));
				okBlk:append(inst: IrInst:Store(slot: lenSlots:get(index: ti), val: lv, ty: IrType:I64));
				okBlk:append(inst: IrInst:PtrElem(dst: dp, basePtr: p, index: 0));
				okBlk:append(inst: IrInst:Load(dst: dv, slot: dp, ty: IrType:Ptr));
				okBlk:append(inst: IrInst:Store(slot: dataSlots:get(index: ti), val: dv, ty: IrType:Ptr));
				okBlk:append(inst: IrInst:Br(target: nextLbl));
			}
		}

		local IrBlock is allocBlk: fn:addBlock(label: 'alloc_buf');
		local [String] is lens: [];
		local [String] is datas: [];
		local String is totalVal: '';
		times k { (Int is ti)
			local String is iStr: ti as String;
			local String is ch: sig:substring(start: ti, end: ti + 1);
			local String is lv: c20I64;
			local String is dv: 'null';
			if { ch == 'p' } then {
				lv: '%l_' . iStr;
				dv: '%d_' . iStr;
				allocBlk:append(inst: IrInst:Load(dst: lv, slot: lenSlots:get(index: ti), ty: IrType:I64));
				allocBlk:append(inst: IrInst:Load(dst: dv, slot: dataSlots:get(index: ti), ty: IrType:Ptr));
			}
			lens:push(item: lv);
			datas:push(item: dv);
			if { ti == 0 } then {
				totalVal: lv;
			} else {
				local String is sumTmp: '%sum_' . iStr;
				allocBlk:append(inst: IrInst:BinOp(dst: sumTmp, op: '+', lhs: totalVal, rhs: lv, ty: IrType:I64));
				totalVal: sumTmp;
			}
		}

		local String is c256: '%c256';
		local String is isSmall: '%is_small';
		local String is bufSlot: '%buf_addr_slot';
		allocBlk:append(inst: IrInst:Alloca(slot: bufSlot, ty: IrType:I64));
		allocBlk:append(inst: IrInst:ConstInt(dst: c256, value: 256));
		allocBlk:append(inst: IrInst:Cmp(dst: isSmall, op: '<=', lhs: totalVal, rhs: c256, ty: IrType:I64));
		allocBlk:append(inst: IrInst:CondBr(cond: isSmall, thenLabel: 'small_buf', elseLabel: 'large_buf'));

		emitBufferAllocBlocks(fn: fn, zeroI64: zeroI64, c256: c256, bufSlot: bufSlot, totalVal: totalVal);
		emitConcatCopyAndFinish(
			fn: fn, sig: sig, zeroI64: zeroI64, bufSlot: bufSlot, offSlot: offSlot,
			isSmall: isSmall, lens: lens, datas: datas
		);
		return fn;
	}

	local Function is emitBufferAllocBlocks(IrFunction is fn, String is zeroI64, String is c256, String is bufSlot, String is totalVal){
		local IrBlock is smallBlk: fn:addBlock(label: 'small_buf');
		local String is cSlot2: '%c_slot2';
		local String is scratch0: '%scratch0';
		local String is needAlloc: '%need_tls_alloc';
		smallBlk:append(inst: IrInst:ConstInt(dst: cSlot2, value: RuntimeSymbols:TLS_CONCAT_SCRATCH));
		smallBlk:append(inst: IrInst:IrCall(
			dst: scratch0, hasDst: true, retType: IrType:I64, callee: RuntimeSymbols:MEM_TLS_GET_I64, argTypes: [IrType:I64], args: [cSlot2]
		));
		smallBlk:append(inst: IrInst:Cmp(dst: needAlloc, op: '==', lhs: scratch0, rhs: zeroI64, ty: IrType:I64));
		smallBlk:append(inst: IrInst:CondBr(cond: needAlloc, thenLabel: 'init_tls', elseLabel: 'use_tls'));

		local IrBlock is initTlsBlk: fn:addBlock(label: 'init_tls');
		local String is scratchNew: '%scratch_new';
		initTlsBlk:append(inst: IrInst:IrCall(
			dst: scratchNew, hasDst: true, retType: IrType:I64, callee: '__spec_mem_alloc', argTypes: [IrType:I64], args: [c256]
		));
		initTlsBlk:append(inst: IrInst:IrCall(
			dst: '', hasDst: false, retType: IrType:Void, callee: RuntimeSymbols:MEM_TLS_SET_I64, argTypes: [IrType:I64, IrType:I64], args: [cSlot2, scratchNew]
		));
		initTlsBlk:append(inst: IrInst:Store(slot: bufSlot, val: scratchNew, ty: IrType:I64));
		initTlsBlk:append(inst: IrInst:Br(target: 'copy_0'));

		local IrBlock is useTlsBlk: fn:addBlock(label: 'use_tls');
		useTlsBlk:append(inst: IrInst:Store(slot: bufSlot, val: scratch0, ty: IrType:I64));
		useTlsBlk:append(inst: IrInst:Br(target: 'copy_0'));

		local IrBlock is largeBlk: fn:addBlock(label: 'large_buf');
		local String is largeAddr: '%large_addr';
		largeBlk:append(inst: IrInst:IrCall(
			dst: largeAddr, hasDst: true, retType: IrType:I64, callee: '__spec_mem_alloc', argTypes: [IrType:I64], args: [totalVal]
		));
		largeBlk:append(inst: IrInst:Store(slot: bufSlot, val: largeAddr, ty: IrType:I64));
		largeBlk:append(inst: IrInst:Br(target: 'copy_0'));
	}

	local Function is emitConcatCopyAndFinish(
		IrFunction is fn, String is sig, String is zeroI64, String is bufSlot,
		String is offSlot, String is isSmall, [String] is lens, [String] is datas
	){
		local Int is k: sig:length();
		local Int is i: 0;
		while { i < k } {
			local String is iStr: i as String;
			local String is ch: sig:substring(start: i, end: i + 1);
			local String is nextCopyLbl: if({ i + 1 < k }, { "copy_{{i + 1}}" }, { 'finish' });
			local IrBlock is copyChk: fn:addBlock(label: 'copy_' . iStr);
			local String is curOff: '%cur_off_' . iStr;
			copyChk:append(inst: IrInst:Load(dst: curOff, slot: offSlot, ty: IrType:I64));
			if { ch == 'i' } then {
				local String is baseAddr: '%base_addr_' . iStr;
				local String is dstAddr: '%dst_addr_' . iStr;
				local String is fmtLen: '%fmt_len_' . iStr;
				local String is nextOff: '%next_off_' . iStr;
				copyChk:append(inst: IrInst:Load(dst: baseAddr, slot: bufSlot, ty: IrType:I64));
				copyChk:append(inst: IrInst:BinOp(dst: dstAddr, op: '+', lhs: baseAddr, rhs: curOff, ty: IrType:I64));
				copyChk:append(inst: IrInst:IrCall(
					dst: fmtLen, hasDst: true, retType: IrType:I64, callee: '__spec_fmt_i64_into',
					argTypes: [IrType:I64, IrType:I64], args: [dstAddr, '%p' . iStr]
				));
				copyChk:append(inst: IrInst:BinOp(dst: nextOff, op: '+', lhs: curOff, rhs: fmtLen, ty: IrType:I64));
				copyChk:append(inst: IrInst:Store(slot: offSlot, val: nextOff, ty: IrType:I64));
				copyChk:append(inst: IrInst:Br(target: nextCopyLbl));
			} else {
				local String is hasBytes: '%has_bytes_' . iStr;
				copyChk:append(inst: IrInst:Cmp(dst: hasBytes, op: '>', lhs: lens:get(index: i), rhs: zeroI64, ty: IrType:I64));
				copyChk:append(inst: IrInst:CondBr(cond: hasBytes, thenLabel: 'do_copy_' . iStr, elseLabel: nextCopyLbl));

				local IrBlock is doCopy: fn:addBlock(label: 'do_copy_' . iStr);
				local String is baseAddr2: '%base_addr_' . iStr;
				local String is dstAddr2: '%dst_addr_' . iStr;
				local String is dstPtr: '%dst_ptr_' . iStr;
				local String is cpTmp: '%cp_tmp_' . iStr;
				local String is nextOff2: '%next_off_' . iStr;
				doCopy:append(inst: IrInst:Load(dst: baseAddr2, slot: bufSlot, ty: IrType:I64));
				doCopy:append(inst: IrInst:BinOp(dst: dstAddr2, op: '+', lhs: baseAddr2, rhs: curOff, ty: IrType:I64));
				doCopy:append(inst: IrInst:IrCast(dst: dstPtr, val: dstAddr2, fromType: IrType:I64, toType: IrType:Ptr));
				doCopy:append(inst: IrInst:IrCall(
					dst: cpTmp, hasDst: true, retType: IrType:Ptr, callee: 'memcpy',
					argTypes: [IrType:Ptr, IrType:Ptr, IrType:I64], args: [dstPtr, datas:get(index: i), lens:get(index: i)]
				));
				doCopy:append(inst: IrInst:BinOp(dst: nextOff2, op: '+', lhs: curOff, rhs: lens:get(index: i), ty: IrType:I64));
				doCopy:append(inst: IrInst:Store(slot: offSlot, val: nextOff2, ty: IrType:I64));
				doCopy:append(inst: IrInst:Br(target: nextCopyLbl));
			}
			i++;
		}

		local IrBlock is finBlk: fn:addBlock(label: 'finish');
		local String is finAddr: '%fin_addr';
		local String is finLen: '%fin_len';
		local String is res: '%res';
		finBlk:append(inst: IrInst:Load(dst: finAddr, slot: bufSlot, ty: IrType:I64));
		finBlk:append(inst: IrInst:Load(dst: finLen, slot: offSlot, ty: IrType:I64));
		finBlk:append(inst: IrInst:IrCall(
			dst: res, hasDst: true, retType: IrType:Ptr, callee: '__spec_mem_str_from_bytes',
			argTypes: [IrType:I64, IrType:I64], args: [finAddr, finLen]
		));
		finBlk:append(inst: IrInst:CondBr(cond: isSmall, thenLabel: 'ret_blk', elseLabel: 'free_large'));

		local IrBlock is freeBlk: fn:addBlock(label: 'free_large');
		freeBlk:append(inst: IrInst:IrCall(
			dst: '', hasDst: false, retType: IrType:Void, callee: '__spec_mem_free', argTypes: [IrType:I64], args: [finAddr]
		));
		freeBlk:append(inst: IrInst:Br(target: 'ret_blk'));

		local IrBlock is retBlk: fn:addBlock(label: 'ret_blk');
		retBlk:append(inst: IrInst:IrCall(dst: '', hasDst: false, retType: IrType:Void, callee: 'spec_claim_pool', argTypes: [IrType:Ptr], args: [res]));
		retBlk:append(inst: IrInst:Ret(hasVal: true, val: res, ty: IrType:Ptr));
	}

	local Function of Boolean is blkHasConcatPair(IrBlock is blk, Map of Boolean is concatFns){
		local Int is hits: 0;
		local Int is ii: 0;
		while { ii < blk:insts:length() } {
			match blk:insts:get(index: ii) when [
				IrInst:IrCall: local Function(String is _dst, Boolean is hasDst, IrType is retType, String is callee, [IrType] is _argTypes, [String] is args){
					if { hasDst && retType == IrType:Ptr && concatFns:has(key: callee) && args:length() == 2 } then {
						hits++;
					}
				}
			] default {}
			if { hits >= 2 } then { return true; }
			ii++;
		}
		return false;
	}

	local Function of Boolean is fnHasConcatPair(IrFunction is fn, Map of Boolean is concatFns){
		local Int is bi: 0;
		while { bi < fn:blocks:length() } {
			if { blkHasConcatPair(blk: fn:blocks:get(index: bi), concatFns: concatFns) } then {
				return true;
			}
			bi++;
		}
		return false;
	}

	local Function is fuseBlock(
		IrBlock is blk,
		Map of Int is uses,
		Map of Boolean is concatFns,
		Map of Boolean is intToStrFns,
		Map of Boolean is createdSigs,
		[String] is neededSigs
	){
		local Map of String is intSrcMap: Map();
		local Map of Int is intCallIdx: Map();
		local Map of [String] is partsMap: Map();
		local Map of [Int] is callsMap: Map();
		local Map of String is calleeMap: Map();
		local Map of Boolean is isRoot: Map();
		local [String] is rootOrder: [];

		times blk:insts:length() { (Int is ii)
			local Int is curIdx: ii;
			match blk:insts:get(index: ii) when [
				IrInst:IrCall: local Function(String is dst, Boolean is hasDst, IrType is retType, String is callee, [IrType] is argTypes, [String] is args){
					if { hasDst && retType == IrType:Ptr && intToStrFns:has(key: callee) && args:length() == 2 && uses:get(key: dst, default: 0) == 1 } then {
						intSrcMap:set(key: dst, value: args:get(index: 1, default: ''));
						intCallIdx:set(key: dst, value: curIdx);
					}
					if { hasDst && retType == IrType:Ptr && concatFns:has(key: callee) && args:length() == 2 } then {
						local String is a0: args:get(index: 0, default: '');
						local String is a1: args:get(index: 1, default: '');
						local [String] is parts: [];
						local [Int] is cIdxs: [];

						local Boolean is fuseLeft: isRoot:get(key: a0, default: false)
							&& uses:get(key: a0, default: 0) == 1 && calleeMap:get(key: a0, default: '') == callee;
						local Boolean is fuseRight: a1 != a0 && isRoot:get(key: a1, default: false)
							&& uses:get(key: a1, default: 0) == 1 && calleeMap:get(key: a1, default: '') == callee;

						if { fuseLeft } then {
							local [String] is lp: partsMap:get(key: a0, default: []);
							local [Int] is lc: callsMap:get(key: a0, default: []);
							each lp { (String is p) parts:push(item: p); }
							range 0 lc:length() { (Int is li) cIdxs:push(item: lc:get(index: li)); }
							isRoot:set(key: a0, value: false);
						} else {
							parts:push(item: a0);
						}

						if { fuseRight } then {
							local [String] is rp: partsMap:get(key: a1, default: []);
							local [Int] is rc: callsMap:get(key: a1, default: []);
							each rp { (String is p) parts:push(item: p); }
							range 0 rc:length() { (Int is ri) cIdxs:push(item: rc:get(index: ri)); }
							isRoot:set(key: a1, value: false);
						} else {
							parts:push(item: a1);
						}

						cIdxs:push(item: curIdx);
						partsMap:set(key: dst, value: parts);
						callsMap:set(key: dst, value: cIdxs);
						calleeMap:set(key: dst, value: callee);
						isRoot:set(key: dst, value: true);
						rootOrder:push(item: dst);
					}
				},
				else: {}
			]
		}

		local Map[Int, Boolean] is deleteSet: Map();
		local Map[Int, [String]] is replaceMap: Map();
		local Map[Int, String] is replaceSigMap: Map();
		local Map[Int, String] is replaceDstMap: Map();
		each rootOrder { (String is rDst)
			if { isRoot:get(key: rDst, default: false) } then {
				local [Int] is cIdxs: callsMap:get(key: rDst, default: []);
				if { cIdxs:length() >= 2 } then {
					range 0 (cIdxs:length() - 1) { (Int is ci)
						deleteSet:set(key: cIdxs:get(index: ci), value: true);
					}
					local Int is lastIdx: cIdxs:get(index: cIdxs:length() - 1);
					local [String] is rParts: partsMap:get(key: rDst, default: []);
					local [String] is finalArgs: [];
					local String is sig: '';
					each rParts { (String is rp)
						if { intSrcMap:has(key: rp) } then {
							sig: sig . 'i';
							finalArgs:push(item: intSrcMap:get(key: rp, default: ''));
							deleteSet:set(key: intCallIdx:get(key: rp, default: -1), value: true);
						} else {
							sig: sig . 'p';
							finalArgs:push(item: rp);
						}
					}
					replaceMap:set(key: lastIdx, value: finalArgs);
					replaceSigMap:set(key: lastIdx, value: sig);
					replaceDstMap:set(key: lastIdx, value: rDst);
					if { !createdSigs:has(key: sig) } then {
						createdSigs:set(key: sig, value: true);
						neededSigs:push(item: sig);
					}
				}
			}
		}

		if { deleteSet:length() > 0 || replaceMap:length() > 0 } then {
			applyFusedBlock(blk: blk, deleteSet: deleteSet, replaceMap: replaceMap, replaceSigMap: replaceSigMap, replaceDstMap: replaceDstMap);
		}
	}

	local Function is applyFusedBlock(
		IrBlock is blk,
		Map[Int, Boolean] is deleteSet,
		Map[Int, [String]] is replaceMap,
		Map[Int, String] is replaceSigMap,
		Map[Int, String] is replaceDstMap
	){
		local [IrInst] is newInsts: [];
		local [Int] is newLines: [];
		local [Int] is newCols: [];
		range 0 blk:insts:length() { (Int is i2)
			if { !deleteSet:get(key: i2, default: false) } then {
				if { replaceMap:has(key: i2) } then {
					local [String] is rArgs: replaceMap:get(key: i2, default: []);
					local String is rSig: replaceSigMap:get(key: i2, default: '');
					local String is rDst: replaceDstMap:get(key: i2, default: '');
					local [IrType] is rTys: [];
					times rSig:length() { (Int is si)
						local String is ch: rSig:substring(start: si, end: si + 1);
						if { ch == 'i' } then {
							rTys:push(item: IrType:I64);
						} else {
							rTys:push(item: IrType:Ptr);
						}
					}
					newInsts:push(item: IrInst:IrCall(
						dst: rDst,
						hasDst: true,
						retType: IrType:Ptr,
						callee: '__spec_concat_' . rSig,
						argTypes: rTys,
						args: rArgs
					));
				} else {
					newInsts:push(item: blk:insts:get(index: i2));
				}
				newLines:push(item: blk:instLines:get(index: i2));
				newCols:push(item: blk:instCols:get(index: i2));
			}
		}
		blk:insts: newInsts;
		blk:instLines: newLines;
		blk:instCols: newCols;
	}

	local Function is fuseFunction(
		IrFunction is fn, Map of Boolean is concatFns, Map of Boolean is intToStrFns,
		Map of Boolean is createdSigs, [String] is neededSigs
	){
		if { !fnHasConcatPair(fn: fn, concatFns: concatFns) } then {
			return;
		}
		local Map of Int is uses: countUses(fn: fn);
		times fn:blocks:length() { (Int is bi)
			local IrBlock is blk: fn:blocks:get(index: bi);
			if { blkHasConcatPair(blk: blk, concatFns: concatFns) } then {
				fuseBlock(
					blk: blk, uses: uses, concatFns: concatFns, intToStrFns: intToStrFns,
					createdSigs: createdSigs, neededSigs: neededSigs
				);
			}
		}
	}

	local Function is detectConcatHelpers(IrModule is mod, Map of Boolean is concatFns, Map of Boolean is intToStrFns){
		each mod:knownConcatFns { (String is cf)
			concatFns:set(key: cf, value: true);
		}
		each mod:knownIntToStrFns { (String is inf)
			intToStrFns:set(key: inf, value: true);
		}
		times mod:functions:length() { (Int is fi)
			local IrFunction is fn: mod:functions:get(index: fi);
			local Boolean is isStrStdlib: fn:name:startsWith(prefix: 'Str_') || fn:name:startsWith(prefix: 'String_') || fn:name:startsWith(prefix: 'Buf_');
			if { isStrStdlib && isBufferConcatFn(fn: fn) && !concatFns:has(key: fn:name) } then {
				concatFns:set(key: fn:name, value: true);
				mod:knownConcatFns:push(item: fn:name);
			}
			if { isStrStdlib && isIntToStrFn(fn: fn) && !intToStrFns:has(key: fn:name) } then {
				intToStrFns:set(key: fn:name, value: true);
				mod:knownIntToStrFns:push(item: fn:name);
			}
		}
	}

	local Function of [String] is fuseRange(
		IrModule is mod, Map of Boolean is concatFns, Map of Boolean is intToStrFns, Int is sIdx, Int is eIdx
	){
		local [String] is neededSigs: [];
		local Map of Boolean is createdSigs: Map();
		range sIdx eIdx { (Int is fi)
			local IrFunction is fn: mod:functions:get(index: fi);
			if { !fn:isExternal && !fn:name:startsWith(prefix: '__spec_concat_') } then {
				fuseFunction(
					fn: fn, concatFns: concatFns, intToStrFns: intToStrFns,
					createdSigs: createdSigs, neededSigs: neededSigs
				);
			}
		}
		return neededSigs;
	}

	local Function of Task of [String] is spawnFuseWorker(
		ThreadScope is scope, IrModule is mod, Map of Boolean is concatFns, Map of Boolean is intToStrFns,
		Int is sIdx, Int is eIdx
	){
		local >>IrModule<< is modQ: ();
		local >>Map of Boolean<< is cfQ: ();
		local >>Map of Boolean<< is itQ: ();
		local >>ConcatFusionPass<< is passQ: ();
		modQ:push(item: mod);
		cfQ:push(item: concatFns);
		itQ:push(item: intToStrFns);
		passQ:push(item: :);
		return scope:spawnTyped(task: local Function of [String](){
			local ConcatFusionPass is p: passQ:pop(default: ConcatFusionPass());
			return p:fuseRange(
				mod: modQ:pop(default: IrModule()),
				concatFns: cfQ:pop(default: Map()),
				intToStrFns: itQ:pop(default: Map()),
				sIdx: sIdx,
				eIdx: eIdx
			);
		});
	}

	replace Function is runOnModule(IrModule is mod){
		local Map of Boolean is concatFns: Map();
		local Map of Boolean is intToStrFns: Map();
		detectConcatHelpers(mod: mod, concatFns: concatFns, intToStrFns: intToStrFns);
		if { concatFns:length() == 0 } then { return; }

		local [String] is neededSigs: fuseRange(
			mod: mod, concatFns: concatFns, intToStrFns: intToStrFns, sIdx: 0, eIdx: mod:functions:length()
		);
		times neededSigs:length() { (Int is ai)
			local String is sig: neededSigs:get(index: ai);
			mod:functions:push(item: buildConcatHelper(sig: sig));
		}
	}

	## Parallelizes concatenation fusion across [threads] workers and appends helpers deterministically.
	replace Function is runOnModuleScoped(IrModule is mod, ThreadScope is scope, Int is threads: 1){
		local Int is nFn: mod:functions:length();
		if { threads <= 1 || nFn <= 1 } then {
			runOnModule(mod: mod);
			return;
		}
		local Map of Boolean is concatFns: Map();
		local Map of Boolean is intToStrFns: Map();
		detectConcatHelpers(mod: mod, concatFns: concatFns, intToStrFns: intToStrFns);
		if { concatFns:length() == 0 } then { return; }

		Process:mapFreeze(m: concatFns);
		Process:mapFreeze(m: intToStrFns);
		local Int is nWorkers: if({ threads < nFn }, { threads }, { nFn });
		local Int is baseCount: nFn / nWorkers;
		local Int is rem: nFn % nWorkers;
		local [Task of [String]] is tasks: [];
		local Int is curStart: 0;
		times nWorkers { (Int is w)
			local Int is cnt: baseCount + if({ w < rem }, { 1 }, { 0 });
			local Int is sIdx: curStart;
			local Int is eIdx: curStart + cnt;
			curStart: eIdx;
			tasks:push(item: spawnFuseWorker(
				scope: scope, mod: mod, concatFns: concatFns, intToStrFns: intToStrFns, sIdx: sIdx, eIdx: eIdx
			));
		}
		local Map of Boolean is seenSigs: Map();
		local [String] is neededSigs: [];
		times tasks:length() { (Int is wi)
			local [String] is part: tasks:get(index: wi):await();
			each part { (String is sig)
				if { !seenSigs:has(key: sig) } then {
					seenSigs:set(key: sig, value: true);
					neededSigs:push(item: sig);
				}
			}
		}
		times neededSigs:length() { (Int is ai)
			local String is sig: neededSigs:get(index: ai);
			mod:functions:push(item: buildConcatHelper(sig: sig));
		}
	}
}
