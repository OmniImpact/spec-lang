#! Package base:compiler:lower
#! Extracted helper class for IrBuilder (IrExprLowerer).

Class is IrExprLowerer{
	replace [String] is namespace: ['base', 'compiler', 'lower'];

	merge [[String]] is using: [
		['base', 'compiler', 'lower', [IrBuilder, PathFieldTarget]],
		['base', 'compiler', 'ast', [ClassInfo, Member, MemberKind, Parameter, Primitive, Type, SemType, Statement, Expression, CallData, NamedArg]],
		['base', 'compiler', 'checker', as SemTypes()],
		['base', 'compiler', 'ir', [IrType, IrInst, IrBlock, IrStruct]],
		['base', 'struct', Array]
	];

	IrBuilder is b;

	replace Function is init(IrBuilder is b){
		:b: b;
	}

	local Function of String is structNameForLocal(String is name){
		if { name == ':' } then { return b:currentClass; }
		local String is st: b:localSemTypes:get(key: name, default: SemTypes:EMPTY):unwrapReadOnly():baseName();
		if { st != '' } then {
			local String is qn: st;
			if { b:clsQNameMap:has(key: st) } then { qn: '' . b:clsQNameMap:get(key: st, default: ''); }
			local String is cs: b:cStructName(qname: qn);
			if { b:mod:findStruct(name: cs):name != '' } then { return cs; }
		}
		return b:currentClass;
	}

	Function of PathFieldTarget is resolvePathField([String] is segments, String is rootOverride: ''){
		if { segments:length() < 2 } then { return PathFieldTarget(); }
		local String is seg0: segments:get(index: 0);
		local String is obj: '';
		local String is sname: '';
		local Int is segIdx: 1;
		if { b:localSlots:has(key: seg0) } then {
			local IrType is sty: b:localTypes:get(key: seg0, default: IrType:Ptr);
			obj: b:emitLoadLocal(name: seg0, ty: sty);
			if { rootOverride != '' } then {
				local String is rqn: b:clsQNameMap:get(key: rootOverride, default: rootOverride);
				sname: b:cStructName(qname: rqn);
			} else {
				sname: structNameForLocal(name: seg0);
			}
		} else {
			local String is selfHk: "{{b:currentClass}}:{{seg0}}";
			if { b:heldFields:has(key: selfHk) } then {
				local String is owner0: b:heldFields:get(key: selfHk, default: '');
				local Type is hType0: b:heldFieldTypes:get(key: "{{owner0}}:{{seg0}}", default: Type:EMPTY);
				local String is hSpec0: hType0:name;
				local IrType is hty0: b:irTypeForNode(t: hType0);
				if { hty0 == IrType:Void } then { hty0: IrType:Ptr; }
				obj: b:nextTmp();
				b:emit(inst: IrInst:IrCall(dst: obj, hasDst: true, retType: hty0, callee: "{{owner0}}_{{seg0}}__ensure", argTypes: [], args: []));
				if { hty0 == IrType:Ptr } then { b:emitClaimPool(val: obj); }
				local String is hqn0: '' . hSpec0;
				if { b:clsQNameMap:has(key: hSpec0) } then {
					hqn0: b:clsQNameMap:get(key: hSpec0, default: '');
				}
				sname: b:cStructName(qname: hqn0);
			} else {
				if { segments:length() >= 3 } then {
					local String is seg1: segments:get(index: 1);
					local String is hk: "{{seg0}}:{{seg1}}";
					if { b:heldFields:has(key: hk) } then {
						local String is owner1: b:heldFields:get(key: hk, default: '');
						local Type is hType1: b:heldFieldTypes:get(key: "{{owner1}}:{{seg1}}", default: Type:EMPTY);
						local String is hSpec1: hType1:name;
						local IrType is hty1: b:irTypeForNode(t: hType1);
						if { hty1 == IrType:Void } then { hty1: IrType:Ptr; }
						obj: b:nextTmp();
						b:emit(inst: IrInst:IrCall(dst: obj, hasDst: true, retType: hty1, callee: "{{owner1}}_{{seg1}}__ensure", argTypes: [], args: []));
						if { hty1 == IrType:Ptr } then { b:emitClaimPool(val: obj); }
						local String is hqn1: '' . hSpec1;
						if { b:clsQNameMap:has(key: hSpec1) } then {
							hqn1: b:clsQNameMap:get(key: hSpec1, default: '');
						}
						sname: b:cStructName(qname: hqn1);
						segIdx: 2;
					}
				}
			}
		}
		if { obj == '' && b:localSlots:has(key: ':') } then {
			local IrStruct is selfSt: b:mod:findStruct(name: b:currentClass);
			if { selfSt:fieldIndex(name: seg0) >= 0 } then {
				obj: b:emitLoadLocal(name: ':', ty: IrType:Ptr);
				sname: b:currentClass;
				segIdx: 0;
			}
		}
		if { obj == '' || sname == '' } then { return PathFieldTarget(); }
		local Boolean is ok: true;
		while { ok && segIdx < segments:length() - 1 } {
			local String is seg: segments:get(index: segIdx);
			local IrStruct is curSt: b:mod:findStruct(name: sname);
			local Int is fidx: curSt:fieldIndex(name: seg);
			if { fidx < 0 } then {
				ok: false;
			} else {
				local String is nextObj: b:emitLoadField(objPtr: obj, sname: sname, st: curSt, fidx: fidx, fieldName: seg);
				obj: nextObj;
				local String is fSpec: b:fieldSemTypes:get(key: "{{sname}}:{{seg}}", default: SemTypes:EMPTY):unwrapReadOnly():baseName();
				local String is fqn: '' . fSpec;
				if { b:clsQNameMap:has(key: fSpec) } then {
					fqn: b:clsQNameMap:get(key: fSpec, default: '');
				}
				local String is prevSname: sname;
				sname: b:cStructName(qname: fqn);
				if { (sname == '' || b:mod:findStruct(name: sname):name == '') && b:collidingNames:has(key: fSpec) } then {
					local String is ownerKey: prevSname;
					if { !b:clsMap:has(key: ownerKey) && b:structToQName:has(key: ownerKey) } then {
						ownerKey: b:structToQName:get(key: ownerKey, default: ownerKey);
					}
					if { b:clsMap:has(key: ownerKey) } then {
						local ClassInfo is ownerCls: b:clsMap:get(key: ownerKey, default: ClassInfo(name: '', baseClass: '', members: []));
						local String is resolvedF: b:resolveCollidingInScope(scopeCls: ownerCls, bareName: fSpec);
						if { resolvedF != '' } then { sname: resolvedF; }
					}
				}
				if { sname == '' || b:mod:findStruct(name: sname):name == '' } then {
					ok: false;
				}
			}
			segIdx++;
		}
		if { !ok } then { return PathFieldTarget(); }
		local String is fname: segments:get(index: segments:length() - 1);
		local IrStruct is finalSt: b:mod:findStruct(name: sname);
		local Int is finalIdx: finalSt:fieldIndex(name: fname);
		return PathFieldTarget(objPtr: obj, structName: sname, fieldIndex: finalIdx);
	}

	Function of String is structNameForExpr(Expression is expr){
		local String is rt: expr:getSemType():baseName();
		if { rt != '' } then {
			local String is qn: rt;
			if { b:clsQNameMap:has(key: rt) } then { qn: '' . b:clsQNameMap:get(key: rt, default: ''); }
			local String is cs: b:cStructName(qname: qn);
			if { b:mod:findStruct(name: cs):name != '' } then { return cs; }
		}
		return b:currentClass;
	}

	Function of String is emitConstStrVal(String is value){
		local String is dst: b:nextTmp();
		local Int is sid: b:mod:internStringLiteral(value: value);
		b:emit(inst: IrInst:ConstString(dst: dst, strId: sid));
		return dst;
	}

	local Function of String is lowerIncDec(String is op, Expression is operand, IrType is ty){
		local String is localName: '';
		local String is slot: '';
		local IrType is slotTy: ty;
		local String is fldObj: '';
		local String is fldSname: '';
		local IrStruct is fldSt: ();
		local Int is fldIdx: -1;
		local String is fldName: '';
		match operand when [
			Expression:Ident: local Function(String is name){
				if { b:localSlots:has(key: name) } then {
					slot: b:localSlots:get(key: name, default: '');
					slotTy: b:localTypes:get(key: name, default: ty);
					localName: name;
				} else {
					if { b:localSlots:has(key: ':') } then {
						local IrStruct is selfSt: b:mod:findStruct(name: b:currentClass);
						local Int is sfidx: selfSt:fieldIndex(name: name);
						if { sfidx >= 0 } then {
							local String is selfObj: b:emitLoadLocal(name: ':', ty: IrType:Ptr);
							slotTy: selfSt:fieldTypes:get(index: sfidx);
							slot: b:nextTmp();
							b:emit(inst: IrInst:FieldPtr(dst: slot, objPtr: selfObj, structName: b:currentClass, fieldIndex: sfidx));
							fldObj: selfObj;
							fldSname: b:currentClass;
							fldSt: selfSt;
							fldIdx: sfidx;
							fldName: name;
						}
					}
				}
			},
			Expression:FieldAccess: local Function(Expression is target, String is fieldName){
				local String is obj: lowerExpr(expr: target);
				local String is sname: structNameForExpr(expr: target);
				local IrStruct is st: b:mod:findStruct(name: sname);
				local Int is fidx: st:fieldIndex(name: fieldName);
				if { fidx >= 0 } then {
					slotTy: st:fieldTypes:get(index: fidx);
					slot: b:nextTmp();
					b:emit(inst: IrInst:FieldPtr(dst: slot, objPtr: obj, structName: sname, fieldIndex: fidx));
					fldObj: obj;
					fldSname: sname;
					fldSt: st;
					fldIdx: fidx;
					fldName: fieldName;
				}
			},
			Expression:Path: local Function([String] is segments){
				local PathFieldTarget is target: resolvePathField(segments: segments, rootOverride: expr:pathRootType);
				if { target:fieldIndex >= 0 } then {
					local String is obj: target:objPtr;
					local String is sname: target:structName;
					local Int is fidx: target:fieldIndex;
					local IrStruct is st: b:mod:findStruct(name: sname);
					slotTy: st:fieldTypes:get(index: fidx);
					slot: b:nextTmp();
					b:emit(inst: IrInst:FieldPtr(dst: slot, objPtr: obj, structName: sname, fieldIndex: fidx));
					fldObj: obj;
					fldSname: sname;
					fldSt: st;
					fldIdx: fidx;
					fldName: segments:get(index: segments:length() - 1);
				}
			}
		] default {}
		if { slot == '' && localName == '' } then {
			b:addError(msg: 'Unary mutation target could not be resolved.');
			return b:emitDefaultVal(ty: ty);
		}
		local String is oldVal: '';
		if { localName != '' } then {
			oldVal: b:emitLoadLocal(name: localName, ty: slotTy);
		} else {
			if { fldIdx >= 0 } then {
				oldVal: b:emitLoadField(objPtr: fldObj, sname: fldSname, st: fldSt, fidx: fldIdx, fieldName: fldName);
			} else {
				oldVal: b:nextTmp();
				b:emit(inst: IrInst:Load(dst: oldVal, slot: slot, ty: slotTy));
			}
		}
		local String is one: b:nextTmp();
		if { slotTy == IrType:F64 } then {
			b:emit(inst: IrInst:ConstFloat(dst: one, text: '1.0'));
		} else {
			if { slotTy == IrType:F32 } then {
				b:emit(inst: IrInst:ConstFloat32(dst: one, text: '1.0'));
			} else {
				if { slotTy == IrType:I64 } then {
					b:emit(inst: IrInst:ConstInt(dst: one, value: 1));
				} else {
					b:emit(inst: IrInst:ConstIntTy(dst: one, value: 1, ty: slotTy));
				}
			}
		}
		local String is binOp: if({ op == 'post++' || op == '++' }, { '+' }, { '-' });
		local String is newVal: b:nextTmp();
		b:emit(inst: IrInst:BinOp(dst: newVal, op: binOp, lhs: oldVal, rhs: one, ty: slotTy));
		if { localName != '' } then {
			b:emitStoreLocal(name: localName, val: newVal, ty: slotTy, isArc: false);
		} else {
			b:emit(inst: IrInst:Store(slot: slot, val: newVal, ty: slotTy));
			if { fldIdx >= 0 } then {
				b:emitMarkLazyFieldDone(objPtr: fldObj, sname: fldSname, st: fldSt, fieldName: fldName);
			}
		}
		if { op == 'post++' || op == 'post--' } then {
			return oldVal;
		}
		return newVal;
	}

	Function of String is emitObjectToString(String is objVal, String is specType){
		if { b:blkTerminated } then { return 'null'; }
		if { specType != '' && specType != 'Any' } then {
			local String is sname: b:cStructName(qname: specType);
			local IrStruct is st: b:mod:findStruct(name: sname);
			local Int is tsSlot: st:vtableSlot(mname: 'toString');
			if { tsSlot >= 0 } then {
				local String is tsResSlot: b:nextTmp();
				b:emit(inst: IrInst:Alloca(slot: tsResSlot, ty: IrType:Ptr));
				local String is tsNnLbl: b:nextLabel(prefix: 'ts_nn');
				local String is tsCallLbl: b:nextLabel(prefix: 'ts_call');
				local String is tsFallbackLbl: b:nextLabel(prefix: 'ts_fb');
				local String is tsEndLbl: b:nextLabel(prefix: 'ts_end');
				local String is isObjNn: b:nextTmp();
				b:emit(inst: IrInst:Cmp(dst: isObjNn, op: '!=', lhs: objVal, rhs: 'null', ty: IrType:Ptr));
				b:terminate(inst: IrInst:CondBr(cond: isObjNn, thenLabel: tsNnLbl, elseLabel: tsFallbackLbl));
				local IrBlock is tsNnBlk: b:curFn:addBlock(label: tsNnLbl);
				b:switchBlock(blk: tsNnBlk);
				local String is vtPtrAddr: b:nextTmp();
				b:emit(inst: IrInst:FieldPtr(dst: vtPtrAddr, objPtr: objVal, structName: sname, fieldIndex: 1));
				local String is vtBase: b:nextTmp();
				b:emit(inst: IrInst:Load(dst: vtBase, slot: vtPtrAddr, ty: IrType:Ptr));
				local String is slotPtr: b:nextTmp();
				b:emit(inst: IrInst:PtrElem(dst: slotPtr, basePtr: vtBase, index: tsSlot));
				local String is fnPtr: b:nextTmp();
				b:emit(inst: IrInst:Load(dst: fnPtr, slot: slotPtr, ty: IrType:Ptr));
				local String is hasTs: b:nextTmp();
				b:emit(inst: IrInst:Cmp(dst: hasTs, op: '!=', lhs: fnPtr, rhs: 'null', ty: IrType:Ptr));
				b:terminate(inst: IrInst:CondBr(cond: hasTs, thenLabel: tsCallLbl, elseLabel: tsFallbackLbl));
				local IrBlock is tsCallBlk: b:curFn:addBlock(label: tsCallLbl);
				b:switchBlock(blk: tsCallBlk);
				local String is tsDst: b:nextTmp();
				b:emit(inst: IrInst:IndirectCall(dst: tsDst, hasDst: true, retType: IrType:Ptr, fnPtr: fnPtr, argTypes: [IrType:Ptr], args: [objVal]));
				b:emit(inst: IrInst:Store(slot: tsResSlot, val: tsDst, ty: IrType:Ptr));
				b:terminate(inst: IrInst:Br(target: tsEndLbl));
				local IrBlock is tsFbBlk: b:curFn:addBlock(label: tsFallbackLbl);
				b:switchBlock(blk: tsFbBlk);
				local String is fbTn: b:nextTmp();
				b:emit(inst: IrInst:IrCall(dst: fbTn, hasDst: true, retType: IrType:Ptr, callee: 'spec_type_name', argTypes: [IrType:Ptr], args: [objVal]));
				b:emit(inst: IrInst:Store(slot: tsResSlot, val: fbTn, ty: IrType:Ptr));
				b:terminate(inst: IrInst:Br(target: tsEndLbl));
				local IrBlock is tsEndBlk: b:curFn:addBlock(label: tsEndLbl);
				b:switchBlock(blk: tsEndBlk);
				local String is tsFinal: b:nextTmp();
				b:emit(inst: IrInst:Load(dst: tsFinal, slot: tsResSlot, ty: IrType:Ptr));
				return tsFinal;
			}
		}
		local String is tnDst: b:nextTmp();
		b:emit(inst: IrInst:IrCall(dst: tnDst, hasDst: true, retType: IrType:Ptr, callee: 'spec_type_name', argTypes: [IrType:Ptr], args: [objVal]));
		if { specType == 'Any' } then {
			local String is strLit: b:nextTmp();
			b:emit(inst: IrInst:ConstString(dst: strLit, strId: b:mod:internStringLiteral(value: 'String')));
			local String is isStr: b:nextTmp();
			b:emit(inst: IrInst:IrCall(
				dst: isStr, hasDst: true, retType: IrType:I1,
				callee: 'Str_stringEquals', argTypes: [IrType:Ptr, IrType:Ptr, IrType:Ptr], args: ['null', tnDst, strLit]
			));
			local String is _anyTsTmp: b:nextTmp();
			local String is outSlot: "%any_ts_{{b:tmpCounter}}";
			b:emit(inst: IrInst:Alloca(slot: outSlot, ty: IrType:Ptr));
			local String is sLbl: b:nextLabel(prefix: 'any_ts_s');
			local String is oLbl: b:nextLabel(prefix: 'any_ts_o');
			local String is eLbl: b:nextLabel(prefix: 'any_ts_e');
			b:terminate(inst: IrInst:CondBr(cond: isStr, thenLabel: sLbl, elseLabel: oLbl));
			local IrBlock is sBlk: b:curFn:addBlock(label: sLbl);
			b:switchBlock(blk: sBlk);
			local String is objPtrVal: if({ objVal == '0' }, { 'null' }, { objVal });
			b:emit(inst: IrInst:Store(slot: outSlot, val: objPtrVal, ty: IrType:Ptr));
			b:terminate(inst: IrInst:Br(target: eLbl));
			local IrBlock is oBlk: b:curFn:addBlock(label: oLbl);
			b:switchBlock(blk: oBlk);
			b:emit(inst: IrInst:Store(slot: outSlot, val: tnDst, ty: IrType:Ptr));
			b:terminate(inst: IrInst:Br(target: eLbl));
			local IrBlock is eBlk: b:curFn:addBlock(label: eLbl);
			b:switchBlock(blk: eBlk);
			local String is finalAny: b:nextTmp();
			b:emit(inst: IrInst:Load(dst: finalAny, slot: outSlot, ty: IrType:Ptr));
			return finalAny;
		}
		return tnDst;
	}

	local Function of String is lowerImplicitCtorExpr(Expression is expr){
		local String is ctorType: expr:implicitCtorType;
		local Int is ctorOvl: expr:implicitCtorOverload;
		local SemType is ctorSem: expr:getSemType();
		local SemType is innerSem: expr:implicitCtorInnerSem;
		expr:implicitCtorType: '';
		expr:setSemType(st: innerSem);
		local Expression is targetExpr: Expression:Ident(name: ctorType);
		if { ctorType:contains(needle: ':') } then {
			local [String] is segs: [];
			local Array of String is parts: ctorType:split(delimiter: ':');
			times parts:length() { (Int is pi)
				segs:push(item: parts:get(index: pi));
			}
			targetExpr: Expression:Path(segments: segs);
		}
		local CallData is synthCall: (
			target: targetExpr,
			name: 'init',
			args: [NamedArg(name: '', value: expr)]
		);
		synthCall:overloadIndex: ctorOvl;
		local Expression is synthExpr: Expression:Call(call: synthCall);
		synthExpr:setLine(line: expr:line);
		synthExpr:setSemType(st: ctorSem);
		local String is res: b:lowerCall(expr: synthExpr, call: synthCall);
		expr:implicitCtorType: ctorType;
		expr:setSemType(st: ctorSem);
		return res;
	}

	local Function of String is lowerIdentExpr(String is name){
		if { b:localSlots:has(key: name) } then {
			local IrType is ty: b:localTypes:get(key: name, default: IrType:I64);
			return b:emitLoadLocal(name: name, ty: ty);
		}
		local String is hk: "{{b:currentClass}}:{{name}}";
		if { b:heldFields:has(key: hk) } then {
			local String is owner: b:heldFields:get(key: hk, default: '');
			local IrType is hty: b:irTypeForNode(t: b:heldFieldTypes:get(key: "{{owner}}:{{name}}", default: Type:EMPTY));
			if { hty == IrType:Void } then { hty: IrType:Ptr; }
			local String is dst: b:nextTmp();
			b:emit(inst: IrInst:IrCall(dst: dst, hasDst: true, retType: hty, callee: "{{owner}}_{{name}}__ensure", argTypes: [], args: []));
			if { hty == IrType:Ptr } then { b:emitClaimPool(val: dst); }
			return dst;
		}
		if { b:localSlots:has(key: ':') } then {
			local IrStruct is selfSt: b:mod:findStruct(name: b:currentClass);
			local Int is sfidx: selfSt:fieldIndex(name: name);
			if { sfidx >= 0 } then {
				local String is selfObj: b:emitLoadLocal(name: ':', ty: IrType:Ptr);
				return b:emitLoadField(objPtr: selfObj, sname: b:currentClass, st: selfSt, fidx: sfidx, fieldName: name);
			}
		}
		return '0';
	}

	Function of String is lowerExpr(Expression is expr){
		if { expr:implicitCtorType != '' } then {
			return lowerImplicitCtorExpr(expr: expr);
		}
		return match(on: expr, when: [
			Expression:NumberLit: local Function(Int is value, String is text){
				local Int is v: if({ text != '' }, { text as Int }, { value });
				local String is dst: b:nextTmp();
				b:emit(inst: IrInst:ConstInt(dst: dst, value: v));
				return dst;
			},
			Expression:FloatLit: local Function(String is text){
				local String is dst: b:nextTmp();
				b:emit(inst: IrInst:ConstFloat(dst: dst, text: text));
				return dst;
			},
			Expression:BoolLit: local Function(Boolean is value){
				local String is dst: b:nextTmp();
				b:emit(inst: IrInst:ConstBool(dst: dst, value: value));
				return dst;
			},
			Expression:StringLit: local Function(String is value){
				local Int is sid: b:mod:internStringLiteral(value: value);
				local String is dst: b:nextTmp();
				b:emit(inst: IrInst:ConstString(dst: dst, strId: sid));
				return dst;
			},
			Expression:Ident: local Function(String is name){
				if { expr:methodRefName != '' } then {
					local String is selfObj: b:emitLoadLocal(name: ':', ty: IrType:Ptr);
					return b:lowerMethodRef(expr: expr, recvObj: selfObj, recvStruct: b:currentClass);
				}
				return lowerIdentExpr(name: name);
			},
			Expression:Unary: local Function(String is op, Expression is operand){
				local IrType is ty: b:irTypeForSem(st: expr:getSemType());
				if { ty == IrType:Void } then { ty: IrType:I64; }
				if { op == 'post++' || op == 'post--' || op == '++' || op == '--' } then {
					return lowerIncDec(op: op, operand: operand, ty: ty);
				}
				local String is v: lowerExpr(expr: operand);
				local String is dst: b:nextTmp();
				b:emit(inst: IrInst:UnaryOp(dst: dst, op: op, operand: v, ty: ty));
				return dst;
			},
			Expression:Binary: local Function(String is op, Expression is left, Expression is right){
				return lowerBinaryExpr(expr: expr, op: op, left: left, right: right);
			},
			Expression:FieldAccess: local Function(Expression is target, String is fieldName){
				local String is obj: lowerExpr(expr: target);
				local String is sname: structNameForExpr(expr: target);
				if { expr:methodRefName != '' } then {
					return b:lowerMethodRef(expr: expr, recvObj: obj, recvStruct: sname);
				}
				local IrStruct is st: b:mod:findStruct(name: sname);
				local Int is fidx: st:fieldIndex(name: fieldName);
				if { fidx >= 0 } then {
					return b:emitLoadField(objPtr: obj, sname: sname, st: st, fidx: fidx, fieldName: fieldName);
				}
				return '0';
			},
			Expression:Path: local Function([String] is segments){
				return lowerPathExpr(expr: expr, segments: segments);
			},
			Expression:Cast: local Function(Expression is inner, String is target, [Expression] is args){
				return lowerCastExpr(inner: inner, target: target, args: args);
			},
			Expression:ArrayLit: local Function([Expression] is items){
				return lowerArrayLitExpr(expr: expr, items: items);
			},
			Expression:MapLit: local Function([Expression] is keys, [Expression] is values){
				return lowerMapLitExpr(expr: expr, keys: keys, values: values);
			},
			Expression:Index: local Function(Expression is target, Expression is index){
				return lowerIndexExpr(expr: expr, target: target, index: index);
			},
			Expression:AnonFn: local Function(Type is returnType, [Parameter] is params, [Statement] is body){
				return b:lowerAnonFn(returnType: returnType, params: params, body: body, isConcurrentTask: expr:isConcurrentTask);
			},
			Expression:Call: local Function(CallData is call){
				return b:lowerCall(expr: expr, call: call);
			},
			Expression:AnonClass: local Function(ClassInfo is anonCls, [NamedArg] is inputArgs){
				return lowerAnonClassExpr(anonCls: anonCls, inputArgs: inputArgs);
			}
		], default: {
			b:addError(msg: 'Unhandled expression node.');
			if { b:irTypeForSem(st: expr:getSemType()) == IrType:Ptr } then {
				return 'null';
			}
			return '0';
		});
	}

	local Function of String is lowerAnonClassExpr(ClassInfo is anonCls, [NamedArg] is inputArgs){
		local String is clsName: b:irStructNameForClass(cls: anonCls);
		local String is obj: b:nextTmp();
		b:emit(inst: IrInst:AllocObj(dst: obj, structName: clsName, destroyFn: b:destroyFnFor(structName: clsName)));
		local [IrType] is aTypes: [IrType:Ptr];
		local [String] is aVals: [obj];
		times inputArgs:length() { (Int is ai)
			local NamedArg is ia: inputArgs:get(index: ai);
			local Expression is valExpr: ia:value;
			local String is v: b:lowerExpr(expr: valExpr);
			local IrType is vTy: b:irTypeForSem(st: valExpr:getSemType());
			local Type is fAstType: Type:EMPTY;
			times anonCls:members:length() { (Int is mi)
				local Member is am: anonCls:members:get(index: mi);
				if { am:kind == MemberKind:FIELD && am:name == ia:name } then {
					fAstType: am:memberType;
				}
			}
			local IrType is fTy: if({ !fAstType:isEmpty() }, { b:irTypeForNode(t: fAstType) }, { vTy });
			local SemType is veSem: valExpr:getSemType();
			if { fAstType:isAtomic() && !veSem:isAtomic() && !veSem:isAny() && !veSem:isEmpty() && fAstType:params:length() >= 1 } then {
				local SemType is atSc: SemTypes:fromAstType(t: fAstType:params:get(index: 0));
				v: b:emitAtomicCellNew(scalarVal: v, fromTy: vTy, scalarSem: atSc);
				vTy: IrType:Ptr;
			}
			if { fAstType:isLocked() && !veSem:isLocked() && !veSem:isAny() && !veSem:isEmpty() } then {
				v: b:emitLockedNew(val: v, fromTy: vTy);
				vTy: IrType:Ptr;
			}
			v: b:castIfNeeded(val: v, fromTy: vTy, toTy: fTy);
			aTypes:push(item: fTy);
			aVals:push(item: v);
		}
		b:emit(inst: IrInst:IrCall(
			dst: '', hasDst: false, retType: IrType:Void,
			callee: clsName . '_init', argTypes: aTypes, args: aVals
		));
		b:emitCheckUnwindAfterCall(callee: clsName . '_init');
		b:emitClaimPool(val: obj);
		return obj;
	}

	local Function of String is lowerBinaryExpr(Expression is expr, String is op, Expression is left, Expression is right){
		if { op == '&&' || op == '||' } then {
			if { b:blkTerminated } then { return 'false'; }
			local String is resSlot: b:nextTmp();
			b:emit(inst: IrInst:Alloca(slot: resSlot, ty: IrType:I1));
			local String is lVal: lowerExpr(expr: left);
			local IrType is lTy: b:irTypeForSem(st: left:getSemType());
			if { lTy != IrType:I1 && lTy != IrType:Void } then {
				lVal: b:castIfNeeded(val: lVal, fromTy: lTy, toTy: IrType:I1);
			}
			b:emit(inst: IrInst:Store(slot: resSlot, val: lVal, ty: IrType:I1));
			local String is rhsLbl: b:nextLabel(prefix: 'sc_rhs');
			local String is endLbl: b:nextLabel(prefix: 'sc_end');
			if { op == '&&' } then {
				b:terminate(inst: IrInst:CondBr(cond: lVal, thenLabel: rhsLbl, elseLabel: endLbl));
			} else {
				b:terminate(inst: IrInst:CondBr(cond: lVal, thenLabel: endLbl, elseLabel: rhsLbl));
			}
			local IrBlock is rhsBlk: b:curFn:addBlock(label: rhsLbl);
			b:switchBlock(blk: rhsBlk);
			local String is rVal: lowerExpr(expr: right);
			local IrType is rTy: b:irTypeForSem(st: right:getSemType());
			if { rTy != IrType:I1 && rTy != IrType:Void } then {
				rVal: b:castIfNeeded(val: rVal, fromTy: rTy, toTy: IrType:I1);
			}
			b:emit(inst: IrInst:Store(slot: resSlot, val: rVal, ty: IrType:I1));
			b:terminate(inst: IrInst:Br(target: endLbl));
			local IrBlock is endBlk: b:curFn:addBlock(label: endLbl);
			b:switchBlock(blk: endBlk);
			local String is scDst: b:nextTmp();
			b:emit(inst: IrInst:Load(dst: scDst, slot: resSlot, ty: IrType:I1));
			return scDst;
		}
		if { op == '.' } then {
			return b:lowerConcatChainNoClaim(expr: expr);
		}
		if { op == 'is' } then {
			local String is typeTestTarget: match(on: right, when: [
				Expression:Ident: local Function of String(String is rNm){
					if { !b:localSlots:has(key: rNm) && b:clsQNameMap:has(key: rNm) } then {
						return rNm;
					}
					return '';
				},
				else: { '' }
			]);
			if { typeTestTarget != '' } then {
				local String is lv: lowerExpr(expr: left);
				local IrType is lTy: b:irTypeForSem(st: left:getSemType());
				if { lTy != IrType:Ptr } then {
					local String is fDst: b:nextTmp();
					b:emit(inst: IrInst:ConstBool(dst: fDst, value: false));
					return fDst;
				}
				local String is tQName: b:clsQNameMap:get(key: typeTestTarget, default: '');
				local Int is tStrId: b:mod:internStringLiteral(value: tQName);
				local String is tPtr: b:nextTmp();
				b:emit(inst: IrInst:GlobalAddr(dst: tPtr, globalName: ".str.{{tStrId}}"));
				local String is isDst: b:nextTmp();
				b:emit(inst: IrInst:IrCall(
					dst: isDst, hasDst: true, retType: IrType:I1,
					callee: 'spec_is_instance', argTypes: [IrType:Ptr, IrType:Ptr], args: [lv, tPtr]
				));
				return isDst;
			}
		}
		local String is l: lowerExpr(expr: left);
		local String is r: lowerExpr(expr: right);
		local String is dst: b:nextTmp();
		local SemType is lSem: left:getSemType();
		local SemType is rSem: right:getSemType();
		if { op == '==' || op == '!=' || op == 'is' || op == '<' || op == '<=' || op == '>' || op == '>=' } then {
			local String is cmpOpName: if({ op == 'is' }, { '==' }, { op });
			return lowerCompareExpr(op: cmpOpName, l: l, r: r, dst: dst, lSem: lSem, rSem: rSem);
		}
		local SemType is eSem: expr:getSemType();
		local IrType is ty: b:irTypeForSem(st: eSem);
		if { ty == IrType:Void } then { ty: IrType:I64; }
		local String is binOp: op;
		if { b:isIntIrType(ty: ty) && (eSem:isUnsigned() || lSem:isUnsigned()) } then {
			if { op == '>>' } then { binOp: '>>>'; }
			if { op == '/' } then { binOp: 'u/'; }
			if { op == '%' } then { binOp: 'u%'; }
		}
		if { op == '<<' || op == '>>' } then {
			local IrType is rShiftTy: b:irTypeForSem(st: rSem);
			if { rShiftTy != ty && rShiftTy != IrType:Void } then {
				r: b:castIfNeededUnsigned(val: r, fromTy: rShiftTy, toTy: ty);
			}
		}
		b:emit(inst: IrInst:BinOp(dst: dst, op: binOp, lhs: l, rhs: r, ty: ty));
		return dst;
	}

	local Function of String is emitFormStructuralCompare(String is op, String is l, String is r, String is dst, String is sname){
		local IrStruct is st: b:mod:findStruct(name: sname);
		if { st:name == '' || st:fieldTypes:length() <= 2 } then {
			b:emit(inst: IrInst:ConstBool(dst: dst, value: op == '=='));
			return dst;
		}
		local String is resSlot: b:nextTmp();
		b:emit(inst: IrInst:Alloca(slot: resSlot, ty: IrType:I1));
		local String is samePtr: b:nextTmp();
		b:emit(inst: IrInst:Cmp(dst: samePtr, op: '==', lhs: l, rhs: r, ty: IrType:Ptr));
		local String is sameLbl: b:nextLabel(prefix: 'form_eq_same');
		local String is chkNullLbl: b:nextLabel(prefix: 'form_eq_null');
		local String is cmpLbl: b:nextLabel(prefix: 'form_eq_fields');
		local String is doneLbl: b:nextLabel(prefix: 'form_eq_done');
		local IrBlock is sameBlk: b:curFn:addBlock(label: sameLbl);
		local IrBlock is chkNullBlk: b:curFn:addBlock(label: chkNullLbl);
		local IrBlock is cmpBlk: b:curFn:addBlock(label: cmpLbl);
		local IrBlock is doneBlk: b:curFn:addBlock(label: doneLbl);
		b:terminate(inst: IrInst:CondBr(cond: samePtr, thenLabel: sameLbl, elseLabel: chkNullLbl));

		b:switchBlock(blk: sameBlk);
		local String is tSame: b:nextTmp();
		b:emit(inst: IrInst:ConstBool(dst: tSame, value: true));
		b:emit(inst: IrInst:Store(slot: resSlot, val: tSame, ty: IrType:I1));
		b:terminate(inst: IrInst:Br(target: doneLbl));

		b:switchBlock(blk: chkNullBlk);
		local String is lNonNull: b:nextTmp();
		b:emit(inst: IrInst:Cmp(dst: lNonNull, op: '!=', lhs: l, rhs: 'null', ty: IrType:Ptr));
		local String is rNonNull: b:nextTmp();
		b:emit(inst: IrInst:Cmp(dst: rNonNull, op: '!=', lhs: r, rhs: 'null', ty: IrType:Ptr));
		local String is bothNonNull: b:nextTmp();
		b:emit(inst: IrInst:BinOp(dst: bothNonNull, op: '&', lhs: lNonNull, rhs: rNonNull, ty: IrType:I1));
		local String is fNull: b:nextTmp();
		b:emit(inst: IrInst:ConstBool(dst: fNull, value: false));
		b:emit(inst: IrInst:Store(slot: resSlot, val: fNull, ty: IrType:I1));
		b:terminate(inst: IrInst:CondBr(cond: bothNonNull, thenLabel: cmpLbl, elseLabel: doneLbl));

		b:switchBlock(blk: cmpBlk);
		local String is acc: b:nextTmp();
		b:emit(inst: IrInst:ConstBool(dst: acc, value: true));
		range 2 st:fieldTypes:length() { (Int is fi)
			local IrType is fty: st:fieldTypes:get(index: fi);
			local String is lp: b:nextTmp();
			b:emit(inst: IrInst:FieldPtr(dst: lp, objPtr: l, structName: sname, fieldIndex: fi));
			local String is lv: b:nextTmp();
			b:emit(inst: IrInst:Load(dst: lv, slot: lp, ty: fty));
			local String is rp: b:nextTmp();
			b:emit(inst: IrInst:FieldPtr(dst: rp, objPtr: r, structName: sname, fieldIndex: fi));
			local String is rv: b:nextTmp();
			b:emit(inst: IrInst:Load(dst: rv, slot: rp, ty: fty));
			local String is fnm: st:fieldNames:get(index: fi);
			local String is fKey: "{{sname}}:{{fnm}}";
			local String is fEq: b:nextTmp();
			local Boolean is nestedForm: false;
			if { fty == IrType:Ptr && b:fieldSemTypes:has(key: fKey) } then {
				local SemType is fSem: b:fieldSemTypes:get(key: fKey, default: SemTypes:EMPTY);
				local String is fStruct: b:cStructName(qname: fSem:baseName());
				if { b:isFormStruct(structName: fStruct) } then {
					nestedForm: true;
					fEq: emitFormStructuralCompare(op: '==', l: lv, r: rv, dst: fEq, sname: fStruct);
				} else {
					local String is eqCallee: b:resolveCoreContractCallee(st: fSem, ifaceName: 'Equatable', methodName: 'isEqual');
					if { eqCallee != '' } then {
						nestedForm: true;
						fEq: b:emitEquatableCompare(callee: eqCallee, l: lv, r: rv, dst: fEq, invert: false);
					}
				}
			}
			if { !nestedForm } then {
				b:emit(inst: IrInst:Cmp(dst: fEq, op: '==', lhs: lv, rhs: rv, ty: fty));
			}
			local String is nextAcc: b:nextTmp();
			b:emit(inst: IrInst:BinOp(dst: nextAcc, op: '&', lhs: acc, rhs: fEq, ty: IrType:I1));
			acc: nextAcc;
		}
		b:emit(inst: IrInst:Store(slot: resSlot, val: acc, ty: IrType:I1));
		b:terminate(inst: IrInst:Br(target: doneLbl));

		b:switchBlock(blk: doneBlk);
		local String is eqOut: b:nextTmp();
		b:emit(inst: IrInst:Load(dst: eqOut, slot: resSlot, ty: IrType:I1));
		if { op == '!=' } then {
			b:emit(inst: IrInst:UnaryOp(dst: dst, op: '!', operand: eqOut, ty: IrType:I1));
			return dst;
		}
		return eqOut;
	}

	local Function of String is lowerCompareExpr(String is op, String is l, String is r, String is dst, SemType is lSem, SemType is rSem){
		local IrType is cmpTy: b:irTypeForSem(st: lSem);
		if { cmpTy == IrType:Void } then { cmpTy: IrType:I64; }
		if { cmpTy == IrType:Ptr && (op == '==' || op == '!=') } then {
			local String is eqCallee: b:resolveCoreContractCallee(st: lSem, ifaceName: 'Equatable', methodName: 'isEqual');
			if { eqCallee == '' } then {
				eqCallee: b:resolveCoreContractCallee(st: rSem, ifaceName: 'Equatable', methodName: 'isEqual');
			}
			if { eqCallee != '' } then {
				return b:emitEquatableCompare(callee: eqCallee, l: l, r: r, dst: dst, invert: op == '!=');
			}
		}
		if { cmpTy == IrType:Ptr && (op == '<' || op == '<=' || op == '>' || op == '>=') } then {
			local String is cmpCallee: b:resolveCoreContractCallee(st: lSem, ifaceName: 'Comparable', methodName: 'compareTo');
			if { cmpCallee == '' } then {
				cmpCallee: b:resolveCoreContractCallee(st: rSem, ifaceName: 'Comparable', methodName: 'compareTo');
			}
			if { cmpCallee != '' } then {
				local String is cmpRes: b:nextTmp();
				b:emit(inst: IrInst:IrCall(
					dst: cmpRes, hasDst: true, retType: IrType:I64,
					callee: cmpCallee, argTypes: [IrType:Ptr, IrType:Ptr], args: [l, r]
				));
				local String is zeroV: b:nextTmp();
				b:emit(inst: IrInst:ConstInt(dst: zeroV, value: 0));
				b:emit(inst: IrInst:Cmp(dst: dst, op: op, lhs: cmpRes, rhs: zeroV, ty: IrType:I64));
				return dst;
			}
		}
		if { cmpTy == IrType:Ptr && (op == '==' || op == '!=') } then {
			local String is lSn: b:cStructName(qname: lSem:baseName());
			local String is rSn: b:cStructName(qname: rSem:baseName());
			if { lSn != '' && lSn == rSn && b:isFormStruct(structName: lSn) } then {
				return emitFormStructuralCompare(op: op, l: l, r: r, dst: dst, sname: lSn);
			}
		}
		if { cmpTy == IrType:Ptr } then {
			if { l == '0' || r == '0' } then {
				b:addError(msg: 'Cannot compare Void expression against pointer.');
				if { l == '0' } then { l: 'null'; }
				if { r == '0' } then { r: 'null'; }
			}
		}
		local String is cmpOp: op;
		if { b:isIntIrType(ty: cmpTy) && (op == '<' || op == '<=' || op == '>' || op == '>=') && (lSem:isUnsigned() || rSem:isUnsigned()) } then {
			cmpOp: 'u' . op;
		}
		local IrType is rCmpTy: b:irTypeForSem(st: rSem);
		if { rCmpTy != cmpTy && rCmpTy != IrType:Void } then {
			r: if({ rSem:isUnsigned() }, { b:castIfNeededUnsigned(val: r, fromTy: rCmpTy, toTy: cmpTy) }, { b:castIfNeeded(val: r, fromTy: rCmpTy, toTy: cmpTy) });
		}
		b:emit(inst: IrInst:Cmp(dst: dst, op: cmpOp, lhs: l, rhs: r, ty: cmpTy));
		return dst;
	}

	local Function of String is lowerPathExpr(Expression is expr, [String] is segments){
		if { expr:methodRefName != '' } then {
			if { expr:methodRefIsHeld } then {
				return b:lowerMethodRef(expr: expr, recvObj: '', recvStruct: '');
			}
			local PathFieldTarget is target: resolvePathField(segments: segments);
			return b:lowerMethodRef(expr: expr, recvObj: target:objPtr, recvStruct: target:structName);
		}
		if { segments:length() >= 2 } then {
			local String is seg0: segments:get(index: 0);
			local String is seg1: segments:get(index: 1);
			local String is hk: "{{seg0}}:{{seg1}}";
			if { segments:length() == 2 && !b:localSlots:has(key: seg0) && b:heldFields:has(key: hk) } then {
				local String is owner: b:heldFields:get(key: hk, default: '');
				local IrType is hty: b:irTypeForNode(t: b:heldFieldTypes:get(key: "{{owner}}:{{seg1}}", default: Type:EMPTY));
				if { hty == IrType:Void } then { hty: IrType:Ptr; }
				local String is dst: b:nextTmp();
				b:emit(inst: IrInst:IrCall(dst: dst, hasDst: true, retType: hty, callee: "{{owner}}_{{seg1}}__ensure", argTypes: [], args: []));
				if { hty == IrType:Ptr } then { b:emitClaimPool(val: dst); }
				return dst;
			}
			local String is varStruct: "{{seg0}}_{{seg1}}";
			if { segments:length() == 2 && !b:localSlots:has(key: seg0) && b:mod:findStruct(name: varStruct):name != '' } then {
				if { !b:unitVariantSeen:has(key: varStruct) } then {
					b:unitVariantSeen:set(key: varStruct, value: true);
					b:pendingUnitVariants:push(item: varStruct);
				}
				local String is vdst: b:nextTmp();
				b:emit(inst: IrInst:IrCall(dst: vdst, hasDst: true, retType: IrType:Ptr, callee: varStruct . '__singleton', argTypes: [], args: []));
				return vdst;
			}
			if { segments:length() == 2 && !b:localSlots:has(key: seg0) } then {
				local String is rSym: b:findHeldResolver(clsName: seg0);
				if { rSym != '' } then {
					local Int is rSid: b:mod:internStringLiteral(value: seg1);
					local String is rNameStr: b:nextTmp();
					b:emit(inst: IrInst:ConstString(dst: rNameStr, strId: rSid));
					local IrType is rTy: b:irTypeForNode(t: b:heldResolverRetTypes:get(key: rSym, default: Type:EMPTY));
					if { rTy == IrType:Void } then { rTy: IrType:Ptr; }
					local String is rDst: b:nextTmp();
					b:emit(inst: IrInst:IrCall(
						dst: rDst, hasDst: true, retType: rTy,
						callee: rSym . '_held_resolve', argTypes: [IrType:Ptr], args: [rNameStr]
					));
					if { rTy == IrType:Ptr } then { b:emitClaimPool(val: rDst); }
					return rDst;
				}
			}
			local PathFieldTarget is target: resolvePathField(segments: segments, rootOverride: expr:pathRootType);
			if { target:fieldIndex >= 0 } then {
				local String is obj: target:objPtr;
				local String is sname: target:structName;
				local IrStruct is st: b:mod:findStruct(name: sname);
				return b:emitLoadField(
					objPtr: obj, sname: sname, st: st, fidx: target:fieldIndex,
					fieldName: segments:get(index: segments:length() - 1)
				);
			}
		}
		if { b:irTypeForSem(st: expr:getSemType()) == IrType:Ptr } then {
			return 'null';
		}
		return '0';
	}

	local Function of String is lowerCastExpr(Expression is inner, String is target, [Expression] is args){
		local String is v: lowerExpr(expr: inner);
		if { target == 'Void' } then {
			return '';
		}
		local SemType is inSem: inner:getSemType();
		local IrType is fromTy: b:irTypeForSem(st: inSem);
		if { target == 'Hex' || target == 'Bin' || target == 'Oct' } then {
			local Int is base: 16;
			if { target == 'Bin' } then { base: 2; }
			if { target == 'Oct' } then { base: 8; }
			local String is baseVal: b:nextTmp();
			b:emit(inst: IrInst:ConstInt(dst: baseVal, value: base));
			if { fromTy == IrType:Ptr } then {
				local String is defVal: b:nextTmp();
				b:emit(inst: IrInst:ConstInt(dst: defVal, value: 0));
				local String is dstP: b:nextTmp();
				b:emit(inst: IrInst:IrCall(
					dst: dstP, hasDst: true, retType: IrType:I64,
					callee: 'Str_parseInt', argTypes: [IrType:Ptr, IrType:I64, IrType:I64], args: [v, baseVal, defVal]
				));
				return dstP;
			}
			local String is digitsVal: '';
			if { args:length() > 0 } then {
				digitsVal: lowerExpr(expr: args:get(index: 0));
			} else {
				digitsVal: b:nextTmp();
				b:emit(inst: IrInst:ConstInt(dst: digitsVal, value: 0));
			}
			local String is baseV: if({ inSem:isUnsigned() }, {
				b:castIfNeededUnsigned(val: v, fromTy: fromTy, toTy: IrType:I64)
			}, {
				b:castIfNeeded(val: v, fromTy: fromTy, toTy: IrType:I64)
			});
			local String is dstB: b:nextTmp();
			b:emit(inst: IrInst:IrCall(
				dst: dstB, hasDst: true, retType: IrType:Ptr,
				callee: 'Str_intToBase', argTypes: [IrType:Ptr, IrType:I64, IrType:I64, IrType:I64],
				args: ['null', baseV, baseVal, digitsVal]
			));
			return dstB;
		}
		local IrType is toTy: b:irTypeFor(specType: target);
		if { target == 'Byte' && inSem:primitive() != Primitive:BYTE } then {
			local String is bv: if({ inSem:isUnsigned() }, {
				b:castIfNeededUnsigned(val: v, fromTy: fromTy, toTy: IrType:I64)
			}, {
				b:castIfNeeded(val: v, fromTy: fromTy, toTy: IrType:I64)
			});
			local String is dstByte64: b:nextTmp();
			b:emit(inst: IrInst:IrCall(dst: dstByte64, hasDst: true, retType: IrType:I64, callee: '__spec_check_byte', argTypes: [IrType:I64], args: [bv]));
			return b:castIfNeededUnsigned(val: dstByte64, fromTy: IrType:I64, toTy: IrType:I8);
		}
		if { b:isIntIrType(ty: toTy) && b:hasCastableEntry(st: inSem, targetName: 'Int') } then {
			local String is base10: b:nextTmp();
			b:emit(inst: IrInst:ConstInt(dst: base10, value: 10));
			local String is def0: b:nextTmp();
			b:emit(inst: IrInst:ConstInt(dst: def0, value: 0));
			local String is dstI: b:nextTmp();
			b:emit(inst: IrInst:IrCall(
				dst: dstI, hasDst: true, retType: IrType:I64,
				callee: 'Str_parseInt', argTypes: [IrType:Ptr, IrType:I64, IrType:I64], args: [v, base10, def0]
			));
			if { b:isUnsignedSpecType(specType: target) } then {
				return b:castIfNeededUnsigned(val: dstI, fromTy: IrType:I64, toTy: toTy);
			}
			return b:castIfNeeded(val: dstI, fromTy: IrType:I64, toTy: toTy);
		}
		if { (toTy == IrType:F64 || toTy == IrType:F32) && b:hasCastableEntry(st: inSem, targetName: 'Float') } then {
			local String is defF0: b:nextTmp();
			b:emit(inst: IrInst:ConstFloat(dst: defF0, text: '0.0'));
			local String is dstF: b:nextTmp();
			b:emit(inst: IrInst:IrCall(
				dst: dstF, hasDst: true, retType: IrType:F64,
				callee: 'Str_parseFloat', argTypes: [IrType:Ptr, IrType:F64], args: [v, defF0]
			));
			return b:castIfNeeded(val: dstF, fromTy: IrType:F64, toTy: toTy);
		}
		if { (target == 'String' || target == 'Str') && (fromTy != IrType:Ptr || inSem:isRawPtr()) } then {
			return b:emitScalarToString(val: v, fromTy: fromTy, fromSpec: inSem:baseName(), claimPool: false);
		}
		if { fromTy == toTy } then {
			return lowerSameTypeCast(v: v, fromTy: fromTy, inSem: inSem, target: target);
		}
		local String is dst: b:nextTmp();
		if { inSem:isUnsigned() || b:isUnsignedSpecType(specType: target) } then {
			b:emit(inst: IrInst:IrCastU(dst: dst, val: v, fromType: fromTy, toType: toTy));
		} else {
			b:emit(inst: IrInst:IrCast(dst: dst, val: v, fromType: fromTy, toType: toTy));
		}
		return dst;
	}

	local Function of String is lowerSameTypeCast(String is v, IrType is fromTy, SemType is inSem, String is target){
		local String is inKey: inSem:toKey();
		local Boolean is alreadyTarget: !inSem:isAny() && (inKey == target
			|| b:isSubtypeByName(sub: inSem:baseName(), base: target)
			|| b:isSubtypeByName(sub: target, base: inSem:baseName()));
		if { fromTy == IrType:Ptr && (target == 'String' || target == 'Str') && !alreadyTarget && (b:clsMap:has(key: inKey) || inSem:isAny()) } then {
			if { inSem:isAny() } then {
				return emitObjectToString(objVal: v, specType: 'Any');
			}
			local String is tnCast: b:nextTmp();
			b:emit(inst: IrInst:IrCall(dst: tnCast, hasDst: true, retType: IrType:Ptr, callee: 'spec_type_name', argTypes: [IrType:Ptr], args: [v]));
			return tnCast;
		}
		local Boolean is isContainerTarget: target == 'Buf' || target == 'Array' || target == 'Map' || target == 'List'
			|| target:startsWith(prefix: 'Array of ') || target:startsWith(prefix: 'Map of ')
			|| target:startsWith(prefix: 'Array__') || target:startsWith(prefix: 'Map__') || target:startsWith(prefix: 'List__');
		if { fromTy == IrType:Ptr && inSem:isAny() && isContainerTarget } then {
			local Int is pStrId: b:mod:internStringLiteral(value: target);
			local String is pPtr: b:nextTmp();
			b:emit(inst: IrInst:GlobalAddr(dst: pPtr, globalName: ".str.{{pStrId}}"));
			local String is pcDst: b:nextTmp();
			b:emit(inst: IrInst:IrCall(
				dst: pcDst, hasDst: true, retType: IrType:Ptr,
				callee: 'spec_ptr_check', argTypes: [IrType:Ptr, IrType:Ptr], args: [v, pPtr]
			));
			return pcDst;
		}
		local Boolean is isClassTarget: target != 'Any' && target != '' && target != 'String' && target != 'Str'
			&& !isContainerTarget && b:clsQNameMap:has(key: target);
		if { fromTy == IrType:Ptr && isClassTarget } then {
			local String is tQName: b:clsQNameMap:get(key: target, default: '');
			local Int is tStrId: b:mod:internStringLiteral(value: tQName);
			local String is tPtr: b:nextTmp();
			b:emit(inst: IrInst:GlobalAddr(dst: tPtr, globalName: ".str.{{tStrId}}"));
			local String is ccDst: b:nextTmp();
			b:emit(inst: IrInst:IrCall(
				dst: ccDst, hasDst: true, retType: IrType:Ptr,
				callee: 'spec_cast_check', argTypes: [IrType:Ptr, IrType:Ptr], args: [v, tPtr]
			));
			return ccDst;
		}
		return v;
	}

	local Function of String is lowerListLitExpr(String is arr, SemType is rtSem, String is rtName, [Expression] is items){
		local String is listStruct: b:cStructName(qname: rtName);
		local SemType is lElemSem: rtSem:elemType();
		local String is lElemName: lElemSem:baseName();
		local Boolean is lElemFromSpec: false;
		local Type is lElemNode: Type:EMPTY;
		if { lElemName == '' && b:specClassArgsMap:has(key: rtName) } then {
			local [Type] is emptyTypes: [];
			local [Type] is lArgs: b:specClassArgsMap:get(key: rtName, default: emptyTypes);
			if { lArgs:length() >= 1 } then {
				lElemNode: lArgs:get(index: 0);
				lElemName: lElemNode:name;
				lElemFromSpec: true;
			}
		}
		local Boolean is isByteLit: Primitive:of(lElemName) == Primitive:BYTE;
		local Int is lEk: 0;
		if { !isByteLit } then {
			if { lElemName != '' } then {
				if { lElemFromSpec } then {
					if { b:isArcTypeNode(t: lElemNode) || lElemNode:isAny() } then { lEk: 1; }
				} else {
					if { b:isArcTypeSem(st: lElemSem) || lElemSem:isAny() } then { lEk: 1; }
				}
			} else {
				if { items:length() > 0 } then {
					local Boolean is allListPtr: true;
					local Int is loi: 0;
					while { loi < items:length() && allListPtr } {
						local SemType is lItSem: items:get(index: loi):getSemType();
						if { b:irTypeForSem(st: lItSem) != IrType:Ptr || lItSem:isRawPtr() } then {
							allListPtr: false;
						}
						loi++;
					}
					if { allListPtr } then { lEk: 1; }
				} else {
					lEk: 1;
				}
			}
		}
		local IrType is lElemIrTy: if({ lElemName != '' }, {
			if({ lElemFromSpec }, { b:irTypeForNode(t: lElemNode) }, { b:irTypeForSem(st: lElemSem) })
		}, { IrType:Ptr });
		if { lElemIrTy == IrType:Void } then { lElemIrTy: IrType:Ptr; }
		b:emit(inst: IrInst:AllocObj(dst: arr, structName: listStruct, destroyFn: b:destroyFnFor(structName: listStruct)));
		local String is lBmV: b:nextTmp();
		b:emit(inst: IrInst:ConstBool(dst: lBmV, value: isByteLit));
		local String is lEkV: b:nextTmp();
		b:emit(inst: IrInst:ConstInt(dst: lEkV, value: lEk));
		b:emit(inst: IrInst:IrCall(
			dst: '', hasDst: false, retType: IrType:Void,
			callee: listStruct . '_init', argTypes: [IrType:Ptr, IrType:I1, IrType:I64], args: [arr, lBmV, lEkV]
		));
		local SemType is listElemU: if({ lElemFromSpec }, { SemTypes:fromAstType(t: lElemNode) }, { lElemSem });
		times items:length() { (Int is li)
			local Expression is lit: items:get(index: li);
			local String is liv: lowerExpr(expr: lit);
			local IrType is lity: b:irTypeForSem(st: lit:getSemType());
			if { lity == IrType:Void } then {
				b:addError(msg: 'Cannot store Void expression in List literal.');
			} else {
				if { listElemU:isUnion() } then {
					liv: b:emitPackUnionIfNeeded(val: liv, valTy: lity, srcSem: lit:getSemType(), targetSem: listElemU);
					lity: IrType:Ptr;
				}
				local String is lArg: b:castIfNeeded(val: liv, fromTy: lity, toTy: lElemIrTy);
				b:emit(inst: IrInst:IrCall(
					dst: '', hasDst: false, retType: IrType:Void,
					callee: listStruct . '_push', argTypes: [IrType:Ptr, lElemIrTy], args: [arr, lArg]
				));
			}
		}
		b:emitClaimPool(val: arr);
		return arr;
	}

	local Function of String is lowerArrayLitExpr(Expression is expr, [Expression] is items){
		local String is arr: b:nextTmp();
		local SemType is rtSem: expr:getSemType();
		local String is rtName: rtSem:baseName();
		local String is rtBase: b:specBaseMap:get(key: rtName, default: '');
		if { rtBase == 'List' || rtSem:isList() } then {
			return lowerListLitExpr(arr: arr, rtSem: rtSem, rtName: rtName, items: items);
		}
		local Boolean is isObjArr: false;
		if { items:length() > 0 } then {
			local Boolean is allObj: true;
			local Int is oi: 0;
			while { oi < items:length() && allObj } {
				if { b:irTypeForSem(st: items:get(index: oi):getSemType()) != IrType:Ptr } then {
					allObj: false;
				}
				oi++;
			}
			if { allObj } then { isObjArr: true; }
		} else {
			local Boolean is foundSpecElem: false;
			if { (rtBase == 'Array' || rtBase == 'List') && b:specClassArgsMap:has(key: rtName) } then {
				local [Type] is emptyTypes: [];
				local [Type] is aArgs: b:specClassArgsMap:get(key: rtName, default: emptyTypes);
				if { aArgs:length() >= 1 } then {
					local Type is elemNode: aArgs:get(index: 0);
					foundSpecElem: elemNode:name != '';
					if { foundSpecElem && (b:isArcTypeNode(t: elemNode) || elemNode:isAny()) } then {
						isObjArr: true;
					}
				}
			}
			if { !foundSpecElem } then {
				local SemType is elemSem: rtSem:elemType();
				if { !elemSem:isEmpty() && (b:isArcTypeSem(st: elemSem) || elemSem:isAny()) } then {
					isObjArr: true;
				}
			}
		}
		local String is arrStruct: b:cStructName(qname: rtName);
		if { !((rtBase == 'Array' || rtSem:isArray()) && b:mod:findStruct(name: arrStruct):name != '') } then {
			arrStruct: 'Array';
		}
		b:emit(inst: IrInst:AllocObj(dst: arr, structName: arrStruct, destroyFn: b:destroyFnFor(structName: arrStruct)));
		local Int is ekInt: if({ isObjArr }, { 1 }, { 0 });
		local String is ekV: b:nextTmp();
		b:emit(inst: IrInst:ConstInt(dst: ekV, value: ekInt));
		b:emit(inst: IrInst:IrCall(
			dst: '', hasDst: false, retType: IrType:Void,
			callee: arrStruct . '_init', argTypes: [IrType:Ptr, IrType:I64], args: [arr, ekV]
		));
		local SemType is arrElemU: rtSem:elemType();
		times items:length() { (Int is ii)
			local Expression is it: items:get(index: ii);
			local String is iv: lowerExpr(expr: it);
			local IrType is ity: b:irTypeForSem(st: it:getSemType());
			if { arrElemU:isUnion() } then {
				iv: b:emitPackUnionIfNeeded(val: iv, valTy: ity, srcSem: it:getSemType(), targetSem: arrElemU);
				ity: IrType:Ptr;
			}
			local String is ip: iv;
			if { ity == IrType:Void } then {
				b:addError(msg: 'Cannot store Void expression in Array literal.');
				ip: 'null';
			} else {
				if { ity != IrType:Ptr } then {
					ip: b:nextTmp();
					b:emit(inst: IrInst:IrCast(dst: ip, val: iv, fromType: ity, toType: IrType:Ptr));
				}
			}
			b:emit(inst: IrInst:IrCall(dst: '', hasDst: false, retType: IrType:Void, callee: 'Array_add', argTypes: [IrType:Ptr, IrType:Ptr], args: [arr, ip]));
		}
		b:emitClaimPool(val: arr);
		return arr;
	}

	local Function of String is lowerMapLitExpr(Expression is expr, [Expression] is keys, [Expression] is values){
		local String is mp: b:nextTmp();
		local Int is mapKk: 0;
		local Int is mapVk: 0;
		local SemType is resSem: expr:getSemType();
		local String is resName: resSem:baseName();
		if { keys:length() > 0 } then {
			local String is k0Name: keys:get(index: 0):getSemType():baseName();
			b:checkConcreteMapKindType(specType: k0Name, role: 'key');
			mapKk: b:mapKeyKindFor(specType: k0Name);
		} else {
			mapKk: b:resolveMapKeyKind(resSem: resSem);
		}
		if { values:length() > 0 } then {
			local Boolean is allArc: true;
			times values:length() { (Int is vi)
				local SemType is vItemSem: values:get(index: vi):getSemType();
				b:checkConcreteMapKindType(specType: vItemSem:baseName(), role: 'value');
				if { !b:isArcTypeSem(st: vItemSem) } then {
					allArc: false;
				}
			}
			if { allArc } then { mapVk: 1; }
		} else {
			mapVk: b:resolveMapValKind(resSem: resSem);
		}
		local String is mapStruct: b:cStructName(qname: resName);
		local String is resBase: b:specBaseMap:get(key: resName, default: '');
		local Boolean is isTbl: resBase == 'Table' || resSem:isTable() || resName == 'Table';
		if { !((resBase == 'Map' || resSem:isMap() || isTbl) && b:mod:findStruct(name: mapStruct):name != '') } then {
			mapStruct: if({ isTbl }, { 'Table' }, { 'Map' });
		}
		local String is setEntryCallee: if({ isTbl }, { 'Table_setEntry' }, { 'Map_setEntry' });
		b:emit(inst: IrInst:AllocObj(dst: mp, structName: mapStruct, destroyFn: b:destroyFnFor(structName: mapStruct)));
		local String is mkkV: b:nextTmp();
		b:emit(inst: IrInst:ConstInt(dst: mkkV, value: mapKk));
		local String is mvkV: b:nextTmp();
		b:emit(inst: IrInst:ConstInt(dst: mvkV, value: mapVk));
		b:emit(inst: IrInst:IrCall(
			dst: '', hasDst: false, retType: IrType:Void,
			callee: mapStruct . '_init', argTypes: [IrType:Ptr, IrType:I64, IrType:I64], args: [mp, mkkV, mvkV]
		));
		times keys:length() { (Int is mi)
			local Expression is ke: keys:get(index: mi);
			local Expression is ve: values:get(index: mi);
			local String is kv: lowerExpr(expr: ke);
			local IrType is kty: b:irTypeForSem(st: ke:getSemType());
			kv: b:castIfNeeded(val: kv, fromTy: kty, toTy: IrType:Ptr);
			local String is vv: lowerExpr(expr: ve);
			local IrType is vty: b:irTypeForSem(st: ve:getSemType());
			local String is vp: b:castIfNeeded(val: vv, fromTy: vty, toTy: IrType:Ptr);
			local String is isArcV: b:nextTmp();
			b:emit(inst: IrInst:ConstBool(dst: isArcV, value: b:isArcTypeSem(st: ve:getSemType())));
			b:emit(inst: IrInst:IrCall(
				dst: '', hasDst: false, retType: IrType:Void,
				callee: setEntryCallee, argTypes: [IrType:Ptr, IrType:Ptr, IrType:Ptr, IrType:I1], args: [mp, kv, vp, isArcV]
			));
		}
		b:emitClaimPool(val: mp);
		return mp;
	}

	local Function of String is lowerIndexExpr(Expression is expr, Expression is target, Expression is index){
		local String is tv: lowerExpr(expr: target);
		local String is iv: lowerExpr(expr: index);
		local String is raw: b:nextTmp();
		local SemType is tSem: target:getSemType();
		local String is tType: tSem:baseName();
		local SemType is eSem: expr:getSemType();
		if { tSem:isMap() || b:isMapRecvType(specType: tType) || tSem:isTable() || b:isTableRecvType(specType: tType) } then {
			local Boolean is isTbl: tSem:isTable() || b:isTableRecvType(specType: tType);
			local String is prefix: if({ isTbl }, { 'Table' }, { 'Map' });
			local String is kp: b:castIfNeeded(val: iv, fromTy: b:irTypeForSem(st: index:getSemType()), toTy: IrType:Ptr);
			if { !eSem:isEmpty() && !b:isSubtypeByName(sub: eSem:baseName(), base: 'Str') && b:isArcTypeSem(st: eSem) } then {
				b:emit(inst: IrInst:IrCall(
					dst: raw, hasDst: true, retType: IrType:Ptr,
					callee: "{{prefix}}_getChecked", argTypes: [IrType:Ptr, IrType:Ptr], args: [tv, kp]
				));
			} else {
				local String is mDef: 'null';
				if { eSem:isEmpty() || b:isSubtypeByName(sub: eSem:baseName(), base: 'Str') } then {
					mDef: b:nextTmp();
					local Int is esid: b:mod:internStringLiteral(value: '');
					b:emit(inst: IrInst:ConstString(dst: mDef, strId: esid));
				}
				b:emit(inst: IrInst:IrCall(
					dst: raw, hasDst: true, retType: IrType:Ptr,
					callee: "{{prefix}}_get", argTypes: [IrType:Ptr, IrType:Ptr, IrType:Ptr], args: [tv, kp, mDef]
				));
			}
		} else {
			local String is getCallee: if({ b:isListSem(st: tSem) }, { 'List_get' }, { 'Array_get' });
			b:emit(inst: IrInst:IrCall(dst: raw, hasDst: true, retType: IrType:Ptr, callee: getCallee, argTypes: [IrType:Ptr, IrType:I64], args: [tv, iv]));
		}
		local IrType is rty: b:irTypeForSem(st: eSem);
		if { rty != IrType:Ptr && rty != IrType:Void } then {
			local String is casted: b:nextTmp();
			b:emit(inst: IrInst:IrCast(dst: casted, val: raw, fromType: IrType:Ptr, toType: rty));
			return casted;
		}
		return raw;
	}

}
