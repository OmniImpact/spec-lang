#! Package base:compiler:llvm
#! Extracted helper class for IrBuilder (IrClassHelperBuilder).

Class is IrClassHelperBuilder{
	replace [String] is namespace: ['base', 'compiler', 'llvm'];

	merge [[String]] is using: [
		['base', 'compiler', 'llvm', IrBuilder],
		['base', 'compiler', 'ast', [ClassInfo, Member, MemberKind, Parameter, Type]],
		['base', 'compiler', 'checker', as SemTypes()],
		['base', 'compiler', 'lexer', Keyword],
		['base', 'compiler', 'ir', [IrType, IrInst, IrBlock, IrFunction, IrStruct]],
		['base', 'struct', [Array, Map]]
	];

	IrBuilder is b;

	replace Function is init(IrBuilder is b){
		:b: b;
	}

	Function is inheritHeldFromAncestors(
		ClassInfo is cls,
		ClassInfo is cur,
		String is sname,
		Map of String to ClassInfo is clsMap,
		Map of String to Boolean is hvis
	){
		times(count: cur:baseClasses:length(), worker: local Function(Int is bi){
			local String is bname: cur:baseClasses:get(index: bi);
			local ClassInfo is bcls: b:resolveBaseClass(cls: cur, bname: bname, clsMap: clsMap);
			local String is bKey: b:fullClassKey(cls: bcls);
			if({ bcls:name != '' && !hvis:has(key: bKey) }, {
				hvis:set(key: bKey, value: true);
				local String is bsname: b:irStructNameForClass(cls: bcls);
				times(count: bcls:members:length(), worker: local Function(Int is bmi){
					local Member is bm: bcls:members:get(index: bmi);
					if({ bm:kind == MemberKind:FIELD && bm:hasModifier(kw: Keyword:HELD) }, {
						local String is hkS: "{{sname}}:{{bm:name}}";
						if({ !b:heldFields:has(key: hkS) }, {
							local String is owner: b:heldFields:get(key: "{{bsname}}:{{bm:name}}", default: bsname);
							b:heldFields:set(key: hkS, value: owner);
							b:heldFields:set(key: "{{cls:name}}:{{bm:name}}", value: owner);
						});
					});
				});
				inheritHeldFromAncestors(cls: cls, cur: bcls, sname: sname, clsMap: clsMap, hvis: hvis);
			});
		});
	}

	Function is collectDestroyChain(ClassInfo is cls, Map of String to ClassInfo is clsMap, Map of String to Boolean is visited, Array of String is outFns){
		local String is fkey: b:fullClassKey(cls: cls);
		if({ cls:name == '' || visited:has(key: fkey) }, { return; });
		visited:set(key: fkey, value: true);
		local String is csname: b:irStructNameForClass(cls: cls);
		times(count: cls:members:length(), worker: local Function(Int is dmi){
			local Member is dm: cls:members:get(index: dmi);
			if({ dm:kind == MemberKind:METHOD && dm:name == 'destroy' && dm:params:length() == 0 && !dm:hasModifier(kw: Keyword:HELD) }, {
				outFns:add(item: csname . '_destroy');
			});
		});
		times(count: cls:baseClasses:length(), worker: local Function(Int is bi){
			local String is bname: cls:baseClasses:get(index: bi);
			local ClassInfo is bcls: b:resolveBaseClass(cls: cls, bname: bname, clsMap: clsMap);
			if({ b:fullClassKey(cls: bcls) != fkey }, {
				collectDestroyChain(cls: bcls, clsMap: clsMap, visited: visited, outFns: outFns);
			});
		});
	}

	Function is buildDestroyHelper(IrStruct is st, ClassInfo is cls, String is sname, String is destroyFn){
		local IrFunction is fn: IrFunction(name: destroyFn, retType: IrType:Void);
		fn:addParam(name: '%self', ty: IrType:Ptr);
		local IrBlock is entry: fn:addBlock(label: 'entry');
		b:curFn: fn;
		b:switchBlock(blk: entry);
		b:tmpCounter: 0;
		b:lblCounter: 0;
		b:curPoolMark: '';
		local Array of String is destroyChain: Array();
		local Map of String to Boolean is dVis: Map();
		collectDestroyChain(cls: cls, clsMap: b:clsMap, visited: dVis, outFns: destroyChain);
		local Int is di: 0;
		while({ di < destroyChain:length() }, {
			b:emit(inst: IrInst:IrCall(
				dst: '', hasDst: false, retType: IrType:Void,
				callee: destroyChain:get(index: di), argTypes: [IrType:Ptr], args: ['%self']
			));
			di++;
		});
		range(start: 2, end: st:fieldTypes:length(), worker: local Function(Int is fi){
			if({ st:fieldIsArc:get(index: fi) }, {
				local String is fptr: b:nextTmp();
				b:emit(inst: IrInst:FieldPtr(dst: fptr, objPtr: '%self', structName: st:name, fieldIndex: fi));
				local String is fval: b:nextTmp();
				b:emit(inst: IrInst:Load(dst: fval, slot: fptr, ty: IrType:Ptr));
				b:emit(inst: IrInst:Release(val: fval));
				b:emit(inst: IrInst:Store(slot: fptr, val: 'null', ty: IrType:Ptr));
			}, {
				local Int is anyArcIdx: st:fieldIndex(name: '_arc_' . st:fieldNames:get(index: fi));
				if({ anyArcIdx >= 0 }, {
					local String is tagPtr: b:nextTmp();
					b:emit(inst: IrInst:FieldPtr(dst: tagPtr, objPtr: '%self', structName: st:name, fieldIndex: anyArcIdx));
					local String is tagVal: b:nextTmp();
					b:emit(inst: IrInst:Load(dst: tagVal, slot: tagPtr, ty: IrType:I1));
					local String is relLbl: b:nextLabel(prefix: 'any_rel');
					local String is skipLbl: b:nextLabel(prefix: 'any_skip');
					b:terminate(inst: IrInst:CondBr(cond: tagVal, thenLabel: relLbl, elseLabel: skipLbl));
					local IrBlock is relBlk: fn:addBlock(label: relLbl);
					b:switchBlock(blk: relBlk);
					local String is fptr2: b:nextTmp();
					b:emit(inst: IrInst:FieldPtr(dst: fptr2, objPtr: '%self', structName: st:name, fieldIndex: fi));
					local String is fval2: b:nextTmp();
					b:emit(inst: IrInst:Load(dst: fval2, slot: fptr2, ty: IrType:Ptr));
					b:emit(inst: IrInst:Release(val: fval2));
					b:emit(inst: IrInst:Store(slot: fptr2, val: 'null', ty: IrType:Ptr));
					b:emit(inst: IrInst:Store(slot: tagPtr, val: 'false', ty: IrType:I1));
					b:terminate(inst: IrInst:Br(target: skipLbl));
					local IrBlock is skipBlk: fn:addBlock(label: skipLbl);
					b:switchBlock(blk: skipBlk);
				});
			});
		});
		b:terminate(inst: IrInst:Ret(hasVal: false, val: '', ty: IrType:Void));
		b:mod:addFunction(fn: fn);
	}

	Function is collectVisitChain(ClassInfo is cls, Map of String to ClassInfo is clsMap, Map of String to Boolean is visited, Array of String is outFns){
		local String is fkey: b:fullClassKey(cls: cls);
		if({ cls:name == '' || visited:has(key: fkey) }, { return; });
		visited:set(key: fkey, value: true);
		local String is csname: b:irStructNameForClass(cls: cls);
		times(count: cls:members:length(), worker: local Function(Int is vmi){
			local Member is vm: cls:members:get(index: vmi);
			if({ vm:kind == MemberKind:METHOD && vm:name == 'visitArc' && vm:params:length() == 1 && !vm:hasModifier(kw: Keyword:HELD) }, {
				outFns:add(item: csname . '_visitArc');
			});
		});
		times(count: cls:baseClasses:length(), worker: local Function(Int is bi){
			local String is bname: cls:baseClasses:get(index: bi);
			local ClassInfo is bcls: b:resolveBaseClass(cls: cls, bname: bname, clsMap: clsMap);
			if({ b:fullClassKey(cls: bcls) != fkey }, {
				collectVisitChain(cls: bcls, clsMap: clsMap, visited: visited, outFns: outFns);
			});
		});
	}

	Function is buildVisitHelper(IrStruct is st, ClassInfo is cls, String is sname, String is visitFn){
		local IrFunction is fn: IrFunction(name: visitFn, retType: IrType:Void);
		fn:addParam(name: '%self', ty: IrType:Ptr);
		fn:addParam(name: '%cb', ty: IrType:Ptr);
		local IrBlock is entry: fn:addBlock(label: 'entry');
		b:curFn: fn;
		b:switchBlock(blk: entry);
		b:tmpCounter: 0;
		b:lblCounter: 0;
		b:curPoolMark: '';
		local Array of String is visitChain: Array();
		local Map of String to Boolean is vVis: Map();
		collectVisitChain(cls: cls, clsMap: b:clsMap, visited: vVis, outFns: visitChain);
		if({ visitChain:length() > 0 }, {
			local String is cbAddr: b:nextTmp();
			b:emit(inst: IrInst:IrCast(dst: cbAddr, val: '%cb', fromType: IrType:Ptr, toType: IrType:I64));
			local Int is vi: 0;
			while({ vi < visitChain:length() }, {
				b:emit(inst: IrInst:IrCall(
					dst: '', hasDst: false, retType: IrType:Void,
					callee: visitChain:get(index: vi), argTypes: [IrType:Ptr, IrType:I64], args: ['%self', cbAddr]
				));
				vi++;
			});
		});
		range(start: 2, end: st:fieldTypes:length(), worker: local Function(Int is fi){
			if({ st:fieldIsArc:get(index: fi) }, {
				local String is fptr: b:nextTmp();
				b:emit(inst: IrInst:FieldPtr(dst: fptr, objPtr: '%self', structName: st:name, fieldIndex: fi));
				local String is fval: b:nextTmp();
				b:emit(inst: IrInst:Load(dst: fval, slot: fptr, ty: IrType:Ptr));
				local String is faddr: b:nextTmp();
				b:emit(inst: IrInst:IrCast(dst: faddr, val: fval, fromType: IrType:Ptr, toType: IrType:I64));
				local String is nz: b:nextTmp();
				b:emit(inst: IrInst:Cmp(dst: nz, op: '!=', lhs: faddr, rhs: '0', ty: IrType:I64));
				local String is callLbl: b:nextLabel(prefix: 'vis_call');
				local String is nextLbl: b:nextLabel(prefix: 'vis_next');
				b:terminate(inst: IrInst:CondBr(cond: nz, thenLabel: callLbl, elseLabel: nextLbl));
				local IrBlock is callBlk: fn:addBlock(label: callLbl);
				b:switchBlock(blk: callBlk);
				b:emit(inst: IrInst:IndirectCall(dst: '', hasDst: false, retType: IrType:Void, fnPtr: '%cb', argTypes: [IrType:I64], args: [faddr]));
				b:terminate(inst: IrInst:Br(target: nextLbl));
				local IrBlock is nextBlk: fn:addBlock(label: nextLbl);
				b:switchBlock(blk: nextBlk);
			}, {
				local Int is anyArcIdx: st:fieldIndex(name: '_arc_' . st:fieldNames:get(index: fi));
				if({ anyArcIdx >= 0 }, {
					local String is tagPtr: b:nextTmp();
					b:emit(inst: IrInst:FieldPtr(dst: tagPtr, objPtr: '%self', structName: st:name, fieldIndex: anyArcIdx));
					local String is tagVal: b:nextTmp();
					b:emit(inst: IrInst:Load(dst: tagVal, slot: tagPtr, ty: IrType:I1));
					local String is vChkLbl: b:nextLabel(prefix: 'any_vchk');
					local String is vCallLbl: b:nextLabel(prefix: 'any_vcall');
					local String is vSkipLbl: b:nextLabel(prefix: 'any_vskip');
					b:terminate(inst: IrInst:CondBr(cond: tagVal, thenLabel: vChkLbl, elseLabel: vSkipLbl));
					local IrBlock is vChkBlk: fn:addBlock(label: vChkLbl);
					b:switchBlock(blk: vChkBlk);
					local String is fptr2: b:nextTmp();
					b:emit(inst: IrInst:FieldPtr(dst: fptr2, objPtr: '%self', structName: st:name, fieldIndex: fi));
					local String is fval2: b:nextTmp();
					b:emit(inst: IrInst:Load(dst: fval2, slot: fptr2, ty: IrType:Ptr));
					local String is faddr2: b:nextTmp();
					b:emit(inst: IrInst:IrCast(dst: faddr2, val: fval2, fromType: IrType:Ptr, toType: IrType:I64));
					local String is nz2: b:nextTmp();
					b:emit(inst: IrInst:Cmp(dst: nz2, op: '!=', lhs: faddr2, rhs: '0', ty: IrType:I64));
					b:terminate(inst: IrInst:CondBr(cond: nz2, thenLabel: vCallLbl, elseLabel: vSkipLbl));
					local IrBlock is vCallBlk: fn:addBlock(label: vCallLbl);
					b:switchBlock(blk: vCallBlk);
					b:emit(inst: IrInst:IndirectCall(dst: '', hasDst: false, retType: IrType:Void, fnPtr: '%cb', argTypes: [IrType:I64], args: [faddr2]));
					b:terminate(inst: IrInst:Br(target: vSkipLbl));
					local IrBlock is vSkipBlk: fn:addBlock(label: vSkipLbl);
					b:switchBlock(blk: vSkipBlk);
				});
			});
		});
		b:terminate(inst: IrInst:Ret(hasVal: false, val: '', ty: IrType:Void));
		b:mod:addFunction(fn: fn);
	}

	## Typed SpecErrorHandler dispatch: for a class with
	## several handlers, the canonical '<S>_SpecErrorHandler' symbol is the
	## DISPATCHER — it reads the raised error's kind value and routes by
	## pointer identity against each kind enum's interned variant
	## singletons (the same primitive the match lowering uses), most
	## specific first; the bare-SpecError catch-all runs when no kind
	## matches; with no catch-all the dispatcher returns false (unhandled
	## → re-raise). Individual handlers live at '<S>_SpecErrorHandler_<n>'
	## (n = 1-based declaration index) — exactly the call-site overload
	## suffix scheme and the vtable's per-overload keys — so the unwind
	## walk and the vtable bind the canonical slot unchanged.
	Function is buildSpecErrorHandlerDispatcher(ClassInfo is cls, String is sname){
		local [Member] is handlers: [];
		times(count: cls:members:length(), worker: local Function(Int is hmi){
			local Member is m: cls:members:get(index: hmi);
			if({ m:kind == MemberKind:METHOD && m:name == 'SpecErrorHandler' && !m:hasModifier(kw: Keyword:HELD) }, {
				handlers:push(item: m);
			});
		});
		if({ handlers:length() == 0 }, { return; });
		if({ handlers:length() == 1 }, {
			# A lone catch-all needs no dispatcher; a lone KINDED handler
			# does (it must not swallow non-matching kinds).
			local [Parameter] is onlyParams: handlers:get(index: 0):params;
			if({ onlyParams:length() == 0 || onlyParams:get(index: 0):paramType:name == 'SpecError' }, { return; });
		});
		local IrStruct is specErrSt: b:mod:findStruct(name: 'SpecError');
		local Int is kindIdx: -1;
		if({ specErrSt:name != '' }, {
			kindIdx: specErrSt:fieldIndex(name: 'kind');
		});
		local IrFunction is fn: IrFunction(name: sname . '_SpecErrorHandler', retType: IrType:I1);
		fn:sourceFile: cls:sourceFile;
		fn:addParam(name: '%self', ty: IrType:Ptr);
		fn:addParam(name: '%err', ty: IrType:Ptr);
		local IrBlock is entry: fn:addBlock(label: 'entry');
		b:curFn: fn;
		b:switchBlock(blk: entry);
		b:tmpCounter: 0;
		b:lblCounter: 0;
		b:curPoolMark: '';
		b:curFnErrHandlerCallee: '';
		b:curFnErrPushedSlot: '';
		b:curFnUsesDefer: false;
		b:curFnDeferExitRan: false;
		b:curInlineCatchLbl: '';

		local String is kindVal: '';
		if({ kindIdx >= 0 }, {
			local String is kindPtr: b:nextTmp();
			b:emit(inst: IrInst:FieldPtr(dst: kindPtr, objPtr: '%err', structName: 'SpecError', fieldIndex: kindIdx));
			local String is kv: b:nextTmp();
			b:emit(inst: IrInst:Load(dst: kv, slot: kindPtr, ty: IrType:Ptr));
			kindVal: kv;
		});

		local [Member] is kinded: [];
		local Array of String is kindedTypes: Array();
		local Int is catchAllIdx: -1;
		times(count: handlers:length(), worker: local Function(Int is hi){
			local Member is m: handlers:get(index: hi);
			if({ m:params:length() == 1 }, {
				local Type is pt: m:params:get(index: 0):paramType;
				# The bare 'SpecError' (no type params) is the catch-all.
				# A kinded parameter arrives under the specializer's
				# mangled instantiation name ('SpecError__Pk') or, before
				# specialization spellings, 'SpecError:K' / 'SpecError of K'.
				if({ pt:name == 'SpecError' && pt:params:length() == 0 }, {
					catchAllIdx: hi;
				}, {
					local String is k: '';
					if({ pt:name == 'SpecError' && pt:params:length() >= 1 }, {
						k: pt:params:get(index: 0):name;
					}, {
						if({ pt:name:startsWith(prefix: 'SpecError__') }, {
							k: pt:name:substring(start: 11, end: pt:name:length());
						}, {
							if({ pt:name:startsWith(prefix: 'SpecError:') }, {
								k: pt:name:substring(start: 10, end: pt:name:length());
							}, {
								if({ pt:name:startsWith(prefix: 'SpecError of ') }, {
									k: pt:name:substring(start: 13, end: pt:name:length());
								});
							});
						});
					});
					if({ k != '' }, {
						kinded:push(item: m);
						kindedTypes:add(item: k);
					});
				});
			});
		});

		local String is doneLbl: b:nextLabel(prefix: 'eh_tail');
		if({ kindIdx < 0 || kinded:length() == 0 }, {
			b:terminate(inst: IrInst:Br(target: doneLbl));
		}, {
			emitKindedErrorHandlerChain(sname: sname, kindVal: kindVal, kindedTypes: kindedTypes, doneLbl: doneLbl);
		});
		local IrBlock is tailBlk: b:curFn:addBlock(label: doneLbl);
		b:switchBlock(blk: tailBlk);
		if({ catchAllIdx >= 0 }, {
			local String is cres: b:nextTmp();
			b:emit(inst: IrInst:IrCall(
				dst: cres, hasDst: true, retType: IrType:I1,
				callee: "{{sname}}_SpecErrorHandler_{{(catchAllIdx + 1)}}",
				argTypes: [IrType:Ptr, IrType:Ptr], args: ['%self', '%err']
			));
			b:terminate(inst: IrInst:Ret(hasVal: true, val: cres, ty: IrType:I1));
		}, {
			local String is fv: b:emitDefaultVal(ty: IrType:I1);
			b:terminate(inst: IrInst:Ret(hasVal: true, val: fv, ty: IrType:I1));
		});
		b:mod:addFunction(fn: fn);
	}

	local Function is emitKindedErrorHandlerChain(String is sname, String is kindVal, Array of String is kindedTypes, String is doneLbl){
		local String is curLbl: b:nextLabel(prefix: 'eh_chk');
		b:terminate(inst: IrInst:Br(target: curLbl));
		local Int is ki: 0;
		while({ ki < kindedTypes:length() }, {
			local IrBlock is chkBlk: b:curFn:addBlock(label: curLbl);
			b:switchBlock(blk: chkBlk);
			local String is k: kindedTypes:get(index: ki, default: '');
			# The kind enum's variants: the desugared class model holds
			# them as HELD fields; their singleton getters are
			# '<Enum>_<Variant>__ensure' (the match-lowering primitive).
			local ClassInfo is kcls: b:clsMap:get(key: k, default: ClassInfo(name: '', baseClass: '', members: []));
			local Array of String is variants: Array();
			times(count: kcls:members:length(), worker: local Function(Int is vmi){
				local Member is vm: kcls:members:get(index: vmi);
				if({ vm:kind == MemberKind:FIELD && vm:hasModifier(kw: Keyword:HELD) }, {
					variants:add(item: vm:name);
				});
			});
			local String is afterLbl: b:nextLabel(prefix: 'eh_next');
			# The variant compare chain is loop-carried: each variant's
			# else target IS the next variant's block label.
			local String is vCurLbl: curLbl;
			times(count: variants:length(), worker: local Function(Int is vi){
				local String is vName: variants:get(index: vi, default: '');
				local String is getter: "{{k}}_{{vName}}__ensure";
				if({ vi > 0 }, {
					local IrBlock is vBlk: b:curFn:addBlock(label: vCurLbl);
					b:switchBlock(blk: vBlk);
				});
				local String is v: b:nextTmp();
				b:emit(inst: IrInst:IrCall(dst: v, hasDst: true, retType: IrType:Ptr, callee: getter, argTypes: [], args: []));
				b:emit(inst: IrInst:Release(val: v));
				local String is eq: b:nextTmp();
				b:emit(inst: IrInst:Cmp(dst: eq, op: '==', lhs: kindVal, rhs: v, ty: IrType:Ptr));
				local String is hitLbl: b:nextLabel(prefix: 'eh_hit');
				local Boolean is lastV: vi == variants:length() - 1;
				local String is vNxtLbl: if({ lastV }, { afterLbl }, { b:nextLabel(prefix: 'eh_vchk') });
				b:terminate(inst: IrInst:CondBr(cond: eq, thenLabel: hitLbl, elseLabel: vNxtLbl));
				local IrBlock is hitBlk: b:curFn:addBlock(label: hitLbl);
				b:switchBlock(blk: hitBlk);
				local String is hres: b:nextTmp();
				b:emit(inst: IrInst:IrCall(
					dst: hres, hasDst: true, retType: IrType:I1,
					callee: "{{sname}}_SpecErrorHandler_{{(ki + 1)}}",
					argTypes: [IrType:Ptr, IrType:Ptr], args: ['%self', '%err']
				));
				b:terminate(inst: IrInst:Ret(hasVal: true, val: hres, ty: IrType:I1));
				vCurLbl: vNxtLbl;
			});
			if({ variants:length() == 0 }, {
				b:terminate(inst: IrInst:Br(target: afterLbl));
			});
			local IrBlock is nextBlk: b:curFn:addBlock(label: afterLbl);
			b:switchBlock(blk: nextBlk);
			ki++;
			if({ ki < kindedTypes:length() }, {
				local String is nxt: b:nextLabel(prefix: 'eh_chk');
				b:terminate(inst: IrInst:Br(target: nxt));
				curLbl: nxt;
			}, {
				b:terminate(inst: IrInst:Br(target: doneLbl));
			});
		});
	}

	Function is buildMainEntry(String is entryClass){
		local IrFunction is mainFn: IrFunction(name: 'main', retType: IrType:I64);
		mainFn:addParam(name: '%argc', ty: IrType:I64);
		mainFn:addParam(name: '%argv', ty: IrType:Ptr);
		local IrBlock is entry: mainFn:addBlock(label: 'entry');
		b:curFn: mainFn;
		b:switchBlock(blk: entry);
		b:tmpCounter: 0;
		b:emitPoolEnter();

		# Raw argc/argv go into TLS slots 12/13; the pure-Spec args helper
		# reads them and constructs the map. Replaces the prelude's
		# spec_cli_args_map C-to-Spec map-construction call.
		local String is tlsArgc: b:nextTmp();
		b:emit(inst: IrInst:ConstInt(dst: tlsArgc, value: 12));
		b:emit(inst: IrInst:IrCall(
			dst: '', hasDst: false, retType: IrType:Void,
			callee: '__spec_mem_tls_set_i64', argTypes: [IrType:I64, IrType:I64], args: [tlsArgc, '%argc']
		));
		local String is tlsArgv: b:nextTmp();
		b:emit(inst: IrInst:ConstInt(dst: tlsArgv, value: 13));
		local String is argvInt: b:nextTmp();
		b:emit(inst: IrInst:IrCast(dst: argvInt, val: '%argv', fromType: IrType:Ptr, toType: IrType:I64));
		b:emit(inst: IrInst:IrCall(
			dst: '', hasDst: false, retType: IrType:Void,
			callee: '__spec_mem_tls_set_i64', argTypes: [IrType:I64, IrType:I64], args: [tlsArgv, argvInt]
		));
		local String is argsMap: b:nextTmp();
		b:emit(inst: IrInst:IrCall(
			dst: argsMap, hasDst: true, retType: IrType:Ptr,
			callee: 'CliArgs_fromGlobals', argTypes: [IrType:Ptr], args: ['null']
		));

		# Allocate entry object and call the resolved entry init
		local String is obj: b:nextTmp();
		b:emit(inst: IrInst:AllocObj(dst: obj, structName: entryClass, destroyFn: b:destroyFnFor(structName: entryClass)));
		local String is initOwner: entryClass;
		if({ b:entryInitOwner != '' }, {
			initOwner: b:cStructName(qname: b:clsQNameMap:get(key: b:entryInitOwner, default: b:entryInitOwner));
		});
		local String is initSuf: if({ b:entryInitOverloadIndex > 0 }, { "_{{(b:entryInitOverloadIndex + 1)}}" }, { '' });
		if({ b:entryInitTakesMap }, {
			local [IrType] is initArgTypes: [IrType:Ptr, IrType:Ptr];
			local [String] is initArgs: [obj, argsMap];
			b:emit(inst: IrInst:IrCall(
				dst: '', hasDst: false, retType: IrType:Void,
				callee: "{{initOwner}}_init{{initSuf}}", argTypes: initArgTypes, args: initArgs
			));
		}, {
			local [IrType] is initArgTypes: [IrType:Ptr];
			local [String] is initArgs: [obj];
			b:emit(inst: IrInst:IrCall(
				dst: '', hasDst: false, retType: IrType:Void,
				callee: "{{initOwner}}_init{{initSuf}}", argTypes: initArgTypes, args: initArgs
			));
		});
		b:emit(inst: IrInst:IrCall(dst: '', hasDst: false, retType: IrType:Void, callee: 'spec_drain_async_tasks', argTypes: [], args: []));
		if({ b:clsQNameMap:has(key: 'Pool') }, {
			b:emit(inst: IrInst:IrCall(dst: '', hasDst: false, retType: IrType:Void, callee: 'Pool_panicPending', argTypes: [IrType:Ptr], args: ['null']));
		});
		b:emitPoolExit();
		# argsMap/obj are claim-owned: the pool drain releases them (spec_pool_unclaim_addr
		# pairing) — explicit releases here would double-decrement.
		b:curPoolMark: '';
		local String is zero: b:nextTmp();
		b:emit(inst: IrInst:ConstInt(dst: zero, value: 0));
		b:terminate(inst: IrInst:Ret(hasVal: true, val: zero, ty: IrType:I64));
		b:mod:addFunction(fn: mainFn);
	}

	Function is collectAncestors(ClassInfo is cls, Map of String to Boolean is seen, Array of String is out){
		local String is selfKey: b:fullClassKey(cls: cls);
		times(count: cls:baseClasses:length(), worker: local Function(Int is bi){
			local String is bn: cls:baseClasses:get(index: bi);
			if({ bn != '' }, {
				local ClassInfo is bcls: b:resolveBaseClass(cls: cls, bname: bn, clsMap: b:clsMap);
				local String is bKey: b:fullClassKey(cls: bcls);
				if({ bKey != selfKey && !seen:has(key: bKey) }, {
					seen:set(key: bKey, value: true);
					out:add(item: bn);
					collectAncestors(cls: bcls, seen: seen, out: out);
				}, {
					if({ bKey == selfKey && !seen:has(key: bn) }, {
						seen:set(key: bn, value: true);
						out:add(item: bn);
					});
				});
			});
		});
	}

	Function is buildRttiHelpers([ClassInfo] is allClasses){
		buildIsSubclassOfHelper(allClasses: allClasses);
		local Int is nullScalarStrId: b:mod:internStringLiteral(value: 'null/scalar');
		buildCastCheckHelper(nullScalarStrId: nullScalarStrId);
		buildPtrCheckHelper(nullScalarStrId: nullScalarStrId);
	}

	local Function is buildIsSubclassOfHelper([ClassInfo] is allClasses){
		# spec_is_subclass_of(ptr %actual, ptr %target) -> i1
		local IrFunction is subFn: IrFunction(name: 'spec_is_subclass_of', retType: IrType:I1);
		subFn:addParam(name: '%actual', ty: IrType:Ptr);
		subFn:addParam(name: '%target', ty: IrType:Ptr);
		local IrBlock is entry: subFn:addBlock(label: 'entry');
		b:curFn: subFn;
		b:switchBlock(blk: entry);
		b:tmpCounter: 0;
		b:lblCounter: 0;
		b:curPoolMark: '';

		local String is aNull: b:nextTmp();
		b:emit(inst: IrInst:Cmp(dst: aNull, op: '==', lhs: '%actual', rhs: 'null', ty: IrType:Ptr));
		local String is tNull: b:nextTmp();
		b:emit(inst: IrInst:Cmp(dst: tNull, op: '==', lhs: '%target', rhs: 'null', ty: IrType:Ptr));
		local String is eitherNull: b:nextTmp();
		b:emit(inst: IrInst:BinOp(dst: eitherNull, op: '|', lhs: aNull, rhs: tNull, ty: IrType:I1));
		local String is retFalseLbl: b:nextLabel(prefix: 'rtti_false');
		local String is nonNullLbl: b:nextLabel(prefix: 'rtti_nn');
		b:terminate(inst: IrInst:CondBr(cond: eitherNull, thenLabel: retFalseLbl, elseLabel: nonNullLbl));

		local IrBlock is nnBlk: subFn:addBlock(label: nonNullLbl);
		b:switchBlock(blk: nnBlk);
		local String is retTrueLbl: b:nextLabel(prefix: 'rtti_true');
		local String is eqSelf: b:nextTmp();
		b:emit(inst: IrInst:IrCall(
			dst: eqSelf, hasDst: true, retType: IrType:I1,
			callee: '__spec_cstr_eq', argTypes: [IrType:Ptr, IrType:Ptr], args: ['%actual', '%target']
		));
		local String is chkAnyLbl: b:nextLabel(prefix: 'rtti_any');
		b:terminate(inst: IrInst:CondBr(cond: eqSelf, thenLabel: retTrueLbl, elseLabel: chkAnyLbl));

		local IrBlock is anyBlk: subFn:addBlock(label: chkAnyLbl);
		b:switchBlock(blk: anyBlk);
		local Int is anyStrId: b:mod:internStringLiteral(value: 'Any');
		local String is anyPtr: b:nextTmp();
		b:emit(inst: IrInst:GlobalAddr(dst: anyPtr, globalName: ".str.{{anyStrId}}"));
		local String is eqAny: b:nextTmp();
		b:emit(inst: IrInst:IrCall(
			dst: eqAny, hasDst: true, retType: IrType:I1,
			callee: '__spec_cstr_eq', argTypes: [IrType:Ptr, IrType:Ptr], args: ['%target', anyPtr]
		));
		local String is chkStrLbl: b:nextLabel(prefix: 'rtti_str');
		b:terminate(inst: IrInst:CondBr(cond: eqAny, thenLabel: retTrueLbl, elseLabel: chkStrLbl));

		local IrBlock is strBlk: subFn:addBlock(label: chkStrLbl);
		b:switchBlock(blk: strBlk);
		local Int is strStrId: b:mod:internStringLiteral(value: 'Stringable');
		local String is strPtr: b:nextTmp();
		b:emit(inst: IrInst:GlobalAddr(dst: strPtr, globalName: ".str.{{strStrId}}"));
		local String is eqStr: b:nextTmp();
		b:emit(inst: IrInst:IrCall(
			dst: eqStr, hasDst: true, retType: IrType:I1,
			callee: '__spec_cstr_eq', argTypes: [IrType:Ptr, IrType:Ptr], args: ['%target', strPtr]
		));
		local String is nextChkLbl: b:nextLabel(prefix: 'rtti_cls');
		b:terminate(inst: IrInst:CondBr(cond: eqStr, thenLabel: retTrueLbl, elseLabel: nextChkLbl));

		local IrBlock is curChkBlk: subFn:addBlock(label: nextChkLbl);
		b:switchBlock(blk: curChkBlk);
		emitRttiClassAncestorChecks(subFn: subFn, allClasses: allClasses, retTrueLbl: retTrueLbl);
		b:terminate(inst: IrInst:Br(target: retFalseLbl));

		local IrBlock is trueBlk: subFn:addBlock(label: retTrueLbl);
		b:switchBlock(blk: trueBlk);
		local String is tVal: b:nextTmp();
		b:emit(inst: IrInst:ConstBool(dst: tVal, value: true));
		b:terminate(inst: IrInst:Ret(hasVal: true, val: tVal, ty: IrType:I1));

		local IrBlock is falseBlk: subFn:addBlock(label: retFalseLbl);
		b:switchBlock(blk: falseBlk);
		local String is fVal: b:nextTmp();
		b:emit(inst: IrInst:ConstBool(dst: fVal, value: false));
		b:terminate(inst: IrInst:Ret(hasVal: true, val: fVal, ty: IrType:I1));
		b:mod:addFunction(fn: subFn);
	}

	local Function is emitRttiClassAncestorChecks(IrFunction is subFn, [ClassInfo] is allClasses, String is retTrueLbl){
		times(count: allClasses:length(), worker: local Function(Int is ci){
			local ClassInfo is cls: allClasses:get(index: ci);
			if({ b:isStdlibClass(cls: cls) && cls:baseClasses:length() == 0 }, { return; });
			local Array of String is ancs: Array();
			collectAncestors(cls: cls, seen: Map(), out: ancs);
			if({ b:specBaseMap:has(key: cls:qualifiedName()) }, {
				local String is genBase: b:specBaseMap:get(key: cls:qualifiedName(), default: '');
				if({ genBase != '' }, {
					ancs:add(item: genBase);
				});
			});
			if({ ancs:length() == 0 }, { return; });
			local Int is qnId: b:mod:internStringLiteral(value: cls:qualifiedName());
			local String is qnPtr: b:nextTmp();
			b:emit(inst: IrInst:GlobalAddr(dst: qnPtr, globalName: ".str.{{qnId}}"));
			local String is eqCls: b:nextTmp();
			b:emit(inst: IrInst:IrCall(
				dst: eqCls, hasDst: true, retType: IrType:I1,
				callee: '__spec_cstr_eq', argTypes: [IrType:Ptr, IrType:Ptr], args: ['%actual', qnPtr]
			));
			local String is matchClsLbl: b:nextLabel(prefix: 'rtti_m');
			local String is skipClsLbl: b:nextLabel(prefix: 'rtti_n');
			b:terminate(inst: IrInst:CondBr(cond: eqCls, thenLabel: matchClsLbl, elseLabel: skipClsLbl));

			local IrBlock is mBlk: subFn:addBlock(label: matchClsLbl);
			b:switchBlock(blk: mBlk);
			times(count: ancs:length(), worker: local Function(Int is ai){
				local String is aname: ancs:get(index: ai, default: '');
				local Int is aId: b:mod:internStringLiteral(value: aname);
				local String is aPtr: b:nextTmp();
				b:emit(inst: IrInst:GlobalAddr(dst: aPtr, globalName: ".str.{{aId}}"));
				local String is eqAnc: b:nextTmp();
				b:emit(inst: IrInst:IrCall(
					dst: eqAnc, hasDst: true, retType: IrType:I1,
					callee: '__spec_cstr_eq', argTypes: [IrType:Ptr, IrType:Ptr], args: ['%target', aPtr]
				));
				local String is nextAncLbl: b:nextLabel(prefix: 'rtti_a');
				b:terminate(inst: IrInst:CondBr(cond: eqAnc, thenLabel: retTrueLbl, elseLabel: nextAncLbl));
				local IrBlock is aBlk: subFn:addBlock(label: nextAncLbl);
				b:switchBlock(blk: aBlk);
			});
			b:terminate(inst: IrInst:Br(target: skipClsLbl));

			local IrBlock is curChkBlk: subFn:addBlock(label: skipClsLbl);
			b:switchBlock(blk: curChkBlk);
		});
	}

	local Function is buildCastCheckHelper(Int is nullScalarStrId){
		# spec_cast_check(ptr %obj, ptr %target) -> ptr
		local IrFunction is ccFn: IrFunction(name: 'spec_cast_check', retType: IrType:Ptr);
		ccFn:addParam(name: '%obj', ty: IrType:Ptr);
		ccFn:addParam(name: '%target', ty: IrType:Ptr);
		local IrBlock is ccEntry: ccFn:addBlock(label: 'entry');
		b:curFn: ccFn;
		b:switchBlock(blk: ccEntry);
		b:tmpCounter: 0;
		b:lblCounter: 0;
		local String is objAddr: b:nextTmp();
		b:emit(inst: IrInst:IrCast(dst: objAddr, val: '%obj', fromType: IrType:Ptr, toType: IrType:I64));
		local String is minObjAddr: b:nextTmp();
		b:emit(inst: IrInst:ConstInt(dst: minObjAddr, value: 4096));
		local String is isBadPtr: b:nextTmp();
		b:emit(inst: IrInst:Cmp(dst: isBadPtr, op: 'u<', lhs: objAddr, rhs: minObjAddr, ty: IrType:I64));
		local String is ccNullLbl: b:nextLabel(prefix: 'cc_null');
		local String is ccChkLbl: b:nextLabel(prefix: 'cc_chk');
		b:terminate(inst: IrInst:CondBr(cond: isBadPtr, thenLabel: ccNullLbl, elseLabel: ccChkLbl));

		local IrBlock is ccNullBlk: ccFn:addBlock(label: ccNullLbl);
		b:switchBlock(blk: ccNullBlk);
		local String is nsPtr: b:nextTmp();
		b:emit(inst: IrInst:GlobalAddr(dst: nsPtr, globalName: ".str.{{nullScalarStrId}}"));
		b:emit(inst: IrInst:IrCall(
			dst: '', hasDst: false, retType: IrType:Void,
			callee: 'spec_panic_cast', argTypes: [IrType:Ptr, IrType:Ptr], args: [nsPtr, '%target']
		));
		b:terminate(inst: IrInst:Ret(hasVal: true, val: '%obj', ty: IrType:Ptr));

		local IrBlock is ccChkBlk: ccFn:addBlock(label: ccChkLbl);
		b:switchBlock(blk: ccChkBlk);
		local String is actualType: b:nextTmp();
		b:emit(inst: IrInst:Load(dst: actualType, slot: '%obj', ty: IrType:Ptr));
		local String is ok: b:nextTmp();
		b:emit(inst: IrInst:IrCall(
			dst: ok, hasDst: true, retType: IrType:I1,
			callee: 'spec_is_subclass_of', argTypes: [IrType:Ptr, IrType:Ptr], args: [actualType, '%target']
		));
		local String is ccOkLbl: b:nextLabel(prefix: 'cc_ok');
		local String is ccFailLbl: b:nextLabel(prefix: 'cc_fail');
		b:terminate(inst: IrInst:CondBr(cond: ok, thenLabel: ccOkLbl, elseLabel: ccFailLbl));

		local IrBlock is ccFailBlk: ccFn:addBlock(label: ccFailLbl);
		b:switchBlock(blk: ccFailBlk);
		b:emit(inst: IrInst:IrCall(
			dst: '', hasDst: false, retType: IrType:Void,
			callee: 'spec_panic_cast', argTypes: [IrType:Ptr, IrType:Ptr], args: [actualType, '%target']
		));
		b:terminate(inst: IrInst:Ret(hasVal: true, val: '%obj', ty: IrType:Ptr));

		local IrBlock is ccOkBlk: ccFn:addBlock(label: ccOkLbl);
		b:switchBlock(blk: ccOkBlk);
		b:terminate(inst: IrInst:Ret(hasVal: true, val: '%obj', ty: IrType:Ptr));
		b:mod:addFunction(fn: ccFn);
	}

	local Function is buildPtrCheckHelper(Int is nullScalarStrId){
		# spec_ptr_check(ptr %obj, ptr %target) -> ptr (for Any -> Buf/Array/Map downcasts)
		local IrFunction is pcFn: IrFunction(name: 'spec_ptr_check', retType: IrType:Ptr);
		pcFn:addParam(name: '%obj', ty: IrType:Ptr);
		pcFn:addParam(name: '%target', ty: IrType:Ptr);
		local IrBlock is pcEntry: pcFn:addBlock(label: 'entry');
		b:curFn: pcFn;
		b:switchBlock(blk: pcEntry);
		b:tmpCounter: 0;
		b:lblCounter: 0;
		local String is pcAddr: b:nextTmp();
		b:emit(inst: IrInst:IrCast(dst: pcAddr, val: '%obj', fromType: IrType:Ptr, toType: IrType:I64));
		local String is pcMinAddr: b:nextTmp();
		b:emit(inst: IrInst:ConstInt(dst: pcMinAddr, value: 4096));
		local String is pcBad: b:nextTmp();
		b:emit(inst: IrInst:Cmp(dst: pcBad, op: 'u<', lhs: pcAddr, rhs: pcMinAddr, ty: IrType:I64));
		local String is pcFailLbl: b:nextLabel(prefix: 'pc_fail');
		local String is pcOkLbl: b:nextLabel(prefix: 'pc_ok');
		b:terminate(inst: IrInst:CondBr(cond: pcBad, thenLabel: pcFailLbl, elseLabel: pcOkLbl));

		local IrBlock is pcFailBlk: pcFn:addBlock(label: pcFailLbl);
		b:switchBlock(blk: pcFailBlk);
		local String is pcNsPtr: b:nextTmp();
		b:emit(inst: IrInst:GlobalAddr(dst: pcNsPtr, globalName: ".str.{{nullScalarStrId}}"));
		b:emit(inst: IrInst:IrCall(
			dst: '', hasDst: false, retType: IrType:Void,
			callee: 'spec_panic_cast', argTypes: [IrType:Ptr, IrType:Ptr], args: [pcNsPtr, '%target']
		));
		b:terminate(inst: IrInst:Ret(hasVal: true, val: '%obj', ty: IrType:Ptr));

		local IrBlock is pcOkBlk: pcFn:addBlock(label: pcOkLbl);
		b:switchBlock(blk: pcOkBlk);
		b:terminate(inst: IrInst:Ret(hasVal: true, val: '%obj', ty: IrType:Ptr));
		b:mod:addFunction(fn: pcFn);
	}

	Function is emitFieldDefaults(ClassInfo is cls, Map of String to Boolean is seen){
		local String is clsKey: '@cls:' . b:fullClassKey(cls: cls);
		if({ seen:has(key: clsKey) }, { return; });
		seen:set(key: clsKey, value: true);
		times(count: cls:baseClasses:length(), worker: local Function(Int is bi){
			local String is bname: cls:baseClasses:get(index: bi);
			local Boolean is isEnclosing: cls:outerName != '' && (cls:outerName == bname || cls:outerName:endsWith(suffix: ':' . bname));
			local ClassInfo is bcls: b:resolveBaseClass(cls: cls, bname: bname, clsMap: b:clsMap);
			if({ b:fullClassKey(cls: bcls) != b:fullClassKey(cls: cls) }, {
				local Boolean is bIsEnum: false;
				times(count: bcls:baseClasses:length(), worker: local Function(Int is ebi){
					if({ bcls:baseClasses:get(index: ebi) == 'Enum' }, { bIsEnum: true; });
				});
				if({ !isEnclosing || bIsEnum }, {
					emitFieldDefaults(cls: bcls, seen: seen);
				});
			});
		});
		local IrStruct is st: b:mod:findStruct(name: b:currentClass);
		# Initialize synthetic _import_* backing fields BEFORE user field
		# defaults so field initializers can safely call methods on
		# instance-imported (`as Foo()`) providers.
		emitMemberFieldDefaults(cls: cls, st: st, seen: seen, importsOnly: true);
		emitMemberFieldDefaults(cls: cls, st: st, seen: seen, importsOnly: false);
	}

	local Function is emitMemberFieldDefaults(ClassInfo is cls, IrStruct is st, Map of String to Boolean is seen, Boolean is importsOnly){
		times(count: cls:members:length(), worker: local Function(Int is mi){
			local Member is m: cls:members:get(index: mi);
			local Boolean is isNormalField: m:kind == MemberKind:FIELD && m:name != 'using' && m:name != 'namespace' && m:name != 'castable';
			if({ !isNormalField || m:hasModifier(kw: Keyword:HELD) }, { return; });
			local Boolean is isImportField: m:name:startsWith(prefix: '_import_');
			if({ isImportField != importsOnly }, { return; });
			if({ m:hasInit && !b:isLazyCallExpr(expr: m:initExpr) }, {
				emitInitFieldDefault(st: st, m: m, seen: seen);
			}, {
				if({ !m:hasInit && !seen:has(key: m:name) }, {
					emitZeroFieldDefault(st: st, m: m, seen: seen);
				});
			});
		});
	}

	local Function is emitInitFieldDefault(IrStruct is st, Member is m, Map of String to Boolean is seen){
		local Int is fidx: st:fieldIndex(name: m:name);
		if({ fidx < 0 }, { return; });
		local IrType is fty: st:fieldTypes:get(index: fidx);
		local String is ptr: b:nextTmp();
		b:emit(inst: IrInst:FieldPtr(dst: ptr, objPtr: '%self', structName: b:currentClass, fieldIndex: fidx));
		local String is prevMapK: b:expectedMapKeyType;
		local String is prevMapV: b:expectedMapValType;
		if({ m:memberType:name == 'Map' && m:memberType:params:length() >= 1 }, {
			local Type is mkp0: m:memberType:params:get(index: 0);
			b:expectedMapKeyType: mkp0:name;
			if({ m:memberType:params:length() >= 2 }, {
				local Type is mkp1: m:memberType:params:get(index: 1);
				b:expectedMapValType: mkp1:name;
			});
		});
		local String is val: b:lowerExpr(expr: m:initExpr);
		b:expectedMapKeyType: prevMapK;
		b:expectedMapValType: prevMapV;
		local IrType is vty: b:irTypeForSem(st: m:initExpr:getSemType());
		if({ m:memberType:isUnion() }, {
			val: b:emitPackUnionIfNeeded(
				val: val, valTy: vty,
				srcSem: m:initExpr:getSemType(), targetSem: SemTypes:fromAstType(t: m:memberType)
			);
			vty: IrType:Ptr;
		});
		val: b:castIfNeeded(val: val, fromTy: vty, toTy: fty);
		if({ m:hasModifier(kw: Keyword:MERGE) && seen:has(key: m:name) }, {
			emitMergeFieldDefault(st: st, m: m, fidx: fidx, fty: fty, ptr: ptr, val: val);
		}, {
			if({ st:fieldIsArc:get(index: fidx) }, {
				if({ val != '' && val != 'null' }, {
					b:emit(inst: IrInst:Retain(val: val));
				});
				if({ seen:has(key: m:name) }, {
					local String is oldF: b:nextTmp();
					b:emit(inst: IrInst:Load(dst: oldF, slot: ptr, ty: IrType:Ptr));
					b:emitClaimPool(val: oldF);
				});
			}, {
				b:emitStoreAnyFieldArc(
					objPtr: '%self', sname: b:currentClass, st: st,
					fieldName: m:name, fPtr: ptr, newVal: val, valExpr: m:initExpr
				);
			});
			seen:set(key: m:name, value: true);
			b:emit(inst: IrInst:Store(slot: ptr, val: val, ty: fty));
		});
	}

	local Function is emitMergeFieldDefault(IrStruct is st, Member is m, Int is fidx, IrType is fty, String is ptr, String is val){
		local String is oldF: b:nextTmp();
		b:emit(inst: IrInst:Load(dst: oldF, slot: ptr, ty: IrType:Ptr));
		local String is fTypeName: m:memberType:name;
		local String is fQName: b:clsQNameMap:get(key: fTypeName, default: fTypeName);
		local String is fStruct: b:cStructName(qname: fQName);
		local String is mergeCallee: fStruct . '_merge';
		if({ !b:methodParams:has(key: mergeCallee) }, {
			local String is inheritedMerge: b:findParentMethodImpl(clsName: fQName, methodName: 'merge', suffix: '');
			if({ inheritedMerge != '' }, {
				mergeCallee: inheritedMerge;
			});
		});
		local String is isNull: b:nextTmp();
		b:emit(inst: IrInst:Cmp(dst: isNull, op: '==', ty: IrType:Ptr, lhs: oldF, rhs: 'null'));
		local String is doMergeLbl: b:nextLabel(prefix: 'fmerge_call');
		local String is doStoreLbl: b:nextLabel(prefix: 'fmerge_store');
		local String is doneLbl: b:nextLabel(prefix: 'fmerge_done');
		b:terminate(inst: IrInst:CondBr(cond: isNull, thenLabel: doStoreLbl, elseLabel: doMergeLbl));
		local IrBlock is doMergeBlk: b:curFn:addBlock(label: doMergeLbl);
		b:switchBlock(blk: doMergeBlk);
		b:emit(inst: IrInst:IrCall(
			dst: '', hasDst: false, retType: IrType:Void,
			callee: mergeCallee, argTypes: [IrType:Ptr, IrType:Ptr], args: [oldF, val]
		));
		b:terminate(inst: IrInst:Br(target: doneLbl));
		local IrBlock is doStoreBlk: b:curFn:addBlock(label: doStoreLbl);
		b:switchBlock(blk: doStoreBlk);
		if({ st:fieldIsArc:get(index: fidx) && val != '' && val != 'null' }, {
			b:emit(inst: IrInst:Retain(val: val));
		});
		b:emit(inst: IrInst:Store(slot: ptr, val: val, ty: fty));
		b:terminate(inst: IrInst:Br(target: doneLbl));
		local IrBlock is doneBlk: b:curFn:addBlock(label: doneLbl);
		b:switchBlock(blk: doneBlk);
	}

	local Function is emitZeroFieldDefault(IrStruct is st, Member is m, Map of String to Boolean is seen){
		local Int is fidx0: st:fieldIndex(name: m:name);
		if({ fidx0 < 0 }, { return; });
		local IrType is fty0: st:fieldTypes:get(index: fidx0);
		local String is ptr0: b:nextTmp();
		b:emit(inst: IrInst:FieldPtr(dst: ptr0, objPtr: '%self', structName: b:currentClass, fieldIndex: fidx0));
		local String is defVal0: b:emitDefaultVal(ty: fty0);
		if({ m:memberType:name == 'String' || m:memberType:name == 'Str' }, {
			defVal0: b:nextTmp();
			local Int is esid0: b:mod:internStringLiteral(value: '');
			b:emit(inst: IrInst:ConstString(dst: defVal0, strId: esid0));
			b:emit(inst: IrInst:Retain(val: defVal0));
		});
		seen:set(key: m:name, value: true);
		b:emit(inst: IrInst:Store(slot: ptr0, val: defVal0, ty: fty0));
	}

	Function is registerClassMetaAndHeld(IrStruct is st, ClassInfo is cls, String is sname){
		local Boolean is hasInitMember: false;
		local Boolean is hasZeroArgInit: false;
		times(count: cls:members:length(), worker: local Function(Int is mi){
			local Member is m: cls:members:get(index: mi);
			if({ m:kind == MemberKind:FIELD && m:hasModifier(kw: Keyword:HELD) }, {
				local IrType is hty: b:irTypeFor(specType: m:memberType:name);
				if({ hty == IrType:Void }, { hty: IrType:Ptr; });
				local String is valGlob: ".held_val.{{sname}}.{{m:name}}";
				local String is initGlob: ".held_init.{{sname}}.{{m:name}}";
				b:mod:addGlobal(name: valGlob, ty: hty, initVal: 'zeroinitializer');
				b:mod:addGlobal(name: initGlob, ty: IrType:I64, initVal: '0');
				b:heldFields:set(key: "{{sname}}:{{m:name}}", value: sname);
				b:heldFields:set(key: "{{cls:name}}:{{m:name}}", value: sname);
				b:heldFieldTypes:set(key: "{{sname}}:{{m:name}}", value: m:memberType);
				st:heldNames:push(item: m:name);
				st:heldGetters:push(item: "{{sname}}_{{m:name}}__ensure");
			});
			if({ m:kind == MemberKind:METHOD }, {
				if({ m:hasModifier(kw: Keyword:HELD) }, {
					b:heldMethods:set(key: "{{sname}}_{{m:name}}", value: true);
					if({ m:name == 'resolveHeld' }, {
						b:heldResolvers:set(key: sname, value: sname);
						b:heldResolvers:set(key: cls:name, value: sname);
						b:heldResolverRetTypes:set(key: sname, value: b:methodReturnTypeNode(mt: m:memberType));
					});
					st:heldNames:push(item: m:name);
					st:heldGetters:push(item: 'null');
				}, {
					if({ m:name == 'init' }, {
						hasInitMember: true;
						if({ m:params:length() == 0 }, { hasZeroArgInit: true; });
					});
					local Int is flags: 0;
					if({ m:memberType:name == 'Void' }, { flags: flags + 1; });
					if({ m:params:length() == 0 }, { flags: flags + 2; });
					if({ m:memberType:name == 'Function' && m:memberType:params:length() == 0 }, { flags: flags + 4; });
					st:metaMethodNames:push(item: m:name);
					if({ b:bindings:isSysinternal(cls: cls) && m:body:length() == 0 }, {
						st:metaMethodFns:push(item: 'null');
					}, {
						st:metaMethodFns:push(item: "{{sname}}_{{m:name}}");
					});
					st:metaMethodFlags:push(item: flags);
					st:metaMethodLines:push(item: m:line);
				});
			});
		});
		if({ (!hasInitMember || hasZeroArgInit) && !b:bindings:isSysinternal(cls: cls) && cls:baseClass != 'Enum' }, {
			st:constructFn: sname . '__spec_construct';
		});
	}

	Function is buildConstructHelper(ClassInfo is cls, String is sname, String is ctorFn){
		local IrFunction is fn: IrFunction(name: ctorFn, retType: IrType:Ptr);
		local IrBlock is entry: fn:addBlock(label: 'entry');
		b:curFn: fn;
		b:switchBlock(blk: entry);
		b:tmpCounter: 0;
		local String is obj: b:nextTmp();
		b:emit(inst: IrInst:AllocObj(dst: obj, structName: sname, destroyFn: b:destroyFnFor(structName: sname)));
		local Boolean is hasZeroInit: false;
		local Boolean is hasAnyInit: false;
		times(count: cls:members:length(), worker: local Function(Int is mi){
			local Member is m: cls:members:get(index: mi);
			if({ m:kind == MemberKind:METHOD && m:name == 'init' }, {
				hasAnyInit: true;
				if({ m:params:length() == 0 }, {
					hasZeroInit: true;
				});
			});
		});
		if({ hasZeroInit || !hasAnyInit }, {
			b:emit(inst: IrInst:IrCall(dst: '', hasDst: false, retType: IrType:Void, callee: sname . '_init', argTypes: [IrType:Ptr], args: [obj]));
		});
		b:terminate(inst: IrInst:Ret(hasVal: true, val: obj, ty: IrType:Ptr));
		b:mod:addFunction(fn: fn);
	}

	Function is buildDefaultInit(ClassInfo is cls, String is sname, String is initFn){
		local IrFunction is fn: IrFunction(name: initFn, retType: IrType:Void);
		fn:addParam(name: '%self', ty: IrType:Ptr);
		local IrBlock is entry: fn:addBlock(label: 'entry');
		b:curFn: fn;
		b:switchBlock(blk: entry);
		b:tmpCounter: 0;
		b:lblCounter: 0;
		b:localSlots: Map();
		b:localTypes: Map();
		b:localIsArc: Map();
		b:localSpecTypes: Map();
		b:boxedLocals: Map();
		b:capturedNames: Map();
		b:ownedSlots: [];
		b:curPoolMark: '';
		emitFieldDefaults(cls: cls, seen: Map());
		b:terminate(inst: IrInst:Ret(hasVal: false, val: '', ty: IrType:Void));
		b:mod:addFunction(fn: fn);
	}

	Function is buildUnitVariantSingleton(String is varStruct){
		local String is valGlobName: '.uvar_val.' . varStruct;
		local String is initGlobName: '.uvar_init.' . varStruct;
		b:mod:addGlobal(name: valGlobName, ty: IrType:Ptr, initVal: 'null');
		b:mod:addGlobal(name: initGlobName, ty: IrType:I64, initVal: '0');

		local IrFunction is fn: IrFunction(name: varStruct . '__singleton', retType: IrType:Ptr);
		local IrBlock is entry: fn:addBlock(label: 'entry');
		b:curFn: fn;
		b:switchBlock(blk: entry);
		b:tmpCounter: 0;
		b:lblCounter: 0;
		b:curPoolMark: '';

		local String is valGlob: '@' . valGlobName;
		local String is initGlob: '@' . initGlobName;
		local String is stateAddr: b:nextTmp();
		b:emit(inst: IrInst:IrCast(dst: stateAddr, val: initGlob, fromType: IrType:Ptr, toType: IrType:I64));
		local String is zeroVal: b:nextTmp();
		b:emit(inst: IrInst:ConstInt(dst: zeroVal, value: 0));
		local String is oneVal: b:nextTmp();
		b:emit(inst: IrInst:ConstInt(dst: oneVal, value: 1));
		local String is twoVal: b:nextTmp();
		b:emit(inst: IrInst:ConstInt(dst: twoVal, value: 2));

		local String is fastState: b:nextTmp();
		b:emit(inst: IrInst:IrCall(
			dst: fastState, hasDst: true, retType: IrType:I64,
			callee: '__spec_mem_atomic_load_i64', argTypes: [IrType:I64], args: [stateAddr]
		));
		local String is isReady: b:nextTmp();
		b:emit(inst: IrInst:Cmp(dst: isReady, op: '==', lhs: fastState, rhs: twoVal, ty: IrType:I64));

		local String is casLbl: b:nextLabel(prefix: 'uv_cas');
		local String is initLbl: b:nextLabel(prefix: 'uv_init');
		local String is waitLbl: b:nextLabel(prefix: 'uv_wait');
		local String is doneLbl: b:nextLabel(prefix: 'uv_done');
		b:terminate(inst: IrInst:CondBr(cond: isReady, thenLabel: doneLbl, elseLabel: casLbl));

		local IrBlock is casBlk: fn:addBlock(label: casLbl);
		b:switchBlock(blk: casBlk);
		local String is wonCas: b:nextTmp();
		b:emit(inst: IrInst:IrCall(
			dst: wonCas, hasDst: true, retType: IrType:I1,
			callee: '__spec_mem_atomic_cas_i64', argTypes: [IrType:I64, IrType:I64, IrType:I64], args: [stateAddr, zeroVal, oneVal]
		));
		b:terminate(inst: IrInst:CondBr(cond: wonCas, thenLabel: initLbl, elseLabel: waitLbl));

		local IrBlock is initBlk: fn:addBlock(label: initLbl);
		b:switchBlock(blk: initBlk);
		local String is obj: b:nextTmp();
		b:emit(inst: IrInst:AllocObj(dst: obj, structName: varStruct, destroyFn: b:destroyFnFor(structName: varStruct)));
		b:emit(inst: IrInst:IrCall(dst: '', hasDst: false, retType: IrType:Void, callee: varStruct . '_init', argTypes: [IrType:Ptr], args: [obj]));
		b:emit(inst: IrInst:IrCall(dst: '', hasDst: false, retType: IrType:Void, callee: 'spec_rt_mark_immortal', argTypes: [IrType:Ptr], args: [obj]));
		b:emit(inst: IrInst:Store(slot: valGlob, val: obj, ty: IrType:Ptr));
		b:emit(inst: IrInst:IrCall(
			dst: '', hasDst: false, retType: IrType:Void,
			callee: '__spec_mem_atomic_store_i64', argTypes: [IrType:I64, IrType:I64], args: [stateAddr, twoVal]
		));
		b:terminate(inst: IrInst:Br(target: doneLbl));

		local IrBlock is waitBlk: fn:addBlock(label: waitLbl);
		b:switchBlock(blk: waitBlk);
		local String is waitState: b:nextTmp();
		b:emit(inst: IrInst:IrCall(
			dst: waitState, hasDst: true, retType: IrType:I64,
			callee: '__spec_mem_atomic_load_i64', argTypes: [IrType:I64], args: [stateAddr]
		));
		local String is waitDone: b:nextTmp();
		b:emit(inst: IrInst:Cmp(dst: waitDone, op: '==', lhs: waitState, rhs: twoVal, ty: IrType:I64));
		b:terminate(inst: IrInst:CondBr(cond: waitDone, thenLabel: doneLbl, elseLabel: waitLbl));

		local IrBlock is doneBlk: fn:addBlock(label: doneLbl);
		b:switchBlock(blk: doneBlk);
		local String is res: b:nextTmp();
		b:emit(inst: IrInst:Load(dst: res, slot: valGlob, ty: IrType:Ptr));
		b:terminate(inst: IrInst:Ret(hasVal: true, val: res, ty: IrType:Ptr));
		b:mod:addFunction(fn: fn);
	}

}
