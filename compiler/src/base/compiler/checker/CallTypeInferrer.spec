#! Package base:compiler:checker
#! Extracted TypeChecker subsystem: CallTypeInferrer.

Class is CallTypeInferrer{
	replace [String] is namespace: ['base', 'compiler', 'checker'];

	merge [[String]] is using: [
		['base', 'compiler', 'ast', [Type, SemType, Expression, CallData, ControlKind, Statement, Parameter, Member, MemberKind, ClassInfo, NamedArg, Primitive]],
		['base', 'compiler', 'checker', [TypeChecker, CheckerScopeState, ExprTypeInferrer, ThreadingChecker]],
		['base', 'compiler', 'checker', as SemTypes()],
		['base', 'compiler', 'plugin', PluginRegistry],
		['base', 'struct', [Array, Map]],
		['base', 'iterator'],
		['base', 'sys', as Output()]
	];

	TypeChecker is tc;
	Boolean is bareSelfStop: false;

	replace Function is init(TypeChecker is tc){
		:tc: tc;
	}

	Function is validateCallReceiverModel(String is recvName, CallData is call, Boolean is targetIsPath, [String] is targetPathSegs){
		if { recvName != '' && call:name != 'init' } then {
			local Boolean is isSysinternalPath: targetIsPath && tc:strListHas(xs: targetPathSegs, target: 'sysinternal');
			local Boolean is isTypeLevel: isSysinternalPath || tc:isSimpleEnumName(name: recvName)
				|| tc:isPrimitive(t: recvName) || recvName == 'Array' || recvName == 'Map' || recvName == 'Table'
				|| recvName == 'List' || recvName == 'Str' || recvName == 'String'
				|| recvName == 'Function' || recvName == 'LoopControl'
				|| tc:bindings:isClassModelEnum(c: tc:findClass(name: recvName));
			if { tc:findHeldMethod(className: recvName, methodName: call:name):name != '' } then {
				isTypeLevel: true;
			}
			if { !isTypeLevel } then {
				if { !tc:isAsImportedInherited(className: recvName) } then {
					if { recvName == tc:currentClassName } then {
						tc:addError(line: tc:currentLine, msg: "Cannot call members of '{{recvName}}' through the class name inside '{{recvName}}' itself; use : (§2.2).");
					} else {
						tc:addError(line: tc:currentLine, msg: "Members of '{{recvName}}' are callable only through an instance; instance-import it ('as {{recvName}}()') (§I.6).");
					}
				}
			}
		}
		if { recvName == '' && call:name == 'init' } then {
			tc:addError(line: tc:currentLine, msg: '\'init\' is construct-only; call it on the class name (E7).');
		}
	}

	Function of SemType is inferMatchCall(Expression is expr, CallData is call, SemType is expected, Boolean is targetIsSelf){
		if { targetIsSelf } then {
			call:bareProvider: 'Conditional';
		}
		call:controlKind: ControlKind:BRANCH_MATCH;
		tc:lastMatchExhaustive: false;
		local Expression is matchSubj: Expression:Unknown;
		local Expression is matchArms: Expression:Unknown;
		local Expression is matchDefault: Expression:Unknown;
		local Boolean is hasMatchSubj: false;
		local Boolean is hasMatchArms: false;
		local Boolean is hasMatchDefault: false;
		local Boolean is matchArmsIsMap: false;
		times call:args:length() { (Int is mai)
			local NamedArg is arg: call:args:get(index: mai);
			if { arg:name == 'on' } then {
				matchSubj: arg:value;
				hasMatchSubj: true;
			}
			if { arg:name == 'when' } then {
				matchArms: arg:value;
				hasMatchArms: true;
			}
			if { arg:name == 'default' } then {
				matchDefault: arg:value;
				hasMatchDefault: true;
			}
		}
		if { !hasMatchArms && !hasMatchSubj && call:args:length() >= 1 } then {
			if { call:args:length() == 1 } then {
				matchArms: call:args:get(index: 0):value;
				hasMatchArms: true;
			} else {
				matchSubj: call:args:get(index: 0):value;
				hasMatchSubj: true;
				matchArms: call:args:get(index: 1):value;
				hasMatchArms: true;
				if { call:args:length() >= 3 } then {
					matchDefault: call:args:get(index: 2):value;
					hasMatchDefault: true;
				}
			}
		}
		if { hasMatchArms } then {
			match matchArms when [
				Expression:MapLit: local Function([Expression] is keys, [Expression] is values){
					matchArmsIsMap: true;
				}
			] default {}
		}
		if { matchArmsIsMap } then {
			local Boolean is defaultActive: hasMatchDefault && tc:isNonEmptyMatchDefault(expr: matchDefault);
			if { hasMatchSubj } then {
				local SemType is matchSem: tc:checkMatchArms(
					subj: matchSubj,
					arms: matchArms,
					expected: expected,
					defaultArm: matchDefault,
					hasDefault: defaultActive,
					hasExplicitDefault: hasMatchDefault
				);
				call:isTotalBranch: tc:lastMatchExhaustive;
				expr:setSemType(st: matchSem);
				return matchSem;
			}
			local SemType is predSem: tc:checkPredicateArms(arms: matchArms, expected: expected, defaultArm: matchDefault, hasDefault: defaultActive);
			expr:setSemType(st: predSem);
			return predSem;
		}
		if { !hasMatchSubj && hasMatchArms } then {
			tc:addError(line: tc:currentLine, msg: 'A predicate match table is compile-time: the keys are closures and the scan order matters — write the arm table as a literal.');
			expr:setSemType(st: SemTypes:ANY);
			return SemTypes:ANY;
		}
		return SemTypes:EMPTY;
	}

	Function of SemType is unifyValueBranchTypes(Expression is expr){
		local SemType is thenSem: SemTypes:EMPTY;
		local SemType is elseSem: SemTypes:EMPTY;
		match expr:argValue(index: 1) when [
			Expression:AnonFn: local Function(Type is rt, [Parameter] is ps, [Statement] is bd){
				thenSem: tc:semReturnTypeFromAst(t: rt);
			}
		] default {}
		match expr:argValue(index: 2) when [
			Expression:AnonFn: local Function(Type is rt, [Parameter] is ps, [Statement] is bd){
				elseSem: tc:semReturnTypeFromAst(t: rt);
			}
		] default {}
		if { thenSem:isEmpty() || thenSem:isVoid() || elseSem:isEmpty() || elseSem:isVoid() } then {
			tc:addError(line: tc:currentLine, msg: tc:errText:errBranchRequiresExpressions());
			return SemTypes:VOID;
		}
		if { !tc:isAssignableSem(targetSem: thenSem, sourceSem: elseSem) && !tc:isAssignableSem(targetSem: elseSem, sourceSem: thenSem) } then {
			tc:addError(line: tc:currentLine, msg: tc:errText:errBranchMismatchedTypes(thenType: thenSem:toDisplayString(), elseType: elseSem:toDisplayString()));
			return thenSem;
		}
		return if({ thenSem:isAny() }, { elseSem }, { thenSem });
	}

	local Function of SemType is expectedArgForBareIfCall(String is provider, CallData is call, NamedArg is arg, Int is argIdx){
		local SemType is bareArgExp: SemTypes:EMPTY;
		local Member is bpCallee: tc:lookupAnyMember(className: provider, methodName: call:name);
		if { bpCallee:name != '' } then {
			local Int is bpIdx: 0;
			while { bpIdx < bpCallee:params:length() && bareArgExp:isEmpty() } {
				local Parameter is bcp: bpCallee:params:get(index: bpIdx);
				local Boolean is bpHit: if({ arg:name != '' }, { bcp:name == arg:name }, { bpIdx == argIdx });
				if { bpHit && bcp:paramType:name != '' && bcp:paramType:name != Primitive:VOID:value() } then {
					bareArgExp: tc:semReturnTypeFromAst(t: bcp:paramType);
				}
				bpIdx++;
			}
		}
		return if({ bareArgExp:isEmpty() }, { SemTypes:ANY }, { bareArgExp });
	}

	## Resolves the declared [SemType] of the parameter matching [arg] at [argIdx] on [provider]:[call:name].
	local Function of SemType is resolveProviderArgParamSem(String is provider, CallData is call, NamedArg is arg, Int is argIdx, Boolean is hasLoopVars: false){
		local Member is m: tc:lookupAnyMember(className: provider, methodName: call:name);
		if { m:kind != MemberKind:METHOD } then { return SemTypes:EMPTY; }
		if { arg:name != '' } then {
			local Int is pi: 0;
			while { pi < m:params:length() } {
				if { m:params:get(index: pi):name == arg:name } then {
					return tc:semTypeFromAst(t: m:params:get(index: pi):paramType);
				}
				pi++;
			}
		}
		local Int is effIdx: if({ hasLoopVars }, { argIdx - 1 }, { argIdx });
		if { effIdx >= 0 && effIdx < m:params:length() } then {
			return tc:semTypeFromAst(t: m:params:get(index: effIdx):paramType);
		}
		return SemTypes:EMPTY;
	}

	local Function of Boolean is registerBareLoopVars(CallData is call){
		local Boolean is bareHasLoopVars: false;
		times call:args:length() { (Int is blvi)
			local NamedArg is arg: call:args:get(index: blvi);
			match arg:value when [
				Expression:AnonFn: local Function(Type is _rt, [Parameter] is ps, [Statement] is bd){
					if { ps:length() > 0 && bd:length() == 0 } then {
						bareHasLoopVars: true;
						times ps:length() { (Int is psi)
							local Parameter is p: ps:get(index: psi);
							local SemType is pSem: tc:semTypeFromAst(t: p:paramType);
							if { p:hasDefault } then { tc:inferExpressionType(expr: p:defaultExpr, expected: pSem); }
							tc:localVars:set(key: p:name, value: pSem);
							if { tc:inLazyBlock } then { tc:lazyLocalVars:set(key: p:name, value: true); }
						}
					}
				}
			] default {}
		}
		times call:args:length() { (Int is barePos)
			local NamedArg is arg: call:args:get(index: barePos);
			local SemType is pSem: resolveProviderArgParamSem(
				provider: 'Loops', call: call, arg: arg, argIdx: barePos, hasLoopVars: bareHasLoopVars
			);
			local Boolean is bareClosureSlot: pSem:isFunction() || (arg:name == '' && barePos > 0);
			if { bareHasLoopVars && bareClosureSlot } then {
				local Boolean is valIsAnon: match(on: arg:value, when: [
					Expression:AnonFn: local Function of Boolean(Type is _rt, [Parameter] is _ps, [Statement] is _bd){ return true; },
					else: { false }
				]);
				if { !valIsAnon } then { tc:addError(line: tc:currentLine, msg: tc:errText:errLoopVarsClosureLiteral()); }
			}
		}
		return bareHasLoopVars;
	}

	local Function is inferBareLoopsArgs(CallData is call, String is provider, Boolean is bareIsBranch, Boolean is bareHasLoopVars){
		local CheckerScopeState is savedLoop: tc:saveScopeState();
		if { tc:narrowedVars:keys():length() > 0 } then {
			local Map of Boolean is loopAssigned: Map();
			local ThreadingChecker is thc: (tc: tc);
			times call:args:length() { (Int is ai)
				match call:args:get(index: ai):value when [
					Expression:AnonFn: local Function(Type is _rt, [Parameter] is ps, [Statement] is bd){
						local Map of Boolean is sh: Map();
						times ps:length() { (Int is pi) sh:set(key: ps:get(index: pi):name, value: true); }
						thc:collectAssignedOuterLocals(stmts: bd, shadowed: sh, out: loopAssigned);
					},
					else: {}
				]
			}
			loopAssigned:keys():each(action: local Function(String is ak){
				if { tc:narrowedVars:has(key: ak) } then {
					tc:narrowedVars:remove(key: ak);
				}
			});
		}
		times call:args:length() { (Int is lai)
			local NamedArg is arg: call:args:get(index: lai);
			local SemType is pSem: resolveProviderArgParamSem(
				provider: provider, call: call, arg: arg, argIdx: lai, hasLoopVars: bareHasLoopVars
			);
			local Boolean is isCondArg: pSem:isFunction() && pSem:functionReturn():baseName() == Primitive:BOOLEAN:value();
			local Boolean is isBodyArg: pSem:isFunction() && !isCondArg && !pSem:hasFunctionParams();
			if { isCondArg } then {
				match arg:value when [
					Expression:AnonFn: local Function(Type is returnType, [Parameter] is _ps, [Statement] is _bd){
						if { returnType:name == '' || returnType:name == tc:names:voidName() } then {
							returnType:name: Primitive:BOOLEAN:value();
						}
					}
				] default {}
			}
			local SemType is bareArgExp: if(
				{ !bareIsBranch && tc:isIfCallExpr(e: arg:value) },
				{ expectedArgForBareIfCall(provider: provider, call: call, arg: arg, argIdx: lai) },
				{ SemTypes:EMPTY }
			);
			local Boolean is bodyIsVoidBlock: false;
			if { isBodyArg } then {
				match arg:value when [
					Expression:AnonFn: local Function(Type is returnType, [Parameter] is _ps, [Statement] is _bd){
						if { returnType:name == '' || returnType:name == tc:names:voidName() } then { bodyIsVoidBlock: true; }
					}
				] default {}
			}
			tc:inBranchClosure: bodyIsVoidBlock;
			tc:inferExpressionType(expr: arg:value, expected: bareArgExp);
		}
		tc:restoreScopeState(state: savedLoop);
	}

	local Function of Boolean is branchAlwaysReturns(Expression is branchExpr){
		return match(on: branchExpr, when: [
			Expression:AnonFn: local Function of Boolean(Type is _rt, [Parameter] is _ps, [Statement] is bd){
				if { bd:length() == 0 } then { return false; }
				return match(on: bd:get(index: bd:length() - 1), when: [
					Statement:Return: local Function of Boolean(Expression is _re, Boolean is _hr){ return true; },
					else: { false }
				]);
			},
			else: { false }
		]);
	}

	local Function is applyNarrowMap(Map of SemType is m){
		local Array of String is ks: m:keys();
		times ks:length() { (Int is ki)
			local String is k: ks:get(index: ki, default: '');
			tc:narrowedVars:set(key: k, value: m:get(key: k, default: SemTypes:ANY));
		}
	}

	local Function is inferBareNonLoopArgs(CallData is call, String is provider, SemType is expected, Boolean is bareIsBranch, Boolean is bareIsValue){
		local Map of SemType is posNarrow: Map();
		local Map of SemType is negNarrow: Map();
		local Boolean is isUnlessCall: bareIsBranch && call:name == 'unless';
		if { bareIsBranch && call:args:length() >= 2 } then {
			ExprTypeInferrer(tc: tc):extractIsNarrowings(condExpr: call:args:get(index: 0):value, posOut: posNarrow, negOut: negNarrow);
		}
		local Map of Int is preBranchMoved: if({ bareIsBranch }, { tc:cloneMovedVars() }, { Map() });
		local Map of Int is mergedMoved: if({ bareIsBranch }, { tc:cloneMovedVars() }, { Map() });
		local Int is bareIdx: 0;
		while { bareIdx < call:args:length() } {
			local NamedArg is arg: call:args:get(index: bareIdx);
			if { bareIsBranch && bareIdx == 0 } then {
				match arg:value when [
					Expression:AnonFn: local Function(Type is returnType, [Parameter] is _ps, [Statement] is _bd){
						if { returnType:name == '' || returnType:name == tc:names:voidName() } then {
							returnType:name: Primitive:BOOLEAN:value();
						}
					}
				] default {}
			}
			local Boolean is isUntypedBlock: match(on: arg:value, when: [
				Expression:AnonFn: local Function of Boolean(Type is rt, [Parameter] is ps, [Statement] is _bd){
					return ps:length() == 0 && (rt:name == '' || rt:name == 'Void');
				},
				else: { false }
			]);
			local Boolean is prevInBranch: tc:inBranchClosure;
			local Boolean is prevInValueBranch: tc:inValueBranch;
			local SemType is prevYieldExpected: tc:currentYieldExpectedSem;
			local CheckerScopeState is savedNarrow: tc:saveScopeState(cloneLocals: false, cloneLazy: false);
			local Boolean is pushedNarrow: false;
			if { bareIsBranch && bareIdx >= 1 } then {
				tc:movedVars: tc:cloneMovedVarsMap(src: preBranchMoved);
			}
			if { bareIsBranch && bareIdx >= 1 && (bareIsValue || isUntypedBlock) } then {
				tc:inBranchClosure: true;
				if { bareIsValue } then {
					tc:inValueBranch: true;
					tc:currentYieldExpectedSem: expected;
				}
				if { bareIdx == 1 } then {
					applyNarrowMap(m: if({ isUnlessCall }, { negNarrow }, { posNarrow }));
					pushedNarrow: true;
				} else {
					if { bareIdx == 2 } then {
						applyNarrowMap(m: if({ isUnlessCall }, { posNarrow }, { negNarrow }));
						pushedNarrow: true;
					}
				}
			}
			local SemType is bareArgExp: if(
				{ !bareIsBranch && tc:isIfCallExpr(e: arg:value) },
				{ expectedArgForBareIfCall(provider: provider, call: call, arg: arg, argIdx: bareIdx) },
				{ SemTypes:EMPTY }
			);
			tc:inferExpressionType(expr: arg:value, expected: bareArgExp);
			if { bareIsBranch && bareIdx >= 1 } then {
				tc:unionMovedVars(dst: mergedMoved, src: tc:movedVars);
			}
			if { pushedNarrow } then {
				tc:restoreScopeState(state: savedNarrow);
			}
			tc:inBranchClosure: prevInBranch;
			tc:inValueBranch: prevInValueBranch;
			tc:currentYieldExpectedSem: prevYieldExpected;
			bareIdx++;
		}
		if { bareIsBranch } then {
			tc:movedVars: mergedMoved;
		}
		if { bareIsBranch && call:args:length() == 2 && branchAlwaysReturns(branchExpr: call:args:get(index: 1):value) } then {
			applyNarrowMap(m: if({ isUnlessCall }, { posNarrow }, { negNarrow }));
		}
	}

	Function of SemType is inferBareScopeCall(Expression is expr, CallData is call, SemType is expected, String is provider){
		if { (provider == 'Conditional' || provider:endsWith(suffix: ':Conditional')) && call:name == 'try' && expr:argCount() == 2 } then {
			return inferTryCall(expr: expr, call: call, expected: expected);
		}
		local ClassInfo is provCls: tc:findClass(name: provider);
		local Boolean is isBuiltinSysProv: provCls:name == '' || provCls:isSysinternal() || provCls:namespaceJoined() == 'base:sys';
		local Boolean is bareIsBranch: provider == 'Conditional' && isBuiltinSysProv && expr:argCount() >= 2 && expr:argCount() <= 4;
		if { bareIsBranch && call:name == 'if' } then { call:controlKind: ControlKind:BRANCH_IF; }
		local Boolean is bareIsLazy: provider == 'Lazy' && isBuiltinSysProv && call:name == 'lazy';
		local Boolean is bareArg1Anon: false;
		local Boolean is bareArg2Anon: false;
		if { bareIsBranch && expr:argCount() == 3 } then {
			bareArg1Anon: match(on: expr:argValue(index: 1), when: [
				Expression:AnonFn: local Function of Boolean(Type is _rt, [Parameter] is _ps, [Statement] is _bd){ return true; },
				else: { false }
			]);
			bareArg2Anon: match(on: expr:argValue(index: 2), when: [
				Expression:AnonFn: local Function of Boolean(Type is _rt, [Parameter] is _ps, [Statement] is _bd){ return true; },
				else: { false }
			]);
		}
		local Boolean is bareIsValue: bareIsBranch && expr:argCount() == 3 && !expected:isEmpty() && !expected:isVoid() && bareArg1Anon && bareArg2Anon;
		if { (tc:inHeldInit || tc:inHeldFunction) && provider != 'Conditional' && provider != 'Loops' } then {
			tc:addError(line: tc:currentLine, msg: tc:errText:errHeldNoInstance(method: call:name));
		}
		if { provider == 'Loops' && (call:name == 'breakLoop' || call:name == 'continueLoop') } then {
			if { tc:loopDepth <= 0 } then {
				tc:addError(line: tc:currentLine, msg: "Cannot call '{{call:name}}()' outside of a loop.");
			}
			call:bareProvider: provider;
			expr:setSemType(st: SemTypes:VOID);
			return SemTypes:VOID;
		}
		local CheckerScopeState is savedLoopScope: tc:saveScopeState(cloneLocals: provider == 'Loops', cloneLazy: provider == 'Loops' && tc:inLazyBlock);
		local Boolean is bareHasLoopVars: false;
		if { provider == 'Loops' } then {
			bareHasLoopVars: registerBareLoopVars(call: call);
			tc:loopDepth: tc:loopDepth + 1;
			tc:inLoopArgClosure: true;
		}
		local SemType is bareLazyRet: SemTypes:ANY;
		if { bareIsLazy } then {
			bareLazyRet: inferLazyCall(call: call, expected: expected);
		} else {
			if { provider == 'Loops' } then {
				inferBareLoopsArgs(call: call, provider: provider, bareIsBranch: bareIsBranch, bareHasLoopVars: bareHasLoopVars);
			} else {
				inferBareNonLoopArgs(call: call, provider: provider, expected: expected, bareIsBranch: bareIsBranch, bareIsValue: bareIsValue);
			}
		}
		tc:selectOverload(className: provider, methodName: call:name, expr: expr);
		local Member is bareSelected: tc:lookupOverloadedMember(className: provider, methodName: call:name, idx: call:overloadIndex);
		if { bareSelected:name != '' } then {
			tc:checkMemberVisibility(ownerClass: provider, member: bareSelected, memberName: call:name);
		}
		if { provider == 'Loops' } then {
			tc:restoreScopeState(state: savedLoopScope);
			if { call:name == 'each' } then {
				tc:hAlias:checkLoopsEachAliasing(call: call);
			}
			call:bareProvider: provider;
			expr:setSemType(st: SemTypes:VOID);
			return SemTypes:VOID;
		}
		if { bareIsLazy } then {
			call:bareProvider: provider;
			expr:setSemType(st: bareLazyRet);
			return bareLazyRet;
		}
		call:bareProvider: provider;
		local SemType is provSem: SemTypes:named(name: provider);
		local SemType is providerRet: if(
			{ bareSelected:name != '' },
			{ tc:selectedReturnSem(recvSem: provSem, selected: bareSelected, expr: expr) },
			{ SemTypes:EMPTY }
		);
		if { providerRet:isEmpty() } then { providerRet: tc:lookupMethodReturnSem(recvSem: provSem, methodName: call:name); }
		if { providerRet:isEmpty() } then {
			local ClassInfo is provCls: tc:findClass(name: provider);
			if { provCls:name != '' && !tc:isBindingDeclaration(cls: provCls) } then {
				tc:addError(line: tc:currentLine, msg: tc:errText:errMemberNotDeclared(member: call:name, targetType: provider));
				expr:setSemType(st: SemTypes:EMPTY);
				return SemTypes:EMPTY;
			}
			providerRet: SemTypes:ANY;
		}
		if { bareIsValue } then {
			local SemType is valRes: unifyValueBranchTypes(expr: expr);
			expr:setSemType(st: valRes);
			return valRes;
		}
		expr:setSemType(st: providerRet);
		return providerRet;
	}

	## `try(body:, guard:)` — runs the body region; if it unwinds with a
	## `SpecError`, runs the guard with that error and yields the guard's
	## value. Both args must be literal regions: the lowering is frame-local
	## (a plain call cannot catch and resume — the post-call unwind check is
	## frame-terminal). The construct's type is the expected type when one
	## flows in, else the body region's declared yield type.
	Function of SemType is inferTryCall(Expression is expr, CallData is call, SemType is expected){
		call:controlKind: ControlKind:BRANCH_TRY;
		local NamedArg is bodyNa: call:args:get(index: 0);
		local NamedArg is guardNa: call:args:get(index: 1);
		times call:args:length() { (Int is nai)
			local NamedArg is na: call:args:get(index: nai);
			if { na:name == 'body' } then {
				bodyNa: na;
			} else {
				if { na:name == 'guard' } then {
					guardNa: na;
				}
			}
		}
		local Boolean is bodyAnon: false;
		local Boolean is guardAnon: false;
		local Type is bodyRet: (name: '');
		local [Parameter] is bodyParams: [];
		local [Parameter] is guardParams: [];
		match bodyNa:value when [
			Expression:AnonFn: local Function(Type is rt, [Parameter] is ps, [Statement] is bd){
				bodyAnon: true;
				bodyRet: rt;
				bodyParams: ps;
			}
		] default {}
		match guardNa:value when [
			Expression:AnonFn: local Function(Type is rt, [Parameter] is ps, [Statement] is bd){
				guardAnon: true;
				guardParams: ps;
			}
		] default {}
		if { !bodyAnon || !guardAnon } then {
			tc:addError(line: tc:currentLine, msg: 'try requires literal body and guard regions — a plain call cannot catch and resume.');
			expr:setSemType(st: SemTypes:EMPTY);
			return SemTypes:EMPTY;
		}
		if { bodyParams:length() != 0 } then {
			tc:addError(line: tc:currentLine, msg: 'try body region takes no parameters.');
			expr:setSemType(st: SemTypes:EMPTY);
			return SemTypes:EMPTY;
		}
		local Boolean is guardOk: guardParams:length() == 1;
		if { guardOk } then {
			local SemType is gSem: tc:semTypeFromAst(t: guardParams:get(index: 0):paramType);
			guardOk: gSem:baseName() == 'SpecError' && !gSem:isGeneric();
			if { !guardOk && gSem:baseName() == 'SpecError' && gSem:isGeneric() } then {
				local String is kindTy: gSem:elemType():baseName();
				local ClassInfo is kindCls: tc:findClass(name: kindTy);
				guardOk: kindCls:name != '' && kindCls:baseClass == tc:names:enumHeader();
			}
		}
		if { !guardOk } then {
			tc:addError(line: tc:currentLine, msg: 'try guard region takes exactly one SpecError or SpecError of <kind enum> parameter.');
			expr:setSemType(st: SemTypes:EMPTY);
			return SemTypes:EMPTY;
		}
		local SemType is resSem: expected;
		if { resSem:isEmpty() } then {
			resSem: tc:semTypeFromAst(t: bodyRet);
			if { resSem:isEmpty() || resSem:isVoid() } then {
				resSem: SemTypes:ANY;
			}
		}
		# Both regions declare their own return type (`of T`), so their
		# returns type against that declaration — no ambient yield context
		# is needed, and nested calls inside the regions cannot disturb it.
		tc:inferExpressionType(expr: bodyNa:value, expected: resSem);
		tc:inferExpressionType(expr: guardNa:value, expected: resSem);
		expr:setSemType(st: resSem);
		return resSem;
	}

	Function of Boolean is isValueBranchCall(Expression is expr, Boolean is isBranchCall, SemType is expected){
		if { !isBranchCall || expr:argCount() != 3 || expected:isEmpty() || expected:isVoid() } then {
			return false;
		}
		local Boolean is arg1IsAnon: false;
		local Boolean is arg2IsAnon: false;
		local [Statement] is tAnonBody: [];
		local [Statement] is eAnonBody: [];
		match expr:argValue(index: 1) when [
			Expression:AnonFn: local Function(Type is rt, [Parameter] is ps, [Statement] is bd){
				arg1IsAnon: true;
				tAnonBody: bd;
			}
		] default {}
		match expr:argValue(index: 2) when [
			Expression:AnonFn: local Function(Type is rt, [Parameter] is ps, [Statement] is bd){
				arg2IsAnon: true;
				eAnonBody: bd;
			}
		] default {}
		if { !arg1IsAnon || !arg2IsAnon } then {
			return false;
		}
		local Int is tLen: tAnonBody:length();
		local Int is eLen: eAnonBody:length();
		if { tLen == 0 || eLen == 0 } then {
			return false;
		}
		local Statement is tLast: tAnonBody:get(index: tLen - 1);
		local Statement is eLast: eAnonBody:get(index: eLen - 1);
		local Boolean is tHasRet: match(on: tLast, when: [
			Statement:Return: local Function of Boolean(Expression is returnExpr, Boolean is hasReturnExpr){
				return hasReturnExpr;
			},
			else: { false }
		]);
		local Boolean is eHasRet: match(on: eLast, when: [
			Statement:Return: local Function of Boolean(Expression is returnExpr, Boolean is hasReturnExpr){
				return hasReturnExpr;
			},
			else: { false }
		]);
		return tHasRet && eHasRet;
	}

	Function of SemType is inferWhileLoopCall(Expression is expr, CallData is call, SemType is targetSem, String is method){
		tc:bindContainerCallbackParams(targetSem: targetSem, method: method, expr: expr);
		local CheckerScopeState is savedLoop: tc:saveScopeState();
		times call:args:length() { (Int is loopArgIdx)
			local NamedArg is arg: call:args:get(index: loopArgIdx);
			local SemType is pSem: resolveProviderArgParamSem(provider: 'Loops', call: call, arg: arg, argIdx: loopArgIdx);
			local Boolean is isCondArg: pSem:isFunction() && pSem:functionReturn():baseName() == Primitive:BOOLEAN:value();
			local Boolean is isBodyArg: pSem:isFunction() && !isCondArg && !pSem:hasFunctionParams();
			if { isCondArg } then {
				match arg:value when [
					Expression:AnonFn: local Function(Type is returnType, [Parameter] is ps, [Statement] is bd){
						if { returnType:name == '' || returnType:name == tc:names:voidName() } then {
							returnType:name: Primitive:BOOLEAN:value();
						}
					}
				] default {}
			}
			local Boolean is bodyIsVoidBlock: false;
			if { isBodyArg } then {
				match arg:value when [
					Expression:AnonFn: local Function(Type is returnType, [Parameter] is ps, [Statement] is bd){
						if { returnType:name == '' || returnType:name == tc:names:voidName() } then {
							bodyIsVoidBlock: true;
						}
					}
				] default {}
			}
			tc:inBranchClosure: bodyIsVoidBlock;
			tc:inferExpressionType(expr: arg:value);
		}
		tc:restoreScopeState(state: savedLoop);
		expr:setSemType(st: SemTypes:VOID);
		return SemTypes:VOID;
	}

	local Function of SemType is expectedParamTypeForCallArg(
		CallData is call,
		SemType is targetSem,
		String is method,
		NamedArg is arg,
		Int is argIdx
	){
		local SemType is ownerSem: targetSem;
		if { ownerSem:isEmpty() || ownerSem:toKey() == tc:names:selfIdent() } then {
			ownerSem: SemTypes:named(name: if({ call:isBareCall && call:bareProvider != '' }, { call:bareProvider }, { tc:currentClassName }));
		}
		local Boolean is isNonLitArg: match(on: arg:value, when: [
			Expression:ArrayLit: local Function of Boolean([Expression] is _items){ return false; },
			else: { true }
		]);
		if { ownerSem:isArray() && ownerSem:isGeneric() && method == 'add' && argIdx == 0 && isNonLitArg } then {
			return ownerSem:elemType();
		}
		local String is paramRoot: tc:memberLookupRoot(className: ownerSem:toKey());
		local Member is pCallee: tc:lookupAnyMember(className: paramRoot, methodName: method);
		if { pCallee:name == '' } then {
			pCallee: tc:findHeldMethod(className: paramRoot, methodName: method);
		}
		if { pCallee:name == '' } then {
			local SemType is fnArgOwner: SemTypes:EMPTY;
			if { call:isBareCall && tc:localVars:has(key: method) } then {
				fnArgOwner: tc:localVars:get(key: method, default: SemTypes:EMPTY);
			} else {
				if { targetSem:isEmpty() || targetSem:toKey() == tc:names:selfIdent() } then {
					fnArgOwner: tc:fieldTypes:get(key: method, default: SemTypes:EMPTY);
				} else {
					fnArgOwner: tc:lookupFieldSemType(recvSem: ownerSem, fieldName: method);
				}
			}
			if { fnArgOwner:isFunction() && fnArgOwner:hasFunctionParams() && argIdx < fnArgOwner:functionParams():length() } then {
				return fnArgOwner:functionParams():get(index: argIdx);
			}
		}
		if { pCallee:name != '' } then {
			local ClassInfo is ownerCls: tc:findClass(name: ownerSem:baseName());
			if { ownerCls:typeParams:length() == 0 || ownerSem:allArgs():length() >= ownerCls:typeParams:length() } then {
				local Int is pIdx: 0;
				while { pIdx < pCallee:params:length() } {
					local Parameter is cp2: pCallee:params:get(index: pIdx);
					local Boolean is pHit: if({ arg:name != '' }, { cp2:name == arg:name }, { pIdx == argIdx });
					if { pHit && cp2:paramType:name != '' && cp2:paramType:name != Primitive:VOID:value() } then {
						local SemType is rawPSem: if({ cp2:paramType:isFunction() }, {
							tc:semTypeFromAst(t: cp2:paramType)
						}, {
							tc:semReturnTypeFromAst(t: cp2:paramType)
						});
						return tc:substituteSemType(rawSem: rawPSem, cls: ownerCls, typeArgs: ownerSem:allArgs());
					}
					pIdx++;
				}
			}
		}
		return if({ tc:isIfCallExpr(e: arg:value) }, { SemTypes:ANY }, { SemTypes:EMPTY });
	}

	local Function of SemType is expectedFnArgFromGenericExpected(
		SemType is targetSem,
		String is method,
		SemType is expSem,
		NamedArg is arg,
		Int is argIdx
	){
		local [SemType] is expArgs: expSem:allArgs();
		if { expArgs:length() != 1 } then { return SemTypes:EMPTY; }
		local SemType is expArg0: expArgs:get(index: 0);
		if { expArg0:isEmpty() || expArg0:isVoid() || expArg0:isAny() } then { return SemTypes:EMPTY; }
		local String is targetKey: targetSem:toKey();
		local Boolean is paramExpectsTypedFn: false;
		local Member is expCallee: tc:lookupAnyMember(className: targetKey, methodName: method);
		if { expCallee:name == '' } then {
			expCallee: tc:findHeldMethod(className: targetKey, methodName: method);
		}
		local Member is expTypedCallee: tc:lookupAnyMember(className: targetKey, methodName: method . 'Typed');
		local [Member] is expCandidates: [expCallee, expTypedCallee];
		local Int is eci: 0;
		while { !paramExpectsTypedFn && eci < expCandidates:length() } {
			local Member is cm: expCandidates:get(index: eci);
			if { cm:name != '' } then {
				times cm:params:length() { (Int is pi)
					local Parameter is cp: cm:params:get(index: pi);
					local Boolean is pMatch: if({ arg:name != '' }, { cp:name == arg:name }, { pi == argIdx });
					if { pMatch && cp:paramType:name == 'Function' && cp:paramType:params:length() > 0 } then {
						paramExpectsTypedFn: true;
					}
				}
			}
			eci++;
		}
		if { !paramExpectsTypedFn } then { return SemTypes:EMPTY; }
		local SemType is res: SemTypes:EMPTY;
		match arg:value when [
			Expression:AnonFn: local Function(Type is _fnRt, [Parameter] is _fnPs, [Statement] is _fnBd){
				local SemType is retPart: if({ expArg0:isFunction() }, {
					if({ expArg0:hasFunctionReturn() }, { expArg0:functionReturn() }, { SemTypes:VOID })
				}, {
					expArg0
				});
				res: SemTypes:fnOf(ret: retPart);
			}
		] default {}
		return res;
	}

	Function is inferCallArgs(CallData is call, SemType is targetSem, String is method, SemType is expected, Boolean is isBranchCall, Boolean is isValueBranch){
		local Int is argIdx: 0;
		# Ambient branch-closure state belongs to the ENCLOSING region
		# inference (a try body's flags must survive a nested call's own
		# arg inference), so this function restores rather than clears.
		local CheckerScopeState is savedArgScope: tc:saveScopeState();
		while { argIdx < call:args:length() } {
			local NamedArg is arg: call:args:get(index: argIdx);
			if { isBranchCall && argIdx == 0 } then {
				match arg:value when [
					Expression:AnonFn: local Function(Type is returnType, [Parameter] is ps, [Statement] is bd){
						if { returnType:name == '' || returnType:name == tc:names:voidName() } then {
							returnType:name: Primitive:BOOLEAN:value();
						}
					}
				] default {}
			}
			local SemType is callArgExp: SemTypes:EMPTY;
			if { targetSem:baseName() == 'Array' && method == 'init' && argIdx == 0 && expected:isList() } then {
				callArgExp: expected;
			}
			if { isBranchCall && argIdx >= 1 } then {
				tc:inBranchClosure: true;
				tc:inValueBranch: isValueBranch;
				tc:currentYieldExpectedSem: SemTypes:EMPTY;
				if { isValueBranch } then {
					tc:currentYieldExpectedSem: expected;
				}
			}
			if { !isBranchCall && !expected:isEmpty() && !expected:isVoid() } then {
				local SemType is fnExp: expectedFnArgFromGenericExpected(
					targetSem: targetSem,
					method: method,
					expSem: expected,
					arg: arg,
					argIdx: argIdx
				);
				if { !fnExp:isEmpty() } then { callArgExp: fnExp; }
			}
			if { !isBranchCall && callArgExp:isEmpty() } then {
				callArgExp: expectedParamTypeForCallArg(call: call, targetSem: targetSem, method: method, arg: arg, argIdx: argIdx);
			}
			local Boolean is isThreadScopeArg: targetSem:baseName() == 'ThreadScope' && (method == 'open' || method == 'spawn' || method == 'spawnTyped');
			if { isThreadScopeArg } then {
				tc:inSyncScopeClosure: true;
			}
			local SemType is inferredArgSem: tc:inferExpressionType(expr: arg:value, expected: callArgExp);
			if { !isBranchCall && !isThreadScopeArg && !callArgExp:isReadOnly() } then {
				match arg:value when [
					Expression:Ident: local Function(String is argNm){
						if { tc:localVars:has(key: argNm) && !ThreadingChecker(tc: tc):isThreadSafeCaptureSem(st: inferredArgSem) } then {
							tc:aliasedVars:set(key: argNm, value: true);
						}
					},
					else: {}
				]
			}
			tc:restoreScopeState(state: savedArgScope);
			argIdx++;
		}
		tc:restoreScopeState(state: savedArgScope);
		if { tc:lockWithDepth > 0 && !isBranchCall } then {
			tc:hThread:checkLockEscapeInCall(call: call);
		}
	}

	Function of SemType is inferHeldCall(Expression is expr, CallData is call, String is heldRoot, String is method, Member is heldCallFn, SemType is expected){
		local String is heldOwner: tc:findHeldMethodOwner(className: heldRoot, methodName: method);
		tc:checkMemberVisibility(ownerClass: heldOwner, member: heldCallFn, memberName: method);
		local ClassInfo is hOwnerCls: tc:findClass(name: heldOwner);
		if { heldRoot == 'ThreadScope' && method == 'open' && hOwnerCls:namespaceJoined() == 'base:sys:thread' } then {
			tc:checkThreadScopeOpenArgs(call: call);
		}
		tc:hAlias:checkCallAliasing(call: call, targetSem: SemTypes:named(name: heldRoot), method: method);
		local SemType is heldRet: tc:semReturnTypeFromAst(t: heldCallFn:memberType);
		if { hOwnerCls:typeParams:length() > 0 } then {
			local String is tp0: hOwnerCls:typeParams:get(index: 0);
			local [SemType] is hrParams: heldRet:typeParams();
			local Boolean is matchesSelfGeneric: heldRet:baseName() == hOwnerCls:name
				&& (hrParams:length() == 0 || (hrParams:length() == 1 && hrParams:get(index: 0):baseName() == tp0));
			if { matchesSelfGeneric } then {
				local SemType is inferredArgSem: SemTypes:EMPTY;
				if { heldCallFn:params:length() > 0 && call:args:length() > 0 } then {
					local Parameter is hp0: heldCallFn:params:get(index: 0);
					local SemType is hp0Sem: tc:semTypeFromAst(t: hp0:paramType);
					local NamedArg is ca0: call:args:get(index: 0);
					local Map of Boolean is hTpSet: Map();
					hTpSet:set(key: tp0, value: true);
					local Map of SemType is hBindings: Map();
					if { hp0Sem:unify(concrete: ca0:value:getSemType(), typeParams: hTpSet, bindings: hBindings) && hBindings:has(key: tp0) } then {
						inferredArgSem: hBindings:get(key: tp0, default: SemTypes:EMPTY);
					}
				}
				if { !inferredArgSem:isEmpty() && inferredArgSem:toKey() != tp0 } then {
					heldRet: SemTypes:namedWithParams(name: hOwnerCls:name, params: [inferredArgSem]);
				} else {
					if { expected:baseName() == hOwnerCls:name && expected:isGeneric() } then {
						heldRet: expected;
					}
				}
			}
		}
		expr:setSemType(st: heldRet);
		return heldRet;
	}

	Function of SemType is inferRegisteredClassCall(Expression is expr, CallData is call, SemType is targetSem, String is method, Boolean is targetIsSelf){
		local String is targetType: targetSem:toKey();
		local Member is selected: tc:selectOverload(className: targetType, methodName: method, expr: expr);
		if { selected:name != '' && call:args:length() > 0 } then {
			local Member is typedVariant: tc:lookupAnyMember(className: targetType, methodName: method . 'Typed');
			if { typedVariant:name != '' } then {
				local NamedArg is tvArg0: call:args:get(index: 0);
				if { tvArg0:value:getSemType():hasFunctionReturn() } then {
					selected: typedVariant;
				}
			}
		}
		local SemType is resSem: SemTypes:EMPTY;
		if { selected:name != '' } then {
			resSem: tc:selectedReturnSem(recvSem: targetSem, selected: selected, expr: expr);
			checkCallerReturnCall(selected: selected, recvSem: targetSem);
		}
		if { resSem:isEmpty() } then {
			resSem: targetSem;
			# Member existence: a real (non-binding) class whose call
			# resolves to NOTHING (no method or held member) is a compile
			# error, not a silently receiver-typed call — the fallback once
			# let removed members keep compiling.
			local String is existBase: targetSem:baseName();
			local Boolean is memberExists: tc:lookupAnyMember(className: existBase, methodName: method):name != '';
			if { !memberExists } then {
				memberExists: tc:findHeldMethod(className: existBase, methodName: method):name != '';
			}
			local ClassInfo is existCls: tc:findClass(name: existBase);
			if { !memberExists && existCls:name != '' && !tc:isBindingDeclaration(cls: existCls) } then {
				tc:addError(line: tc:currentLine, msg: tc:errText:errMemberNotDeclared(member: method, targetType: targetType));
				expr:setSemType(st: SemTypes:EMPTY);
				return SemTypes:EMPTY;
			}
		}
		if { targetSem:isMap() && method == 'keys' && (tc:currentClassName != 'Map' || !targetIsSelf) } then {
			local SemType is kRawSem: targetSem:mapKeyType();
			local SemType is kSem: if({ !kRawSem:isEmpty() && !kRawSem:isAny() }, { kRawSem }, { SemTypes:STRING });
			resSem: SemTypes:arrayOf(elem: kSem);
		}
		return resSem;
	}

	## Structurally detects if [expr] invokes `Control:returnCaller(value: ...)`
	## and extracts the value argument's base enum/type head if present.
	local Function of String is findReturnCallerBaseInExpr(Expression is expr){
		local String is found: '';
		match expr when [
			Expression:Call: local Function(CallData is cd){
				local Boolean is isRc: cd:name == 'returnCaller' && (
					cd:bareProvider == 'Control' || cd:bareProvider:endsWith(suffix: ':Control') ||
					match(on: cd:target, when: [
						Expression:Ident: local Function of Boolean(String is tn){ return tn == 'Control'; },
						Expression:Path: local Function of Boolean([String] is segs){
							return segs:length() > 0 && segs:get(index: segs:length() - 1) == 'Control';
						},
						else: { false }
					])
				);
				if { isRc } then {
					found: '*';
					if { cd:args:length() > 0 } then {
						local Expression is valArg: cd:args:get(index: 0):value;
						match valArg when [
							Expression:Call: local Function(CallData is vcd){
								match vcd:target when [
									Expression:Ident: local Function(String is tn){ found: tn; },
									Expression:Path: local Function([String] is segs){
										if { segs:length() > 0 } then { found: segs:get(index: segs:length() - 1); }
									}
								] default {}
							},
							Expression:Path: local Function([String] is segs){
								if { segs:length() >= 2 } then { found: segs:get(index: 0); }
							}
						] default {}
					}
				} else {
					local Int is ai: 0;
					while { found == '' && ai < cd:args:length() } {
						found: findReturnCallerBaseInExpr(expr: cd:args:get(index: ai):value);
						ai++;
					}
				}
			},
			Expression:AnonFn: local Function(Type is _rt, [Parameter] is _ps, [Statement] is bd){
				found: findReturnCallerBaseInStmts(stmts: bd);
			},
			Expression:Binary: local Function(String is _op, Expression is l, Expression is r){
				found: findReturnCallerBaseInExpr(expr: l);
				if { found == '' } then { found: findReturnCallerBaseInExpr(expr: r); }
			},
			Expression:Cast: local Function(Expression is inner, String is _ty, [Expression] is _args){
				found: findReturnCallerBaseInExpr(expr: inner);
			}
		] default {}
		return found;
	}

	local Function of String is findReturnCallerBaseInStmts([Statement] is stmts){
		local String is found: '';
		local Int is si: 0;
		while { found == '' && si < stmts:length() } {
			match stmts:get(index: si) when [
				Statement:Expr: local Function(Expression is e){ found: findReturnCallerBaseInExpr(expr: e); },
				Statement:Return: local Function(Expression is re, Boolean is hr){
					if { hr } then { found: findReturnCallerBaseInExpr(expr: re); }
				},
				Statement:VarDecl: local Function([String] is _m, Type is _vt, String is _vn, Expression is ie, Boolean is hi){
					if { hi } then { found: findReturnCallerBaseInExpr(expr: ie); }
				},
				Statement:Assign: local Function(Expression is _t, Expression is v){
					found: findReturnCallerBaseInExpr(expr: v);
				}
			] default {}
			si++;
		}
		return found;
	}

	## Structurally validates calls to any method whose body invokes
	## `Control:returnCaller(value:)` against the enclosing function's return type.
	local Function is checkCallerReturnCall(Member is selected, SemType is recvSem){
		if { selected:body:length() == 0 } then { return; }
		local String is rcKey: "{{selected:sourceFile}}|{{recvSem:baseName()}}|{{selected:name}}:{{selected:line}}:{{selected:body:length()}}";
		local String is rcBase: '';
		if { tc:returnCallerCache:has(key: rcKey) } then {
			rcBase: tc:returnCallerCache:get(key: rcKey, default: '');
		} else {
			rcBase: findReturnCallerBaseInStmts(stmts: selected:body);
			tc:returnCallerCache:set(key: rcKey, value: rcBase);
		}
		if { rcBase == '' } then { return; }
		local SemType is callerSem: tc:currentMethodReturnSem;
		if { callerSem:isEmpty() || callerSem:isVoid() } then {
			tc:addError(
				line: tc:currentLine,
				msg: "Method '{{selected:name}}' returns from its caller's frame, which is not allowed in a Void-returning function."
			);
			return;
		}
		if { rcBase != '*' } then {
			local String is callerBase: callerSem:baseName();
			if { callerBase != rcBase && callerBase != 'Any' } then {
				tc:addError(
					line: tc:currentLine,
					msg: "Method '{{selected:name}}' returns '{{rcBase}}' from its caller, which is incompatible with return type '{{callerSem:toDisplayString()}}'."
				);
				return;
			}
			match recvSem when [
				SemType:Named: local Function([String] is _rp, [SemType] is rParams){
					if { rParams:length() >= 2 } then {
						match callerSem when [
							SemType:Named: local Function([String] is _cp, [SemType] is cParams){
								if { cParams:length() >= 2 } then {
									local SemType is srcErrSem: rParams:get(index: 1);
									local SemType is dstErrSem: cParams:get(index: 1);
									if { !tc:isAssignableSem(targetSem: dstErrSem, sourceSem: srcErrSem) } then {
										tc:addError(
											line: tc:currentLine,
											msg: "Method '{{selected:name}}' propagates error type '{{srcErrSem:toDisplayString()}}', which is not assignable to caller error type '{{dstErrSem:toDisplayString()}}'."
										);
									}
								}
							}
						] default {}
					}
				}
			] default {}
		}
	}

	## Infers a CALL expression: container methods, enum methods, registered
	## class methods, and the builtin fallback table. Container callback
	## parameters are typed here (bidirectional flow into anonymous
	## functions); arguments then infer bottom-up.
	##
	## @param expr: The CALL expression.
	## @param expected: Contextual type ('' when none).
	## @return: Resolved type name string.
	local Function of SemType is resolveSysinternalCall(
		Expression is expr,
		[String] is targetPathSegs,
		String is method,
		Boolean is isLazyCall,
		SemType is qualLazyRet
	){
		local String is qJoined: Array(targetPathSegs):join(separator: ':');
		if { !qJoined:contains(needle: ':sysinternal:') } then { return SemTypes:EMPTY; }
		local ClassInfo is callerCls: tc:currentClassDef;
		local Array of String is callerSegs: callerCls:namespaceSegments();
		local String is floorClsName: targetPathSegs:get(index: targetPathSegs:length() - 1);
		local Boolean is sysWrapper: callerSegs:length() >= 2 && callerSegs:get(index: 0) == 'base'
			&& (callerSegs:get(index: 1) == 'sys' || callerSegs:get(index: 1) == 'sysinternal' || callerCls:name == floorClsName);
		if { !sysWrapper } then {
			tc:addError(line: tc:currentLine, msg: tc:errText:errSysinternalRestricted(caller: callerCls:namespaceJoined()));
		}
		local SemType is resSem: if({ isLazyCall }, { qualLazyRet }, { tc:lookupMethodReturnSem(recvSem: SemTypes:named(name: qJoined), methodName: method) });
		expr:setSemType(st: resSem);
		return resSem;
	}

	local Function of String is resolveUnknownCallTarget(CallData is call, String is method, Boolean is targetIsPath){
		if { targetIsPath } then {
			local ClassInfo is qCls: tc:findClass(name: method);
			if { qCls:name == method } then { return method; }
			return '';
		}
		local String is found: '';
		match call:target when [
			Expression:Call: local Function(CallData is qInnerCall){
				match qInnerCall:target when [
					Expression:Path: local Function([String] is _qSegs){
						local String is qCand: qInnerCall:name;
						local ClassInfo is qCls: tc:findClass(name: qCand);
						if { qCand != '' && qCls:name == qCand } then { found: qCand; }
					}
				] default {}
			}
		] default {}
		return found;
	}

	local Function of SemType is resolveCallReturnType(
		Expression is expr,
		CallData is call,
		SemType is targetSem,
		String is method,
		SemType is expected,
		Boolean is targetIsSelf,
		SemType is fnVarSem
	){
		local String is targetType: targetSem:toKey();
		if { fnVarSem:isFunction() } then {
			if { fnVarSem:hasFunctionParams() } then {
				local [SemType] is fnPs: fnVarSem:functionParams();
				if { call:args:length() != fnPs:length() } then {
					tc:addError(
						line: tc:currentLine,
						msg: "Function '{{method}}' expects {{fnPs:length()}} argument(s), but got {{call:args:length()}}."
					);
				} else {
					times call:args:length() { (Int is fai)
						local SemType is expP: fnPs:get(index: fai);
						local SemType is actP: call:args:get(index: fai):value:getSemType();
						if { !expP:isEmpty() && !expP:isAny() && !actP:isEmpty() && !actP:isAny() && !tc:isAssignableSem(targetSem: expP, sourceSem: actP) } then {
							tc:addError(
								line: tc:currentLine,
								msg: "Argument {{fai + 1}} of '{{method}}' expects '{{expP:toDisplayString()}}', but got '{{actP:toDisplayString()}}'."
							);
						}
					}
				}
			}
			return if({ fnVarSem:hasFunctionReturn() }, { fnVarSem:functionReturn() }, { SemTypes:ANY });
		}
		if { tc:allEnumVariants:has(key: method) && (tc:isSimpleEnumName(name: targetType) || targetType == tc:currentClassName) } then {
			return SemTypes:named(name: tc:allEnumVariants:getString(key: method, default: tc:names:anyName()));
		}
		if { method == 'typeName' && tc:isRegisteredClassName(name: targetType) } then {
			return SemTypes:STRING;
		}
		if { method == 'init' && tc:isRegisteredClassName(name: targetType) && !tc:isSimpleEnumName(name: targetType) } then {
			local Member is selInit: tc:selectOverload(className: targetType, methodName: 'init', expr: expr);
			local String is initBaseName: targetSem:rootName();
			local ClassInfo is initChkCls: tc:findClass(name: targetSem:baseName());
			if { tc:hAccess:checkContainedTypeAccess(targetCls: initChkCls, line: tc:currentLine) } then {
				if { !tc:classHasAccess(className: tc:currentClassName, targetName: initBaseName) } then {
					tc:addError(line: tc:currentLine, msg: tc:errText:errTypeNotImported(targetType: targetType, currentClass: tc:currentClassName));
				}
			}
			local ClassInfo is initCls: tc:findClass(name: targetSem:baseName());
			if { initCls:name != '' } then {
				local PluginRegistry is initPlugs: tc:pluginScopes:forClass(cls: initCls);
				if { !initPlugs:isEmpty() } then {
					initPlugs:checkInstantiate(cls: initCls, site: 'construct', ctx: tc:pluginContext());
				}
			}
			return tc:inferGenericInitSem(baseClassName: initBaseName, targetSem: targetSem, initMem: selInit, call: call, expSem: expected);
		}
		local String is tCallBase: targetSem:baseName();
		if { tc:isRegisteredClassName(name: tCallBase) && !tc:isSimpleEnumName(name: targetType) } then {
			tc:hAccess:checkContainedTypeAccess(targetCls: tc:findClass(name: tCallBase), line: tc:currentLine);
			return inferRegisteredClassCall(expr: expr, call: call, targetSem: targetSem, method: method, targetIsSelf: targetIsSelf);
		}
		if { tc:isSimpleEnumName(name: targetType) } then {
			return match(on: method, when: [
				'name': { SemTypes:STRING },
				'ordinal': { SemTypes:INT },
				'values': { SemTypes:arrayOf(elem: targetSem) },
				'of': { targetSem },
				'value': { if({ tc:isStringBackedEnumName(name: targetType) }, { SemTypes:STRING }, { SemTypes:INT }) },
				else: {
					tc:addError(line: tc:currentLine, msg: tc:errText:errMemberNotDeclared(member: method, targetType: targetType));
					SemTypes:ANY
				}
			]);
		}
		if { targetSem:primitive() == Primitive:INT && method == 'toBase' } then { return SemTypes:STRING; }
		if { targetSem:primitive() == Primitive:BYTE } then {
			if { method == 'toString' && call:args:length() == 0 } then { return SemTypes:STRING; }
			local Member is bm: tc:lookupAnyMember(className: 'Byte', methodName: method);
			if { bm:kind == MemberKind:METHOD } then {
				return tc:semReturnTypeFromAst(t: bm:memberType);
			}
			tc:addError(line: tc:currentLine, msg: tc:errText:errMemberNotDeclared(member: method, targetType: targetType));
			return SemTypes:ANY;
		}
		if { targetSem:isScalarPrimitive() } then {
			if { method == 'toString' && call:args:length() == 0 && targetSem:primitive() != Primitive:VOID } then {
				return SemTypes:STRING;
			}
			tc:addError(line: tc:currentLine, msg: tc:errText:errMemberNotDeclared(member: method, targetType: targetType));
			return SemTypes:ANY;
		}
		if { tc:isRegisteredClassName(name: tCallBase) && tc:findClass(name: tCallBase):name != '' } then {
			tc:addError(line: tc:currentLine, msg: tc:errText:errMemberNotDeclared(member: method, targetType: targetType));
		}
		return SemTypes:ANY;
	}

	local Function of SemType is inferBareSelfCall(Expression is expr, CallData is call, SemType is expected){
		bareSelfStop: false;
		local String is ownOwner: tc:findMemberOwnerClass(className: tc:currentClassName, memberName: call:name);
		local Array of String is bsProviders: if({ call:isBareCall }, { tc:bareScopeProviders(methodName: call:name) }, { Array() });
		local Int is providerTotal: bsProviders:length() + if({ ownOwner != '' }, { 1 }, { 0 });
		if { providerTotal > 1 } then {
			local String is listed: if({ ownOwner != '' }, { 'the enclosing class' }, { '' });
			bsProviders:each(action: local Function(String is prov){
				listed: if({ listed == '' }, { prov }, { "{{listed}} and {{prov}}" });
			});
			tc:addError(line: tc:currentLine, msg: "Function '{{call:name}}' is provided by {{listed}}; qualify the call (:{{call:name}} or the class name) (§2.3).");
			expr:setSemType(st: SemTypes:EMPTY);
			bareSelfStop: true;
			return SemTypes:EMPTY;
		}
		if { providerTotal == 0 } then {
			tc:addError(line: tc:currentLine, msg: "Undefined function '{{call:name}}' on class '{{tc:currentClassName}}' (E9).");
			expr:setSemType(st: SemTypes:EMPTY);
			bareSelfStop: true;
			return SemTypes:EMPTY;
		}
		if { ownOwner == '' } then {
			bareSelfStop: true;
			return inferBareScopeCall(expr: expr, call: call, expected: expected, provider: bsProviders:get(index: 0));
		}
		return SemTypes:EMPTY;
	}

	local Function of Boolean is classHasNestedClass(String is className, String is nestedName){
		local ClassInfo is ncCls: tc:findClass(name: className);
		if { ncCls:name == '' } then { return false; }
		local Int is mi: 0;
		while { mi < ncCls:members:length() } {
			local Member is m: ncCls:members:get(index: mi);
			if { m:kind == MemberKind:CLASS && m:nestedClass:name == nestedName } then { return true; }
			mi++;
		}
		return false;
	}

	local Function of String is resolveStaticRecvName(
		Boolean is targetIsIdent,
		Boolean is targetIsPath,
		[String] is targetPathSegs,
		String is targetName,
		String is method
	){
		if { !targetIsIdent && !targetIsPath } then { return ''; }
		local Boolean is isEnumVariantTarget: false;
		if { method != 'init' && targetIsPath && targetPathSegs:length() >= 2 } then {
			local String is prevSeg: targetPathSegs:get(index: targetPathSegs:length() - 2);
			isEnumVariantTarget: tc:isSimpleEnumName(name: prevSeg) || tc:bindings:isClassModelEnum(c: tc:findClass(name: prevSeg));
		}
		if { targetIsPath && targetPathSegs:length() >= 2 } then {
			local Array of String is segArr: Array();
			times targetPathSegs:length() { (Int is psi)
				segArr:add(item: targetPathSegs:get(index: psi));
			}
			local String is pathJoined: segArr:join(separator: ':');
			if { !isEnumVariantTarget && tc:isRegisteredClassName(name: pathJoined) } then {
				return pathJoined;
			}
		}
		local Boolean is isStaticRecv: !isEnumVariantTarget && targetName != '' && targetName != tc:names:selfIdent()
			&& tc:isRegisteredClassName(name: targetName) && !tc:localVars:has(key: targetName) && !tc:fieldTypes:has(key: targetName);
		return if({ isStaticRecv }, { targetName }, { '' });
	}

	local Function of SemType is inferCallArgsAndHeld(
		Expression is expr,
		CallData is call,
		SemType is targetSemIn,
		String is recvName,
		String is targetName,
		String is targetStr,
		String is method,
		SemType is expected,
		Boolean is targetIsSelf,
		Boolean is targetIsIdent,
		Boolean is targetIsPath,
		[String] is targetPathSegs,
		Boolean is isBranchCall,
		Boolean is isValueBranch,
		Boolean is isLazyCall
	){
		local SemType is targetSem: targetSemIn;
		tc:bindContainerCallbackParams(targetSem: targetSem, method: method, expr: expr);
		local SemType is qualLazyRet: SemTypes:ANY;
		if { isLazyCall } then {
			qualLazyRet: inferLazyCall(call: call, expected: expected);
		} else {
			local SemType is argExpected: expected;
			if { targetSem:baseName() == 'Array' && method == 'init' && call:args:length() == 1 } then {
				argExpected: if({ expected:isArray() && expected:isGeneric() }, { SemTypes:listOf(elem: expected:elemType()) }, { SemTypes:named(name: 'List') });
			}
			inferCallArgs(call: call, targetSem: targetSem, method: method, expected: argExpected, isBranchCall: isBranchCall, isValueBranch: isValueBranch);
		}
		if { targetSem:isEmpty() || targetSem:toKey() == tc:names:selfIdent() } then {
			targetSem: SemTypes:named(name: tc:currentClassName);
			local Boolean is isOwnHeld: tc:findHeldMethod(className: tc:currentClassName, methodName: method):name != '';
			if { (tc:inHeldInit || tc:inHeldFunction) && !isOwnHeld } then {
				tc:addError(line: tc:currentLine, msg: tc:errText:errHeldNoInstance(method: method));
			}
		}
		local Member is heldCallFn: (kind: MemberKind:METHOD);
		local String is heldRoot: '';
		if { targetIsIdent || targetIsPath } then {
			heldRoot: if({ targetIsPath && targetPathSegs:length() > 0 }, { targetPathSegs:get(index: 0) }, { targetStr });
			local Boolean is isHeldCandidate: heldRoot != '' && heldRoot != tc:names:selfIdent()
				&& !tc:localVars:has(key: heldRoot) && !tc:fieldTypes:has(key: heldRoot)
				&& tc:isRegisteredClassName(name: heldRoot) && method != 'init';
			if { isHeldCandidate } then { heldCallFn: tc:findHeldMethod(className: heldRoot, methodName: method); }
		}
		if { heldCallFn:name != '' } then {
			if { isValueBranch } then {
				local SemType is vbRes: unifyValueBranchTypes(expr: expr);
				expr:setSemType(st: vbRes);
				return vbRes;
			}
			return inferHeldCall(expr: expr, call: call, heldRoot: heldRoot, method: method, heldCallFn: heldCallFn, expected: expected);
		}
		return finishNonHeldCall(
			expr: expr,
			call: call,
			targetSemIn: targetSem,
			recvName: recvName,
			method: method,
			expected: expected,
			targetIsSelf: targetIsSelf,
			targetIsPath: targetIsPath,
			targetPathSegs: targetPathSegs,
			isBranchCall: isBranchCall,
			isValueBranch: isValueBranch,
			isLazyCall: isLazyCall,
			qualLazyRet: qualLazyRet
		);
	}

	local Function of Boolean is isScalarPrimitiveName(String is nm){
		return match(on: nm, when: [
			['Int', 'Int8', 'Int16', 'Int32', 'Int128', 'ISize',
				'Byte', 'UInt8', 'UInt16', 'UInt32', 'UInt64', 'UInt128', 'USize',
				'Float', 'Float32', 'Boolean', 'Rune', 'RawPtr']: { true },
			else: { false }
		]);
	}

	local Function of SemType is inferPrimitiveInitCall(Expression is expr, CallData is call, String is primName){
		local SemType is primSem: SemTypes:named(name: primName);
		local Expression is targetIdent: Expression:Ident(name: primName);
		targetIdent:setSemType(st: primSem);
		call:target: targetIdent;
		call:name: 'init';
		call:isBareCall: false;
		if { call:args:length() > 1 } then {
			tc:addError(line: tc:currentLine, msg: "Too many arguments for '{{primName}}:init' (expected 0 or 1, got {{call:args:length()}}).");
		} else {
			if { call:args:length() == 1 } then {
				local NamedArg is arg0: call:args:get(index: 0);
				if { arg0:name != '' && arg0:name != 'value' } then {
					tc:addError(line: tc:currentLine, msg: "Unknown named argument '{{arg0:name}}' in call to '{{primName}}:init' (expected 'value').");
				}
				local SemType is argSem: tc:inferExpressionType(expr: arg0:value, expected: primSem);
				if { !tc:isAssignableSem(targetSem: primSem, sourceSem: argSem) } then {
					tc:addError(line: tc:currentLine, msg: "Cannot initialize '{{primName}}' from '{{argSem:toDisplayString()}}'.");
				}
			}
		}
		return primSem;
	}

	local Function of SemType is inferLockedCall(CallData is call, SemType is innerSem, String is method, SemType is expected){
		local String is iDisp: innerSem:toDisplayString();
		return match method when [
			'with': {
				if { call:args:length() != 1 } then {
					tc:addError(line: tc:currentLine, msg: "Locked '||{{iDisp}}||:with(action:)' requires 1 argument.");
					SemTypes:VOID
				} else {
					local Expression is actExpr: call:args:get(index: 0):value;
					local SemType is expRet: if({ !expected:isEmpty() && !expected:isVoid() && !expected:isAny() }, { expected }, { SemTypes:EMPTY });
					local SemType is expFn: SemTypes:fnSig(ret: expRet, fnParams: [innerSem]);
					local Boolean is isInlineAnon: false;
					local String is param0Name: '';
					local [Statement] is anonBody: [];
					match actExpr when [
						Expression:AnonFn: local Function(Type is _rt, [Parameter] is ps, [Statement] is bd){
							isInlineAnon: true;
							anonBody: bd;
							if { ps:length() >= 1 } then {
								param0Name: ps:get(index: 0):name;
							}
						}
					] default {}
					local SemType is aSem: SemTypes:EMPTY;
					if { isInlineAnon } then {
						local Map of Int is prevBorrowed: tc:lockBorrowedVars;
						local Map of Boolean is prevOuter: tc:lockOuterVars;
						local Int is prevDepth: tc:lockWithDepth;
						local Int is nextDepth: prevDepth + 1;
						local Map of Boolean is nextOuter: Map();
						local Array of String is curKeys: tc:localVars:keys();
						times curKeys:length() { (Int is ki)
							nextOuter:set(key: curKeys:get(index: ki, default: ''), value: true);
						}
						local Map of Int is nextBorrowed: Map();
						local Array of String is prevBKeys: prevBorrowed:keys();
						times prevBKeys:length() { (Int is bi)
							local String is bk: prevBKeys:get(index: bi, default: '');
							nextBorrowed:set(key: bk, value: prevBorrowed:get(key: bk, default: 0));
						}
						if { param0Name != '' } then {
							nextBorrowed:set(key: param0Name, value: nextDepth);
						}
						tc:lockBorrowedVars: nextBorrowed;
						tc:lockOuterVars: nextOuter;
						tc:lockWithDepth: nextDepth;
						aSem: tc:inferExpressionType(expr: actExpr, expected: expFn);
						if { anonBody:length() > 0 } then {
							local Statement is lastSt: anonBody:get(index: anonBody:length() - 1);
							match lastSt when [
								Statement:Expr: local Function(Expression is lastEx){
									local SemType is lastS: lastEx:getSemType();
									if { !lastS:isEmpty() && !lastS:isVoid() && tc:hThread:isLockBorrowedExpr(expr: lastEx) } then {
										tc:addError(line: tc:currentLine, msg: "Cannot return lock-borrowed value from '||T||:with'; copy or extract an immutable value instead.");
									}
								},
								else: {}
							]
						}
						tc:lockBorrowedVars: prevBorrowed;
						tc:lockOuterVars: prevOuter;
						tc:lockWithDepth: prevDepth;
					} else {
						aSem: tc:inferExpressionType(expr: actExpr, expected: expFn);
						if { actExpr:methodRefOwner != '' && actExpr:methodRefName != '' } then {
							tc:hThread:checkMethodRefDoesNotEscape(
								ownerCls: actExpr:methodRefOwner,
								methodName: actExpr:methodRefName,
								overloadIdx: actExpr:methodRefOverload,
								isHeld: actExpr:methodRefIsHeld
							);
						} else {
							tc:addError(line: tc:currentLine, msg: "Locked '||{{iDisp}}||:with' requires an inline closure or statically resolved method reference so borrow escape can be verified at compile time.");
						}
					}
					local Boolean is sigOk: aSem:isAny();
					if { !sigOk && aSem:isFunction() } then {
						if { !aSem:hasFunctionParams() } then {
							sigOk: true;
						} else {
							local [SemType] is fps: aSem:functionParams();
							if { fps:length() == 1 && !fps:get(index: 0):isUnion() && tc:isAssignableSem(targetSem: fps:get(index: 0), sourceSem: innerSem) } then {
								sigOk: true;
							}
						}
					}
					if { !sigOk } then {
						tc:addError(line: tc:currentLine, msg: "Locked '||{{iDisp}}||:with' expects 'Function({{iDisp}})', found '{{aSem:toDisplayString()}}'.");
						SemTypes:VOID
					} else {
						local SemType is retS: aSem:functionReturn();
						if({ retS:isEmpty() }, { SemTypes:VOID }, { retS })
					}
				}
			},
			'set': {
				if { call:args:length() != 1 } then {
					tc:addError(line: tc:currentLine, msg: "Locked '||{{iDisp}}||:set(value:)' requires 1 argument.");
				} else {
					local SemType is vSem: tc:inferExpressionType(expr: call:args:get(index: 0):value, expected: innerSem);
					if { !tc:isAssignableSem(targetSem: innerSem, sourceSem: vSem) } then {
						tc:addError(line: tc:currentLine, msg: "Locked '||{{iDisp}}||:set' expects '{{iDisp}}', found '{{vSem:toDisplayString()}}'.");
					}
				}
				SemTypes:VOID
			},
			else: {
				tc:addError(line: tc:currentLine, msg: "Unknown method '{{method}}' on locked type '||{{iDisp}}||'.");
				SemTypes:ANY
			}
		];
	}

	local Function of SemType is inferAtomicCall(CallData is call, SemType is scalarSem, String is method){
		local String is sDisp: scalarSem:toDisplayString();
		return match method when [
			'get': {
				if { call:args:length() != 0 } then {
					tc:addError(line: tc:currentLine, msg: "Atomic '|{{sDisp}}|:get()' takes no arguments.");
				}
				scalarSem
			},
			'set': {
				if { call:args:length() != 1 } then {
					tc:addError(line: tc:currentLine, msg: "Atomic '|{{sDisp}}|:set(value:)' requires 1 argument.");
				} else {
					local SemType is vSem: tc:inferExpressionType(expr: call:args:get(index: 0):value, expected: scalarSem);
					if { !tc:isAssignableSem(targetSem: scalarSem, sourceSem: vSem) } then {
						tc:addError(line: tc:currentLine, msg: "Atomic '|{{sDisp}}|:set' expects '{{sDisp}}', found '{{vSem:toDisplayString()}}'.");
					}
				}
				SemTypes:VOID
			},
			['add', 'sub']: {
				if { !scalarSem:isIntLike() } then {
					tc:addError(line: tc:currentLine, msg: "Atomic '{{method}}' is only supported on integer atomics, not '|{{sDisp}}|'.");
				}
				if { call:args:length() != 1 } then {
					tc:addError(line: tc:currentLine, msg: "Atomic '|{{sDisp}}|:{{method}}(delta:)' requires 1 argument.");
				} else {
					local SemType is dSem: tc:inferExpressionType(expr: call:args:get(index: 0):value, expected: scalarSem);
					if { !tc:isAssignableSem(targetSem: scalarSem, sourceSem: dSem) } then {
						tc:addError(line: tc:currentLine, msg: "Atomic '|{{sDisp}}|:{{method}}' expects '{{sDisp}}', found '{{dSem:toDisplayString()}}'.");
					}
				}
				scalarSem
			},
			'cas': {
				if { call:args:length() != 2 } then {
					tc:addError(line: tc:currentLine, msg: "Atomic '|{{sDisp}}|:cas(expected:, desired:)' requires 2 arguments.");
				} else {
					times 2 { (Int is ci)
						local SemType is aSem: tc:inferExpressionType(expr: call:args:get(index: ci):value, expected: scalarSem);
						if { !tc:isAssignableSem(targetSem: scalarSem, sourceSem: aSem) } then {
							tc:addError(line: tc:currentLine, msg: "Atomic '|{{sDisp}}|:cas' argument expects '{{sDisp}}', found '{{aSem:toDisplayString()}}'.");
						}
					}
				}
				SemTypes:BOOLEAN
			},
			else: {
				tc:addError(line: tc:currentLine, msg: "Atomic type '|{{sDisp}}|' has no method '{{method}}'.");
				SemTypes:ANY
			}
		];
	}

	local Function of SemType is inferQueueCall(CallData is call, SemType is elemSem, String is method){
		local String is eDisp: elemSem:toDisplayString();
		return match method when [
			'push': {
				if { call:args:length() != 1 } then {
					tc:addError(line: tc:currentLine, msg: "Queue '>>{{eDisp}}<<:push(item:)' requires 1 argument.");
				} else {
					local SemType is itSem: tc:inferExpressionType(expr: call:args:get(index: 0):value, expected: elemSem);
					if { !tc:isAssignableSem(targetSem: elemSem, sourceSem: itSem) } then {
						tc:addError(line: tc:currentLine, msg: "Queue '>>{{eDisp}}<<:push' expects '{{eDisp}}', found '{{itSem:toDisplayString()}}'.");
					}
					if { tc:lockWithDepth > 0 } then {
						tc:hThread:checkLockEscapeInCall(call: call);
					}
				}
				SemTypes:VOID
			},
			'transfer': {
				if { call:args:length() != 1 } then {
					tc:addError(line: tc:currentLine, msg: "Queue '>>{{eDisp}}<<:transfer(item:)' requires 1 argument.");
				} else {
					local Expression is itemExpr: call:args:get(index: 0):value;
					local SemType is itSem: tc:inferExpressionType(expr: itemExpr, expected: elemSem);
					if { !tc:isAssignableSem(targetSem: elemSem, sourceSem: itSem) } then {
						tc:addError(line: tc:currentLine, msg: "Queue '>>{{eDisp}}<<:transfer' expects '{{eDisp}}', found '{{itSem:toDisplayString()}}'.");
					}
					if { tc:lockWithDepth > 0 } then {
						tc:hThread:checkLockEscapeInCall(call: call);
					}
					local Expression is unwrapped: itemExpr;
					local Boolean is unwrapping: true;
					while { unwrapping } {
						unwrapping: false;
						match unwrapped when [
							Expression:Cast: local Function(Expression is inner, String is _t, [Expression] is _a){
								unwrapped: inner;
								unwrapping: true;
							}
						] default {}
					}
					match unwrapped when [
						Expression:Ident: local Function(String is varName){
							if { tc:localVars:has(key: varName) } then {
								tc:hThread:transferLocalVar(varName: varName, targetName: 'SyncQueue:transfer');
							} else if { tc:fieldTypes:has(key: varName) && !tc:hThread:isThreadSafeCaptureSem(st: itSem) } then {
								tc:addError(line: tc:currentLine, msg: "Cannot transfer mutable field '{{varName}}' into 'SyncQueue:transfer'; transfer a unique local variable or wrap shared state in '<<T>>', '>>T<<', or '|Scalar|'.");
							}
						},
						Expression:FieldAccess: {
							if { !tc:hThread:isThreadSafeCaptureSem(st: itSem) } then {
								tc:addError(line: tc:currentLine, msg: "Cannot transfer mutable field expression into 'SyncQueue:transfer'; transfer a unique local variable or wrap shared state in '<<T>>', '>>T<<', or '|Scalar|'.");
							}
						},
						Expression:Path: {
							if { !tc:hThread:isThreadSafeCaptureSem(st: itSem) } then {
								tc:addError(line: tc:currentLine, msg: "Cannot transfer mutable path expression into 'SyncQueue:transfer'; transfer a unique local variable or wrap shared state in '<<T>>', '>>T<<', or '|Scalar|'.");
							}
						}
					] default {}
				}
				SemTypes:VOID
			},
			['pop', 'take']: {
				if { call:args:length() != 1 } then {
					tc:addError(line: tc:currentLine, msg: "Queue '>>{{eDisp}}<<:{{method}}(default:)' requires 1 argument.");
				} else {
					local SemType is defSem: tc:inferExpressionType(expr: call:args:get(index: 0):value, expected: elemSem);
					if { !tc:isAssignableSem(targetSem: elemSem, sourceSem: defSem) } then {
						tc:addError(line: tc:currentLine, msg: "Queue '>>{{eDisp}}<<:{{method}}' default expects '{{eDisp}}', found '{{defSem:toDisplayString()}}'.");
					}
				}
				elemSem
			},
			'drain': {
				local SemType is cbExp: SemTypes:fnSig(ret: SemTypes:VOID, fnParams: [elemSem]);
				if { call:args:length() != 1 } then {
					tc:addError(line: tc:currentLine, msg: "Queue '>>{{eDisp}}<<:drain(onItem:)' requires 1 argument.");
				} else {
					local SemType is fnSem: tc:inferExpressionType(expr: call:args:get(index: 0):value, expected: cbExp);
					if { !tc:isAssignableSem(targetSem: cbExp, sourceSem: fnSem) } then {
						tc:addError(line: tc:currentLine, msg: "Queue '>>{{eDisp}}<<:drain' expects '{{cbExp:toDisplayString()}}', found '{{fnSem:toDisplayString()}}'.");
					}
				}
				SemTypes:VOID
			},
			['tryPop', 'tryTake']: {
				local SemType is cbExp: SemTypes:fnSig(ret: SemTypes:VOID, fnParams: [elemSem]);
				if { call:args:length() != 1 } then {
					tc:addError(line: tc:currentLine, msg: "Queue '>>{{eDisp}}<<:{{method}}(action:)' requires 1 argument.");
				} else {
					local SemType is fnSem: tc:inferExpressionType(expr: call:args:get(index: 0):value, expected: cbExp);
					if { !tc:isAssignableSem(targetSem: cbExp, sourceSem: fnSem) } then {
						tc:addError(line: tc:currentLine, msg: "Queue '>>{{eDisp}}<<:{{method}}' expects '{{cbExp:toDisplayString()}}', found '{{fnSem:toDisplayString()}}'.");
					}
				}
				SemTypes:BOOLEAN
			},
			'close': {
				if { call:args:length() != 0 } then {
					tc:addError(line: tc:currentLine, msg: "Queue '>>{{eDisp}}<<:close()' takes no arguments.");
				}
				SemTypes:VOID
			},
			['isClosed', 'isEmpty']: {
				if { call:args:length() != 0 } then {
					tc:addError(line: tc:currentLine, msg: "Queue '>>{{eDisp}}<<:{{method}}()' takes no arguments.");
				}
				SemTypes:BOOLEAN
			},
			'length': {
				if { call:args:length() != 0 } then {
					tc:addError(line: tc:currentLine, msg: "Queue '>>{{eDisp}}<<:length()' takes no arguments.");
				}
				SemTypes:INT
			},
			'capacity': {
				if { call:args:length() != 0 } then {
					tc:addError(line: tc:currentLine, msg: "Queue '>>{{eDisp}}<<:capacity()' takes no arguments.");
				}
				SemTypes:INT
			},
			'setCapacity': {
				if { call:args:length() != 1 } then {
					tc:addError(line: tc:currentLine, msg: "Queue '>>{{eDisp}}<<:setCapacity(limit:)' requires 1 argument.");
				} else {
					local SemType is limSem: tc:inferExpressionType(expr: call:args:get(index: 0):value, expected: SemTypes:INT);
					if { !tc:isAssignableSem(targetSem: SemTypes:INT, sourceSem: limSem) } then {
						tc:addError(line: tc:currentLine, msg: "Queue '>>{{eDisp}}<<:setCapacity' expects 'Int', found '{{limSem:toDisplayString()}}'.");
					}
				}
				SemTypes:VOID
			},
			else: {
				tc:addError(line: tc:currentLine, msg: "Queue type '>>{{eDisp}}<<' has no method '{{method}}'.");
				SemTypes:ANY
			}
		];
	}

	local Function of Boolean is isHeldBareAllowed(String is name){
		if { tc:localVars:get(key: name, default: SemTypes:EMPTY):isFunction()
			|| name == 'match'
			|| tc:findHeldMethod(className: tc:currentClassName, methodName: name):name != '' } then {
			return true;
		}
		if { tc:inHeldInit || tc:inHeldFunction } then {
			local Array of String is heldProvs: tc:bareScopeProviders(methodName: name);
			if { heldProvs:length() == 1 } then {
				local String is hp: heldProvs:get(index: 0, default: '');
				if { hp == 'Conditional' || hp == 'Loops' } then { return true; }
			}
		}
		return false;
	}

	local Function of SemType is inferReadOnlyCall(
		Expression is expr,
		CallData is call,
		SemType is targetSem,
		String is targetName,
		String is targetStr,
		String is method,
		SemType is expected,
		Boolean is targetIsIdent,
		Boolean is targetIsPath,
		[String] is targetPathSegs
	){
		local SemType is innerRecvSem: targetSem:unwrapReadOnly();
		local SemType is roResSem: inferCallArgsAndHeld(
			expr: expr, call: call, targetSemIn: innerRecvSem, recvName: '', targetName: targetName, targetStr: targetStr,
			method: method, expected: expected, targetIsSelf: false, targetIsIdent: targetIsIdent, targetIsPath: targetIsPath,
			targetPathSegs: targetPathSegs, isBranchCall: false, isValueBranch: false, isLazyCall: false
		);
		local String is roBase: innerRecvSem:baseName();
		if { roBase != '' && tc:isRegisteredClassName(name: roBase) } then {
			local Member is roM: tc:lookupAnyMember(className: roBase, methodName: method);
			if { roM:kind == MemberKind:METHOD && !tc:isMethodReadOnly(className: roBase, method: roM) } then {
				tc:addError(line: tc:currentLine, msg: "Cannot call mutating method '{{method}}' on read-only type '{{targetSem:toDisplayString()}}'.");
			}
		}
		if { !roResSem:isEmpty() && !roResSem:isVoid() } then {
			return tc:deepReadOnlySem(st: roResSem);
		}
		return roResSem;
	}

	Function of SemType is inferCall(Expression is expr, CallData is call, SemType is expected: SemTypes:EMPTY){
		local Boolean is savedFnVarTarget: tc:inHeldFnVarTarget;
		local Boolean is targetIsSelf: false;
		local Boolean is targetIsIdent: false;
		local Boolean is targetIsPath: false;
		local String is targetStr: '';
		local [String] is targetPathSegs: [];
		match call:target when [
			Expression:Ident: local Function(String is name){
				targetIsIdent: true;
				targetStr: name;
				targetIsSelf: name == tc:names:selfIdent();
			},
			Expression:Path: local Function([String] is segs){
				targetIsPath: true;
				targetPathSegs: segs;
			}
		] default {}
		if { targetIsSelf && call:isBareCall && isScalarPrimitiveName(nm: call:name) } then {
			return inferPrimitiveInitCall(expr: expr, call: call, primName: call:name);
		}
		if { targetIsIdent && !targetIsSelf && call:name == 'init' && isScalarPrimitiveName(nm: targetStr) } then {
			return inferPrimitiveInitCall(expr: expr, call: call, primName: targetStr);
		}
		local Boolean is isBareCtorCall: targetIsSelf && call:isBareCall && tc:isRegisteredClassName(name: call:name)
			&& !tc:isSimpleEnumName(name: call:name) && !tc:shadowsAsFunction(name: call:name, isBareCall: true)
			&& tc:findMemberOwnerClass(className: tc:currentClassName, memberName: call:name) == ''
			&& tc:bareScopeProviders(methodName: call:name):length() == 0;
		if { isBareCtorCall } then {
			local String is ctorCls: call:name;
			call:target: Expression:Ident(name: ctorCls);
			call:name: 'init';
			call:isBareCall: false;
			targetIsIdent: true;
			targetIsSelf: false;
			targetStr: ctorCls;
		}
		if { targetIsSelf && call:isBareCall && isHeldBareAllowed(name: call:name) } then {
			tc:inHeldFnVarTarget: true;
		}
		local SemType is targetSem: tc:inferExpressionType(expr: call:target);
		tc:inHeldFnVarTarget: savedFnVarTarget;
		local String is method: call:name;
		local String is targetName: if({ targetStr == '' && targetIsPath && targetPathSegs:length() > 0 }, {
			targetPathSegs:get(index: targetPathSegs:length() - 1)
		}, { targetStr });
		if { targetSem:isAtomic() } then {
			return inferAtomicCall(call: call, scalarSem: targetSem:atomicScalar(), method: method);
		}
		if { targetSem:isLocked() } then {
			return inferLockedCall(call: call, innerSem: targetSem:lockedInner(), method: method, expected: expected);
		}
		if { targetSem:isQueue() } then {
			return inferQueueCall(call: call, elemSem: targetSem:queueElem(), method: method);
		}
		if { targetSem:isReadOnly() } then {
			return inferReadOnlyCall(
				expr: expr, call: call, targetSem: targetSem, targetName: targetName, targetStr: targetStr,
				method: method, expected: expected, targetIsIdent: targetIsIdent, targetIsPath: targetIsPath,
				targetPathSegs: targetPathSegs
			);
		}

		local Boolean is isNestedCtorTarget: (targetIsIdent || targetIsPath) && method != 'init'
			&& tc:isRegisteredClassName(name: targetName) && !tc:localVars:has(key: targetName) && !tc:fieldTypes:has(key: targetName);
		if { isNestedCtorTarget && classHasNestedClass(className: targetName, nestedName: method) } then {
			local [String] is segs: [targetName, method];
			call:target: Expression:Path(segments: segs);
			call:name: 'init';
			targetIsIdent: false;
			targetIsSelf: false;
			targetIsPath: true;
			targetPathSegs: segs;
			targetName: method;
			method: 'init';
			targetSem: tc:inferExpressionType(expr: call:target);
		}
		local String is targetType: targetSem:toKey();

		local String is recvName: resolveStaticRecvName(
			targetIsIdent: targetIsIdent, targetIsPath: targetIsPath, targetPathSegs: targetPathSegs, targetName: targetName, method: method
		);
		validateCallReceiverModel(recvName: recvName, call: call, targetIsPath: targetIsPath, targetPathSegs: targetPathSegs);

		local Boolean is condImported: tc:isAsImportedInherited(className: 'Conditional');
		local Boolean is isMatchCall: method == 'match'
			&& (call:bareProvider == 'Conditional' || targetType == 'Conditional'
				|| (targetIsIdent && condImported && (targetStr == 'match' || (targetIsSelf && call:isBareCall))));
		if { isMatchCall } then {
			local SemType is matchRes: inferMatchCall(expr: expr, call: call, expected: expected, targetIsSelf: targetIsSelf);
			if { !matchRes:isEmpty() } then { return matchRes; }
		}
		local Boolean is isTryCall: method == 'try' && expr:argCount() == 2
			&& (condImported || call:bareProvider:endsWith(suffix: ':Conditional') || targetType == 'Conditional');
		if { isTryCall } then { return inferTryCall(expr: expr, call: call, expected: expected); }

		local Boolean is checkBareSelf: recvName == '' && targetIsSelf && call:name != 'init' && call:name != 'typeName'
			&& !tc:shadowsAsFunction(name: call:name, isBareCall: call:isBareCall);
		if { checkBareSelf } then {
			local SemType is bareRes: inferBareSelfCall(expr: expr, call: call, expected: expected);
			if { bareSelfStop } then { return bareRes; }
		}

		local Boolean is isCondTarget: (targetType == 'Conditional' && targetIsIdent)
			|| (targetIsSelf && tc:currentClassName == 'Conditional')
			|| call:bareProvider == 'Conditional' || (targetIsIdent && targetStr == 'if' && condImported);
		local Boolean is isBranchCall: call:name == 'if' && expr:argCount() >= 2 && expr:argCount() <= 4 && isCondTarget;
		if { isBranchCall } then { call:controlKind: ControlKind:BRANCH_IF; }
		local Boolean is isValueBranch: isValueBranchCall(expr: expr, isBranchCall: isBranchCall, expected: expected);
		tc:inBranchClosure: false;
		local Boolean is isLazyCall: ((targetType == 'Lazy' || targetName == 'Lazy') && (method == 'lazy' || method == 'eval'))
			|| (targetIsSelf && tc:currentClassName == 'Lazy' && method == 'lazy');
		local Boolean is isWhileLoop: (targetType == 'Loops' || targetName == 'Loops')
			&& (method == 'loop' || method == 'init' || method == 'while' || method == 'until' || method == 'repeat');
		if { isWhileLoop } then { return inferWhileLoopCall(expr: expr, call: call, targetSem: targetSem, method: method); }

		return inferCallArgsAndHeld(
			expr: expr, call: call, targetSemIn: targetSem, recvName: recvName, targetName: targetName, targetStr: targetStr,
			method: method, expected: expected, targetIsSelf: targetIsSelf, targetIsIdent: targetIsIdent, targetIsPath: targetIsPath,
			targetPathSegs: targetPathSegs, isBranchCall: isBranchCall, isValueBranch: isValueBranch, isLazyCall: isLazyCall
		);
	}

	local Function of SemType is finishNonHeldCall(
		Expression is expr,
		CallData is call,
		SemType is targetSemIn,
		String is recvName,
		String is method,
		SemType is expected,
		Boolean is targetIsSelf,
		Boolean is targetIsPath,
		[String] is targetPathSegs,
		Boolean is isBranchCall,
		Boolean is isValueBranch,
		Boolean is isLazyCall,
		SemType is qualLazyRet
	){
		local SemType is targetSem: targetSemIn;
		local String is targetType: targetSem:toKey();
		local String is targetBase: targetSem:baseName();
		if { !targetSem:isEmpty() && !targetSem:isAny() && !tc:isSimpleEnumName(name: targetType) } then {
			local Boolean is isHeldOnInst: tc:isRegisteredClassName(name: targetBase)
				&& tc:lookupMethodReturnSem(recvSem: SemTypes:named(name: targetBase), methodName: method):isEmpty()
				&& tc:findHeldMethod(className: targetBase, methodName: method):name != '';
			if { isHeldOnInst } then {
				tc:addError(line: tc:currentLine, msg: tc:errText:errHeldClassScoped(className: targetBase, method: method));
			}
		}
		if { targetIsPath } then {
			local SemType is sysRes: resolveSysinternalCall(
				expr: expr,
				targetPathSegs: targetPathSegs,
				method: method,
				isLazyCall: isLazyCall,
				qualLazyRet: qualLazyRet
			);
			if { !sysRes:isEmpty() } then { return sysRes; }
		}
		if { targetSem:isAny() || targetSem:isEmpty() } then {
			local String is resolvedTarget: resolveUnknownCallTarget(call: call, method: method, targetIsPath: targetIsPath);
			if { resolvedTarget != '' } then {
				targetSem: SemTypes:named(name: resolvedTarget);
				targetType: resolvedTarget;
				targetBase: targetSem:baseName();
			}
		}
		if { !tc:isSimpleEnumName(name: targetType) && !targetSem:isEmpty() && !targetSem:isAny() } then {
			local String is mOwner: tc:findMemberOwnerClass(className: targetBase, memberName: method);
			if { mOwner != '' } then {
				tc:checkMemberVisibility(ownerClass: mOwner, member: tc:lookupAnyMember(className: targetBase, methodName: method), memberName: method);
			}
		}
		if { targetSem:isAny() && method != 'toString' && method != 'typeName' && method != 'init' } then {
			tc:addError(line: tc:currentLine, msg: tc:errText:errMemberNotRootContract(member: method));
		}
		local SemType is fnVarSem: SemTypes:EMPTY;
		if { targetIsSelf } then {
			fnVarSem: if(
				{ call:isBareCall && tc:localVars:has(key: method) },
				{ tc:localVars:get(key: method, default: SemTypes:EMPTY) },
				{ tc:fieldTypes:get(key: method, default: SemTypes:EMPTY) }
			);
		} else {
			if { !targetSem:isEmpty() && !targetSem:isAny() && !tc:isSimpleEnumName(name: targetType) } then {
				local SemType is ftSem: tc:lookupFieldSemType(recvSem: SemTypes:named(name: targetBase), fieldName: method);
				if { ftSem:isFunction() } then { fnVarSem: ftSem; }
			}
		}
		tc:checkThreadingCallRules(targetSem: targetSem, recvName: recvName, call: call, method: method);
		if { !isBranchCall && !isLazyCall } then {
			tc:hAlias:checkCallAliasing(call: call, targetSem: targetSem, method: method);
		}
		if { !isBranchCall && tc:closureMutatedLocals:keys():length() > 0 && tc:narrowedVars:keys():length() > 0 } then {
			tc:closureMutatedLocals:keys():each(action: local Function(String is ck){
				if { tc:narrowedVars:has(key: ck) } then {
					tc:narrowedVars:remove(key: ck);
				}
			});
		}
		local SemType is resSem: resolveCallReturnType(
			expr: expr,
			call: call,
			targetSem: targetSem,
			method: method,
			expected: expected,
			targetIsSelf: targetIsSelf,
			fnVarSem: fnVarSem
		);
		if { isValueBranch } then { return unifyValueBranchTypes(expr: expr); }
		if { isBranchCall } then { return SemTypes:VOID; }
		if { isLazyCall } then { return qualLazyRet; }
		return resSem;
	}

	## Infers a `lazy({ ... })` or `base:sysinternal:Lazy:eval({ ... })` call,
	## enforcing read-only access to external state inside the initializer closure
	## and unwrapping the closure's yielded return type `T`.
	##
	## @param call: The CallData node.
	## @param expected: Contextual expected [SemType] from the declaration/assignment site.
	## @return: The unwrapped return [SemType] of the lazy initializer.
	Function of SemType is inferLazyCall(CallData is call, SemType is expected){
		local CheckerScopeState is savedLazy: tc:saveScopeState(saveLazyRef: true);

		tc:inBranchClosure: false;
		tc:inValueBranch: !expected:isEmpty() && !expected:isVoid();
		tc:currentYieldExpectedSem: if({ !expected:isEmpty() && !expected:isVoid() }, { expected }, { SemTypes:EMPTY });
		tc:inLazyBlock: true;
		tc:lazyLocalVars: Map();

		times call:args:length() { (Int is lai)
			tc:inferExpressionType(expr: call:args:get(index: lai):value);
		}

		tc:restoreScopeState(state: savedLazy);

		local SemType is lazyRet: SemTypes:ANY;
		if { call:args:length() > 0 } then {
			local NamedArg is a0: call:args:get(index: 0);
			local SemType is fnSem: a0:value:getSemType();
			if { fnSem:hasFunctionReturn() } then {
				lazyRet: fnSem:functionReturn();
			} else {
				if { fnSem:isFunction() } then {
					lazyRet: SemTypes:VOID;
				}
			}
		}
		return lazyRet;
	}

	## True when [className] or one of its non-root ancestors explicitly declares `SpecErrorHandler`.
	Function of Boolean is classHasCustomErrorHandler(String is className){
		return classHasCustomErrorHandlerWalk(className: className, visited: Array());
	}

	Function of Boolean is classHasCustomErrorHandlerWalk(String is className, Array of String is visited){
		if { className == '' || className == 'Class' || className == 'Object' || className == 'Partial' || className == 'Interface'
			|| className == 'Stringable' || className == 'Loadable' || className == 'Any' || className == 'Enum' } then {
			return false;
		}
		if { visited:indexOf(search: className, default: -1) >= 0 } then {
			return false;
		}
		visited:add(item: className);
		local ClassInfo is cls: tc:findClass(name: className);
		if { cls:name == '' || tc:isImplicitRootClass(name: cls:name) } then {
			return false;
		}
		local Boolean is found: false;
		local Int is mi: 0;
		while { !found && mi < cls:members:length() } {
			local Member is m: cls:members:get(index: mi);
			if { m:kind == MemberKind:METHOD && m:name == 'SpecErrorHandler' } then {
				found: true;
			}
			mi++;
		}
		if { found } then {
			return true;
		}
		each cls:baseClasses { (String is baseName)
			if { !found } then {
				local ClassInfo is bCls: tc:findBaseClass(childCls: cls, baseName: baseName);
				if { bCls:name != '' && classHasCustomErrorHandlerWalk(className: tc:classLookupKey(cls: bCls), visited: visited) } then {
					found: true;
				}
			}
		}
		return found;
	}
}
