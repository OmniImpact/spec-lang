#! Package base:compiler:checker
#! Extracted TypeChecker subsystem: ExprTypeInferrer.

Class is ExprTypeInferrer{
	replace [String] is namespace: ['base', 'compiler', 'checker'];

	merge [[String]] is using: [
		['base', 'compiler', 'ast', [Type, SemType, Expression, CallData, Statement, Parameter, Member, MemberKind, ClassInfo, ClassBindings, NamedArg, ContractMethod, Primitive]],
		['base', 'compiler', 'checker', [TypeChecker, CheckerScopeState, OverloadResolver, ThreadingChecker]],
		['base', 'compiler', 'checker', as SemTypes()],
		['base', 'compiler', 'plugin', PluginRegistry],
		['base', 'struct', [Array, Map]],
		['base', 'iterator'],
		['base', 'sys', as Output()]
	];

	TypeChecker is tc;

	replace Function is init(TypeChecker is tc){
		:tc: tc;
	}

	## Types anonymous-function callback parameters for the container
	## higher-order methods whose signatures the string type format cannot
	## express (fold's accumulator+element, Map each's key+value). One table
	## replacing the per-method special cases of the previous compiler.
	##
	## @param targetType: The container's type name.
	## @param method: The container method name.
	## @param expr: The CALL expression.
	Function is bindContainerCallbackParams(SemType is targetSem, String is method, Expression is expr){
		local SemType is cbElemSem: SemTypes:ANY;
		if { targetSem:isArray() || targetSem:isList() } then {
			local SemType is eSem: targetSem:elemType();
			if { !eSem:isEmpty() } then {
				cbElemSem: eSem;
			}
		}
		local [NamedArg] is emptyArgs: [];
		local CallData is cd: match(on: expr, when: [
			Expression:Call: local Function of CallData(CallData is call){ return call; },
			else: { CallData(target: Expression:Unknown, name: '', args: emptyArgs) }
		]);
		if { !cbElemSem:isAny() && !cbElemSem:isEmpty() } then {
			local Boolean is isSeededAccum: false;
			if { cd:args:length() >= 2 } then {
				local Boolean is arg0IsFn: match(on: cd:args:get(index: 0):value, when: [
					Expression:AnonFn: local Function of Boolean(Type is _rt, [Parameter] is _ps, [Statement] is _bd){ return true; },
					else: { false }
				]);
				local Boolean is arg1IsTwoParamFn: match(on: cd:args:get(index: 1):value, when: [
					Expression:AnonFn: local Function of Boolean(Type is _rt, [Parameter] is ps, [Statement] is _bd){ return ps:length() >= 2; },
					else: { false }
				]);
				isSeededAccum: !arg0IsFn && arg1IsTwoParamFn;
			}
			if { isSeededAccum } then {
				local NamedArg is a0: cd:args:get(index: 0);
				local SemType is initSem: inferExpressionType(expr: a0:value);
				local NamedArg is a1: cd:args:get(index: 1);
				local Expression is av: a1:value;
				match av when [
					Expression:AnonFn: local Function(Type is returnType, [Parameter] is params, [Statement] is body){
						if { params:length() >= 1 } then {
							local Parameter is p0: params:get(index: 0);
							if { p0:paramType:name == tc:names:anyName() || p0:paramType:name == '' } then {
								p0:paramType: initSem:toAstType();
							}
						}
						if { params:length() >= 2 } then {
							local Parameter is p1: params:get(index: 1);
							if { p1:paramType:name == tc:names:anyName() || p1:paramType:name == '' } then {
								p1:paramType: cbElemSem:toAstType();
							}
						}
					},
					else: {}
				]
			} else {
				times cd:args:length() { (Int is ai)
					local Expression is av: cd:args:get(index: ai):value;
					match av when [
						Expression:AnonFn: local Function(Type is returnType, [Parameter] is params, [Statement] is body){
							times params:length() { (Int is pi)
								local Parameter is p: params:get(index: pi);
								if { p:paramType:name == tc:names:anyName() || p:paramType:name == '' } then {
									p:paramType: cbElemSem:toAstType();
								}
							}
						},
						else: {}
					]
				}
			}
		} else {
			if { targetSem:isMap() || targetSem:isTable() } then {
				local SemType is keySem: if({ targetSem:isMap() }, { targetSem:mapKeyType() }, { targetSem:tableKeyType() });
				local SemType is valSem: if({ targetSem:isMap() }, { targetSem:mapValType() }, { targetSem:tableValType() });
				local Type is keyNode: if({ !keySem:isEmpty() }, { keySem:toAstType() }, { Type(name: 'String') });
				local Type is valNode: if({ !valSem:isEmpty() }, { valSem:toAstType() }, { Type(name: tc:names:stringName()) });
				times cd:args:length() { (Int is ai)
					local Expression is av: cd:args:get(index: ai):value;
					match av when [
						Expression:AnonFn: local Function(Type is returnType, [Parameter] is params, [Statement] is body){
							if { params:length() >= 2 } then {
								local Parameter is p0: params:get(index: 0);
								if { p0:paramType:name == tc:names:anyName() || p0:paramType:name == '' } then {
									p0:paramType: keyNode:clone();
								}
								local Parameter is p1: params:get(index: 1);
								if { p1:paramType:name == tc:names:anyName() || p1:paramType:name == '' } then {
									p1:paramType: valNode:clone();
								}
							}
						},
						else: {}
					]
				}
			}
		}
	}

	## Infers and resolves the resulting type of an expression node,
	## annotating `expr:resolvedType`.
	##
	## Bidirectional core: [expected] carries the contextual type from the
	## declaration/assignment/return site; array and map literals adopt it
	## True when [cls]'s declarations are C-floor sysinternal bindings rather
	## than authoritative Spec contracts. Call sites against sysinternal floor
	## classes skip argument validation.
	##
	## @param cls: The receiving class.
	## @return: true when calls against it skip argument validation.
	Function of Boolean is isBindingDeclaration(ClassInfo is cls){
		local ClassBindings is b: tc:bindings;
		return b:isSysinternal(cls: cls);
	}

	## directly, replacing the previous compiler's mutable container hint.
	Function of SemType is inferIdentExpr(String is name, Expression is expr: Expression:Unknown, SemType is expected: SemTypes:EMPTY){
		if { name == tc:names:selfIdent() } then {
			# A held member body has no instance
			# — except a function-variable call target: the closure
			# invocation never touches the instance.
			if { (tc:inHeldInit || tc:inHeldFunction) && !tc:inHeldFnVarTarget } then {
				tc:addError(line: tc:currentLine, msg: 'A held member body has no instance: \':\' is not available.');
			}
			return SemTypes:named(name: tc:currentClassName);
		}
		if { tc:narrowedVars:has(key: name) } then {
			if { tc:movedVars:has(key: name) } then {
				tc:reportMovedVarUse(name: name);
			}
			return tc:narrowedVars:get(key: name, default: SemTypes:ANY);
		}
		if { tc:localVars:has(key: name) } then {
			if { tc:movedVars:has(key: name) } then {
				tc:reportMovedVarUse(name: name);
			}
			return tc:localVars:get(key: name, default: SemTypes:ANY);
		}
		if { tc:fieldTypes:has(key: name) } then {
			# A held initializer has no instance: instance fields
			# are not reachable from it.
			if { tc:inHeldInit } then {
				tc:addError(line: tc:currentLine, msg: "A held initializer has no instance: field '{{name}}' is not reachable from it.");
			}
			if { tc:unassignedFields:has(key: name) } then {
				tc:addError(line: tc:currentLine, msg: "Field '{{name}}' in class '{{tc:currentClassName}}' is read before being initialized.");
			}
			local String is owner: tc:findMemberOwnerClass(className: tc:currentClassName, memberName: name);
			if { owner != '' } then {
				tc:checkMemberVisibility(ownerClass: owner, member: tc:findAncestorMember(className: tc:currentClassName, memberName: name), memberName: name);
			}
			return tc:fieldTypes:get(key: name, default: SemTypes:ANY);
		}
		if { tc:allEnumVariants:has(key: name) } then {
			return SemTypes:named(name: tc:allEnumVariants:getString(key: name, default: tc:names:anyName()));
		}
		if { tc:isRegisteredClassName(name: name) } then {
			return SemTypes:named(name: name);
		}
		if { tc:isPrimitive(t: name) } then {
			return SemTypes:named(name: name);
		}
		if { !tc:inHeldInit && !tc:inHeldFunction && tc:currentClassName != '' && name != '' } then {
			local SemType is selfMr: resolveMethodRef(
				expr: expr,
				recvSem: SemTypes:named(name: tc:currentClassName),
				className: tc:currentClassName,
				methodName: name,
				isHeld: false,
				expected: expected
			);
			if { !selfMr:isEmpty() } then {
				return selfMr;
			}
		}
		if { name != '' } then {
			tc:addError(line: tc:currentLine, msg: "Undefined identifier '{{name}}'.");
		}
		return SemTypes:ANY;
	}

	local Function of SemType is checkSelfPathRoot([String] is segs){
		if { tc:inHeldInit || tc:inHeldFunction } then {
			tc:addError(line: tc:currentLine, msg: 'A held member body has no instance: \':\' is not available.');
		}
		local SemType is rootSem: SemTypes:named(name: tc:currentClassName);
		if { segs:length() >= 2 && tc:unassignedFields:has(key: segs:get(index: 1)) } then {
			tc:addError(line: tc:currentLine, msg: "Field '{{segs:get(index: 1)}}' in class '{{tc:currentClassName}}' is read before being initialized.");
		}
		if { segs:length() >= 2 } then {
			local String is fName: segs:get(index: 1);
			if { !tc:lookupFieldSemType(recvSem: rootSem, fieldName: fName):isEmpty() } then {
				local String is fOwner: tc:findMemberOwnerClass(className: tc:currentClassName, memberName: fName);
				if { fOwner != '' } then {
					tc:checkMemberVisibility(ownerClass: fOwner, member: tc:findAncestorMember(className: tc:currentClassName, memberName: fName), memberName: fName);
				}
			} else {
				if { tc:findHeldMember(className: tc:currentClassName, memberName: fName):name != '' } then {
					tc:addError(line: tc:currentLine, msg: "Held member '{{tc:currentClassName}}:{{fName}}' is class-scoped: reach it through the class name, not an instance.");
				}
			}
		}
		return rootSem;
	}

	Function of SemType is inferPathExpr([String] is segs, Expression is expr: Expression:Unknown, SemType is expected: SemTypes:EMPTY){
		local SemType is resSem: SemTypes:ANY;
		if { segs:length() == 0 } then {
			return resSem;
		}
		local String is root: segs:get(index: 0);
		local SemType is rootSem: SemTypes:EMPTY;
		# Held admission: the first segment after a class-name root resolved as a held field —
		# the path resolution loop below then consumes it via lookupHeldFieldSem.
		local Boolean is heldAdmitted: false;
		local Boolean is chainResolved: false;
		match [
			{ root == tc:names:selfIdent() }: {
				rootSem: checkSelfPathRoot(segs: segs);
			},
			{ tc:narrowedVars:has(key: root) }: {
				if { tc:movedVars:has(key: root) } then {
					tc:reportMovedVarUse(name: root);
				}
				rootSem: tc:narrowedVars:get(key: root, default: SemTypes:EMPTY);
				expr:pathRootType: rootSem:toKey();
			},
			{ tc:localVars:has(key: root) }: {
				if { tc:movedVars:has(key: root) } then {
					tc:reportMovedVarUse(name: root);
				}
				rootSem: tc:localVars:get(key: root, default: SemTypes:EMPTY);
			},
			{ tc:fieldTypes:has(key: root) }: {
				if { tc:unassignedFields:has(key: root) } then {
					tc:addError(line: tc:currentLine, msg: "Field '{{root}}' in class '{{tc:currentClassName}}' is read before being initialized.");
				}
				rootSem: tc:fieldTypes:get(key: root, default: SemTypes:EMPTY);
			},
			{ tc:isSimpleEnumName(name: root) }: {
				rootSem: SemTypes:named(name: root);
			},
			{ tc:isRegisteredClassName(name: root) }: {
				rootSem: SemTypes:named(name: root);
				if { segs:length() >= 2 } then {
					local String is nestedQ: resolveNestedClassChain(root: root, segs: segs);
					if { nestedQ != '' } then {
						rootSem: SemTypes:named(name: nestedQ);
						chainResolved: true;
					}
				}
				local Member is heldM: (kind: MemberKind:FIELD);
				if { segs:length() >= 2 && !chainResolved } then {
					heldM: tc:findHeldMember(className: root, memberName: segs:get(index: 1));
				}
				match [
					{ heldM:name != '' && heldM:kind == MemberKind:FIELD }: {
						local String is heldOwner: tc:findHeldOwnerClass(className: root, memberName: heldM:name);
						if { tc:inHeldInit && (heldOwner == tc:currentClassName || heldOwner == tc:classLookupKey(cls: tc:currentClassDef)) } then {
							tc:addError(line: tc:currentLine, msg: "Held initializer of '{{tc:currentClassName}}' cannot reference held member '{{root}}:{{heldM:name}}' of the same class; the once-guards would deadlock.");
						}
						tc:checkMemberVisibility(ownerClass: heldOwner, member: heldM, memberName: heldM:name);
						heldAdmitted: true;
					},
					{ segs:length() == 2 && segs:get(index: 1) == 'init' && !tc:isSimpleEnumName(name: root) }: {
						local SemType is ctorSem: resolveCtorRef(expr: expr, className: root, expected: expected);
						if { !ctorSem:isEmpty() } then { return ctorSem; }
						rootSem: SemTypes:EMPTY;
					},
					{ segs:length() == 2 && tc:findHeldMethod(className: root, methodName: segs:get(index: 1)):name != '' }: {
						local SemType is hmSem: resolveMethodRef(
							expr: expr, recvSem: SemTypes:named(name: root),
							className: root, methodName: segs:get(index: 1), isHeld: true, expected: expected
						);
						if { !hmSem:isEmpty() } then { return hmSem; }
						rootSem: SemTypes:EMPTY;
					},
					{ segs:length() >= 2 }: {
						local String is seg1: segs:get(index: 1);
						local Member is resolver: tc:findHeldMethod(className: root, methodName: ContractMethod:RESOLVE_HELD:value());
						local Boolean is declaredInstance: !tc:lookupFieldSemType(recvSem: SemTypes:named(name: root), fieldName: seg1):isEmpty()
							|| tc:lookupAnyMember(className: root, methodName: seg1):kind == MemberKind:METHOD;
						local Boolean is builtinRoot: tc:isPrimitive(t: root) || root == 'Array' || root == 'Map' || root == 'Table' || root == 'List'
							|| root == 'Str' || root == 'String' || root == 'SpecError' || root == 'Function' || root == 'LoopControl';
						if { !chainResolved && !tc:isSimpleEnumName(name: root) && !builtinRoot && (resolver:name == '' || declaredInstance) } then {
							tc:addError(line: tc:currentLine, msg: "Fields are not reachable through the class-name prefix '{{root}}'; only held members are (§2.3).");
							rootSem: SemTypes:EMPTY;
						} else { if { resolver:name != '' && !declaredInstance } then {
							if { tc:inHeldFunction && tc:currentMethodName == ContractMethod:RESOLVE_HELD:value() && root == tc:currentClassName } then {
								tc:addError(
									line: tc:currentLine,
									msg: "The resolution hook cannot resolve through its own class prefix ('{{root}}:{{seg1}}'); declare the member, or return it from the resolver directly."
								);
							}
							tc:checkMemberVisibility(
								ownerClass: tc:findHeldMethodOwner(className: root, methodName: ContractMethod:RESOLVE_HELD:value()),
								member: resolver,
								memberName: ContractMethod:RESOLVE_HELD:value()
							);
							resSem: tc:semReturnTypeFromAst(t: resolver:memberType);
							heldAdmitted: true;
						} }
					},
					else: {}
				]
			},
			else: {}
		]
		return walkPathTail(
			expr: expr,
			rootSem: rootSem,
			segs: segs,
			heldAdmitted: heldAdmitted,
			chainResolved: chainResolved,
			fallback: resSem,
			expected: expected
		);
	}

	local Function of String is resolveNestedClassChain(String is root, [String] is segs){
		local ClassInfo is chainCls: tc:findClass(name: root);
		local Boolean is chainOk: chainCls:name != '';
		local Int is chainIdx: 1;
		while { chainOk && chainIdx < segs:length() } {
			local String is nextType: '';
			times chainCls:members:length() { (Int is mi)
				local Member is m: chainCls:members:get(index: mi);
				if { m:kind == MemberKind:CLASS && m:nestedClass:name == segs:get(index: chainIdx) } then {
					nextType: "{{chainCls:qualifiedName()}}:{{segs:get(index: chainIdx)}}";
				}
			}
			if { nextType != '' } then {
				chainCls: tc:findClass(name: nextType);
				if { chainCls:name == '' } then { chainOk: false; }
				chainIdx: chainIdx + 1;
			} else {
				chainOk: false;
			}
		}
		if { chainOk && chainIdx == segs:length() } then {
			return chainCls:qualifiedName();
		}
		return '';
	}

	## Resolves a method reference on a `>>T<<` queue by inspecting `SyncQueue`'s [ClassInfo]
	## and substituting `Any` element slots with [queueSem:queueElem()].
	local Function of SemType is resolveQueueMethodRef(Expression is expr, SemType is queueSem, String is memberName){
		local Member is m: tc:lookupAnyMember(className: 'SyncQueue', methodName: memberName);
		local Boolean is isInternal: memberName == 'init' || memberName == 'destroy'
			|| memberName:contains(needle: 'Bits') || memberName:contains(needle: 'Batch') || memberName:contains(needle: 'batch');
		if { m:kind == MemberKind:METHOD && !m:hasModifier(kw: Keyword:LOCAL) && !isInternal } then {
			local SemType is elemSem: queueSem:queueElem();
			local [SemType] is qFnPs: [];
			times m:params:length() { (Int is pi)
				local SemType is ps: tc:semTypeFromAst(t: m:params:get(index: pi):paramType);
				qFnPs:push(item: if({ ps:isAny() }, { elemSem }, { ps }));
			}
			local SemType is rawRet: tc:semReturnTypeFromAst(t: m:memberType);
			local SemType is retSem: if({ rawRet:isEmpty() }, { SemTypes:VOID }, { if({ rawRet:isAny() }, { elemSem }, { rawRet }) });
			expr:methodRefOwner: 'SyncQueue';
			expr:methodRefName: memberName;
			expr:methodRefOverload: 0;
			expr:methodRefIsHeld: false;
			expr:methodRefBoundArity: m:params:length();
			return SemTypes:fnSig(ret: retSem, fnParams: qFnPs);
		}
		tc:addError(line: tc:currentLine, msg: "Queue type '{{queueSem:toDisplayString()}}' has no field '{{memberName}}'.");
		return SemTypes:ANY;
	}

	local Function of SemType is walkPathTail(
		Expression is expr,
		SemType is rootSem,
		[String] is segs,
		Boolean is heldAdmitted,
		Boolean is chainResolved,
		SemType is fallback,
		SemType is expected
	){
		local SemType is currSem: rootSem;
		local Int is pIdx: 1;
		while { !chainResolved && !currSem:isEmpty() && pIdx < segs:length() } {
			local String is seg: segs:get(index: pIdx);
			local SemType is prevSem: currSem;
			pIdx: pIdx + 1;
			if { prevSem:isUnion() } then {
				tc:addError(line: tc:currentLine, msg: "Cannot access member '{{seg}}' on union type '{{prevSem:toDisplayString()}}'; narrow it first.");
				return SemTypes:ANY;
			}
			if { prevSem:isQueue() } then {
				if { pIdx == segs:length() } then {
					return resolveQueueMethodRef(expr: expr, queueSem: prevSem, memberName: seg);
				}
				tc:addError(line: tc:currentLine, msg: "Queue type '{{prevSem:toDisplayString()}}' has no field '{{seg}}'.");
				return SemTypes:ANY;
			}
			local Boolean is wasRO: prevSem:isReadOnly();
			local SemType is lookupSem: if({ wasRO }, { prevSem:unwrapReadOnly() }, { prevSem });
			if { !tc:isSimpleEnumName(name: lookupSem:toKey()) } then {
				currSem: if({ heldAdmitted && pIdx == 2 }, {
					tc:lookupHeldFieldSem(className: lookupSem:toKey(), fieldName: seg)
				}, {
					tc:lookupFieldSemType(recvSem: lookupSem, fieldName: seg)
				});
				if { !currSem:isEmpty() && wasRO } then {
					currSem: tc:deepReadOnlySem(st: currSem);
				}
				if { currSem:isEmpty() && !(heldAdmitted && pIdx == 2) } then {
					local String is pBase: prevSem:baseName();
					if { pIdx == segs:length() && pBase != '' && pBase != tc:names:anyName() && tc:isRegisteredClassName(name: pBase)
						&& tc:findHeldMember(className: pBase, memberName: seg):name == '' } then {
						local SemType is mrSem: resolveMethodRef(
							expr: expr,
							recvSem: prevSem,
							className: pBase,
							methodName: seg,
							isHeld: false,
							expected: expected
						);
						if { !mrSem:isEmpty() } then {
							return mrSem;
						}
					}
					if { pBase != '' && pBase != tc:names:anyName() && tc:isRegisteredClassName(name: pBase)
						&& !isBindingDeclaration(cls: tc:findClass(name: pBase))
						&& tc:findHeldMember(className: pBase, memberName: seg):name == ''
						&& tc:findHeldMethod(className: pBase, methodName: seg):name == '' } then {
						tc:addError(line: tc:currentLine, msg: tc:errText:errMemberNotDeclared(member: seg, targetType: pBase));
					}
				}
			}
		}
		if { !currSem:isEmpty() } then { return currSem; }
		if { segs:length() >= 2 && !heldAdmitted && !rootSem:isEmpty() && !rootSem:isAny() } then {
			local String is rBase: rootSem:rootName();
			local String is seg1: segs:get(index: 1);
			if { tc:isRegisteredClassName(name: rBase)
				&& (tc:findHeldMember(className: rBase, memberName: seg1):name != ''
					|| tc:findHeldMethod(className: rBase, methodName: seg1):name != '') } then {
				tc:addError(line: tc:currentLine, msg: "Held member '{{rBase}}:{{seg1}}' is class-scoped: reach it through the class name, not an instance.");
			}
		}
		return fallback;
	}

	Function of Boolean is isIfCallExpr(Expression is e){
		return match(on: e, when: [
			Expression:Call: local Function of Boolean(CallData is cd){
				return cd:name == 'if' && cd:args:length() == 3;
			},
			else: { false }
		]);
	}

	## Extracts positive and negative `is` type-narrowing bindings from a condition expression.
	Function is extractIsNarrowings(Expression is condExpr, Map of SemType is posOut, Map of SemType is negOut){
		local Expression is inner: condExpr;
		match condExpr when [
			Expression:AnonFn: local Function(Type is _rt, [Parameter] is _ps, [Statement] is bd){
				if { bd:length() == 1 } then {
					match bd:get(index: 0) when [
						Statement:Return: local Function(Expression is re, Boolean is hr){
							if { hr } then { inner: re; }
						},
						Statement:Expr: local Function(Expression is es){
							inner: es;
						}
					] default {}
				}
			}
		] default {}
		match inner when [
			Expression:Binary: local Function(String is op, Expression is left, Expression is right){
				if { op == 'is' } then {
					local String is varName: match(on: left, when: [
						Expression:Ident: local Function of String(String is vn){ return vn; },
						else: { '' }
					]);
					local String is typeName: match(on: right, when: [
						Expression:Ident: local Function of String(String is tn){ return tn; },
						else: { '' }
					]);
					if { varName != '' && typeName != '' && tc:localVars:has(key: varName)
						&& !tc:localVars:has(key: typeName) && !tc:fieldTypes:has(key: typeName)
						&& tc:isRegisteredClassName(name: typeName) } then {
						posOut:set(key: varName, value: SemTypes:named(name: typeName));
					}
				} else {
					if { op == '&&' } then {
						local Map of SemType is dummyNeg: Map();
						extractIsNarrowings(condExpr: left, posOut: posOut, negOut: dummyNeg);
						extractIsNarrowings(condExpr: right, posOut: posOut, negOut: dummyNeg);
					}
				}
			},
			Expression:Unary: local Function(String is op, Expression is operand){
				if { op == '!' } then {
					extractIsNarrowings(condExpr: operand, posOut: negOut, negOut: posOut);
				}
			}
		] default {}
	}

	Function of SemType is inferBinaryExpr(String is op, Expression is left, Expression is right, SemType is expected){
		local Boolean is passExpected: op != '.' && op != '==' && op != '!=' && op != 'is' && op != '<' && op != '<=' && op != '>' && op != '>=';
		local SemType is leftExp: if({ passExpected }, { expected }, { SemTypes:EMPTY });
		if { leftExp:isEmpty() && isIfCallExpr(e: left) } then {
			leftExp: SemTypes:ANY;
		}
		local SemType is leftSem: inferExpressionType(expr: left, expected: leftExp);
		if { op == 'is' } then {
			local String is rightTypeName: match(on: right, when: [
				Expression:Ident: local Function of String(String is tn){
					if { !tc:localVars:has(key: tn) && !tc:fieldTypes:has(key: tn) && !tc:allEnumVariants:has(key: tn) && tc:isRegisteredClassName(name: tn) } then {
						return tn;
					}
					return '';
				},
				else: { '' }
			]);
			if { rightTypeName != '' } then {
				right:setSemType(st: SemTypes:named(name: rightTypeName));
				return SemTypes:BOOLEAN;
			}
		}
		local SemType is rightExp: if({ passExpected }, { expected }, { SemTypes:EMPTY });
		if { rightExp:isEmpty() && isIfCallExpr(e: right) } then {
			rightExp: if({ !leftSem:isEmpty() && !leftSem:isVoid() }, { leftSem }, { SemTypes:ANY });
		}
		local SemType is rightSem: SemTypes:EMPTY;
		if { op == '&&' } then {
			local Map of SemType is posAnd: Map();
			local Map of SemType is negAnd: Map();
			extractIsNarrowings(condExpr: left, posOut: posAnd, negOut: negAnd);
			local Array of String is pKeys: posAnd:keys();
			if { pKeys:length() > 0 } then {
				local CheckerScopeState is savedAnd: tc:saveScopeState(cloneLocals: false, cloneLazy: false);
				times pKeys:length() { (Int is pi)
					local String is pk: pKeys:get(index: pi, default: '');
					tc:narrowedVars:set(key: pk, value: posAnd:get(key: pk, default: SemTypes:ANY));
				}
				rightSem: inferExpressionType(expr: right, expected: rightExp);
				tc:restoreScopeState(state: savedAnd);
			} else {
				rightSem: inferExpressionType(expr: right, expected: rightExp);
			}
		} else {
			rightSem: inferExpressionType(expr: right, expected: rightExp);
		}
		local SemType is res: SemTypes:INT;
		match op when [
			'.': {
				res: SemTypes:STRING;
			},
			['==', '!=', 'is', '<', '<=', '>', '>=']: {
				res: SemTypes:BOOLEAN;
				local Boolean is isRel: op == '<' || op == '<=' || op == '>' || op == '>=';
				local Boolean is leftCmp: tc:implementsCoreInterface(st: leftSem, ifaceName: 'Comparable');
				local Boolean is rightCmp: tc:implementsCoreInterface(st: rightSem, ifaceName: 'Comparable');
				if { isRel && (leftCmp || rightCmp) && !(leftCmp && rightCmp) } then {
					tc:addError(line: tc:currentLine, msg: "Relational operator '{{op}}' requires two Comparable operands (got '{{leftSem:toDisplayString()}}' and '{{rightSem:toDisplayString()}}').");
				}
				if { op == 'is' && (leftSem:isEmpty() || rightSem:isEmpty()) } then {
					tc:addError(line: tc:currentLine, msg: "Operator 'is' requires two value operands (got '{{leftSem:toDisplayString()}}' and '{{rightSem:toDisplayString()}}').");
				}
				if { op != 'is' && leftSem:isNumeric() && rightSem:isNumeric() && !leftSem:equals(other: rightSem) } then {
					tc:addError(line: tc:currentLine, msg: "Operator '{{op}}' cannot mix '{{leftSem:toDisplayString()}}' and '{{rightSem:toDisplayString()}}'; cast both operands to the same numeric type.");
				}
			},
			['&&', '||']: {
				res: SemTypes:BOOLEAN;
			},
			['+', '-', '*', '/', '%']: {
				if { leftSem:isNumeric() && rightSem:isNumeric() && !leftSem:equals(other: rightSem) } then {
					tc:addError(line: tc:currentLine, msg: "Operator '{{op}}' cannot mix '{{leftSem:toDisplayString()}}' and '{{rightSem:toDisplayString()}}'; cast both operands to the same numeric type.");
				}
				if { leftSem:isNumeric() } then {
					res: leftSem;
				} else {
					if { rightSem:isNumeric() } then {
						res: rightSem;
					} else {
						res: SemTypes:INT;
					}
				}
			},
			['&', '|', '^']: {
				res: if({ leftSem:isIntLike() }, { leftSem }, { if({ rightSem:isIntLike() }, { rightSem }, { SemTypes:INT }) });
				if { (!leftSem:isEmpty() && !leftSem:isAny() && !leftSem:isIntLike()) ||
					(!rightSem:isEmpty() && !rightSem:isAny() && !rightSem:isIntLike()) } then {
					local String is msg: tc:errText:errBitwiseOperandsInt(op: op, leftT: leftSem:toDisplayString(), rightT: rightSem:toDisplayString());
					tc:addError(line: tc:currentLine, msg: msg);
				} else {
					if { leftSem:isIntLike() && rightSem:isIntLike() && !leftSem:equals(other: rightSem) } then {
						tc:addError(line: tc:currentLine, msg: "Operator '{{op}}' cannot mix '{{leftSem:toDisplayString()}}' and '{{rightSem:toDisplayString()}}'; cast both operands to the same integer type.");
					}
				}
			},
			['<<', '>>']: {
				res: if({ leftSem:isIntLike() }, { leftSem }, { SemTypes:INT });
				if { (!leftSem:isEmpty() && !leftSem:isAny() && !leftSem:isIntLike()) ||
					(!rightSem:isEmpty() && !rightSem:isAny() && !rightSem:isIntLike()) } then {
					local String is msg: tc:errText:errBitwiseOperandsInt(op: op, leftT: leftSem:toDisplayString(), rightT: rightSem:toDisplayString());
					tc:addError(line: tc:currentLine, msg: msg);
				}
			},
			else: {
				res: SemTypes:INT;
			}
		]
		return res;
	}

	Function of SemType is inferCastExpr(Expression is inner, String is target, [Expression] is args, Expression is castExpr: Expression:Unknown){
		local SemType is innerSem: inferExpressionType(expr: inner);
		local String is src: if({ !innerSem:isEmpty() }, { innerSem:toKey() }, { tc:names:anyName() });
		local Boolean is isFormat: target == 'Hex' || target == 'Bin' || target == 'Oct';
		if { args:length() > 0 && !isFormat } then {
			tc:addError(line: tc:currentLine, msg: "Cast 'as {{target}}' takes no arguments.");
		}
		if { target == Primitive:VOID:value() } then {
			return SemTypes:VOID;
		}
		if { isFormat } then {
			if { args:length() > 1 } then {
				tc:addError(line: tc:currentLine, msg: "Cast 'as {{target}}' accepts at most one width argument.");
			}
			local Boolean is isParseableToInt: tc:castableMethod(srcSem: innerSem, target: tc:names:intName()) != '';
			if { !innerSem:isEmpty() && !innerSem:isAny() && !isParseableToInt && innerSem:primitive() != Primitive:INT } then {
				tc:addError(line: tc:currentLine, msg: "Cast 'as {{target}}' requires an Int or Int-castable operand (got '{{src}}').");
			}
			return if({ isParseableToInt }, { SemTypes:INT }, { SemTypes:STRING });
		}
		local Type is astCastType: castExpr:castTargetType;
		local SemType is targetSem: if({ !astCastType:isEmpty() }, { tc:semTypeFromAst(t: astCastType) }, { SemTypes:named(name: target) });
		local String is targetDisplay: targetSem:toDisplayString();
		if { tc:isSimpleEnumName(name: target) } then {
			tc:addError(line: tc:currentLine, msg: "Cannot cast to enum '{{target}}'; construct a variant instead.");
			return targetSem;
		}
		if { tc:castableMethod(srcSem: innerSem, target: target) != '' } then {
			return targetSem;
		}
		if { targetSem:isScalarPrimitive() || tc:isSubclassOf(subName: target, baseName: tc:names:strName()) } then {
			if { !tc:isCastable(src: src, target: target) } then {
				tc:addError(line: tc:currentLine, msg: "Cannot cast '{{src}}' to '{{targetDisplay}}'.");
			}
			return targetSem;
		}
		local Boolean is isCompoundCast: targetSem:isList() || targetSem:isMap() || targetSem:isTable() || targetSem:isArray()
			|| targetSem:isFunction() || targetSem:isReadOnly() || targetSem:isQueue() || targetSem:isAtomic() || targetSem:isLocked();
		if { isCompoundCast } then {
			local String is targetRoot: targetSem:baseName();
			local String is srcRoot: innerSem:baseName();
			local Boolean is compat: innerSem:isAny()
				|| srcRoot == targetRoot
				|| tc:isSubclassOf(subName: srcRoot, baseName: targetRoot)
				|| tc:isSubclassOf(subName: targetRoot, baseName: srcRoot);
			if { !compat } then {
				tc:addError(line: tc:currentLine, msg: "Cannot cast '{{src}}' to unrelated type '{{targetDisplay}}'.");
			}
			return targetSem;
		}
		local String is castRoot: targetSem:baseName();
		local Boolean is knownCastCls: tc:isRegisteredClassName(name: target)
			|| tc:isRegisteredClassName(name: targetSem:rootName())
			|| tc:isRegisteredClassName(name: castRoot);
		if { knownCastCls } then {
			local String is srcRoot: innerSem:baseName();
			local Boolean is related: innerSem:isAny()
				|| tc:isSubclassOf(subName: src, baseName: target)
				|| tc:isSubclassOf(subName: target, baseName: src)
				|| tc:isSubclassOf(subName: srcRoot, baseName: castRoot)
				|| tc:isSubclassOf(subName: castRoot, baseName: srcRoot);
			if { !related } then {
				tc:addError(line: tc:currentLine, msg: "Cannot cast '{{src}}' to unrelated class '{{targetDisplay}}'.");
			}
			return targetSem;
		}
		if { tc:strListHas(xs: tc:currentClassDef:typeParams, target: target) || tc:currentMethodTypeParams:has(key: target) } then {
			return targetSem;
		}
		tc:addError(line: tc:currentLine, msg: "Unknown cast target '{{targetDisplay}}'.");
		return SemTypes:ANY;
	}

	Function of SemType is inferUnaryExpr(String is op, Expression is operand){
		local SemType is innerSem: inferExpressionType(expr: operand);
		if { op == '~' && !innerSem:isEmpty() && !innerSem:isAny() && !innerSem:isIntLike() } then {
			local String is msg: tc:errText:errBitwiseComplementInt(innerT: innerSem:toDisplayString());
			tc:addError(line: tc:currentLine, msg: msg);
		}
		if { op == '++' || op == '--' || op == 'post++' || op == 'post--' } then {
			if { !innerSem:isEmpty() && !innerSem:isAny() && !innerSem:isIntLike() } then {
				local String is msg: tc:errText:errOperatorRequiresInt(op: op, innerT: innerSem:toDisplayString());
				tc:addError(line: tc:currentLine, msg: msg);
			}
			if { tc:inLazyBlock && !tc:isLazyLocalTarget(expr: operand) } then {
				tc:addError(line: tc:currentLine, msg: "Cannot modify external state inside a 'lazy' initializer; 'lazy' blocks have read-only access to outer variables and fields.");
			}
			if { tc:currentClassDef:isValueType && tc:currentMethodName != 'init' } then {
				match operand when [
					Expression:Ident: local Function(String is idName){
						if { !tc:localVars:has(key: idName) && tc:fieldTypes:has(key: idName) } then {
							tc:addError(line: tc:currentLine, msg: "Cannot mutate field '{{idName}}' inside Form method '{{tc:currentMethodName}}'; Form methods are read-only.");
						}
					},
					Expression:Path: local Function([String] is pSegs){
						if { pSegs:length() >= 2 && pSegs:get(index: 0) == tc:names:selfIdent() } then {
							tc:addError(line: tc:currentLine, msg: "Cannot mutate field '{{pSegs:get(index: 1)}}' inside Form method '{{tc:currentMethodName}}'; Form methods are read-only.");
						}
					}
				] default {}
			}
		}
		if { op == '!' } then {
			return SemTypes:BOOLEAN;
		}
		return innerSem;
	}

	Function of SemType is inferArrayLitExpr([Expression] is items, SemType is expSem){
		local SemType is unExp: expSem:unwrapReadOnly();
		local Boolean is hasExpectedList: unExp:isList();
		local SemType is elemSem: if({ hasExpectedList }, { unExp:elemType() }, { SemTypes:EMPTY });
		local [SemType] is itemSems: [];
		times items:length() { (Int is ii)
			local Expression is itExpr: items:get(index: ii);
			local SemType is itemSem: inferExpressionType(expr: itExpr, expected: elemSem);
			match itExpr when [
				Expression:Ident: local Function(String is itNm){
					if { tc:localVars:has(key: itNm) && !ThreadingChecker(tc: tc):isThreadSafeCaptureSem(st: itemSem) } then {
						tc:aliasedVars:set(key: itNm, value: true);
					}
				},
				else: {}
			]
			if { itemSem:isVoid() } then {
				tc:addError(line: tc:currentLine, msg: 'List elements cannot be void.');
			} else {
				if { !itemSem:isEmpty() && !itemSem:isAny() } then {
					itemSems:push(item: itemSem);
				}
			}
		}
		local SemType is unifiedElemSem: if({ hasExpectedList && elemSem:isUnion() }, { elemSem }, { tc:unifyArrayElementTypes(elemTypes: itemSems) });
		if { hasExpectedList } then {
			if { !elemSem:isEmpty() && !elemSem:isAny() } then {
				times itemSems:length() { (Int is isi)
					local SemType is itemSem: itemSems:get(index: isi);
					local Boolean is elemOk: tc:isAssignableSem(targetSem: elemSem, sourceSem: itemSem);
					if { elemSem:isPrimitive() && !elemSem:isFunction() && !itemSem:equals(other: elemSem) } then {
						elemOk: false;
					}
					if { !elemOk } then {
						tc:addError(line: tc:currentLine, msg: "Cannot assign '{{SemTypes:listOf(elem: itemSem):toDisplayString()}}' to '{{SemTypes:listOf(elem: elemSem):toDisplayString()}}'.");
					}
				}
			}
			if { elemSem:isEmpty() && !unifiedElemSem:isEmpty() } then {
				return SemTypes:listOf(elem: unifiedElemSem);
			}
			return expSem;
		}
		if { !unifiedElemSem:isEmpty() } then {
			return SemTypes:listOf(elem: unifiedElemSem);
		}
		return SemTypes:named(name: 'List');
	}

	Function of SemType is inferMapLitExpr([Expression] is keys, [Expression] is values, SemType is expSem){
		local SemType is unExp: expSem:unwrapReadOnly();
		if { unExp:isTable() } then {
			local SemType is keySem: unExp:tableKeyType();
			local SemType is valSem: unExp:tableValType();
			times keys:length() { (Int is ki)
				local SemType is kSem: inferExpressionType(expr: keys:get(index: ki), expected: keySem);
				if { !keySem:isEmpty() && !kSem:isEmpty() && !kSem:isAny() && !tc:isAssignableSem(targetSem: keySem, sourceSem: kSem) } then {
					local SemType is kDispSem: if({ !keySem:isEmpty() }, { keySem }, { SemTypes:STRING });
					tc:addError(line: tc:currentLine, msg: "Cannot assign '{{kSem:toDisplayString()}}' key to '{{SemTypes:tableOf(key: kDispSem, val: valSem):toDisplayString()}}'.");
				}
			}
			times values:length() { (Int is vi)
				local Expression is valExpr: values:get(index: vi);
				local SemType is vSem: inferExpressionType(expr: valExpr, expected: valSem);
				match valExpr when [
					Expression:Ident: local Function(String is vNm){
						if { tc:localVars:has(key: vNm) && !ThreadingChecker(tc: tc):isThreadSafeCaptureSem(st: vSem) } then {
							tc:aliasedVars:set(key: vNm, value: true);
						}
					},
					else: {}
				]
				if { !valSem:isEmpty() && !vSem:isEmpty() && !vSem:isAny() && !tc:isAssignableSem(targetSem: valSem, sourceSem: vSem) } then {
					local SemType is kDispSem: if({ !keySem:isEmpty() }, { keySem }, { SemTypes:STRING });
					tc:addError(line: tc:currentLine, msg: "Cannot assign '{{SemTypes:tableOf(key: kDispSem, val: vSem):toDisplayString()}}' to '{{SemTypes:tableOf(key: kDispSem, val: valSem):toDisplayString()}}'.");
				}
			}
			return expSem;
		}
		local SemType is firstKeySem: SemTypes:EMPTY;
		local SemType is firstValSem: SemTypes:EMPTY;
		times keys:length() { (Int is ki)
			local SemType is kSem: inferExpressionType(expr: keys:get(index: ki));
			if { firstKeySem:isEmpty() && !kSem:isEmpty() && !kSem:isAny() } then {
				firstKeySem: kSem;
			}
		}
		times values:length() { (Int is vi)
			local SemType is vSem: inferExpressionType(expr: values:get(index: vi));
			if { firstValSem:isEmpty() && !vSem:isEmpty() && !vSem:isAny() } then {
				firstValSem: vSem;
			}
		}
		return SemTypes:tableOf(key: firstKeySem, val: firstValSem);
	}

	## Checks whether a candidate method/constructor signature satisfies an expected typed [Function] signature.
	local Function of Boolean is candidateMatchesExpectedFn(
		[SemType] is cParams,
		Int is reqArity,
		SemType is cRet,
		SemType is expected
	){
		local [SemType] is expParams: expected:functionParams();
		local Int is wantArity: expParams:length();
		if { wantArity < reqArity || wantArity > cParams:length() } then { return false; }
		if { expected:hasFunctionReturn() } then {
			if { cRet:isEmpty() || cRet:isVoid() || !tc:isAssignableSem(targetSem: expected:functionReturn(), sourceSem: cRet) } then {
				return false;
			}
		}
		local Int is pi: 0;
		while { pi < wantArity } {
			if { !tc:isAssignableSem(targetSem: cParams:get(index: pi), sourceSem: expParams:get(index: pi)) } then {
				return false;
			}
			pi++;
		}
		return true;
	}

	## Resolves a first-class method reference (`obj:method`, `:method`, `Class:heldMethod`)
	## against candidate overloads and an optional expected [Function] signature.
	local Function of SemType is resolveMethodRef(
		Expression is expr,
		SemType is recvSem,
		String is className,
		String is methodName,
		Boolean is isHeld,
		SemType is expected
	){
		local [Member] is group: [];
		local String is ownerClsName: '';
		if { isHeld } then {
			local Member is hm: tc:findHeldMethod(className: className, methodName: methodName);
			if { hm:name == '' } then { return SemTypes:EMPTY; }
			ownerClsName: tc:findHeldMethodOwner(className: className, methodName: methodName);
			local ClassInfo is hOwnerCls: tc:findClass(name: ownerClsName);
			if { hOwnerCls:isSysAbi() } then {
				tc:checkMemberVisibility(ownerClass: ownerClsName, member: hm, memberName: methodName);
				expr:methodRefOwner: ownerClsName;
				expr:methodRefName: methodName;
				expr:methodRefOverload: 0;
				expr:methodRefIsHeld: true;
				expr:isSysAbiFnPtr: true;
				return SemTypes:named(name: Primitive:RAWPTR:value());
			}
			group:push(item: hm);
		} else {
			local Array of String is ownerAcc: Array();
			OverloadResolver(tc: tc):collectOverloadGroup(
				className: tc:memberLookupRoot(className: className), methodName: methodName, acc: group, ownerAcc: ownerAcc
			);
			if { group:length() == 0 } then { return SemTypes:EMPTY; }
			ownerClsName: ownerAcc:get(index: 0, default: className);
		}

		local ClassInfo is recvCls: tc:findClass(name: recvSem:baseName());
		local [SemType] is recvArgs: recvSem:allArgs();
		local Boolean is hasExpectedSig: expected:isFunction() && expected:hasFunctionParams();
		local Int is selIdx: -1;
		local Int is matchCount: 0;
		local SemType is selRet: SemTypes:EMPTY;
		local [SemType] is selParams: [];
		local Int is selBoundArity: 0;

		times group:length() { (Int is gi)
			local Member is cand: group:get(index: gi);
			local SemType is rawRet: tc:semReturnTypeFromAst(t: cand:memberType);
			local SemType is cRet: if({ recvArgs:length() > 0 && recvCls:name != '' }, {
				tc:substituteSemType(rawSem: rawRet, cls: recvCls, typeArgs: recvArgs)
			}, { rawRet });
			local [SemType] is cParams: [];
			local Int is reqArity: 0;
			times cand:params:length() { (Int is pi)
				local Parameter is cp: cand:params:get(index: pi);
				if { !cp:hasDefault } then { reqArity++; }
				local SemType is rawP: tc:semTypeFromAst(t: cp:paramType);
				cParams:push(item: if({ recvArgs:length() > 0 && recvCls:name != '' }, {
					tc:substituteSemType(rawSem: rawP, cls: recvCls, typeArgs: recvArgs)
				}, { rawP }));
			}
			if { !hasExpectedSig || candidateMatchesExpectedFn(cParams: cParams, reqArity: reqArity, cRet: cRet, expected: expected) } then {
				matchCount++;
				selIdx: gi;
				selRet: cRet;
				selBoundArity: if({ hasExpectedSig }, { expected:functionParams():length() }, { cParams:length() });
				local [SemType] is boundPs: [];
				times selBoundArity { (Int is bi) boundPs:push(item: cParams:get(index: bi)); }
				selParams: boundPs;
			}
		}

		if { matchCount == 0 } then {
			tc:addError(line: tc:currentLine, msg: "No overload of '{{className}}:{{methodName}}' matches expected signature '{{expected:toDisplayString()}}'.");
			return SemTypes:BARE_FN;
		}
		if { matchCount > 1 } then {
			local String is mMsg: if({ hasExpectedSig }, {
				"Ambiguous method reference '{{className}}:{{methodName}}' for expected signature '{{expected:toDisplayString()}}'."
			}, {
				"Method '{{className}}:{{methodName}}' is overloaded; specify a typed Function signature or wrap in a local Function to disambiguate."
			});
			tc:addError(line: tc:currentLine, msg: mMsg);
			return SemTypes:BARE_FN;
		}

		tc:checkMemberVisibility(ownerClass: ownerClsName, member: group:get(index: selIdx), memberName: methodName);
		expr:methodRefOwner: ownerClsName;
		expr:methodRefName: methodName;
		expr:methodRefOverload: selIdx;
		expr:methodRefIsHeld: isHeld;
		expr:methodRefBoundArity: selBoundArity;
		return SemTypes:fnSig(ret: selRet, fnParams: selParams);
	}

	## Resolves a first-class constructor factory reference (`Class:init`) as a
	## `Function of Class(...)` value, supporting implicit default constructors,
	## overloaded constructors (disambiguated via expected signature), and default params.
	local Function of SemType is resolveCtorRef(Expression is expr, String is className, SemType is expected){
		local ClassInfo is cls: tc:findClass(name: className);
		if { cls:name == '' } then { return SemTypes:EMPTY; }
		local PluginRegistry is tgtPlugs: tc:pluginScopes:forClass(cls: cls);
		if { !tgtPlugs:isEmpty() } then {
			local Int is errBefore: tc:errors:length();
			tgtPlugs:checkInstantiate(cls: cls, site: 'ctor-ref', ctx: tc:pluginContext());
			if { tc:errors:length() > errBefore } then { return SemTypes:BARE_FN; }
		} else {
			if { cls:baseClass == 'Interface' } then {
				tc:addError(line: tc:currentLine, msg: "Cannot reference constructor 'init' on interface '{{className}}'.");
				return SemTypes:BARE_FN;
			}
		}
		if { !tc:hAccess:checkContainedTypeAccess(targetCls: cls, line: tc:currentLine) } then {
			return SemTypes:BARE_FN;
		}
		if { !tc:classHasAccess(className: tc:currentClassName, targetName: className) } then {
			tc:addError(line: tc:currentLine, msg: tc:errText:errTypeNotImported(targetType: className, currentClass: tc:currentClassName));
			return SemTypes:BARE_FN;
		}

		local SemType is retSem: SemTypes:named(name: className);
		local [Member] is group: [];
		local Array of String is ownerAcc: Array();
		OverloadResolver(tc: tc):collectOverloadGroup(
			className: tc:memberLookupRoot(className: className), methodName: 'init', acc: group, ownerAcc: ownerAcc
		);

		local Boolean is hasExpectedSig: expected:isFunction() && expected:hasFunctionParams();
		local Boolean is isImplicitCtor: group:length() == 0
			|| (ownerAcc:length() > 0 && tc:isImplicitRootClass(name: ownerAcc:get(index: 0, default: '')));
		if { isImplicitCtor } then {
			local [SemType] is emptyPs: [];
			if { hasExpectedSig && !candidateMatchesExpectedFn(cParams: emptyPs, reqArity: 0, cRet: retSem, expected: expected) } then {
				tc:addError(line: tc:currentLine, msg: "No constructor of '{{className}}' matches expected signature '{{expected:toDisplayString()}}'.");
				return SemTypes:BARE_FN;
			}
			expr:methodRefOwner: className;
			expr:methodRefName: 'init';
			expr:methodRefOverload: 0;
			expr:methodRefIsHeld: true;
			expr:methodRefIsCtor: true;
			expr:methodRefBoundArity: 0;
			return SemTypes:fnSig(ret: retSem, fnParams: emptyPs);
		}

		local Int is selIdx: -1;
		local Int is matchCount: 0;
		local [SemType] is selParams: [];
		local Int is selBoundArity: 0;
		local String is ownerClsName: ownerAcc:get(index: 0, default: className);

		times group:length() { (Int is gi)
			local Member is cand: group:get(index: gi);
			local [SemType] is cParams: [];
			local Int is reqArity: 0;
			times cand:params:length() { (Int is pi)
				local Parameter is cp: cand:params:get(index: pi);
				if { !cp:hasDefault } then { reqArity++; }
				cParams:push(item: tc:semTypeFromAst(t: cp:paramType));
			}
			if { !hasExpectedSig || candidateMatchesExpectedFn(cParams: cParams, reqArity: reqArity, cRet: retSem, expected: expected) } then {
				matchCount++;
				selIdx: gi;
				selBoundArity: if({ hasExpectedSig }, { expected:functionParams():length() }, { cParams:length() });
				local [SemType] is boundPs: [];
				times selBoundArity { (Int is bi) boundPs:push(item: cParams:get(index: bi)); }
				selParams: boundPs;
			}
		}

		if { matchCount == 0 } then {
			tc:addError(line: tc:currentLine, msg: "No constructor of '{{className}}' matches expected signature '{{expected:toDisplayString()}}'.");
			return SemTypes:BARE_FN;
		}
		if { matchCount > 1 } then {
			local String is cMsg: if({ hasExpectedSig }, {
				"Ambiguous constructor reference '{{className}}:init' for expected signature '{{expected:toDisplayString()}}'."
			}, {
				"Constructor '{{className}}:init' is overloaded; specify a typed Function signature or wrap in a local Function to disambiguate."
			});
			tc:addError(line: tc:currentLine, msg: cMsg);
			return SemTypes:BARE_FN;
		}

		tc:checkMemberVisibility(ownerClass: ownerClsName, member: group:get(index: selIdx), memberName: 'init');
		expr:methodRefOwner: className;
		expr:methodRefName: 'init';
		expr:methodRefOverload: selIdx;
		expr:methodRefIsHeld: true;
		expr:methodRefIsCtor: true;
		expr:methodRefBoundArity: selBoundArity;
		return SemTypes:fnSig(ret: retSem, fnParams: selParams);
	}

	Function of SemType is inferFieldAccessExpr(
		Expression is target,
		String is fName,
		Expression is expr: Expression:Unknown,
		SemType is expected: SemTypes:EMPTY
	){
		local SemType is leftSem: inferExpressionType(expr: target);
		if { leftSem:isUnion() } then {
			tc:addError(line: tc:currentLine, msg: "Cannot access member '{{fName}}' on union type '{{leftSem:toDisplayString()}}'; narrow it first.");
			return SemTypes:ANY;
		}
		if { leftSem:isQueue() } then {
			return resolveQueueMethodRef(expr: expr, queueSem: leftSem, memberName: fName);
		}
		local Boolean is wasReadOnly: leftSem:isReadOnly();
		local SemType is innerRecv: leftSem:unwrapReadOnly();
		if { innerRecv:isEmpty() || innerRecv:isAny() || innerRecv:isPrimitive() } then {
			return SemTypes:ANY;
		}
		local String is faBase: innerRecv:baseName();
		tc:hAccess:checkContainedTypeAccess(targetCls: tc:findClass(name: faBase), line: tc:currentLine);
		local String is fOwner: tc:findMemberOwnerClass(className: faBase, memberName: fName);
		if { fOwner != '' } then {
			tc:checkMemberVisibility(ownerClass: fOwner, member: tc:findAncestorMember(className: faBase, memberName: fName), memberName: fName);
		}
		local SemType is fSem: tc:lookupFieldSemType(recvSem: innerRecv, fieldName: fName);
		if { fSem:isEmpty() && tc:isRegisteredClassName(name: faBase) } then {
			if { tc:findHeldMember(className: faBase, memberName: fName):name != '' } then {
				tc:addError(line: tc:currentLine, msg: "Held member '{{faBase}}:{{fName}}' is class-scoped: reach it through the class name, not an instance.");
			} else {
				local SemType is mrSem: resolveMethodRef(
					expr: expr,
					recvSem: innerRecv,
					className: faBase,
					methodName: fName,
					isHeld: false,
					expected: expected
				);
				if { !mrSem:isEmpty() } then {
					return mrSem;
				}
				if { !tc:isSimpleEnumName(name: faBase) && !isBindingDeclaration(cls: tc:findClass(name: faBase)) } then {
					tc:addError(line: tc:currentLine, msg: tc:errText:errMemberNotDeclared(member: fName, targetType: faBase));
				}
			}
		}
		if { !fSem:isEmpty() && wasReadOnly } then {
			return tc:deepReadOnlySem(st: fSem);
		}
		return if({ !fSem:isEmpty() }, { fSem }, { SemTypes:ANY });
	}

	Function of SemType is inferIndexExpr(Expression is target, Expression is index){
		local SemType is rawLeft: inferExpressionType(expr: target);
		local Boolean is wasRO: rawLeft:isReadOnly();
		local SemType is leftSem: rawLeft:unwrapReadOnly();
		inferExpressionType(expr: index);
		if { leftSem:isArray() && leftSem:isGeneric() } then {
			local SemType is el: leftSem:elemType();
			return if({ wasRO }, { tc:deepReadOnlySem(st: el) }, { el });
		}
		if { leftSem:isMap() || leftSem:isTable() } then {
			local SemType is mvSem: if({ leftSem:isMap() }, { leftSem:mapValType() }, { leftSem:tableValType() });
			local SemType is outM: if({ !mvSem:isEmpty() }, { mvSem }, { SemTypes:STRING });
			return if({ wasRO }, { tc:deepReadOnlySem(st: outM) }, { outM });
		}
		return SemTypes:ANY;
	}

	Function of SemType is inferAnonFnExpr(Expression is expr, Type is returnType, [Parameter] is params, [Statement] is body, SemType is expSem){
		local CheckerScopeState is saved: tc:saveScopeState(cloneLocals: true, cloneLazy: tc:inLazyBlock);
		local Map of Int is savedMoved: tc:cloneMovedVars();
		local Map of Boolean is paramNames: Map();
		tc:currentAnonNode: expr;
		tc:checkingValueYield: false;

		if { !tc:inBranchClosure } then {
			if { !tc:inLoopArgClosure } then {
				tc:loopDepth: 0;
			}
			tc:inLoopArgClosure: false;
			local SemType is initRetSem: tc:semTypeFromAst(t: returnType);
			if { expSem:hasFunctionReturn() && (initRetSem:isEmpty() || initRetSem:isVoid()) } then {
				local SemType is expRet: expSem:functionReturn();
				tc:writeBackAstType(dst: returnType, src: expRet);
				initRetSem: expRet;
			}
			tc:currentMethodReturnSem: initRetSem;
		}
		tc:inBranchClosure: false;
		tc:inValueBranch: false;
		tc:inSyncScopeClosure: false;
		times params:length() { (Int is pi)
			local Parameter is p: params:get(index: pi);
			local SemType is pSem: tc:semTypeFromAst(t: p:paramType);
			tc:localVars:set(key: p:name, value: pSem);
			tc:localVarLoopDepth:set(key: p:name, value: tc:loopDepth);
			paramNames:set(key: p:name, value: true);
			if { tc:movedVars:has(key: p:name) } then {
				tc:movedVars:remove(key: p:name);
			}
			if { tc:inLazyBlock } then {
				tc:lazyLocalVars:set(key: p:name, value: true);
			}
		}
		local Boolean is allowTailValue: if({ saved:inBranchClosure }, {
			saved:inValueBranch
		}, {
			!saved:inLoopArgClosure && !saved:inSyncScopeClosure
		});
		local Int is bodyLen: body:length();
		times bodyLen { (Int is bodyIdx)
			local Statement is s: body:get(index: bodyIdx);
			tc:anonDepth: tc:anonDepth + 1;
			if { saved:inValueBranch && bodyIdx == bodyLen - 1 } then {
				tc:checkingValueYield: true;
			}
			tc:checkStatement(stmt: s, isTailValue: allowTailValue && bodyIdx == bodyLen - 1);
			tc:checkingValueYield: false;
			tc:anonDepth: tc:anonDepth - 1;
		}
		local Map of Int is postBodyMoved: tc:cloneMovedVars();
		tc:restoreScopeState(state: saved);
		local Map of Int is outerMoved: Map();
		postBodyMoved:keys():each(action: local Function(String is mk){
			if { tc:localVars:has(key: mk) && !paramNames:has(key: mk) } then {
				outerMoved:set(key: mk, value: postBodyMoved:get(key: mk, default: 0));
			}
		});
		paramNames:keys():each(action: local Function(String is pk){
			if { savedMoved:has(key: pk) } then {
				outerMoved:set(key: pk, value: savedMoved:get(key: pk, default: 0));
			}
		});
		tc:movedVars: outerMoved;
		if { !saved:inBranchClosure && !saved:inLoopArgClosure && !saved:inSyncScopeClosure } then {
			local ThreadingChecker is thc: (tc: tc);
			thc:markCapturedLocalsAliased(params: params, body: body);
			local Map of Boolean is sh: Map();
			times params:length() { (Int is pi) sh:set(key: params:get(index: pi):name, value: true); }
			thc:collectAssignedOuterLocals(stmts: body, shadowed: sh, out: tc:closureMutatedLocals);
		}
		local Int is lastIdx: body:length() - 1;
		if { lastIdx >= 0 } then {
			local Statement is lastStmt: body:get(index: lastIdx);
			match lastStmt when [
				Statement:Expr: local Function(Expression is exprStmt){
					local SemType is lastSem: exprStmt:getSemType();
					local SemType is curRetSem: tc:semTypeFromAst(t: returnType);
					if { curRetSem:isEmpty() || curRetSem:isVoid() } then {
						if { !lastSem:isEmpty() && !lastSem:isVoid() } then {
							tc:writeBackAstType(dst: returnType, src: lastSem);
						}
					} else {
						if { !lastSem:isEmpty() && !tc:isAssignableSem(targetSem: curRetSem, sourceSem: lastSem) } then {
							local String is msg: tc:errText:errClosureReturnType(actual: lastSem:toDisplayString(), expected: curRetSem:toDisplayString());
							tc:addError(line: tc:currentLine, msg: msg);
						}
					}
				},
				else: {}
			]
		}
		local SemType is anonRetSem: tc:semTypeFromAst(t: returnType);
		local SemType is retSem: if({ !anonRetSem:isEmpty() && !anonRetSem:isVoid() }, { anonRetSem }, { SemTypes:EMPTY });
		local [SemType] is fpSems: [];
		times params:length() { (Int is fpi)
			fpSems:push(item: tc:semTypeFromAst(t: params:get(index: fpi):paramType));
		}
		return SemTypes:fnSig(ret: retSem, fnParams: fpSems);
	}

	##
	## @param expr: AST expression node.
	## @param expected: Contextual [SemType] ([SemTypes:EMPTY] when none).
	## @return: Resolved [SemType].
	local Function of Expression is buildTargetCtorExpr(SemType is expected){
		local [String] is segs: expected:pathSegments();
		if { segs:length() > 1 } then {
			return Expression:Path(segments: segs);
		}
		return Expression:Ident(name: expected:baseName());
	}

	local Function of String is targetCtorTypeKey(SemType is expected){
		local [String] is segs: expected:pathSegments();
		if { segs:length() > 1 } then {
			local String is joined: segs:get(index: 0);
			range 1 segs:length() { (Int is si)
				joined: "{{joined}}:{{segs:get(index: si)}}";
			}
			return joined;
		}
		return expected:baseName();
	}

	Function of SemType is inferExpressionType(Expression is expr, SemType is expected: SemTypes:EMPTY){
		local Int is prevLine: tc:currentLine;
		local Int is prevCol: tc:currentCol;
		local Int is prevLen: tc:currentLength;
		tc:setExprSpan(expr: expr);
		local SemType is resSem: SemTypes:ANY;

		local Boolean is isUsingAs: false;
		match expr when [
			Expression:UsingAs: local Function(String is className, [NamedArg] is args){
				tc:addError(line: tc:currentLine, msg: 'Instance imports (as ClassName()) may only appear as entries of a using declaration (E1).');
				expr:setSemType(st: SemTypes:EMPTY);
				isUsingAs: true;
			}
		] default {}
		if { isUsingAs } then {
			tc:currentLine: prevLine;
			tc:currentCol: prevCol;
			tc:currentLength: prevLen;
			return SemTypes:EMPTY;
		}

		local Boolean is stampedDirect: false;
		local Boolean is wasImplicitCtor: false;
		match expr when [
			Expression:StringLit: local Function(String is value){
				resSem: SemTypes:STRING;
			},
			Expression:NumberLit: local Function(Int is value, String is text){
				resSem: SemTypes:INT;
			},
			Expression:FloatLit: local Function(String is text){
				resSem: SemTypes:FLOAT;
			},
			Expression:BoolLit: local Function(Boolean is value){
				resSem: SemTypes:BOOLEAN;
			},
			Expression:Ident: local Function(String is name){
				resSem: inferIdentExpr(name: name, expr: expr, expected: expected);
			},
			Expression:Path: local Function([String] is segs){
				resSem: inferPathExpr(expr: expr, segs: segs, expected: expected);
			},
			Expression:Binary: local Function(String is op, Expression is left, Expression is right){
				resSem: inferBinaryExpr(op: op, left: left, right: right, expected: expected);
			},
			Expression:Cast: local Function(Expression is inner, String is target, [Expression] is args){
				resSem: inferCastExpr(castExpr: expr, inner: inner, target: target, args: args);
			},
			Expression:Unary: local Function(String is op, Expression is operand){
				resSem: inferUnaryExpr(op: op, operand: operand);
			},
			Expression:ArrayLit: local Function([Expression] is items){
				local SemType is arrExp: if({ expected:isLocked() }, { expected:lockedInner() }, { expected });
				resSem: inferArrayLitExpr(items: items, expSem: arrExp);
			},
			Expression:MapLit: local Function([Expression] is keys, [Expression] is values){
				local SemType is mapExp: if({ expected:isLocked() }, { expected:lockedInner() }, { expected });
				resSem: inferMapLitExpr(keys: keys, values: values, expSem: mapExp);
			},
			Expression:FieldAccess: local Function(Expression is target, String is fName){
				resSem: inferFieldAccessExpr(expr: expr, target: target, fName: fName, expected: expected);
			},
			Expression:Index: local Function(Expression is target, Expression is index){
				resSem: inferIndexExpr(target: target, index: index);
			},
			Expression:AnonFn: local Function(Type is returnType, [Parameter] is params, [Statement] is body){
				resSem: inferAnonFnExpr(expr: expr, returnType: returnType, params: params, body: body, expSem: expected);
			},
			Expression:AnonClass: local Function(ClassInfo is anonCls, [NamedArg] is inputArgs){
				resSem: inferAnonClassExpr(expr: expr, anonCls: anonCls, inputArgs: inputArgs);
			},
			Expression:Call: local Function(CallData is call){
				if { call:isImplicitCtor } then {
					wasImplicitCtor: true;
					resSem: inferImplicitCtorCall(expr: expr, call: call, expected: expected);
					stampedDirect: true;
				} else {
					local SemType is callExp: if({ expected:isLocked() }, { expected:lockedInner() }, { expected:unwrapReadOnly() });
					resSem: tc:inferCall(expr: expr, call: call, expected: callExp);
					expr:setSemType(st: resSem);
					tc:checkCallArguments(callExpr: expr);
					stampedDirect: true;
				}
			},
			else: {
				resSem: SemTypes:ANY;
			}
		] default {}

		if { !stampedDirect } then {
			expr:setSemType(st: resSem);
		}

		if { !wasImplicitCtor && expr:parenthesized && !expected:isEmpty() && !expected:isAny() && !expected:isVoid() && !expected:isUnion()
			&& !expected:isFunction() && !tc:isPrimitive(t: expected:baseName()) && !tc:isAssignableSem(targetSem: expected, sourceSem: resSem) } then {
			resSem: wrapParenthesizedImplicitCtor(expr: expr, innerSem: resSem, expected: expected);
		}
		tc:currentLine: prevLine;
		tc:currentCol: prevCol;
		tc:currentLength: prevLen;
		return resSem;
	}

	local Function of SemType is wrapParenthesizedImplicitCtor(Expression is expr, SemType is innerSem, SemType is expected){
		expr:parenthesized: false;
		local CallData is synthCall: (
			target: buildTargetCtorExpr(expected: expected),
			name: 'init',
			args: [NamedArg(name: '', value: expr)]
		);
		synthCall:isImplicitCtor: true;
		local Expression is synthExpr: Expression:Call(call: synthCall);
		synthExpr:setLine(line: expr:line);
		local SemType is sSem: tc:inferCall(expr: synthExpr, call: synthCall, expected: expected);
		synthExpr:setSemType(st: sSem);
		tc:checkCallArguments(callExpr: synthExpr);
		expr:parenthesized: true;
		expr:implicitCtorType: targetCtorTypeKey(expected: expected);
		expr:implicitCtorOverload: synthCall:overloadIndex;
		expr:implicitCtorInnerSem: innerSem;
		expr:setSemType(st: sSem);
		return sSem;
	}

	local Function of SemType is inferAnonClassExpr(Expression is expr, ClassInfo is anonCls, [NamedArg] is inputArgs){
		local ThreadingChecker is thc: (tc: tc);
		times inputArgs:length() { (Int is ai)
			local NamedArg is ia: inputArgs:get(index: ai);
			local SemType is fieldSem: SemTypes:EMPTY;
			times anonCls:members:length() { (Int is mi)
				local Member is am: anonCls:members:get(index: mi);
				if { am:kind == MemberKind:FIELD && am:name == ia:name } then {
					fieldSem: tc:semTypeFromAst(t: am:memberType);
				}
			}
			if { !fieldSem:isEmpty() && !thc:isThreadSafeCaptureSem(st: fieldSem) } then {
				tc:addError(
					line: expr:line,
					msg: "Anonymous class input '{{ia:name}}' of type '{{fieldSem:toDisplayString()}}' must be thread-safe (use '<<T>>', '>>T<<', '|Scalar|', or an immutable value)."
				);
			}
			local SemType is argSem: inferExpressionType(expr: ia:value, expected: fieldSem);
			if { !fieldSem:isEmpty() && !tc:isAssignableSem(targetSem: fieldSem, sourceSem: argSem) } then {
				tc:addError(
					line: expr:line,
					msg: "Anonymous class input '{{ia:name}}': cannot assign '{{argSem:toDisplayString()}}' to '{{fieldSem:toDisplayString()}}'."
				);
			}
		}
		return SemTypes:named(name: anonCls:name);
	}

	local Function of SemType is inferImplicitCtorCall(Expression is expr, CallData is call, SemType is expected){
		if { expected:isLocked() } then {
			local SemType is lkInner: expected:lockedInner();
			if { call:args:length() == 1 } then {
				local SemType is argSem: tc:inferExpressionType(expr: call:args:get(index: 0):value, expected: lkInner);
				if { !tc:isAssignableSem(targetSem: lkInner, sourceSem: argSem) } then {
					tc:addError(line: tc:currentLine, msg: "Locked '||{{lkInner:toDisplayString()}}||' initializer expects '{{lkInner:toDisplayString()}}', found '{{argSem:toDisplayString()}}'.");
				}
			} else {
				tc:addError(line: tc:currentLine, msg: "Locked '||{{lkInner:toDisplayString()}}||' initializer requires 1 value argument.");
			}
			call:target: Expression:Ident(name: 'Locked');
			call:name: 'init';
			call:isBareCall: false;
			expr:setSemType(st: expected);
			return expected;
		}
		if { expected:isQueue() } then {
			local SemType is qElemSem: expected:queueElem();
			times call:args:length() { (Int is qai)
				local SemType is argSem: tc:inferExpressionType(expr: call:args:get(index: qai):value, expected: qElemSem);
				if { !tc:isAssignableSem(targetSem: qElemSem, sourceSem: argSem) } then {
					tc:addError(line: tc:currentLine, msg: "Queue '>>{{qElemSem:toDisplayString()}}<<' initializer expects '{{qElemSem:toDisplayString()}}', found '{{argSem:toDisplayString()}}'.");
				}
			}
			call:target: Expression:Ident(name: 'SyncQueue');
			call:name: 'init';
			call:isBareCall: false;
			expr:setSemType(st: expected);
			return expected;
		}
		if { expected:isEmpty() || expected:isAny() || expected:isVoid() || expected:isUnion() || expected:isFunction() || expected:isAtomic() } then {
			tc:addError(line: tc:currentLine, msg: "Shorthand initializer '(...)' requires a concrete target type.");
			expr:setSemType(st: SemTypes:ANY);
			return SemTypes:ANY;
		}
		local SemType is ctorExp: expected:unwrapReadOnly();
		call:target: buildTargetCtorExpr(expected: ctorExp);
		call:name: 'init';
		call:isBareCall: false;
		local SemType is resSem: tc:inferCall(expr: expr, call: call, expected: ctorExp);
		if { expected:isReadOnly() } then {
			resSem: SemTypes:readOnlyOf(inner: resSem);
		}
		expr:setSemType(st: resSem);
		tc:checkCallArguments(callExpr: expr);
		return resSem;
	}
}
