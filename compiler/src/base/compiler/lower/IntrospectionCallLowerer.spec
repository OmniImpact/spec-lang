#! Package base:compiler:lower
#! Lowers Reflection and Any:typeName calls to Spec IR.

Class of SysinternalCallLowerer is IntrospectionCallLowerer{
	replace [String] is namespace: ['base', 'compiler', 'lower'];

	merge [[String]] is using: [
		['base', 'compiler', 'lower', [SysinternalCallLowerer, IrBuilder]],
		['base', 'compiler', 'ast', [Expression, SemType, CallData]],
		['base', 'compiler', 'ir', [IrType, IrInst]]
	];

	replace Function is init(){
		return;
	}

	replace Function of String is name(){
		return 'IntrospectionCallLowerer';
	}

	replace Function of Int is order(){
		return 47;
	}

	replace Function of Boolean is matches(IrBuilder is b, Expression is expr, CallData is call){
		local SemType is rtSem: call:target:getSemType();
		if { call:name == 'typeName' && call:args:length() == 0 && !rtSem:isEmpty() && rtSem:baseName() != 'Class' } then {
			return true;
		}
		if { isFloorTarget(call: call, domain: 'Reflection') } then {
			if { call:name == 'init' || call:name == 'class' || call:name == 'method' || call:name == 'file' || call:name == 'line' } then { return true; }
			return false;
		}
		return false;
	}

	replace Function of String is lower(IrBuilder is b, Expression is expr, CallData is call){
		if { isFloorTarget(call: call, domain: 'Reflection') } then {
			return match(on: call:name, when: [
				'init': { 'null' },
				'class': {
					local String is dst: b:nextTmp();
					local Int is sid: b:mod:internStringLiteral(value: b:currentClass);
					b:emit(inst: IrInst:ConstString(dst: dst, strId: sid));
					dst
				},
				'method': {
					local String is dst: b:nextTmp();
					local Int is sid: b:mod:internStringLiteral(value: b:currentMethod);
					b:emit(inst: IrInst:ConstString(dst: dst, strId: sid));
					dst
				},
				'file': {
					local String is dst: b:nextTmp();
					local Int is sid: b:mod:internStringLiteral(value: b:curFn:sourceFile);
					b:emit(inst: IrInst:ConstString(dst: dst, strId: sid));
					dst
				},
				'line': {
					local String is dst: b:nextTmp();
					b:emit(inst: IrInst:ConstInt(dst: dst, value: b:currentLine));
					dst
				},
				else: {
					local String is o: b:lowerExpr(expr: call:target);
					emitSysCall(b: b, retType: IrType:Ptr, callee: 'spec_type_name', argTypes: [IrType:Ptr], args: [o])
				}
			]);
		}
		local String is o: b:lowerExpr(expr: call:target);
		return emitSysCall(b: b, retType: IrType:Ptr, callee: 'spec_type_name', argTypes: [IrType:Ptr], args: [o]);
	}
}
