#! Package base:compiler:checker
#! Extracted TypeChecker subsystem: StmtAndFlowChecker.

Class is StmtAndFlowChecker{
	replace [String] is namespace: ['base', 'compiler', 'checker'];

	merge [[String]] is using: [
		['base', 'compiler', 'ast', [Type, SemType, Expression, CallData, Statement, Parameter, Member, MemberKind, ClassInfo, NamedArg, ContractMethod, MetadataField, Primitive]],
		['base', 'compiler', 'lexer', Keyword],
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

	## True when [expr] is rooted in a local variable declared inside the
	## current `lazy({ ... })` block (`:lazyLocalVars`).
	Function of Boolean is isLazyLocalTarget(Expression is expr){
		return match(on: expr, when: [
			Expression:Ident: local Function of Boolean(String is name){
				return name != tc:names:selfIdent() && tc:lazyLocalVars:has(key: name);
			},
			Expression:Path: local Function of Boolean([String] is segs){
				if({ segs:length() == 0 }, { return false; });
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
		if({ src == target || src == Primitive:ANY:value() }, {
			return true;
		});
		if({ target == Primitive:RAWPTR:value() }, {
			return tc:isIntLike(t: src);
		});
		if({ src == Primitive:RAWPTR:value() }, {
			return tc:isIntLike(t: target) || target == 'String' || target == 'Str';
		});
		if({ target == Primitive:BYTE:value() }, {
			return tc:isIntLike(t: src);
		});
		if({ tc:isFloatType(t: target) }, {
			return tc:isNumericType(t: src);
		});
		if({ tc:isIntLike(t: target) }, {
			return tc:isNumericType(t: src) || src == 'String' || src == 'Str';
		});
		if({ target == 'String' || target == 'Str' }, {
			return true;
		});
		return false;
	}

	## Resolves a `castable` declaration: returns the method name declared to
	## produce [target] from [srcType], or '' when none. The mapped function
	## must exist on the class (or an ancestor) and declare the target as its
	## return type; mismatches are compile errors at the cast site.
	##
	## @param srcType: The source value's type name.
	## @param target: The cast target name.
	## @return: The producing method name, or ''.
	Function of String is castableMethod(String is srcType, String is target){
		if({ srcType == '' || srcType == Primitive:ANY:value() || tc:isPrimitive(t: srcType) }, {
			return '';
		});
		local Array of String is srcParts: srcType:split(delimiter: ':');
		local ClassInfo is cls: tc:findClass(name: srcParts:get(index: 0));
		if({ cls:name == '' }, {
			return '';
		});
		# castable is a metadata FIELD declared on the class itself — the
		# method-only member lookup cannot see it, and ancestor searches skip
		# the declaring class. Search own members directly.
		local Member is castM: Member(kind: MemberKind:FIELD);
		local Int is castIdx: 0;
		local String is castTargetName: MetadataField:CASTABLE:value();
		while({ castM:name == '' && castIdx < cls:members:length() }, {
			local Member is m: cls:members:get(index: castIdx);
			castIdx: castIdx + 1;
			if({ m:kind == MemberKind:FIELD && m:name == castTargetName }, {
				castM: m;
			});
		});
		if({ castM:name == '' }, {
			return '';
		});
		if({ !castM:hasInit }, {
			return '';
		});
		local String is found: '';
		match(on: castM:initExpr, when: [
			Expression:MapLit: local Function([Expression] is keys, [Expression] is vals){
				while([Int is ki: 0], { found == '' && ki < keys:length() && ki < vals:length() }, {
					local String is entryTarget: '';
					local String is entryFn: '';
					match(on: keys:get(index: ki), when: [
						Expression:Ident: local Function(String is s){ entryTarget: s; },
						Expression:StringLit: local Function(String is s){ entryTarget: s; }
					], default: {});
					match(on: vals:get(index: ki), when: [
						Expression:Ident: local Function(String is s){ entryFn: s; },
						Expression:StringLit: local Function(String is s){ entryFn: s; }
					], default: {});
					if({ entryTarget == target }, {
						local String is fnRet: tc:lookupMethodReturnType(className: srcType, methodName: entryFn);
						if({ fnRet != target }, {
							tc:addError(line: tc:currentLine, msg: "Cast 'as {{target}}' maps to '{{entryFn}}', which returns '{{fnRet}}', not '{{target}}'.");
						});
						found: entryFn;
					});
					ki++;
				});
			}
		], default: {});
		return found;
	}

	## Validates type safety of a statement node.
	##
	## @param stmt: AST statement node.
	Function is checkStatement(Statement is stmt){
		if({ stmt:line > 0 }, {
			tc:currentLine: stmt:line;
		});
		match(on: stmt, when: [
			Statement:VarDecl: local Function([String] is modifiers, Type is varType, String is varName, Expression is initExpr, Boolean is hasInit){
				# the access gate resolves the bare nested
				# reference BEFORE the scope map stamps it — the checker and
				# the gen agree on the qualified identity.
				tc:validateTypeAccess(t: varType, line: stmt:line);
				local SemType is varSem: tc:semTypeFromAst(t: varType);
				local String is fullType: varSem:toKey();

				if({ fullType == 'List' }, {
					local String is msg: 'Bare List type requires [T] element syntax.';
					tc:addError(line: stmt:line, msg: msg);
				});
				local Boolean is inThreadPkg: tc:namespaceEquals(
					segs: tc:currentClassDef:namespaceSegments(),
					want: Array(['base', 'sys', 'thread'])
				);
				if({ !inThreadPkg && tc:containsThreadScopeType(t: fullType) }, {
					tc:addError(line: stmt:line, msg: "Cannot declare local variable '{{varName}}' of type '{{displayType(t: fullType)}}'; 'ThreadScope' is lexically bound to 'ThreadScope:open(body: { (ThreadScope is scope) ... })' and cannot be stored in local variables.");
				});

				if({ hasInit }, {
					# Bidirectional: the declared type flows into the
					# initializer, typing container literals directly.
					local SemType is initSem: tc:inferExpressionType(expr: initExpr, expected: varSem);
					if({ !tc:isAssignableSem(targetSem: varSem, sourceSem: initSem) }, {
						local String is initType: initSem:toKey();
						local String is msg: tc:errText:errTypeMismatchDecl(varName: varName, initType: initType, fullType: fullType);
						# a void expression consumed as a
						# value explains itself instead of cascading into the
						# generic mismatch.
						if({ initSem:isVoid() }, {
							local String is note: voidUseNote(expr: initExpr);
							if({ note != '' }, {
								msg: "cannot initialize '{{fullType}}': {{note}}";
							});
						});
						tc:addError(line: stmt:line, msg: msg);
					});
				}, {
					local Boolean is isValuePrim: tc:isNumericType(t: fullType) || fullType == Primitive:BOOLEAN:value();
					local Boolean is isAutoInitList: varType:isList() || varSem:isList();
					if({ !isValuePrim && !isAutoInitList }, {
						tc:addError(line: stmt:line, msg: "Local variable '{{varName}}' of type '{{displayType(t: fullType)}}' must be initialized (Spec does not have null).");
					});
				});

				tc:localVars:set(key: varName, value: varSem);
				if({ tc:inLazyBlock }, {
					tc:lazyLocalVars:set(key: varName, value: fullType);
				});
			},
			Statement:Assign: local Function(Expression is assignTarget, Expression is assignValue){
				if({ tc:inLazyBlock && !isLazyLocalTarget(expr: assignTarget) }, {
					tc:addError(line: stmt:line, msg: "Cannot modify external state inside a 'lazy' initializer; 'lazy' blocks have read-only access to outer variables and fields.");
				});
				# Held members are read-only: a
				# class-name prefix target resolves to the shared held
				# slot, and assignment through it is rejected.
				# a resolution-hook name is a cached single copy too.
				match(on: assignTarget, when: [
					Expression:Path: local Function([String] is hSegs){
						if({ hSegs:length() >= 2 }, {
							local String is hRoot: hSegs:get(index: 0);
							local String is hName: hSegs:get(index: 1);
							local Boolean is hReadOnly: tc:findHeldMember(className: hRoot, memberName: hName):name != '';
							local Boolean is hHooked: false;
							if({ !hReadOnly && tc:findHeldMethod(className: hRoot, methodName: ContractMethod:RESOLVE_HELD:value()):name != '' }, {
								hHooked: tc:lookupFieldType(className: hRoot, fieldName: hName) == ''
									&& tc:lookupAnyMember(className: hRoot, methodName: hName):kind != MemberKind:METHOD
									&& tc:findHeldMethod(className: hRoot, methodName: hName):name == '';
							});
							if({ hRoot != tc:names:selfIdent() && !tc:localVars:has(key: hRoot) && !tc:fieldTypes:has(key: hRoot) && (hReadOnly || hHooked) }, {
								local String is hMsg: if(
									{ hReadOnly },
									{ "Held member '{{hRoot}}:{{hName}}' is read-only: held members are class-scoped single copies, assigned once by their initializer." },
									{ "Resolved member '{{hRoot}}:{{hName}}' is read-only: resolution-hook values are cached single copies." }
								);
								tc:addError(line: stmt:line, msg: hMsg);
							});
						});
						if({ hSegs:length() == 2 && hSegs:get(index: 0) == tc:names:selfIdent() }, {
							tc:unassignedFields:remove(key: hSegs:get(index: 1));
						});
					},
					Expression:FieldAccess: local Function(Expression is faTarget, String is faField){
						match(on: faTarget, when: [
							Expression:Ident: local Function(String is tName){
								if({ tName == tc:names:selfIdent() }, {
									tc:unassignedFields:remove(key: faField);
								});
							}
						], default: {});
					},
					Expression:Ident: local Function(String is name){
						local Boolean is removed: tc:unassignedFields:remove(key: name);
					}
				], default: {});
				local SemType is targetSem: tc:inferExpressionType(expr: assignTarget);
				local SemType is valSem: tc:inferExpressionType(expr: assignValue, expected: targetSem);
				local String is targetType: targetSem:toKey();
				local String is valType: valSem:toKey();
				local Boolean is inThreadPkgAssign: tc:namespaceEquals(
					segs: tc:currentClassDef:namespaceSegments(),
					want: Array(['base', 'sys', 'thread'])
				);
				if({ !inThreadPkgAssign && (tc:containsThreadScopeType(t: targetType) || tc:containsThreadScopeType(t: valType)) }, {
					tc:addError(line: stmt:line, msg: "Cannot assign 'ThreadScope'; 'ThreadScope' is lexically scoped to 'ThreadScope:open' and cannot be reassigned or stored.");
				});
				if({ !tc:isAssignableSem(targetSem: targetSem, sourceSem: valSem) }, {
						local String is msg: tc:errText:errTypeMismatchAssign(valType: valType, targetType: targetType);
						# the same for assignments.
						if({ valSem:isVoid() }, {
							local String is note: voidUseNote(expr: assignValue);
							if({ note != '' }, {
								msg: "cannot assign a void expression to '{{targetType}}': {{note}}";
							});
						});
						tc:addError(line: stmt:line, msg: msg);
				});
			},
			Statement:Forward: local Function([NamedArg] is forwardArgs){
				checkForward(args: forwardArgs, line: stmt:line);
			},
			Statement:Return: local Function(Expression is returnExpr, Boolean is hasReturnExpr){
				if({ hasReturnExpr }, {
					# Bidirectional: the declared return type flows in — and a
					# value-yielding branch's yield takes the branch's own
					# expected type (nested branch calls type in context).
					local String is yieldExpected: tc:currentMethodReturnType;
					if({ tc:checkingValueYield && tc:currentYieldExpected != '' }, {
						yieldExpected: tc:currentYieldExpected;
					});
					local SemType is retSem: tc:inferExpressionType(expr: returnExpr, expected: tc:parseSemType(s: yieldExpected));
					local String is retType: retSem:toKey();
					# the last statement of a
					# value-yielding branch closure establishes the branch's
					# yield type (the inBranchClosure method-routing does not
					# apply to it).
					if({ tc:checkingValueYield }, {
						match(on: tc:currentAnonNode, when: [
							Expression:AnonFn: local Function(Type is returnType, [Parameter] is ps, [Statement] is bd){
								local String is curRetT: resolveReturnType(t: returnType);
								if({ tc:isVoid(t: curRetT) }, {
									returnType:name: retType;
									returnType:params: [];
									tc:currentMethodReturnType: retType;
								}, {
									if({ !tc:isAssignable(target: curRetT, source: retType) }, {
										local String is msg: "Branch yields mismatched types: expected '{{curRetT}}', found '{{retType}}'.";
										tc:addError(line: stmt:line, msg: msg);
									});
								});
							}
						], default: {});
					}, {
						# A return inside an untyped closure infers the closure's
						# return type — including returns nested in statement-form
						# branches: the inline machinery routes them out of the
						# CLOSURE, so they type against it, not against the
						# enclosing method. Only a value-branch's yield (which
						# types against the branch's expected type above) keeps
						# the method-level routing.
						local Boolean is inferredClosureRet: false;
						if({ tc:anonDepth > 0 && !tc:checkingValueYield && tc:isVoid(t: tc:currentMethodReturnType) }, {
							match(on: tc:currentAnonNode, when: [
								Expression:AnonFn: local Function(Type is returnType, [Parameter] is ps, [Statement] is bd){
									if({ tc:isVoid(t: resolveReturnType(t: returnType)) }, {
										returnType:name: retType;
										returnType:params: [];
										tc:currentMethodReturnType: retType;
										inferredClosureRet: true;
									});
								}
							], default: {});
						});
						if({ !inferredClosureRet }, {
							if({ !tc:isAssignable(target: tc:currentMethodReturnType, source: retType) }, {
								local String is msg: "Method declared return type '{{tc:currentMethodReturnType}}', but returned '{{retType}}' (method {{tc:currentMethodName}} of {{tc:currentClassName}}, stmt line {{stmt:line}}, depth {{tc:anonDepth}}, inBranch {{tc:inBranchClosure}}, expr line {{returnExpr:line}}).";
								tc:addError(line: stmt:line, msg: msg);
							});
						});
					});
				}, {
					local Boolean is nonVoidRet: tc:currentMethodReturnType != 'void'
						&& tc:currentMethodReturnType != 'Void'
						&& tc:currentMethodReturnType != ''
						&& tc:currentMethodReturnType != 'Any';
					if({ nonVoidRet }, {
						local String is msg: tc:errText:errMethodEmptyReturn(expected: tc:currentMethodReturnType);
						tc:addError(line: stmt:line, msg: msg);
					});
				});
			},
			Statement:Expr: local Function(Expression is exprStmt){
				# Bound so the arm stays void: a trailing value-yielding
				# expression statement IS the arm's yield (the Kotlin
				# last-expression rule), and this arm is statement-form.
				local SemType is _t: tc:inferExpressionType(expr: exprStmt);
			},
			Statement:ClassDecl: local Function(ClassInfo is nestedClass){
				local String is savedClass: tc:currentClassName;
				local ClassInfo is savedClassDef: tc:currentClassDef;
				local String is savedRet: tc:currentMethodReturnType;
				local Map of String to SemType is savedVars: Map();
				local Array of String is vKeys: tc:localVars:keys();
				vKeys:each(action: local Function(String is k){
					savedVars:set(key: k, value: tc:localVars:get(key: k, default: SemTypes:EMPTY));
				});
				local Map of String to SemType is savedFields: Map();
				local Array of String is fKeys: tc:fieldTypes:keys();
				fKeys:each(action: local Function(String is k){
					savedFields:set(key: k, value: tc:fieldTypes:get(key: k, default: SemTypes:EMPTY));
				});
				local Map of String to String is savedUnassigned: Map();
				local Array of String is uKeys: tc:unassignedFields:keys();
				uKeys:each(action: local Function(String is k){
					savedUnassigned:set(key: k, value: tc:unassignedFields:getString(key: k));
				});

				tc:checkClass(classDef: nestedClass);

				tc:currentClassName: savedClass;
				tc:currentClassDef: savedClassDef;
				tc:currentMethodReturnType: savedRet;
				tc:localVars: savedVars;
				tc:fieldTypes: savedFields;
				tc:unassignedFields: savedUnassigned;
			}
		]);
	}

	## the diagnostic display form of a type
	## name — the internal colon form ('Function:Boolean') renders the way
	## the language spells it ('Function of Boolean').
	##
	## @param t: Internal type name.
	## @return: The display name.
	Function of String is displayType(String is t){
		local String is out: '';
		while([Int is i: 0], { i < t:length() }, {
			if({ i + 9 <= t:length() && t:substring(start: i, end: i + 9) == 'Function:' }, {
				out: "{{out}}Function of ";
				i: i + 9;
			}, {
				out: out . t:charAt(index: i, default: '');
				i++;
			});
		});
		return out;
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
		match(on: expr, when: [
			Expression:Call: local Function(CallData is call){
				local String is targetT: call:target:getSemType():toKey();
				if({ targetT == tc:names:selfIdent() || targetT == '' }, {
					targetT: tc:currentClassName;
				});
				local ClassInfo is targetCls: tc:findClass(name: targetT:split(delimiter: ':'):get(index: 0));
				if({ targetCls:name != '' }, {
					local Member is m: tc:lookupOverloadedMember(className: targetT, methodName: call:name, idx: call:overloadIndex);
					if({ m:name != '' }, {
						local String is mRet: resolveReturnType(t: m:memberType);
						if({ tc:isVoid(t: mRet) }, {
							note: "'{{targetT}}.{{call:name}}' declares no return value";
							if({ call:args:length() < m:params:length() }, {
								note: "{{note}} ({{call:args:length()}} of {{m:params:length()}} declared parameters bound)";
							});
							local [Member] is group: [];
							local Array of String is groupOwners: Array();
							tc:collectOverloadGroup(className: targetT, methodName: call:name, acc: group, ownerAcc: groupOwners);
							local Int is maxParams: m:params:length();
							times(count: group:length(), worker: local Function(Int is gi){
								local Member is g: group:get(index: gi);
								if({ g:params:length() > maxParams }, {
									maxParams: g:params:length();
								});
							});
							if({ maxParams > m:params:length() }, {
								local Array of String is paramNames: Array();
								local Map of String to Boolean is seenParamNames: Map();
								times(count: group:length(), worker: local Function(Int is gi){
									local Member is g: group:get(index: gi);
									if({ g:params:length() == maxParams }, {
										times(count: g:params:length(), worker: local Function(Int is gpi){
											local Parameter is p: g:params:get(index: gpi);
											if({ !seenParamNames:has(key: p:name) }, {
												seenParamNames:set(key: p:name, value: true);
												paramNames:add(item: p:name);
											});
										});
									});
								});
								local String is names: paramNames:join(separator: ', ');
								note: "{{note}} ({{maxParams}} parameters are available: {{names}})";
							});
						});
					});
				});
			}
		], default: {});
		return note;
	}

	## Validates a merge-forward statement against its parent method:
	## merge context, single-use, arity, naming, and argument types.
	##
	## @param args: The FORWARD arguments.
	## @param line: Source line number.
	Function is checkForward([NamedArg] is args, Int is line){
		if({ !tc:currentMethodIsMerge }, {
			tc:addError(line: line, msg: tc:errText:errForwardRequiresMerge());
			return;
		});
		if({ tc:anonDepth > 0 }, {
			tc:addError(line: line, msg: tc:errText:errForwardNestedNotAllowed());
			return;
		});
		if({ tc:forwardSeen }, {
			tc:addError(line: line, msg: tc:errText:errForwardMultipleNotAllowed(method: tc:currentMethodName));
			return;
		});
		tc:forwardSeen: true;

		local Member is superM: tc:findFirstSuperMethod(className: tc:currentClassName, methodName: tc:currentMethodName);
		if({ superM:name == '' }, {
			tc:addError(line: line, msg: tc:errText:errForwardNoParentMethod(method: tc:currentMethodName));
			return;
		});
		local [Parameter] is params: superM:params;
		local Boolean is isVarMapInit: tc:currentMethodName == ContractMethod:INIT:value()
			&& params:length() == 1 && params:get(index: 0):isVariadic
			&& params:get(index: 0):paramType:name == 'Map';
		if({ isVarMapInit }, {
			tc:unassignedFields: Map();
		});

		if({ args:length() > params:length() }, {
			tc:addError(
				line: line,
				msg: tc:errText:errForwardArgCountMismatch(method: tc:currentMethodName, parentMethod: superM:name, passed: args:length(), accepted: params:length())
			);
			return;
		});
		if({ args:length() < params:length() }, {
			times(count: args:length(), worker: local Function(Int is nIdx){
				if({ args:get(index: nIdx):name == '' }, {
					tc:addError(line: line, msg: tc:errText:errForwardNamedRequired(argNum: nIdx + 1, method: tc:currentMethodName));
				});
			});
		});

		times(count: params:length(), worker: local Function(Int is pIdx){
			local Parameter is p: params:get(index: pIdx);
			local Expression is matchedValue: Expression:Unknown;
			local Boolean is found: false;
			local Int is ai: 0;
			while({ !found && ai < args:length() }, {
				local NamedArg is a: args:get(index: ai);
				if({ a:name != '' && a:name == p:name }, {
					matchedValue: a:value;
					found: true;
				});
				ai++;
			});
			if({ !found && pIdx < args:length() }, {
				local NamedArg is posArg: args:get(index: pIdx);
				if({ posArg:name == '' }, {
					matchedValue: posArg:value;
					found: true;
				});
			});
			if({ found }, {
				local SemType is argSem: tc:inferExpressionType(expr: matchedValue);
				local SemType is pSem: tc:semTypeFromAst(t: p:paramType);
				if({ !pSem:isAny() && !pSem:isEmpty() && !argSem:isEmpty() && !argSem:isAny() && !tc:isAssignableSem(targetSem: pSem, sourceSem: argSem) }, {
					local String is label: if({ p:name != '' }, { p:name }, { 'position ' . (pIdx + 1) });
					local String is msg: "Forward argument '{{label}}' of '{{tc:currentMethodName}}': cannot assign '{{argSem:toKey()}}' to '{{p:paramType:name}}'.";
					tc:addError(line: line, msg: msg);
				});
			}, {
				if({ !p:hasDefault }, {
					local String is msg: "Forward statement omits '{{p:name}}' of '{{tc:currentMethodName}}' which has no default value.";
					tc:addError(line: line, msg: msg);
				});
			});
		});
	}

	## Resolves the concrete return type of a method signature.
	##
	## @param t: Declared type descriptor.
	## @return: Return type name string.
	Function of String is resolveReturnType(Type is t){
		return tc:formatTypeString(t: t);
	}

	## Validates a method member definition.
	##
	## @param method: Method member descriptor.
	local Function is checkMethodParamDefaults(Member is method){
		local Int is mpi: 0;
		while({ mpi < method:params:length() }, {
			local Parameter is p: method:params:get(index: mpi);
			if({ p:hasDefault }, {
				local SemType is pSem: tc:semTypeFromAst(t: p:paramType);
				local SemType is defSem: p:defaultExpr:getSemType();
				if({ defSem:isEmpty() }, {
					defSem: tc:inferExpressionType(expr: p:defaultExpr, expected: pSem);
				});
				if({ !pSem:isEmpty() && !defSem:isEmpty() && !tc:isAssignableSem(targetSem: pSem, sourceSem: defSem) }, {
					local String is defDisp: displayType(t: defSem:toKey());
					local String is expDisp: displayType(t: pSem:toKey());
					tc:addError(
						line: method:line,
						msg: "Default value for parameter '{{p:name}}' in '{{tc:currentClassName}}:{{method:name}}' has type '{{defDisp}}', expected '{{expDisp}}'."
					);
				});
			});
			mpi++;
		});
	}

	Function is checkMethod(Member is method){
		if({ method:line > 0 }, {
			tc:currentLine: method:line;
		});
		if({ method:sourceFile != '' }, {
			tc:currentSourceFile: method:sourceFile;
		});
		tc:currentMethodName: method:name;
		tc:forwardSeen: false;
		tc:anonDepth: 0;
		tc:currentMethodIsMerge: method:hasModifier(kw: Keyword:MERGE);
		tc:currentMethodTypeParams: Map();
		local String is mTp: tc:detectMethodTypeParamForMember(m: method, cls: tc:currentClassDef);
		if({ mTp != '' }, {
			tc:currentMethodTypeParams:set(key: mTp, value: true);
			local String is gmKey: "{{tc:currentClassName}}:{{method:name}}";
			tc:genericMethodTemplates:set(key: gmKey, value: mTp);
			tc:genericMethodLines:set(key: gmKey, value: method:line);
			tc:genericMethodFiles:set(key: gmKey, value: tc:currentSourceFile);
		});
		times(count: method:params:length(), worker: local Function(Int is declPIdx){
			local Parameter is p: method:params:get(index: declPIdx);
			if({ p:isVariadic }, {
				if({ declPIdx != method:params:length() - 1 }, {
					tc:addError(line: method:line, msg: "Variadic parameter '*{{p:name}}' in '{{tc:currentClassName}}:{{method:name}}' must be the last parameter.");
				});
				local String is vtn: p:paramType:name;
				if({ vtn != 'Array' && vtn != 'Map' }, {
					tc:addError(line: method:line, msg: "Variadic parameter '*{{p:name}}' must have type 'Array' or 'Map', got '{{vtn}}'.");
				});
			});
			tc:validateTypeAccess(t: p:paramType, line: method:line);
			# IV.6 strictness: the declaration-side default is construction
			# the declaring class bakes in — it gates against the declaring
			# class's imports exactly like a body expression.
			if({ p:hasDefault }, {
				local SemType is pExpSem: tc:semTypeFromAst(t: p:paramType);
				tc:inferExpressionType(expr: p:defaultExpr, expected: pExpSem);
			});
		});
		tc:validateTypeAccess(t: method:memberType, line: method:line);
		local Member is mergeTarget: tc:findFirstSuperMethod(className: tc:currentClassName, methodName: method:name);
		if({ mergeTarget:name != '' && tc:ancestorOverloaded(className: tc:currentClassName, methodName: method:name) }, {
			tc:addError(line: method:line, msg: tc:errText:errCannotOverrideOverload(method: method:name));
		});
		if({ tc:currentMethodIsMerge && mergeTarget:name == '' }, {
			tc:addError(line: method:line, msg: tc:errText:errMergeNoParent(method: method:name, className: tc:currentClassName));
		});
		checkMethodParamDefaults(method: method);
		tc:currentMethodReturnType: resolveReturnType(t: method:memberType);
		local Boolean is inThreadPkgRet: tc:namespaceEquals(
			segs: tc:currentClassDef:namespaceSegments(),
			want: Array(['base', 'sys', 'thread'])
		);
		if({ !inThreadPkgRet && tc:containsThreadScopeType(t: tc:currentMethodReturnType) }, {
			tc:addError(line: method:line, msg: "Method '{{tc:currentClassName}}:{{method:name}}' cannot return 'ThreadScope'; 'ThreadScope' is lexically scoped to 'ThreadScope:open' and cannot escape.");
		});
		if({ tc:currentMethodReturnType == '' || tc:isVoid(t: tc:currentMethodReturnType) }, {
			if({ method:name == ContractMethod:EVALUATE:value() || method:name == ContractMethod:ITERATION:value() }, {
				tc:currentMethodReturnType: 'Boolean';
				method:memberType: Type(name: 'Boolean');
			});
		});
		tc:localVars: Map();

		local Int is mpi: 0;
		while({ mpi < method:params:length() }, {
			local Parameter is p: method:params:get(index: mpi);
			tc:localVars:set(key: p:name, value: tc:semTypeFromAst(t: p:paramType));
			mpi++;
		});

		times(count: method:body:length(), worker: local Function(Int is sbi){
			checkStatement(stmt: method:body:get(index: sbi));
		});

		if({ !tc:isVoid(t: tc:currentMethodReturnType) && method:body:length() > 0 }, {
			local Statement is lastStmt: method:body:get(index: method:body:length() - 1);
			match(on: lastStmt, when: [
				Statement:Expr: local Function(Expression is exprStmt){
					local String is lastT: exprStmt:getSemType():toKey();
					if({ lastT != '' && !tc:isVoid(t: lastT) && !tc:isAssignable(target: tc:currentMethodReturnType, source: lastT) }, {
						local String is lastDisp: displayType(t: lastT);
						local String is expRetDisp: displayType(t: tc:currentMethodReturnType);
						tc:addError(
							line: lastStmt:line,
							msg: "Implicit return value in '{{tc:currentClassName}}:{{method:name}}' has type '{{lastDisp}}', expected '{{expRetDisp}}'."
						);
					});
				},
				else: {}
			]);
			if({ tc:currentMethodReturnType != '' && !tc:bindings:isSysinternal(cls: tc:currentClassDef) && !stmtsAlwaysReturn(stmts: method:body) }, {
				tc:addError(line: method:line, msg: "Method '{{tc:currentClassName}}:{{method:name}}' declares return type '{{displayType(t: tc:currentMethodReturnType)}}' but not all control-flow paths return a value.");
			});
		});

		if({ tc:currentMethodIsMerge && !tc:forwardSeen && method:body:length() > 0 }, {
			tc:addError(line: method:line, msg: tc:errText:errMergeMustForward(method: method:name, className: tc:currentClassName));
		});
		tc:currentMethodTypeParams: Map();
		tc:currentMethodIsMerge: false;
		tc:currentMethodName: '';
	}

	Function of Boolean is stmtsAlwaysReturn([Statement] is stmts){
		local Int is n: stmts:length();
		local Int is i: 0;
		while({ i < n }, {
			local Statement is s: stmts:get(index: i);
			local Boolean is terminates: false;
			match(on: s, when: [
				Statement:Return: local Function(Expression is _re, Boolean is _hr){
					terminates: true;
				},
				Statement:Forward: local Function([NamedArg] is _fa){
					terminates: true;
				},
				Statement:Expr: local Function(Expression is exprStmt){
					if({ exprAlwaysTerminates(expr: exprStmt) }, {
						terminates: true;
					}, {
						if({ i == n - 1 }, {
							local String is rt: exprStmt:getSemType():toKey();
							if({ rt != '' && !tc:isVoid(t: rt) }, {
								terminates: true;
							});
						});
					});
				},
				else: {}
			]);
			if({ terminates }, { return true; });
			i: i + 1;
		});
		return false;
	}

	Function of Boolean is anonAlwaysTerminates(Expression is expr){
		local Boolean is res: false;
		match(on: expr, when: [
			Expression:AnonFn: local Function(Type is _rt, [Parameter] is _ps, [Statement] is bd){
				res: stmtsAlwaysReturn(stmts: bd);
			},
			else: {}
		]);
		return res;
	}

	Function of Boolean is exprAlwaysTerminates(Expression is expr){
		local Boolean is res: false;
		match(on: expr, when: [
			Expression:Call: local Function(CallData is cd){
				match(on: cd:name, when: [
					['raiseError', 'exit']: {
						res: true;
					},
					'if': {
						if({ cd:args:length() >= 3 }, {
							local Expression is thenArg: cd:args:get(index: 1):value;
							local Expression is elseArg: cd:args:get(index: 2):value;
							if({ anonAlwaysTerminates(expr: thenArg) && anonAlwaysTerminates(expr: elseArg) }, {
								res: true;
							});
						});
					},
					'try': {
						local Boolean is hasBody: false;
						local Boolean is bodyTerm: false;
						local Boolean is hasGuard: false;
						local Boolean is guardTerm: false;
						times(count: cd:args:length(), worker: local Function(Int is tai){
							local NamedArg is a: cd:args:get(index: tai);
							if({ a:name == 'body' }, {
								hasBody: true;
								bodyTerm: anonAlwaysTerminates(expr: a:value);
							});
							if({ a:name == 'guard' || a:name == 'catch' }, {
								hasGuard: true;
								guardTerm: anonAlwaysTerminates(expr: a:value);
							});
						});
						if({ hasBody && bodyTerm && hasGuard && guardTerm }, {
							res: true;
						});
					},
					'match': {
						local Boolean is hasDefault: false;
						local Boolean is allArmsTerm: true;
						local Int is armCount: 0;
						times(count: cd:args:length(), worker: local Function(Int is mai){
							local NamedArg is a: cd:args:get(index: mai);
							if({ a:name == 'default' || a:name == 'else' }, {
								hasDefault: true;
								if({ !anonAlwaysTerminates(expr: a:value) }, {
									allArmsTerm: false;
								});
							});
							if({ a:name == 'when' }, {
								match(on: a:value, when: [
									Expression:MapLit: local Function([Expression] is keys, [Expression] is values){
										local Int is ki: 0;
										while({ ki < keys:length() && ki < values:length() }, {
											armCount: armCount + 1;
											match(on: keys:get(index: ki), when: [
												Expression:Ident: local Function(String is kn){
													if({ kn == 'else' || kn == 'default' }, {
														hasDefault: true;
													});
												},
												else: {}
											]);
											if({ !anonAlwaysTerminates(expr: values:get(index: ki)) }, {
												allArmsTerm: false;
											});
											ki: ki + 1;
										});
									},
									Expression:ArrayLit: local Function([Expression] is items){
										times(count: items:length(), worker: local Function(Int is ii){
											match(on: items:get(index: ii), when: [
												Expression:MapLit: local Function([Expression] is mKeys, [Expression] is mVals){
													while([Int is mki: 0], { mki < mKeys:length() && mki < mVals:length() }, {
														armCount: armCount + 1;
														match(on: mKeys:get(index: mki), when: [
															Expression:Ident: local Function(String is kn){
																if({ kn == 'else' || kn == 'default' }, {
																	hasDefault: true;
																});
															},
															else: {}
														]);
														if({ !anonAlwaysTerminates(expr: mVals:get(index: mki)) }, {
															allArmsTerm: false;
														});
														mki++;
													});
												},
												else: {
													allArmsTerm: false;
												}
											]);
										});
									},
									else: {}
								]);
							});
						});
						if({ hasDefault && armCount > 0 && allArmsTerm }, {
							res: true;
						});
					},
					else: {}
				]);
			},
			else: {}
		]);
		return res;
	}
}
