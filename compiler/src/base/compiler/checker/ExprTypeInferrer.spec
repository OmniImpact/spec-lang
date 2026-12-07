#! Package base:compiler:checker
#! Extracted TypeChecker subsystem: ExprTypeInferrer.

Class is ExprTypeInferrer{
	replace [String] is namespace: ['base', 'compiler', 'checker'];

	merge [[String]] is using: [
		['base', 'compiler', 'ast', [Type, SemType, Expression, CallData, Statement, Parameter, Member, MemberKind, ClassInfo, ClassBindings, NamedArg, ContractMethod, Primitive]],
		['base', 'compiler', 'checker', [TypeChecker]],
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
		if({ targetSem:isArray() || targetSem:isList() }, {
			local SemType is eSem: targetSem:elemType();
			if({ !eSem:isEmpty() }, {
				cbElemSem: eSem;
			});
		});
		local [NamedArg] is emptyArgs: [];
		local CallData is cd: match(on: expr, when: [
			Expression:Call: local Function of CallData(CallData is call){ return call; },
			else: { CallData(target: Expression:Unknown, name: '', args: emptyArgs) }
		]);
		if({ !cbElemSem:isAny() && !cbElemSem:isEmpty() }, {
			if({ method == 'fold' && cd:args:length() >= 2 }, {
				local NamedArg is a0: cd:args:get(index: 0);
				local SemType is initSem: inferExpressionType(expr: a0:value);
				local NamedArg is a1: cd:args:get(index: 1);
				local Expression is av: a1:value;
				match(on: av, when: [
					Expression:AnonFn: local Function(Type is returnType, [Parameter] is params, [Statement] is body){
						if({ params:length() >= 1 }, {
							local Parameter is p0: params:get(index: 0);
							if({ p0:paramType:name == Primitive:ANY:value() || p0:paramType:name == '' }, {
								p0:paramType: initSem:toAstType();
							});
						});
						if({ params:length() >= 2 }, {
							local Parameter is p1: params:get(index: 1);
							if({ p1:paramType:name == Primitive:ANY:value() || p1:paramType:name == '' }, {
								p1:paramType: cbElemSem:toAstType();
							});
						});
					},
					else: {}
				]);
			}, {
				times(count: cd:args:length(), worker: local Function(Int is ai){
					local Expression is av: cd:args:get(index: ai):value;
					match(on: av, when: [
						Expression:AnonFn: local Function(Type is returnType, [Parameter] is params, [Statement] is body){
							times(count: params:length(), worker: local Function(Int is pi){
								local Parameter is p: params:get(index: pi);
								if({ p:paramType:name == Primitive:ANY:value() || p:paramType:name == '' }, {
									p:paramType: cbElemSem:toAstType();
								});
							});
						},
						else: {}
					]);
				});
			});
		}, {
			if({ targetSem:isMap() && method == 'each' }, {
				local SemType is keySem: targetSem:mapKeyType();
				local SemType is valSem: targetSem:mapValType();
				local Type is keyNode: if({ !keySem:isEmpty() }, { keySem:toAstType() }, { Type(name: 'String') });
				local Type is valNode: if({ !valSem:isEmpty() }, { valSem:toAstType() }, { Type(name: Primitive:STRING:value()) });
				times(count: cd:args:length(), worker: local Function(Int is ai){
					local Expression is av: cd:args:get(index: ai):value;
					match(on: av, when: [
						Expression:AnonFn: local Function(Type is returnType, [Parameter] is params, [Statement] is body){
							if({ params:length() >= 1 }, {
								local Parameter is p0: params:get(index: 0);
								if({ p0:paramType:name == Primitive:ANY:value() || p0:paramType:name == '' }, {
									p0:paramType: keyNode:clone();
								});
							});
							if({ params:length() >= 2 }, {
								local Parameter is p1: params:get(index: 1);
								if({ p1:paramType:name == Primitive:ANY:value() || p1:paramType:name == '' }, {
									p1:paramType: valNode:clone();
								});
							});
						},
						else: {}
					]);
				});
			});
		});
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
	Function of SemType is inferIdentExpr(String is name){
		if({ name == tc:names:selfIdent() }, {
			# A held member body has no instance
			# — except a function-variable call target: the closure
			# invocation never touches the instance.
			if({ (tc:inHeldInit || tc:inHeldFunction) && !tc:inHeldFnVarTarget }, {
				tc:addError(line: tc:currentLine, msg: 'A held member body has no instance: \':\' is not available.');
			});
			return tc:parseSemType(s: tc:currentClassName);
		});
		if({ tc:localVars:has(key: name) }, {
			return tc:localVars:get(key: name, default: SemTypes:ANY);
		});
		if({ tc:fieldTypes:has(key: name) }, {
			# A held initializer has no instance: instance fields
			# are not reachable from it.
			if({ tc:inHeldInit }, {
				tc:addError(line: tc:currentLine, msg: "A held initializer has no instance: field '{{name}}' is not reachable from it.");
			});
			if({ tc:unassignedFields:has(key: name) }, {
				tc:addError(line: tc:currentLine, msg: "Field '{{name}}' in class '{{tc:currentClassName}}' is read before being initialized.");
			});
			local String is owner: tc:findMemberOwnerClass(className: tc:currentClassName, memberName: name);
			if({ owner != '' }, {
				tc:checkMemberVisibility(ownerClass: owner, member: tc:findAncestorMember(className: tc:currentClassName, memberName: name), memberName: name);
			});
			return tc:fieldTypes:get(key: name, default: SemTypes:ANY);
		});
		if({ tc:allEnumVariants:has(key: name) }, {
			return tc:parseSemType(s: tc:allEnumVariants:getString(key: name, default: Primitive:ANY:value()));
		});
		if({ tc:registeredClasses:has(key: name) }, {
			return tc:parseSemType(s: name);
		});
		if({ tc:isPrimitive(t: name) }, {
			return SemTypes:named(name: name);
		});
		if({ name != '' }, {
			tc:addError(line: tc:currentLine, msg: "Undefined identifier '{{name}}'.");
		});
		return SemTypes:ANY;
	}

	Function of String is inferPathExpr([String] is segs){
		local String is res: 'Any';
		if({ segs:length() == 0 }, {
			return res;
		});
		local String is root: segs:get(index: 0);
		local String is rootType: '';
		# Held admission: the first segment after a class-name root resolved as a held field —
		# the path resolution loop below then consumes it via lookupHeldFieldType.
		local Boolean is heldAdmitted: false;
		local Boolean is chainResolved: false;
		match(when: [
			{ root == tc:names:selfIdent() }: {
				if({ tc:inHeldInit || tc:inHeldFunction }, {
					tc:addError(line: tc:currentLine, msg: 'A held member body has no instance: \':\' is not available.');
				});
				rootType: tc:currentClassName;
				if({ segs:length() >= 2 && tc:unassignedFields:has(key: segs:get(index: 1)) }, {
					tc:addError(line: tc:currentLine, msg: "Field '{{segs:get(index: 1)}}' in class '{{tc:currentClassName}}' is read before being initialized.");
				});
				if({ segs:length() >= 2 }, {
					local String is fName: segs:get(index: 1);
					if({ tc:lookupFieldType(className: tc:currentClassName, fieldName: fName) != '' }, {
						local String is fOwner: tc:findMemberOwnerClass(className: tc:currentClassName, memberName: fName);
						if({ fOwner != '' }, {
							tc:checkMemberVisibility(ownerClass: fOwner, member: tc:findAncestorMember(className: tc:currentClassName, memberName: fName), memberName: fName);
						});
					}, {
						if({ tc:findHeldMember(className: tc:currentClassName, memberName: fName):name != '' }, {
							tc:addError(line: tc:currentLine, msg: "Held member '{{tc:currentClassName}}:{{fName}}' is class-scoped: reach it through the class name, not an instance.");
						});
					});
				});
			},
			{ tc:localVars:has(key: root) }: {
				rootType: tc:localVars:get(key: root, default: SemTypes:EMPTY):toKey();
			},
			{ tc:fieldTypes:has(key: root) }: {
				if({ tc:unassignedFields:has(key: root) }, {
					tc:addError(line: tc:currentLine, msg: "Field '{{root}}' in class '{{tc:currentClassName}}' is read before being initialized.");
				});
				rootType: tc:fieldTypes:get(key: root, default: SemTypes:EMPTY):toKey();
			},
			{ tc:allEnumNames:has(key: root) }: {
				rootType: root;
			},
			{ tc:registeredClasses:has(key: root) }: {
				rootType: root;
				if({ segs:length() >= 2 }, {
					local String is nestedQ: resolveNestedClassChain(root: root, segs: segs);
					if({ nestedQ != '' }, {
						rootType: nestedQ;
						chainResolved: true;
					});
				});
				local Member is heldM: Member(kind: MemberKind:FIELD);
				if({ segs:length() >= 2 && !chainResolved }, {
					heldM: tc:findHeldMember(className: root, memberName: segs:get(index: 1));
				});
				match(when: [
					{ heldM:name != '' && heldM:kind == MemberKind:FIELD }: {
						local String is heldOwner: tc:findHeldOwnerClass(className: root, memberName: heldM:name);
						if({ tc:inHeldInit && heldOwner == tc:currentClassName }, {
							tc:addError(line: tc:currentLine, msg: "Held initializer of '{{tc:currentClassName}}' cannot reference held member '{{root}}:{{heldM:name}}' of the same class; the once-guards would deadlock.");
						});
						tc:checkMemberVisibility(ownerClass: heldOwner, member: heldM, memberName: heldM:name);
						heldAdmitted: true;
					},
					{ segs:length() >= 2 && tc:findHeldMethod(className: root, methodName: segs:get(index: 1)):name != '' }: {
						tc:addError(line: tc:currentLine, msg: "Held function '{{root}}:{{segs:get(index: 1)}}' must be called; bare references to held functions are not supported (the call form is {{root}}:{{segs:get(index: 1)}}(...)).");
						rootType: '';
					},
					{ segs:length() >= 2 }: {
						local String is seg1: segs:get(index: 1);
						local Member is resolver: tc:findHeldMethod(className: root, methodName: ContractMethod:RESOLVE_HELD:value());
						local Boolean is declaredInstance: tc:lookupFieldType(className: root, fieldName: seg1) != ''
							|| tc:lookupAnyMember(className: root, methodName: seg1):kind == MemberKind:METHOD;
						local Boolean is builtinRoot: tc:isPrimitive(t: root) || root == 'Array' || root == 'Map' || root == 'List'
							|| root == 'Str' || root == 'String' || root == 'SpecError' || root == 'Function' || root == 'LoopControl';
						if({ !chainResolved && !tc:allEnumNames:has(key: root) && !builtinRoot && (resolver:name == '' || declaredInstance) }, {
							tc:addError(line: tc:currentLine, msg: "Fields are not reachable through the class-name prefix '{{root}}'; only held members are (§2.3).");
							rootType: '';
						}, { if({ resolver:name != '' && !declaredInstance }, {
							if({ tc:inHeldFunction && tc:currentMethodName == ContractMethod:RESOLVE_HELD:value() && root == tc:currentClassName }, {
								tc:addError(
									line: tc:currentLine,
									msg: "The resolution hook cannot resolve through its own class prefix ('{{root}}:{{seg1}}'); declare the member, or return it from the resolver directly."
								);
							});
							tc:checkMemberVisibility(
								ownerClass: tc:findHeldMethodOwner(className: root, methodName: ContractMethod:RESOLVE_HELD:value()),
								member: resolver,
								memberName: ContractMethod:RESOLVE_HELD:value()
							);
							res: tc:formatTypeString(t: resolver:memberType);
							heldAdmitted: true;
						}); });
					},
					else: {}
				]);
			},
			else: {}
		]);
		return walkPathTail(rootType: rootType, segs: segs, heldAdmitted: heldAdmitted, chainResolved: chainResolved, fallback: res);
	}

	local Function of String is resolveNestedClassChain(String is root, [String] is segs){
		local ClassInfo is chainCls: tc:findClass(name: root);
		local Boolean is chainOk: chainCls:name != '';
		local Int is chainIdx: 1;
		while({ chainOk && chainIdx < segs:length() }, {
			local String is nextType: '';
			times(count: chainCls:members:length(), worker: local Function(Int is mi){
				local Member is m: chainCls:members:get(index: mi);
				if({ m:kind == MemberKind:CLASS && m:nestedClass:name == segs:get(index: chainIdx) }, {
					nextType: "{{chainCls:qualifiedName()}}:{{segs:get(index: chainIdx)}}";
				});
			});
			if({ nextType != '' }, {
				chainCls: tc:findClass(name: nextType);
				if({ chainCls:name == '' }, { chainOk: false; });
				chainIdx: chainIdx + 1;
			}, {
				chainOk: false;
			});
		});
		if({ chainOk && chainIdx == segs:length() }, {
			return chainCls:qualifiedName();
		});
		return '';
	}

	local Function of String is walkPathTail(
		String is rootType, [String] is segs, Boolean is heldAdmitted, Boolean is chainResolved, String is fallback
	){
		local String is currType: rootType;
		local Int is pIdx: 1;
		while({ !chainResolved && currType != '' && pIdx < segs:length() }, {
			local String is seg: segs:get(index: pIdx);
			local String is prevType: currType;
			pIdx: pIdx + 1;
			if({ !tc:allEnumNames:has(key: currType) }, {
				currType: if({ heldAdmitted && pIdx == 2 }, {
					tc:lookupHeldFieldType(className: currType, fieldName: seg)
				}, {
					tc:lookupFieldType(className: currType, fieldName: seg)
				});
				if({ currType == '' && !(heldAdmitted && pIdx == 2) }, {
					local String is pBase: prevType:split(delimiter: ':'):get(index: 0);
					if({ pBase != '' && pBase != Primitive:ANY:value() && tc:registeredClasses:has(key: pBase)
						&& !isBindingDeclaration(cls: tc:findClass(name: pBase))
						&& tc:findHeldMember(className: pBase, memberName: seg):name == '' }, {
						tc:addError(line: tc:currentLine, msg: tc:errText:errMemberNotDeclared(member: seg, targetType: pBase));
					});
				});
			});
		});
		if({ currType != '' }, { return currType; });
		if({ segs:length() >= 2 && !heldAdmitted && rootType != '' && rootType != Primitive:ANY:value() }, {
			local String is rBase: rootType:split(delimiter: ':'):get(index: 0);
			local String is seg1: segs:get(index: 1);
			if({ tc:registeredClasses:has(key: rBase) && tc:findHeldMember(className: rBase, memberName: seg1):name != '' }, {
				tc:addError(line: tc:currentLine, msg: "Held member '{{rBase}}:{{seg1}}' is class-scoped: reach it through the class name, not an instance.");
			});
		});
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
		local SemType is leftExp: expected;
		if({ leftExp:isEmpty() && isIfCallExpr(e: left) }, {
			leftExp: SemTypes:ANY;
		});
		local SemType is leftSem: inferExpressionType(expr: left, expected: leftExp);
		local SemType is rightExp: expected;
		if({ rightExp:isEmpty() && isIfCallExpr(e: right) }, {
			rightExp: if({ !leftSem:isEmpty() && !leftSem:isVoid() }, { leftSem }, { SemTypes:ANY });
		});
		local SemType is rightSem: inferExpressionType(expr: right, expected: rightExp);
		local SemType is res: SemTypes:INT;
		match(on: op, when: [
			'.': {
				res: SemTypes:STRING;
			},
			['==', '!=', 'is', '<', '<=', '>', '>=']: {
				res: SemTypes:BOOLEAN;
				local Boolean is isRel: op == '<' || op == '<=' || op == '>' || op == '>=';
				local Boolean is leftStr: leftSem:isStringLike();
				local Boolean is rightStr: rightSem:isStringLike();
				if({ isRel && (leftStr || rightStr) && !(leftStr && rightStr) }, {
					tc:addError(line: tc:currentLine, msg: "Relational operator '{{op}}' requires two String operands (got '{{leftSem:toKey()}}' and '{{rightSem:toKey()}}').");
				});
				if({ op != 'is' && leftSem:isNumeric() && rightSem:isNumeric() && !leftSem:equals(other: rightSem) }, {
					tc:addError(line: tc:currentLine, msg: "Operator '{{op}}' cannot mix '{{leftSem:toKey()}}' and '{{rightSem:toKey()}}'; cast both operands to the same numeric type.");
				});
			},
			['&&', '||']: {
				res: SemTypes:BOOLEAN;
			},
			['+', '-', '*', '/', '%']: {
				if({ leftSem:isNumeric() && rightSem:isNumeric() && !leftSem:equals(other: rightSem) }, {
					tc:addError(line: tc:currentLine, msg: "Operator '{{op}}' cannot mix '{{leftSem:toKey()}}' and '{{rightSem:toKey()}}'; cast both operands to the same numeric type.");
				});
				if({ leftSem:isNumeric() }, {
					res: leftSem;
				}, {
					if({ rightSem:isNumeric() }, {
						res: rightSem;
					}, {
						res: SemTypes:INT;
					});
				});
			},
			['&', '|', '^']: {
				res: if({ leftSem:isIntLike() }, { leftSem }, { if({ rightSem:isIntLike() }, { rightSem }, { SemTypes:INT }) });
				if({ (!leftSem:isEmpty() && !leftSem:isAny() && !leftSem:isIntLike()) ||
					(!rightSem:isEmpty() && !rightSem:isAny() && !rightSem:isIntLike()) }, {
					local String is msg: tc:errText:errBitwiseOperandsInt(op: op, leftT: leftSem:toKey(), rightT: rightSem:toKey());
					tc:addError(line: tc:currentLine, msg: msg);
				}, {
					if({ leftSem:isIntLike() && rightSem:isIntLike() && !leftSem:equals(other: rightSem) }, {
						tc:addError(line: tc:currentLine, msg: "Operator '{{op}}' cannot mix '{{leftSem:toKey()}}' and '{{rightSem:toKey()}}'; cast both operands to the same integer type.");
					});
				});
			},
			['<<', '>>']: {
				res: if({ leftSem:isIntLike() }, { leftSem }, { SemTypes:INT });
				if({ (!leftSem:isEmpty() && !leftSem:isAny() && !leftSem:isIntLike()) ||
					(!rightSem:isEmpty() && !rightSem:isAny() && !rightSem:isIntLike()) }, {
					local String is msg: tc:errText:errBitwiseOperandsInt(op: op, leftT: leftSem:toKey(), rightT: rightSem:toKey());
					tc:addError(line: tc:currentLine, msg: msg);
				});
			},
			else: {
				res: SemTypes:INT;
			}
		]);
		return res;
	}

	Function of String is inferCastExpr(Expression is inner, String is target, [Expression] is args){
		local SemType is innerSem: inferExpressionType(expr: inner);
		local String is src: if({ !innerSem:isEmpty() }, { innerSem:toKey() }, { Primitive:ANY:value() });
		local Boolean is isFormat: target == 'Hex' || target == 'Bin' || target == 'Oct';
		if({ args:length() > 0 && !isFormat }, {
			tc:addError(line: tc:currentLine, msg: "Cast 'as {{target}}' takes no arguments.");
		});
		if({ isFormat }, {
			if({ args:length() > 1 }, {
				tc:addError(line: tc:currentLine, msg: "Cast 'as {{target}}' accepts at most one width argument.");
			});
			if({ src != 'Any' && src != 'String' && src != 'Str' && src != Primitive:INT:value() }, {
				tc:addError(line: tc:currentLine, msg: "Cast 'as {{target}}' requires an Int or String operand (got '{{src}}').");
			});
			return if({ src == 'String' || src == 'Str' }, { Primitive:INT:value() }, { 'String' });
		});
		if({ tc:allEnumNames:has(key: target) }, {
			tc:addError(line: tc:currentLine, msg: "Cannot cast to enum '{{target}}'; construct a variant instead.");
			return target;
		});
		if({ tc:castableMethod(srcType: src, target: target) != '' }, {
			return target;
		});
		if({ tc:isPrimitive(t: target) && target != Primitive:ANY:value() }, {
			if({ !tc:isCastable(src: src, target: target) }, {
				tc:addError(line: tc:currentLine, msg: "Cannot cast '{{src}}' to '{{target}}'.");
			});
			return target;
		});
		local String is castRoot: target;
		local Int is castOf: castRoot:indexOf(search: ' of ', default: -1);
		if({ castOf > 0 }, {
			castRoot: castRoot:substring(start: 0, end: castOf);
		});
		local Boolean is knownCastCls: tc:registeredClasses:has(key: target)
			|| tc:registeredClasses:has(key: target:split(delimiter: ':'):get(index: 0))
			|| tc:registeredClasses:has(key: castRoot);
		if({ knownCastCls }, {
			local Boolean is related: src == Primitive:ANY:value()
				|| tc:isSubclassOf(subName: src, baseName: target)
				|| tc:isSubclassOf(subName: target, baseName: src)
				|| tc:isSubclassOf(subName: src, baseName: castRoot)
				|| tc:isSubclassOf(subName: castRoot, baseName: src);
			if({ !related }, {
				tc:addError(line: tc:currentLine, msg: "Cannot cast '{{src}}' to unrelated class '{{target}}'.");
			});
			return target;
		});
		if({ tc:strListHas(xs: tc:currentClassDef:typeParams, target: target) || tc:currentMethodTypeParams:has(key: target) }, {
			return target;
		});
		tc:addError(line: tc:currentLine, msg: "Unknown cast target '{{target}}'.");
		return 'Any';
	}

	Function of SemType is inferUnaryExpr(String is op, Expression is operand){
		local SemType is innerSem: inferExpressionType(expr: operand);
		if({ op == '~' && !innerSem:isEmpty() && !innerSem:isAny() && !innerSem:isIntLike() }, {
			local String is msg: tc:errText:errBitwiseComplementInt(innerT: innerSem:toKey());
			tc:addError(line: tc:currentLine, msg: msg);
		});
		if({ op == '++' || op == '--' || op == 'post++' || op == 'post--' }, {
			if({ !innerSem:isEmpty() && !innerSem:isAny() && !innerSem:isIntLike() }, {
				local String is msg: tc:errText:errOperatorRequiresInt(op: op, innerT: innerSem:toKey());
				tc:addError(line: tc:currentLine, msg: msg);
			});
			if({ tc:inLazyBlock && !tc:isLazyLocalTarget(expr: operand) }, {
				tc:addError(line: tc:currentLine, msg: "Cannot modify external state inside a 'lazy' initializer; 'lazy' blocks have read-only access to outer variables and fields.");
			});
		});
		if({ op == '!' }, {
			return SemTypes:BOOLEAN;
		});
		return innerSem;
	}

	Function of String is inferArrayLitExpr([Expression] is items, SemType is expSem){
		local Boolean is hasExpectedList: expSem:isList();
		local SemType is elemSem: if({ hasExpectedList }, { expSem:elemType() }, { SemTypes:EMPTY });
		local String is elemT: elemSem:toKey();
		local Array of String is itemTypes: Array();
		times(count: items:length(), worker: local Function(Int is ii){
			local SemType is itemSem: inferExpressionType(expr: items:get(index: ii), expected: elemSem);
			if({ itemSem:isVoid() }, {
				tc:addError(line: tc:currentLine, msg: 'List elements cannot be void.');
			}, {
				if({ !itemSem:isEmpty() && !itemSem:isAny() }, {
					itemTypes:add(item: itemSem:toKey());
				});
			});
		});
		local String is unifiedElemType: if({ hasExpectedList && elemSem:isUnion() }, { elemT }, { tc:unifyArrayElementTypes(elemTypes: itemTypes) });
		if({ hasExpectedList }, {
			if({ elemT != '' && elemT != Primitive:ANY:value() }, {
				itemTypes:each(action: local Function(String is itemT){
					local Boolean is elemOk: tc:isAssignable(target: elemT, source: itemT);
					if({ elemSem:isPrimitive() && !elemSem:isFunction() && itemT != elemT }, {
						elemOk: false;
					});
					if({ !elemOk }, {
						tc:addError(line: tc:currentLine, msg: "Cannot assign 'List:{{itemT}}' to 'List:{{elemT}}'.");
					});
				});
			});
			if({ elemSem:isEmpty() && unifiedElemType != '' }, {
				return ('List:' . unifiedElemType):intern();
			});
			return expSem:toKey();
		});
		if({ unifiedElemType != '' }, {
			return ('List:' . unifiedElemType):intern();
		});
		return 'List';
	}

	Function of SemType is inferMapLitExpr([Expression] is keys, [Expression] is values, SemType is expSem){
		if({ expSem:isMap() }, {
			local SemType is keySem: expSem:mapKeyType();
			local SemType is valSem: expSem:mapValType();
			times(count: keys:length(), worker: local Function(Int is ki){
				local SemType is kSem: inferExpressionType(expr: keys:get(index: ki));
				if({ !keySem:isEmpty() && !kSem:isEmpty() && !kSem:isAny() && !tc:isAssignableSem(targetSem: keySem, sourceSem: kSem) }, {
					local String is kDisplay: if({ !keySem:isEmpty() }, { keySem:toKey() }, { 'String' });
					tc:addError(line: tc:currentLine, msg: "Cannot assign '{{kSem:toKey()}}' key to 'Map:{{kDisplay}}:{{valSem:toKey()}}'.");
				});
			});
			times(count: values:length(), worker: local Function(Int is vi){
				local SemType is vSem: inferExpressionType(expr: values:get(index: vi));
				if({ !valSem:isEmpty() && !vSem:isEmpty() && !vSem:isAny() && !tc:isAssignableSem(targetSem: valSem, sourceSem: vSem) }, {
					local String is kDisplay: if({ !keySem:isEmpty() }, { keySem:toKey() }, { 'String' });
					tc:addError(line: tc:currentLine, msg: "Cannot assign 'Map:{{kDisplay}}:{{vSem:toKey()}}' to 'Map:{{kDisplay}}:{{valSem:toKey()}}'.");
				});
			});
			return expSem;
		});
		local SemType is firstKeySem: SemTypes:EMPTY;
		local SemType is firstValSem: SemTypes:EMPTY;
		times(count: keys:length(), worker: local Function(Int is ki){
			local SemType is kSem: inferExpressionType(expr: keys:get(index: ki));
			if({ firstKeySem:isEmpty() && !kSem:isEmpty() && !kSem:isAny() }, {
				firstKeySem: kSem;
			});
		});
		times(count: values:length(), worker: local Function(Int is vi){
			local SemType is vSem: inferExpressionType(expr: values:get(index: vi));
			if({ firstValSem:isEmpty() && !vSem:isEmpty() && !vSem:isAny() }, {
				firstValSem: vSem;
			});
		});
		return SemTypes:mapOf(key: firstKeySem, val: firstValSem);
	}

	Function of SemType is inferFieldAccessExpr(Expression is target, String is fName){
		local SemType is leftSem: inferExpressionType(expr: target);
		if({ leftSem:isEmpty() || leftSem:isAny() || leftSem:isPrimitive() }, {
			return SemTypes:ANY;
		});
		local String is faBase: leftSem:baseName();
		local String is fOwner: tc:findMemberOwnerClass(className: faBase, memberName: fName);
		if({ fOwner != '' }, {
			tc:checkMemberVisibility(ownerClass: fOwner, member: tc:findAncestorMember(className: faBase, memberName: fName), memberName: fName);
		});
		local SemType is fSem: tc:lookupFieldSemType(recvSem: leftSem, fieldName: fName);
		if({ fSem:isEmpty() && tc:registeredClasses:has(key: faBase) }, {
			if({ tc:findHeldMember(className: faBase, memberName: fName):name != '' }, {
				tc:addError(line: tc:currentLine, msg: "Held member '{{faBase}}:{{fName}}' is class-scoped: reach it through the class name, not an instance.");
			}, {
				if({ !tc:allEnumNames:has(key: faBase) && !isBindingDeclaration(cls: tc:findClass(name: faBase)) }, {
					tc:addError(line: tc:currentLine, msg: tc:errText:errMemberNotDeclared(member: fName, targetType: faBase));
				});
			});
		});
		return if({ !fSem:isEmpty() }, { fSem }, { SemTypes:ANY });
	}

	Function of SemType is inferIndexExpr(Expression is target, Expression is index){
		local SemType is leftSem: inferExpressionType(expr: target);
		inferExpressionType(expr: index);
		if({ leftSem:isArray() && leftSem:isGeneric() }, {
			return leftSem:elemType();
		});
		if({ leftSem:isMap() }, {
			local SemType is mvSem: leftSem:mapValType();
			return if({ !mvSem:isEmpty() }, { mvSem }, { SemTypes:STRING });
		});
		return SemTypes:ANY;
	}

	Function of String is inferAnonFnExpr(Expression is expr, Type is returnType, [Parameter] is params, [Statement] is body, String is expected){
		local Map of String to SemType is savedVars: Map();
		local Array of String is existingKeys: tc:localVars:keys();
		existingKeys:each(action: local Function(String is k){
			savedVars:set(key: k, value: tc:localVars:get(key: k, default: SemTypes:EMPTY));
		});
		local Map of String to String is savedLazyVars: Map();
		if({ tc:inLazyBlock }, {
			local Array of String is lazyKeys: tc:lazyLocalVars:keys();
			lazyKeys:each(action: local Function(String is k){
				savedLazyVars:set(key: k, value: tc:lazyLocalVars:getString(key: k));
			});
		});
		local String is savedRet: tc:currentMethodReturnType;
		local Expression is savedAnonNode: tc:currentAnonNode;
		tc:currentAnonNode: expr;
		local Boolean is savedYieldFlag: tc:checkingValueYield;
		tc:checkingValueYield: false;

		local Boolean is savedInBranch: tc:inBranchClosure;
		local Boolean is savedInValueBranch: tc:inValueBranch;
		if({ !tc:inBranchClosure }, {
			local SemType is expSem: tc:parseSemType(s: expected);
			if({ expSem:hasFunctionReturn() && tc:isVoid(t: tc:resolveReturnType(t: returnType)) }, {
				returnType:name: expSem:functionReturn():toKey();
				returnType:params: [];
			});
			tc:currentMethodReturnType: tc:resolveReturnType(t: returnType);
		});
		tc:inBranchClosure: false;
		tc:inValueBranch: false;
		times(count: params:length(), worker: local Function(Int is pi){
			local Parameter is p: params:get(index: pi);
			local SemType is pSem: tc:semTypeFromAst(t: p:paramType);
			tc:localVars:set(key: p:name, value: pSem);
			if({ tc:inLazyBlock }, {
				tc:lazyLocalVars:set(key: p:name, value: pSem:toKey());
			});
		});
		local Int is bodyLen: body:length();
		times(count: bodyLen, worker: local Function(Int is bodyIdx){
			local Statement is s: body:get(index: bodyIdx);
			tc:anonDepth: tc:anonDepth + 1;
			if({ savedInValueBranch && bodyIdx == bodyLen - 1 }, {
				tc:checkingValueYield: true;
			});
			tc:checkStatement(stmt: s);
			tc:checkingValueYield: false;
			tc:anonDepth: tc:anonDepth - 1;
		});
		tc:inBranchClosure: savedInBranch;
		tc:inValueBranch: savedInValueBranch;

		tc:localVars: savedVars;
		if({ tc:inLazyBlock }, {
			tc:lazyLocalVars: savedLazyVars;
		});
		tc:currentMethodReturnType: savedRet;
		local Int is lastIdx: body:length() - 1;
		if({ lastIdx >= 0 }, {
			local Statement is lastStmt: body:get(index: lastIdx);
			match(on: lastStmt, when: [
				Statement:Expr: local Function(Expression is exprStmt){
					local String is lastT: exprStmt:getSemType():toKey();
					local String is curRetT: tc:resolveReturnType(t: returnType);
					if({ tc:isVoid(t: curRetT) }, {
						if({ lastT != '' && !tc:isVoid(t: lastT) }, {
							returnType:name: lastT;
							returnType:params: [];
						});
					}, {
						if({ lastT != '' && !tc:isAssignable(target: curRetT, source: lastT) }, {
							local String is msg: tc:errText:errClosureReturnType(actual: lastT, expected: curRetT);
							tc:addError(line: tc:currentLine, msg: msg);
						});
					});
				},
				else: {}
			]);
		});
		tc:currentAnonNode: savedAnonNode;
		tc:checkingValueYield: savedYieldFlag;
		local String is anonRetStr: tc:resolveReturnType(t: returnType);
		if({ anonRetStr != '' && !tc:isVoid(t: anonRetStr) }, {
			return "Function:{{anonRetStr}}";
		});
		return 'Function';
	}

	##
	## @param expr: AST expression node.
	## @param expected: Contextual [SemType] ([SemTypes:EMPTY] when none).
	## @return: Resolved [SemType].
	Function of SemType is inferExpressionType(Expression is expr, SemType is expected: SemTypes:EMPTY){
		local SemType is resSem: SemTypes:ANY;

		local Boolean is isUsingAs: false;
		match(on: expr, when: [
			Expression:UsingAs: local Function(String is className, [NamedArg] is args){
				tc:addError(line: tc:currentLine, msg: 'Instance imports (as ClassName()) may only appear as entries of a using declaration (E1).');
				expr:setSemType(st: SemTypes:EMPTY);
				isUsingAs: true;
			}
		], default: {});
		if({ isUsingAs }, {
			return SemTypes:EMPTY;
		});

		local Boolean is stampedDirect: false;
		match(on: expr, when: [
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
				resSem: inferIdentExpr(name: name);
			},
			Expression:Path: local Function([String] is segs){
				resSem: tc:parseSemType(s: inferPathExpr(segs: segs));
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
				resSem: tc:parseSemType(s: inferArrayLitExpr(items: items, expSem: expected));
			},
			Expression:MapLit: local Function([Expression] is keys, [Expression] is values){
				resSem: inferMapLitExpr(keys: keys, values: values, expSem: expected);
			},
			Expression:FieldAccess: local Function(Expression is target, String is fName){
				resSem: inferFieldAccessExpr(target: target, fName: fName);
			},
			Expression:Index: local Function(Expression is target, Expression is index){
				resSem: inferIndexExpr(target: target, index: index);
			},
			Expression:AnonFn: local Function(Type is returnType, [Parameter] is params, [Statement] is body){
				resSem: tc:parseSemType(s: inferAnonFnExpr(expr: expr, returnType: returnType, params: params, body: body, expected: expected:toKey()));
			},
			Expression:Call: local Function(CallData is call){
				local String is callRes: tc:inferCall(expr: expr, call: call, expected: expected:toKey());
				resSem: tc:parseSemType(s: callRes);
				expr:setSemType(st: resSem);
				tc:checkCallArguments(callExpr: expr);
				stampedDirect: true;
			},
			else: {
				resSem: SemTypes:ANY;
			}
		], default: {});

		if({ !stampedDirect }, {
			expr:setSemType(st: resSem);
		});
		return resSem;
	}
}
