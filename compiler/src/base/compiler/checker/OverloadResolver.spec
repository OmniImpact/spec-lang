#! Package base:compiler:checker
#! Extracted TypeChecker subsystem: OverloadResolver.

Class is OverloadResolver{
	replace [String] is namespace: ['base', 'compiler', 'checker'];

	merge [[String]] is using: [
		['base', 'compiler', 'ast', [Type, SemType, Expression, CallData, Parameter, Member, MemberKind, ClassInfo, NamedArg, Primitive]],
		['base', 'compiler', 'lexer', Keyword],
		['base', 'compiler', 'checker', [TypeChecker, SysAbiChecker]],
		['base', 'compiler', 'checker', as SemTypes()],
		['base', 'struct', [Array, Map]],
		['base', 'iterator'],
		['base', 'sys', as Output()]
	];

	TypeChecker is tc;

	replace Function is init(TypeChecker is tc){
		:tc: tc;
	}

	## Validates call-site argument types against the resolved signature.
	##
	## Named arguments match by parameter name; unmatched named arguments
	## fall back to positional matching. Any-typed parameters and arguments
	## are skipped; builtin stub signatures are exempt.
	##
	## @param callExpr: The CALL expression.
	Function is checkCallArguments(Expression is callExpr){
		local [NamedArg] is emptyArgs: [];
		local CallData is cd: match(on: callExpr, when: [
			Expression:Call: local Function of CallData(CallData is call){ return call; },
			else: { CallData(target: Expression:Unknown, name: '', args: emptyArgs) }
		]);
		local SemType is targetSem: cd:target:getSemType();
		local String is targetType: targetSem:toKey();
		if { targetType == tc:names:selfIdent() || targetSem:isEmpty() } then {
			targetSem: SemTypes:named(name: tc:currentClassName);
			targetType: tc:currentClassName;
		}
		if { targetType == '' || targetSem:isAny() || tc:isSimpleEnumName(name: targetType) } then {
			return;
		}
		local String is baseClassName: targetSem:rootName();
		if { baseClassName == '' || baseClassName == tc:names:anyName() || baseClassName == 'Loops' } then {
			return;
		}
		local Member is m: lookupOverloadedMember(className: tc:memberLookupRoot(className: targetType), methodName: cd:name, idx: cd:overloadIndex);
		local String is sigDisplay: baseClassName;
		if { m:kind != MemberKind:METHOD } then {
			# No instance method: the receiver shape
			# may still reach a held function — a bare class-name root,
			# never self or an instance-typed name.
			local String is sigRoot: '';
			match cd:target when [
				Expression:Ident: local Function(String is name){ sigRoot: name; },
				Expression:Path: local Function([String] is segments){
					if { segments:length() > 0 } then {
						sigRoot: segments:get(index: 0);
					}
				}
			] default {}
			local Boolean is isKnownClassRoot: sigRoot != '' && sigRoot != tc:names:selfIdent()
				&& !tc:localVars:has(key: sigRoot) && !tc:fieldTypes:has(key: sigRoot)
				&& tc:isRegisteredClassName(name: sigRoot);
			if { isKnownClassRoot } then {
				m: tc:findHeldMethod(className: sigRoot, methodName: cd:name);
				if { m:name != '' } then {
					sigDisplay: sigRoot;
				}
			}
		}
		if { m:kind != MemberKind:METHOD || m:name == '' } then {
			return;
		}
		local SemType is gSem: if({ (cd:name == 'init' || m:hasModifier(kw: Keyword:HELD)) && !callExpr:getSemType():isEmpty() }, {
			callExpr:getSemType()
		}, {
			targetSem
		});
		local [SemType] is recvTypeArgs: gSem:allArgs();
		local ClassInfo is recvClsInfo: tc:findClass(name: baseClassName);
		local [String] is mTps: detectMethodTypeParamsForMember(m: m, cls: recvClsInfo);
		validateArgsAgainstSignature(
			callExpr: callExpr,
			params: m:params,
			recvCls: recvClsInfo,
			displayTarget: sigDisplay,
			recvTypeArgs: recvTypeArgs,
			methodTypeParams: mTps
		);
		if { cd:name == 'init' && m:params:length() > 0 } then {
			local Parameter is lastP: m:params:get(index: m:params:length() - 1);
			if { lastP:isVariadic && lastP:paramType:name == 'Map' } then {
				checkVariadicInitRequiredFields(recvCls: recvClsInfo, cd: cd);
				if { m:params:length() == 1 } then {
					checkVariadicInitNamedArgs(recvCls: recvClsInfo, cd: cd, recvTypeArgs: recvTypeArgs, displayTarget: sigDisplay);
				}
			}
		}
	}

	Function is checkVariadicInitNamedArgs(ClassInfo is recvCls, CallData is cd, [SemType] is recvTypeArgs, String is displayTarget){
		if { recvCls:name == '' || recvCls:name == 'Class' || recvCls:name == 'Object' || recvCls:name == 'Any' || tc:isBindingDeclaration(cls: recvCls) } then {
			return;
		}
		local SemType is recvSem: SemTypes:namedWithParams(name: recvCls:name, params: recvTypeArgs);
		times cd:args:length() { (Int is ai)
			local NamedArg is a: cd:args:get(index: ai);
			if { a:name != '' } then {
				local SemType is fieldSem: tc:lookupFieldSemType(recvSem: recvSem, fieldName: a:name);
				if { fieldSem:isEmpty() } then {
					tc:addError(line: tc:currentLine, msg: "Unknown named argument '{{a:name}}' in call to '{{displayTarget}}.init'.");
				} else {
					local SemType is argSem: a:value:getSemType();
					if { !fieldSem:isAny() && !argSem:isEmpty() && !argSem:isAny() && !tc:isAssignableSem(targetSem: fieldSem, sourceSem: argSem) } then {
						local String is msg: tc:errText:errCannotAssignArg(
							label: a:name,
							target: displayTarget,
							method: 'init',
							fromType: argSem:toDisplayString(),
							toType: fieldSem:toDisplayString()
						);
						tc:addError(line: tc:currentLine, msg: msg);
					}
				}
			}
		}
	}

	Function is checkVariadicInitRequiredFields(ClassInfo is recvCls, CallData is cd){
		if { recvCls:name == '' || tc:isBindingDeclaration(cls: recvCls) } then { return; }
		times recvCls:members:length() { (Int is mi)
			local Member is fm: recvCls:members:get(index: mi);
			# Required-field validation covers PUBLIC fields only: `local`/
			# `contained` fields are invisible outside the declaring class,
			# so no caller can ever supply them (e.g. Stack's private
			# `T is zeroDefault` Never-Null fallback).
			local Boolean is isPublicRequiredField: fm:kind == MemberKind:FIELD && !fm:hasInit
				&& !fm:hasModifier(kw: Keyword:HELD) && !fm:hasModifier(kw: Keyword:LOCAL)
				&& !fm:hasModifier(kw: Keyword:CONTAINED) && fm:name != 'using'
				&& fm:name != 'namespace' && fm:name != 'castable' && fm:name != 'group';
			if { isPublicRequiredField } then {
				local SemType is fSem: tc:semTypeFromAst(t: fm:memberType);
				local Boolean is supplied: false;
				local Int is ai: 0;
				while { !supplied && ai < cd:args:length() } {
					local NamedArg is a: cd:args:get(index: ai);
					if { a:name == fm:name } then {
						local SemType is argSem: a:value:getSemType();
						if { !argSem:isEmpty() && tc:isAssignableSem(targetSem: fSem, sourceSem: argSem) } then {
							supplied: true;
						}
					}
					ai++;
				}
				if { !supplied } then {
					tc:addError(line: tc:currentLine, msg: "Field '{{fm:name}}' of '{{recvCls:name}}' has no default value and is not assigned with matching type '{{fSem:toDisplayString()}}' in constructor call.");
				}
			}
		}
	}

	## Validates a call's arguments against an explicit parameter list:
	## named arguments match by parameter name, positional by index,
	## defaults fill the rest. Shared by the instance and the held
	## dispatch paths.
	##
	## @param callExpr: The CALL expression.
	## @param params: The signature's parameters.
	## @param recvCls: The declaring class.
	## @param displayTarget: The display spelling for diagnostics.
	## @param recvTypeArgs: Concrete generic type arguments of the receiver.
	## @param methodTypeParams: Method-level type parameter names ([] when none).
	Function is checkUnknownNamedArgs(CallData is cd, [Parameter] is params, String is displayTarget){
		local Boolean is hasVarMap: false;
		times params:length() { (Int is vpi)
			local Parameter is vp: params:get(index: vpi);
			if { vp:isVariadic && vp:paramType:name != 'Array' } then {
				hasVarMap: true;
			}
		}
		if { hasVarMap } then { return; }
		times cd:args:length() { (Int is uai)
			local NamedArg is ua: cd:args:get(index: uai);
			if { ua:name != '' } then {
				local Boolean is matchedParam: false;
				times params:length() { (Int is upi)
					if { params:get(index: upi):name == ua:name } then {
						matchedParam: true;
					}
				}
				if { !matchedParam } then {
					tc:addError(line: tc:currentLine, msg: "Unknown named argument '{{ua:name}}' in call to '{{displayTarget}}.{{cd:name}}'.");
				}
			}
		}
	}

	Function is validateVariadicParam(
		CallData is cd,
		[Parameter] is params,
		Parameter is p,
		Int is pIdx,
		ClassInfo is recvCls,
		String is displayTarget,
		[SemType] is recvTypeArgs
	){
		local [String] is recvTypeParams: recvCls:typeParams;
		if { p:paramType:name == 'Array' } then {
			local SemType is elemSem: SemTypes:ANY;
			if { p:paramType:params:length() >= 1 } then {
				elemSem: tc:semTypeFromAst(t: p:paramType:params:get(index: 0));
				if { recvTypeParams:length() > 0 && recvTypeArgs:length() > 0 } then {
					elemSem: tc:substituteSemType(rawSem: elemSem, cls: recvCls, typeArgs: recvTypeArgs);
				}
			}
			local String is recvQName: recvCls:fullQualifiedName();
			local Boolean is isDynLibTypedCall: (recvQName == 'base:sys:DynLib' || recvQName == 'base:sysinternal:DynLib')
				&& cd:name:startsWith(prefix: 'call');
			times cd:args:length() { (Int is ai)
				local NamedArg is a: cd:args:get(index: ai);
				if { ai >= pIdx && a:name == '' } then {
					local SemType is argSem: a:value:getSemType();
					if { isDynLibTypedCall } then {
						if { !argSem:isEmpty() && !SysAbiChecker(tc: tc):isFlatCAbiSem(st: argSem, allowVoid: false) } then {
							tc:addError(
								line: tc:currentLine,
								msg: "DynLib:{{cd:name}} argument {{ai + 1}} must be a flat C-ABI scalar or RawPtr, found '{{argSem:toDisplayString()}}'."
							);
						}
					} else {
						if { !elemSem:isAny() && !argSem:isEmpty() && !argSem:isAny() && !tc:isAssignableSem(targetSem: elemSem, sourceSem: argSem) } then {
							local String is msg: tc:errText:errCannotAssignArg(
								label: 'position ' . (ai + 1),
								target: displayTarget,
								method: cd:name,
								fromType: argSem:toDisplayString(),
								toType: elemSem:toDisplayString()
							);
							tc:addError(line: tc:currentLine, msg: msg);
						}
					}
				}
			}
			return;
		}
		local SemType is valSem: SemTypes:ANY;
		if { p:paramType:params:length() >= 2 } then {
			valSem: tc:semTypeFromAst(t: p:paramType:params:get(index: 1));
			if { recvTypeParams:length() > 0 && recvTypeArgs:length() > 0 } then {
				valSem: tc:substituteSemType(rawSem: valSem, cls: recvCls, typeArgs: recvTypeArgs);
			}
		}
		local Map of String is fixedNames: Map();
		times pIdx { (Int is fni)
			fixedNames:set(key: params:get(index: fni):name, value: '1');
		}
		times cd:args:length() { (Int is ai)
			local NamedArg is a: cd:args:get(index: ai);
			if { a:name != '' && !fixedNames:has(key: a:name) } then {
				local SemType is argSem: a:value:getSemType();
				if { !valSem:isAny() && !argSem:isEmpty() && !argSem:isAny() && !tc:isAssignableSem(targetSem: valSem, sourceSem: argSem) } then {
					local String is msg: tc:errText:errCannotAssignArg(
						label: a:name,
						target: displayTarget,
						method: cd:name,
						fromType: argSem:toDisplayString(),
						toType: valSem:toDisplayString()
					);
					tc:addError(line: tc:currentLine, msg: msg);
				}
			}
		}
	}

	Function is validateArgsAgainstSignature(
		Expression is callExpr,
		[Parameter] is params,
		ClassInfo is recvCls,
		String is displayTarget,
		[SemType] is recvTypeArgs: [],
		[String] is methodTypeParams: []
	){
		local [NamedArg] is emptyArgs: [];
		local CallData is cd: match(on: callExpr, when: [
			Expression:Call: local Function of CallData(CallData is call){ return call; },
			else: { CallData(target: Expression:Unknown, name: '', args: emptyArgs) }
		]);
		if { params:length() == 0 } then {
			if { cd:args:length() > 0 && !tc:isBindingDeclaration(cls: recvCls) && displayTarget != 'Conditional' && displayTarget != 'Loops' } then {
				tc:addError(line: tc:currentLine, msg: "No signature of '{{displayTarget}}.{{cd:name}}' takes {{cd:args:length()}} argument(s).");
			}
			return;
		}
		if { !tc:isBindingDeclaration(cls: recvCls) && displayTarget != 'Conditional' && displayTarget != 'Loops' } then {
			checkUnknownNamedArgs(cd: cd, params: params, displayTarget: displayTarget);
		}
		local [String] is recvTypeParams: recvCls:typeParams;
		local Int is pIdx: 0;
		while { pIdx < params:length() } {
			local Parameter is p: params:get(index: pIdx);
			local String is pName: p:name;
			local String is pT: p:paramType:name;
			if { p:isVariadic } then {
				validateVariadicParam(
					cd: cd,
					params: params,
					p: p,
					pIdx: pIdx,
					recvCls: recvCls,
					displayTarget: displayTarget,
					recvTypeArgs: recvTypeArgs
				);
				return;
			}
			local SemType is pSem: tc:semTypeFromAst(t: p:paramType);
			if { recvTypeParams:length() > 0 && recvTypeArgs:length() > 0 } then {
				pSem: tc:substituteSemType(rawSem: pSem, cls: recvCls, typeArgs: recvTypeArgs);
			}
			local Boolean is isMethodGenericParam: false;
			if { methodTypeParams:length() > 0 } then {
				local Int is mtpi: 0;
				while { !isMethodGenericParam && mtpi < methodTypeParams:length() } {
					if { typeContainsParam(t: p:paramType, tp: methodTypeParams:get(index: mtpi)) } then {
						isMethodGenericParam: true;
					}
					mtpi++;
				}
			}
			local Boolean is isExternalGeneric: recvTypeArgs:length() == 0 && recvCls:name != tc:currentClassName
				&& tc:strListHas(xs: recvTypeParams, target: pSem:baseName());
			local Boolean is isUngroundedExternalGeneric: isMethodGenericParam || isExternalGeneric;
			if { isMethodGenericParam && methodTypeParams:length() > 0 } then {
				local Map of SemType is mBindings: unifyMethodTypeParams(params: params, cd: cd, methodTypeParams: methodTypeParams);
				local SemType is subP: pSem:substitute(subst: mBindings);
				local Boolean is stillUnbound: false;
				local Int is ui: 0;
				while { !stillUnbound && ui < methodTypeParams:length() } {
					if { typeContainsParam(t: subP:toAstType(), tp: methodTypeParams:get(index: ui)) } then {
						stillUnbound: true;
					}
					ui++;
				}
				if { !stillUnbound } then {
					pSem: subP;
					isUngroundedExternalGeneric: isExternalGeneric;
				}
			}
			if { !pSem:isAny() && !pSem:isEmpty() && !isUngroundedExternalGeneric } then {
				validateFixedParamArg(cd: cd, p: p, pIdx: pIdx, pSem: pSem, recvCls: recvCls, displayTarget: displayTarget);
			}
			pIdx: pIdx + 1;
		}
	}

	Function is validateFixedParamArg(
		CallData is cd,
		Parameter is p,
		Int is pIdx,
		SemType is pSem,
		ClassInfo is recvCls,
		String is displayTarget
	){
		local String is pName: p:name;
		local Expression is matchedValue: Expression:Unknown;
		local Boolean is found: false;
		local Int is ai: 0;
		while { !found && ai < cd:args:length() } {
			local NamedArg is a: cd:args:get(index: ai);
			if { pName != '' && a:name == pName } then {
				matchedValue: a:value;
				found: true;
			}
			ai++;
		}
		if { !found } then {
			local Int is posIdx: 0;
			while { !found && posIdx < cd:args:length() } {
				local NamedArg is a: cd:args:get(index: posIdx);
				if { a:name == '' && posIdx == pIdx } then {
					matchedValue: a:value;
					found: true;
				}
				posIdx++;
			}
		}
		if { found } then {
			local SemType is argSem: matchedValue:getSemType();
			if { !argSem:isEmpty() && !argSem:isAny() && !tc:isAssignableSem(targetSem: pSem, sourceSem: argSem) } then {
				local String is label: if({ pName != '' }, { pName }, { 'position ' . (pIdx + 1) });
				local String is msg: tc:errText:errCannotAssignArg(
					label: label,
					target: displayTarget,
					method: cd:name,
					fromType: argSem:toDisplayString(),
					toType: pSem:toDisplayString()
				);
				tc:addError(line: tc:currentLine, msg: msg);
			}
			return;
		}
		if { !p:hasDefault && !tc:isBindingDeclaration(cls: recvCls) } then {
			local String is msg: tc:errText:errMissingArg(paramName: pName, target: displayTarget, method: cd:name);
			tc:addError(line: tc:currentLine, msg: msg);
		}
	}

	## §I.2: resolves one same-name member group to the
	## overload the call selects, stamping expr:num. Candidates
	## are the same-name METHOD members of the nearest declaring ancestor
	## (all parents walked, first subtree wins). Stage 1 filters by arity
	## (all-positional) or name-set (all-named) — mixed calls are
	## rejected. Stage 2, among multiple survivors, filters by exact type
	## match. Exactly one candidate or a compile error; a single candidate
	## short-circuits (legacy semantics, assignability checked
	## downstream).
	##
	## @param className: The (possibly grounded) receiver class name.
	## @param methodName: The called member's name.
	## @param expr: The CALL expression, stamped on selection.
	## @return: The selected member, or an empty node when unresolved.
	Function of Boolean is matchesVariadicCandidate(Member is m, [NamedArg] is args, Boolean is allPos){
		local Parameter is vp: m:params:get(index: m:params:length() - 1);
		local Int is fixedCount: m:params:length() - 1;
		local Int is wantCount: args:length();
		if { allPos } then {
			if { vp:paramType:name != 'Array' && wantCount != 0 } then { return false; }
			local Boolean is fixedOk: true;
			local Int is pi: wantCount;
			while { fixedOk && pi < fixedCount } {
				if { !m:params:get(index: pi):hasDefault } then { fixedOk: false; }
				pi++;
			}
			return fixedOk;
		}
		if { vp:paramType:name != 'Map' } then { return false; }
		local Boolean is fixedMatch: true;
		local Int is fi: 0;
		while { fixedMatch && fi < fixedCount } {
			local Parameter is fp: m:params:get(index: fi);
			local Boolean is present: false;
			local Int is pai: 0;
			while { !present && pai < args:length() } {
				if { args:get(index: pai):name == fp:name } then { present: true; }
				pai++;
			}
			if { !present && !fp:hasDefault } then { fixedMatch: false; }
			fi++;
		}
		return fixedMatch;
	}

	Function of Boolean is matchesNamedOverloadCandidate(Member is m, [NamedArg] is args, Boolean is isScoped){
		local Boolean is namesMatch: true;
		local Int is nai: 0;
		while { namesMatch && nai < args:length() } {
			local NamedArg is a: args:get(index: nai);
			local Boolean is known: false;
			times m:params:length() { (Int is mpi)
				if { m:params:get(index: mpi):name == a:name } then {
					known: true;
				}
			}
			if { !known } then { namesMatch: false; }
			nai++;
		}
		if { !namesMatch } then { return false; }
		times m:params:length() { (Int is npIdx)
			local Parameter is p: m:params:get(index: npIdx);
			if { namesMatch && !(isScoped && npIdx == m:params:length() - 1) } then {
				local Boolean is present: false;
				local Int is pai: 0;
				while { !present && pai < args:length() } {
					if { args:get(index: pai):name == p:name } then { present: true; }
					pai++;
				}
				if { !present && !p:hasDefault } then { namesMatch: false; }
			}
		}
		return namesMatch;
	}

	Function of Boolean is matchesOverloadCandidate(Member is m, [NamedArg] is args, Boolean is allPos, Boolean is isScoped){
		local Boolean is hasVar: m:params:length() > 0 && m:params:get(index: m:params:length() - 1):isVariadic;
		if { hasVar && !isScoped } then {
			return matchesVariadicCandidate(m: m, args: args, allPos: allPos);
		}
		local Int is wantCount: args:length();
		if { m:params:length() < wantCount || (isScoped && m:params:length() != wantCount) } then {
			return false;
		}
		if { allPos } then {
			local Boolean is tailDefaulted: true;
			local Int is pi: wantCount;
			while { tailDefaulted && pi < m:params:length() } {
				if { !m:params:get(index: pi):hasDefault } then { tailDefaulted: false; }
				pi++;
			}
			return tailDefaulted;
		}
		return matchesNamedOverloadCandidate(m: m, args: args, isScoped: isScoped);
	}

	Function of Member is findSingleScopeSlot([Member] is group, Int is explicitCount, CallData is cd){
		local [Member] is slots: [];
		times group:length() { (Int is gi)
			local Member is m: group:get(index: gi);
			if { scopeSlotOk(m: m, explicitCount: explicitCount) } then {
				slots:push(item: m);
			}
		}
		if { slots:length() == 1 } then {
			local Member is sel: slots:get(index: 0);
			cd:overloadIndex: indexOfMember(group: group, m: sel);
			return sel;
		}
		return Member(kind: MemberKind:METHOD);
	}

	Function of Member is disambiguateOverloadSurvivors(
		[Member] is group,
		[Member] is survivors,
		[NamedArg] is args,
		CallData is cd,
		Expression is expr,
		Boolean is isScoped,
		String is baseName,
		String is methodName
	){
		local Member is none: (kind: MemberKind:METHOD);
		local [Member] is exact: [];
		times survivors:length() { (Int is si)
			local Member is m: survivors:get(index: si);
			if { exactTypeMatch(m: m, expr: expr) } then {
				exact:push(item: m);
			}
		}
		if { exact:length() == 1 } then {
			local Member is sel: exact:get(index: 0);
			if { isScoped && !scopeSlotOk(m: sel, explicitCount: args:length()) } then {
				tc:addError(line: tc:currentLine, msg: "The scoped region has no open scope slot in '{{baseName}}.{{methodName}}': every parameter is already bound (§as).");
				return none;
			}
			cd:overloadIndex: indexOfMember(group: group, m: sel);
			return sel;
		}
		if { isScoped && exact:length() == 0 } then {
			local Member is slotSel: findSingleScopeSlot(group: group, explicitCount: args:length(), cd: cd);
			if { slotSel:name != '' } then { return slotSel; }
		}
		if { exact:length() > 1 } then {
			local [Member] is exactArity: [];
			times exact:length() { (Int is ei)
				local Member is m: exact:get(index: ei);
				if { m:params:length() == args:length() } then { exactArity:push(item: m); }
			}
			if { exactArity:length() == 1 } then {
				local Member is sel: exactArity:get(index: 0);
				if { isScoped && !scopeSlotOk(m: sel, explicitCount: args:length()) } then {
					tc:addError(line: tc:currentLine, msg: "The scoped region has no open scope slot in '{{baseName}}.{{methodName}}': every parameter is already bound (§as).");
					return none;
				}
				cd:overloadIndex: indexOfMember(group: group, m: sel);
				return sel;
			}
			tc:addError(line: tc:currentLine, msg: "Ambiguous call to '{{baseName}}.{{methodName}}': the arguments match multiple overloads; use named arguments (§I.2).");
			return none;
		}
		local Array of String is argTypeParts: Array();
		times args:length() { (Int is ati)
			local String is at: args:get(index: ati):value:getSemType():toKey();
			if { at == '' } then { at: 'Any'; }
			argTypeParts:add(item: at);
		}
		local String is argTypes: argTypeParts:join(separator: ', ');
		tc:addError(line: tc:currentLine, msg: "No exact overload of '{{baseName}}.{{methodName}}' for ({{argTypes}}); cast the arguments or give the signatures distinct names (§I.2).");
		return none;
	}

	Function of Member is selectOverload(String is className, String is methodName, Expression is expr){
		local Member is none: (kind: MemberKind:METHOD);
		local String is baseName: tc:memberLookupRoot(className: className);
		local [Member] is group: [];
		local Array of String is ownerAcc: Array();
		collectOverloadGroup(className: baseName, methodName: methodName, acc: group, ownerAcc: ownerAcc);
		if { group:length() == 0 } then { return none; }
		local [NamedArg] is emptyArgs: [];
		local CallData is cd: match(on: expr, when: [
			Expression:Call: local Function of CallData(CallData is call){ return call; },
			else: { CallData(target: Expression:Unknown, name: '', args: emptyArgs) }
		]);
		local [NamedArg] is args: cd:args;
		local Boolean is isScoped: cd:scopedRemainder;
		if { isScoped } then {
			local [NamedArg] is sliced: [];
			times (cd:args:length() - 1) { (Int is si)
				sliced:push(item: cd:args:get(index: si));
			}
			args: sliced;
		}
		local Boolean is allPos: true;
		local Boolean is allNamed: true;
		times args:length() { (Int is aIdx)
			if { args:get(index: aIdx):name == '' } then { allNamed: false; } else { allPos: false; }
		}
		if { !allPos && !allNamed } then {
			return resolveMixedOverload(
				group: group, args: args, cd: cd, isScoped: isScoped,
				baseName: baseName, methodName: methodName
			);
		}
		if { group:length() == 1 } then {
			local Member is only: group:get(index: 0);
			if { isScoped && !scopeSlotOk(m: only, explicitCount: args:length()) } then {
				tc:addError(line: tc:currentLine, msg: "The scoped region requires exactly one unbound Function parameter at the end of '{{baseName}}.{{methodName}}' (§as).");
				return none;
			}
			cd:overloadIndex: 0;
			return only;
		}
		if { allNamed && hasDuplicateNamedArg(args: args) } then {
			tc:addError(line: tc:currentLine, msg: "Duplicate named argument in call to '{{baseName}}.{{methodName}}'.");
			return none;
		}
		local [Member] is survivors: [];
		times group:length() { (Int is gi)
			local Member is m: group:get(index: gi);
			if { matchesOverloadCandidate(m: m, args: args, allPos: allPos, isScoped: isScoped) } then {
				survivors:push(item: m);
			}
		}
		if { survivors:length() == 0 && isScoped } then {
			local Member is slotSel: findSingleScopeSlot(group: group, explicitCount: args:length(), cd: cd);
			if { slotSel:name != '' } then { return slotSel; }
		}
		if { survivors:length() == 0 } then {
			if { allPos } then {
				tc:addError(line: tc:currentLine, msg: "No signature of '{{baseName}}.{{methodName}}' takes {{args:length()}} argument(s).");
			} else {
				tc:addError(line: tc:currentLine, msg: "No signature of '{{baseName}}.{{methodName}}' matches the named arguments.");
			}
			return none;
		}
		if { survivors:length() == 1 } then {
			local Member is sel: survivors:get(index: 0);
			if { isScoped && !scopeSlotOk(m: sel, explicitCount: args:length()) } then {
				tc:addError(line: tc:currentLine, msg: "The scoped region has no open scope slot in '{{baseName}}.{{methodName}}': every parameter is already bound (§as).");
				return none;
			}
			cd:overloadIndex: indexOfMember(group: group, m: sel);
			return sel;
		}
		return disambiguateOverloadSurvivors(
			group: group,
			survivors: survivors,
			args: args,
			cd: cd,
			expr: expr,
			isScoped: isScoped,
			baseName: baseName,
			methodName: methodName
		);
	}

	## Resolves a call mixing named and unnamed arguments:
	## 1. Argument count must exactly match parameter count (no defaults or variadics).
	## 2. All named arguments are bound first (must exist and be unique).
	## 3. Each unnamed argument slots left-to-right into the first unbound parameter
	##    whose declared type accepts the argument's type.
	## On a unique match, unnamed arguments are stamped with their bound parameter
	## names so downstream checking and IR lowering see a standard named call.
	local Function of [Int] is bindMixedCandidateArgs(Member is m, [NamedArg] is args){
		local [Int] is fail: [];
		if { m:params:length() != args:length() } then { return fail; }
		if { m:params:length() > 0 && m:params:get(index: m:params:length() - 1):isVariadic } then {
			return fail;
		}
		local Int is pCount: m:params:length();
		local [Boolean] is bound: [];
		times pCount { (Int is _bi) bound:push(item: false); }
		local [Int] is argToParam: [];
		times args:length() { (Int is _ai) argToParam:push(item: -1); }

		# Pass 1: assign all named arguments first.
		times args:length() { (Int is ai)
			local NamedArg is a: args:get(index: ai);
			if { a:name != '' } then {
				local Int is foundPi: -1;
				times pCount { (Int is pi)
					if { foundPi < 0 && m:params:get(index: pi):name == a:name } then {
						foundPi: pi;
					}
				}
				if { foundPi < 0 || bound:get(index: foundPi) } then { return fail; }
				bound:set(index: foundPi, item: true);
				argToParam:set(index: ai, item: foundPi);
			}
		}

		# Pass 2: slot each unnamed argument into the first unbound parameter of matching type.
		times args:length() { (Int is ai)
			local NamedArg is a: args:get(index: ai);
			if { a:name == '' } then {
				local SemType is argSem: a:value:getSemType();
				local Int is foundPi: -1;
				times pCount { (Int is pi)
					if { foundPi < 0 && !bound:get(index: pi) } then {
						local SemType is pSem: tc:semTypeFromAst(t: m:params:get(index: pi):paramType);
						if { !pSem:isEmpty() && !argSem:isEmpty() && tc:isAssignableSem(targetSem: pSem, sourceSem: argSem) } then {
							foundPi: pi;
						}
					}
				}
				if { foundPi < 0 } then { return fail; }
				bound:set(index: foundPi, item: true);
				argToParam:set(index: ai, item: foundPi);
			}
		}
		return argToParam;
	}

	local Function of Member is resolveMixedOverload(
		[Member] is group,
		[NamedArg] is args,
		CallData is cd,
		Boolean is isScoped,
		String is baseName,
		String is methodName
	){
		local Member is none: (kind: MemberKind:METHOD);
		if { isScoped } then {
			tc:addError(line: tc:currentLine, msg: "Mixed positional and named arguments are not supported with scoped calls to '{{baseName}}.{{methodName}}'.");
			return none;
		}
		if { hasDuplicateNamedArg(args: args) } then {
			tc:addError(line: tc:currentLine, msg: "Duplicate named argument in call to '{{baseName}}.{{methodName}}'.");
			return none;
		}
		local [Member] is survivors: [];
		local [[Int]] is mappings: [];
		times group:length() { (Int is gi)
			local Member is m: group:get(index: gi);
			local [Int] is mapping: bindMixedCandidateArgs(m: m, args: args);
			if { mapping:length() == args:length() } then {
				survivors:push(item: m);
				mappings:push(item: mapping);
			}
		}
		if { survivors:length() == 0 } then {
			tc:addError(line: tc:currentLine, msg: "No signature of '{{baseName}}.{{methodName}}' matches the mixed arguments (mixed calls require exact argument count and matching types without defaults).");
			return none;
		}
		if { survivors:length() > 1 } then {
			tc:addError(line: tc:currentLine, msg: "Ambiguous call to '{{baseName}}.{{methodName}}': the mixed arguments match multiple overloads; use named arguments (§I.2).");
			return none;
		}
		local Member is sel: survivors:get(index: 0);
		local [Int] is selMap: mappings:get(index: 0);
		local [NamedArg] is canonical: [];
		times args:length() { (Int is ai)
			local NamedArg is orig: args:get(index: ai);
			local Int is pIdx: selMap:get(index: ai);
			local String is pName: sel:params:get(index: pIdx):name;
			canonical:push(item: NamedArg(name: pName, value: orig:value));
		}
		cd:args: canonical;
		cd:overloadIndex: indexOfMember(group: group, m: sel);
		return sel;
	}

	Function of Boolean is hasDuplicateNamedArg([NamedArg] is args){
		local Boolean is dupArg: false;
		local Int is ai: 0;
		while { !dupArg && ai < args:length() } {
			local String is aName: args:get(index: ai):name;
			if { aName != '' } then {
				local Int is aj: ai + 1;
				while { !dupArg && aj < args:length() } {
					if { aName == args:get(index: aj):name } then {
						dupArg: true;
					}
					aj++;
				}
			}
			ai++;
		}
		return dupArg;
	}
	## Collects the same-name METHOD members of the nearest declaring
	## ancestor: the first subtree (class, then parents in declaration
	## order) that declares the name wins; deeper walk stops there.
	## Walks every parent (multiple inheritance), first-wins.
	##
	## @param className: The class to start from.
	## @param methodName: The member name.
	## @param visited: The visited-class set — the walk marks on entry
## and terminates on revisit (any depth, cycles included).

	## @param acc: The collected group (nearest-declaration semantics).
	## @param ownerAcc: The declaring class name accumulator (reference).
	Function is collectOverloadGroup(
		String is className,
		String is methodName,
		Map of String is visited: Map(),
		[Member] is acc,
		Array of String is ownerAcc
	){
		if { ownerAcc:length() > 0 || acc:length() > 0 || className == '' || className == 'Any' || visited:has(key: className) } then {
			return;
		}
		visited:set(key: className, value: 'true');
		# the qualified nested-class name walks the inner class
		# itself; container forms don't resolve qualified and fall back to
		# the bare root.
		local ClassInfo is cls: tc:findClass(name: className);
		if { cls:name == '' } then {
			cls: tc:findClass(name: tc:memberLookupRoot(className: className));
		}
		if { cls:name == '' } then {
			return;
		}
		times cls:members:length() { (Int is mi)
			local Member is m: cls:members:get(index: mi);
			# Instance overloads are held-blind: the
			# class-name prefix reaches exactly the held members.
			if { m:kind == MemberKind:METHOD && m:name == methodName && !m:hasModifier(kw: Keyword:HELD) } then {
				acc:push(item: m);
			}
		}
		if { acc:length() > 0 } then {
			# the owner's qualified identity — the bare name of a
			# nested class is not unique across outers.
			ownerAcc:add(item: cls:qualifiedName());
			return;
		}
		each cls:baseClasses { (String is baseName)
			local ClassInfo is bCls: tc:findBaseClass(childCls: cls, baseName: baseName);
			if { bCls:name != '' } then {
				collectOverloadGroup(className: tc:classLookupKey(cls: bCls), methodName: methodName, visited: visited, acc: acc, ownerAcc: ownerAcc);
			}
		}
	}

	## §as: true when [m]'s last parameter is the open scope
	## slot — exactly [explicitCount] parameters precede it and the slot is
	## Function-typed (the remainder is a closure).
	##
	## @param m: The candidate overload.
	## @param explicitCount: The explicit argument count.
	## @return: true when the scope slot is open and valid.
	Function of Boolean is scopeSlotOk(Member is m, Int is explicitCount){
		if { m:params:length() != explicitCount + 1 } then {
			return false;
		}
		local Parameter is slot: m:params:get(index: m:params:length() - 1);
		return slot:paramType:name == 'Function';
	}

	Function of Boolean is isUnboundTypeIdent(String is tp, ClassInfo is cls){
		if { tp == '' || tc:isBuiltinTypeName(t: tp) || tc:isRegisteredClassName(name: tp) || tc:isSimpleEnumName(name: tp) } then {
			return false;
		}
		if { tc:strListHas(xs: cls:typeParams, target: tp) } then {
			return false;
		}
		return true;
	}

	Function is collectUnboundTypeIdents(Type is t, ClassInfo is cls, Array of String is out){
		if { !t:isReadOnly() && !t:isQueue() && !t:isAtomic() && !t:isLocked() && t:name != '|'
			&& isUnboundTypeIdent(tp: t:name, cls: cls) && out:indexOf(search: t:name, default: -1) < 0 } then {
			out:add(item: t:name);
		}
		times t:params:length() { (Int is pi)
			collectUnboundTypeIdents(t: t:params:get(index: pi), cls: cls, out: out);
		}
		times t:fnParams:length() { (Int is fi)
			collectUnboundTypeIdents(t: t:fnParams:get(index: fi), cls: cls, out: out);
		}
	}

	## Detects a valid method-level type parameter on [m] in [cls]: an unbound
	## identifier that appears in at least one parameter type AND in at least
	## one other parameter type or the method's return type. A single-position
	## unknown identifier is NOT a method type parameter (it is an unknown/typo'd type).
	local Function of Boolean is typeContainsParam(Type is t, String is tp){
		if { t:name == tp } then { return true; }
		local Boolean is found: false;
		local Int is i: 0;
		while { !found && i < t:params:length() } {
			if { typeContainsParam(t: t:params:get(index: i), tp: tp) } then { found: true; }
			i++;
		}
		local Int is fi: 0;
		while { !found && fi < t:fnParams:length() } {
			if { typeContainsParam(t: t:fnParams:get(index: fi), tp: tp) } then { found: true; }
			fi++;
		}
		return found;
	}

	local Function of Map of SemType is unifyMethodTypeParams([Parameter] is params, CallData is cd, [String] is methodTypeParams){
		local Map of Boolean is mTpSet: Map();
		times methodTypeParams:length() { (Int is ti)
			mTpSet:set(key: methodTypeParams:get(index: ti), value: true);
		}
		local Map of SemType is mBindings: Map();
		times params:length() { (Int is posIdx)
			local Parameter is p: params:get(index: posIdx);
			local Expression is bound: Expression:Unknown;
			local Boolean is found: false;
			if { p:name != '' } then {
				local Int is ai: 0;
				while { !found && ai < cd:args:length() } {
					local NamedArg is a: cd:args:get(index: ai);
					if { a:name == p:name } then {
						bound: a:value;
						found: true;
					}
					ai++;
				}
			}
			if { !found && posIdx < cd:args:length() } then {
				local NamedArg is pa: cd:args:get(index: posIdx);
				if { pa:name == '' } then {
					bound: pa:value;
					found: true;
				}
			}
			if { found && !bound:getSemType():isEmpty() } then {
				local SemType is pSem: tc:semTypeFromAst(t: p:paramType);
				local Boolean is unified: pSem:unify(concrete: bound:getSemType(), typeParams: mTpSet, bindings: mBindings);
				if { !unified && bound:getSemType():isNamed() } then {
					local ClassInfo is bCls: tc:findClass(name: bound:getSemType():baseName());
					times bCls:baseTypeNodes:length() { (Int is bni)
						if { !unified } then {
							local SemType is bNodeSem: tc:semTypeFromAst(t: bCls:baseTypeNodes:get(index: bni));
							unified: pSem:unify(concrete: bNodeSem, typeParams: mTpSet, bindings: mBindings);
						}
					}
				}
			}
		}
		return mBindings;
	}

	Function of [String] is detectMethodTypeParamsForMember(Member is m, ClassInfo is cls){
		local [String] is result: [];
		if { m:name == '' || m:kind != MemberKind:METHOD } then {
			return result;
		}
		local Map of Boolean is seenTp: Map();
		times m:explicitTypeParams:length() { (Int is epi)
			local String is etp: m:explicitTypeParams:get(index: epi);
			if { etp != '' && !seenTp:has(key: etp) } then {
				seenTp:set(key: etp, value: true);
				result:push(item: etp);
			}
		}
		local Map of Int is paramCounts: Map();
		local [String] is order: [];
		times m:params:length() { (Int is mpi)
			local Parameter is p: m:params:get(index: mpi);
			local Array of String is idents: Array();
			collectUnboundTypeIdents(t: p:paramType, cls: cls, out: idents);
			idents:each(action: local Function(String is id){
				if { !paramCounts:has(key: id) } then { order:push(item: id); }
				paramCounts:set(key: id, value: paramCounts:get(key: id, default: 0) + 1);
			});
		}
		local Array of String is retIdents: Array();
		collectUnboundTypeIdents(t: m:memberType, cls: cls, out: retIdents);
		times order:length() { (Int is oi)
			local String is id: order:get(index: oi);
			local Int is cnt: paramCounts:get(key: id, default: 0);
			if { !seenTp:has(key: id) && (cnt >= 2 || retIdents:indexOf(search: id, default: -1) >= 0) } then {
				seenTp:set(key: id, value: true);
				result:push(item: id);
			}
		}
		return result;
	}

	Function of String is detectMethodTypeParamForMember(Member is m, ClassInfo is cls){
		local [String] is tps: detectMethodTypeParamsForMember(m: m, cls: cls);
		return if({ tps:length() > 0 }, { tps:get(index: 0) }, { '' });
	}

	Function of Boolean is isMethodTypeParam(
		String is tp,
		Member is m: (kind: MemberKind:METHOD),
		ClassInfo is cls: (name: '', baseClass: '', members: [])
	){
		local ClassInfo is effCls: if({ cls:name != '' }, { cls }, { tc:currentClassDef });
		if { !isUnboundTypeIdent(tp: tp, cls: effCls) } then {
			return false;
		}
		if { m:name != '' } then {
			local [String] is tps: detectMethodTypeParamsForMember(m: m, cls: effCls);
			return tc:strListHas(xs: tps, target: tp);
		}
		return tc:currentMethodTypeParams:has(key: tp);
	}

	## True when every argument's inferred type equals the bound
	## parameter's declared type (positional by index, named by name).
	##
	## @param m: The candidate overload.
	## @param expr: The CALL expression.
	## @return: true when all argument types match exactly.
	Function of Boolean is matchParamArgExact(Member is m, Parameter is p, CallData is cd, Int is posIdx){
		if { p:isVariadic } then { return true; }
		local Expression is bound: Expression:Unknown;
		local Boolean is found: false;
		if { p:name != '' } then {
			local Int is ai: 0;
			while { !found && ai < cd:args:length() } {
				local NamedArg is a: cd:args:get(index: ai);
				if { a:name == p:name } then {
					bound: a:value;
					found: true;
				}
				ai++;
			}
		}
		if { !found && posIdx < cd:args:length() } then {
			local NamedArg is pa: cd:args:get(index: posIdx);
			if { pa:name == '' } then {
				bound: pa:value;
				found: true;
			}
		}
		if { !found } then { return p:hasDefault; }
		local SemType is pSem: tc:semTypeFromAst(t: p:paramType);
		local SemType is boundSem: bound:getSemType();
		if { boundSem:isEmpty() } then { return false; }
		if { boundSem:equals(other: pSem) } then { return true; }
		if { p:paramType:isGeneric() && boundSem:baseName() == p:paramType:name } then { return true; }
		if { pSem:hasFunctionReturn() && boundSem:hasFunctionReturn() } then {
			local String is pRet: pSem:functionReturn():baseName();
			local SemType is bRetSem: boundSem:functionReturn();
			if { isMethodTypeParam(tp: pRet, m: m) && !bRetSem:isEmpty() && !bRetSem:isVoid() } then {
				return true;
			}
		}
		if { pSem:isUnion() && tc:isAssignableSem(targetSem: pSem, sourceSem: boundSem) } then { return true; }
		if { pSem:isFunction() && boundSem:isFunction() && tc:isAssignableSem(targetSem: pSem, sourceSem: boundSem) } then {
			return true;
		}
		local Boolean is bareFnTarget: pSem:isFunction() && !pSem:hasFunctionReturn() && !pSem:hasFunctionParams();
		if { bareFnTarget && boundSem:isFunction() && boundSem:functionReturn():isAny() } then { return true; }
		if { isMethodTypeParam(tp: p:paramType:name, m: m) && !boundSem:isVoid() } then { return true; }
		return false;
	}

	Function of Boolean is exactTypeMatch(Member is m, Expression is expr){
		local [NamedArg] is emptyArgs: [];
		local CallData is cd: match(on: expr, when: [
			Expression:Call: local Function of CallData(CallData is call){ return call; },
			else: { CallData(target: Expression:Unknown, name: '', args: emptyArgs) }
		]);
		local Boolean is allMatch: true;
		local Int is posIdx: 0;
		while { allMatch && posIdx < m:params:length() } {
			local Parameter is p: m:params:get(index: posIdx);
			if { !matchParamArgExact(m: m, p: p, cd: cd, posIdx: posIdx) } then {
				allMatch: false;
			}
			posIdx: posIdx + 1;
		}
		return allMatch;
	}

	## The 0-based position of [m] within [group] (identity compare).
	##
	## @param group: The same-name member group.
	## @param m: The selected member.
	## @return: The overload index.
	Function of Int is indexOfMember([Member] is group, Member is m){
		local Int is hit: 0;
		times group:length() { (Int is idx)
			if { group:get(index: idx) == m } then {
				hit: idx;
			}
		}
		return hit;
	}

	## The selected overload's return type. Single-member names keep the
	## legacy lookup (of-form handling, substitution); overloaded names
	## substitute against the selected member directly (colon-form
	## grounding).
	##
	## @param className: The (possibly grounded) receiver class name.
	## @param selected: The stamped, selected member.
	## @param expr: The CALL expression (for method-level type parameter substitution).
	## @return: The resolved return type.
	Function of SemType is selectedReturnSem(SemType is recvSem, Member is selected, Expression is expr: Expression:Unknown){
		local String is baseName: tc:memberLookupRoot(className: recvSem:toKey());
		local [Member] is group: [];
		local Array of String is ownerAcc: Array();
		collectOverloadGroup(className: baseName, methodName: selected:name, acc: group, ownerAcc: ownerAcc);
		local String is ownerName: if({ ownerAcc:length() > 0 }, { ownerAcc:get(index: 0) }, { baseName });
		local ClassInfo is ownerCls: tc:findClass(name: ownerName);
		local SemType is origRawSem: tc:semReturnTypeFromAst(t: selected:memberType);
		local SemType is rawSem: origRawSem;
		local Boolean is substitutedMethodTp: false;
		local [String] is mTps: detectMethodTypeParamsForMember(m: selected, cls: ownerCls);
		local [NamedArg] is emptyArgs: [];
		local CallData is cd: match(on: expr, when: [
			Expression:Call: local Function of CallData(CallData is call){ return call; },
			else: { CallData(target: Expression:Unknown, name: '', args: emptyArgs) }
		]);
		if { cd:args:length() > 0 && !rawSem:isEmpty() && mTps:length() > 0 } then {
			local Map of SemType is mBindings: unifyMethodTypeParams(params: selected:params, cd: cd, methodTypeParams: mTps);
			if { mBindings:keys():length() > 0 } then {
				local String is gmOwnerKey: if({ ownerCls:name != '' }, { tc:classLookupKey(cls: ownerCls) }, { ownerName });
				tc:groundedGenericMethods:set(key: "{{gmOwnerKey}}:{{selected:name}}", value: true);
				rawSem: rawSem:substitute(subst: mBindings);
				substitutedMethodTp: !rawSem:equals(other: origRawSem);
			}
		}
		if { group:length() <= 1 || ownerAcc:length() == 0 } then {
			if { substitutedMethodTp } then {
				return rawSem;
			}
			return tc:lookupMethodReturnSem(recvSem: recvSem, methodName: selected:name);
		}
		if { ownerCls:name == '' } then {
			return SemTypes:EMPTY;
		}
		return tc:substituteSemType(rawSem: rawSem, cls: ownerCls, typeArgs: recvSem:allArgs());
	}


	## The stamped member for a call: the idx-th same-name METHOD member at
	## the nearest declaring ancestor (idx below zero resolves as the
	## first — the legacy single-member shape).
	##
	## @param className: The receiver base class name.
	## @param methodName: The called member's name.
	## @param idx: The stamped overload index.
	## @return: The member, or an empty node when absent.
	Function of Member is lookupOverloadedMember(String is className, String is methodName, Int is idx){
		local Member is none: (kind: MemberKind:METHOD);
		local [Member] is group: [];
		local Array of String is ownerAcc: Array();
		collectOverloadGroup(className: tc:memberLookupRoot(className: className), methodName: methodName, acc: group, ownerAcc: ownerAcc);
		if { group:length() == 0 } then {
			return none;
		}
		local Int is use: idx;
		if { use < 0 } then {
			use: 0;
		}
		if { use >= group:length() } then {
			use: group:length() - 1;
		}
		local Member is cand: group:get(index: use);
		return cand;
	}
}
