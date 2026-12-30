#! Package base:compiler:lower
#! Lowers Map:init() / Map__K__V:init() construction to Spec IR with compile-time
#! key/value storage kind tags. All regular Map methods lower directly through
#! their monomorphized or bare Spec declarations in base:struct:Map.

Class of CallLowerer is MapCallLowerer{
	replace [String] is namespace: ['base', 'compiler', 'lower'];

	merge [[String]] is using: [
		['base', 'compiler', 'lower', [CallLowerer, IrBuilder]],
		['base', 'compiler', 'ast', [Expression, CallData, SemType]],
		['base', 'compiler', 'ir', [IrType, IrInst]]
	];

	replace Function is init(){
		return;
	}

	replace Function of String is name(){
		return 'MapCallLowerer';
	}

	replace Function of Int is order(){
		return 40;
	}

	replace Function of Boolean is matches(IrBuilder is b, Expression is expr, CallData is call){
		if { call:name != 'init' || call:args:length() > 0 } then { return false; }
		local Boolean is isMapCtor: false;
		match call:target when [
			Expression:Ident: local Function(String is tn){
				local String is sb: b:specBaseMap:get(key: tn, default: '');
				if { tn == 'Map' || sb == 'Map' || tn == 'Table' || sb == 'Table' } then { isMapCtor: true; }
			}
		] default {}
		return isMapCtor;
	}

	replace Function of String is lower(IrBuilder is b, Expression is expr, CallData is call){
		local String is dst: b:nextTmp();
		local SemType is resSem: expr:getSemType();
		local String is resName: resSem:baseName();
		local Int is kk: b:resolveMapKeyKind(resSem: resSem);
		local Int is vk: b:resolveMapValKind(resSem: resSem);
		local String is mapStruct: b:cStructName(qname: resName);
		local String is resBase: b:specBaseMap:get(key: resName, default: '');
		local Boolean is isTbl: resBase == 'Table' || resSem:isTable() || resName == 'Table';
		if { !((resBase == 'Map' || resSem:isMap() || isTbl) && b:mod:findStruct(name: mapStruct):name != '') } then {
			mapStruct: if({ isTbl }, { 'Table' }, { 'Map' });
		}
		b:emit(inst: IrInst:AllocObj(dst: dst, structName: mapStruct, destroyFn: b:destroyFnFor(structName: mapStruct)));
		local String is kkV: b:nextTmp();
		b:emit(inst: IrInst:ConstInt(dst: kkV, value: kk));
		local String is vkV: b:nextTmp();
		b:emit(inst: IrInst:ConstInt(dst: vkV, value: vk));
		b:emit(inst: IrInst:IrCall(
			dst: '',
			hasDst: false,
			retType: IrType:Void,
			callee: "{{mapStruct}}_init",
			argTypes: [IrType:Ptr, IrType:I64, IrType:I64],
			args: [dst, kkV, vkV]
		));
		b:emitClaimPool(val: dst);
		return dst;
	}
}
