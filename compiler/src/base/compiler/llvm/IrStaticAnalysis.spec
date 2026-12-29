#! Package base:compiler:llvm
#! Extracted helper class for IrBuilder (IrStaticAnalysis).

Class is IrStaticAnalysis{
	replace [String] is namespace: ['base', 'compiler', 'llvm'];

	merge [[String]] is using: [
		['base', 'compiler', 'llvm', [IrBuilder, UnwindCallEdge]],
		['base', 'compiler', 'ast', [ClassInfo, Member, MemberKind, Parameter, Type, SemType, Statement, Expression, CallData, NamedArg]],
		['base', 'compiler', 'lexer', Keyword],
		['base', 'compiler', 'ir', [IrBinaryCodec, IrType, IrInst, IrBlock, IrStruct, LibCachePolicy, LibMetaSummary, PackageCacheKey, RuntimeSymbols, SpecDepRecord]],
		['base', 'struct', [Array, Map]],
		['base', 'sys', as File()]
	];

	IrBuilder is b;
	Array of String is closureSigs: Array();
	[Int] is closureCallStarts: [];
	[Int] is closureCallEnds: [];
	[UnwindCallEdge] is closureFlatCalls: [];
	String is escParamName: '';
	String is escSelfMethod: '';
	Int is escSelfParamIdx: -1;
	String is escSelfParamName: '';

	replace Function is init(IrBuilder is b){
		:b: b;
	}

	## True when [call] resolves to a Defer facility call (the base:sys
	## wrapper or the sysinternal floor — both bare-named Defer).
	local Function of Boolean is callTargetsDefer(CallData is call){
		if { call:bareProvider == 'Defer' } then { return true; }
		if { call:bareProvider:endsWith(suffix: ':Defer') } then { return true; }
		if { call:target:getSemType():baseName() == 'Defer' } then { return true; }
		return false;
	}

	## True when the enclosing frame is one of the Defer classes themselves —
	## their frames are transparent: they never take a cleanup barrier, so a
	## push made inside them binds to the caller whose source performed it.
	Function of Boolean is frameDeferExcluded(){
		local String is qn: b:clsQNameMap:get(key: b:currentClass, default: '');
		return qn == 'base:sys:Defer' || qn == 'base:sysinternal:Cleanup';
	}

	## Defer-usage scan: whether any Defer facility call appears in [expr]'s
	## SAME-FRAME code. Mirrors collectDeclNamesInExpr's traversal — inline
	## control-flow regions (if/while/match/branch closure args) belong to
	## this frame, while closures passed to regular calls are separate
	## frames and are scanned when their own bodies are lowered.
	local Function of Boolean is bodyUsesDeferInExpr(Expression is expr){
		local Boolean is found: false;
		match expr when [
			Expression:Unary: local Function(String is _op, Expression is operand){
				if { bodyUsesDeferInExpr(expr: operand) } then { found: true; }
			},
			Expression:Binary: local Function(String is _op, Expression is left, Expression is right){
				if { bodyUsesDeferInExpr(expr: left) } then { found: true; }
				if { !found && bodyUsesDeferInExpr(expr: right) } then { found: true; }
			},
			Expression:Cast: local Function(Expression is inner, String is _t, [Expression] is args){
				if { bodyUsesDeferInExpr(expr: inner) } then { found: true; }
				local Int is ai: 0;
				while { ai < args:length() && !found } {
					if { bodyUsesDeferInExpr(expr: args:get(index: ai)) } then { found: true; }
					ai++;
				}
			},
			Expression:FieldAccess: local Function(Expression is target, String is _f){
				if { bodyUsesDeferInExpr(expr: target) } then { found: true; }
			},
			Expression:Index: local Function(Expression is target, Expression is index){
				if { bodyUsesDeferInExpr(expr: target) } then { found: true; }
				if { !found && bodyUsesDeferInExpr(expr: index) } then { found: true; }
			},
			Expression:ArrayLit: local Function([Expression] is items){
				local Int is ii: 0;
				while { ii < items:length() && !found } {
					if { bodyUsesDeferInExpr(expr: items:get(index: ii)) } then { found: true; }
					ii++;
				}
			},
			Expression:MapLit: local Function([Expression] is keys, [Expression] is values){
				local Int is mi: 0;
				while { mi < keys:length() && !found } {
					if { bodyUsesDeferInExpr(expr: keys:get(index: mi)) } then { found: true; }
					if { !found && bodyUsesDeferInExpr(expr: values:get(index: mi)) } then { found: true; }
					mi++;
				}
			},
			Expression:Call: local Function(CallData is call){
				if { callTargetsDefer(call: call) } then { found: true; }
				local Boolean is isInlineCf: isInlineControlFlow(call: call);
				local Int is ci: 0;
				while { ci < call:args:length() && !found } {
					local NamedArg is na: call:args:get(index: ci);
					if { isInlineCf } then {
						match na:value when [
							Expression:AnonFn: local Function(Type is _rt, [Parameter] is _sp, [Statement] is subBody){
								if { bodyUsesDeferInStmts(stmts: subBody) } then { found: true; }
							},
							Expression:MapLit: local Function([Expression] is keys, [Expression] is values){
								local Int is mi: 0;
								while { mi < keys:length() && !found } {
									match keys:get(index: mi) when [
										Expression:AnonFn: local Function(Type is _krt, [Parameter] is _kp, [Statement] is kBody){
											if { bodyUsesDeferInStmts(stmts: kBody) } then { found: true; }
										}
									] default {
										if { bodyUsesDeferInExpr(expr: keys:get(index: mi)) } then { found: true; }
									}
									match values:get(index: mi) when [
										Expression:AnonFn: local Function(Type is _vrt, [Parameter] is _vp, [Statement] is vBody){
											if { bodyUsesDeferInStmts(stmts: vBody) } then { found: true; }
										}
									] default {
										if { !found && bodyUsesDeferInExpr(expr: values:get(index: mi)) } then { found: true; }
									}
									mi++;
								}
							},
							Expression:ArrayLit: local Function([Expression] is items){
								local Int is bi: 0;
								while { bi < items:length() && !found } {
									match items:get(index: bi) when [
										Expression:AnonFn: local Function(Type is _prt, [Parameter] is _pp, [Statement] is pBody){
											if { bodyUsesDeferInStmts(stmts: pBody) } then { found: true; }
										}
									] default {
										if { bodyUsesDeferInExpr(expr: items:get(index: bi)) } then { found: true; }
									}
									bi++;
								}
							}
						] default {
							if { bodyUsesDeferInExpr(expr: na:value) } then { found: true; }
						}
					} else {
						if { bodyUsesDeferInExpr(expr: na:value) } then { found: true; }
					}
					ci++;
				}
			},
			Expression:AnonClass: local Function(ClassInfo is _cls, [NamedArg] is inputArgs){
				local Int is ai: 0;
				while { !found && ai < inputArgs:length() } {
					if { bodyUsesDeferInExpr(expr: inputArgs:get(index: ai):value) } then { found: true; }
					ai++;
				}
			}
		] default {}
		return found;
	}

	Function of Boolean is bodyUsesDeferInStmts([Statement] is stmts){
		local Int is i: 0;
		while { i < stmts:length() } {
			local Statement is st: stmts:get(index: i);
			local Boolean is hit: false;
			match st when [
				Statement:VarDecl: local Function([String] is _m, Type is _t, String is _n, Expression is initExpr, Boolean is hasInit){
					if { hasInit && bodyUsesDeferInExpr(expr: initExpr) } then { hit: true; }
				},
				Statement:Assign: local Function(Expression is t, Expression is v){
					if { bodyUsesDeferInExpr(expr: t) || bodyUsesDeferInExpr(expr: v) } then { hit: true; }
				},
				Statement:Return: local Function(Expression is e, Boolean is hr){
					if { hr && bodyUsesDeferInExpr(expr: e) } then { hit: true; }
				},
				Statement:Forward: local Function([NamedArg] is fargs){
					times fargs:length() { (Int is fi)
						if { bodyUsesDeferInExpr(expr: fargs:get(index: fi):value) } then { hit: true; }
					}
				},
				Statement:Expr: local Function(Expression is e){
					if { bodyUsesDeferInExpr(expr: e) } then { hit: true; }
				}
			] default {}
			if { hit } then { return true; }
			i++;
		}
		return false;
	}

	Function is collectDeclNamesInStmts([Statement] is stmts, Map of Boolean is decls){
		times stmts:length() { (Int is i)
			local Statement is st: stmts:get(index: i);
			match st when [
				Statement:VarDecl: local Function([String] is _m, Type is _t, String is varName, Expression is initExpr, Boolean is hasInit){
					decls:set(key: varName, value: true);
					if { hasInit } then { collectDeclNamesInExpr(expr: initExpr, decls: decls); }
				},
				Statement:Assign: local Function(Expression is t, Expression is v){
					collectDeclNamesInExpr(expr: t, decls: decls);
					collectDeclNamesInExpr(expr: v, decls: decls);
				},
				Statement:Expr: local Function(Expression is e){
					collectDeclNamesInExpr(expr: e, decls: decls);
				},
				Statement:Return: local Function(Expression is e, Boolean is hr){
					if { hr } then { collectDeclNamesInExpr(expr: e, decls: decls); }
				},
				Statement:Forward: local Function([NamedArg] is fargs){
					times fargs:length() { (Int is fi)
						collectDeclNamesInExpr(expr: fargs:get(index: fi):value, decls: decls);
					}
				}
			] default {}
		}
	}

	## Resolves the target class key in [clsMap] for a call eligible for
	## structural control-flow / container-iteration inlining (`Loops`,
	## `Conditional`, or a leaf `Array` / `Array__*` specialization).
	Function of String is resolveInlineTargetClass(CallData is call){
		local String is nm: call:name;
		if { nm == '' || nm == 'init' } then { return ''; }
		if { call:bareProvider:endsWith(suffix: ':sysinternal:Loops') || call:bareProvider:endsWith(suffix: ':sysinternal:Conditional') } then { return ''; }
		local String is clsName: '';
		if { call:bareProvider == 'Loops' || call:bareProvider:endsWith(suffix: ':Loops') || call:target:getSemType():baseName() == 'Loops' } then {
			clsName: 'Loops';
		}
		local Boolean is isCondProv: call:bareProvider == 'Conditional' || call:bareProvider:endsWith(suffix: ':Conditional');
		if { clsName == '' && (isCondProv || call:target:getSemType():baseName() == 'Conditional') } then {
			clsName: 'Conditional';
		}
		if { clsName == '' } then {
			match call:target when [
				Expression:Ident: local Function(String is tn){
					if { tn == 'Loops' || tn == 'Conditional' } then { clsName: tn; }
				},
				Expression:Path: local Function([String] is segs){
					local Int is n: segs:length();
					if { n >= 1 && !(n >= 2 && segs:get(index: n - 2) == 'sysinternal') } then {
						local String is last: segs:get(index: n - 1);
						if { last == 'Loops' || last == 'Conditional' } then { clsName: last; }
					}
				},
				Expression:FieldAccess: local Function(Expression is _obj, String is mem){
					if { mem == 'Loops' || mem == '_import_Loops' } then { clsName: 'Loops'; }
					if { mem == 'Conditional' || mem == '_import_Conditional' } then { clsName: 'Conditional'; }
				}
			] default {}
		}
		if { clsName == '' && !call:isBareCall } then {
			local SemType is recvSem: call:target:getSemType();
			local String is recvKey: recvSem:toKey();
			local Boolean is isArrRecv: recvKey == 'Array' || b:specBaseMap:get(key: recvKey, default: '') == 'Array';
			if { isArrRecv && b:clsMap:has(key: recvKey) } then {
				clsName: recvKey;
			}
		}
		# Generalized `as Function` infix/block-inlining: any concrete `as Provider()`
		# class in `clsMap` (bare provider or explicit receiver) is eligible if the
		# resolved method carries the `as` modifier (checked in resolveInlineLoopMember).
		if { clsName == '' && call:bareProvider != '' } then {
			if { b:clsMap:has(key: call:bareProvider) } then {
				clsName: call:bareProvider;
			} else {
				local Array of String is pParts: call:bareProvider:split(delimiter: ':');
				if { pParts:length() > 1 } then {
					local String is bareName: pParts:get(index: pParts:length() - 1, default: '');
					if { bareName != '' && b:clsMap:has(key: bareName) } then {
						clsName: bareName;
					}
				}
			}
		}
		return clsName;
	}

	## True when [cls] declares no instance fields (so `as Provider()` bare calls
	## have no receiver object, identical to `Conditional` and `Loops`).
	Function of Boolean is isFieldlessInlineProvider(ClassInfo is cls){
		local Boolean is hasField: false;
		local Int is mi: 0;
		while { !hasField && mi < cls:members:length() } {
			local Member is m: cls:members:get(index: mi);
			if { m:kind == MemberKind:FIELD && !m:hasModifier(kw: Keyword:HELD)
				&& m:name != 'namespace' && m:name != 'using' } then {
				hasField: true;
			}
			mi++;
		}
		return !hasField;
	}

	## Structural safety check for receiver-bearing inlined methods (e.g. Array):
	## ensures Function parameters are only invoked directly (never forwarded as
	## closure values to other calls), untyped Function parameters are never
	## consumed as values, and the body does not declare `local Any` temporaries.
	local Function of Boolean is inlineReceiverBodySafe([Statement] is stmts, Map of Boolean is fnParams, Map of Boolean is untypedFnParams){
		local Boolean is safe: true;
		local Int is si: 0;
		while { safe && si < stmts:length() } {
			local Statement is st: stmts:get(index: si);
			match st when [
				Statement:VarDecl: local Function([String] is _m, Type is vt, String is _vn, Expression is initExpr, Boolean is hasInit){
					if { vt:name == 'Any' } then { safe: false; }
					if { safe && hasInit } then {
						safe: inlineReceiverExprSafe(expr: initExpr, fnParams: fnParams, untypedFnParams: untypedFnParams, asStmt: false);
					}
				},
				Statement:Assign: local Function(Expression is t, Expression is v){
					safe: inlineReceiverExprSafe(expr: t, fnParams: fnParams, untypedFnParams: untypedFnParams, asStmt: false) &&
						inlineReceiverExprSafe(expr: v, fnParams: fnParams, untypedFnParams: untypedFnParams, asStmt: false);
				},
				Statement:Expr: local Function(Expression is e){
					safe: inlineReceiverExprSafe(expr: e, fnParams: fnParams, untypedFnParams: untypedFnParams, asStmt: true);
				},
				Statement:Return: local Function(Expression is e, Boolean is hr){
					if { hr } then {
						safe: inlineReceiverExprSafe(expr: e, fnParams: fnParams, untypedFnParams: untypedFnParams, asStmt: false);
					}
				},
				Statement:Forward: local Function([NamedArg] is fargs){
					local Int is fi: 0;
					while { safe && fi < fargs:length() } {
						safe: inlineReceiverExprSafe(expr: fargs:get(index: fi):value, fnParams: fnParams, untypedFnParams: untypedFnParams, asStmt: false);
						fi++;
					}
				}
			] default {}
			si++;
		}
		return safe;
	}

	local Function of Boolean is inlineReceiverExprSafe(
		Expression is expr,
		Map of Boolean is fnParams,
		Map of Boolean is untypedFnParams,
		Boolean is asStmt
	){
		local Boolean is safe: true;
		match expr when [
			Expression:Ident: local Function(String is id){
				if { fnParams:has(key: id) } then { safe: false; }
			},
			Expression:Unary: local Function(String is _op, Expression is operand){
				safe: inlineReceiverExprSafe(expr: operand, fnParams: fnParams, untypedFnParams: untypedFnParams, asStmt: false);
			},
			Expression:Binary: local Function(String is _op, Expression is left, Expression is right){
				safe: inlineReceiverExprSafe(expr: left, fnParams: fnParams, untypedFnParams: untypedFnParams, asStmt: false) &&
					inlineReceiverExprSafe(expr: right, fnParams: fnParams, untypedFnParams: untypedFnParams, asStmt: false);
			},
			Expression:Cast: local Function(Expression is inner, String is _t, [Expression] is args){
				safe: inlineReceiverExprSafe(expr: inner, fnParams: fnParams, untypedFnParams: untypedFnParams, asStmt: false);
				local Int is ai: 0;
				while { safe && ai < args:length() } {
					safe: inlineReceiverExprSafe(expr: args:get(index: ai), fnParams: fnParams, untypedFnParams: untypedFnParams, asStmt: false);
					ai++;
				}
			},
			Expression:FieldAccess: local Function(Expression is target, String is _f){
				safe: inlineReceiverExprSafe(expr: target, fnParams: fnParams, untypedFnParams: untypedFnParams, asStmt: false);
			},
			Expression:Index: local Function(Expression is target, Expression is index){
				safe: inlineReceiverExprSafe(expr: target, fnParams: fnParams, untypedFnParams: untypedFnParams, asStmt: false) &&
					inlineReceiverExprSafe(expr: index, fnParams: fnParams, untypedFnParams: untypedFnParams, asStmt: false);
			},
			Expression:Call: local Function(CallData is c){
				if { c:isBareCall && fnParams:has(key: c:name) } then {
					if { !asStmt && untypedFnParams:has(key: c:name) } then { safe: false; }
				} else {
					safe: inlineReceiverExprSafe(expr: c:target, fnParams: fnParams, untypedFnParams: untypedFnParams, asStmt: false);
				}
				local Int is ai: 0;
				while { safe && ai < c:args:length() } {
					safe: inlineReceiverExprSafe(expr: c:args:get(index: ai):value, fnParams: fnParams, untypedFnParams: untypedFnParams, asStmt: false);
					ai++;
				}
			},
			Expression:AnonFn: local Function(Type is _rt, [Parameter] is _ps, [Statement] is bd){
				safe: inlineReceiverBodySafe(stmts: bd, fnParams: fnParams, untypedFnParams: untypedFnParams);
			},
			Expression:AnonClass: local Function(ClassInfo is _cls, [NamedArg] is inputArgs){
				local Int is ai: 0;
				while { safe && ai < inputArgs:length() } {
					safe: inlineReceiverExprSafe(expr: inputArgs:get(index: ai):value, fnParams: fnParams, untypedFnParams: untypedFnParams, asStmt: false);
					ai++;
				}
			}
		] default {}
		return safe;
	}

	## Resolves a call targeting [Loops], [Conditional], or a leaf [Array]
	## specialization to its concrete [Member] when it can be structurally
	## inlined at the call site: every `Function`-typed parameter receives an
	## inline closure literal, at least one such parameter exists, and the
	## method is not already being inlined (cycle guard).
	Function of Member is resolveInlineLoopMember(CallData is call){
		local Member is empty: (kind: MemberKind:METHOD);
		local String is nm: call:name;
		local String is clsName: resolveInlineTargetClass(call: call);
		if { clsName == '' } then { return empty; }
		if { clsName == 'Loops' && (nm == 'while' || nm == 'loop') } then {
			return empty;
		}
		if { clsName == 'Conditional' && (nm == 'if' || nm == 'branch' || nm == 'try' || nm == 'match') } then {
			return empty;
		}
		local ClassInfo is targetCls: b:clsMap:get(key: clsName, default: ClassInfo:EMPTY);
		if { targetCls:name == '' } then { return empty; }
		local Int is wantIdx: if({ call:overloadIndex >= 0 }, { call:overloadIndex }, { 0 });
		local Int is seenIdx: 0;
		local Member is found: empty;
		local Int is mi: 0;
		while { found:name == '' && mi < targetCls:members:length() } {
			local Member is cand: targetCls:members:get(index: mi);
			if { cand:kind == MemberKind:METHOD && cand:name == nm && !cand:hasModifier(kw: Keyword:HELD) } then {
				if { seenIdx == wantIdx } then {
					found: cand;
				}
				seenIdx++;
			}
			mi++;
		}
		if { found:name == '' || found:body:length() == 0 || found:params:length() == 0 } then {
			return empty;
		}
		local Boolean is isArrCls: clsName == 'Array' || b:specBaseMap:get(key: clsName, default: '') == 'Array';
		if { clsName != 'Loops' && !isArrCls } then {
			# Generalized structural inlining applies only to `as Function` methods
			# (including `Conditional:unless` and field-less `as Provider()` classes).
			if { !found:hasModifier(kw: Keyword:AS) } then { return empty; }
			if { clsName != 'Conditional' && call:isBareCall && !isFieldlessInlineProvider(cls: targetCls) } then { return empty; }
		}
		local String is mKey: "{{clsName}}:{{found:name}}#{{wantIdx}}";
		if { b:inlineActiveMethods:has(key: mKey) } then { return empty; }
		local Boolean is allPos: true;
		local Int is ai: 0;
		while { allPos && ai < call:args:length() } {
			if { call:args:get(index: ai):name != '' } then { allPos: false; }
			ai++;
		}
		local Int is fnCount: 0;
		local Boolean is ok: true;
		local Map of Boolean is fnParamSet: Map();
		local Map of Boolean is untypedFnParamSet: Map();
		local Int is pi: 0;
		while { ok && pi < found:params:length() } {
			local Parameter is p: found:params:get(index: pi);
			local Boolean is hasArg: false;
			local Expression is argVal: Expression:Unknown;
			if { allPos } then {
				if { pi < call:args:length() } then {
					hasArg: true;
					argVal: call:args:get(index: pi):value;
				}
			} else {
				ai: 0;
				while { !hasArg && ai < call:args:length() } {
					local NamedArg is na: call:args:get(index: ai);
					if { na:name == p:name } then {
						hasArg: true;
						argVal: na:value;
					}
					ai++;
				}
			}
			if { p:paramType:name == 'Function' } then {
				local Boolean is isAnon: hasArg && match(on: argVal, when: [
					Expression:AnonFn: local Function of Boolean(Type is _rt, [Parameter] is _ps, [Statement] is _bd){ return true; },
					else: { false }
				]);
				if { isAnon } then {
					fnCount++;
					fnParamSet:set(key: p:name, value: true);
					if { p:paramType:params:length() == 0 } then {
						untypedFnParamSet:set(key: p:name, value: true);
					}
				} else {
					ok: false;
				}
			} else {
				if { !hasArg && !p:hasDefault } then {
					ok: false;
				}
			}
			pi++;
		}
		if { ok && fnCount > 0 } then {
			if { clsName != 'Loops' && clsName != 'Conditional' } then {
				if { found:memberType:name == 'Any' } then { return empty; }
				if { !inlineReceiverBodySafe(stmts: found:body, fnParams: fnParamSet, untypedFnParams: untypedFnParamSet) } then {
					return empty;
				}
			}
			return found;
		}
		return empty;
	}

	## True when [call] directly invokes the caller-return floor primitive
	## (`base:sysinternal:Control:returnCaller` or its `base:sys:Control` wrapper).
	Function of Boolean is isReturnCallerCall(CallData is call){
		if { call:name != 'returnCaller' } then { return false; }
		if { call:bareProvider == 'Control' || call:bareProvider:endsWith(suffix: ':Control') } then {
			return true;
		}
		local Boolean is hit: false;
		match call:target when [
			Expression:Ident: local Function(String is tn){
				if { tn == 'Control' } then { hit: true; }
			},
			Expression:Path: local Function([String] is segs){
				local Int is n: segs:length();
				if { n >= 1 && segs:get(index: n - 1) == 'Control' } then {
					hit: true;
				}
			}
		] default {}
		return hit;
	}

	## Resolves the target class key in [clsMap] for any call (instance receiver,
	## static class target, bare `as` provider, or implicit self call) to support
	## structural caller-return detection without hardcoding class or method names.
	Function of String is resolveCallerReturnTargetClass(CallData is call){
		local String is nm: call:name;
		if { nm == '' || nm == 'init' } then { return ''; }
		if { call:bareProvider:endsWith(suffix: ':sysinternal:Control') } then { return ''; }
		if { !call:isBareCall } then {
			local SemType is recvSem: call:target:getSemType();
			local String is recvBase: recvSem:baseName();
			if { recvBase != '' && b:clsMap:has(key: recvBase) } then {
				return recvBase;
			}
			local String is recvKey: recvSem:toKey();
			if { recvKey != '' && b:clsMap:has(key: recvKey) } then {
				return recvKey;
			}
			local String is targetClsName: '';
			match call:target when [
				Expression:Ident: local Function(String is tn){
					if { b:clsMap:has(key: tn) } then { targetClsName: tn; }
				},
				Expression:Path: local Function([String] is segs){
					local Int is n: segs:length();
					if { n >= 1 && !(n >= 2 && segs:get(index: n - 2) == 'sysinternal') } then {
						local String is last: segs:get(index: n - 1);
						if { b:clsMap:has(key: last) } then { targetClsName: last; }
					}
				}
			] default {}
			if { targetClsName != '' } then { return targetClsName; }
		}
		if { call:bareProvider != '' } then {
			if { b:clsMap:has(key: call:bareProvider) } then { return call:bareProvider; }
			local Array of String is pParts: call:bareProvider:split(delimiter: ':');
			if { pParts:length() > 1 } then {
				local String is bareName: pParts:get(index: pParts:length() - 1, default: '');
				if { bareName != '' && b:clsMap:has(key: bareName) } then { return bareName; }
			}
		}
		if { call:isBareCall && b:currentClass != '' && b:clsMap:has(key: b:currentClass) } then {
			return b:currentClass;
		}
		return '';
	}

	## Structurally checks whether [stmts] reach `Control:returnCaller` directly
	## or transitively through another method in [clsMap] (cycle-guarded by [visited]).
	Function of Boolean is stmtsContainReturnCaller([Statement] is stmts, Map of Boolean is visited){
		local Int is si: 0;
		while { si < stmts:length() } {
			local Boolean is hit: false;
			match stmts:get(index: si) when [
				Statement:Expr: local Function(Expression is e){
					if { exprContainsReturnCaller(expr: e, visited: visited) } then { hit: true; }
				},
				Statement:Return: local Function(Expression is re, Boolean is hasRet){
					if { hasRet && exprContainsReturnCaller(expr: re, visited: visited) } then { hit: true; }
				},
				Statement:VarDecl: local Function([String] is _m, Type is _vt, String is _vn, Expression is ie, Boolean is hasInit){
					if { hasInit && exprContainsReturnCaller(expr: ie, visited: visited) } then { hit: true; }
				},
				Statement:Assign: local Function(Expression is t, Expression is v){
					if { exprContainsReturnCaller(expr: t, visited: visited) || exprContainsReturnCaller(expr: v, visited: visited) } then { hit: true; }
				}
			] default {}
			if { hit } then { return true; }
			si++;
		}
		return false;
	}

	## Structurally checks whether [expr] directly invokes `Control:returnCaller`.
	## (Intentionally non-transitive: a function that *calls* `r:try()` is the
	## target frame that `try()` returns from, not a caller-returning helper itself.)
	Function of Boolean is exprContainsReturnCaller(Expression is expr, Map of Boolean is visited){
		local Boolean is hit: false;
		match expr when [
			Expression:Call: local Function(CallData is cd){
				if { isReturnCallerCall(call: cd) } then {
					hit: true;
				} else {
					if { exprContainsReturnCaller(expr: cd:target, visited: visited) } then { hit: true; }
					local Int is ai: 0;
					while { !hit && ai < cd:args:length() } {
						if { exprContainsReturnCaller(expr: cd:args:get(index: ai):value, visited: visited) } then { hit: true; }
						ai++;
					}
				}
			},
			Expression:AnonFn: local Function(Type is _rt, [Parameter] is _ps, [Statement] is bd){
				if { stmtsContainReturnCaller(stmts: bd, visited: visited) } then { hit: true; }
			},
			Expression:AnonClass: local Function(ClassInfo is _cls, [NamedArg] is inputArgs){
				local Int is ai: 0;
				while { !hit && ai < inputArgs:length() } {
					if { exprContainsReturnCaller(expr: inputArgs:get(index: ai):value, visited: visited) } then { hit: true; }
					ai++;
				}
			},
			Expression:Binary: local Function(String is _op, Expression is l, Expression is r){
				if { exprContainsReturnCaller(expr: l, visited: visited) || exprContainsReturnCaller(expr: r, visited: visited) } then { hit: true; }
			},
			Expression:Unary: local Function(String is _op, Expression is e){
				if { exprContainsReturnCaller(expr: e, visited: visited) } then { hit: true; }
			},
			Expression:FieldAccess: local Function(Expression is o, String is _fn){
				if { exprContainsReturnCaller(expr: o, visited: visited) } then { hit: true; }
			},
			Expression:Index: local Function(Expression is o, Expression is ix){
				if { exprContainsReturnCaller(expr: o, visited: visited) || exprContainsReturnCaller(expr: ix, visited: visited) } then { hit: true; }
			},
			Expression:Cast: local Function(Expression is e, String is _ty, [Expression] is _args){
				if { exprContainsReturnCaller(expr: e, visited: visited) } then { hit: true; }
			},
			Expression:ArrayLit: local Function([Expression] is items){
				local Int is ii: 0;
				while { !hit && ii < items:length() } {
					if { exprContainsReturnCaller(expr: items:get(index: ii), visited: visited) } then { hit: true; }
					ii++;
				}
			},
			Expression:MapLit: local Function([Expression] is keys, [Expression] is vals){
				local Int is mi: 0;
				while { !hit && mi < keys:length() } {
					if { exprContainsReturnCaller(expr: keys:get(index: mi), visited: visited) } then { hit: true; }
					mi++;
				}
				mi: 0;
				while { !hit && mi < vals:length() } {
					if { exprContainsReturnCaller(expr: vals:get(index: mi), visited: visited) } then { hit: true; }
					mi++;
				}
			}
		] default {}
		return hit;
	}

	## Structurally resolves [call] to its concrete [Member] when the callee's
	## body reaches `Control:returnCaller` (directly or transitively), enabling
	## name-agnostic call-site inlining.
	Function of Member is resolveInlineCallerReturnMember(CallData is call){
		local Member is empty: (kind: MemberKind:METHOD);
		if { isReturnCallerCall(call: call) } then { return empty; }
		local String is clsName: resolveCallerReturnTargetClass(call: call);
		if { clsName == '' } then { return empty; }
		local ClassInfo is targetCls: b:clsMap:get(key: clsName, default: ClassInfo:EMPTY);
		if { targetCls:name == '' } then { return empty; }
		local Int is wantIdx: if({ call:overloadIndex >= 0 }, { call:overloadIndex }, { 0 });
		local Int is seenIdx: 0;
		local Member is found: empty;
		local Int is mi: 0;
		while { found:name == '' && mi < targetCls:members:length() } {
			local Member is cand: targetCls:members:get(index: mi);
			if { cand:kind == MemberKind:METHOD && cand:name == call:name } then {
				if { seenIdx == wantIdx } then {
					found: cand;
				}
				seenIdx++;
			}
			mi++;
		}
		if { found:name == '' || found:body:length() == 0 } then { return empty; }
		local String is mKey: "{{clsName}}:{{found:name}}#{{wantIdx}}";
		if { b:inlineActiveMethods:has(key: mKey) } then { return empty; }
		local Map of Boolean is visited: Map();
		visited:set(key: mKey, value: true);
		if { !stmtsContainReturnCaller(stmts: found:body, visited: visited) } then {
			return empty;
		}
		return found;
	}

	Function is collectDeclNamesInExpr(Expression is expr, Map of Boolean is decls){
		match expr when [
			Expression:Unary: local Function(String is _op, Expression is operand){
				collectDeclNamesInExpr(expr: operand, decls: decls);
			},
			Expression:Binary: local Function(String is _op, Expression is left, Expression is right){
				collectDeclNamesInExpr(expr: left, decls: decls);
				collectDeclNamesInExpr(expr: right, decls: decls);
			},
			Expression:Cast: local Function(Expression is inner, String is _t, [Expression] is args){
				collectDeclNamesInExpr(expr: inner, decls: decls);
				times args:length() { (Int is ai)
					collectDeclNamesInExpr(expr: args:get(index: ai), decls: decls);
				}
			},
			Expression:FieldAccess: local Function(Expression is target, String is _f){
				collectDeclNamesInExpr(expr: target, decls: decls);
			},
			Expression:Index: local Function(Expression is target, Expression is index){
				collectDeclNamesInExpr(expr: target, decls: decls);
				collectDeclNamesInExpr(expr: index, decls: decls);
			},
			Expression:ArrayLit: local Function([Expression] is items){
				times items:length() { (Int is ii)
					collectDeclNamesInExpr(expr: items:get(index: ii), decls: decls);
				}
			},
			Expression:MapLit: local Function([Expression] is keys, [Expression] is values){
				times keys:length() { (Int is mi)
					collectDeclNamesInExpr(expr: keys:get(index: mi), decls: decls);
					collectDeclNamesInExpr(expr: values:get(index: mi), decls: decls);
				}
			},
			Expression:Call: local Function(CallData is call){
				collectDeclNamesInExpr(expr: call:target, decls: decls);
				local String is cnm: call:name;
				local Boolean is isInlineCf: isInlineControlFlow(call: call);
				times call:args:length() { (Int is ci)
					local NamedArg is na: call:args:get(index: ci);
					if { isInlineCf } then {
						local Boolean is handledInl: false;
						match na:value when [
							Expression:AnonFn: local Function(Type is _rt, [Parameter] is subParams, [Statement] is subBody){
								handledInl: true;
								times subParams:length() { (Int is pi)
									local Parameter is sp: subParams:get(index: pi);
									decls:set(key: sp:name, value: true);
								}
								collectDeclNamesInStmts(stmts: subBody, decls: decls);
							},
							Expression:MapLit: local Function([Expression] is keys, [Expression] is values){
								if { cnm == 'match' } then {
									handledInl: true;
									times keys:length() { (Int is mi)
										local Expression is mk: keys:get(index: mi);
										local Expression is mv: values:get(index: mi);
										match mk when [
											Expression:AnonFn: local Function(Type is _krt, [Parameter] is kParams, [Statement] is kBody){
												times kParams:length() { (Int is kpi)
													local Parameter is kp: kParams:get(index: kpi);
													decls:set(key: kp:name, value: true);
												}
												collectDeclNamesInStmts(stmts: kBody, decls: decls);
											}
										] default {
											collectDeclNamesInExpr(expr: mk, decls: decls);
										}
										match mv when [
											Expression:AnonFn: local Function(Type is _vrt, [Parameter] is vParams, [Statement] is vBody){
												times vParams:length() { (Int is vpi)
													local Parameter is vp: vParams:get(index: vpi);
													decls:set(key: vp:name, value: true);
												}
												collectDeclNamesInStmts(stmts: vBody, decls: decls);
											}
										] default {
											collectDeclNamesInExpr(expr: mv, decls: decls);
										}
									}
								}
							},
							Expression:ArrayLit: local Function([Expression] is items){
								if { cnm == 'branch' } then {
									handledInl: true;
									times items:length() { (Int is bi)
										local Expression is bItem: items:get(index: bi);
										match bItem when [
											Expression:ArrayLit: local Function([Expression] is pair){
												times pair:length() { (Int is pi)
													local Expression is pItem: pair:get(index: pi);
													match pItem when [
														Expression:AnonFn: local Function(Type is _prt, [Parameter] is pParams, [Statement] is pBody){
															times pParams:length() { (Int is ppi)
																local Parameter is pp: pParams:get(index: ppi);
																decls:set(key: pp:name, value: true);
															}
															collectDeclNamesInStmts(stmts: pBody, decls: decls);
														}
													] default {
														collectDeclNamesInExpr(expr: pItem, decls: decls);
													}
												}
											}
										] default {
											collectDeclNamesInExpr(expr: bItem, decls: decls);
										}
									}
								}
							}
						] default {}
						if { !handledInl } then {
							collectDeclNamesInExpr(expr: na:value, decls: decls);
						}
					} else {
						collectDeclNamesInExpr(expr: na:value, decls: decls);
					}
				}
			},
			Expression:AnonFn: local Function(Type is _rt, [Parameter] is _subParams, [Statement] is _subBody){
			},
			Expression:AnonClass: local Function(ClassInfo is _cls, [NamedArg] is inputArgs){
				times inputArgs:length() { (Int is ai)
					collectDeclNamesInExpr(expr: inputArgs:get(index: ai):value, decls: decls);
				}
			}
		] default {}
	}

	local Function of Boolean is isInlineControlFlow(CallData is call){
		local String is cnm: call:name;
		if { cnm == 'if' || cnm == 'branch' || cnm == 'while' || cnm == 'repeat' || cnm == 'until'
			|| cnm == 'loop' || cnm == 'match' || cnm == 'lazy' || cnm == 'eval' || cnm == 'try' } then {
			return true;
		}
		return resolveInlineLoopMember(call: call):name != '';
	}

	Function is collectAllAnonCapturesInStmts([Statement] is stmts, Map of Boolean is decls, Map of Boolean is out){
		times stmts:length() { (Int is i)
			local Statement is st: stmts:get(index: i);
			match st when [
				Statement:VarDecl: local Function([String] is _m, Type is _t, String is _vn, Expression is initExpr, Boolean is hasInit){
					if { hasInit } then { collectAllAnonCapturesInExpr(expr: initExpr, decls: decls, out: out); }
				},
				Statement:Assign: local Function(Expression is t, Expression is v){
					collectAllAnonCapturesInExpr(expr: t, decls: decls, out: out);
					collectAllAnonCapturesInExpr(expr: v, decls: decls, out: out);
				},
				Statement:Expr: local Function(Expression is e){
					collectAllAnonCapturesInExpr(expr: e, decls: decls, out: out);
				},
				Statement:Return: local Function(Expression is e, Boolean is hr){
					if { hr } then { collectAllAnonCapturesInExpr(expr: e, decls: decls, out: out); }
				},
				Statement:Forward: local Function([NamedArg] is fargs){
					times fargs:length() { (Int is fi)
						collectAllAnonCapturesInExpr(expr: fargs:get(index: fi):value, decls: decls, out: out);
					}
				}
			] default {}
		}
	}

	## Returns the set of parameter names in [params] that are actually captured
	## by any non-inlined closure inside [stmts]. Prevents unrelated closures
	## elsewhere in the enclosing method from forcing heap SpecBox allocation on
	## an inlined loop parameter that happens to share the same variable name.
	Function of Map of Boolean is computeCapturedParamNames([Parameter] is params, [Statement] is stmts){
		local Map of Boolean is decls: Map();
		times params:length() { (Int is pi)
			decls:set(key: params:get(index: pi):name, value: true);
		}
		local Map of Boolean is out: Map();
		collectAllAnonCapturesInStmts(stmts: stmts, decls: decls, out: out);
		return out;
	}

	Function is collectAllAnonCapturesInExpr(Expression is expr, Map of Boolean is decls, Map of Boolean is out){
		match expr when [
			Expression:Unary: local Function(String is _op, Expression is operand){
				collectAllAnonCapturesInExpr(expr: operand, decls: decls, out: out);
			},
			Expression:Binary: local Function(String is _op, Expression is left, Expression is right){
				collectAllAnonCapturesInExpr(expr: left, decls: decls, out: out);
				collectAllAnonCapturesInExpr(expr: right, decls: decls, out: out);
			},
			Expression:Cast: local Function(Expression is inner, String is _t, [Expression] is args){
				collectAllAnonCapturesInExpr(expr: inner, decls: decls, out: out);
				times args:length() { (Int is ai)
					collectAllAnonCapturesInExpr(expr: args:get(index: ai), decls: decls, out: out);
				}
			},
			Expression:FieldAccess: local Function(Expression is target, String is _f){
				collectAllAnonCapturesInExpr(expr: target, decls: decls, out: out);
			},
			Expression:Index: local Function(Expression is target, Expression is index){
				collectAllAnonCapturesInExpr(expr: target, decls: decls, out: out);
				collectAllAnonCapturesInExpr(expr: index, decls: decls, out: out);
			},
			Expression:ArrayLit: local Function([Expression] is items){
				times items:length() { (Int is ii)
					collectAllAnonCapturesInExpr(expr: items:get(index: ii), decls: decls, out: out);
				}
			},
			Expression:MapLit: local Function([Expression] is keys, [Expression] is values){
				times keys:length() { (Int is mi)
					collectAllAnonCapturesInExpr(expr: keys:get(index: mi), decls: decls, out: out);
					collectAllAnonCapturesInExpr(expr: values:get(index: mi), decls: decls, out: out);
				}
			},
			Expression:Call: local Function(CallData is call){
				collectAllAnonCapturesInExpr(expr: call:target, decls: decls, out: out);
				local String is cnm: call:name;
				local Boolean is isInlineCf: isInlineControlFlow(call: call);
				times call:args:length() { (Int is ci)
					local NamedArg is na: call:args:get(index: ci);
					if { isInlineCf } then {
						local Boolean is handledInl: false;
						match na:value when [
							Expression:AnonFn: local Function(Type is _rt, [Parameter] is _sp, [Statement] is subBody){
								handledInl: true;
								collectAllAnonCapturesInStmts(stmts: subBody, decls: decls, out: out);
							},
							Expression:MapLit: local Function([Expression] is keys, [Expression] is values){
								if { cnm == 'match' } then {
									handledInl: true;
									times keys:length() { (Int is mi)
										local Expression is mk: keys:get(index: mi);
										local Expression is mv: values:get(index: mi);
										match mk when [
											Expression:AnonFn: local Function(Type is _krt, [Parameter] is _ksp, [Statement] is kBody){
												collectAllAnonCapturesInStmts(stmts: kBody, decls: decls, out: out);
											}
										] default {
											collectAllAnonCapturesInExpr(expr: mk, decls: decls, out: out);
										}
										match mv when [
											Expression:AnonFn: local Function(Type is _vrt, [Parameter] is _vsp, [Statement] is vBody){
												collectAllAnonCapturesInStmts(stmts: vBody, decls: decls, out: out);
											}
										] default {
											collectAllAnonCapturesInExpr(expr: mv, decls: decls, out: out);
										}
									}
								}
							},
							Expression:ArrayLit: local Function([Expression] is items){
								if { cnm == 'branch' } then {
									handledInl: true;
									times items:length() { (Int is bi)
										local Expression is bItem: items:get(index: bi);
										match bItem when [
											Expression:ArrayLit: local Function([Expression] is pair){
												times pair:length() { (Int is pi)
													local Expression is pItem: pair:get(index: pi);
													match pItem when [
														Expression:AnonFn: local Function(Type is _prt, [Parameter] is _psp, [Statement] is pBody){
															collectAllAnonCapturesInStmts(stmts: pBody, decls: decls, out: out);
														}
													] default {
														collectAllAnonCapturesInExpr(expr: pItem, decls: decls, out: out);
													}
												}
											}
										] default {
											collectAllAnonCapturesInExpr(expr: bItem, decls: decls, out: out);
										}
									}
								}
							}
						] default {}
						if { !handledInl } then {
							collectAllAnonCapturesInExpr(expr: na:value, decls: decls, out: out);
						}
					} else {
						local Boolean is handledNonEsc: false;
						local String is calleeSym: resolveCallSymForEscape(call: call);
						if { calleeSym != '' } then {
							local Boolean is paramNonEsc: (na:name != '' && b:nonEscapingFnParams:has(key: "{{calleeSym}}#{{na:name}}"))
								|| (na:name == '' && b:nonEscapingFnParams:has(key: "{{calleeSym}}@{{ci}}"));
							if { paramNonEsc } then {
								match na:value when [
									Expression:AnonFn: local Function(Type is _rt, [Parameter] is subParams, [Statement] is subBody){
										handledNonEsc: true;
										local Map of Boolean is subBound: Map();
										times subParams:length() { (Int is pi)
											subBound:set(key: subParams:get(index: pi):name, value: true);
										}
										local Map of Boolean is seen: Map();
										local Array of String is caps: Array();
										collectFreeInStmts(stmts: subBody, bound: subBound, outerSlots: decls, seen: seen, out: caps);
										times caps:length() { (Int is capIdx)
											local String is cname: caps:get(index: capIdx, default: '');
											if { cname != '' && cname != ':' } then {
												if { varAssignedInStmts(stmts: subBody, targetName: cname) } then {
													b:nonEscapingMutatedNames:set(key: cname, value: true);
												} else {
													b:byValCapturedNames:set(key: cname, value: true);
												}
											}
										}
										collectAllAnonCapturesInStmts(stmts: subBody, decls: decls, out: out);
									}
								] default {}
							}
						}
						if { !handledNonEsc } then {
							collectAllAnonCapturesInExpr(expr: na:value, decls: decls, out: out);
						}
					}
				}
			},
			Expression:AnonFn: local Function(Type is _rt, [Parameter] is subParams, [Statement] is subBody){
				local Map of Boolean is subBound: Map();
				times subParams:length() { (Int is pi)
					local Parameter is sp: subParams:get(index: pi);
					subBound:set(key: sp:name, value: true);
				}
				local Map of Boolean is seen: Map();
				local Array of String is caps: Array();
				collectFreeInStmts(stmts: subBody, bound: subBound, outerSlots: decls, seen: seen, out: caps);
				times caps:length() { (Int is ci)
					local String is cname: caps:get(index: ci, default: '');
					if { cname != ':' } then {
						out:set(key: cname, value: true);
					}
				}
				collectAllAnonCapturesInStmts(stmts: subBody, decls: decls, out: out);
			},
			Expression:AnonClass: local Function(ClassInfo is _cls, [NamedArg] is inputArgs){
				times inputArgs:length() { (Int is ai)
					collectAllAnonCapturesInExpr(expr: inputArgs:get(index: ai):value, decls: decls, out: out);
				}
			}
		] default {}
	}

	Function of String is findCustomErrorHandlerCallee(String is clsName){
		return findCustomErrorHandlerWalk(clsName: clsName, visited: Map());
	}

	local Function of String is findCustomErrorHandlerWalk(String is clsName, Map of Boolean is visited){
		if { clsName == '' || clsName == 'Class' || clsName == 'Object' || clsName == 'Partial' || clsName == 'Interface'
			|| clsName == 'Stringable' || clsName == 'Loadable' || clsName == 'Any' || clsName == 'Enum' } then {
			return '';
		}
		local String is qn: clsName;
		if { b:clsQNameMap:has(key: clsName) } then {
			qn: '' . b:clsQNameMap:get(key: clsName, default: '');
		}
		if { visited:has(key: qn) || !b:clsMap:has(key: qn) } then {
			return '';
		}
		visited:set(key: qn, value: true);
		local ClassInfo is cls: b:clsMap:get(key: qn, default: ClassInfo(name: '', baseClass: '', members: []));
		local Int is mi: 0;
		while { mi < cls:members:length() } {
			local Member is m: cls:members:get(index: mi);
			if { m:kind == MemberKind:METHOD && m:name == 'SpecErrorHandler' && !m:hasModifier(kw: Keyword:HELD) } then {
				return b:irStructNameForClass(cls: cls) . '_SpecErrorHandler';
			}
			mi++;
		}
		local Int is bi: 0;
		while { bi < cls:baseClasses:length() } {
			local String is bname: cls:baseClasses:get(index: bi);
			local ClassInfo is bcls: b:resolveBaseClass(cls: cls, bname: bname, clsMap: b:clsMap);
			if { b:fullClassKey(cls: bcls) != b:fullClassKey(cls: cls) } then {
				local String is found: findCustomErrorHandlerWalk(clsName: b:irStructNameForClass(cls: bcls), visited: visited);
				if { found != '' } then {
					return found;
				}
			}
			bi++;
		}
		return '';
	}

	local Function is recordClosureMaxArity(String is retKey, Int is reqArity){
		local Int is cur: b:maxClosureReqArity:get(key: retKey, default: 0);
		if { reqArity > cur } then {
			b:maxClosureReqArity:set(key: retKey, value: reqArity);
		}
	}

	local Function is recordAllRetMaxArity(Int is reqArity){
		recordClosureMaxArity(retKey: IrType:Void as String, reqArity: reqArity);
		recordClosureMaxArity(retKey: IrType:I64 as String, reqArity: reqArity);
		recordClosureMaxArity(retKey: IrType:F64 as String, reqArity: reqArity);
		recordClosureMaxArity(retKey: IrType:I1 as String, reqArity: reqArity);
		recordClosureMaxArity(retKey: IrType:Ptr as String, reqArity: reqArity);
		recordClosureMaxArity(retKey: IrType:I32 as String, reqArity: reqArity);
		recordClosureMaxArity(retKey: IrType:F32 as String, reqArity: reqArity);
		recordClosureMaxArity(retKey: IrType:I8 as String, reqArity: reqArity);
	}

	local Function of String is resolveMethodRefRetKey(Expression is expr){
		if { expr:methodRefIsCtor } then { return IrType:Ptr as String; }
		if { !b:clsMap:has(key: expr:methodRefOwner) } then { return ''; }
		local ClassInfo is cls: b:clsMap:get(key: expr:methodRefOwner, default: ClassInfo:EMPTY);
		local Int is ov: 0;
		local Int is mi: 0;
		while { mi < cls:members:length() } {
			local Member is m: cls:members:get(index: mi);
			if { m:kind == MemberKind:METHOD && m:name == expr:methodRefName } then {
				if { ov == expr:methodRefOverload } then {
					return b:irTypeForNode(t: m:memberType) as String;
				}
				ov++;
			}
			mi++;
		}
		return '';
	}

	local Function is recordMethodRefClosure(Expression is expr){
		local String is mname: expr:methodRefName;
		local String is ovSuf: if({ expr:methodRefOverload > 0 }, { "_{{(expr:methodRefOverload + 1)}}" }, { '' });
		local String is ownerStruct: b:cStructName(qname: expr:methodRefOwner);
		local Int is boundArity: if({ expr:methodRefBoundArity >= 0 }, { expr:methodRefBoundArity }, { 0 });
		local String is exactRet: resolveMethodRefRetKey(expr: expr);
		local Int is cStart: closureFlatCalls:length();
		if { expr:methodRefIsCtor } then {
			closureFlatCalls:push(item: UnwindCallEdge:Direct(sym: "{{ownerStruct}}_init{{ovSuf}}"));
		} else {
			closureFlatCalls:push(item: UnwindCallEdge:Direct(sym: "{{ownerStruct}}_{{mname}}{{ovSuf}}"));
			if { !expr:methodRefIsHeld } then {
				closureFlatCalls:push(item: UnwindCallEdge:Dynamic(methodName: mname));
			}
		}
		local Int is cEnd: closureFlatCalls:length();
		if { exactRet != '' } then {
			recordClosureMaxArity(retKey: exactRet, reqArity: boundArity);
			closureSigs:add(item: "{{exactRet}}:{{boundArity}}");
			closureCallStarts:push(item: cStart);
			closureCallEnds:push(item: cEnd);
		} else {
			recordAllRetMaxArity(reqArity: boundArity);
			local [IrType] is allTys: [IrType:Void, IrType:I64, IrType:F64, IrType:I1, IrType:Ptr, IrType:I32, IrType:F32, IrType:I8];
			times allTys:length() { (Int is ti)
				closureSigs:add(item: "{{(allTys:get(index: ti) as String)}}:{{boundArity}}");
				closureCallStarts:push(item: cStart);
				closureCallEnds:push(item: cEnd);
			}
		}
	}

	local Function is collectCallsInStmts([Statement] is stmts, Map of Boolean is fnVars, [UnwindCallEdge] is outCalls, String is curClsName: ''){
		times stmts:length() { (Int is i)
			local Statement is st: stmts:get(index: i);
			match st when [
				Statement:VarDecl: local Function([String] is _m, Type is vt, String is vn, Expression is ie, Boolean is hi){
					if { vt:isFunction() } then {
						fnVars:set(key: vn, value: true);
					}
					if { hi } then {
						collectCallsInExpr(expr: ie, fnVars: fnVars, outCalls: outCalls, curClsName: curClsName);
					}
				},
				Statement:Assign: local Function(Expression is at, Expression is av){
					collectCallsInExpr(expr: at, fnVars: fnVars, outCalls: outCalls, curClsName: curClsName);
					collectCallsInExpr(expr: av, fnVars: fnVars, outCalls: outCalls, curClsName: curClsName);
				},
				Statement:Return: local Function(Expression is re, Boolean is hr){
					if { hr } then {
						collectCallsInExpr(expr: re, fnVars: fnVars, outCalls: outCalls, curClsName: curClsName);
					}
				},
				Statement:Forward: local Function([NamedArg] is fargs){
					times fargs:length() { (Int is fi)
						collectCallsInExpr(expr: fargs:get(index: fi):value, fnVars: fnVars, outCalls: outCalls, curClsName: curClsName);
					}
				},
				Statement:Expr: local Function(Expression is es){
					collectCallsInExpr(expr: es, fnVars: fnVars, outCalls: outCalls, curClsName: curClsName);
				}
			] default {}
		}
	}

	local Function is collectCallsInExpr(
		Expression is expr,
		Map of Boolean is fnVars,
		[UnwindCallEdge] is outCalls,
		String is curClsName: '',
		Boolean is isInlineBlock: false
	){
		if { expr:methodRefName != '' } then {
			recordMethodRefClosure(expr: expr);
		}
		match expr when [
			Expression:Unary: local Function(String is _op, Expression is opnd){
				collectCallsInExpr(expr: opnd, fnVars: fnVars, outCalls: outCalls, curClsName: curClsName);
			},
			Expression:Binary: local Function(String is _op, Expression is l, Expression is r){
				collectCallsInExpr(expr: l, fnVars: fnVars, outCalls: outCalls, curClsName: curClsName);
				collectCallsInExpr(expr: r, fnVars: fnVars, outCalls: outCalls, curClsName: curClsName);
			},
			Expression:Cast: local Function(Expression is inner, String is _t, [Expression] is args){
				collectCallsInExpr(expr: inner, fnVars: fnVars, outCalls: outCalls, curClsName: curClsName);
				times args:length() { (Int is ai)
					collectCallsInExpr(expr: args:get(index: ai), fnVars: fnVars, outCalls: outCalls, curClsName: curClsName);
				}
			},
			Expression:FieldAccess: local Function(Expression is t, String is _f){
				collectCallsInExpr(expr: t, fnVars: fnVars, outCalls: outCalls, curClsName: curClsName);
			},
			Expression:Index: local Function(Expression is t, Expression is idx){
				collectCallsInExpr(expr: t, fnVars: fnVars, outCalls: outCalls, curClsName: curClsName);
				collectCallsInExpr(expr: idx, fnVars: fnVars, outCalls: outCalls, curClsName: curClsName);
			},
			Expression:ArrayLit: local Function([Expression] is items){
				times items:length() { (Int is ii)
					collectCallsInExpr(expr: items:get(index: ii), fnVars: fnVars, outCalls: outCalls, curClsName: curClsName);
				}
			},
			Expression:MapLit: local Function([Expression] is keys, [Expression] is vals){
				times keys:length() { (Int is mi)
					collectCallsInExpr(expr: keys:get(index: mi), fnVars: fnVars, outCalls: outCalls, curClsName: curClsName);
					collectCallsInExpr(expr: vals:get(index: mi), fnVars: fnVars, outCalls: outCalls, curClsName: curClsName);
				}
			},
			Expression:AnonFn: local Function(Type is rt, [Parameter] is subParams, [Statement] is subBody){
				times subParams:length() { (Int is pi)
					local Parameter is sp: subParams:get(index: pi);
					if { sp:paramType:isFunction() } then {
						fnVars:set(key: sp:name, value: true);
					}
				}
				collectCallsInStmts(stmts: subBody, fnVars: fnVars, outCalls: outCalls, curClsName: curClsName);
				if { !isInlineBlock } then {
					local Int is reqArity: 0;
					times subParams:length() { (Int is pi)
						if { !subParams:get(index: pi):hasDefault } then { reqArity++; }
					}
					local String is retKey: b:irTypeForNode(t: rt) as String;
					recordClosureMaxArity(retKey: retKey, reqArity: reqArity);
					local Int is cStart: closureFlatCalls:length();
					collectCallsInStmts(stmts: subBody, fnVars: fnVars, outCalls: closureFlatCalls, curClsName: curClsName);
					local Int is cEnd: closureFlatCalls:length();
					local Int is ar: reqArity;
					while { ar <= subParams:length() } {
						closureSigs:add(item: "{{retKey}}:{{ar}}");
						closureCallStarts:push(item: cStart);
						closureCallEnds:push(item: cEnd);
						ar++;
					}
				}
			},
			Expression:AnonClass: local Function(ClassInfo is cls, [NamedArg] is inputArgs){
				if { cls:name != '' } then {
					outCalls:push(item: UnwindCallEdge:Direct(sym: b:cStructName(qname: cls:name) . '_init'));
				}
				times inputArgs:length() { (Int is ai)
					collectCallsInExpr(expr: inputArgs:get(index: ai):value, fnVars: fnVars, outCalls: outCalls, curClsName: curClsName);
				}
			},
			Expression:Call: local Function(CallData is call){
				local String is cnm: call:name;
				if { cnm == 'callCatching' } then {
					return;
				}
				if { cnm == 'raiseError' } then {
					local String is ek: extractRaiseErrorKind(call: call);
					if { ek != '' } then {
						outCalls:push(item: UnwindCallEdge:SeedKind(errorKind: ek));
					} else {
						outCalls:push(item: UnwindCallEdge:Seed);
					}
				} else if { cnm == 'raisePendingError' || cnm == 'raisePendingErrorAddr' || cnm == 'invokeVoid' || cnm == 'invoke_void' } then {
					outCalls:push(item: UnwindCallEdge:Seed);
				}
				if { call:isBareCall && fnVars:has(key: cnm) } then {
					local SemType is callSem: expr:getSemType();
					if { callSem:isAny() } then {
						outCalls:push(item: UnwindCallEdge:Seed);
					} else {
						local String is cRetKey: b:irTypeForSem(st: callSem) as String;
						outCalls:push(item: UnwindCallEdge:Closure(sigKey: "{{cRetKey}}:{{call:args:length()}}"));
					}
				}
				if { cnm == 'init' } then {
					match call:target when [
						Expression:Ident: local Function(String is tname){
							if { tname != ':' && tname != '' } then {
								outCalls:push(item: UnwindCallEdge:Direct(sym: b:cStructName(qname: tname) . '_init'));
							}
						}
					] default {}
				} else {
					if { cnm != 'if' && cnm != 'while' && cnm != 'until' && cnm != 'repeat' && cnm != 'match' && cnm != 'branch' && cnm != 'lazy' && cnm != 'eval' && cnm != 'destroy' } then {
						local SemType is rtSem: call:target:getSemType();
						if { rtSem:isLocked() && cnm == 'with' } then {
							local SemType is lkCallSem: expr:getSemType();
							if { lkCallSem:isAny() } then {
								outCalls:push(item: UnwindCallEdge:Seed);
							} else {
								local String is lkRetKey: b:irTypeForSem(st: lkCallSem) as String;
								outCalls:push(item: UnwindCallEdge:Closure(sigKey: "{{lkRetKey}}:1"));
							}
						} else {
						local String is recvStruct: '';
						if { !rtSem:isEmpty() && !rtSem:isAny() } then {
							local String is rBase: rtSem:baseName();
							if { !b:clsMap:has(key: rBase) } then {
								rBase: rtSem:rootName();
							}
							if { b:clsMap:has(key: rBase) } then {
								recvStruct: b:cStructName(qname: rBase);
							}
						}
						if { recvStruct == '' } then {
							match call:target when [
								Expression:Ident: local Function(String is tname){
									if { tname == ':' && curClsName != '' } then {
										recvStruct: curClsName;
									} else {
										if { tname != '' && b:clsMap:has(key: tname) } then {
											recvStruct: b:cStructName(qname: tname);
										}
									}
								}
							] default {}
						}
						if { recvStruct != '' } then {
							local String is ovSuf: if({ call:overloadIndex > 0 }, { "_{{(call:overloadIndex + 1)}}" }, { '' });
							outCalls:push(item: UnwindCallEdge:Direct(sym: "{{recvStruct}}_{{cnm}}{{ovSuf}}"));
						} else {
							outCalls:push(item: UnwindCallEdge:Dynamic(methodName: cnm));
						}
						}
					}
				}
				collectCallsInExpr(expr: call:target, fnVars: fnVars, outCalls: outCalls, curClsName: curClsName);
				local Boolean is inlineBlk: isInlineControlFlow(call: call);
				times call:args:length() { (Int is cai)
					local NamedArg is cna: call:args:get(index: cai);
					collectCallsInExpr(expr: cna:value, fnVars: fnVars, outCalls: outCalls, curClsName: curClsName, isInlineBlock: inlineBlk);
				}
			}
		] default {}
	}

	local Function of String is extractRaiseErrorKind(CallData is call){
		if { call:args:length() == 0 } then { return ''; }
		local SemType is argSem: call:args:get(index: 0):value:getSemType();
		return match(on: argSem, when: [
			SemType:Named: local Function of String([String] is path, [SemType] is params){
				if { path:length() > 0 && path:get(index: path:length() - 1) == 'SpecError' && params:length() > 0 } then {
					return match(on: params:get(index: 0), when: [
						SemType:Named: local Function of String([String] is ep, [SemType] is _ep2){
							if { ep:length() > 0 } then {
								local String is nm: ep:get(index: ep:length() - 1);
								if { nm != 'Any' && b:clsMap:has(key: nm) } then {
									return nm;
								}
							}
							return '';
						},
						else: { '' }
					]);
				}
				return '';
			},
			else: { '' }
		]);
	}

	local Function of Boolean is mergeUnwindKind(Map of String is m, String is key, String is kind){
		if { kind == '' } then { return false; }
		local String is cur: m:get(key: key, default: '');
		if { cur == '' } then {
			m:set(key: key, value: kind);
			return true;
		}
		if { cur == kind } then { return false; }
		local Array of String is parts: cur:split(delimiter: ',');
		local Boolean is found: false;
		times parts:length() { (Int is pi)
			if { parts:get(index: pi, default: '') == kind } then { found: true; }
		}
		if { found } then { return false; }
		parts:add(item: kind);
		# Keep deterministic alphabetical order with '*' (unknown) last.
		local Int is n: parts:length();
		local Int is i: n - 1;
		while { i > 0 } {
			local String is a: parts:get(index: i - 1, default: '');
			local String is bStr: parts:get(index: i, default: '');
			local Boolean is swap: (a == '*' && bStr != '*') || (a != '*' && bStr != '*' && a > bStr);
			if { swap } then {
				parts:set(index: i - 1, item: bStr);
				parts:set(index: i, item: a);
				i--;
			} else {
				i: 0;
			}
		}
		m:set(key: key, value: parts:join(separator: ','));
		return true;
	}

	local Function of Boolean is mergeUnwindKindList(Map of String is m, String is key, String is kindsCsv){
		if { kindsCsv == '' } then { return false; }
		local Boolean is changed: false;
		local Array of String is items: kindsCsv:split(delimiter: ',');
		times items:length() { (Int is ii)
			if { mergeUnwindKind(m: m, key: key, kind: items:get(index: ii, default: '')) } then {
				changed: true;
			}
		}
		return changed;
	}

	local Function of Boolean is markMethodUnwindKinds(ClassInfo is cls, String is sname, String is bareName, String is fnSym, String is kindsCsv){
		if { kindsCsv == '' } then { return false; }
		local Boolean is changed: mergeUnwindKindList(m: b:unwindKindsByFn, key: fnSym, kindsCsv: kindsCsv);
		local String is basePrefix: "{{sname}}_{{bareName}}";
		local String is ovSuf: if({ fnSym:length() > basePrefix:length() && fnSym:startsWith(prefix: basePrefix) }, {
			fnSym:substring(start: basePrefix:length(), end: fnSym:length())
		}, { '' });
		if { bareName != 'init' } then {
			if { mergeUnwindKindList(m: b:unwindKindsByMethod, key: bareName, kindsCsv: kindsCsv) } then {
				changed: true;
			}
			local Array of String is ancs: Array();
			b:collectAncestors(cls: cls, seen: Map(), out: ancs);
			if { b:specBaseMap:has(key: cls:qualifiedName()) } then {
				local String is gb: b:specBaseMap:get(key: cls:qualifiedName(), default: '');
				if { gb != '' } then {
					ancs:add(item: gb);
				}
			}
			times ancs:length() { (Int is ai)
				local String is anc: ancs:get(index: ai, default: '');
				if { anc != '' } then {
					if { mergeUnwindKindList(m: b:unwindKindsByFn, key: "{{b:cStructName(qname: anc)}}_{{bareName}}{{ovSuf}}", kindsCsv: kindsCsv) } then {
						changed: true;
					}
				}
			}
		}
		return changed;
	}

	local Function is markMethodCanUnwind(ClassInfo is cls, String is sname, String is bareName, String is fnSym){
		b:canUnwindCallees:set(key: fnSym, value: true);
		local String is basePrefix: "{{sname}}_{{bareName}}";
		local String is ovSuf: if({ fnSym:length() > basePrefix:length() && fnSym:startsWith(prefix: basePrefix) }, {
			fnSym:substring(start: basePrefix:length(), end: fnSym:length())
		}, { '' });
		if { bareName != 'init' } then {
			b:canUnwindMethodNames:set(key: bareName, value: true);
			local Array of String is ancs: Array();
			b:collectAncestors(cls: cls, seen: Map(), out: ancs);
			if { b:specBaseMap:has(key: cls:qualifiedName()) } then {
				local String is gb: b:specBaseMap:get(key: cls:qualifiedName(), default: '');
				if { gb != '' } then {
					ancs:add(item: gb);
				}
			}
			times ancs:length() { (Int is ai)
				local String is anc: ancs:get(index: ai, default: '');
				if { anc != '' } then {
					b:canUnwindCallees:set(key: "{{b:cStructName(qname: anc)}}_{{bareName}}{{ovSuf}}", value: true);
				}
			}
		}
	}

	local Function is scanClassUnwindCalls(
		ClassInfo is cls,
		Array of String is methodSyms,
		Array of String is methodBareNames,
		Array of String is methodSnames,
		[ClassInfo] is methodClasses,
		[Int] is methodCallStarts,
		[Int] is methodCallEnds,
		[UnwindCallEdge] is flatCalls
	){
		if { b:bindings:isSysinternal(cls: cls) } then { return; }
		local String is sname: b:irStructNameForClass(cls: cls);
		local Map of Int is mCounts: Map();
		times cls:members:length() { (Int is mi)
			local Member is m: cls:members:get(index: mi);
			if { !cls:bodiesOmitted && m:kind == MemberKind:FIELD && m:hasInit } then {
				local Int is fStart: flatCalls:length();
				collectCallsInExpr(expr: m:initExpr, fnVars: Map(), outCalls: flatCalls, curClsName: sname);
				local Int is fEnd: flatCalls:length();
				if { fEnd > fStart } then {
					local Boolean is fHasSeed: false;
					local String is initSym: "{{sname}}_init";
					range fStart fEnd { (Int is fki)
						match flatCalls:get(index: fki) when [
							UnwindCallEdge:Seed: {
								markMethodUnwindKinds(cls: cls, sname: sname, bareName: 'init', fnSym: initSym, kindsCsv: '*');
								fHasSeed: true;
							},
							UnwindCallEdge:SeedKind: local Function(String is ek){
								markMethodUnwindKinds(cls: cls, sname: sname, bareName: 'init', fnSym: initSym, kindsCsv: ek);
								fHasSeed: true;
							},
							else: {}
						]
					}
					if { fHasSeed } then {
						markMethodCanUnwind(cls: cls, sname: sname, bareName: 'init', fnSym: initSym);
					}
					methodSyms:add(item: initSym);
					methodBareNames:add(item: 'init');
					methodSnames:add(item: sname);
					methodClasses:push(item: cls);
					methodCallStarts:push(item: fStart);
					methodCallEnds:push(item: fEnd);
				}
			} else {
				if { (!cls:bodiesOmitted || m:isSpecializedGeneric) && m:kind == MemberKind:METHOD && m:body:length() > 0 && m:name != 'destroy' } then {
					local Int is ovIdx: mCounts:get(key: m:name, default: 0);
					mCounts:set(key: m:name, value: ovIdx + 1);
					local String is fnSym: if({ ovIdx > 0 }, { "{{sname}}_{{m:name}}_{{(ovIdx + 1)}}" }, { "{{sname}}_{{m:name}}" });
					local Map of Boolean is fnVars: Map();
					times m:params:length() { (Int is pi)
						local Parameter is p: m:params:get(index: pi);
						if { p:paramType:isFunction() } then { fnVars:set(key: p:name, value: true); }
					}
					local Int is startIdx: flatCalls:length();
					collectCallsInStmts(stmts: m:body, fnVars: fnVars, outCalls: flatCalls, curClsName: sname);
					local Int is endIdx: flatCalls:length();
					local Boolean is hasSeed: false;
					range startIdx endIdx { (Int is ki)
						match flatCalls:get(index: ki) when [
							UnwindCallEdge:Seed: {
								markMethodUnwindKinds(cls: cls, sname: sname, bareName: m:name, fnSym: fnSym, kindsCsv: '*');
								hasSeed: true;
							},
							UnwindCallEdge:SeedKind: local Function(String is ek){
								markMethodUnwindKinds(cls: cls, sname: sname, bareName: m:name, fnSym: fnSym, kindsCsv: ek);
								hasSeed: true;
							},
							else: {}
						]
					}
					if { hasSeed } then {
						markMethodCanUnwind(cls: cls, sname: sname, bareName: m:name, fnSym: fnSym);
					}
					methodSyms:add(item: fnSym);
					methodBareNames:add(item: m:name);
					methodSnames:add(item: sname);
					methodClasses:push(item: cls);
					methodCallStarts:push(item: startIdx);
					methodCallEnds:push(item: endIdx);
				}
			}
		}
	}

	Function is computeNonEscapingFnParams([ClassInfo] is allClasses){
		b:nonEscapingFnParams: Map();
		local Map of Boolean is overridden: Map();
		times allClasses:length() { (Int is ci)
			markOverriddenForClass(cls: allClasses:get(index: ci), overridden: overridden);
		}
		b:overriddenMethods: overridden;
		times allClasses:length() { (Int is ci)
			scanClassNonEscaping(cls: allClasses:get(index: ci), overridden: overridden);
		}
	}

	local Function is markOverriddenForClass(ClassInfo is cls, Map of Boolean is overridden){
		if { b:bindings:isSysinternal(cls: cls) } then { return; }
		local Array of String is ancs: Array();
		b:collectAncestors(cls: cls, seen: Map(), out: ancs);
		if { ancs:length() == 0 } then { return; }
		times cls:members:length() { (Int is mi)
			local Member is m: cls:members:get(index: mi);
			if { m:kind == MemberKind:METHOD && m:name != 'init' && m:name != 'destroy' } then {
				times ancs:length() { (Int is ai)
					local String is anc: ancs:get(index: ai, default: '');
					if { anc != '' } then {
						overridden:set(key: "{{b:cStructName(qname: anc)}}_{{m:name}}", value: true);
					}
				}
			}
		}
	}

	local Function is scanClassNonEscaping(ClassInfo is cls, Map of Boolean is overridden){
		if { b:bindings:isSysinternal(cls: cls) } then { return; }
		local String is sname: b:irStructNameForClass(cls: cls);
		local Map of Int is mCounts: Map();
		times cls:members:length() { (Int is mi)
			local Member is m: cls:members:get(index: mi);
			if { (!cls:bodiesOmitted || m:isSpecializedGeneric) && m:kind == MemberKind:METHOD && m:body:length() > 0 && m:name != 'destroy' } then {
				local Int is ovIdx: mCounts:get(key: m:name, default: 0);
				mCounts:set(key: m:name, value: ovIdx + 1);
				if { !overridden:has(key: "{{sname}}_{{m:name}}") } then {
					local String is fnSym: if({ ovIdx > 0 }, { "{{sname}}_{{m:name}}_{{(ovIdx + 1)}}" }, { "{{sname}}_{{m:name}}" });
					scanMethodNonEscaping(m: m, fnSym: fnSym);
				}
			}
		}
	}

	local Function is scanMethodNonEscaping(Member is m, String is fnSym){
		times m:params:length() { (Int is pi)
			local Parameter is p: m:params:get(index: pi);
			if { p:paramType:isFunction() } then {
				escParamName: p:name;
				escSelfMethod: m:name;
				escSelfParamIdx: pi;
				escSelfParamName: p:name;
				if { !paramEscapesInStmts(stmts: m:body) } then {
					b:nonEscapingFnParams:set(key: "{{fnSym}}#{{p:name}}", value: true);
					b:nonEscapingFnParams:set(key: "{{fnSym}}@{{pi}}", value: true);
				}
			}
		}
	}

	local Function of String is resolveCallSymForEscape(CallData is call){
		local String is cnm: call:name;
		if { cnm == '' || cnm == 'init' } then { return ''; }
		local SemType is rtSem: call:target:getSemType();
		local String is recvStruct: '';
		if { !rtSem:isEmpty() && !rtSem:isAny() } then {
			local String is rBase: rtSem:baseName();
			if { !b:clsMap:has(key: rBase) } then { rBase: rtSem:rootName(); }
			if { b:clsMap:has(key: rBase) } then { recvStruct: b:cStructName(qname: rBase); }
		}
		if { recvStruct == '' } then {
			match call:target when [
				Expression:Ident: local Function(String is tname){
					if { tname == ':' && b:currentClass != '' } then {
						recvStruct: b:currentClass;
					} else {
						if { tname != '' && b:clsMap:has(key: tname) } then {
							recvStruct: b:cStructName(qname: tname);
						}
					}
				}
			] default {}
		}
		if { recvStruct == '' } then { return ''; }
		local String is ovSuf: if({ call:overloadIndex > 0 }, { "_{{(call:overloadIndex + 1)}}" }, { '' });
		return "{{recvStruct}}_{{cnm}}{{ovSuf}}";
	}

	local Function of Boolean is paramEscapesInStmts([Statement] is stmts){
		local Int is i: 0;
		while { i < stmts:length() } {
			local Boolean is esc: match(on: stmts:get(index: i), when: [
				Statement:VarDecl: local Function of Boolean([String] is _m, Type is _t, String is vn, Expression is ie, Boolean is hi){
					if { vn == escParamName } then { return true; }
					return hi && paramEscapesInExpr(expr: ie);
				},
				Statement:Assign: local Function of Boolean(Expression is at, Expression is av){
					return paramEscapesInExpr(expr: at) || paramEscapesInExpr(expr: av);
				},
				Statement:Return: local Function of Boolean(Expression is re, Boolean is hr){
					return hr && paramEscapesInExpr(expr: re);
				},
				Statement:Forward: local Function of Boolean([NamedArg] is fargs){
					local Int is fi: 0;
					while { fi < fargs:length() } {
						if { paramEscapesInExpr(expr: fargs:get(index: fi):value) } then { return true; }
						fi++;
					}
					return false;
				},
				Statement:Expr: local Function of Boolean(Expression is es){
					return paramEscapesInExpr(expr: es);
				},
				else: { return false; }
			]);
			if { esc } then { return true; }
			i++;
		}
		return false;
	}

	local Function of Boolean is paramEscapesInExpr(Expression is expr){
		return match(on: expr, when: [
			Expression:Ident: local Function of Boolean(String is nm){ return nm == escParamName; },
			Expression:Unary: local Function of Boolean(String is _op, Expression is opnd){
				return paramEscapesInExpr(expr: opnd);
			},
			Expression:Binary: local Function of Boolean(String is _op, Expression is l, Expression is r){
				return paramEscapesInExpr(expr: l) || paramEscapesInExpr(expr: r);
			},
			Expression:Cast: local Function of Boolean(Expression is inner, String is _t, [Expression] is args){
				if { paramEscapesInExpr(expr: inner) } then { return true; }
				local Int is ai: 0;
				while { ai < args:length() } {
					if { paramEscapesInExpr(expr: args:get(index: ai)) } then { return true; }
					ai++;
				}
				return false;
			},
			Expression:FieldAccess: local Function of Boolean(Expression is t, String is _f){
				return paramEscapesInExpr(expr: t);
			},
			Expression:Index: local Function of Boolean(Expression is t, Expression is idx){
				return paramEscapesInExpr(expr: t) || paramEscapesInExpr(expr: idx);
			},
			Expression:ArrayLit: local Function of Boolean([Expression] is items){
				local Int is ii: 0;
				while { ii < items:length() } {
					if { paramEscapesInExpr(expr: items:get(index: ii)) } then { return true; }
					ii++;
				}
				return false;
			},
			Expression:MapLit: local Function of Boolean([Expression] is keys, [Expression] is vals){
				local Int is mi: 0;
				while { mi < keys:length() } {
					if { paramEscapesInExpr(expr: keys:get(index: mi)) } then { return true; }
					if { paramEscapesInExpr(expr: vals:get(index: mi)) } then { return true; }
					mi++;
				}
				return false;
			},
			Expression:AnonFn: local Function of Boolean(Type is _rt, [Parameter] is _sp, [Statement] is subBody){
				return exprOrStmtsMentionsIdent(stmts: subBody, targetName: escParamName);
			},
			Expression:AnonClass: local Function of Boolean(ClassInfo is _c, [NamedArg] is inputArgs){
				local Int is ai: 0;
				while { ai < inputArgs:length() } {
					if { paramEscapesInExpr(expr: inputArgs:get(index: ai):value) } then { return true; }
					ai++;
				}
				return false;
			},
			Expression:Call: local Function of Boolean(CallData is call){
				return paramEscapesInCall(call: call);
			},
			else: { return false; }
		]);
	}

	local Function of Boolean is paramEscapesInCall(CallData is call){
		local String is cnm: call:name;
		if { call:isBareCall && cnm == escParamName } then {
			local Int is ai: 0;
			while { ai < call:args:length() } {
				if { paramEscapesInExpr(expr: call:args:get(index: ai):value) } then { return true; }
				ai++;
			}
			return false;
		}
		if { paramEscapesInExpr(expr: call:target) } then { return true; }
		local Boolean is isInlineCf: isInlineControlFlow(call: call);
		local Int is ai: 0;
		while { ai < call:args:length() } {
			local NamedArg is na: call:args:get(index: ai);
			local Boolean is safeArg: false;
			if { isInlineCf } then {
				match na:value when [
					Expression:AnonFn: local Function(Type is _rt, [Parameter] is _sp, [Statement] is subBody){
						safeArg: true;
						if { paramEscapesInStmts(stmts: subBody) } then {
							safeArg: false;
						}
					}
				] default {}
			} else {
				if { cnm == escSelfMethod && (na:name == escSelfParamName || (na:name == '' && ai == escSelfParamIdx)) } then {
					match na:value when [
						Expression:Ident: local Function(String is nm){
							if { nm == escParamName } then { safeArg: true; }
						}
					] default {}
				}
			}
			if { !safeArg } then {
				if { paramEscapesInExpr(expr: na:value) } then { return true; }
			}
			ai++;
		}
		return false;
	}

	local Function of Boolean is exprOrStmtsMentionsIdent([Statement] is stmts, String is targetName){
		local Map of Boolean is outer: Map();
		outer:set(key: targetName, value: true);
		local Map of Boolean is seen: Map();
		local Array of String is out: Array();
		collectFreeInStmts(stmts: stmts, bound: Map(), outerSlots: outer, seen: seen, out: out);
		return out:length() > 0;
	}

	local Function of Boolean is assignTargetMatchesIdent(Expression is target, String is targetName){
		local Expression is cur: target;
		while { true } {
			local Boolean is done: false;
			local Boolean is hit: false;
			match cur when [
				Expression:Ident: local Function(String is nm){
					hit: nm == targetName;
					done: true;
				},
				Expression:FieldAccess: local Function(Expression is obj, String is _fn){
					cur: obj;
				},
				Expression:Index: local Function(Expression is obj, Expression is _idx){
					cur: obj;
				},
				else: { done: true; }
			]
			if { done } then { return hit; }
		}
		return false;
	}

	local Function of Boolean is varAssignedInStmts([Statement] is stmts, String is targetName){
		local Int is i: 0;
		while { i < stmts:length() } {
			local Boolean is hit: match(on: stmts:get(index: i), when: [
				Statement:Assign: local Function of Boolean(Expression is at, Expression is av){
					local Boolean is lhsHit: assignTargetMatchesIdent(target: at, targetName: targetName);
					return lhsHit || varAssignedInExpr(expr: at, targetName: targetName) || varAssignedInExpr(expr: av, targetName: targetName);
				},
				Statement:VarDecl: local Function of Boolean([String] is _m, Type is _t, String is vn, Expression is ie, Boolean is hi){
					if { hi && vn == targetName && exprRefsIdent(expr: ie, targetName: targetName) } then { return true; }
					return hi && varAssignedInExpr(expr: ie, targetName: targetName);
				},
				Statement:Return: local Function of Boolean(Expression is re, Boolean is hr){
					return hr && varAssignedInExpr(expr: re, targetName: targetName);
				},
				Statement:Forward: local Function of Boolean([NamedArg] is fargs){
					local Int is fi: 0;
					while { fi < fargs:length() } {
						if { varAssignedInExpr(expr: fargs:get(index: fi):value, targetName: targetName) } then { return true; }
						fi++;
					}
					return false;
				},
				Statement:Expr: local Function of Boolean(Expression is es){
					return varAssignedInExpr(expr: es, targetName: targetName);
				},
				else: { return false; }
			]);
			if { hit } then { return true; }
			i++;
		}
		return false;
	}

	local Function of Boolean is varAssignedInExpr(Expression is expr, String is targetName){
		return match(on: expr, when: [
			Expression:AnonFn: local Function of Boolean(Type is _rt, [Parameter] is _sp, [Statement] is subBody){
				return varAssignedInStmts(stmts: subBody, targetName: targetName);
			},
			Expression:Call: local Function of Boolean(CallData is call){
				if { varAssignedInExpr(expr: call:target, targetName: targetName) } then { return true; }
				local Int is ai: 0;
				while { ai < call:args:length() } {
					if { varAssignedInExpr(expr: call:args:get(index: ai):value, targetName: targetName) } then { return true; }
					ai++;
				}
				return false;
			},
			Expression:MapLit: local Function of Boolean([Expression] is keys, [Expression] is vals){
				local Int is mi: 0;
				while { mi < keys:length() } {
					if { varAssignedInExpr(expr: keys:get(index: mi), targetName: targetName) } then { return true; }
					if { varAssignedInExpr(expr: vals:get(index: mi), targetName: targetName) } then { return true; }
					mi++;
				}
				return false;
			},
			Expression:ArrayLit: local Function of Boolean([Expression] is items){
				local Int is ii: 0;
				while { ii < items:length() } {
					if { varAssignedInExpr(expr: items:get(index: ii), targetName: targetName) } then { return true; }
					ii++;
				}
				return false;
			},
			Expression:Cast: local Function of Boolean(Expression is inner, String is _t, [Expression] is args){
				if { varAssignedInExpr(expr: inner, targetName: targetName) } then { return true; }
				local Int is ai: 0;
				while { ai < args:length() } {
					if { varAssignedInExpr(expr: args:get(index: ai), targetName: targetName) } then { return true; }
					ai++;
				}
				return false;
			},
			Expression:FieldAccess: local Function of Boolean(Expression is t, String is _f){
				return varAssignedInExpr(expr: t, targetName: targetName);
			},
			Expression:Index: local Function of Boolean(Expression is t, Expression is idx){
				return varAssignedInExpr(expr: t, targetName: targetName) || varAssignedInExpr(expr: idx, targetName: targetName);
			},
			Expression:Binary: local Function of Boolean(String is _op, Expression is l, Expression is r){
				return varAssignedInExpr(expr: l, targetName: targetName) || varAssignedInExpr(expr: r, targetName: targetName);
			},
			Expression:Unary: local Function of Boolean(String is op, Expression is opnd){
				if { op == '++' || op == '--' || op == 'post++' || op == 'post--' } then {
					local Boolean is mutHit: match(on: opnd, when: [
						Expression:Ident: local Function of Boolean(String is nm){ return nm == targetName; },
						else: { return false; }
					]);
					if { mutHit } then { return true; }
				}
				return varAssignedInExpr(expr: opnd, targetName: targetName);
			},
			Expression:AnonClass: local Function of Boolean(ClassInfo is _cls, [NamedArg] is inputArgs){
				local Int is ai: 0;
				while { ai < inputArgs:length() } {
					if { varAssignedInExpr(expr: inputArgs:get(index: ai):value, targetName: targetName) } then { return true; }
					ai++;
				}
				return false;
			},
			Expression:UsingAs: local Function of Boolean(String is _cn, [NamedArg] is uargs){
				local Int is ai: 0;
				while { ai < uargs:length() } {
					if { varAssignedInExpr(expr: uargs:get(index: ai):value, targetName: targetName) } then { return true; }
					ai++;
				}
				return false;
			},
			else: { return false; }
		]);
	}

	## True when [stmts] references identifier [targetName] anywhere (including nested closures).
	local Function of Boolean is stmtsRefIdent([Statement] is stmts, String is targetName){
		local Int is i: 0;
		while { i < stmts:length() } {
			local Boolean is hit: match(on: stmts:get(index: i), when: [
				Statement:Assign: local Function of Boolean(Expression is at, Expression is av){
					return exprRefsIdent(expr: at, targetName: targetName) || exprRefsIdent(expr: av, targetName: targetName);
				},
				Statement:VarDecl: local Function of Boolean([String] is _m, Type is _t, String is _vn, Expression is ie, Boolean is hi){
					return hi && exprRefsIdent(expr: ie, targetName: targetName);
				},
				Statement:Return: local Function of Boolean(Expression is re, Boolean is hr){
					return hr && exprRefsIdent(expr: re, targetName: targetName);
				},
				Statement:Forward: local Function of Boolean([NamedArg] is fargs){
					local Int is fi: 0;
					while { fi < fargs:length() } {
						if { exprRefsIdent(expr: fargs:get(index: fi):value, targetName: targetName) } then { return true; }
						fi++;
					}
					return false;
				},
				Statement:Expr: local Function of Boolean(Expression is es){
					return exprRefsIdent(expr: es, targetName: targetName);
				},
				else: { return false; }
			]);
			if { hit } then { return true; }
			i++;
		}
		return false;
	}

	## True when [expr] references identifier [targetName] anywhere (including nested closures).
	local Function of Boolean is exprRefsIdent(Expression is expr, String is targetName){
		return match(on: expr, when: [
			Expression:Ident: local Function of Boolean(String is nm){ return nm == targetName; },
			Expression:Path: local Function of Boolean([String] is segs){
				return segs:length() > 0 && segs:get(index: 0, default: '') == targetName;
			},
			Expression:AnonFn: local Function of Boolean(Type is _rt, [Parameter] is _sp, [Statement] is subBody){
				return stmtsRefIdent(stmts: subBody, targetName: targetName);
			},
			Expression:Call: local Function of Boolean(CallData is call){
				if { call:isBareCall && call:name == targetName } then { return true; }
				if { exprRefsIdent(expr: call:target, targetName: targetName) } then { return true; }
				local Int is ai: 0;
				while { ai < call:args:length() } {
					if { exprRefsIdent(expr: call:args:get(index: ai):value, targetName: targetName) } then { return true; }
					ai++;
				}
				return false;
			},
			Expression:MapLit: local Function of Boolean([Expression] is keys, [Expression] is vals){
				local Int is mi: 0;
				while { mi < keys:length() } {
					if { exprRefsIdent(expr: keys:get(index: mi), targetName: targetName) } then { return true; }
					if { exprRefsIdent(expr: vals:get(index: mi), targetName: targetName) } then { return true; }
					mi++;
				}
				return false;
			},
			Expression:ArrayLit: local Function of Boolean([Expression] is items){
				local Int is ii: 0;
				while { ii < items:length() } {
					if { exprRefsIdent(expr: items:get(index: ii), targetName: targetName) } then { return true; }
					ii++;
				}
				return false;
			},
			Expression:Cast: local Function of Boolean(Expression is inner, String is _t, [Expression] is args){
				if { exprRefsIdent(expr: inner, targetName: targetName) } then { return true; }
				local Int is ai: 0;
				while { ai < args:length() } {
					if { exprRefsIdent(expr: args:get(index: ai), targetName: targetName) } then { return true; }
					ai++;
				}
				return false;
			},
			Expression:FieldAccess: local Function of Boolean(Expression is t, String is _f){
				return exprRefsIdent(expr: t, targetName: targetName);
			},
			Expression:Index: local Function of Boolean(Expression is t, Expression is idx){
				return exprRefsIdent(expr: t, targetName: targetName) || exprRefsIdent(expr: idx, targetName: targetName);
			},
			Expression:Binary: local Function of Boolean(String is _op, Expression is l, Expression is r){
				return exprRefsIdent(expr: l, targetName: targetName) || exprRefsIdent(expr: r, targetName: targetName);
			},
			Expression:Unary: local Function of Boolean(String is _op, Expression is opnd){
				return exprRefsIdent(expr: opnd, targetName: targetName);
			},
			Expression:AnonClass: local Function of Boolean(ClassInfo is _cls, [NamedArg] is inputArgs){
				local Int is ai: 0;
				while { ai < inputArgs:length() } {
					if { exprRefsIdent(expr: inputArgs:get(index: ai):value, targetName: targetName) } then { return true; }
					ai++;
				}
				return false;
			},
			Expression:UsingAs: local Function of Boolean(String is _cn, [NamedArg] is uargs){
				local Int is ai: 0;
				while { ai < uargs:length() } {
					if { exprRefsIdent(expr: uargs:get(index: ai):value, targetName: targetName) } then { return true; }
					ai++;
				}
				return false;
			},
			else: { return false; }
		]);
	}

	## Moves any captured local in [b:capturedNames] that is never reassigned in [stmts]
	## into [b:byValCapturedNames] so closures capture it directly by value without a SpecBox.
	Function is splitByValCaptures([Statement] is stmts){
		local Array of String is bvKeys: b:byValCapturedNames:keys();
		times bvKeys:length() { (Int is bi)
			local String is bname: bvKeys:get(index: bi, default: '');
			if { bname == '' || bname == ':' || b:nonEscapingMutatedNames:has(key: bname)
				|| varAssignedInStmts(stmts: stmts, targetName: bname) } then {
				b:byValCapturedNames:remove(key: bname);
			}
		}
		local Array of String is keys: b:capturedNames:keys();
		times keys:length() { (Int is ki)
			local String is cname: keys:get(index: ki, default: '');
			if { cname != '' && cname != ':' && !b:nonEscapingMutatedNames:has(key: cname) } then {
				if { !varAssignedInStmts(stmts: stmts, targetName: cname) } then {
					b:capturedNames:remove(key: cname);
					b:byValCapturedNames:set(key: cname, value: true);
				}
			}
		}
	}

	local Function of String is stripNumericOverloadSuffix(String is name){
		local Int is lastUs: -1;
		local Int is i: name:length() - 1;
		while { i > 0 && lastUs < 0 } {
			if { name:byteAt(index: i) == 95 } then { lastUs: i; }
			i--;
		}
		if { lastUs <= 0 || lastUs + 1 >= name:length() } then { return name; }
		local Boolean is allDigits: true;
		range lastUs + 1 name:length() { (Int is di)
			local Int is db: name:byteAt(index: di);
			if { db < 48 || db > 57 } then { allDigits: false; }
		}
		if { allDigits } then { return name:substring(start: 0, end: lastUs); }
		return name;
	}

	local Function of String is extractUnwindMethodName(String is uwSym, [String] is structPrefixes){
		local String is matched: '';
		local Int is bestLen: 0;
		each structPrefixes { (String is pfx)
			if { pfx:length() > bestLen && uwSym:startsWith(prefix: "{{pfx}}_") } then {
				bestLen: pfx:length();
				matched: uwSym:substring(start: bestLen + 1, end: uwSym:length());
			}
		}
		if { matched != '' } then {
			return stripNumericOverloadSuffix(name: matched);
		}
		local Int is us: uwSym:indexOf(search: '_', default: -1);
		if { us > 0 && us + 1 < uwSym:length() } then {
			return stripNumericOverloadSuffix(name: uwSym:substring(start: us + 1, end: uwSym:length()));
		}
		return '';
	}

	local Function is applySliceUnwindLists([String] is uwCallees, [String] is uwSummaries, [String] is structPrefixes){
		each uwCallees { (String is uwSym)
			b:canUnwindCallees:set(key: uwSym, value: true);
			local String is mname: extractUnwindMethodName(uwSym: uwSym, structPrefixes: structPrefixes);
			if { mname != '' } then {
				b:canUnwindMethodNames:set(key: mname, value: true);
			}
		}
		each uwSummaries { (String is entry)
			local Int is eq: entry:indexOf(search: '=', default: -1);
			if { eq > 0 && eq + 1 < entry:length() } then {
				local String is uwSym: entry:substring(start: 0, end: eq);
				local String is ks: entry:substring(start: eq + 1, end: entry:length());
				mergeUnwindKindList(m: b:unwindKindsByFn, key: uwSym, kindsCsv: ks);
				local String is mname: extractUnwindMethodName(uwSym: uwSym, structPrefixes: structPrefixes);
				if { mname != '' && mname != 'init' } then {
					mergeUnwindKindList(m: b:unwindKindsByMethod, key: mname, kindsCsv: ks);
				}
			}
		}
	}

	local Function is walkUnwindSpecDeps([String] is initialDeps, [String] is structPrefixes, Map of Boolean is visitedDeps){
		if { initialDeps:length() == 0 } then { return; }
		local [String] is work: [];
		each initialDeps { (String is sd0) work:push(item: sd0); }
		local String is irDir: PackageCacheKey():irCacheDir();
		local IrBinaryCodec is bc: ();
		local Int is wi: 0;
		while { wi < work:length() } {
			local SpecDepRecord is rec: SpecDepRecord:decode(raw: work:get(index: wi));
			wi++;
			local String is depId: rec:depId();
			if { rec:valid && !visitedDeps:has(key: depId) } then {
				visitedDeps:set(key: depId, value: true);
				local [String] is subDeps: [];
				local [String] is subUws: [];
				local [String] is subSums: [];
				local Int is nSh: 0;
				if { b:preloadedMetaBySlice:has(key: rec:depName) && b:precomputedLibKeys:get(key: rec:depName, default: '') == rec:depKey } then {
					local LibMetaSummary is psum: b:preloadedMetaBySlice:get(key: rec:depName, default: LibMetaSummary());
					nSh: psum:shardCount;
					subDeps: psum:specDeps;
					subUws: psum:unwindCallees;
					subSums: psum:unwindSummaries;
				} else {
					local String is mPath: LibCachePolicy:metaPath(irDir: irDir, sliceName: rec:depName, cacheKey: rec:depKey);
					local String is raw: File:fileRead(path: mPath, default: '');
					if { raw != '' } then {
						nSh: bc:peekStdlibMetaHeader(data: raw, specDepsOut: subDeps, unwindOut: subUws, unwindSummariesOut: subSums);
					}
				}
				if { nSh >= 1 } then {
					applySliceUnwindLists(uwCallees: subUws, uwSummaries: subSums, structPrefixes: structPrefixes);
					each subDeps { (String is nextSd)
						work:push(item: nextSd);
					}
				}
			}
		}
	}

	local Function is seedSliceUnwind(String is sName, [String] is structPrefixes, Map of Boolean is visitedDeps){
		if { !b:preloadedMetaBySlice:has(key: sName) } then { return; }
		local LibMetaSummary is sum: b:preloadedMetaBySlice:get(key: sName, default: LibMetaSummary());
		local String is sKey: b:precomputedLibKeys:get(key: sName, default: '');
		if { sKey != '' } then {
			visitedDeps:set(key: "{{sName}}_{{sKey}}", value: true);
		}
		applySliceUnwindLists(uwCallees: sum:unwindCallees, uwSummaries: sum:unwindSummaries, structPrefixes: structPrefixes);
		walkUnwindSpecDeps(initialDeps: sum:specDeps, structPrefixes: structPrefixes, visitedDeps: visitedDeps);
	}

	local Function is seedOmittedMetaUnwind([ClassInfo] is allClasses){
		if { !b:useLibCache } then { return; }
		local Map of Boolean is seenSlices: Map();
		local Map of Boolean is visitedDeps: Map();
		local [String] is structPrefixes: [];
		each allClasses { (ClassInfo is ac)
			local String is sn: b:irStructNameForClass(cls: ac);
			if { sn != '' } then { structPrefixes:push(item: sn); }
		}
		each allClasses { (ClassInfo is oc)
			if { oc:bodiesOmitted && !oc:isAnonymous && !LibCachePolicy:isNoEmitBuiltin(cls: oc) } then {
				local Boolean is isSpecSlice: oc:isSpecializedGeneric || (oc:outerName != '' && b:specBaseMap:has(key: oc:outerName));
				local String is sName: if({ isSpecSlice }, { LibCachePolicy:specSliceNameForClass(cls: oc) }, { LibCachePolicy:sliceNameForClass(cls: oc) });
				if { !seenSlices:has(key: sName) } then {
					seenSlices:set(key: sName, value: true);
					seedSliceUnwind(sName: sName, structPrefixes: structPrefixes, visitedDeps: visitedDeps);
				}
			}
		}
	}

	Function is computeCanUnwind([ClassInfo] is allClasses){
		b:canUnwindCallees: Map();
		b:canUnwindMethodNames: Map();
		b:canUnwindClosureSigs: Map();
		b:unwindKindsByFn: Map();
		b:unwindKindsByMethod: Map();
		b:unwindKindsByClosure: Map();
		b:maxClosureReqArity: Map();
		seedOmittedMetaUnwind(allClasses: allClasses);
		closureSigs: Array();
		closureCallStarts: [];
		closureCallEnds: [];
		closureFlatCalls: [];
		local Array of String is methodSyms: Array();
		local Array of String is methodBareNames: Array();
		local Array of String is methodSnames: Array();
		local [ClassInfo] is methodClasses: [];
		local [Int] is methodCallStarts: [];
		local [Int] is methodCallEnds: [];
		local [UnwindCallEdge] is flatCalls: [];

		times allClasses:length() { (Int is ci)
			scanClassUnwindCalls(
				cls: allClasses:get(index: ci),
				methodSyms: methodSyms,
				methodBareNames: methodBareNames,
				methodSnames: methodSnames,
				methodClasses: methodClasses,
				methodCallStarts: methodCallStarts,
				methodCallEnds: methodCallEnds,
				flatCalls: flatCalls
			);
		}

		local Boolean is changed: true;
		while { changed } {
			changed: false;
			times closureSigs:length() { (Int is cidx)
				local String is csig: closureSigs:get(index: cidx, default: '');
				local Int is csIdx: closureCallStarts:get(index: cidx);
				local Int is ceIdx: closureCallEnds:get(index: cidx);
				if { !b:canUnwindClosureSigs:has(key: csig) } then {
					if { rangeCallsUnwind(sIdx: csIdx, eIdx: ceIdx, flatCalls: closureFlatCalls) } then {
						b:canUnwindClosureSigs:set(key: csig, value: true);
						changed: true;
					}
				}
				local String is cks: collectRangeUnwindKinds(sIdx: csIdx, eIdx: ceIdx, flatCalls: closureFlatCalls);
				if { mergeUnwindKindList(m: b:unwindKindsByClosure, key: csig, kindsCsv: cks) } then {
					changed: true;
				}
			}
			times methodSyms:length() { (Int is idx)
				local String is sym: methodSyms:get(index: idx, default: '');
				local Int is sIdx: methodCallStarts:get(index: idx);
				local Int is eIdx: methodCallEnds:get(index: idx);
				local String is bname: methodBareNames:get(index: idx, default: '');
				local String is msname: methodSnames:get(index: idx, default: '');
				local ClassInfo is mcls: methodClasses:get(index: idx);
				if { !b:canUnwindCallees:has(key: sym) } then {
					if { rangeCallsUnwind(sIdx: sIdx, eIdx: eIdx, flatCalls: flatCalls) } then {
						markMethodCanUnwind(cls: mcls, sname: msname, bareName: bname, fnSym: sym);
						changed: true;
					}
				}
				local String is mks: collectRangeUnwindKinds(sIdx: sIdx, eIdx: eIdx, flatCalls: flatCalls);
				if { markMethodUnwindKinds(cls: mcls, sname: msname, bareName: bname, fnSym: sym, kindsCsv: mks) } then {
					changed: true;
				}
			}
		}
	}

	local Function of String is collectRangeUnwindKinds(Int is sIdx, Int is eIdx, [UnwindCallEdge] is flatCalls){
		local Map of String is acc: Map();
		range sIdx eIdx { (Int is ki)
			local String is edgeKinds: match(on: flatCalls:get(index: ki), when: [
				UnwindCallEdge:Direct: local Function of String(String is sym){
					return b:unwindKindsByFn:get(key: sym, default: '');
				},
				UnwindCallEdge:Dynamic: local Function of String(String is methodName){
					if { !b:canUnwindMethodNames:has(key: methodName) } then { return ''; }
					local String is mk: b:unwindKindsByMethod:get(key: methodName, default: '');
					return if({ mk != '' }, { "{{mk}},*" }, { '*' });
				},
				UnwindCallEdge:Closure: local Function of String(String is sigKey){
					if { !b:canUnwindClosureSigs:has(key: sigKey) } then { return ''; }
					local String is ck: b:unwindKindsByClosure:get(key: sigKey, default: '');
					return if({ ck != '' }, { "{{ck}},*" }, { '*' });
				},
				UnwindCallEdge:SeedKind: local Function of String(String is ek){ ek },
				UnwindCallEdge:Seed: { '*' }
			]);
			if { edgeKinds != '' } then {
				mergeUnwindKindList(m: acc, key: 'k', kindsCsv: edgeKinds);
			}
		}
		return acc:get(key: 'k', default: '');
	}

	local Function of Boolean is rangeCallsUnwind(Int is sIdx, Int is eIdx, [UnwindCallEdge] is flatCalls){
		local Int is ki: sIdx;
		while { ki < eIdx } {
			local Boolean is hit: match(on: flatCalls:get(index: ki), when: [
				UnwindCallEdge:Direct: local Function of Boolean(String is sym){
					return b:canUnwindCallees:has(key: sym);
				},
				UnwindCallEdge:Dynamic: local Function of Boolean(String is methodName){
					return b:canUnwindMethodNames:has(key: methodName);
				},
				UnwindCallEdge:Closure: local Function of Boolean(String is sigKey){
					return b:canUnwindClosureSigs:has(key: sigKey);
				},
				UnwindCallEdge:SeedKind: { true },
				UnwindCallEdge:Seed: { true }
			]);
			if { hit } then { return true; }
			ki++;
		}
		return false;
	}

	local Function of Boolean is shouldEmitUnwindCheck(String is callee, Boolean is isVirtual: false){
		if { b:isUnmanagedClass } then { return false; }
		if { !b:clsQNameMap:has(key: 'Pool') } then { return false; }
		local Boolean is isInternalMethod: b:currentMethod == 'destroy' || b:currentMethod == 'visitArc'
			|| b:currentMethod:endsWith(suffix: '__ensure') || b:currentMethod:endsWith(suffix: '__lazy_init');
		if { isInternalMethod } then {
			return false;
		}
		if { callee == '__indirect__' } then {
			return true;
		}
		if { isVirtual && b:useLibCache && b:libTierForClass(cls: b:currentClassInfo) >= 0 } then {
			return true;
		}
		if { callee:startsWith(prefix: '__closure__') } then {
			if { b:useLibCache && b:libTierForClass(cls: b:currentClassInfo) >= 0 } then {
				return true;
			}
			local String is sig: callee:substring(start: 11, end: callee:length());
			return b:canUnwindClosureSigs:has(key: sig);
		}
		if { b:canUnwindCallees:has(key: callee) } then {
			return true;
		}
		return false;
	}

	Function is emitUnwindCurrentFrame(Boolean is recordFrame, String is lineValOverride: ''){
		if { b:curLazyStateResetSlot != '' } then {
			local String is rsp: b:nextTmp();
			b:emit(inst: IrInst:Load(dst: rsp, slot: b:curLazyStateResetSlot, ty: IrType:I64));
			local String is rstate: b:nextTmp();
			b:emit(inst: IrInst:IrCall(dst: rstate, hasDst: true, retType: IrType:I64, callee: '__spec_mem_atomic_load_i64', argTypes: [IrType:I64], args: [rsp]));
			local String is rOne: b:nextTmp();
			b:emit(inst: IrInst:ConstInt(dst: rOne, value: 1));
			local String is rPending: b:nextTmp();
			b:emit(inst: IrInst:Cmp(dst: rPending, op: '==', lhs: rstate, rhs: rOne, ty: IrType:I64));
			local String is rDoLbl: b:nextLabel(prefix: 'lazy_reset');
			local String is rSkipLbl: b:nextLabel(prefix: 'lazy_keep');
			b:terminate(inst: IrInst:CondBr(cond: rPending, thenLabel: rDoLbl, elseLabel: rSkipLbl));
			local IrBlock is rDoBlk: b:curFn:addBlock(label: rDoLbl);
			b:switchBlock(blk: rDoBlk);
			local String is rZero: b:nextTmp();
			b:emit(inst: IrInst:ConstInt(dst: rZero, value: 0));
			b:emit(inst: IrInst:IrCall(
				dst: '', hasDst: false, retType: IrType:Void,
				callee: '__spec_mem_atomic_store_i64', argTypes: [IrType:I64, IrType:I64], args: [rsp, rZero]
			));
			b:terminate(inst: IrInst:Br(target: rSkipLbl));
			local IrBlock is rSkipBlk: b:curFn:addBlock(label: rSkipLbl);
			b:switchBlock(blk: rSkipBlk);
		}
		if { recordFrame && b:clsQNameMap:has(key: 'Pool') } then {
			local String is cStr: b:emitConstStrVal(value: b:currentClass);
			local String is mStr: b:emitConstStrVal(value: b:currentMethod);
			local String is fStr: b:emitConstStrVal(value: b:curFn:sourceFile);
			local String is lVal: lineValOverride;
			if { lVal == '' } then {
				lVal: b:nextTmp();
				b:emit(inst: IrInst:ConstInt(dst: lVal, value: b:currentLine));
			}
			b:emit(inst: IrInst:IrCall(
				dst: '', hasDst: false, retType: IrType:Void, callee: 'Pool_recordPendingFrame',
				argTypes: [IrType:Ptr, IrType:Ptr, IrType:Ptr, IrType:Ptr, IrType:I64],
				args: ['null', cStr, mStr, fStr, lVal]
			));
		}
		# Deferred cleanups run BEFORE the handler walk:
		# both unwind entries (raise sites and post-call pending checks)
		# funnel through here.
		if { b:curFnUsesDefer && !b:curFnDeferExitRan } then {
			b:emitDeferFrameExit();
			b:curFnDeferExitRan: true;
		}
		if { b:curFnErrHandlerCallee != '' && b:curFnErrPushedSlot != '' } then {
			local String is pushedVal: b:nextTmp();
			b:emit(inst: IrInst:Load(dst: pushedVal, slot: b:curFnErrPushedSlot, ty: IrType:I1));
			local String is handleLbl: b:nextLabel(prefix: 'err_handle');
			local String is exitLbl: b:nextLabel(prefix: 'err_exit');
			b:terminate(inst: IrInst:CondBr(cond: pushedVal, thenLabel: handleLbl, elseLabel: exitLbl));

			local IrBlock is handleBlk: b:curFn:addBlock(label: handleLbl);
			b:switchBlock(blk: handleBlk);
			local String is trueB: b:nextTmp();
			b:emit(inst: IrInst:ConstBool(dst: trueB, value: true));
			b:emit(inst: IrInst:IrCall(
				dst: '', hasDst: false, retType: IrType:Void,
				callee: 'Pool_popErrorHandler', argTypes: [IrType:Ptr, IrType:I1], args: ['null', trueB]
			));
			local String is falseB: b:nextTmp();
			b:emit(inst: IrInst:ConstBool(dst: falseB, value: false));
			b:emit(inst: IrInst:Store(slot: b:curFnErrPushedSlot, val: falseB, ty: IrType:I1));

			local String is errAddr: b:nextTmp();
			b:emit(inst: IrInst:IrCall(dst: errAddr, hasDst: true, retType: IrType:I64, callee: 'Pool_takePendingError', argTypes: [IrType:Ptr], args: ['null']));
			local String is errPtr: b:nextTmp();
			b:emit(inst: IrInst:IrCast(dst: errPtr, val: errAddr, fromType: IrType:I64, toType: IrType:Ptr));
			local String is selfVal: b:emitLoadSlot(slot: '%self_slot', ty: IrType:Ptr);
			local String is handledVal: b:nextTmp();
			local String is ehCls: if({ b:curFnErrHandlerClass != '' }, { b:curFnErrHandlerClass }, { b:currentClass });
			local IrStruct is curSt: b:mod:findStruct(name: ehCls);
			local Int is ehSlot: curSt:vtableSlot(mname: 'SpecErrorHandler');
			if { ehSlot >= 0 } then {
				local String is vtPtrAddr: b:nextTmp();
				b:emit(inst: IrInst:FieldPtr(dst: vtPtrAddr, objPtr: selfVal, structName: ehCls, fieldIndex: 1));
				local String is vtBase: b:nextTmp();
				b:emit(inst: IrInst:Load(dst: vtBase, slot: vtPtrAddr, ty: IrType:Ptr));
				local String is slotPtr: b:nextTmp();
				b:emit(inst: IrInst:PtrElem(dst: slotPtr, basePtr: vtBase, index: ehSlot));
				local String is fnPtr: b:nextTmp();
				b:emit(inst: IrInst:Load(dst: fnPtr, slot: slotPtr, ty: IrType:Ptr));
				b:emit(inst: IrInst:IndirectCall(
					dst: handledVal, hasDst: true, retType: IrType:I1,
					fnPtr: fnPtr, argTypes: [IrType:Ptr, IrType:Ptr], args: [selfVal, errPtr]
				));
			} else {
				b:emit(inst: IrInst:IrCall(
					dst: handledVal, hasDst: true, retType: IrType:I1,
					callee: b:curFnErrHandlerCallee, argTypes: [IrType:Ptr, IrType:Ptr], args: [selfVal, errPtr]
				));
			}
			b:emit(inst: IrInst:IrCall(
				dst: '', hasDst: false, retType: IrType:Void,
				callee: 'Pool_finishErrorHandler', argTypes: [IrType:Ptr, IrType:I64, IrType:I1], args: ['null', errAddr, handledVal]
			));
			b:terminate(inst: IrInst:Br(target: exitLbl));

			local IrBlock is exitBlk: b:curFn:addBlock(label: exitLbl);
			b:switchBlock(blk: exitBlk);
		}
		emitReleaseOwnedLocals();
		b:emitPoolExit();
		# The defer-exit dedup flag is scoped to THIS unwind block: every
		# unwind block and every normal return is an independent exit
		# path, and each must run this frame's cleanups.
		b:curFnDeferExitRan: false;
		if { b:curFn:retType == IrType:Void } then {
			b:terminate(inst: IrInst:Ret(hasVal: false, val: '', ty: IrType:Void));
		} else {
			local String is defVal: b:emitDefaultVal(ty: b:curFn:retType);
			b:terminate(inst: IrInst:Ret(hasVal: true, val: defVal, ty: b:curFn:retType));
		}
	}

	Function is emitCheckUnwindAfterCall(String is callee, Boolean is isVirtual: false){
		if { !shouldEmitUnwindCheck(callee: callee, isVirtual: isVirtual) } then { return; }
		local String is pendSlot: b:nextTmp();
		b:emit(inst: IrInst:ConstInt(dst: pendSlot, value: RuntimeSymbols:TLS_PENDING_ERROR));
		local String is pendAddr: b:nextTmp();
		b:emit(inst: IrInst:IrCall(
			dst: pendAddr, hasDst: true, retType: IrType:I64,
			callee: RuntimeSymbols:MEM_TLS_GET_I64, argTypes: [IrType:I64], args: [pendSlot]
		));
		local String is zeroAddr: b:nextTmp();
		b:emit(inst: IrInst:ConstInt(dst: zeroAddr, value: 0));
		local String is hasPend: b:nextTmp();
		b:emit(inst: IrInst:Cmp(dst: hasPend, op: '!=', lhs: pendAddr, rhs: zeroAddr, ty: IrType:I64));
		# Inside a try body region the local catch consumes the pending
		# error instead of the frame's unwind path.
		local String is unwindLbl: b:curInlineCatchLbl;
		if { unwindLbl == '' } then {
			unwindLbl: b:nextLabel(prefix: 'err_unwind');
		}
		local String is contLbl: b:nextLabel(prefix: 'err_cont');
		b:terminate(inst: IrInst:CondBr(cond: hasPend, thenLabel: unwindLbl, elseLabel: contLbl));

		if { b:curInlineCatchLbl == '' } then {
			local IrBlock is unwindBlk: b:curFn:addBlock(label: unwindLbl);
			b:switchBlock(blk: unwindBlk);
			if { b:curLazyStateResetSlot == '' } then {
				local Boolean is needShared: b:curFnSharedUnwindFn != b:curFn:name || b:curFnSharedUnwindLbl == '';
				if { needShared } then {
					b:curFnSharedUnwindFn: b:curFn:name;
					b:curFnSharedUnwindLbl: b:nextLabel(prefix: 'err_unwind_epilogue');
					b:curFnUnwindLineSlot: b:nextTmp();
					b:emit(inst: IrInst:Alloca(slot: b:curFnUnwindLineSlot, ty: IrType:I64));
				}
				local String is siteLine: b:nextTmp();
				b:emit(inst: IrInst:ConstInt(dst: siteLine, value: b:currentLine));
				b:emit(inst: IrInst:Store(slot: b:curFnUnwindLineSlot, val: siteLine, ty: IrType:I64));
				b:terminate(inst: IrInst:Br(target: b:curFnSharedUnwindLbl));
				if { needShared } then {
					local IrBlock is sharedBlk: b:curFn:addBlock(label: b:curFnSharedUnwindLbl);
					b:switchBlock(blk: sharedBlk);
					local String is loadedLine: b:nextTmp();
					b:emit(inst: IrInst:Load(dst: loadedLine, slot: b:curFnUnwindLineSlot, ty: IrType:I64));
					emitUnwindCurrentFrame(recordFrame: true, lineValOverride: loadedLine);
				}
			} else {
				emitUnwindCurrentFrame(recordFrame: true);
			}
		}

		local IrBlock is contBlk: b:curFn:addBlock(label: contLbl);
		b:switchBlock(blk: contBlk);
	}

	Function is emitReleaseOwnedLocals(){
		# Deferred cleanups of this frame run before any teardown on normal
		# exits. On the unwind path the frame-exit emission has already run
		# them (before the handler walk) and set curFnDeferExitRan, so this
		# is a no-op there.
		if { b:curFnUsesDefer && !b:curFnDeferExitRan } then {
			b:emitDeferFrameExit();
		}
		if { b:curFnErrPushedSlot != '' } then {
			local String is pushedNow: b:nextTmp();
			b:emit(inst: IrInst:Load(dst: pushedNow, slot: b:curFnErrPushedSlot, ty: IrType:I1));
			b:emit(inst: IrInst:IrCall(
				dst: '', hasDst: false, retType: IrType:Void,
				callee: 'Pool_popErrorHandler', argTypes: [IrType:Ptr, IrType:I1], args: ['null', pushedNow]
			));
			local String is falseVal: b:nextTmp();
			b:emit(inst: IrInst:ConstBool(dst: falseVal, value: false));
			b:emit(inst: IrInst:Store(slot: b:curFnErrPushedSlot, val: falseVal, ty: IrType:I1));
		}
		# Autorelease ownership: locals own NOTHING; every fresh allocation is
		# claimed once to the frame pool and released by emitPoolExit().
	}

	Function is collectFreeInStmts(
		[Statement] is stmts,
		Map of Boolean is bound,
		Map of Boolean is outerSlots,
		Map of Boolean is seen,
		Array of String is out
	){
		times stmts:length() { (Int is i)
			local Statement is st: stmts:get(index: i);
			match st when [
				Statement:VarDecl: local Function([String] is _m, Type is _t, String is varName, Expression is initExpr, Boolean is hasInit){
					if { hasInit } then {
						collectFreeInExpr(expr: initExpr, bound: bound, outerSlots: outerSlots, seen: seen, out: out);
					}
					bound:set(key: varName, value: true);
				},
				Statement:Assign: local Function(Expression is assignTarget, Expression is assignValue){
					collectFreeInExpr(expr: assignTarget, bound: bound, outerSlots: outerSlots, seen: seen, out: out);
					collectFreeInExpr(expr: assignValue, bound: bound, outerSlots: outerSlots, seen: seen, out: out);
				},
				Statement:Return: local Function(Expression is returnExpr, Boolean is hasReturnExpr){
					if { hasReturnExpr } then {
						collectFreeInExpr(expr: returnExpr, bound: bound, outerSlots: outerSlots, seen: seen, out: out);
					}
				},
				Statement:Forward: local Function([NamedArg] is fargs){
					times fargs:length() { (Int is fi)
						collectFreeInExpr(expr: fargs:get(index: fi):value, bound: bound, outerSlots: outerSlots, seen: seen, out: out);
					}
				},
				Statement:Expr: local Function(Expression is exprStmt){
					collectFreeInExpr(expr: exprStmt, bound: bound, outerSlots: outerSlots, seen: seen, out: out);
				}
			] default {}
		}
	}

	local Function is collectFreeInExpr(
		Expression is expr,
		Map of Boolean is bound,
		Map of Boolean is outerSlots,
		Map of Boolean is seen,
		Array of String is out
	){
		match expr when [
			Expression:Ident: local Function(String is name){
				if { !bound:has(key: name) } then {
					if { outerSlots:has(key: name) } then {
						if { !seen:has(key: name) } then {
							seen:set(key: name, value: true);
							out:add(item: name);
						}
					} else {
						if { outerSlots:has(key: ':') && !seen:has(key: ':') && b:mod:findStruct(name: b:currentClass):fieldIndex(name: name) >= 0 } then {
							seen:set(key: ':', value: true);
							out:add(item: ':');
						}
					}
				}
			},
			Expression:Unary: local Function(String is _op, Expression is operand){
				collectFreeInExpr(expr: operand, bound: bound, outerSlots: outerSlots, seen: seen, out: out);
			},
			Expression:Binary: local Function(String is _op, Expression is left, Expression is right){
				collectFreeInExpr(expr: left, bound: bound, outerSlots: outerSlots, seen: seen, out: out);
				collectFreeInExpr(expr: right, bound: bound, outerSlots: outerSlots, seen: seen, out: out);
			},
			Expression:Cast: local Function(Expression is inner, String is _t, [Expression] is args){
				collectFreeInExpr(expr: inner, bound: bound, outerSlots: outerSlots, seen: seen, out: out);
				times args:length() { (Int is ai)
					collectFreeInExpr(expr: args:get(index: ai), bound: bound, outerSlots: outerSlots, seen: seen, out: out);
				}
			},
			Expression:FieldAccess: local Function(Expression is target, String is _f){
				collectFreeInExpr(expr: target, bound: bound, outerSlots: outerSlots, seen: seen, out: out);
			},
			Expression:Path: local Function([String] is segments){
				if { segments:length() > 0 } then {
					local String is seg0: segments:get(index: 0);
					if { !bound:has(key: seg0) } then {
						if { outerSlots:has(key: seg0) } then {
							if { !seen:has(key: seg0) } then {
								seen:set(key: seg0, value: true);
								out:add(item: seg0);
							}
						} else {
							if { outerSlots:has(key: ':') && !seen:has(key: ':') && b:mod:findStruct(name: b:currentClass):fieldIndex(name: seg0) >= 0 } then {
								seen:set(key: ':', value: true);
								out:add(item: ':');
							}
						}
					}
				}
			},
			Expression:Index: local Function(Expression is target, Expression is index){
				collectFreeInExpr(expr: target, bound: bound, outerSlots: outerSlots, seen: seen, out: out);
				collectFreeInExpr(expr: index, bound: bound, outerSlots: outerSlots, seen: seen, out: out);
			},
			Expression:ArrayLit: local Function([Expression] is items){
				times items:length() { (Int is ii)
					collectFreeInExpr(expr: items:get(index: ii), bound: bound, outerSlots: outerSlots, seen: seen, out: out);
				}
			},
			Expression:MapLit: local Function([Expression] is keys, [Expression] is values){
				times keys:length() { (Int is mi)
					collectFreeInExpr(expr: keys:get(index: mi), bound: bound, outerSlots: outerSlots, seen: seen, out: out);
					collectFreeInExpr(expr: values:get(index: mi), bound: bound, outerSlots: outerSlots, seen: seen, out: out);
				}
			},
			Expression:Call: local Function(CallData is call){
				if { call:isBareCall && !bound:has(key: call:name) && outerSlots:has(key: call:name) && !seen:has(key: call:name) } then {
					seen:set(key: call:name, value: true);
					out:add(item: call:name);
				}
				collectFreeInExpr(expr: call:target, bound: bound, outerSlots: outerSlots, seen: seen, out: out);
				times call:args:length() { (Int is ci)
					local NamedArg is na: call:args:get(index: ci);
					collectFreeInExpr(expr: na:value, bound: bound, outerSlots: outerSlots, seen: seen, out: out);
				}
			},
			Expression:AnonFn: local Function(Type is _rt, [Parameter] is subParams, [Statement] is subBody){
				local Map of Boolean is subBound: Map();
				local Array of String is bKeys: bound:keys();
				times bKeys:length() { (Int is bi)
					subBound:set(key: bKeys:get(index: bi, default: ''), value: true);
				}
				times subParams:length() { (Int is pi)
					local Parameter is sp: subParams:get(index: pi);
					subBound:set(key: sp:name, value: true);
				}
				collectFreeInStmts(stmts: subBody, bound: subBound, outerSlots: outerSlots, seen: seen, out: out);
			},
			Expression:AnonClass: local Function(ClassInfo is _cls, [NamedArg] is inputArgs){
				times inputArgs:length() { (Int is ai)
					collectFreeInExpr(expr: inputArgs:get(index: ai):value, bound: bound, outerSlots: outerSlots, seen: seen, out: out);
				}
			}
		] default {}
	}

}
