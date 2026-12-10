#! Package base:compiler:checker
#! Extracted TypeChecker subsystem: ExprTypeInferrer.

Class is ExprTypeInferrer{
	replace [String] is namespace: ['base', 'compiler', 'checker'];

	merge [[String]] is using: [
		['base', 'compiler', 'ast', [Type, SemType, Expression, CallData, Statement, Parameter, Member, MemberKind, ClassInfo, ClassBindings, NamedArg, ContractMethod, Primitive]],
		['base', 'compiler', 'checker', [TypeChecker, OverloadResolver, ThreadingChecker]],
		['base', 'compiler', 'checker', as SemTypes()],
		['base', 'struct', [Array, Map]],
		['base', 'iterator'],
		['base', 'sys', as Reflection()],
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
	Function is bindContainerCallbackParams(String is targetType, String is method, Expression is expr){
		local SemType is targetSem: tc:parseSemType(s: targetType);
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
			if { method == 'fold' && cd:args:length() >= 2 } then {
				local NamedArg is a0: cd:args:get(index: 0);
				local SemType is initSem: inferExpressionType(expr: a0:value);
				local NamedArg is a1: cd:args:get(index: 1);
				local Expression is av: a1:value;
				match av when [
					Expression:AnonFn: local Function(Type is returnType, [Parameter] is params, [Statement] is body){
						if { params:length() >= 1 } then {
							local Parameter is p0: params:get(index: 0);
							if { p0:paramType:name == Primitive:ANY:value() || p0:paramType:name == '' } then {
								p0:paramType: initSem:toAstType();
							}
						}
						if { params:length() >= 2 } then {
							local Parameter is p1: params:get(index: 1);
							if { p1:paramType:name == Primitive:ANY:value() || p1:paramType:name == '' } then {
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
								if { p:paramType:name == Primitive:ANY:value() || p:paramType:name == '' } then {
									p:paramType: cbElemSem:toAstType();
								}
							}
						},
						else: {}
					]
				}
			}
		} else {
			if { targetSem:isMap() && method == 'each' } then {
				local SemType is keySem: targetSem:mapKeyType();
				local SemType is valSem: targetSem:mapValType();
				local Type is keyNode: if({ !keySem:isEmpty() }, { keySem:toAstType() }, { Type(name: 'String') });
				local Type is valNode: if({ !valSem:isEmpty() }, { valSem:toAstType() }, { Type(name: Primitive:STRING:value()) });
				times cd:args:length() { (Int is ai)
					local Expression is av: cd:args:get(index: ai):value;
					match av when [
						Expression:AnonFn: local Function(Type is returnType, [Parameter] is params, [Statement] is body){
							if { params:length() >= 1 } then {
								local Parameter is p0: params:get(index: 0);
								if { p0:paramType:name == Primitive:ANY:value() || p0:paramType:name == '' } then {
									p0:paramType: keyNode:clone();
								}
							}
							if { params:length() >= 2 } then {
								local Parameter is p1: params:get(index: 1);
								if { p1:paramType:name == Primitive:ANY:value() || p1:paramType:name == '' } then {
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
		if { tc:localVars:has(key: name) } then {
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
			return SemTypes:named(name: tc:allEnumVariants:getString(key: name, default: Primitive:ANY:value()));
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

	Function of String is inferPathExpr([String] is segs, Expression is expr: Expression:Unknown, SemType is expected: SemTypes:EMPTY){
		local String is res: 'Any';
		if { segs:length() == 0 } then {
			return res;
		}
		local String is root: segs:get(index: 0);
		local String is rootType: '';
		# Held admission: the first segment after a class-name root resolved as a held field —
		# the path resolution loop below then consumes it via lookupHeldFieldType.
		local Boolean is heldAdmitted: false;
		local Boolean is chainResolved: false;
		match [
			{ root == tc:names:selfIdent() }: {
				if { tc:inHeldInit || tc:inHeldFunction } then {
					tc:addError(line: tc:currentLine, msg: 'A held member body has no instance: \':\' is not available.');
				}
				rootType: tc:currentClassName;
				if { segs:length() >= 2 && tc:unassignedFields:has(key: segs:get(index: 1)) } then {
					tc:addError(line: tc:currentLine, msg: "Field '{{segs:get(index: 1)}}' in class '{{tc:currentClassName}}' is read before being initialized.");
				}
				if { segs:length() >= 2 } then {
					local String is fName: segs:get(index: 1);
					if { tc:lookupFieldType(className: tc:currentClassName, fieldName: fName) != '' } then {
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
			},
			{ tc:localVars:has(key: root) }: {
				rootType: tc:localVars:get(key: root, default: SemTypes:EMPTY):toKey();
			},
			{ tc:fieldTypes:has(key: root) }: {
				if { tc:unassignedFields:has(key: root) } then {
					tc:addError(line: tc:currentLine, msg: "Field '{{root}}' in class '{{tc:currentClassName}}' is read before being initialized.");
				}
				rootType: tc:fieldTypes:get(key: root, default: SemTypes:EMPTY):toKey();
			},
			{ tc:isSimpleEnumName(name: root) }: {
				rootType: root;
			},
			{ tc:isRegisteredClassName(name: root) }: {
				rootType: root;
				if { segs:length() >= 2 } then {
					local String is nestedQ: resolveNestedClassChain(root: root, segs: segs);
					if { nestedQ != '' } then {
						rootType: nestedQ;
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
						if { !ctorSem:isEmpty() } then { return ctorSem:toKey(); }
						rootType: '';
					},
					{ segs:length() == 2 && tc:findHeldMethod(className: root, methodName: segs:get(index: 1)):name != '' }: {
						local SemType is hmSem: resolveMethodRef(
							expr: expr, recvSem: SemTypes:named(name: root),
							className: root, methodName: segs:get(index: 1), isHeld: true, expected: expected
						);
						if { !hmSem:isEmpty() } then { return hmSem:toKey(); }
						rootType: '';
					},
					{ segs:length() >= 2 }: {
						local String is seg1: segs:get(index: 1);
						local Member is resolver: tc:findHeldMethod(className: root, methodName: ContractMethod:RESOLVE_HELD:value());
						local Boolean is declaredInstance: tc:lookupFieldType(className: root, fieldName: seg1) != ''
							|| tc:lookupAnyMember(className: root, methodName: seg1):kind == MemberKind:METHOD;
						local Boolean is builtinRoot: tc:isPrimitive(t: root) || root == 'Array' || root == 'Map' || root == 'List'
							|| root == 'Str' || root == 'String' || root == 'SpecError' || root == 'Function' || root == 'LoopControl';
						if { !chainResolved && !tc:isSimpleEnumName(name: root) && !builtinRoot && (resolver:name == '' || declaredInstance) } then {
							tc:addError(line: tc:currentLine, msg: "Fields are not reachable through the class-name prefix '{{root}}'; only held members are (§2.3).");
							rootType: '';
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
							res: tc:formatTypeString(t: resolver:memberType);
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
			rootType: rootType,
			segs: segs,
			heldAdmitted: heldAdmitted,
			chainResolved: chainResolved,
			fallback: res,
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

	local Function of String is walkPathTail(
		Expression is expr,
		String is rootType,
		[String] is segs,
		Boolean is heldAdmitted,
		Boolean is chainResolved,
		String is fallback,
		SemType is expected
	){
		local String is currType: rootType;
		local Int is pIdx: 1;
		while { !chainResolved && currType != '' && pIdx < segs:length() } {
			local String is seg: segs:get(index: pIdx);
			local String is prevType: currType;
			local SemType is prevSem: tc:parseSemType(s: prevType);
			pIdx: pIdx + 1;
			if { prevSem:isUnion() } then {
				tc:addError(line: tc:currentLine, msg: "Cannot access member '{{seg}}' on union type '{{prevSem:toDisplayString()}}'; narrow it first.");
				return Primitive:ANY:value();
			}
			if { prevSem:isQueue() } then {
				if { pIdx == segs:length() && (seg == 'push' || seg == 'close') } then {
					expr:methodRefOwner: 'SyncQueue';
					expr:methodRefName: seg;
					expr:methodRefOverload: 0;
					expr:methodRefIsHeld: false;
					expr:methodRefBoundArity: if({ seg == 'push' }, { 1 }, { 0 });
					local [SemType] is qFnPs: if({ seg == 'push' }, { [prevSem:queueElem()] }, { [] });
					return SemTypes:fnSig(ret: SemTypes:VOID, fnParams: qFnPs):toKey();
				}
				tc:addError(line: tc:currentLine, msg: "Queue type '{{prevSem:toDisplayString()}}' has no field '{{seg}}'.");
				return Primitive:ANY:value();
			}
			local Boolean is wasRO: prevSem:isReadOnly();
			local String is lookupType: if({ wasRO }, { prevSem:unwrapReadOnly():toKey() }, { currType });
			if { !tc:isSimpleEnumName(name: lookupType) } then {
				currType: if({ heldAdmitted && pIdx == 2 }, {
					tc:lookupHeldFieldType(className: lookupType, fieldName: seg)
				}, {
					tc:lookupFieldType(className: lookupType, fieldName: seg)
				});
				if { currType != '' && wasRO } then {
					currType: tc:deepReadOnlySem(st: tc:parseSemType(s: currType)):toKey();
				}
				if { currType == '' && !(heldAdmitted && pIdx == 2) } then {
					local String is pBase: prevSem:baseName();
					if { pIdx == segs:length() && pBase != '' && pBase != Primitive:ANY:value() && tc:isRegisteredClassName(name: pBase)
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
							return mrSem:toKey();
						}
					}
					if { pBase != '' && pBase != Primitive:ANY:value() && tc:isRegisteredClassName(name: pBase)
						&& !isBindingDeclaration(cls: tc:findClass(name: pBase))
						&& tc:findHeldMember(className: pBase, memberName: seg):name == '' } then {
						tc:addError(line: tc:currentLine, msg: tc:errText:errMemberNotDeclared(member: seg, targetType: pBase));
					}
				}
			}
		}
		if { currType != '' } then { return currType; }
		if { segs:length() >= 2 && !heldAdmitted && rootType != '' && rootType != Primitive:ANY:value() } then {
			local String is rBase: rootType:split(delimiter: ':'):get(index: 0);
			local String is seg1: segs:get(index: 1);
			if { tc:isRegisteredClassName(name: rBase) && tc:findHeldMember(className: rBase, memberName: seg1):name != '' } then {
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

	Function of SemType is inferBinaryExpr(String is op, Expression is left, Expression is right, SemType is expected){
		local Boolean is passExpected: op != '.' && op != '==' && op != '!=' && op != 'is' && op != '<' && op != '<=' && op != '>' && op != '>=';
		local SemType is leftExp: if({ passExpected }, { expected }, { SemTypes:EMPTY });
		if { leftExp:isEmpty() && isIfCallExpr(e: left) } then {
			leftExp: SemTypes:ANY;
		}
		local SemType is leftSem: inferExpressionType(expr: left, expected: leftExp);
		local SemType is rightExp: if({ passExpected }, { expected }, { SemTypes:EMPTY });
		if { rightExp:isEmpty() && isIfCallExpr(e: right) } then {
			rightExp: if({ !leftSem:isEmpty() && !leftSem:isVoid() }, { leftSem }, { SemTypes:ANY });
		}
		local SemType is rightSem: inferExpressionType(expr: right, expected: rightExp);
		local SemType is res: SemTypes:INT;
		match op when [
			'.': {
				res: SemTypes:STRING;
			},
			['==', '!=', 'is', '<', '<=', '>', '>=']: {
				res: SemTypes:BOOLEAN;
				local Boolean is isRel: op == '<' || op == '<=' || op == '>' || op == '>=';
				local Boolean is leftStr: leftSem:isStringLike();
				local Boolean is rightStr: rightSem:isStringLike();
				if { isRel && (leftStr || rightStr) && !(leftStr && rightStr) } then {
					tc:addError(line: tc:currentLine, msg: "Relational operator '{{op}}' requires two String operands (got '{{leftSem:toKey()}}' and '{{rightSem:toKey()}}').");
				}
				if { op != 'is' && leftSem:isNumeric() && rightSem:isNumeric() && !leftSem:equals(other: rightSem) } then {
					tc:addError(line: tc:currentLine, msg: "Operator '{{op}}' cannot mix '{{leftSem:toKey()}}' and '{{rightSem:toKey()}}'; cast both operands to the same numeric type.");
				}
			},
			['&&', '||']: {
				res: SemTypes:BOOLEAN;
			},
			['+', '-', '*', '/', '%']: {
				if { leftSem:isNumeric() && rightSem:isNumeric() && !leftSem:equals(other: rightSem) } then {
					tc:addError(line: tc:currentLine, msg: "Operator '{{op}}' cannot mix '{{leftSem:toKey()}}' and '{{rightSem:toKey()}}'; cast both operands to the same numeric type.");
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
					local String is msg: tc:errText:errBitwiseOperandsInt(op: op, leftT: leftSem:toKey(), rightT: rightSem:toKey());
					tc:addError(line: tc:currentLine, msg: msg);
				} else {
					if { leftSem:isIntLike() && rightSem:isIntLike() && !leftSem:equals(other: rightSem) } then {
						tc:addError(line: tc:currentLine, msg: "Operator '{{op}}' cannot mix '{{leftSem:toKey()}}' and '{{rightSem:toKey()}}'; cast both operands to the same integer type.");
					}
				}
			},
			['<<', '>>']: {
				res: if({ leftSem:isIntLike() }, { leftSem }, { SemTypes:INT });
				if { (!leftSem:isEmpty() && !leftSem:isAny() && !leftSem:isIntLike()) ||
					(!rightSem:isEmpty() && !rightSem:isAny() && !rightSem:isIntLike()) } then {
					local String is msg: tc:errText:errBitwiseOperandsInt(op: op, leftT: leftSem:toKey(), rightT: rightSem:toKey());
					tc:addError(line: tc:currentLine, msg: msg);
				}
			},
			else: {
				res: SemTypes:INT;
			}
		]
		return res;
	}

	Function of String is inferCastExpr(Expression is inner, String is target, [Expression] is args){
		local SemType is innerSem: inferExpressionType(expr: inner);
		local String is src: if({ !innerSem:isEmpty() }, { innerSem:toKey() }, { Primitive:ANY:value() });
		local Boolean is isFormat: target == 'Hex' || target == 'Bin' || target == 'Oct';
		if { args:length() > 0 && !isFormat } then {
			tc:addError(line: tc:currentLine, msg: "Cast 'as {{target}}' takes no arguments.");
		}
		if { isFormat } then {
			if { args:length() > 1 } then {
				tc:addError(line: tc:currentLine, msg: "Cast 'as {{target}}' accepts at most one width argument.");
			}
			if { src != 'Any' && src != 'String' && src != 'Str' && src != Primitive:INT:value() } then {
				tc:addError(line: tc:currentLine, msg: "Cast 'as {{target}}' requires an Int or String operand (got '{{src}}').");
			}
			return if({ src == 'String' || src == 'Str' }, { Primitive:INT:value() }, { 'String' });
		}
		if { tc:isSimpleEnumName(name: target) } then {
			tc:addError(line: tc:currentLine, msg: "Cannot cast to enum '{{target}}'; construct a variant instead.");
			return target;
		}
		if { tc:castableMethod(srcType: src, target: target) != '' } then {
			return target;
		}
		if { tc:isPrimitive(t: target) && target != Primitive:ANY:value() } then {
			if { !tc:isCastable(src: src, target: target) } then {
				tc:addError(line: tc:currentLine, msg: "Cannot cast '{{src}}' to '{{target}}'.");
			}
			return target;
		}
		local String is castRoot: target;
		local Int is castOf: castRoot:indexOf(search: ' of ', default: -1);
		if { castOf > 0 } then {
			castRoot: castRoot:substring(start: 0, end: castOf);
		}
		local Boolean is knownCastCls: tc:isRegisteredClassName(name: target)
			|| tc:isRegisteredClassName(name: target:split(delimiter: ':'):get(index: 0))
			|| tc:isRegisteredClassName(name: castRoot);
		if { knownCastCls } then {
			local Boolean is related: src == Primitive:ANY:value()
				|| tc:isSubclassOf(subName: src, baseName: target)
				|| tc:isSubclassOf(subName: target, baseName: src)
				|| tc:isSubclassOf(subName: src, baseName: castRoot)
				|| tc:isSubclassOf(subName: castRoot, baseName: src);
			if { !related } then {
				tc:addError(line: tc:currentLine, msg: "Cannot cast '{{src}}' to unrelated class '{{target}}'.");
			}
			return target;
		}
		if { tc:strListHas(xs: tc:currentClassDef:typeParams, target: target) || tc:currentMethodTypeParams:has(key: target) } then {
			return target;
		}
		tc:addError(line: tc:currentLine, msg: "Unknown cast target '{{target}}'.");
		return 'Any';
	}

	Function of SemType is inferUnaryExpr(String is op, Expression is operand){
		local SemType is innerSem: inferExpressionType(expr: operand);
		if { op == '~' && !innerSem:isEmpty() && !innerSem:isAny() && !innerSem:isIntLike() } then {
			local String is msg: tc:errText:errBitwiseComplementInt(innerT: innerSem:toKey());
			tc:addError(line: tc:currentLine, msg: msg);
		}
		if { op == '++' || op == '--' || op == 'post++' || op == 'post--' } then {
			if { !innerSem:isEmpty() && !innerSem:isAny() && !innerSem:isIntLike() } then {
				local String is msg: tc:errText:errOperatorRequiresInt(op: op, innerT: innerSem:toKey());
				tc:addError(line: tc:currentLine, msg: msg);
			}
			if { tc:inLazyBlock && !tc:isLazyLocalTarget(expr: operand) } then {
				tc:addError(line: tc:currentLine, msg: "Cannot modify external state inside a 'lazy' initializer; 'lazy' blocks have read-only access to outer variables and fields.");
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
		local String is elemT: elemSem:toKey();
		local Array of String is itemTypes: Array();
		local [SemType] is itemSems: [];
		times items:length() { (Int is ii)
			local SemType is itemSem: inferExpressionType(expr: items:get(index: ii), expected: elemSem);
			if { itemSem:isVoid() } then {
				tc:addError(line: tc:currentLine, msg: 'List elements cannot be void.');
			} else {
				if { !itemSem:isEmpty() && !itemSem:isAny() } then {
					itemTypes:add(item: itemSem:toKey());
					itemSems:push(item: itemSem);
				}
			}
		}
		local String is unifiedElemType: if({ hasExpectedList && elemSem:isUnion() }, { elemT }, { tc:unifyArrayElementTypes(elemTypes: itemTypes) });
		if { hasExpectedList } then {
			if { !elemSem:isEmpty() && !elemSem:isAny() } then {
				times itemSems:length() { (Int is isi)
					local SemType is itemSem: itemSems:get(index: isi);
					local Boolean is elemOk: tc:isAssignableSem(targetSem: elemSem, sourceSem: itemSem);
					if { elemSem:isPrimitive() && !elemSem:isFunction() && itemSem:toKey() != elemT } then {
						elemOk: false;
					}
					if { !elemOk } then {
						tc:addError(line: tc:currentLine, msg: "Cannot assign 'List:{{itemSem:toKey()}}' to 'List:{{elemT}}'.");
					}
				}
			}
			if { elemSem:isEmpty() && unifiedElemType != '' } then {
				return SemTypes:listOf(elem: tc:parseSemType(s: unifiedElemType));
			}
			return expSem;
		}
		if { unifiedElemType != '' } then {
			return SemTypes:listOf(elem: tc:parseSemType(s: unifiedElemType));
		}
		return SemTypes:named(name: 'List');
	}

	Function of SemType is inferMapLitExpr([Expression] is keys, [Expression] is values, SemType is expSem){
		local SemType is unExp: expSem:unwrapReadOnly();
		if { unExp:isMap() } then {
			local SemType is keySem: unExp:mapKeyType();
			local SemType is valSem: unExp:mapValType();
			times keys:length() { (Int is ki)
				local SemType is kSem: inferExpressionType(expr: keys:get(index: ki), expected: keySem);
				if { !keySem:isEmpty() && !kSem:isEmpty() && !kSem:isAny() && !tc:isAssignableSem(targetSem: keySem, sourceSem: kSem) } then {
					local String is kDisplay: if({ !keySem:isEmpty() }, { keySem:toKey() }, { 'String' });
					tc:addError(line: tc:currentLine, msg: "Cannot assign '{{kSem:toKey()}}' key to 'Map:{{kDisplay}}:{{valSem:toKey()}}'.");
				}
			}
			times values:length() { (Int is vi)
				local SemType is vSem: inferExpressionType(expr: values:get(index: vi), expected: valSem);
				if { !valSem:isEmpty() && !vSem:isEmpty() && !vSem:isAny() && !tc:isAssignableSem(targetSem: valSem, sourceSem: vSem) } then {
					local String is kDisplay: if({ !keySem:isEmpty() }, { keySem:toKey() }, { 'String' });
					tc:addError(line: tc:currentLine, msg: "Cannot assign 'Map:{{kDisplay}}:{{vSem:toKey()}}' to 'Map:{{kDisplay}}:{{valSem:toKey()}}'.");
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
		return SemTypes:mapOf(key: firstKeySem, val: firstValSem);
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
			group:push(item: hm);
			ownerClsName: tc:findHeldMethodOwner(className: className, methodName: methodName);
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
		if { !tc:plugins:isEmpty() } then {
			local Int is errBefore: tc:errors:length();
			tc:plugins:checkInstantiate(cls: cls, site: 'ctor-ref', ctx: tc:pluginContext());
			if { tc:errors:length() > errBefore } then { return SemTypes:BARE_FN; }
		} else {
			if { cls:baseClass == 'Interface' } then {
				tc:addError(line: tc:currentLine, msg: "Cannot reference constructor 'init' on interface '{{className}}'.");
				return SemTypes:BARE_FN;
			}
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
			if { fName == 'push' || fName == 'close' } then {
				expr:methodRefOwner: 'SyncQueue';
				expr:methodRefName: fName;
				expr:methodRefOverload: 0;
				expr:methodRefIsHeld: false;
				expr:methodRefBoundArity: if({ fName == 'push' }, { 1 }, { 0 });
				local [SemType] is qFnPs: if({ fName == 'push' }, { [leftSem:queueElem()] }, { [] });
				return SemTypes:fnSig(ret: SemTypes:VOID, fnParams: qFnPs);
			}
			tc:addError(line: tc:currentLine, msg: "Queue type '{{leftSem:toDisplayString()}}' has no field '{{fName}}'.");
			return SemTypes:ANY;
		}
		local Boolean is wasReadOnly: leftSem:isReadOnly();
		local SemType is innerRecv: leftSem:unwrapReadOnly();
		if { innerRecv:isEmpty() || innerRecv:isAny() || innerRecv:isPrimitive() } then {
			return SemTypes:ANY;
		}
		local String is faBase: innerRecv:baseName();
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
		if { leftSem:isMap() } then {
			local SemType is mvSem: leftSem:mapValType();
			local SemType is outM: if({ !mvSem:isEmpty() }, { mvSem }, { SemTypes:STRING });
			return if({ wasRO }, { tc:deepReadOnlySem(st: outM) }, { outM });
		}
		return SemTypes:ANY;
	}

	Function of SemType is inferAnonFnExpr(Expression is expr, Type is returnType, [Parameter] is params, [Statement] is body, SemType is expSem){
		local Map of SemType is savedVars: Map();
		local Array of String is existingKeys: tc:localVars:keys();
		existingKeys:each(action: local Function(String is k){
			savedVars:set(key: k, value: tc:localVars:get(key: k, default: SemTypes:EMPTY));
		});
		local Map of String is savedLazyVars: Map();
		if { tc:inLazyBlock } then {
			local Array of String is lazyKeys: tc:lazyLocalVars:keys();
			lazyKeys:each(action: local Function(String is k){
				savedLazyVars:set(key: k, value: tc:lazyLocalVars:getString(key: k));
			});
		}
		local SemType is savedRet: tc:currentMethodReturnSem;
		local Expression is savedAnonNode: tc:currentAnonNode;
		tc:currentAnonNode: expr;
		local Boolean is savedYieldFlag: tc:checkingValueYield;
		tc:checkingValueYield: false;

		local Boolean is savedInBranch: tc:inBranchClosure;
		local Boolean is savedInValueBranch: tc:inValueBranch;
		if { !tc:inBranchClosure } then {
			local SemType is initRetSem: tc:semTypeFromAst(t: returnType);
			if { expSem:hasFunctionReturn() && (initRetSem:isEmpty() || initRetSem:isVoid()) } then {
				local SemType is expRet: expSem:functionReturn();
				returnType:name: expRet:toKey();
				returnType:params: [];
				returnType:fnParams: [];
				returnType:hasFnParams: false;
				initRetSem: expRet;
			}
			tc:currentMethodReturnSem: initRetSem;
		}
		tc:inBranchClosure: false;
		tc:inValueBranch: false;
		times params:length() { (Int is pi)
			local Parameter is p: params:get(index: pi);
			local SemType is pSem: tc:semTypeFromAst(t: p:paramType);
			tc:localVars:set(key: p:name, value: pSem);
			if { tc:inLazyBlock } then {
				tc:lazyLocalVars:set(key: p:name, value: pSem:toKey());
			}
		}
		local Int is bodyLen: body:length();
		times bodyLen { (Int is bodyIdx)
			local Statement is s: body:get(index: bodyIdx);
			tc:anonDepth: tc:anonDepth + 1;
			if { savedInValueBranch && bodyIdx == bodyLen - 1 } then {
				tc:checkingValueYield: true;
			}
			tc:checkStatement(stmt: s);
			tc:checkingValueYield: false;
			tc:anonDepth: tc:anonDepth - 1;
		}
		tc:inBranchClosure: savedInBranch;
		tc:inValueBranch: savedInValueBranch;

		tc:localVars: savedVars;
		if { tc:inLazyBlock } then {
			tc:lazyLocalVars: savedLazyVars;
		}
		tc:currentMethodReturnSem: savedRet;
		local Int is lastIdx: body:length() - 1;
		if { lastIdx >= 0 } then {
			local Statement is lastStmt: body:get(index: lastIdx);
			match lastStmt when [
				Statement:Expr: local Function(Expression is exprStmt){
					local SemType is lastSem: exprStmt:getSemType();
					local SemType is curRetSem: tc:semTypeFromAst(t: returnType);
					if { curRetSem:isEmpty() || curRetSem:isVoid() } then {
						if { !lastSem:isEmpty() && !lastSem:isVoid() } then {
							returnType:name: lastSem:toKey();
							returnType:params: [];
							returnType:fnParams: [];
							returnType:hasFnParams: false;
						}
					} else {
						if { !lastSem:isEmpty() && !tc:isAssignableSem(targetSem: curRetSem, sourceSem: lastSem) } then {
							local String is msg: tc:errText:errClosureReturnType(actual: lastSem:toKey(), expected: curRetSem:toKey());
							tc:addError(line: tc:currentLine, msg: msg);
						}
					}
				},
				else: {}
			]
		}
		tc:currentAnonNode: savedAnonNode;
		tc:checkingValueYield: savedYieldFlag;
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
				resSem: tc:parseSemType(s: inferPathExpr(expr: expr, segs: segs, expected: expected));
			},
			Expression:Binary: local Function(String is op, Expression is left, Expression is right){
				resSem: inferBinaryExpr(op: op, left: left, right: right, expected: expected);
			},
			Expression:Cast: local Function(Expression is inner, String is target, [Expression] is args){
				resSem: tc:parseSemType(s: inferCastExpr(inner: inner, target: target, args: args));
			},
			Expression:Unary: local Function(String is op, Expression is operand){
				resSem: inferUnaryExpr(op: op, operand: operand);
			},
			Expression:ArrayLit: local Function([Expression] is items){
				resSem: inferArrayLitExpr(items: items, expSem: expected);
			},
			Expression:MapLit: local Function([Expression] is keys, [Expression] is values){
				resSem: inferMapLitExpr(keys: keys, values: values, expSem: expected);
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
					if { !fieldSem:isEmpty() && !thc:isThreadSafeCaptureType(t: fieldSem:toKey()) } then {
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
				resSem: SemTypes:named(name: anonCls:name);
			},
			Expression:Call: local Function(CallData is call){
				if { call:isImplicitCtor } then {
					wasImplicitCtor: true;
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
						resSem: expected;
						expr:setSemType(st: resSem);
						stampedDirect: true;
					} else {
						if { expected:isEmpty() || expected:isAny() || expected:isVoid() || expected:isUnion() || expected:isFunction() || expected:isAtomic() } then {
							tc:addError(line: tc:currentLine, msg: "Shorthand initializer '(...)' requires a concrete target type.");
							resSem: SemTypes:ANY;
							expr:setSemType(st: resSem);
							stampedDirect: true;
						} else {
							local SemType is ctorExp: expected:unwrapReadOnly();
							call:target: buildTargetCtorExpr(expected: ctorExp);
							call:name: 'init';
							call:isBareCall: false;
							local String is icRes: tc:inferCall(expr: expr, call: call, expected: ctorExp:toKey());
							resSem: tc:parseSemType(s: icRes);
							if { expected:isReadOnly() } then {
								resSem: SemTypes:readOnlyOf(inner: resSem);
							}
							expr:setSemType(st: resSem);
							tc:checkCallArguments(callExpr: expr);
							stampedDirect: true;
						}
					}
				} else {
					local String is callRes: tc:inferCall(expr: expr, call: call, expected: expected:unwrapReadOnly():toKey());
					resSem: tc:parseSemType(s: callRes);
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
			local SemType is innerSem: resSem;
			expr:parenthesized: false;
			local CallData is synthCall: (
				target: buildTargetCtorExpr(expected: expected),
				name: 'init',
				args: [NamedArg(name: '', value: expr)]
			);
			synthCall:isImplicitCtor: true;
			local Expression is synthExpr: Expression:Call(call: synthCall);
			synthExpr:setLine(line: expr:line);
			local String is sRes: tc:inferCall(expr: synthExpr, call: synthCall, expected: expected:toKey());
			local SemType is sSem: tc:parseSemType(s: sRes);
			synthExpr:setSemType(st: sSem);
			tc:checkCallArguments(callExpr: synthExpr);
			expr:parenthesized: true;
			expr:implicitCtorType: targetCtorTypeKey(expected: expected);
			expr:implicitCtorOverload: synthCall:overloadIndex;
			expr:implicitCtorInnerSem: innerSem;
			expr:setSemType(st: sSem);
			return sSem;
		}
		return resSem;
	}
}
