#! Package base:compiler:checker
#! Extracted TypeChecker subsystem: StmtAndFlowChecker.

Class is StmtAndFlowChecker{
	replace [String] is namespace: ['base', 'compiler', 'checker'];

	merge [[String]] is using: [
		['base', 'compiler', 'ast', [Type, SemType, Expression, CallData, ControlKind, Statement, Parameter, Member, MemberKind, ClassInfo, NamedArg, ContractMethod, MetadataField, Primitive]],
		['base', 'compiler', 'lexer', Keyword],
		['base', 'compiler', 'checker', [TypeChecker, CheckerScopeState, ThreadingChecker]],
		['base', 'compiler', 'checker', as SemTypes()],
		['base', 'struct', [Array, Map]],
		['base', 'iterator'],
		['base', 'sys', as Output()]
	];

	TypeChecker is tc;

	replace Function is init(TypeChecker is tc){
		:tc: tc;
	}

	## True when [expr] is rooted in a local variable declared inside the
	## current `lazy({ ... })` block (`:lazyLocalVars`).
	Function of Boolean is isLazyLocalTarget(Expression is expr){
		return match(on: expr, when: [
			Expression:Ident: local Function of Boolean(String is name){
				return name != tc:names:selfIdent() && tc:lazyLocalVars:has(key: name);
			},
			Expression:Path: local Function of Boolean([String] is segs){
				if { segs:length() == 0 } then { return false; }
				local String is root: segs:get(index: 0);
				return root != tc:names:selfIdent() && tc:lazyLocalVars:has(key: root);
			},
			Expression:FieldAccess: local Function of Boolean(Expression is target, String is _f){
				return isLazyLocalTarget(expr: target);
			},
			Expression:Index: local Function of Boolean(Expression is target, Expression is _idx){
				return isLazyLocalTarget(expr: target);
			},
			else: { false }
		]);
	}

	## Declared primitive conversion compatibility for `as` casts: the
	## machine conversions (widen, truncate, parse). Transitional until the
	## primitive classes land in Spec and declare their conversions.
	##
	## @param src: Operand type name.
	## @param target: Cast target name.
	## @return: true when the conversion is declared.
	Function of Boolean is isCastable(String is src, String is target){
		if { src == target || src == tc:names:anyName() } then {
			return true;
		}
		if { target == Primitive:RAWPTR:value() } then {
			return tc:isIntLike(t: src);
		}
		if { src == Primitive:RAWPTR:value() } then {
			return tc:isIntLike(t: target) || target == 'String' || target == 'Str';
		}
		if { target == Primitive:BYTE:value() } then {
			return tc:isIntLike(t: src);
		}
		if { tc:isFloatType(t: target) } then {
			return tc:isNumericType(t: src);
		}
		if { tc:isIntLike(t: target) } then {
			return tc:isNumericType(t: src) || src == 'String' || src == 'Str';
		}
		if { target == 'String' || target == 'Str' } then {
			return true;
		}
		return false;
	}

	## Resolves a `castable` declaration: returns the method name declared to
	## produce [target] from [srcType], or '' when none. The mapped function
	## must exist on the class (or an ancestor) and declare the target as its
	## return type; mismatches are compile errors at the cast site.
	##
	## @param srcSem: The source value's [SemType].
	## @param target: The cast target name.
	## @return: The producing method name, or ''.
	Function of String is castableMethod(SemType is srcSem, String is target){
		if { srcSem:isEmpty() || srcSem:isAny() || srcSem:isPrimitive() } then {
			return '';
		}
		local String is srcBase: srcSem:baseName();
		local ClassInfo is startCls: tc:findClass(name: srcBase);
		if { startCls:name == '' } then {
			return '';
		}
		local String is castTargetName: MetadataField:CASTABLE:value();
		local [String] is queue: [startCls:name];
		local Map of Boolean is seen: Map();
		seen:set(key: startCls:name, value: true);
		local Int is qi: 0;
		while { qi < queue:length() } {
			local String is curName: queue:get(index: qi);
			qi++;
			local ClassInfo is cls: tc:findClass(name: curName);
			if { cls:name != '' } then {
				local Int is castIdx: 0;
				while { castIdx < cls:members:length() } {
					local Member is m: cls:members:get(index: castIdx);
					castIdx: castIdx + 1;
					if { m:kind == MemberKind:FIELD && m:name == castTargetName && m:hasInit } then {
						local String is found: '';
						match m:initExpr when [
							Expression:MapLit: local Function([Expression] is keys, [Expression] is vals){
								local Int is ki: 0;
								while { found == '' && ki < keys:length() && ki < vals:length() } {
									local String is entryTarget: '';
									local String is entryFn: '';
									match keys:get(index: ki) when [
										Expression:Ident: local Function(String is s){ entryTarget: s; },
										Expression:StringLit: local Function(String is s){ entryTarget: s; }
									] default {}
									match vals:get(index: ki) when [
										Expression:Ident: local Function(String is s){ entryFn: s; },
										Expression:StringLit: local Function(String is s){ entryFn: s; }
									] default {}
									if { entryTarget == target } then {
										local String is fnRet: tc:lookupMethodReturnSem(recvSem: srcSem, methodName: entryFn):toKey();
										if { fnRet != target } then {
											tc:addError(line: tc:currentLine, msg: "Cast 'as {{target}}' maps to '{{entryFn}}', which returns '{{fnRet}}', not '{{target}}'.");
										}
										found: entryFn;
									}
									ki++;
								}
							}
						] default {}
						if { found != '' } then { return found; }
					}
				}
				each cls:baseClasses { (String is bc)
					if { !seen:has(key: bc) } then {
						seen:set(key: bc, value: true);
						queue:push(item: bc);
					}
				}
			}
		}
		return '';
	}

	local Function is recordAliasFromExpr(String is dstLocal, SemType is dstSem, Expression is rhs){
		if { ThreadingChecker(tc: tc):isThreadSafeCaptureSem(st: dstSem) } then { return; }
		match rhs when [
			Expression:Ident: local Function(String is srcName){
				if { tc:localVars:has(key: srcName) && srcName != dstLocal } then {
					tc:aliasedVars:set(key: srcName, value: true);
					tc:aliasedVars:set(key: dstLocal, value: true);
				} else {
					if { tc:fieldTypes:has(key: srcName) } then {
						tc:aliasedVars:set(key: dstLocal, value: true);
					}
				}
			},
			Expression:Path: local Function([String] is _segs){
				tc:aliasedVars:set(key: dstLocal, value: true);
			},
			Expression:FieldAccess: local Function(Expression is _t, String is _f){
				tc:aliasedVars:set(key: dstLocal, value: true);
			},
			Expression:Index: local Function(Expression is _t, Expression is _i){
				tc:aliasedVars:set(key: dstLocal, value: true);
			},
			Expression:Call: local Function(CallData is c){
				local SemType is recvSem: c:target:getSemType():unwrapReadOnly();
				if { c:name != 'init' && (recvSem:isList() || recvSem:isArray() || recvSem:isMap() || recvSem:isTable()) } then {
					tc:aliasedVars:set(key: dstLocal, value: true);
				}
			},
			else: {}
		]
	}

	local Function is recordAliasIntoNonLocal(Expression is rhs, SemType is rhsSem){
		if { ThreadingChecker(tc: tc):isThreadSafeCaptureSem(st: rhsSem) } then { return; }
		match rhs when [
			Expression:Ident: local Function(String is srcName){
				if { tc:localVars:has(key: srcName) } then {
					tc:aliasedVars:set(key: srcName, value: true);
				}
			},
			else: {}
		]
	}

	## Validates type safety of a statement node.
	##
	## @param stmt: AST statement node.
	## @param isTailValue: True when [stmt] is the trailing implicit-return statement of a value-yielding method or closure.
	Function is checkStatement(Statement is stmt, Boolean is isTailValue: false){
		if { stmt:line > 0 } then {
			tc:currentLine: stmt:line;
			tc:currentCol: stmt:col;
			tc:currentLength: 0;
		}
		match stmt when [
			Statement:VarDecl: local Function([String] is modifiers, Type is varType, String is varName, Expression is initExpr, Boolean is hasInit){
				# the access gate resolves the bare nested
				# reference BEFORE the scope map stamps it — the checker and
				# the gen agree on the qualified identity.
				tc:validateTypeAccess(t: varType, line: stmt:line);
				local SemType is varSem: tc:semTypeFromAst(t: varType);
				local String is fullType: varSem:toKey();

				if { fullType == 'List' } then {
					local String is msg: 'Bare List type requires [T] element syntax.';
					tc:addError(line: stmt:line, msg: msg);
				}
				local Boolean is inThreadPkg: tc:isInThreadPackage();
				if { !inThreadPkg && tc:containsThreadScopeSem(st: varSem) } then {
					tc:addError(line: stmt:line, msg: "Cannot declare local variable '{{varName}}' of type '{{varSem:toDisplayString()}}'; 'ThreadScope' is lexically bound to 'ThreadScope:open(body: { (ThreadScope is scope) ... })' and cannot be stored in local variables.");
				}

				if { hasInit } then {
					# Bidirectional: the declared type flows into the
					# initializer, typing container literals directly.
					local SemType is initSem: tc:inferExpressionType(expr: initExpr, expected: varSem);
					if { !tc:isAssignableSem(targetSem: varSem, sourceSem: initSem) } then {
						tc:setExprSpan(expr: initExpr);
						local String is msg: tc:errText:errTypeMismatchDecl(varName: varName, initType: initSem:toDisplayString(), fullType: varSem:toDisplayString());
						# a void expression consumed as a
						# value explains itself instead of cascading into the
						# generic mismatch.
						if { initSem:isVoid() } then {
							local String is note: voidUseNote(expr: initExpr);
							if { note != '' } then {
								msg: "cannot initialize '{{varSem:toDisplayString()}}': {{note}}";
							}
						}
						tc:addError(line: stmt:line, msg: msg);
					} else if { varSem:isReadOnly() } then {
						tc:hAlias:checkReadOnlyBinding(
							rhs: initExpr,
							rhsSem: initSem,
							targetDesc: "read-only '{{varSem:toDisplayString()}}'"
						);
					}
				} else {
					local Boolean is isValuePrim: tc:isNumericType(t: fullType) || fullType == Primitive:BOOLEAN:value();
					local Boolean is isAutoInitList: varType:isList() || varSem:isList();
					if { !isValuePrim && !isAutoInitList } then {
						tc:addError(line: stmt:line, msg: "Local variable '{{varName}}' of type '{{varSem:toDisplayString()}}' must be initialized (Spec does not have null).");
					}
				}

				tc:localVars:set(key: varName, value: varSem);
				tc:localVarLoopDepth:set(key: varName, value: tc:loopDepth);
				tc:clearMovedVar(name: varName);
				if { tc:aliasedVars:has(key: varName) } then {
					tc:aliasedVars:remove(key: varName);
				}
				if { hasInit } then {
					recordAliasFromExpr(dstLocal: varName, dstSem: varSem, rhs: initExpr);
					if { tc:lockWithDepth > 0 } then {
						local Int is initBorrowDepth: tc:hThread:lockBorrowDepth(expr: initExpr);
						if { initBorrowDepth > 0 } then {
							tc:lockBorrowedVars:set(key: varName, value: initBorrowDepth);
						}
					}
				}
				if { tc:inLazyBlock } then {
					tc:lazyLocalVars:set(key: varName, value: true);
				}
			},
			Statement:Assign: local Function(Expression is assignTarget, Expression is assignValue){
				if { tc:inLazyBlock && !isLazyLocalTarget(expr: assignTarget) } then {
					tc:addError(line: stmt:line, msg: "Cannot modify external state inside a 'lazy' initializer; 'lazy' blocks have read-only access to outer variables and fields.");
				}
				local Boolean is targetWasUnassignedField: false;
				match assignTarget when [
					Expression:Ident: local Function(String is uName){
						targetWasUnassignedField: tc:unassignedFields:has(key: uName);
						if { tc:narrowedVars:has(key: uName) } then {
							tc:narrowedVars:remove(key: uName);
						}
					},
					Expression:FieldAccess: local Function(Expression is uTgt, String is uFld){
						match uTgt when [
							Expression:Ident: local Function(String is uNm){
								if { uNm == tc:names:selfIdent() } then {
									targetWasUnassignedField: tc:unassignedFields:has(key: uFld);
								}
							}
						] default {}
					},
					Expression:Path: local Function([String] is uSegs){
						if { uSegs:length() == 2 && uSegs:get(index: 0) == tc:names:selfIdent() } then {
							targetWasUnassignedField: tc:unassignedFields:has(key: uSegs:get(index: 1));
						}
					}
				] default {}
				# Held members are read-only: a
				# class-name prefix target resolves to the shared held
				# slot, and assignment through it is rejected.
				# a resolution-hook name is a cached single copy too.
				match assignTarget when [
					Expression:Path: local Function([String] is hSegs){
						if { hSegs:length() >= 2 } then {
							local String is hRoot: hSegs:get(index: 0);
							local String is hName: hSegs:get(index: 1);
							local Boolean is hReadOnly: tc:findHeldMember(className: hRoot, memberName: hName):name != '';
							local Boolean is hHooked: false;
							if { !hReadOnly && tc:findHeldMethod(className: hRoot, methodName: ContractMethod:RESOLVE_HELD:value()):name != '' } then {
								hHooked: tc:lookupFieldSemType(recvSem: SemTypes:named(name: hRoot), fieldName: hName):isEmpty()
									&& tc:lookupAnyMember(className: hRoot, methodName: hName):kind != MemberKind:METHOD
									&& tc:findHeldMethod(className: hRoot, methodName: hName):name == '';
							}
							if { hRoot != tc:names:selfIdent() && !tc:localVars:has(key: hRoot) && !tc:fieldTypes:has(key: hRoot) && (hReadOnly || hHooked) } then {
								local String is hMsg: if(
									{ hReadOnly },
									{ "Held member '{{hRoot}}:{{hName}}' is read-only: held members are class-scoped single copies, assigned once by their initializer." },
									{ "Resolved member '{{hRoot}}:{{hName}}' is read-only: resolution-hook values are cached single copies." }
								);
								tc:addError(line: stmt:line, msg: hMsg);
							}
						}
						if { hSegs:length() == 2 && hSegs:get(index: 0) == tc:names:selfIdent() } then {
							tc:unassignedFields:remove(key: hSegs:get(index: 1));
						}
					},
					Expression:FieldAccess: local Function(Expression is faTarget, String is faField){
						match faTarget when [
							Expression:Ident: local Function(String is tName){
								if { tName == tc:names:selfIdent() } then {
									tc:unassignedFields:remove(key: faField);
								}
							}
						] default {}
					},
					Expression:Ident: local Function(String is name){
						local Boolean is removed: tc:unassignedFields:remove(key: name);
					}
				] default {}
				local String is assignLocalName: '';
				match assignTarget when [
					Expression:Ident: local Function(String is aNm){
						if { tc:localVars:has(key: aNm) } then {
							assignLocalName: aNm;
						}
					},
					else: {}
				]
				local Int is savedAssignMoved: 0;
				local Boolean is wasAssignMoved: false;
				if { assignLocalName != '' && tc:movedVars:has(key: assignLocalName) } then {
					wasAssignMoved: true;
					savedAssignMoved: tc:movedVars:get(key: assignLocalName, default: 0);
					tc:movedVars:remove(key: assignLocalName);
				}
				local SemType is targetSem: tc:inferExpressionType(expr: assignTarget);
				if { wasAssignMoved } then {
					tc:movedVars:set(key: assignLocalName, value: savedAssignMoved);
				}
				local SemType is valSem: tc:inferExpressionType(expr: assignValue, expected: targetSem);
				if { assignLocalName != '' } then {
					tc:clearMovedVar(name: assignLocalName);
					if { tc:aliasedVars:has(key: assignLocalName) } then {
						tc:aliasedVars:remove(key: assignLocalName);
					}
					recordAliasFromExpr(dstLocal: assignLocalName, dstSem: targetSem, rhs: assignValue);
				} else {
					recordAliasIntoNonLocal(rhs: assignValue, rhsSem: valSem);
				}
				local String is targetType: targetSem:toDisplayString();
				local String is valType: valSem:toDisplayString();
				if { targetWasUnassignedField && targetSem:isReadOnly() } then {
					tc:hAlias:checkReadOnlyBinding(
						rhs: assignValue,
						rhsSem: valSem,
						targetDesc: "read-only field '{{targetSem:toDisplayString()}}'"
					);
				}
				if { !targetWasUnassignedField } then {
					match assignTarget when [
						Expression:Ident: local Function(String is aName){
							if { tc:currentClassDef:isValueType && tc:currentMethodName != 'init'
								&& tc:fieldTypes:has(key: aName) && !tc:localVars:has(key: aName) } then {
								tc:addError(line: stmt:line, msg: "Cannot mutate field '{{aName}}' inside Form method '{{tc:currentMethodName}}'; Form methods are read-only.");
							} else if { targetSem:isReadOnly() } then {
								tc:addError(line: stmt:line, msg: "Cannot reassign read-only variable '{{aName}}' of type '{{targetSem:toDisplayString()}}'.");
							} else {
								if { targetSem:isAtomic() && !valSem:isAtomic() } then {
									tc:addError(line: stmt:line, msg: "Cannot assign scalar directly to atomic variable '{{aName}}'; use '{{aName}}:set(value: ...)' instead.");
								} else if { targetSem:isLocked() && !valSem:isLocked() } then {
									tc:addError(line: stmt:line, msg: "Cannot assign value directly to locked variable '{{aName}}'; use '{{aName}}:set(value: ...)' instead.");
								}
							}
						},
						Expression:FieldAccess: local Function(Expression is faTgt, String is faFld){
							local SemType is faTgtSem: faTgt:getSemType();
							local ClassInfo is faTgtCls: if({ !faTgtSem:isEmpty() && !faTgtSem:isAny() && !faTgtSem:isPrimitive() }, {
								tc:findClass(name: faTgtSem:baseName())
							}, { ClassInfo(name: '', baseClass: '', members: []) });
							local Boolean is isFormTemp: false;
							if { faTgtCls:name != '' && faTgtCls:isValueType } then {
								local Expression is chainRoot: faTgt;
								local Boolean is walking: true;
								while { walking } {
									walking: false;
									match chainRoot when [
										Expression:FieldAccess: local Function(Expression is innerTgt, String is _f){
											chainRoot: innerTgt;
											walking: true;
										}
									] default {}
								}
								isFormTemp: match(on: chainRoot, when: [
									Expression:Ident: { false },
									Expression:Path: { false },
									Expression:Index: { false },
									else: { true }
								]);
							}
							if { faTgtCls:name != '' && faTgtCls:declKind == 'Interface' } then {
								tc:addError(line: stmt:line, msg: "Cannot assign to read-only interface field '{{faFld}}' on '{{faTgtCls:name}}'.");
							} else if { isFormTemp } then {
								tc:addError(line: stmt:line, msg: "Cannot mutate field '{{faFld}}' on temporary Form value '{{faTgtCls:name}}'; assign to a local variable first.");
							} else if { faTgtSem:isReadOnly() } then {
								tc:addError(line: stmt:line, msg: "Cannot mutate field '{{faFld}}' on read-only type '{{faTgtSem:toDisplayString()}}'.");
							} else {
								if { targetSem:isReadOnly() } then {
									tc:addError(line: stmt:line, msg: "Cannot reassign read-only field '{{faFld}}' of type '{{targetSem:toDisplayString()}}'.");
								} else if { targetSem:isLocked() && !valSem:isLocked() } then {
									tc:addError(line: stmt:line, msg: "Cannot assign value directly to locked field '{{faFld}}'; use ':set(value: ...)' instead.");
								}
							}
						},
						Expression:Path: local Function([String] is pSegs){
							if { pSegs:length() >= 2 } then {
								local String is pRoot: pSegs:get(index: 0);
								if { pRoot == tc:names:selfIdent() && tc:currentClassDef:isValueType && tc:currentMethodName != 'init' } then {
									tc:addError(line: stmt:line, msg: "Cannot mutate field '{{pSegs:get(index: 1)}}' inside Form method '{{tc:currentMethodName}}'; Form methods are read-only.");
								}
								local SemType is pRootSem: if({ tc:localVars:has(key: pRoot) }, {
									tc:localVars:get(key: pRoot, default: SemTypes:EMPTY)
								}, {
									tc:fieldTypes:get(key: pRoot, default: SemTypes:EMPTY)
								});
								local ClassInfo is pRecvCls: if({ pSegs:length() == 2 && !pRootSem:isEmpty() && !pRootSem:isAny() && !pRootSem:isPrimitive() }, {
									tc:findClass(name: pRootSem:baseName())
								}, { ClassInfo(name: '', baseClass: '', members: []) });
								if { pRecvCls:name != '' && pRecvCls:declKind == 'Interface' } then {
									tc:addError(line: stmt:line, msg: "Cannot assign to read-only interface field '{{pSegs:get(index: 1)}}' on '{{pRecvCls:name}}'.");
								} else if { pRootSem:isReadOnly() } then {
									tc:addError(line: stmt:line, msg: "Cannot mutate field '{{pSegs:get(index: 1)}}' on read-only type '{{pRootSem:toDisplayString()}}'.");
								} else {
									if { targetSem:isReadOnly() } then {
										tc:addError(line: stmt:line, msg: "Cannot reassign read-only field '{{pSegs:get(index: pSegs:length() - 1)}}'.");
									} else if { targetSem:isLocked() && !valSem:isLocked() } then {
										tc:addError(line: stmt:line, msg: "Cannot assign value directly to locked field '{{pSegs:get(index: pSegs:length() - 1)}}'; use ':set(value: ...)' instead.");
									}
								}
							}
						},
						Expression:Index: local Function(Expression is idxTgt, Expression is _idx){
							if { idxTgt:getSemType():isReadOnly() } then {
								tc:addError(line: stmt:line, msg: "Cannot mutate element of read-only type '{{idxTgt:getSemType():toDisplayString()}}'.");
							}
						}
					] default {}
				}
				if { tc:lockWithDepth > 0 } then {
					local Int is valDepth: tc:hThread:lockBorrowDepth(expr: assignValue);
					if { valDepth > 0 } then {
						match assignTarget when [
							Expression:Ident: local Function(String is lName){
								if { tc:lockOuterVars:has(key: lName) || tc:fieldTypes:has(key: lName) } then {
									tc:addError(line: stmt:line, msg: "Cannot escape lock-borrowed value into outer variable or field '{{lName}}'.");
								} else {
									tc:lockBorrowedVars:set(key: lName, value: valDepth);
								}
							},
							Expression:FieldAccess: local Function(Expression is faT, String is _faF){
								if { tc:hThread:lockBorrowDepth(expr: faT) != valDepth } then {
									tc:addError(line: stmt:line, msg: "Cannot escape lock-borrowed value into field outside '||...||:with'.");
								}
							},
							Expression:Index: local Function(Expression is idxT, Expression is _idxE){
								if { tc:hThread:lockBorrowDepth(expr: idxT) != valDepth } then {
									tc:addError(line: stmt:line, msg: "Cannot escape lock-borrowed value into element outside '||...||:with'.");
								}
							},
							Expression:Path: local Function([String] is pS){
								if { pS:length() == 0 || tc:lockBorrowedVars:get(key: pS:get(index: 0), default: 0) != valDepth } then {
									tc:addError(line: stmt:line, msg: "Cannot escape lock-borrowed value into field outside '||...||:with'.");
								}
							},
							else: {
								tc:addError(line: stmt:line, msg: "Cannot escape lock-borrowed value outside '||...||:with'.");
							}
						]
					}
				}
				local Boolean is inThreadPkgAssign: tc:isInThreadPackage();
				if { !inThreadPkgAssign && (tc:containsThreadScopeSem(st: targetSem) || tc:containsThreadScopeSem(st: valSem)) } then {
					tc:addError(line: stmt:line, msg: "Cannot assign 'ThreadScope'; 'ThreadScope' is lexically scoped to 'ThreadScope:open' and cannot be reassigned or stored.");
				}
				if { !tc:isAssignableSem(targetSem: targetSem, sourceSem: valSem) } then {
						local String is msg: tc:errText:errTypeMismatchAssign(valType: valType, targetType: targetType);
						# the same for assignments.
						if { valSem:isVoid() } then {
							local String is note: voidUseNote(expr: assignValue);
							if { note != '' } then {
								msg: "cannot assign a void expression to '{{targetType}}': {{note}}";
							}
						}
						tc:addError(line: stmt:line, msg: msg);
				}
			},
			Statement:Forward: local Function([NamedArg] is forwardArgs){
				checkForward(args: forwardArgs, line: stmt:line);
			},
			Statement:Return: local Function(Expression is returnExpr, Boolean is hasReturnExpr){
				if { hasReturnExpr } then {
					# Bidirectional: the declared return type flows in — and a
					# value-yielding branch's yield takes the branch's own
					# expected type (nested branch calls type in context).
					local SemType is yieldExpectedSem: tc:currentMethodReturnSem;
					if { tc:checkingValueYield && !tc:currentYieldExpectedSem:isEmpty() } then {
						yieldExpectedSem: tc:currentYieldExpectedSem;
					}
					local SemType is retSem: tc:inferExpressionType(expr: returnExpr, expected: yieldExpectedSem);
					if { tc:lockWithDepth > 0 && !tc:checkingValueYield && tc:hThread:isLockBorrowedExpr(expr: returnExpr) } then {
						tc:addError(line: stmt:line, msg: "Cannot return lock-borrowed value from '||...||:with'; return a scalar, String, Form, or copy instead.");
					}
					local String is retDisp: retSem:toDisplayString();
					# the last statement of a
					# value-yielding branch closure establishes the branch's
					# yield type (the inBranchClosure method-routing does not
					# apply to it).
					if { tc:checkingValueYield } then {
						match tc:currentAnonNode when [
							Expression:AnonFn: local Function(Type is returnType, [Parameter] is ps, [Statement] is bd){
								local SemType is curRetSem: tc:semReturnTypeFromAst(t: returnType);
								if { curRetSem:isEmpty() || curRetSem:isVoid() } then {
									tc:writeBackAstType(dst: returnType, src: retSem);
									tc:currentMethodReturnSem: retSem;
								} else {
									if { !tc:isAssignableSem(targetSem: curRetSem, sourceSem: retSem) } then {
										local String is msg: "Branch yields mismatched types: expected '{{curRetSem:toDisplayString()}}', found '{{retDisp}}'.";
										tc:addError(line: stmt:line, msg: msg);
									}
								}
							}
						] default {}
					} else {
						# A return inside an untyped closure infers the closure's
						# return type — including returns nested in statement-form
						# branches: the inline machinery routes them out of the
						# CLOSURE, so they type against it, not against the
						# enclosing method. Only a value-branch's yield (which
						# types against the branch's expected type above) keeps
						# the method-level routing.
						local Boolean is inferredClosureRet: false;
						if { tc:anonDepth > 0 && !tc:checkingValueYield && (tc:currentMethodReturnSem:isEmpty() || tc:currentMethodReturnSem:isVoid()) } then {
							match tc:currentAnonNode when [
								Expression:AnonFn: local Function(Type is returnType, [Parameter] is ps, [Statement] is bd){
									local SemType is anonCurRet: tc:semReturnTypeFromAst(t: returnType);
									if { anonCurRet:isEmpty() || anonCurRet:isVoid() } then {
										tc:writeBackAstType(dst: returnType, src: retSem);
										tc:currentMethodReturnSem: retSem;
										inferredClosureRet: true;
									}
								}
							] default {}
						}
						if { !inferredClosureRet } then {
							if { !tc:isAssignableSem(targetSem: tc:currentMethodReturnSem, sourceSem: retSem) } then {
								local String is msg: "Method declared return type '{{tc:currentMethodReturnSem:toDisplayString()}}', but returned '{{retDisp}}' (method {{tc:currentMethodName}} of {{tc:currentClassName}}, stmt line {{stmt:line}}, depth {{tc:anonDepth}}, inBranch {{tc:inBranchClosure}}, expr line {{returnExpr:line}}).";
								tc:addError(line: stmt:line, msg: msg);
							}
						}
					}
				} else {
					local Boolean is nonVoidRet: !tc:currentMethodReturnSem:isEmpty()
						&& !tc:currentMethodReturnSem:isVoid()
						&& !tc:currentMethodReturnSem:isAny();
					if { nonVoidRet } then {
						local String is msg: tc:errText:errMethodEmptyReturn(expected: tc:currentMethodReturnSem:toDisplayString());
						tc:addError(line: stmt:line, msg: msg);
					}
				}
			},
			Statement:Expr: local Function(Expression is exprStmt){
				# Bound so the arm stays void: a trailing value-yielding
				# expression statement IS the arm's yield (the Kotlin
				# last-expression rule), and this arm is statement-form.
				local SemType is tailExp: if({ isTailValue }, {
					if({ tc:checkingValueYield }, { tc:currentYieldExpectedSem }, { tc:currentMethodReturnSem })
				}, { SemTypes:EMPTY });
				local SemType is exprSem: tc:inferExpressionType(expr: exprStmt, expected: tailExp);
				if { !isTailValue && exprSem:baseName() == 'Result' } then {
					tc:addError(
						line: stmt:line,
						msg: "Unused '{{exprSem:toDisplayString()}}' value must be handled (match, try/guard, unwrap, or 'as Void')."
					);
				}
			},
			Statement:ClassDecl: local Function(ClassInfo is nestedClass){
				local CheckerScopeState is savedCls: tc:saveScopeState(cloneLocals: true, saveClassContext: true);
				tc:checkClass(classDef: nestedClass);
				tc:restoreScopeState(state: savedCls);
			}
		]
	}

	## the void-in-value-context hint. Describes
	## WHY an expression computes no value, derived from the CALLEE'S
	## DECLARATION — the function's name, its void return, and how many of
	## its declared parameters the call binds. No per-class special cases:
	## the same note serves every callable in the language. Reads the AST
	## and already-resolved types only — never re-infers.
	##
	## @param expr: The void expression being consumed.
	## @return: The hint text, or ''.
	Function of String is voidUseNote(Expression is expr){
		local String is note: '';
		match expr when [
			Expression:Call: local Function(CallData is call){
				local SemType is targetSem: call:target:getSemType();
				local String is targetBase: targetSem:baseName();
				if { targetBase == tc:names:selfIdent() || targetBase == '' } then {
					targetBase: tc:currentClassName;
				}
				local ClassInfo is targetCls: tc:findClass(name: targetBase);
				if { targetCls:name != '' } then {
					local Member is m: tc:lookupOverloadedMember(className: targetBase, methodName: call:name, idx: call:overloadIndex);
					if { m:name != '' } then {
						local SemType is mRetSem: tc:semReturnTypeFromAst(t: m:memberType);
						if { mRetSem:isVoid() } then {
							note: "'{{targetBase}}.{{call:name}}' declares no return value";
							if { call:args:length() < m:params:length() } then {
								note: "{{note}} ({{call:args:length()}} of {{m:params:length()}} declared parameters bound)";
							}
							local [Member] is group: [];
							local Array of String is groupOwners: Array();
							tc:collectOverloadGroup(className: targetBase, methodName: call:name, acc: group, ownerAcc: groupOwners);
							local Int is maxParams: m:params:length();
							times group:length() { (Int is gi)
								local Member is g: group:get(index: gi);
								if { g:params:length() > maxParams } then {
									maxParams: g:params:length();
								}
							}
							if { maxParams > m:params:length() } then {
								local Array of String is paramNames: Array();
								local Map of Boolean is seenParamNames: Map();
								times group:length() { (Int is gi)
									local Member is g: group:get(index: gi);
									if { g:params:length() == maxParams } then {
										times g:params:length() { (Int is gpi)
											local Parameter is p: g:params:get(index: gpi);
											if { !seenParamNames:has(key: p:name) } then {
												seenParamNames:set(key: p:name, value: true);
												paramNames:add(item: p:name);
											}
										}
									}
								}
								local String is names: paramNames:join(separator: ', ');
								note: "{{note}} ({{maxParams}} parameters are available: {{names}})";
							}
						}
					}
				}
			}
		] default {}
		return note;
	}

	## Validates a merge-forward statement against its parent method:
	## merge context, single-use, arity, naming, and argument types.
	##
	## @param args: The FORWARD arguments.
	## @param line: Source line number.
	Function is checkForward([NamedArg] is args, Int is line){
		if { !tc:currentMethodIsMerge } then {
			tc:addError(line: line, msg: tc:errText:errForwardRequiresMerge());
			return;
		}
		if { tc:anonDepth > 0 } then {
			tc:addError(line: line, msg: tc:errText:errForwardNestedNotAllowed());
			return;
		}
		if { tc:forwardSeen } then {
			tc:addError(line: line, msg: tc:errText:errForwardMultipleNotAllowed(method: tc:currentMethodName));
			return;
		}
		tc:forwardSeen: true;

		local Member is superM: tc:findFirstSuperMethod(className: tc:currentClassName, methodName: tc:currentMethodName);
		if { superM:name == '' } then {
			tc:addError(line: line, msg: tc:errText:errForwardNoParentMethod(method: tc:currentMethodName));
			return;
		}
		local [Parameter] is params: superM:params;
		local Boolean is isVarMapInit: tc:currentMethodName == ContractMethod:INIT:value()
			&& params:length() == 1 && params:get(index: 0):isVariadic
			&& params:get(index: 0):paramType:name == 'Map';
		if { isVarMapInit } then {
			tc:unassignedFields: Map();
		}

		if { args:length() > params:length() } then {
			tc:addError(
				line: line,
				msg: tc:errText:errForwardArgCountMismatch(method: tc:currentMethodName, parentMethod: superM:name, passed: args:length(), accepted: params:length())
			);
			return;
		}
		if { args:length() < params:length() } then {
			times args:length() { (Int is nIdx)
				if { args:get(index: nIdx):name == '' } then {
					tc:addError(line: line, msg: tc:errText:errForwardNamedRequired(argNum: nIdx + 1, method: tc:currentMethodName));
				}
			}
		}

		times params:length() { (Int is pIdx)
			local Parameter is p: params:get(index: pIdx);
			local Expression is matchedValue: Expression:Unknown;
			local Boolean is found: false;
			local Int is ai: 0;
			while { !found && ai < args:length() } {
				local NamedArg is a: args:get(index: ai);
				if { a:name != '' && a:name == p:name } then {
					matchedValue: a:value;
					found: true;
				}
				ai++;
			}
			if { !found && pIdx < args:length() } then {
				local NamedArg is posArg: args:get(index: pIdx);
				if { posArg:name == '' } then {
					matchedValue: posArg:value;
					found: true;
				}
			}
			if { found } then {
				local SemType is argSem: tc:inferExpressionType(expr: matchedValue);
				local SemType is pSem: tc:semTypeFromAst(t: p:paramType);
				if { !pSem:isAny() && !pSem:isEmpty() && !argSem:isEmpty() && !argSem:isAny() && !tc:isAssignableSem(targetSem: pSem, sourceSem: argSem) } then {
					local String is label: if({ p:name != '' }, { p:name }, { 'position ' . (pIdx + 1) });
					local String is msg: "Forward argument '{{label}}' of '{{tc:currentMethodName}}': cannot assign '{{argSem:toDisplayString()}}' to '{{pSem:toDisplayString()}}'.";
					tc:addError(line: line, msg: msg);
				}
			} else {
				if { !p:hasDefault } then {
					local String is msg: "Forward statement omits '{{p:name}}' of '{{tc:currentMethodName}}' which has no default value.";
					tc:addError(line: line, msg: msg);
				}
			}
		}
	}

	## Validates a method member definition.
	##
	## @param method: Method member descriptor.
	local Function is checkMethodParamDefaults(Member is method){
		local Int is mpi: 0;
		while { mpi < method:params:length() } {
			local Parameter is p: method:params:get(index: mpi);
			if { p:hasDefault } then {
				local SemType is pSem: tc:semTypeFromAst(t: p:paramType);
				local SemType is defSem: p:defaultExpr:getSemType();
				if { defSem:isEmpty() } then {
					defSem: tc:inferExpressionType(expr: p:defaultExpr, expected: pSem);
				}
				if { !pSem:isEmpty() && !defSem:isEmpty() && !tc:isAssignableSem(targetSem: pSem, sourceSem: defSem) } then {
					local String is defDisp: defSem:toDisplayString();
					local String is expDisp: pSem:toDisplayString();
					tc:addError(
						line: method:line,
						msg: "Default value for parameter '{{p:name}}' in '{{tc:currentClassName}}:{{method:name}}' has type '{{defDisp}}', expected '{{expDisp}}'."
					);
				}
			}
			mpi++;
		}
	}

	local Function is checkMethodParamDecls(Member is method){
		times method:params:length() { (Int is declPIdx)
			local Parameter is p: method:params:get(index: declPIdx);
			if { p:isVariadic } then {
				if { declPIdx != method:params:length() - 1 } then {
					tc:addError(line: method:line, msg: "Variadic parameter '*{{p:name}}' in '{{tc:currentClassName}}:{{method:name}}' must be the last parameter.");
				}
				local String is vtn: p:paramType:name;
				if { vtn != 'Array' && vtn != 'Map' } then {
					tc:addError(line: method:line, msg: "Variadic parameter '*{{p:name}}' must have type 'Array' or 'Map', got '{{vtn}}'.");
				}
			}
			tc:validateTypeAccess(t: p:paramType, line: method:line);
			# IV.6 strictness: the declaration-side default is construction
			# the declaring class bakes in — it gates against the declaring
			# class's imports exactly like a body expression.
			if { p:hasDefault } then {
				local SemType is pExpSem: tc:semTypeFromAst(t: p:paramType);
				tc:inferExpressionType(expr: p:defaultExpr, expected: pExpSem);
			}
		}
	}

	Function is checkMethod(Member is method){
		if { method:line > 0 } then {
			tc:currentLine: method:line;
		}
		if { method:sourceFile != '' } then {
			tc:currentSourceFile: method:sourceFile;
		}
		tc:currentMethodName: method:name;
		tc:forwardSeen: false;
		tc:anonDepth: 0;
		tc:currentMethodIsMerge: method:hasModifier(kw: Keyword:MERGE);
		tc:currentMethodTypeParams: Map();
		local [String] is mTps: tc:detectMethodTypeParamsForMember(m: method, cls: tc:currentClassDef);
		if { mTps:length() > 0 } then {
			times mTps:length() { (Int is tpi)
				tc:currentMethodTypeParams:set(key: mTps:get(index: tpi), value: true);
			}
			local String is gmOwnerKey: if({ tc:currentClassDef:name != '' }, { tc:classLookupKey(cls: tc:currentClassDef) }, { tc:currentClassName });
			local String is gmKey: "{{gmOwnerKey}}:{{method:name}}";
			tc:genericMethodTemplates:set(key: gmKey, value: mTps:get(index: 0));
			tc:genericMethodLines:set(key: gmKey, value: method:line);
			tc:genericMethodFiles:set(key: gmKey, value: tc:currentSourceFile);
		}
		checkMethodParamDecls(method: method);
		tc:validateTypeAccess(t: method:memberType, line: method:line);
		local Member is mergeTarget: tc:findFirstSuperMethod(className: tc:currentClassName, methodName: method:name);
		if { mergeTarget:name != '' && tc:ancestorOverloaded(className: tc:currentClassName, methodName: method:name) } then {
			tc:addError(line: method:line, msg: tc:errText:errCannotOverrideOverload(method: method:name));
		}
		if { tc:currentMethodIsMerge && mergeTarget:name == '' } then {
			tc:addError(line: method:line, msg: tc:errText:errMergeNoParent(method: method:name, className: tc:currentClassName));
		}
		checkMethodParamDefaults(method: method);
		tc:currentMethodReturnSem: tc:semReturnTypeFromAst(t: method:memberType);
		local Boolean is inThreadPkgRet: tc:isInThreadPackage();
		if { !inThreadPkgRet && tc:containsThreadScopeSem(st: tc:currentMethodReturnSem) } then {
			tc:addError(line: method:line, msg: "Method '{{tc:currentClassName}}:{{method:name}}' cannot return 'ThreadScope'; 'ThreadScope' is lexically scoped to 'ThreadScope:open' and cannot escape.");
		}
		if { tc:currentMethodReturnSem:isEmpty() || tc:currentMethodReturnSem:isVoid() } then {
			if { method:name == ContractMethod:EVALUATE:value() || method:name == ContractMethod:ITERATION:value() } then {
				tc:currentMethodReturnSem: SemTypes:BOOLEAN;
				method:memberType: Type(name: 'Boolean');
			}
		}
		tc:localVars: Map();
		tc:narrowedVars: Map();
		tc:resetMovedVars();
		tc:aliasedVars: Map();
		tc:closureMutatedLocals: Map();
		tc:localVarLoopDepth: Map();

		local Boolean is hasScopeParam: false;
		times method:params:length() { (Int is spi)
			if { tc:containsThreadScopeSem(st: tc:semTypeFromAst(t: method:params:get(index: spi):paramType)) } then {
				hasScopeParam: true;
			}
		}

		local Int is mpi: 0;
		while { mpi < method:params:length() } {
			local Parameter is p: method:params:get(index: mpi);
			local SemType is pSem: tc:semTypeFromAst(t: p:paramType);
			tc:localVars:set(key: p:name, value: pSem);
			tc:localVarLoopDepth:set(key: p:name, value: 0);
			if { hasScopeParam && !ThreadingChecker(tc: tc):isThreadSafeCaptureSem(st: pSem) } then {
				tc:aliasedVars:set(key: p:name, value: true);
			}
			mpi++;
		}

		local Boolean is methodYieldsValue: !tc:currentMethodReturnSem:isEmpty() && !tc:currentMethodReturnSem:isVoid();
		local Int is bodyLen: method:body:length();
		times bodyLen { (Int is sbi)
			checkStatement(stmt: method:body:get(index: sbi), isTailValue: methodYieldsValue && sbi == bodyLen - 1);
		}

		if { !tc:currentMethodReturnSem:isEmpty() && !tc:currentMethodReturnSem:isVoid() && method:body:length() > 0 } then {
			local Statement is lastStmt: method:body:get(index: method:body:length() - 1);
			match lastStmt when [
				Statement:Expr: local Function(Expression is exprStmt){
					local SemType is lastSem: exprStmt:getSemType();
					if { !lastSem:isEmpty() && !lastSem:isVoid() && !tc:isAssignableSem(targetSem: tc:currentMethodReturnSem, sourceSem: lastSem) } then {
						local String is lastDisp: lastSem:toDisplayString();
						local String is expRetDisp: tc:currentMethodReturnSem:toDisplayString();
						tc:addError(
							line: lastStmt:line,
							msg: "Implicit return value in '{{tc:currentClassName}}:{{method:name}}' has type '{{lastDisp}}', expected '{{expRetDisp}}'."
						);
					}
				},
				else: {}
			]
			if { !tc:currentMethodReturnSem:isEmpty() && !tc:bindings:isSysinternal(cls: tc:currentClassDef) && !stmtsAlwaysReturn(stmts: method:body) } then {
				tc:addError(line: method:line, msg: "Method '{{tc:currentClassName}}:{{method:name}}' declares return type '{{tc:currentMethodReturnSem:toDisplayString()}}' but not all control-flow paths return a value.");
			}
		}

		if { tc:currentMethodIsMerge && !tc:forwardSeen && method:body:length() > 0 } then {
			tc:addError(line: method:line, msg: tc:errText:errMergeMustForward(method: method:name, className: tc:currentClassName));
		}
		tc:currentMethodTypeParams: Map();
		tc:currentMethodIsMerge: false;
		tc:currentMethodName: '';
	}

	Function of Boolean is stmtsAlwaysReturn([Statement] is stmts){
		local Int is n: stmts:length();
		local Int is i: 0;
		while { i < n } {
			local Statement is s: stmts:get(index: i);
			local Boolean is terminates: false;
			match s when [
				Statement:Return: local Function(Expression is _re, Boolean is _hr){
					terminates: true;
				},
				Statement:Forward: local Function([NamedArg] is _fa){
					terminates: true;
				},
				Statement:Expr: local Function(Expression is exprStmt){
					if { exprAlwaysTerminates(expr: exprStmt) } then {
						terminates: true;
					} else {
						if { i == n - 1 } then {
							local SemType is rSem: exprStmt:getSemType();
							if { !rSem:isEmpty() && !rSem:isVoid() } then {
								terminates: true;
							}
						}
					}
				},
				else: {}
			]
			if { terminates } then { return true; }
			i: i + 1;
		}
		return false;
	}

	Function of Boolean is anonAlwaysTerminates(Expression is expr){
		local Boolean is res: false;
		match expr when [
			Expression:AnonFn: local Function(Type is _rt, [Parameter] is _ps, [Statement] is bd){
				res: stmtsAlwaysReturn(stmts: bd);
			},
			else: {}
		]
		return res;
	}

	## True when [call] is one of the never-returning intrinsic calls. These
	## two names are the only remaining control-flow literals in the checker,
	## kept here until a declared noreturn attribute exists (see
	## [ControlKind:NORETURN]).
	Function of Boolean is isNoreturnCall(CallData is call){
		return call:name == 'raiseError' || call:name == 'exit';
	}

	## True when a [ControlKind:BRANCH_IF] call's `then` and `else` branch
	## closures all terminate. Positional args: `[check, then, else]`; the
	## 4-arg `finally` overload is intentionally not consulted (conservative,
	## unchanged from the pre-stamp name-based behavior).
	Function of Boolean is ifBranchAlwaysTerminates(CallData is cd){
		if { cd:args:length() < 3 } then { return false; }
		local Expression is thenArg: cd:args:get(index: 1):value;
		local Expression is elseArg: cd:args:get(index: 2):value;
		return anonAlwaysTerminates(expr: thenArg) && anonAlwaysTerminates(expr: elseArg);
	}

	## True when a [ControlKind:BRANCH_TRY] call's body and guard closures
	## both terminate. Mirrors [CallTypeInferrer:inferTryCall]: positional
	## args `[body, guard]`, overridden by named `body`/`guard` arguments.
	Function of Boolean is tryBranchAlwaysTerminates(CallData is cd){
		if { cd:args:length() < 2 } then { return false; }
		local Expression is bodyArg: cd:args:get(index: 0):value;
		local Expression is guardArg: cd:args:get(index: 1):value;
		times cd:args:length() { (Int is tai)
			local NamedArg is a: cd:args:get(index: tai);
			if { a:name == 'body' } then {
				bodyArg: a:value;
			} else {
				if { a:name == 'guard' } then {
					guardArg: a:value;
				}
			}
		}
		return anonAlwaysTerminates(expr: bodyArg) && anonAlwaysTerminates(expr: guardArg);
	}

	## True when a [ControlKind:BRANCH_MATCH] call's arms all terminate and the
	## branch is total: a default arm is present, or the arms provably cover
	## every variant (`isTotalBranch`, stamped by the exhaustiveness check).
	## Mirrors [CallTypeInferrer:inferMatchCall]: named `on`/`when`/`default`
	## arguments when present, otherwise the infix spelling
	## `match subj when [...]` — unnamed positional args
	## `[subject, arms, optional default]`.
	Function of Boolean is matchBranchAlwaysTerminates(CallData is cd){
		local Boolean is hasDefault: false;
		local Boolean is allArmsTerm: true;
		local Int is armCount: 0;
		local Expression is armsVal: Expression:Unknown;
		local Boolean is hasArms: false;
		local Boolean is hasOnArg: false;
		times cd:args:length() { (Int is mai)
			local NamedArg is a: cd:args:get(index: mai);
			if { a:name == 'default' || a:name == 'else' } then {
				hasDefault: true;
				if { !anonAlwaysTerminates(expr: a:value) } then {
					allArmsTerm: false;
				}
			}
			if { a:name == 'when' } then {
				armsVal: a:value;
				hasArms: true;
			}
			if { a:name == 'on' } then {
				hasOnArg: true;
			}
		}
		if { !hasArms && !hasOnArg && cd:args:length() >= 1 } then {
			if { cd:args:length() == 1 } then {
				armsVal: cd:args:get(index: 0):value;
				hasArms: true;
			} else {
				armsVal: cd:args:get(index: 1):value;
				hasArms: true;
				if { cd:args:length() >= 3 } then {
					hasDefault: true;
					if { !anonAlwaysTerminates(expr: cd:args:get(index: 2):value) } then {
						allArmsTerm: false;
					}
				}
			}
		}
		if { hasArms } then {
			match armsVal when [
				Expression:MapLit: local Function([Expression] is keys, [Expression] is values){
					local Int is ki: 0;
					while { ki < keys:length() && ki < values:length() } {
						armCount: armCount + 1;
						match keys:get(index: ki) when [
							Expression:Ident: local Function(String is kn){
								if { kn == 'else' || kn == 'default' } then {
									hasDefault: true;
								}
							},
							else: {}
						]
						if { !anonAlwaysTerminates(expr: values:get(index: ki)) } then {
							allArmsTerm: false;
						}
						ki: ki + 1;
					}
				},
				Expression:ArrayLit: local Function([Expression] is items){
					times items:length() { (Int is ii)
						match items:get(index: ii) when [
							Expression:MapLit: local Function([Expression] is mKeys, [Expression] is mVals){
								local Int is mki: 0;
								while { mki < mKeys:length() && mki < mVals:length() } {
									armCount: armCount + 1;
									match mKeys:get(index: mki) when [
										Expression:Ident: local Function(String is kn){
											if { kn == 'else' || kn == 'default' } then {
												hasDefault: true;
											}
										},
										else: {}
									]
									if { !anonAlwaysTerminates(expr: mVals:get(index: mki)) } then {
										allArmsTerm: false;
									}
									mki: mki + 1;
								}
							},
							else: {
								allArmsTerm: false;
							}
						]
					}
				},
				else: {
					allArmsTerm: false;
				}
			]
		}
		return (hasDefault || cd:isTotalBranch) && armCount > 0 && allArmsTerm;
	}

	Function of Boolean is exprAlwaysTerminates(Expression is expr){
		local Boolean is res: false;
		match expr when [
			Expression:Call: local Function(CallData is cd){
				if { isNoreturnCall(call: cd) } then {
					res: true;
				} else {
					# Dispatch on the inference-stamped control-flow form, exhaustive
					# by design: a new [ControlKind] must be handled here, and
					# MatchChecker makes the missing arm a compile error.
					match cd:controlKind when [
						ControlKind:NONE: {},
						ControlKind:BRANCH_IF: {
							res: ifBranchAlwaysTerminates(cd: cd);
						},
						ControlKind:BRANCH_TRY: {
							res: tryBranchAlwaysTerminates(cd: cd);
						},
						ControlKind:BRANCH_MATCH: {
							res: matchBranchAlwaysTerminates(cd: cd);
						},
						ControlKind:NORETURN: {
							res: true;
						}
					]
				}
			},
			else: {}
		]
		return res;
	}
}
