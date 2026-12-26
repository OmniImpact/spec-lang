#! Package tests:compiler:codegen
#! Unit tests for DevirtPass itable-tag guard and SpecErrorHandler dispatcher ordering.

Class of SpecUnitTest is TestVtableAndDispatchSoundness{
	merge [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope, as Assert()]],
		['base', 'compiler', 'ir', [IrModule, IrStruct, IrFunction, IrBlock, IrInst, IrType]],
		['base', 'compiler', 'opt', DevirtPass]
	];

	replace TestScope is testScope: TestScope:STRUCTURE;

	Function is testDevirtDoesNotMisDevirtUnresolvedItableTag(){
		local IrModule is mod: ();
		local IrStruct is st: (name: 'Impl');
		st:addField(name: '_type', ty: IrType:Ptr);
		st:addField(name: '_vtable', ty: IrType:Ptr);
		st:setVtableMethod(mname: 'toString', fnName: 'Class_toString');
		st:setVtableMethod(mname: 'SpecErrorHandler', fnName: 'Class_SpecErrorHandler');
		st:setVtableMethod(mname: '__itable__', fnName: 'null');
		st:setVtableMethod(mname: 'primarySlot', fnName: 'Impl_primarySlot');
		st:addItable(ifaceName: 'Iface', fns: ['Class_toString', 'Class_SpecErrorHandler', 'null', 'Impl_ifaceMethod']);
		mod:addStruct(s: st);

		local IrFunction is fn: (name: 'Caller_run', retType: IrType:Void);
		fn:addParam(name: '%unknownTag', ty: IrType:Ptr);
		local IrBlock is blk: fn:addBlock(label: 'entry');
		blk:append(inst: IrInst:AllocObj(dst: '%obj', structName: 'Impl', destroyFn: 'null'));
		blk:append(inst: IrInst:FieldPtr(dst: '%vtAddr', objPtr: '%obj', structName: 'Impl', fieldIndex: 1));
		blk:append(inst: IrInst:Load(dst: '%vtRaw', slot: '%vtAddr', ty: IrType:Ptr));
		blk:append(inst: IrInst:IrCall(
			dst: '%vtIt', hasDst: true, retType: IrType:Ptr,
			callee: '__spec_vtable_for', argTypes: [IrType:Ptr, IrType:Ptr], args: ['%vtRaw', '%unknownTag']
		));
		blk:append(inst: IrInst:PtrElem(dst: '%slotPtr', basePtr: '%vtIt', index: 3));
		blk:append(inst: IrInst:Load(dst: '%fnPtr', slot: '%slotPtr', ty: IrType:Ptr));
		blk:append(inst: IrInst:IndirectCall(
			dst: '', hasDst: false, retType: IrType:Void, fnPtr: '%fnPtr', argTypes: [IrType:Ptr], args: ['%obj']
		));
		blk:append(inst: IrInst:Ret(hasVal: false, val: '', ty: IrType:Void));
		mod:addFunction(fn: fn);

		local DevirtPass is dp: ();
		dp:runOnModule(mod: mod);

		local Boolean is keptIndirect: false;
		local Boolean is isWrongDirect: false;
		each fn:blocks { (IrBlock is b)
			each b:insts { (IrInst is inst)
				match inst when [
					IrInst:IndirectCall: local Function(String is _d, Boolean is _h, IrType is _r, String is _fp, [IrType] is _at, [String] is _av){
						keptIndirect: true;
					},
					IrInst:IrCall: local Function(String is _d, Boolean is _h, IrType is _r, String is callee, [IrType] is _at, [String] is _av){
						if { callee == 'Impl_primarySlot' } then { isWrongDirect: true; }
					},
					else: {}
				]
			}
		}
		Assert:isTrue(keptIndirect);
		Assert:isFalse(isWrongDirect);
	}

	Function is testCatchAllBeforeKindedSpecErrorHandler(){
		local CatchAllBeforeKinded is c: ();
		c:triggerA();
		Assert:areEqualString('kindA', c:lastCaught);
		c:triggerB();
		Assert:areEqualString('catchall', c:lastCaught);
	}

	Function is testLoneKindedSpecErrorHandler(){
		local LoneKindedHandler is h: ();
		h:triggerA();
		Assert:isTrue(h:caughtA);
	}
}

Enum is KindA {
	BoomA
}

Enum is KindB {
	BoomB
}

Class is CatchAllBeforeKinded{
	String is lastCaught: '';

	replace Function of Boolean is SpecErrorHandler(SpecError is _e){
		lastCaught: 'catchall';
		return true;
	}

	replace Function of Boolean is SpecErrorHandler(SpecError of KindA is _e){
		lastCaught: 'kindA';
		return true;
	}

	Function is triggerA(){
		raiseError(error: SpecError(kind: KindA:BoomA, description: 'a'));
	}

	Function is triggerB(){
		raiseError(error: SpecError(kind: KindB:BoomB, description: 'b'));
	}
}

Class is LoneKindedHandler{
	Boolean is caughtA: false;

	replace Function of Boolean is SpecErrorHandler(SpecError of KindA is _e){
		caughtA: true;
		return true;
	}

	Function is triggerA(){
		raiseError(error: SpecError(kind: KindA:BoomA, description: 'a'));
	}
}
