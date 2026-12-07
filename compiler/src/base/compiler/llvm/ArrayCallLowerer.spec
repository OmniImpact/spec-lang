#! Package base:compiler:llvm
#! Lowers Array:init() and batch ArrayLit add (arr:add([a, b])) to Spec IR.
#! All regular Array and List methods lower directly through their monomorphized
#! or bare Spec declarations in base:struct:Array and base:struct:List.

Class of CallLowerer is ArrayCallLowerer{
	replace [String] is namespace: ['base', 'compiler', 'llvm'];

	merge [[String]] is using: [
		['base', 'compiler', 'llvm', [CallLowerer, IrBuilder]],
		['base', 'compiler', 'ast', [Expression, CallData, NamedArg, Type, SemType]],
		['base', 'compiler', 'checker', as SemTypes()],
		['base', 'compiler', 'ir', [IrType, IrInst]]
	];

	replace Function is init(){
		return;
	}

	replace Function of String is name(){
		return 'ArrayCallLowerer';
	}

	replace Function of Int is order(){
		return 30;
	}

	replace Function of Boolean is matches(IrBuilder is b, Expression is expr, CallData is call){
		local Boolean is isArrInit: false;
		match(on: call:target, when: [
			Expression:Ident: local Function(String is tn){
				if { call:name == 'init' && call:args:length() <= 1 && (tn == 'Array' || b:specBaseMap:get(key: tn, default: '') == 'Array') } then { isArrInit: true; }
			}
		], default: {});
		if { isArrInit } then { return true; }
		local SemType is recvSem: call:target:getSemType();
		local String is recvType: recvSem:toKey();
		local Boolean is isArrRecv: recvSem:isArray() || b:specBaseMap:get(key: recvType, default: '') == 'Array';
		if { call:name == 'add' && call:args:length() == 1 && isArrRecv } then {
			local [Type] is emptyTypes: [];
			local [Type] is rArgs: b:specClassArgsMap:get(key: recvType, default: emptyTypes);
			local String is elemName: if({ rArgs:length() >= 1 }, { rArgs:get(index: 0):name }, { '' });
			local Expression is a0Val: call:args:get(index: 0):value;
			local Boolean is isLitArg: match(on: a0Val, when: [
				Expression:ArrayLit: local Function of Boolean([Expression] is items){ return true; },
				else: { false }
			]);
			local String is elemBase: b:specBaseMap:get(key: elemName, default: '');
			if { isLitArg && elemName != 'Array' && elemName != 'List' && elemBase != 'Array' && elemBase != 'List' } then {
				return true;
			}
		}
		return false;
	}

	replace Function of String is lower(IrBuilder is b, Expression is expr, CallData is call){
		if { call:name == 'init' } then {
			local SemType is resSem: expr:getSemType();
			local String is resName: resSem:baseName();
			local String is arrStruct: b:cStructName(qname: resName);
			if { !((b:specBaseMap:get(key: resName, default: '') == 'Array' || resSem:isArray()) && b:mod:findStruct(name: arrStruct):name != '') } then {
				arrStruct: 'Array';
			}
			local SemType is elemSem: SemTypes:EMPTY;
			local [Type] is emptyTypes: [];
			if { b:specBaseMap:get(key: resName, default: '') == 'Array' && b:specClassArgsMap:has(key: resName) } then {
				local [Type] is mArgs: b:specClassArgsMap:get(key: resName, default: emptyTypes);
				if { mArgs:length() >= 1 } then {
					elemSem: SemTypes:fromAstType(t: mArgs:get(index: 0));
				}
			}
			if { elemSem:isEmpty() && resSem:isArray() && resSem:isGeneric() } then {
				elemSem: resSem:elemType();
			}
			if { elemSem:isEmpty() && call:args:length() == 1 } then {
				local SemType is a0Sem: call:args:get(index: 0):value:getSemType();
				if { a0Sem:isGeneric() } then {
					elemSem: a0Sem:elemType();
				} else {
					local String is a0Name: a0Sem:baseName();
					if { b:specClassArgsMap:has(key: a0Name) } then {
						local [Type] is a0Args: b:specClassArgsMap:get(key: a0Name, default: emptyTypes);
						if { a0Args:length() >= 1 } then {
							elemSem: SemTypes:fromAstType(t: a0Args:get(index: 0));
						}
					}
				}
			}
			local Int is ekInt: if({ !elemSem:isEmpty() && (b:isArcTypeSem(st: elemSem) || elemSem:isAny()) }, { 1 }, { 0 });
			if { elemSem:isEmpty() && call:args:length() == 1 } then {
				match(on: call:args:get(index: 0):value, when: [
					Expression:ArrayLit: local Function([Expression] is litItems){
						if { litItems:length() > 0 } then {
							local Boolean is allPtr: true;
							local Int is oi: 0;
							while { oi < litItems:length() && allPtr } {
								local SemType is itSem: litItems:get(index: oi):getSemType();
								if { b:irTypeForSem(st: itSem) != IrType:Ptr || itSem:isRawPtr() } then {
									allPtr: false;
								}
								oi++;
							}
							if { allPtr } then { ekInt: 1; }
						}
					}
				], default: {});
			}
			local String is dst: b:nextTmp();
			b:emit(inst: IrInst:AllocObj(dst: dst, structName: arrStruct, destroyFn: b:destroyFnFor(structName: arrStruct)));
			local String is ekV: b:nextTmp();
			b:emit(inst: IrInst:ConstInt(dst: ekV, value: ekInt));
			b:emit(inst: IrInst:IrCall(dst: '', hasDst: false, retType: IrType:Void, callee: arrStruct . '_init', argTypes: [IrType:Ptr, IrType:I64], args: [dst, ekV]));
			if { call:args:length() == 1 } then {
				local Expression is srcExpr: call:args:get(index: 0):value;
				local String is srcVal: b:lowerExpr(expr: srcExpr);
				local SemType is srcSem: srcExpr:getSemType();
				local Boolean is srcIsList: srcSem:isList() || b:specBaseMap:get(key: srcSem:baseName(), default: '') == 'List';
				local String is addFn: if({ srcIsList }, { "{{arrStruct}}_addList" }, { "{{arrStruct}}_addArray" });
				b:emit(inst: IrInst:IrCall(
					dst: '',
					hasDst: false,
					retType: IrType:Void,
					callee: addFn,
					argTypes: [IrType:Ptr, IrType:Ptr],
					args: [dst, srcVal]
				));
			}
			b:emitClaimPool(val: dst);
			return dst;
		}
		local String is aRecv: b:lowerExpr(expr: call:target);
		local NamedArg is na0: call:args:get(index: 0);
		local String is iv: b:lowerExpr(expr: na0:value);
		local SemType is rSem: call:target:getSemType();
		local String is rName: rSem:baseName();
		local String is recvStruct: b:cStructName(qname: rName);
		if { !((b:specBaseMap:get(key: rName, default: '') == 'Array' || rSem:isArray()) && b:mod:findStruct(name: recvStruct):name != '') } then {
			recvStruct: 'Array';
		}
		local SemType is vSem: na0:value:getSemType();
		local Boolean is vIsList: vSem:isList() || b:specBaseMap:get(key: vSem:baseName(), default: '') == 'List';
		local String is batchFn: if({ vIsList }, { "{{recvStruct}}_addList" }, { "{{recvStruct}}_addArray" });
		b:emit(inst: IrInst:IrCall(
			dst: '',
			hasDst: false,
			retType: IrType:Void,
			callee: batchFn,
			argTypes: [IrType:Ptr, IrType:Ptr],
			args: [aRecv, iv]
		));
		return '0';
	}
}
