#! Package base:compiler:llvm
#! Extracted helper class for IrBuilder (IrStaticAnalysis).

Class is IrStaticAnalysis{
	replace [String] is namespace: ['base', 'compiler', 'llvm'];

	merge [[String]] is using: [
		['base', 'compiler', 'llvm', IrBuilder],
		['base', 'compiler', 'ast', [ClassInfo, Member, MemberKind, Parameter, Type, SemType, Statement, Expression, CallData, NamedArg]],
		['base', 'compiler', 'lexer', Keyword],
		['base', 'compiler', 'ir', [IrType, IrInst, IrBlock, IrStruct]],
		['base', 'struct', [Array, Map]]
	];

	IrBuilder is b;

	replace Function is init(IrBuilder is b){
		:b: b;
	}

	## True when [call] resolves to a Defer facility call (the base:sys
	## wrapper or the sysinternal floor — both bare-named Defer).
	local Function of Boolean is callTargetsDefer(CallData is call){
		if({ call:bareProvider == 'Defer' }, { return true; });
		if({ call:bareProvider:endsWith(suffix: ':Defer') }, { return true; });
		if({ call:target:getSemType():baseName() == 'Defer' }, { return true; });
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
		match(on: expr, when: [
			Expression:Unary: local Function(String is _op, Expression is operand){
				if({ bodyUsesDeferInExpr(expr: operand) }, { found: true; });
			},
			Expression:Binary: local Function(String is _op, Expression is left, Expression is right){
				if({ bodyUsesDeferInExpr(expr: left) }, { found: true; });
				if({ !found && bodyUsesDeferInExpr(expr: right) }, { found: true; });
			},
			Expression:Cast: local Function(Expression is inner, String is _t, [Expression] is args){
				if({ bodyUsesDeferInExpr(expr: inner) }, { found: true; });
				local Int is ai: 0;
				while({ ai < args:length() && !found }, {
					if({ bodyUsesDeferInExpr(expr: args:get(index: ai)) }, { found: true; });
					ai++;
				});
			},
			Expression:FieldAccess: local Function(Expression is target, String is _f){
				if({ bodyUsesDeferInExpr(expr: target) }, { found: true; });
			},
			Expression:Index: local Function(Expression is target, Expression is index){
				if({ bodyUsesDeferInExpr(expr: target) }, { found: true; });
				if({ !found && bodyUsesDeferInExpr(expr: index) }, { found: true; });
			},
			Expression:ArrayLit: local Function([Expression] is items){
				local Int is ii: 0;
				while({ ii < items:length() && !found }, {
					if({ bodyUsesDeferInExpr(expr: items:get(index: ii)) }, { found: true; });
					ii++;
				});
			},
			Expression:MapLit: local Function([Expression] is keys, [Expression] is values){
				local Int is mi: 0;
				while({ mi < keys:length() && !found }, {
					if({ bodyUsesDeferInExpr(expr: keys:get(index: mi)) }, { found: true; });
					if({ !found && bodyUsesDeferInExpr(expr: values:get(index: mi)) }, { found: true; });
					mi++;
				});
			},
			Expression:Call: local Function(CallData is call){
				if({ callTargetsDefer(call: call) }, { found: true; });
				local String is cnm: call:name;
				local Boolean is isInlineCf: cnm == 'if' || cnm == 'branch' || cnm == 'while' || cnm == 'repeat' || cnm == 'until' || cnm == 'loop' || cnm == 'match' || cnm == 'lazy' || cnm == 'eval' || cnm == 'try';
				local Int is ci: 0;
				while({ ci < call:args:length() && !found }, {
					local NamedArg is na: call:args:get(index: ci);
					if({ isInlineCf }, {
						match(on: na:value, when: [
							Expression:AnonFn: local Function(Type is _rt, [Parameter] is _sp, [Statement] is subBody){
								if({ bodyUsesDeferInStmts(stmts: subBody) }, { found: true; });
							},
							Expression:MapLit: local Function([Expression] is keys, [Expression] is values){
								local Int is mi: 0;
								while({ mi < keys:length() && !found }, {
									match(on: keys:get(index: mi), when: [
										Expression:AnonFn: local Function(Type is _krt, [Parameter] is _kp, [Statement] is kBody){
											if({ bodyUsesDeferInStmts(stmts: kBody) }, { found: true; });
										}
									], default: {
										if({ bodyUsesDeferInExpr(expr: keys:get(index: mi)) }, { found: true; });
									});
									match(on: values:get(index: mi), when: [
										Expression:AnonFn: local Function(Type is _vrt, [Parameter] is _vp, [Statement] is vBody){
											if({ bodyUsesDeferInStmts(stmts: vBody) }, { found: true; });
										}
									], default: {
										if({ !found && bodyUsesDeferInExpr(expr: values:get(index: mi)) }, { found: true; });
									});
									mi++;
								});
							},
							Expression:ArrayLit: local Function([Expression] is items){
								local Int is bi: 0;
								while({ bi < items:length() && !found }, {
									match(on: items:get(index: bi), when: [
										Expression:AnonFn: local Function(Type is _prt, [Parameter] is _pp, [Statement] is pBody){
											if({ bodyUsesDeferInStmts(stmts: pBody) }, { found: true; });
										}
									], default: {
										if({ bodyUsesDeferInExpr(expr: items:get(index: bi)) }, { found: true; });
									});
									bi++;
								});
							}
						], default: {
							if({ bodyUsesDeferInExpr(expr: na:value) }, { found: true; });
						});
					}, {
						if({ bodyUsesDeferInExpr(expr: na:value) }, { found: true; });
					});
					ci++;
				});
			}
		], default: {});
		return found;
	}

	Function of Boolean is bodyUsesDeferInStmts([Statement] is stmts){
		local Int is i: 0;
		while({ i < stmts:length() }, {
			local Statement is st: stmts:get(index: i);
			local Boolean is hit: false;
			match(on: st, when: [
				Statement:VarDecl: local Function([String] is _m, Type is _t, String is _n, Expression is initExpr, Boolean is hasInit){
					if({ hasInit && bodyUsesDeferInExpr(expr: initExpr) }, { hit: true; });
				},
				Statement:Assign: local Function(Expression is t, Expression is v){
					if({ bodyUsesDeferInExpr(expr: t) || bodyUsesDeferInExpr(expr: v) }, { hit: true; });
				},
				Statement:Return: local Function(Expression is e, Boolean is hr){
					if({ hr && bodyUsesDeferInExpr(expr: e) }, { hit: true; });
				},
				Statement:Expr: local Function(Expression is e){
					if({ bodyUsesDeferInExpr(expr: e) }, { hit: true; });
				}
			], default: {});
			if({ hit }, { return true; });
			i++;
		});
		return false;
	}

	Function is collectDeclNamesInStmts([Statement] is stmts, Map of String to Boolean is decls){
		times(count: stmts:length(), worker: local Function(Int is i){
			local Statement is st: stmts:get(index: i);
			match(on: st, when: [
				Statement:VarDecl: local Function([String] is _m, Type is _t, String is varName, Expression is initExpr, Boolean is hasInit){
					decls:set(key: varName, value: true);
					if({ hasInit }, { collectDeclNamesInExpr(expr: initExpr, decls: decls); });
				},
				Statement:Assign: local Function(Expression is t, Expression is v){
					collectDeclNamesInExpr(expr: t, decls: decls);
					collectDeclNamesInExpr(expr: v, decls: decls);
				},
				Statement:Expr: local Function(Expression is e){
					collectDeclNamesInExpr(expr: e, decls: decls);
				},
				Statement:Return: local Function(Expression is e, Boolean is hr){
					if({ hr }, { collectDeclNamesInExpr(expr: e, decls: decls); });
				}
			], default: {});
		});
	}

	## Resolves the target class key in [clsMap] for a call eligible for
	## structural control-flow / container-iteration inlining (`Loops`,
	## `Conditional`, or a leaf `Array` / `Array__*` specialization).
	Function of String is resolveInlineTargetClass(CallData is call){
		local String is nm: call:name;
		if({ nm == '' || nm == 'init' }, { return ''; });
		if({ call:bareProvider:endsWith(suffix: ':sysinternal:Loops') || call:bareProvider:endsWith(suffix: ':sysinternal:Conditional') }, { return ''; });
		local String is clsName: '';
		if({ call:bareProvider == 'Loops' || call:bareProvider:endsWith(suffix: ':Loops') || call:target:getSemType():baseName() == 'Loops' }, {
			clsName: 'Loops';
		});
		local Boolean is isCondProv: call:bareProvider == 'Conditional' || call:bareProvider:endsWith(suffix: ':Conditional');
		if({ clsName == '' && (isCondProv || call:target:getSemType():baseName() == 'Conditional') }, {
			clsName: 'Conditional';
		});
		if({ clsName == '' }, {
			match(on: call:target, when: [
				Expression:Ident: local Function(String is tn){
					if({ tn == 'Loops' || tn == 'Conditional' }, { clsName: tn; });
				},
				Expression:Path: local Function([String] is segs){
					local Int is n: segs:length();
					if({ n >= 1 && !(n >= 2 && segs:get(index: n - 2) == 'sysinternal') }, {
						local String is last: segs:get(index: n - 1);
						if({ last == 'Loops' || last == 'Conditional' }, { clsName: last; });
					});
				},
				Expression:FieldAccess: local Function(Expression is _obj, String is mem){
					if({ mem == 'Loops' || mem == '_import_Loops' }, { clsName: 'Loops'; });
					if({ mem == 'Conditional' || mem == '_import_Conditional' }, { clsName: 'Conditional'; });
				}
			], default: {});
		});
		if({ clsName == '' && !call:isBareCall }, {
			local SemType is recvSem: call:target:getSemType();
			local String is recvKey: recvSem:toKey();
			local Boolean is isArrRecv: recvKey == 'Array' || b:specBaseMap:get(key: recvKey, default: '') == 'Array';
			if({ isArrRecv && b:clsMap:has(key: recvKey) }, {
				clsName: recvKey;
			});
		});
		# Generalized `as Function` infix/block-inlining: any concrete `as Provider()`
		# class in `clsMap` (bare provider or explicit receiver) is eligible if the
		# resolved method carries the `as` modifier (checked in resolveInlineLoopMember).
		if({ clsName == '' && call:bareProvider != '' }, {
			if({ b:clsMap:has(key: call:bareProvider) }, {
				clsName: call:bareProvider;
			}, {
				local Array of String is pParts: call:bareProvider:split(delimiter: ':');
				if({ pParts:length() > 1 }, {
					local String is bareName: pParts:get(index: pParts:length() - 1, default: '');
					if({ bareName != '' && b:clsMap:has(key: bareName) }, {
						clsName: bareName;
					});
				});
			});
		});
		return clsName;
	}

	## True when [cls] declares no instance fields (so `as Provider()` bare calls
	## have no receiver object, identical to `Conditional` and `Loops`).
	Function of Boolean is isFieldlessInlineProvider(ClassInfo is cls){
		local Boolean is hasField: false;
		local Int is mi: 0;
		while({ !hasField && mi < cls:members:length() }, {
			local Member is m: cls:members:get(index: mi);
			if({ m:kind == MemberKind:FIELD && !m:hasModifier(kw: Keyword:HELD)
				&& m:name != 'namespace' && m:name != 'using' }, {
				hasField: true;
			});
			mi++;
		});
		return !hasField;
	}

	## Structural safety check for receiver-bearing inlined methods (e.g. Array):
	## ensures Function parameters are only invoked directly (never forwarded as
	## closure values to other calls), untyped Function parameters are never
	## consumed as values, and the body does not declare `local Any` temporaries.
	local Function of Boolean is inlineReceiverBodySafe([Statement] is stmts, Map of String to Boolean is fnParams, Map of String to Boolean is untypedFnParams){
		local Boolean is safe: true;
		while([Int is si: 0], { safe && si < stmts:length() }, {
			local Statement is st: stmts:get(index: si);
			match(on: st, when: [
				Statement:VarDecl: local Function([String] is _m, Type is vt, String is _vn, Expression is initExpr, Boolean is hasInit){
					if({ vt:name == 'Any' }, { safe: false; });
					if({ safe && hasInit }, {
						safe: inlineReceiverExprSafe(expr: initExpr, fnParams: fnParams, untypedFnParams: untypedFnParams, asStmt: false);
					});
				},
				Statement:Assign: local Function(Expression is t, Expression is v){
					safe: inlineReceiverExprSafe(expr: t, fnParams: fnParams, untypedFnParams: untypedFnParams, asStmt: false) &&
						inlineReceiverExprSafe(expr: v, fnParams: fnParams, untypedFnParams: untypedFnParams, asStmt: false);
				},
				Statement:Expr: local Function(Expression is e){
					safe: inlineReceiverExprSafe(expr: e, fnParams: fnParams, untypedFnParams: untypedFnParams, asStmt: true);
				},
				Statement:Return: local Function(Expression is e, Boolean is hr){
					if({ hr }, {
						safe: inlineReceiverExprSafe(expr: e, fnParams: fnParams, untypedFnParams: untypedFnParams, asStmt: false);
					});
				}
			], default: {});
			si++;
		});
		return safe;
	}

	local Function of Boolean is inlineReceiverExprSafe(
		Expression is expr,
		Map of String to Boolean is fnParams,
		Map of String to Boolean is untypedFnParams,
		Boolean is asStmt
	){
		local Boolean is safe: true;
		match(on: expr, when: [
			Expression:Ident: local Function(String is id){
				if({ fnParams:has(key: id) }, { safe: false; });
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
				while([Int is ai: 0], { safe && ai < args:length() }, {
					safe: inlineReceiverExprSafe(expr: args:get(index: ai), fnParams: fnParams, untypedFnParams: untypedFnParams, asStmt: false);
					ai++;
				});
			},
			Expression:FieldAccess: local Function(Expression is target, String is _f){
				safe: inlineReceiverExprSafe(expr: target, fnParams: fnParams, untypedFnParams: untypedFnParams, asStmt: false);
			},
			Expression:Index: local Function(Expression is target, Expression is index){
				safe: inlineReceiverExprSafe(expr: target, fnParams: fnParams, untypedFnParams: untypedFnParams, asStmt: false) &&
					inlineReceiverExprSafe(expr: index, fnParams: fnParams, untypedFnParams: untypedFnParams, asStmt: false);
			},
			Expression:Call: local Function(CallData is c){
				if({ c:isBareCall && fnParams:has(key: c:name) }, {
					if({ !asStmt && untypedFnParams:has(key: c:name) }, { safe: false; });
				}, {
					safe: inlineReceiverExprSafe(expr: c:target, fnParams: fnParams, untypedFnParams: untypedFnParams, asStmt: false);
				});
				while([Int is ai: 0], { safe && ai < c:args:length() }, {
					safe: inlineReceiverExprSafe(expr: c:args:get(index: ai):value, fnParams: fnParams, untypedFnParams: untypedFnParams, asStmt: false);
					ai++;
				});
			},
			Expression:AnonFn: local Function(Type is _rt, [Parameter] is _ps, [Statement] is bd){
				safe: inlineReceiverBodySafe(stmts: bd, fnParams: fnParams, untypedFnParams: untypedFnParams);
			}
		], default: {});
		return safe;
	}

	## Resolves a call targeting [Loops], [Conditional], or a leaf [Array]
	## specialization to its concrete [Member] when it can be structurally
	## inlined at the call site: every `Function`-typed parameter receives an
	## inline closure literal, at least one such parameter exists, and the
	## method is not already being inlined (cycle guard).
	Function of Member is resolveInlineLoopMember(CallData is call){
		local Member is empty: Member(kind: MemberKind:METHOD);
		local String is nm: call:name;
		local String is clsName: resolveInlineTargetClass(call: call);
		if({ clsName == '' }, { return empty; });
		if({ clsName == 'Loops' && (nm == 'while' || nm == 'loop' || nm == 'repeat' || nm == 'until') }, {
			return empty;
		});
		if({ clsName == 'Conditional' && (nm == 'if' || nm == 'branch' || nm == 'try' || nm == 'match' || nm == 'noneOf' || nm == 'noneOfScan' || nm == 'dispatchScan') }, {
			return empty;
		});
		local ClassInfo is targetCls: b:clsMap:get(key: clsName, default: ClassInfo:EMPTY);
		if({ targetCls:name == '' }, { return empty; });
		local Int is wantIdx: if({ call:overloadIndex >= 0 }, { call:overloadIndex }, { 0 });
		local Int is seenIdx: 0;
		local Member is found: empty;
		while([Int is mi: 0], { found:name == '' && mi < targetCls:members:length() }, {
			local Member is cand: targetCls:members:get(index: mi);
			if({ cand:kind == MemberKind:METHOD && cand:name == nm && !cand:hasModifier(kw: Keyword:HELD) }, {
				if({ seenIdx == wantIdx }, {
					found: cand;
				});
				seenIdx++;
			});
			mi++;
		});
		if({ found:name == '' || found:body:length() == 0 || found:params:length() == 0 }, {
			return empty;
		});
		local Boolean is isArrCls: clsName == 'Array' || b:specBaseMap:get(key: clsName, default: '') == 'Array';
		if({ clsName != 'Loops' && clsName != 'Conditional' && !isArrCls }, {
			# Generalized non-builtin structural inlining applies only to `as Function`
			# methods on field-less `as Provider()` classes (or explicit-receiver calls).
			if({ !found:hasModifier(kw: Keyword:AS) }, { return empty; });
			if({ call:isBareCall && !isFieldlessInlineProvider(cls: targetCls) }, { return empty; });
		});
		local String is mKey: "{{clsName}}:{{found:name}}#{{wantIdx}}";
		if({ b:inlineActiveMethods:has(key: mKey) }, { return empty; });
		local Boolean is allPos: true;
		while([Int is ai: 0], { allPos && ai < call:args:length() }, {
			if({ call:args:get(index: ai):name != '' }, { allPos: false; });
			ai++;
		});
		local Int is fnCount: 0;
		local Boolean is ok: true;
		local Map of String to Boolean is fnParamSet: Map();
		local Map of String to Boolean is untypedFnParamSet: Map();
		while([Int is pi: 0], { ok && pi < found:params:length() }, {
			local Parameter is p: found:params:get(index: pi);
			local Boolean is hasArg: false;
			local Expression is argVal: Expression:Unknown;
			if({ allPos }, {
				if({ pi < call:args:length() }, {
					hasArg: true;
					argVal: call:args:get(index: pi):value;
				});
			}, {
				while([Int is ai: 0], { !hasArg && ai < call:args:length() }, {
					local NamedArg is na: call:args:get(index: ai);
					if({ na:name == p:name }, {
						hasArg: true;
						argVal: na:value;
					});
					ai++;
				});
			});
			if({ p:paramType:name == 'Function' }, {
				local Boolean is isAnon: hasArg && match(on: argVal, when: [
					Expression:AnonFn: local Function of Boolean(Type is _rt, [Parameter] is _ps, [Statement] is _bd){ return true; },
					else: { false }
				]);
				if({ isAnon }, {
					fnCount++;
					fnParamSet:set(key: p:name, value: true);
					if({ p:paramType:params:length() == 0 }, {
						untypedFnParamSet:set(key: p:name, value: true);
					});
				}, {
					ok: false;
				});
			}, {
				if({ !hasArg && !p:hasDefault }, {
					ok: false;
				});
			});
			pi++;
		});
		if({ ok && fnCount > 0 }, {
			if({ clsName != 'Loops' && clsName != 'Conditional' }, {
				if({ found:memberType:name == 'Any' }, { return empty; });
				if({ !inlineReceiverBodySafe(stmts: found:body, fnParams: fnParamSet, untypedFnParams: untypedFnParamSet) }, {
					return empty;
				});
			});
			return found;
		});
		return empty;
	}

	Function is collectDeclNamesInExpr(Expression is expr, Map of String to Boolean is decls){
		match(on: expr, when: [
			Expression:Unary: local Function(String is _op, Expression is operand){
				collectDeclNamesInExpr(expr: operand, decls: decls);
			},
			Expression:Binary: local Function(String is _op, Expression is left, Expression is right){
				collectDeclNamesInExpr(expr: left, decls: decls);
				collectDeclNamesInExpr(expr: right, decls: decls);
			},
			Expression:Cast: local Function(Expression is inner, String is _t, [Expression] is args){
				collectDeclNamesInExpr(expr: inner, decls: decls);
				times(count: args:length(), worker: local Function(Int is ai){
					collectDeclNamesInExpr(expr: args:get(index: ai), decls: decls);
				});
			},
			Expression:FieldAccess: local Function(Expression is target, String is _f){
				collectDeclNamesInExpr(expr: target, decls: decls);
			},
			Expression:Index: local Function(Expression is target, Expression is index){
				collectDeclNamesInExpr(expr: target, decls: decls);
				collectDeclNamesInExpr(expr: index, decls: decls);
			},
			Expression:ArrayLit: local Function([Expression] is items){
				times(count: items:length(), worker: local Function(Int is ii){
					collectDeclNamesInExpr(expr: items:get(index: ii), decls: decls);
				});
			},
			Expression:MapLit: local Function([Expression] is keys, [Expression] is values){
				times(count: keys:length(), worker: local Function(Int is mi){
					collectDeclNamesInExpr(expr: keys:get(index: mi), decls: decls);
					collectDeclNamesInExpr(expr: values:get(index: mi), decls: decls);
				});
			},
			Expression:Call: local Function(CallData is call){
				collectDeclNamesInExpr(expr: call:target, decls: decls);
				local String is cnm: call:name;
				local Boolean is isInlineCf: isInlineControlFlowName(cnm: cnm) || resolveInlineLoopMember(call: call):name != '';
				times(count: call:args:length(), worker: local Function(Int is ci){
					local NamedArg is na: call:args:get(index: ci);
					if({ isInlineCf }, {
						local Boolean is handledInl: false;
						match(on: na:value, when: [
							Expression:AnonFn: local Function(Type is _rt, [Parameter] is subParams, [Statement] is subBody){
								handledInl: true;
								times(count: subParams:length(), worker: local Function(Int is pi){
									local Parameter is sp: subParams:get(index: pi);
									decls:set(key: sp:name, value: true);
								});
								collectDeclNamesInStmts(stmts: subBody, decls: decls);
							},
							Expression:MapLit: local Function([Expression] is keys, [Expression] is values){
								if({ cnm == 'match' }, {
									handledInl: true;
									times(count: keys:length(), worker: local Function(Int is mi){
										local Expression is mk: keys:get(index: mi);
										local Expression is mv: values:get(index: mi);
										match(on: mk, when: [
											Expression:AnonFn: local Function(Type is _krt, [Parameter] is kParams, [Statement] is kBody){
												times(count: kParams:length(), worker: local Function(Int is kpi){
													local Parameter is kp: kParams:get(index: kpi);
													decls:set(key: kp:name, value: true);
												});
												collectDeclNamesInStmts(stmts: kBody, decls: decls);
											}
										], default: {
											collectDeclNamesInExpr(expr: mk, decls: decls);
										});
										match(on: mv, when: [
											Expression:AnonFn: local Function(Type is _vrt, [Parameter] is vParams, [Statement] is vBody){
												times(count: vParams:length(), worker: local Function(Int is vpi){
													local Parameter is vp: vParams:get(index: vpi);
													decls:set(key: vp:name, value: true);
												});
												collectDeclNamesInStmts(stmts: vBody, decls: decls);
											}
										], default: {
											collectDeclNamesInExpr(expr: mv, decls: decls);
										});
									});
								});
							},
							Expression:ArrayLit: local Function([Expression] is items){
								if({ cnm == 'branch' }, {
									handledInl: true;
									times(count: items:length(), worker: local Function(Int is bi){
										local Expression is bItem: items:get(index: bi);
										match(on: bItem, when: [
											Expression:ArrayLit: local Function([Expression] is pair){
												times(count: pair:length(), worker: local Function(Int is pi){
													local Expression is pItem: pair:get(index: pi);
													match(on: pItem, when: [
														Expression:AnonFn: local Function(Type is _prt, [Parameter] is pParams, [Statement] is pBody){
															times(count: pParams:length(), worker: local Function(Int is ppi){
																local Parameter is pp: pParams:get(index: ppi);
																decls:set(key: pp:name, value: true);
															});
															collectDeclNamesInStmts(stmts: pBody, decls: decls);
														}
													], default: {
														collectDeclNamesInExpr(expr: pItem, decls: decls);
													});
												});
											}
										], default: {
											collectDeclNamesInExpr(expr: bItem, decls: decls);
										});
									});
								});
							}
						], default: {});
						if({ !handledInl }, {
							collectDeclNamesInExpr(expr: na:value, decls: decls);
						});
					}, {
						collectDeclNamesInExpr(expr: na:value, decls: decls);
					});
				});
			},
			Expression:AnonFn: local Function(Type is _rt, [Parameter] is _subParams, [Statement] is _subBody){
			}
		], default: {});
	}

	local Function of Boolean is isInlineControlFlowName(String is cnm){
		return cnm == 'if' || cnm == 'branch' || cnm == 'while' || cnm == 'repeat' || cnm == 'until'
			|| cnm == 'loop' || cnm == 'match' || cnm == 'lazy' || cnm == 'eval' || cnm == 'try';
	}

	Function is collectAllAnonCapturesInStmts([Statement] is stmts, Map of String to Boolean is decls, Map of String to Boolean is out){
		times(count: stmts:length(), worker: local Function(Int is i){
			local Statement is st: stmts:get(index: i);
			match(on: st, when: [
				Statement:VarDecl: local Function([String] is _m, Type is _t, String is _vn, Expression is initExpr, Boolean is hasInit){
					if({ hasInit }, { collectAllAnonCapturesInExpr(expr: initExpr, decls: decls, out: out); });
				},
				Statement:Assign: local Function(Expression is t, Expression is v){
					collectAllAnonCapturesInExpr(expr: t, decls: decls, out: out);
					collectAllAnonCapturesInExpr(expr: v, decls: decls, out: out);
				},
				Statement:Expr: local Function(Expression is e){
					collectAllAnonCapturesInExpr(expr: e, decls: decls, out: out);
				},
				Statement:Return: local Function(Expression is e, Boolean is hr){
					if({ hr }, { collectAllAnonCapturesInExpr(expr: e, decls: decls, out: out); });
				}
			], default: {});
		});
	}

	## Returns the set of parameter names in [params] that are actually captured
	## by any non-inlined closure inside [stmts]. Prevents unrelated closures
	## elsewhere in the enclosing method from forcing heap SpecBox allocation on
	## an inlined loop parameter that happens to share the same variable name.
	Function of Map of String to Boolean is computeCapturedParamNames([Parameter] is params, [Statement] is stmts){
		local Map of String to Boolean is decls: Map();
		times(count: params:length(), worker: local Function(Int is pi){
			decls:set(key: params:get(index: pi):name, value: true);
		});
		local Map of String to Boolean is out: Map();
		collectAllAnonCapturesInStmts(stmts: stmts, decls: decls, out: out);
		return out;
	}

	Function is collectAllAnonCapturesInExpr(Expression is expr, Map of String to Boolean is decls, Map of String to Boolean is out){
		match(on: expr, when: [
			Expression:Unary: local Function(String is _op, Expression is operand){
				collectAllAnonCapturesInExpr(expr: operand, decls: decls, out: out);
			},
			Expression:Binary: local Function(String is _op, Expression is left, Expression is right){
				collectAllAnonCapturesInExpr(expr: left, decls: decls, out: out);
				collectAllAnonCapturesInExpr(expr: right, decls: decls, out: out);
			},
			Expression:Cast: local Function(Expression is inner, String is _t, [Expression] is args){
				collectAllAnonCapturesInExpr(expr: inner, decls: decls, out: out);
				times(count: args:length(), worker: local Function(Int is ai){
					collectAllAnonCapturesInExpr(expr: args:get(index: ai), decls: decls, out: out);
				});
			},
			Expression:FieldAccess: local Function(Expression is target, String is _f){
				collectAllAnonCapturesInExpr(expr: target, decls: decls, out: out);
			},
			Expression:Index: local Function(Expression is target, Expression is index){
				collectAllAnonCapturesInExpr(expr: target, decls: decls, out: out);
				collectAllAnonCapturesInExpr(expr: index, decls: decls, out: out);
			},
			Expression:ArrayLit: local Function([Expression] is items){
				times(count: items:length(), worker: local Function(Int is ii){
					collectAllAnonCapturesInExpr(expr: items:get(index: ii), decls: decls, out: out);
				});
			},
			Expression:MapLit: local Function([Expression] is keys, [Expression] is values){
				times(count: keys:length(), worker: local Function(Int is mi){
					collectAllAnonCapturesInExpr(expr: keys:get(index: mi), decls: decls, out: out);
					collectAllAnonCapturesInExpr(expr: values:get(index: mi), decls: decls, out: out);
				});
			},
			Expression:Call: local Function(CallData is call){
				collectAllAnonCapturesInExpr(expr: call:target, decls: decls, out: out);
				local String is cnm: call:name;
				local Boolean is isInlineCf: isInlineControlFlowName(cnm: cnm) || resolveInlineLoopMember(call: call):name != '';
				times(count: call:args:length(), worker: local Function(Int is ci){
					local NamedArg is na: call:args:get(index: ci);
					if({ isInlineCf }, {
						local Boolean is handledInl: false;
						match(on: na:value, when: [
							Expression:AnonFn: local Function(Type is _rt, [Parameter] is _sp, [Statement] is subBody){
								handledInl: true;
								collectAllAnonCapturesInStmts(stmts: subBody, decls: decls, out: out);
							},
							Expression:MapLit: local Function([Expression] is keys, [Expression] is values){
								if({ cnm == 'match' }, {
									handledInl: true;
									times(count: keys:length(), worker: local Function(Int is mi){
										local Expression is mk: keys:get(index: mi);
										local Expression is mv: values:get(index: mi);
										match(on: mk, when: [
											Expression:AnonFn: local Function(Type is _krt, [Parameter] is _ksp, [Statement] is kBody){
												collectAllAnonCapturesInStmts(stmts: kBody, decls: decls, out: out);
											}
										], default: {
											collectAllAnonCapturesInExpr(expr: mk, decls: decls, out: out);
										});
										match(on: mv, when: [
											Expression:AnonFn: local Function(Type is _vrt, [Parameter] is _vsp, [Statement] is vBody){
												collectAllAnonCapturesInStmts(stmts: vBody, decls: decls, out: out);
											}
										], default: {
											collectAllAnonCapturesInExpr(expr: mv, decls: decls, out: out);
										});
									});
								});
							},
							Expression:ArrayLit: local Function([Expression] is items){
								if({ cnm == 'branch' }, {
									handledInl: true;
									times(count: items:length(), worker: local Function(Int is bi){
										local Expression is bItem: items:get(index: bi);
										match(on: bItem, when: [
											Expression:ArrayLit: local Function([Expression] is pair){
												times(count: pair:length(), worker: local Function(Int is pi){
													local Expression is pItem: pair:get(index: pi);
													match(on: pItem, when: [
														Expression:AnonFn: local Function(Type is _prt, [Parameter] is _psp, [Statement] is pBody){
															collectAllAnonCapturesInStmts(stmts: pBody, decls: decls, out: out);
														}
													], default: {
														collectAllAnonCapturesInExpr(expr: pItem, decls: decls, out: out);
													});
												});
											}
										], default: {
											collectAllAnonCapturesInExpr(expr: bItem, decls: decls, out: out);
										});
									});
								});
							}
						], default: {});
						if({ !handledInl }, {
							collectAllAnonCapturesInExpr(expr: na:value, decls: decls, out: out);
						});
					}, {
						collectAllAnonCapturesInExpr(expr: na:value, decls: decls, out: out);
					});
				});
			},
			Expression:AnonFn: local Function(Type is _rt, [Parameter] is subParams, [Statement] is subBody){
				local Map of String to Boolean is subBound: Map();
				times(count: subParams:length(), worker: local Function(Int is pi){
					local Parameter is sp: subParams:get(index: pi);
					subBound:set(key: sp:name, value: true);
				});
				local Map of String to Boolean is seen: Map();
				local Array of String is caps: Array();
				collectFreeInStmts(stmts: subBody, bound: subBound, outerSlots: decls, seen: seen, out: caps);
				times(count: caps:length(), worker: local Function(Int is ci){
					local String is cname: caps:get(index: ci, default: '');
					if({ cname != ':' }, {
						out:set(key: cname, value: true);
					});
				});
				collectAllAnonCapturesInStmts(stmts: subBody, decls: decls, out: out);
			}
		], default: {});
	}

	Function of String is findCustomErrorHandlerCallee(String is clsName){
		return findCustomErrorHandlerWalk(clsName: clsName, visited: Map());
	}

	local Function of String is findCustomErrorHandlerWalk(String is clsName, Map of String to Boolean is visited){
		if({ clsName == '' || clsName == 'Class' || clsName == 'Stringable' || clsName == 'Loadable' || clsName == 'Any' || clsName == 'Enum' }, {
			return '';
		});
		local String is qn: clsName;
		if({ b:clsQNameMap:has(key: clsName) }, {
			qn: '' . b:clsQNameMap:get(key: clsName, default: '');
		});
		if({ visited:has(key: qn) || !b:clsMap:has(key: qn) }, {
			return '';
		});
		visited:set(key: qn, value: true);
		local ClassInfo is cls: b:clsMap:get(key: qn, default: ClassInfo(name: '', baseClass: '', members: []));
		local Int is mi: 0;
		while({ mi < cls:members:length() }, {
			local Member is m: cls:members:get(index: mi);
			if({ m:kind == MemberKind:METHOD && m:name == 'SpecErrorHandler' && !m:hasModifier(kw: Keyword:HELD) }, {
				return b:irStructNameForClass(cls: cls) . '_SpecErrorHandler';
			});
			mi++;
		});
		local Int is bi: 0;
		while({ bi < cls:baseClasses:length() }, {
			local String is bname: cls:baseClasses:get(index: bi);
			local ClassInfo is bcls: b:resolveBaseClass(cls: cls, bname: bname, clsMap: b:clsMap);
			if({ b:fullClassKey(cls: bcls) != b:fullClassKey(cls: cls) }, {
				local String is found: findCustomErrorHandlerWalk(clsName: b:irStructNameForClass(cls: bcls), visited: visited);
				if({ found != '' }, {
					return found;
				});
			});
			bi++;
		});
		return '';
	}

	local Function is collectCallsInStmts([Statement] is stmts, Map of String to Boolean is fnVars, Array of String is outCalls, String is curClsName: ''){
		times(count: stmts:length(), worker: local Function(Int is i){
			local Statement is st: stmts:get(index: i);
			match(on: st, when: [
				Statement:VarDecl: local Function([String] is _m, Type is vt, String is vn, Expression is ie, Boolean is hi){
					if({ vt:isFunction() }, {
						fnVars:set(key: vn, value: true);
					});
					if({ hi }, {
						collectCallsInExpr(expr: ie, fnVars: fnVars, outCalls: outCalls, curClsName: curClsName);
					});
				},
				Statement:Assign: local Function(Expression is at, Expression is av){
					collectCallsInExpr(expr: at, fnVars: fnVars, outCalls: outCalls, curClsName: curClsName);
					collectCallsInExpr(expr: av, fnVars: fnVars, outCalls: outCalls, curClsName: curClsName);
				},
				Statement:Return: local Function(Expression is re, Boolean is hr){
					if({ hr }, {
						collectCallsInExpr(expr: re, fnVars: fnVars, outCalls: outCalls, curClsName: curClsName);
					});
				},
				Statement:Expr: local Function(Expression is es){
					collectCallsInExpr(expr: es, fnVars: fnVars, outCalls: outCalls, curClsName: curClsName);
				}
			], default: {});
		});
	}

	local Function is collectCallsInExpr(Expression is expr, Map of String to Boolean is fnVars, Array of String is outCalls, String is curClsName: ''){
		match(on: expr, when: [
			Expression:Unary: local Function(String is _op, Expression is opnd){
				collectCallsInExpr(expr: opnd, fnVars: fnVars, outCalls: outCalls, curClsName: curClsName);
			},
			Expression:Binary: local Function(String is _op, Expression is l, Expression is r){
				collectCallsInExpr(expr: l, fnVars: fnVars, outCalls: outCalls, curClsName: curClsName);
				collectCallsInExpr(expr: r, fnVars: fnVars, outCalls: outCalls, curClsName: curClsName);
			},
			Expression:Cast: local Function(Expression is inner, String is _t, [Expression] is args){
				collectCallsInExpr(expr: inner, fnVars: fnVars, outCalls: outCalls, curClsName: curClsName);
				times(count: args:length(), worker: local Function(Int is ai){
					collectCallsInExpr(expr: args:get(index: ai), fnVars: fnVars, outCalls: outCalls, curClsName: curClsName);
				});
			},
			Expression:FieldAccess: local Function(Expression is t, String is _f){
				collectCallsInExpr(expr: t, fnVars: fnVars, outCalls: outCalls, curClsName: curClsName);
			},
			Expression:Index: local Function(Expression is t, Expression is idx){
				collectCallsInExpr(expr: t, fnVars: fnVars, outCalls: outCalls, curClsName: curClsName);
				collectCallsInExpr(expr: idx, fnVars: fnVars, outCalls: outCalls, curClsName: curClsName);
			},
			Expression:ArrayLit: local Function([Expression] is items){
				times(count: items:length(), worker: local Function(Int is ii){
					collectCallsInExpr(expr: items:get(index: ii), fnVars: fnVars, outCalls: outCalls, curClsName: curClsName);
				});
			},
			Expression:MapLit: local Function([Expression] is keys, [Expression] is vals){
				times(count: keys:length(), worker: local Function(Int is mi){
					collectCallsInExpr(expr: keys:get(index: mi), fnVars: fnVars, outCalls: outCalls, curClsName: curClsName);
					collectCallsInExpr(expr: vals:get(index: mi), fnVars: fnVars, outCalls: outCalls, curClsName: curClsName);
				});
			},
			Expression:AnonFn: local Function(Type is _rt, [Parameter] is subParams, [Statement] is subBody){
				times(count: subParams:length(), worker: local Function(Int is pi){
					local Parameter is sp: subParams:get(index: pi);
					if({ sp:paramType:isFunction() }, {
						fnVars:set(key: sp:name, value: true);
					});
				});
				collectCallsInStmts(stmts: subBody, fnVars: fnVars, outCalls: outCalls, curClsName: curClsName);
			},
			Expression:Call: local Function(CallData is call){
				local String is cnm: call:name;
				if({ cnm == 'callCatching' }, {
					return;
				});
				if({ cnm == 'raiseError' || cnm == 'raisePendingError' || cnm == 'raisePendingErrorAddr' || cnm == 'invokeVoid' || cnm == 'invoke_void' }, {
					outCalls:add(item: '__UNWIND_SEED__');
				});
				if({ call:isBareCall && fnVars:has(key: cnm) }, {
					outCalls:add(item: '__UNWIND_SEED__');
				});
				if({ cnm == 'init' }, {
					match(on: call:target, when: [
						Expression:Ident: local Function(String is tname){
							if({ tname != ':' && tname != '' }, {
								outCalls:add(item: b:cStructName(qname: tname) . '_init');
							});
						}
					], default: {});
				}, {
					if({ cnm != 'if' && cnm != 'while' && cnm != 'until' && cnm != 'repeat' && cnm != 'match' && cnm != 'branch' && cnm != 'lazy' && cnm != 'eval' && cnm != 'get' && cnm != 'set' && cnm != 'add' && cnm != 'length' && cnm != 'has' && cnm != 'toString' && cnm != 'destroy' }, {
						local SemType is rtSem: call:target:getSemType();
						local String is recvStruct: '';
						if({ !rtSem:isEmpty() && !rtSem:isAny() }, {
							local String is rBase: rtSem:baseName();
							if({ !b:clsMap:has(key: rBase) }, {
								rBase: rtSem:rootName();
							});
							if({ b:clsMap:has(key: rBase) }, {
								recvStruct: b:cStructName(qname: rBase);
							});
						});
						if({ recvStruct == '' }, {
							match(on: call:target, when: [
								Expression:Ident: local Function(String is tname){
									if({ tname == ':' && curClsName != '' }, {
										recvStruct: curClsName;
									}, {
										if({ tname != '' && b:clsMap:has(key: tname) }, {
											recvStruct: b:cStructName(qname: tname);
										});
									});
								}
							], default: {});
						});
						if({ recvStruct != '' }, {
							local String is ovSuf: if({ call:overloadIndex > 0 }, { "_{{(call:overloadIndex + 1)}}" }, { '' });
							outCalls:add(item: "{{recvStruct}}_{{cnm}}{{ovSuf}}");
						}, {
							outCalls:add(item: '__ANY__:' . cnm);
						});
					});
				});
				collectCallsInExpr(expr: call:target, fnVars: fnVars, outCalls: outCalls, curClsName: curClsName);
				times(count: call:args:length(), worker: local Function(Int is cai){
					local NamedArg is cna: call:args:get(index: cai);
					collectCallsInExpr(expr: cna:value, fnVars: fnVars, outCalls: outCalls, curClsName: curClsName);
				});
			}
		], default: {});
	}

	local Function is markMethodCanUnwind(ClassInfo is cls, String is sname, String is bareName, String is fnSym){
		b:canUnwindCallees:set(key: fnSym, value: true);
		local String is basePrefix: "{{sname}}_{{bareName}}";
		local String is ovSuf: if({ fnSym:length() > basePrefix:length() && fnSym:startsWith(prefix: basePrefix) }, {
			fnSym:substring(start: basePrefix:length(), end: fnSym:length())
		}, { '' });
		if({ bareName != 'init' }, {
			b:canUnwindMethodNames:set(key: bareName, value: true);
			local Array of String is ancs: Array();
			b:collectAncestors(cls: cls, seen: Map(), out: ancs);
			if({ b:specBaseMap:has(key: cls:qualifiedName()) }, {
				local String is gb: b:specBaseMap:get(key: cls:qualifiedName(), default: '');
				if({ gb != '' }, {
					ancs:add(item: gb);
				});
			});
			times(count: ancs:length(), worker: local Function(Int is ai){
				local String is anc: ancs:get(index: ai, default: '');
				if({ anc != '' }, {
					b:canUnwindCallees:set(key: "{{b:cStructName(qname: anc)}}_{{bareName}}{{ovSuf}}", value: true);
				});
			});
		});
	}

	local Function is scanClassUnwindCalls(
		ClassInfo is cls,
		Array of String is methodSyms,
		Array of String is methodBareNames,
		Array of String is methodSnames,
		[ClassInfo] is methodClasses,
		[Int] is methodCallStarts,
		[Int] is methodCallEnds,
		Array of String is flatCalls
	){
		if({ b:bindings:isSysinternal(cls: cls) }, { return; });
		local String is sname: b:irStructNameForClass(cls: cls);
		local Map of String to Int is mCounts: Map();
		times(count: cls:members:length(), worker: local Function(Int is mi){
			local Member is m: cls:members:get(index: mi);
			if({ m:kind != MemberKind:METHOD || m:body:length() == 0 || m:name == 'destroy' }, { return; });
			local Int is ovIdx: mCounts:get(key: m:name, default: 0);
			mCounts:set(key: m:name, value: ovIdx + 1);
			local String is fnSym: if({ ovIdx > 0 }, { "{{sname}}_{{m:name}}_{{(ovIdx + 1)}}" }, { "{{sname}}_{{m:name}}" });
			local Map of String to Boolean is fnVars: Map();
			times(count: m:params:length(), worker: local Function(Int is pi){
				local Parameter is p: m:params:get(index: pi);
				if({ p:paramType:isFunction() }, { fnVars:set(key: p:name, value: true); });
			});
			local Int is startIdx: flatCalls:length();
			collectCallsInStmts(stmts: m:body, fnVars: fnVars, outCalls: flatCalls, curClsName: sname);
			local Int is endIdx: flatCalls:length();
			local Boolean is hasSeed: false;
			range(start: startIdx, end: endIdx, worker: local Function(Int is ki){
				if({ flatCalls:get(index: ki, default: '') == '__UNWIND_SEED__' }, { hasSeed: true; });
			});
			if({ hasSeed }, {
				markMethodCanUnwind(cls: cls, sname: sname, bareName: m:name, fnSym: fnSym);
			}, {
				methodSyms:add(item: fnSym);
				methodBareNames:add(item: m:name);
				methodSnames:add(item: sname);
				methodClasses:push(item: cls);
				methodCallStarts:push(item: startIdx);
				methodCallEnds:push(item: endIdx);
			});
		});
	}

	Function is computeCanUnwind([ClassInfo] is allClasses){
		b:canUnwindCallees: Map();
		b:canUnwindMethodNames: Map();
		local Array of String is methodSyms: Array();
		local Array of String is methodBareNames: Array();
		local Array of String is methodSnames: Array();
		local [ClassInfo] is methodClasses: [];
		local [Int] is methodCallStarts: [];
		local [Int] is methodCallEnds: [];
		local Array of String is flatCalls: Array();

		times(count: allClasses:length(), worker: local Function(Int is ci){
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
		});

		local Boolean is changed: true;
		while({ changed }, {
			changed: false;
			times(count: methodSyms:length(), worker: local Function(Int is idx){
				local String is sym: methodSyms:get(index: idx, default: '');
				if({ !b:canUnwindCallees:has(key: sym) }, {
					local Int is sIdx: methodCallStarts:get(index: idx);
					local Int is eIdx: methodCallEnds:get(index: idx);
					if({ rangeCallsUnwind(sIdx: sIdx, eIdx: eIdx, flatCalls: flatCalls) }, {
						local String is bname: methodBareNames:get(index: idx, default: '');
						local String is msname: methodSnames:get(index: idx, default: '');
						local ClassInfo is mcls: methodClasses:get(index: idx);
						markMethodCanUnwind(cls: mcls, sname: msname, bareName: bname, fnSym: sym);
						changed: true;
					});
				});
			});
		});
	}

	local Function of Boolean is rangeCallsUnwind(Int is sIdx, Int is eIdx, Array of String is flatCalls){
		local Int is ki: sIdx;
		while({ ki < eIdx }, {
			local String is c: flatCalls:get(index: ki, default: '');
			if({ c:startsWith(prefix: '__ANY__:') }, {
				if({ b:canUnwindMethodNames:has(key: c:substring(start: 8, end: c:length())) }, {
					return true;
				});
			}, {
				if({ b:canUnwindCallees:has(key: c) }, {
					return true;
				});
			});
			ki++;
		});
		return false;
	}

	local Function of Boolean is shouldEmitUnwindCheck(String is callee){
		if({ b:isUnmanagedClass }, { return false; });
		if({ !b:clsQNameMap:has(key: 'Pool') }, { return false; });
		local Boolean is isInternalMethod: b:currentMethod == 'destroy' || b:currentMethod == 'visitArc'
			|| b:currentMethod:endsWith(suffix: '__ensure') || b:currentMethod:endsWith(suffix: '__lazy_init');
		if({ isInternalMethod }, {
			return false;
		});
		if({ callee == '__indirect__' }, {
			return true;
		});
		if({ b:canUnwindCallees:has(key: callee) }, {
			return true;
		});
		return false;
	}

	Function is emitUnwindCurrentFrame(Boolean is recordFrame){
		if({ b:curLazyStateResetSlot != '' }, {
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
		});
		if({ recordFrame && b:clsQNameMap:has(key: 'Pool') }, {
			local String is cStr: b:emitConstStrVal(value: b:currentClass);
			local String is mStr: b:emitConstStrVal(value: b:currentMethod);
			local String is fStr: b:emitConstStrVal(value: b:curFn:sourceFile);
			local String is lVal: b:nextTmp();
			b:emit(inst: IrInst:ConstInt(dst: lVal, value: b:currentLine));
			b:emit(inst: IrInst:IrCall(
				dst: '', hasDst: false, retType: IrType:Void, callee: 'Pool_recordPendingFrame',
				argTypes: [IrType:Ptr, IrType:Ptr, IrType:Ptr, IrType:Ptr, IrType:I64],
				args: ['null', cStr, mStr, fStr, lVal]
			));
		});
		# Deferred cleanups run BEFORE the handler walk:
		# both unwind entries (raise sites and post-call pending checks)
		# funnel through here.
		if({ b:curFnUsesDefer && !b:curFnDeferExitRan }, {
			b:emitDeferFrameExit();
			b:curFnDeferExitRan: true;
		});
		if({ b:curFnErrHandlerCallee != '' && b:curFnErrPushedSlot != '' }, {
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
			local String is selfVal: b:emitLoadLocal(name: ':', ty: IrType:Ptr);
			local String is handledVal: b:nextTmp();
			local IrStruct is curSt: b:mod:findStruct(name: b:currentClass);
			local Int is ehSlot: curSt:vtableSlot(mname: 'SpecErrorHandler');
			if({ ehSlot >= 0 }, {
				local String is vtPtrAddr: b:nextTmp();
				b:emit(inst: IrInst:FieldPtr(dst: vtPtrAddr, objPtr: selfVal, structName: b:currentClass, fieldIndex: 1));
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
			}, {
				b:emit(inst: IrInst:IrCall(
					dst: handledVal, hasDst: true, retType: IrType:I1,
					callee: b:curFnErrHandlerCallee, argTypes: [IrType:Ptr, IrType:Ptr], args: [selfVal, errPtr]
				));
			});
			b:emit(inst: IrInst:IrCall(
				dst: '', hasDst: false, retType: IrType:Void,
				callee: 'Pool_finishErrorHandler', argTypes: [IrType:Ptr, IrType:I64, IrType:I1], args: ['null', errAddr, handledVal]
			));
			b:terminate(inst: IrInst:Br(target: exitLbl));

			local IrBlock is exitBlk: b:curFn:addBlock(label: exitLbl);
			b:switchBlock(blk: exitBlk);
		});
		emitReleaseOwnedLocals();
		b:emitPoolExit();
		# The defer-exit dedup flag is scoped to THIS unwind block: every
		# unwind block and every normal return is an independent exit
		# path, and each must run this frame's cleanups.
		b:curFnDeferExitRan: false;
		if({ b:curFn:retType == IrType:Void }, {
			b:terminate(inst: IrInst:Ret(hasVal: false, val: '', ty: IrType:Void));
		}, {
			local String is defVal: b:emitDefaultVal(ty: b:curFn:retType);
			b:terminate(inst: IrInst:Ret(hasVal: true, val: defVal, ty: b:curFn:retType));
		});
	}

	Function is emitCheckUnwindAfterCall(String is callee){
		if({ !shouldEmitUnwindCheck(callee: callee) }, { return; });
		local String is fifteenVal: b:nextTmp();
		b:emit(inst: IrInst:ConstInt(dst: fifteenVal, value: 15));
		local String is pendAddr: b:nextTmp();
		b:emit(inst: IrInst:IrCall(dst: pendAddr, hasDst: true, retType: IrType:I64, callee: '__spec_mem_tls_get_i64', argTypes: [IrType:I64], args: [fifteenVal]));
		local String is zeroAddr: b:nextTmp();
		b:emit(inst: IrInst:ConstInt(dst: zeroAddr, value: 0));
		local String is hasPend: b:nextTmp();
		b:emit(inst: IrInst:Cmp(dst: hasPend, op: '!=', lhs: pendAddr, rhs: zeroAddr, ty: IrType:I64));
		# Inside a try body region the local catch consumes the pending
		# error instead of the frame's unwind path.
		local String is unwindLbl: b:curInlineCatchLbl;
		if({ unwindLbl == '' }, {
			unwindLbl: b:nextLabel(prefix: 'err_unwind');
		});
		local String is contLbl: b:nextLabel(prefix: 'err_cont');
		b:terminate(inst: IrInst:CondBr(cond: hasPend, thenLabel: unwindLbl, elseLabel: contLbl));

		if({ b:curInlineCatchLbl == '' }, {
			local IrBlock is unwindBlk: b:curFn:addBlock(label: unwindLbl);
			b:switchBlock(blk: unwindBlk);
			emitUnwindCurrentFrame(recordFrame: true);
		});

		local IrBlock is contBlk: b:curFn:addBlock(label: contLbl);
		b:switchBlock(blk: contBlk);
	}

	Function is emitReleaseOwnedLocals(){
		# Deferred cleanups of this frame run before any teardown on normal
		# exits. On the unwind path the frame-exit emission has already run
		# them (before the handler walk) and set curFnDeferExitRan, so this
		# is a no-op there.
		if({ b:curFnUsesDefer && !b:curFnDeferExitRan }, {
			b:emitDeferFrameExit();
		});
		if({ b:curFnErrPushedSlot != '' }, {
			local String is pushedNow: b:nextTmp();
			b:emit(inst: IrInst:Load(dst: pushedNow, slot: b:curFnErrPushedSlot, ty: IrType:I1));
			b:emit(inst: IrInst:IrCall(
				dst: '', hasDst: false, retType: IrType:Void,
				callee: 'Pool_popErrorHandler', argTypes: [IrType:Ptr, IrType:I1], args: ['null', pushedNow]
			));
			local String is falseVal: b:nextTmp();
			b:emit(inst: IrInst:ConstBool(dst: falseVal, value: false));
			b:emit(inst: IrInst:Store(slot: b:curFnErrPushedSlot, val: falseVal, ty: IrType:I1));
		});
		# Autorelease ownership: locals own NOTHING; every fresh allocation is
		# claimed once to the frame pool and released by emitPoolExit().
	}

	Function is collectFreeInStmts(
		[Statement] is stmts,
		Map of String to Boolean is bound,
		Map of String to Boolean is outerSlots,
		Map of String to Boolean is seen,
		Array of String is out
	){
		times(count: stmts:length(), worker: local Function(Int is i){
			local Statement is st: stmts:get(index: i);
			match(on: st, when: [
				Statement:VarDecl: local Function([String] is _m, Type is _t, String is varName, Expression is initExpr, Boolean is hasInit){
					if({ hasInit }, {
						collectFreeInExpr(expr: initExpr, bound: bound, outerSlots: outerSlots, seen: seen, out: out);
					});
					bound:set(key: varName, value: true);
				},
				Statement:Assign: local Function(Expression is assignTarget, Expression is assignValue){
					collectFreeInExpr(expr: assignTarget, bound: bound, outerSlots: outerSlots, seen: seen, out: out);
					collectFreeInExpr(expr: assignValue, bound: bound, outerSlots: outerSlots, seen: seen, out: out);
				},
				Statement:Return: local Function(Expression is returnExpr, Boolean is hasReturnExpr){
					if({ hasReturnExpr }, {
						collectFreeInExpr(expr: returnExpr, bound: bound, outerSlots: outerSlots, seen: seen, out: out);
					});
				},
				Statement:Expr: local Function(Expression is exprStmt){
					collectFreeInExpr(expr: exprStmt, bound: bound, outerSlots: outerSlots, seen: seen, out: out);
				}
			], default: {});
		});
	}

	local Function is collectFreeInExpr(
		Expression is expr,
		Map of String to Boolean is bound,
		Map of String to Boolean is outerSlots,
		Map of String to Boolean is seen,
		Array of String is out
	){
		match(on: expr, when: [
			Expression:Ident: local Function(String is name){
				if({ !bound:has(key: name) }, {
					if({ outerSlots:has(key: name) }, {
						if({ !seen:has(key: name) }, {
							seen:set(key: name, value: true);
							out:add(item: name);
						});
					}, {
						if({ outerSlots:has(key: ':') && !seen:has(key: ':') && b:mod:findStruct(name: b:currentClass):fieldIndex(name: name) >= 0 }, {
							seen:set(key: ':', value: true);
							out:add(item: ':');
						});
					});
				});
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
				times(count: args:length(), worker: local Function(Int is ai){
					collectFreeInExpr(expr: args:get(index: ai), bound: bound, outerSlots: outerSlots, seen: seen, out: out);
				});
			},
			Expression:FieldAccess: local Function(Expression is target, String is _f){
				collectFreeInExpr(expr: target, bound: bound, outerSlots: outerSlots, seen: seen, out: out);
			},
			Expression:Path: local Function([String] is segments){
				if({ segments:length() > 0 }, {
					local String is seg0: segments:get(index: 0);
					if({ !bound:has(key: seg0) }, {
						if({ outerSlots:has(key: seg0) }, {
							if({ !seen:has(key: seg0) }, {
								seen:set(key: seg0, value: true);
								out:add(item: seg0);
							});
						}, {
							if({ outerSlots:has(key: ':') && !seen:has(key: ':') && b:mod:findStruct(name: b:currentClass):fieldIndex(name: seg0) >= 0 }, {
								seen:set(key: ':', value: true);
								out:add(item: ':');
							});
						});
					});
				});
			},
			Expression:Index: local Function(Expression is target, Expression is index){
				collectFreeInExpr(expr: target, bound: bound, outerSlots: outerSlots, seen: seen, out: out);
				collectFreeInExpr(expr: index, bound: bound, outerSlots: outerSlots, seen: seen, out: out);
			},
			Expression:ArrayLit: local Function([Expression] is items){
				times(count: items:length(), worker: local Function(Int is ii){
					collectFreeInExpr(expr: items:get(index: ii), bound: bound, outerSlots: outerSlots, seen: seen, out: out);
				});
			},
			Expression:MapLit: local Function([Expression] is keys, [Expression] is values){
				times(count: keys:length(), worker: local Function(Int is mi){
					collectFreeInExpr(expr: keys:get(index: mi), bound: bound, outerSlots: outerSlots, seen: seen, out: out);
					collectFreeInExpr(expr: values:get(index: mi), bound: bound, outerSlots: outerSlots, seen: seen, out: out);
				});
			},
			Expression:Call: local Function(CallData is call){
				if({ call:isBareCall && !bound:has(key: call:name) && outerSlots:has(key: call:name) && !seen:has(key: call:name) }, {
					seen:set(key: call:name, value: true);
					out:add(item: call:name);
				});
				collectFreeInExpr(expr: call:target, bound: bound, outerSlots: outerSlots, seen: seen, out: out);
				times(count: call:args:length(), worker: local Function(Int is ci){
					local NamedArg is na: call:args:get(index: ci);
					collectFreeInExpr(expr: na:value, bound: bound, outerSlots: outerSlots, seen: seen, out: out);
				});
			},
			Expression:AnonFn: local Function(Type is _rt, [Parameter] is subParams, [Statement] is subBody){
				local Map of String to Boolean is subBound: Map();
				local Array of String is bKeys: bound:keys();
				times(count: bKeys:length(), worker: local Function(Int is bi){
					subBound:set(key: bKeys:get(index: bi, default: ''), value: true);
				});
				times(count: subParams:length(), worker: local Function(Int is pi){
					local Parameter is sp: subParams:get(index: pi);
					subBound:set(key: sp:name, value: true);
				});
				collectFreeInStmts(stmts: subBody, bound: subBound, outerSlots: outerSlots, seen: seen, out: out);
			}
		], default: {});
	}

}
