#! Package base:compiler:checker
#! Compile-time single-threaded mutable aliasing, callback re-entrancy, and parameter escape checker.

## Enforces same-scope mutable aliasing and callback re-entrancy safety, and
## computes cached per-method parameter summaries (synchronous callback mask,
## mutated parameter mask, and escaping parameter mask) backed by `.speci`.
Class is AliasingChecker{
	replace [String] is namespace: ['base', 'compiler', 'checker'];

	merge [[String]] is using: [
		['base', 'compiler', 'ast', [Type, SemType, Expression, CallData, Statement, Parameter, Member, MemberKind, ClassInfo, NamedArg]],
		['base', 'compiler', 'checker', TypeChecker],
		['base', 'compiler', 'checker', as SemTypes()],
		['base', 'struct', Map]
	];

	TypeChecker is tc;
	local Map of Int is syncCbCache: Map();
	local Map of Int is mutParamCache: Map();
	local Map of Int is escapeParamCache: Map();

	replace Function is init(TypeChecker is tc){
		:tc: tc;
		syncCbCache: Map();
		mutParamCache: Map();
		escapeParamCache: Map();
	}

	## Returns `true` when [name] is a mutable reference-typed local variable in the current scope.
	Function of Boolean is isMutableRefLocal(String is name){
		if { name == '' || !tc:localVars:has(key: name) } then { return false; }
		local SemType is st: tc:localVars:get(key: name, default: SemTypes:EMPTY);
		return isMutableRefSem(st: st);
	}

	## Returns `true` when [st] denotes a mutable reference type (excluding scalars, Forms, Enums, Functions, and thread-safe wrappers).
	Function of Boolean is isMutableRefSem(SemType is st){
		if { st:isEmpty() || st:isAny() || st:isPrimitive() || st:isFunction()
			|| st:isReadOnly() || st:isQueue() || st:isAtomic() || st:isLocked() || st:isUnion() } then {
			return false;
		}
		local String is base: st:baseName();
		if { base == '' || base == 'String' || base == 'Str' } then { return false; }
		if { tc:hAssign:isInherentlyImmutableSem(st: st) } then { return false; }
		local ClassInfo is cls: tc:findClass(name: base);
		if { cls:name != '' && (cls:isValueType || tc:isSimpleEnumName(name: cls:name) || tc:bindings:isClassModelEnum(c: cls)) } then {
			return false;
		}
		return true;
	}

	## Extracts a canonical mutable local access path (e.g. `xs` or `box.items`) from [expr], or `''`.
	Function of String is extractMutablePath(Expression is expr){
		return match(on: expr, when: [
			Expression:Ident: local Function of String(String is nm){
				return if({ isMutableRefLocal(name: nm) }, { nm }, { '' });
			},
			Expression:FieldAccess: local Function of String(Expression is tgt, String is fld){
				local String is base: extractMutablePath(expr: tgt);
				if { base == '' } then { return ''; }
				local SemType is fSem: expr:getSemType();
				if { !fSem:isEmpty() && !isMutableRefSem(st: fSem) } then { return ''; }
				return "{{base}}.{{fld}}";
			},
			Expression:Path: local Function of String([String] is segs){
				if { segs:length() == 0 || !isMutableRefLocal(name: segs:get(index: 0)) } then { return ''; }
				local SemType is pSem: expr:getSemType();
				if { !pSem:isEmpty() && !isMutableRefSem(st: pSem) } then { return ''; }
				local String is out: segs:get(index: 0);
				range 1 segs:length() { (Int is si)
					out: "{{out}}.{{segs:get(index: si)}}";
				}
				return out;
			},
			Expression:Cast: local Function of String(Expression is inner, String is _t, [Expression] is _a){
				return extractMutablePath(expr: inner);
			},
			else: { '' }
		]);
	}

	## Returns `true` when two canonical access paths [a] and [b] refer to the same or nested mutable location.
	Function of Boolean is pathsOverlap(String is a, String is b){
		if { a == '' || b == '' } then { return false; }
		return a == b || a:startsWith(prefix: "{{b}}.") || b:startsWith(prefix: "{{a}}.");
	}

	local Function of Boolean is isLoopHelperName(String is name){
		return name == 'while' || name == 'repeat' || name == 'times' || name == 'range'
			|| name == 'downto' || name == 'rangeStep' || name == 'each' || name == 'until' || name == 'forever';
	}

	local Function of Int is bitFor(Int is idx){
		if { idx < 0 || idx >= 30 } then { return 0; }
		return 1 << idx;
	}

	local Function of String is methodCacheKey(ClassInfo is cls, Member is m){
		local Array of String is parts: Array(["{{cls:namespaceJoined()}}:{{cls:qualifiedName()}}:{{m:name}}({{m:params:length()}}"]);
		times m:params:length() { (Int is pi)
			parts:add(item: m:params:get(index: pi):paramType:name);
		}
		return "{{parts:join(separator: ',')}})";
	}

	## Computes the synchronous re-entrant callback parameter bitmask for [m] (memoized per checker thread).
	Function of Int is syncReenterMaskFor(ClassInfo is cls, Member is m, Map of Boolean is visited: Map()){
		if { m:kind != MemberKind:METHOD || m:params:length() == 0 } then { return 0; }
		if { m:cachedSyncCbMask >= 0 } then { return m:cachedSyncCbMask; }
		if { m:body:length() == 0 } then { return 0; }
		local String is vKey: methodCacheKey(cls: cls, m: m);
		if { syncCbCache:has(key: vKey) } then { return syncCbCache:get(key: vKey, default: 0); }
		if { visited:has(key: vKey) } then { return 0; }
		visited:set(key: vKey, value: true);
		local Map of Int is paramIdx: Map();
		times m:params:length() { (Int is pi)
			local Parameter is p: m:params:get(index: pi);
			if { p:paramType:name == 'Function' || p:paramType:name == 'Any' } then {
				paramIdx:set(key: p:name, value: pi);
			}
		}
		local Int is mask: 0;
		if { paramIdx:keys():length() > 0 } then {
			local Boolean is usesMem: stmtsUseRawMem(stmts: m:body);
			mask: scanSyncCbStmts(stmts: m:body, cls: cls, paramIdx: paramIdx, inLoop: false, hasPostStmt: false, usesMem: usesMem, visited: visited);
		}
		syncCbCache:set(key: vKey, value: mask);
		return mask;
	}

	local Function of Boolean is stmtsUseRawMem([Statement] is stmts){
		local Boolean is hit: false;
		times stmts:length() { (Int is i)
			if { !hit } then {
				match stmts:get(index: i) when [
					Statement:VarDecl: local Function([String] is _m, Type is _t, String is _vn, Expression is ie, Boolean is hi){
						if { hi && exprUsesRawMem(expr: ie) } then { hit: true; }
					},
					Statement:Assign: local Function(Expression is _tg, Expression is ve){
						if { exprUsesRawMem(expr: ve) } then { hit: true; }
					},
					Statement:Return: local Function(Expression is re, Boolean is hr){
						if { hr && exprUsesRawMem(expr: re) } then { hit: true; }
					},
					Statement:Expr: local Function(Expression is e){
						if { exprUsesRawMem(expr: e) } then { hit: true; }
					},
					else: {}
				]
			}
		}
		return hit;
	}

	local Function of Boolean is exprUsesRawMem(Expression is expr){
		return match(on: expr, when: [
			Expression:Call: local Function of Boolean(CallData is cd){
				if { !cd:isBareCall && (rootIdentName(expr: cd:target) == 'Mem' || exprUsesRawMem(expr: cd:target)) } then { return true; }
				local Boolean is hit: false;
				times cd:args:length() { (Int is ai)
					if { !hit && exprUsesRawMem(expr: cd:args:get(index: ai):value) } then { hit: true; }
				}
				return hit;
			},
			Expression:AnonFn: local Function of Boolean(Type is _rt, [Parameter] is _ps, [Statement] is body){
				return stmtsUseRawMem(stmts: body);
			},
			Expression:FieldAccess: local Function of Boolean(Expression is t, String is _f){ return exprUsesRawMem(expr: t); },
			Expression:Index: local Function of Boolean(Expression is t, Expression is idx){ return exprUsesRawMem(expr: t) || exprUsesRawMem(expr: idx); },
			Expression:Cast: local Function of Boolean(Expression is inner, String is _ty, [Expression] is _a){ return exprUsesRawMem(expr: inner); },
			Expression:Binary: local Function of Boolean(String is _op, Expression is l, Expression is r){ return exprUsesRawMem(expr: l) || exprUsesRawMem(expr: r); },
			Expression:Unary: local Function of Boolean(String is _op, Expression is op){ return exprUsesRawMem(expr: op); },
			Expression:ArrayLit: local Function of Boolean([Expression] is items){
				local Boolean is hit: false;
				times items:length() { (Int is i) if { !hit && exprUsesRawMem(expr: items:get(index: i)) } then { hit: true; } }
				return hit;
			},
			Expression:MapLit: local Function of Boolean([Expression] is ks, [Expression] is vs){
				local Boolean is hit: false;
				times ks:length() { (Int is i) if { !hit && exprUsesRawMem(expr: ks:get(index: i)) } then { hit: true; } }
				times vs:length() { (Int is i) if { !hit && exprUsesRawMem(expr: vs:get(index: i)) } then { hit: true; } }
				return hit;
			},
			else: { false }
		]);
	}

	local Function of Int is scanSyncCbStmts(
		[Statement] is stmts,
		ClassInfo is cls,
		Map of Int is paramIdx,
		Boolean is inLoop,
		Boolean is hasPostStmt,
		Boolean is usesMem,
		Map of Boolean is visited
	){
		local Int is mask: 0;
		local Int is n: stmts:length();
		times n { (Int is i)
			local Boolean is later: hasPostStmt || (i + 1 < n);
			mask: mask | scanSyncCbStmt(stmt: stmts:get(index: i), cls: cls, paramIdx: paramIdx, inLoop: inLoop, hasPostStmt: later, usesMem: usesMem, visited: visited);
		}
		return mask;
	}

	local Function of Int is scanSyncCbStmt(
		Statement is stmt,
		ClassInfo is cls,
		Map of Int is paramIdx,
		Boolean is inLoop,
		Boolean is hasPostStmt,
		Boolean is usesMem,
		Map of Boolean is visited
	){
		return match(on: stmt, when: [
			Statement:VarDecl: local Function of Int([String] is _m, Type is _t, String is _vn, Expression is ie, Boolean is hi){
				if { !hi } then { return 0; }
				return scanSyncCbExpr(expr: ie, cls: cls, paramIdx: paramIdx, inLoop: inLoop, hasPostStmt: hasPostStmt, usesMem: usesMem, visited: visited);
			},
			Statement:Assign: local Function of Int(Expression is _tg, Expression is ve){
				return scanSyncCbExpr(expr: ve, cls: cls, paramIdx: paramIdx, inLoop: inLoop, hasPostStmt: hasPostStmt, usesMem: usesMem, visited: visited);
			},
			Statement:Return: local Function of Int(Expression is re, Boolean is hr){
				if { !hr } then { return 0; }
				return scanSyncCbExpr(expr: re, cls: cls, paramIdx: paramIdx, inLoop: inLoop, hasPostStmt: false, usesMem: usesMem, visited: visited);
			},
			Statement:Expr: local Function of Int(Expression is e){
				return scanSyncCbExpr(expr: e, cls: cls, paramIdx: paramIdx, inLoop: inLoop, hasPostStmt: hasPostStmt, usesMem: usesMem, visited: visited);
			},
			else: { 0 }
		]);
	}

	local Function of Int is scanSyncCbExpr(
		Expression is expr,
		ClassInfo is cls,
		Map of Int is paramIdx,
		Boolean is inLoop,
		Boolean is hasPostStmt,
		Boolean is usesMem,
		Map of Boolean is visited
	){
		return match(on: expr, when: [
			Expression:Call: local Function of Int(CallData is cd){
				local Int is mask: 0;
				# Direct invocation of callback parameter `fn(...)` inside a loop or holding raw Mem pointers across the call
				if { cd:isBareCall && paramIdx:has(key: cd:name) && (inLoop || (hasPostStmt && usesMem)) } then {
					mask: mask | bitFor(idx: paramIdx:get(key: cd:name, default: -1));
				}
				local Boolean is nextLoop: inLoop || isLoopHelperName(name: cd:name);
				# Forwarded callback parameter into another method on self or a field (e.g. Map:each -> table:each)
				local Member is subM: resolveForwardMethod(cls: cls, cd: cd);
				local Int is subMask: if({ subM:name != '' }, {
					syncReenterMaskFor(cls: tc:findClass(name: resolveForwardOwner(cls: cls, cd: cd)), m: subM, visited: visited)
				}, { 0 });
				times cd:args:length() { (Int is ai)
					local NamedArg is na: cd:args:get(index: ai);
					if { subMask != 0 } then {
						local Int is subPi: mapArgToParamIndex(m: subM, arg: na, posIdx: ai);
						if { (subMask & bitFor(idx: subPi)) != 0 } then {
							match na:value when [
								Expression:Ident: local Function(String is nm){
									if { paramIdx:has(key: nm) } then {
										mask: mask | bitFor(idx: paramIdx:get(key: nm, default: -1));
									}
								},
								else: {}
							]
						}
					}
					mask: mask | scanSyncCbExpr(expr: na:value, cls: cls, paramIdx: paramIdx, inLoop: nextLoop, hasPostStmt: hasPostStmt, usesMem: usesMem, visited: visited);
				}
				return mask;
			},
			Expression:AnonFn: local Function of Int(Type is _rt, [Parameter] is _ps, [Statement] is body){
				return scanSyncCbStmts(stmts: body, cls: cls, paramIdx: paramIdx, inLoop: inLoop, hasPostStmt: hasPostStmt, usesMem: usesMem, visited: visited);
			},
			else: { 0 }
		]);
	}

	local Function of String is resolveForwardOwner(ClassInfo is cls, CallData is cd){
		if { cd:isBareCall } then { return cls:name; }
		local String is fieldBase: '';
		match cd:target when [
			Expression:Ident: local Function(String is nm){
				if { nm == ':' } then {
					fieldBase: cls:name;
				} else {
					times cls:members:length() { (Int is mi)
						local Member is fm: cls:members:get(index: mi);
						if { fm:kind == MemberKind:FIELD && fm:name == nm } then {
							fieldBase: tc:semTypeFromAst(t: fm:memberType):baseName();
						}
					}
				}
			},
			else: {}
		]
		return fieldBase;
	}

	local Function of Member is resolveForwardMethod(ClassInfo is cls, CallData is cd){
		local String is owner: resolveForwardOwner(cls: cls, cd: cd);
		if { owner == '' } then { return Member(kind: MemberKind:METHOD); }
		return tc:lookupAnyMember(className: owner, methodName: cd:name);
	}

	## Computes the mutated-parameter bitmask for [m] (memoized per checker thread).
	Function of Int is mutatedParamMaskFor(ClassInfo is cls, Member is m){
		if { m:kind != MemberKind:METHOD || m:params:length() == 0 } then { return 0; }
		if { m:cachedMutParamMask >= 0 } then { return m:cachedMutParamMask; }
		if { m:body:length() == 0 } then { return 0; }
		local String is mKey: methodCacheKey(cls: cls, m: m);
		if { mutParamCache:has(key: mKey) } then { return mutParamCache:get(key: mKey, default: 0); }
		local Map of Int is paramIdx: Map();
		local Map of SemType is paramSems: Map();
		times m:params:length() { (Int is pi)
			local Parameter is p: m:params:get(index: pi);
			local SemType is ps: tc:semTypeFromAst(t: p:paramType);
			if { !ps:isReadOnly() && !ps:isPrimitive() && !ps:isFunction() } then {
				paramIdx:set(key: p:name, value: pi);
				paramSems:set(key: p:name, value: ps);
			}
		}
		local Int is mask: 0;
		if { paramIdx:keys():length() > 0 } then {
			mask: scanMutParamStmts(stmts: m:body, paramIdx: paramIdx, paramSems: paramSems);
		}
		mutParamCache:set(key: mKey, value: mask);
		return mask;
	}

	local Function of Int is scanMutParamStmts([Statement] is stmts, Map of Int is paramIdx, Map of SemType is paramSems){
		local Int is mask: 0;
		times stmts:length() { (Int is i)
			mask: mask | scanMutParamStmt(stmt: stmts:get(index: i), paramIdx: paramIdx, paramSems: paramSems);
		}
		return mask;
	}

	local Function of Int is scanMutParamStmt(Statement is stmt, Map of Int is paramIdx, Map of SemType is paramSems){
		return match(on: stmt, when: [
			Statement:Assign: local Function of Int(Expression is tg, Expression is ve){
				local Int is m: scanMutParamExpr(expr: ve, paramIdx: paramIdx, paramSems: paramSems);
				local String is r: rootIdentName(expr: tg);
				if { r != '' && paramIdx:has(key: r) } then {
					match tg when [
						Expression:FieldAccess: local Function(Expression is _t, String is _f){
							m: m | bitFor(idx: paramIdx:get(key: r, default: -1));
						},
						Expression:Index: local Function(Expression is _t, Expression is _i){
							m: m | bitFor(idx: paramIdx:get(key: r, default: -1));
						},
						Expression:Path: local Function([String] is segs){
							if { segs:length() >= 2 } then {
								m: m | bitFor(idx: paramIdx:get(key: r, default: -1));
							}
						},
						else: {}
					]
				}
				return m;
			},
			Statement:VarDecl: local Function of Int([String] is _m, Type is _t, String is _vn, Expression is ie, Boolean is hi){
				return if({ hi }, { scanMutParamExpr(expr: ie, paramIdx: paramIdx, paramSems: paramSems) }, { 0 });
			},
			Statement:Return: local Function of Int(Expression is re, Boolean is hr){
				return if({ hr }, { scanMutParamExpr(expr: re, paramIdx: paramIdx, paramSems: paramSems) }, { 0 });
			},
			Statement:Expr: local Function of Int(Expression is e){
				return scanMutParamExpr(expr: e, paramIdx: paramIdx, paramSems: paramSems);
			},
			else: { 0 }
		]);
	}

	local Function of Int is scanMutParamExpr(Expression is expr, Map of Int is paramIdx, Map of SemType is paramSems){
		return match(on: expr, when: [
			Expression:Call: local Function of Int(CallData is cd){
				local Int is mask: 0;
				if { !cd:isBareCall } then {
					local String is r: rootIdentName(expr: cd:target);
					if { r != '' && paramIdx:has(key: r) } then {
						local SemType is pSem: paramSems:get(key: r, default: SemTypes:EMPTY);
						local String is pBase: pSem:baseName();
						if { pBase != '' && tc:isRegisteredClassName(name: pBase) } then {
							local Member is cm: tc:lookupAnyMember(className: pBase, methodName: cd:name);
							if { cm:kind == MemberKind:METHOD && !tc:isMethodReadOnly(className: pBase, method: cm) } then {
								mask: mask | bitFor(idx: paramIdx:get(key: r, default: -1));
							}
						}
					}
					mask: mask | scanMutParamExpr(expr: cd:target, paramIdx: paramIdx, paramSems: paramSems);
				}
				times cd:args:length() { (Int is ai)
					mask: mask | scanMutParamExpr(expr: cd:args:get(index: ai):value, paramIdx: paramIdx, paramSems: paramSems);
				}
				return mask;
			},
			Expression:AnonFn: local Function of Int(Type is _rt, [Parameter] is _ps, [Statement] is body){
				return scanMutParamStmts(stmts: body, paramIdx: paramIdx, paramSems: paramSems);
			},
			else: { 0 }
		]);
	}

	## Computes the escaping-parameter bitmask for [m] (bit `pi` = 1 if param `pi` may escape; memoized per checker thread).
	Function of Int is escapingParamMaskFor(ClassInfo is cls, Member is m){
		if { m:kind != MemberKind:METHOD || m:params:length() == 0 } then { return 0; }
		if { m:cachedEscapeParamMask >= 0 } then { return m:cachedEscapeParamMask; }
		if { m:body:length() == 0 } then {
			# Abstract / bodyless methods conservatively escape all params.
			local Int is allBits: 0;
			times m:params:length() { (Int is pi) allBits: allBits | bitFor(idx: pi); }
			return allBits;
		}
		local String is eKey: methodCacheKey(cls: cls, m: m);
		if { escapeParamCache:has(key: eKey) } then { return escapeParamCache:get(key: eKey, default: 0); }
		local Map of Boolean is selfFields: Map();
		collectSelfFields(cls: cls, out: selfFields, visited: Map());
		local Int is mask: 0;
		times m:params:length() { (Int is pi)
			local Parameter is p: m:params:get(index: pi);
			local Map of Int is tracked: Map();
			tracked:set(key: p:name, value: 1);
			if { stmtsEscapeTracked(stmts: m:body, tracked: tracked, selfFields: selfFields) } then {
				mask: mask | bitFor(idx: pi);
			}
		}
		escapeParamCache:set(key: eKey, value: mask);
		return mask;
	}

	local Function is collectSelfFields(ClassInfo is cls, Map of Boolean is out, Map of Boolean is visited){
		if { cls:name == '' || visited:has(key: cls:name) } then { return; }
		visited:set(key: cls:name, value: true);
		times cls:members:length() { (Int is mi)
			local Member is m: cls:members:get(index: mi);
			if { m:kind == MemberKind:FIELD } then { out:set(key: m:name, value: true); }
		}
		times cls:baseClasses:length() { (Int is bi)
			local ClassInfo is bCls: tc:findClass(name: cls:baseClasses:get(index: bi));
			if { bCls:name != '' } then { collectSelfFields(cls: bCls, out: out, visited: visited); }
		}
	}

	local Function of Boolean is exprRefsTracked(Expression is expr, Map of Int is tracked){
		return match(on: expr, when: [
			Expression:Ident: local Function of Boolean(String is nm){ return tracked:has(key: nm); },
			Expression:FieldAccess: local Function of Boolean(Expression is t, String is _f){ return exprRefsTracked(expr: t, tracked: tracked); },
			Expression:Index: local Function of Boolean(Expression is t, Expression is _i){ return exprRefsTracked(expr: t, tracked: tracked); },
			Expression:Cast: local Function of Boolean(Expression is t, String is _ty, [Expression] is _a){ return exprRefsTracked(expr: t, tracked: tracked); },
			Expression:Path: local Function of Boolean([String] is segs){ return segs:length() > 0 && tracked:has(key: segs:get(index: 0)); },
			Expression:ArrayLit: local Function of Boolean([Expression] is items){
				local Boolean is hit: false;
				times items:length() { (Int is i) if { !hit && exprRefsTracked(expr: items:get(index: i), tracked: tracked) } then { hit: true; } }
				return hit;
			},
			Expression:MapLit: local Function of Boolean([Expression] is ks, [Expression] is vs){
				local Boolean is hit: false;
				times ks:length() { (Int is i) if { !hit && exprRefsTracked(expr: ks:get(index: i), tracked: tracked) } then { hit: true; } }
				times vs:length() { (Int is i) if { !hit && exprRefsTracked(expr: vs:get(index: i), tracked: tracked) } then { hit: true; } }
				return hit;
			},
			Expression:AnonFn: local Function of Boolean(Type is _rt, [Parameter] is _ps, [Statement] is body){
				return stmtsRefTracked(stmts: body, tracked: tracked);
			},
			Expression:Call: local Function of Boolean(CallData is cd){
				if { !cd:isBareCall && exprRefsTracked(expr: cd:target, tracked: tracked) } then { return true; }
				local Boolean is hit: false;
				times cd:args:length() { (Int is ai)
					if { !hit && exprRefsTracked(expr: cd:args:get(index: ai):value, tracked: tracked) } then { hit: true; }
				}
				return hit;
			},
			else: { false }
		]);
	}

	local Function of Boolean is stmtsRefTracked([Statement] is stmts, Map of Int is tracked){
		local Boolean is hit: false;
		times stmts:length() { (Int is i)
			if { !hit } then {
				match stmts:get(index: i) when [
					Statement:VarDecl: local Function([String] is _m, Type is _t, String is _vn, Expression is ie, Boolean is hi){
						if { hi && exprRefsTracked(expr: ie, tracked: tracked) } then { hit: true; }
					},
					Statement:Assign: local Function(Expression is tg, Expression is ve){
						if { exprRefsTracked(expr: tg, tracked: tracked) || exprRefsTracked(expr: ve, tracked: tracked) } then { hit: true; }
					},
					Statement:Return: local Function(Expression is re, Boolean is hr){
						if { hr && exprRefsTracked(expr: re, tracked: tracked) } then { hit: true; }
					},
					Statement:Expr: local Function(Expression is e){
						if { exprRefsTracked(expr: e, tracked: tracked) } then { hit: true; }
					},
					else: {}
				]
			}
		}
		return hit;
	}

	local Function of Boolean is stmtsEscapeTracked([Statement] is stmts, Map of Int is tracked, Map of Boolean is selfFields){
		local Boolean is esc: false;
		times stmts:length() { (Int is i)
			if { !esc && stmtEscapesTracked(stmt: stmts:get(index: i), tracked: tracked, selfFields: selfFields) } then {
				esc: true;
			}
		}
		return esc;
	}

	local Function of Boolean is stmtEscapesTracked(Statement is stmt, Map of Int is tracked, Map of Boolean is selfFields){
		return match(on: stmt, when: [
			Statement:VarDecl: local Function of Boolean([String] is _m, Type is _t, String is vn, Expression is ie, Boolean is hi){
				if { hi && exprRefsTracked(expr: ie, tracked: tracked) } then {
					tracked:set(key: vn, value: 1);
				}
				return if({ hi }, { exprEscapesTracked(expr: ie, tracked: tracked, selfFields: selfFields) }, { false });
			},
			Statement:Assign: local Function of Boolean(Expression is tg, Expression is ve){
				if { exprEscapesTracked(expr: ve, tracked: tracked, selfFields: selfFields) } then { return true; }
				if { !exprRefsTracked(expr: ve, tracked: tracked) } then { return false; }
				return match(on: tg, when: [
					Expression:Ident: local Function of Boolean(String is nm){
						if { selfFields:has(key: nm) } then { return true; }
						tracked:set(key: nm, value: 1);
						return false;
					},
					else: { true }
				]);
			},
			Statement:Return: local Function of Boolean(Expression is re, Boolean is hr){
				return hr && (exprRefsTracked(expr: re, tracked: tracked) || exprEscapesTracked(expr: re, tracked: tracked, selfFields: selfFields));
			},
			Statement:Expr: local Function of Boolean(Expression is e){
				return exprEscapesTracked(expr: e, tracked: tracked, selfFields: selfFields);
			},
			else: { false }
		]);
	}

	local Function of Boolean is exprEscapesTracked(Expression is expr, Map of Int is tracked, Map of Boolean is selfFields){
		return match(on: expr, when: [
			Expression:Call: local Function of Boolean(CallData is cd){
				local Boolean is isCtrl: isLoopHelperName(name: cd:name) || cd:name == 'if' || cd:name == 'unless' || cd:name == 'match' || cd:name == 'try';
				local Boolean is esc: false;
				times cd:args:length() { (Int is ai)
					local Expression is av: cd:args:get(index: ai):value;
					if { !isCtrl && exprRefsTracked(expr: av, tracked: tracked) } then {
						esc: true;
					} else if { exprEscapesTracked(expr: av, tracked: tracked, selfFields: selfFields) } then {
						esc: true;
					}
				}
				return esc;
			},
			Expression:AnonFn: local Function of Boolean(Type is _rt, [Parameter] is _ps, [Statement] is body){
				return stmtsEscapeTracked(stmts: body, tracked: tracked, selfFields: selfFields);
			},
			Expression:AnonClass: local Function of Boolean(ClassInfo is _ac, [NamedArg] is inputArgs){
				local Boolean is esc: false;
				times inputArgs:length() { (Int is ai)
					if { !esc && exprRefsTracked(expr: inputArgs:get(index: ai):value, tracked: tracked) } then { esc: true; }
				}
				return esc;
			},
			Expression:FieldAccess: local Function of Boolean(Expression is t, String is _f){
				return exprEscapesTracked(expr: t, tracked: tracked, selfFields: selfFields);
			},
			Expression:Index: local Function of Boolean(Expression is t, Expression is idx){
				return exprEscapesTracked(expr: t, tracked: tracked, selfFields: selfFields)
					|| exprEscapesTracked(expr: idx, tracked: tracked, selfFields: selfFields);
			},
			Expression:Cast: local Function of Boolean(Expression is inner, String is _ty, [Expression] is _a){
				return exprEscapesTracked(expr: inner, tracked: tracked, selfFields: selfFields);
			},
			Expression:Binary: local Function of Boolean(String is _op, Expression is l, Expression is r){
				return exprEscapesTracked(expr: l, tracked: tracked, selfFields: selfFields)
					|| exprEscapesTracked(expr: r, tracked: tracked, selfFields: selfFields);
			},
			Expression:Unary: local Function of Boolean(String is _op, Expression is op){
				return exprEscapesTracked(expr: op, tracked: tracked, selfFields: selfFields);
			},
			Expression:ArrayLit: local Function of Boolean([Expression] is items){
				local Boolean is esc: false;
				times items:length() { (Int is i)
					if { !esc && exprEscapesTracked(expr: items:get(index: i), tracked: tracked, selfFields: selfFields) } then { esc: true; }
				}
				return esc;
			},
			Expression:MapLit: local Function of Boolean([Expression] is ks, [Expression] is vs){
				local Boolean is esc: false;
				times ks:length() { (Int is i)
					if { !esc && exprEscapesTracked(expr: ks:get(index: i), tracked: tracked, selfFields: selfFields) } then { esc: true; }
				}
				times vs:length() { (Int is i)
					if { !esc && exprEscapesTracked(expr: vs:get(index: i), tracked: tracked, selfFields: selfFields) } then { esc: true; }
				}
				return esc;
			},
			else: { false }
		]);
	}

	local Function of String is rootIdentName(Expression is expr){
		return match(on: expr, when: [
			Expression:Ident: local Function of String(String is nm){ return nm; },
			Expression:FieldAccess: local Function of String(Expression is t, String is _f){ return rootIdentName(expr: t); },
			Expression:Index: local Function of String(Expression is t, Expression is _i){ return rootIdentName(expr: t); },
			Expression:Path: local Function of String([String] is segs){ return if({ segs:length() > 0 }, { segs:get(index: 0) }, { '' }); },
			Expression:Cast: local Function of String(Expression is inner, String is _t, [Expression] is _a){ return rootIdentName(expr: inner); },
			else: { '' }
		]);
	}

	local Function of Int is mapArgToParamIndex(Member is m, NamedArg is arg, Int is posIdx){
		if { arg:name != '' } then {
			times m:params:length() { (Int is pi)
				if { m:params:get(index: pi):name == arg:name } then { return pi; }
			}
		}
		return posIdx;
	}

	local Function of String is assignTargetPath(Expression is expr){
		return match(on: expr, when: [
			Expression:Ident: local Function of String(String is nm){ return nm; },
			Expression:FieldAccess: local Function of String(Expression is t, String is fld){
				local String is base: assignTargetPath(expr: t);
				return if({ base != '' }, { "{{base}}.{{fld}}" }, { '' });
			},
			Expression:Index: local Function of String(Expression is t, Expression is _i){
				return assignTargetPath(expr: t);
			},
			Expression:Path: local Function of String([String] is segs){
				if { segs:length() == 0 } then { return ''; }
				local String is out: segs:get(index: 0);
				range 1 segs:length() { (Int is si)
					out: "{{out}}.{{segs:get(index: si)}}";
				}
				return out;
			},
			else: { '' }
		]);
	}

	local Function of Boolean is stmtsMutatePath([Statement] is stmts, String is targetPath, Map of Boolean is shadowed){
		local Boolean is hit: false;
		times stmts:length() { (Int is i)
			if { !hit } then {
				match stmts:get(index: i) when [
					Statement:VarDecl: local Function([String] is _m, Type is _t, String is vn, Expression is ie, Boolean is hi){
						if { hi && exprMutatesPath(expr: ie, targetPath: targetPath, shadowed: shadowed) } then { hit: true; }
						shadowed:set(key: vn, value: true);
					},
					Statement:Assign: local Function(Expression is tg, Expression is ve){
						local String is r: rootIdentName(expr: tg);
						if { r != '' && !shadowed:has(key: r) } then {
							local String is tgPath: assignTargetPath(expr: tg);
							if { pathsOverlap(a: tgPath, b: targetPath) } then { hit: true; }
						}
						if { !hit && exprMutatesPath(expr: ve, targetPath: targetPath, shadowed: shadowed) } then { hit: true; }
					},
					Statement:Return: local Function(Expression is re, Boolean is hr){
						if { hr && exprMutatesPath(expr: re, targetPath: targetPath, shadowed: shadowed) } then { hit: true; }
					},
					Statement:Expr: local Function(Expression is e){
						if { exprMutatesPath(expr: e, targetPath: targetPath, shadowed: shadowed) } then { hit: true; }
					},
					Statement:Forward: local Function([NamedArg] is fargs){
						times fargs:length() { (Int is fi)
							if { !hit && exprMutatesPath(expr: fargs:get(index: fi):value, targetPath: targetPath, shadowed: shadowed) } then { hit: true; }
						}
					},
					else: {}
				]
			}
		}
		return hit;
	}

	local Function of Boolean is exprMutatesPath(Expression is expr, String is targetPath, Map of Boolean is shadowed){
		return match(on: expr, when: [
			Expression:Call: local Function of Boolean(CallData is cd){
				if { !cd:isBareCall } then {
					local String is r: rootIdentName(expr: cd:target);
					if { r != '' && !shadowed:has(key: r) } then {
						local String is recvPath: extractMutablePath(expr: cd:target);
						if { pathsOverlap(a: recvPath, b: targetPath) } then {
							local SemType is tSem: cd:target:getSemType();
							local String is tBase: tSem:baseName();
							if { tBase != '' && tc:isRegisteredClassName(name: tBase) } then {
								local Member is cm: tc:lookupAnyMember(className: tBase, methodName: cd:name);
								if { cm:kind == MemberKind:METHOD && !tc:isMethodReadOnly(className: tBase, method: cm) } then {
									return true;
								}
							}
						}
					}
					if { exprMutatesPath(expr: cd:target, targetPath: targetPath, shadowed: shadowed) } then { return true; }
				}
				local Boolean is hit: false;
				times cd:args:length() { (Int is ai)
					if { !hit && exprMutatesPath(expr: cd:args:get(index: ai):value, targetPath: targetPath, shadowed: shadowed) } then {
						hit: true;
					}
				}
				return hit;
			},
			Expression:AnonFn: local Function of Boolean(Type is _rt, [Parameter] is ps, [Statement] is body){
				local Map of Boolean is innerSh: Map();
				shadowed:keys():each(action: local Function(String is k){ innerSh:set(key: k, value: true); });
				times ps:length() { (Int is pi) innerSh:set(key: ps:get(index: pi):name, value: true); }
				return stmtsMutatePath(stmts: body, targetPath: targetPath, shadowed: innerSh);
			},
			Expression:Binary: local Function of Boolean(String is _op, Expression is l, Expression is r){
				return exprMutatesPath(expr: l, targetPath: targetPath, shadowed: shadowed)
					|| exprMutatesPath(expr: r, targetPath: targetPath, shadowed: shadowed);
			},
			Expression:Unary: local Function of Boolean(String is _op, Expression is op){
				return exprMutatesPath(expr: op, targetPath: targetPath, shadowed: shadowed);
			},
			Expression:Cast: local Function of Boolean(Expression is inner, String is _t, [Expression] is _a){
				return exprMutatesPath(expr: inner, targetPath: targetPath, shadowed: shadowed);
			},
			Expression:FieldAccess: local Function of Boolean(Expression is t, String is _f){
				return exprMutatesPath(expr: t, targetPath: targetPath, shadowed: shadowed);
			},
			Expression:Index: local Function of Boolean(Expression is t, Expression is idx){
				return exprMutatesPath(expr: t, targetPath: targetPath, shadowed: shadowed)
					|| exprMutatesPath(expr: idx, targetPath: targetPath, shadowed: shadowed);
			},
			Expression:ArrayLit: local Function of Boolean([Expression] is items){
				local Boolean is hit: false;
				times items:length() { (Int is i)
					if { !hit && exprMutatesPath(expr: items:get(index: i), targetPath: targetPath, shadowed: shadowed) } then { hit: true; }
				}
				return hit;
			},
			Expression:MapLit: local Function of Boolean([Expression] is ks, [Expression] is vs){
				local Boolean is hit: false;
				times ks:length() { (Int is i) if { !hit && exprMutatesPath(expr: ks:get(index: i), targetPath: targetPath, shadowed: shadowed) } then { hit: true; } }
				times vs:length() { (Int is i) if { !hit && exprMutatesPath(expr: vs:get(index: i), targetPath: targetPath, shadowed: shadowed) } then { hit: true; } }
				return hit;
			},
			else: { false }
		]);
	}

	## Checks `Loops:each` (`each col { ... }`) for re-entrant mutation of [col] inside its body.
	Function is checkLoopsEachAliasing(CallData is call){
		if { call:args:length() != 2 } then { return; }
		local String is colPath: extractMutablePath(expr: call:args:get(index: 0):value);
		if { colPath == '' } then { return; }
		match call:args:get(index: 1):value when [
			Expression:AnonFn: local Function(Type is _rt, [Parameter] is ps, [Statement] is body){
				local Map of Boolean is sh: Map();
				times ps:length() { (Int is pi) sh:set(key: ps:get(index: pi):name, value: true); }
				if { stmtsMutatePath(stmts: body, targetPath: colPath, shadowed: sh) } then {
					tc:addError(
						line: tc:currentLine,
						msg: "Cannot mutate '{{colPath}}' inside an 'each' loop iterating over '{{colPath}}'; collect updates and apply them after the loop."
					);
				}
			},
			else: {}
		]
	}

	local Function of Boolean is callHasAnonFnArg(CallData is call){
		local Boolean is found: false;
		times call:args:length() { (Int is ai)
			if { !found } then {
				match call:args:get(index: ai):value when [
					Expression:AnonFn: local Function(Type is _rt, [Parameter] is _ps, [Statement] is _bd){ found: true; },
					else: {}
				]
			}
		}
		return found;
	}

	## Enforces sound ownership transfer when binding a mutable expression [rhs] into a permanent `<<T>>` slot.
	Function is checkReadOnlyBinding(Expression is rhs, SemType is rhsSem, String is targetDesc){
		if { rhsSem:isEmpty() || rhsSem:isReadOnly() || !isMutableRefSem(st: rhsSem) } then { return; }
		local Expression is cur: rhs;
		local Boolean is unwrapping: true;
		while { unwrapping } {
			unwrapping: false;
			match cur when [
				Expression:Cast: local Function(Expression is inner, String is _t, [Expression] is _a){
					cur: inner;
					unwrapping: true;
				},
				else: {}
			]
		}
		match cur when [
			Expression:Ident: local Function(String is nm){
				if { tc:localVars:has(key: nm) } then {
					tc:hThread:transferLocalVar(varName: nm, targetName: targetDesc);
				} else if { tc:fieldTypes:has(key: nm) } then {
					tc:addError(
						line: tc:currentLine,
						msg: "Cannot freeze mutable field '{{nm}}' into {{targetDesc}}; construct or clone a fresh value instead."
					);
				}
			},
			Expression:FieldAccess: local Function(Expression is tgt, String is _f){
				local String is r: rootIdentName(expr: tgt);
				if { r == ':' || r == 'self' || tc:localVars:has(key: r) || tc:fieldTypes:has(key: r) } then {
					tc:addError(
						line: tc:currentLine,
						msg: "Cannot freeze mutable field into {{targetDesc}}; construct or clone a fresh value instead."
					);
				}
			},
			Expression:Path: local Function([String] is segs){
				if { segs:length() >= 2 } then {
					local String is r: segs:get(index: 0);
					if { r == ':' || r == 'self' || tc:localVars:has(key: r) || tc:fieldTypes:has(key: r) } then {
						tc:addError(
							line: tc:currentLine,
							msg: "Cannot freeze mutable field into {{targetDesc}}; construct or clone a fresh value instead."
						);
					}
				}
			},
			else: {}
		]
	}

	local Function of Boolean is methodHasReadOnlyParam(Member is m){
		local Boolean is found: false;
		times m:params:length() { (Int is pi)
			if { !found && m:params:get(index: pi):paramType:isReadOnly() } then { found: true; }
		}
		return found;
	}

	local Function is checkSiblingCallbacksDoNotMutate(CallData is call, Int is skipIdx, String is bPath, String is method){
		if { bPath == '' } then { return; }
		times call:args:length() { (Int is cj)
			if { cj != skipIdx } then {
				match call:args:get(index: cj):value when [
					Expression:AnonFn: local Function(Type is _rt, [Parameter] is ps, [Statement] is body){
						local Map of Boolean is sh: Map();
						times ps:length() { (Int is pii) sh:set(key: ps:get(index: pii):name, value: true); }
						if { stmtsMutatePath(stmts: body, targetPath: bPath, shadowed: sh) } then {
							tc:addError(
								line: tc:currentLine,
								msg: "Cannot mutate '{{bPath}}' while it is borrowed read-only by '{{method}}()'."
							);
						}
					},
					else: {}
				]
			}
		}
	}

	local Function is checkReadOnlyCallArgs(CallData is call, ClassInfo is ownerCls, Member is m, String is method, [String] is argPaths){
		if { !methodHasReadOnlyParam(m: m) } then { return; }
		local Int is escMask: -1;
		times call:args:length() { (Int is ai)
			local NamedArg is na: call:args:get(index: ai);
			local Int is pi: mapArgToParamIndex(m: m, arg: na, posIdx: ai);
			if { pi >= 0 && pi < m:params:length() && m:params:get(index: pi):paramType:isReadOnly() } then {
				local SemType is aSem: na:value:getSemType();
				if { !aSem:isEmpty() && !aSem:isReadOnly() && isMutableRefSem(st: aSem) } then {
					if { escMask < 0 } then {
						escMask: escapingParamMaskFor(cls: ownerCls, m: m);
					}
					if { (escMask & bitFor(idx: pi)) != 0 } then {
						checkReadOnlyBinding(rhs: na:value, rhsSem: aSem, targetDesc: "escaping '<<T>>' parameter of '{{method}}()'");
					} else {
						checkSiblingCallbacksDoNotMutate(call: call, skipIdx: ai, bPath: argPaths:get(index: ai), method: method);
					}
				}
			}
		}
	}

	## Checks a method call for callback re-entrancy, overlapping mutable arguments, and `<<T>>` borrow/move soundness.
	Function is checkCallAliasing(CallData is call, SemType is targetSem, String is method){
		if { call:args:length() == 0 } then { return; }
		local String is recvBase: targetSem:unwrapReadOnly():baseName();
		if { recvBase == '' || !tc:isRegisteredClassName(name: recvBase) } then { return; }
		local String is recvPath: if({ call:isBareCall }, { '' }, { extractMutablePath(expr: call:target) });
		local Boolean is hasCbCheck: recvPath != '' && callHasAnonFnArg(call: call);
		local Boolean is hasRecvArgOverlap: false;
		local Boolean is hasArgPairOverlap: false;
		local Boolean is hasMutableArg: false;
		local [String] is argPaths: [];
		times call:args:length() { (Int is ai)
			local Expression is av: call:args:get(index: ai):value;
			local String is ap: extractMutablePath(expr: av);
			argPaths:push(item: ap);
			if { ap != '' } then {
				hasMutableArg: true;
				if { recvPath != '' && recvPath == ap } then { hasRecvArgOverlap: true; }
			} else {
				local SemType is avSem: av:getSemType();
				if { !avSem:isEmpty() && !avSem:isReadOnly() && isMutableRefSem(st: avSem) } then {
					hasMutableArg: true;
				}
			}
		}
		if { call:args:length() >= 2 } then {
			times call:args:length() { (Int is i)
				local String is piPath: argPaths:get(index: i);
				if { piPath != '' && !hasArgPairOverlap } then {
					range i + 1 call:args:length() { (Int is j)
						if { pathsOverlap(a: piPath, b: argPaths:get(index: j)) } then { hasArgPairOverlap: true; }
					}
				}
			}
		}
		if { !hasCbCheck && !hasRecvArgOverlap && !hasArgPairOverlap && !hasMutableArg } then { return; }
		local Member is m: tc:lookupAnyMember(className: recvBase, methodName: method);
		if { m:kind != MemberKind:METHOD || m:name == '' } then { return; }
		local ClassInfo is ownerCls: tc:findClass(name: recvBase);
		if { hasMutableArg } then {
			checkReadOnlyCallArgs(call: call, ownerCls: ownerCls, m: m, method: method, argPaths: argPaths);
		}
		# 1. Synchronous re-entrant callback check
		if { hasCbCheck } then {
			local Int is syncMask: syncReenterMaskFor(cls: ownerCls, m: m);
			if { syncMask != 0 } then {
				times call:args:length() { (Int is ai)
					local NamedArg is na: call:args:get(index: ai);
					local Int is pi: mapArgToParamIndex(m: m, arg: na, posIdx: ai);
					if { (syncMask & bitFor(idx: pi)) != 0 } then {
						match na:value when [
							Expression:AnonFn: local Function(Type is _rt, [Parameter] is ps, [Statement] is body){
								local Map of Boolean is sh: Map();
								times ps:length() { (Int is pii) sh:set(key: ps:get(index: pii):name, value: true); }
								if { stmtsMutatePath(stmts: body, targetPath: recvPath, shadowed: sh) } then {
									tc:addError(
										line: tc:currentLine,
										msg: "Cannot mutate '{{recvPath}}' inside a callback passed to '{{recvPath}}:{{method}}()'; collect updates and apply them after the call."
									);
								}
							},
							else: {}
						]
					}
				}
			}
		}
		# 2. Overlapping mutable receiver vs argument check (exact same object)
		if { hasRecvArgOverlap && !tc:isMethodReadOnly(className: recvBase, method: m) } then {
			times call:args:length() { (Int is ai)
				local String is argPath: argPaths:get(index: ai);
				if { argPath != '' && recvPath == argPath } then {
					tc:addError(
						line: tc:currentLine,
						msg: "Cannot pass mutable '{{argPath}}' to mutating method '{{recvPath}}:{{method}}()'; clone the argument first to avoid aliasing."
					);
				}
			}
		}
		# 3. Overlapping mutable argument vs argument check
		if { hasArgPairOverlap } then {
			local Int is mutMask: mutatedParamMaskFor(cls: ownerCls, m: m);
			if { mutMask != 0 } then {
				local [Int] is argPIdxs: [];
				times call:args:length() { (Int is ai)
					argPIdxs:push(item: mapArgToParamIndex(m: m, arg: call:args:get(index: ai), posIdx: ai));
				}
				times call:args:length() { (Int is i)
					local String is piPath: argPaths:get(index: i);
					if { piPath != '' } then {
						local Int is piBit: bitFor(idx: argPIdxs:get(index: i));
						range i + 1 call:args:length() { (Int is j)
							local String is pjPath: argPaths:get(index: j);
							local Int is pjBit: bitFor(idx: argPIdxs:get(index: j));
							if { ((mutMask & piBit) != 0 || (mutMask & pjBit) != 0) && pathsOverlap(a: piPath, b: pjPath) } then {
								tc:addError(
									line: tc:currentLine,
									msg: "Cannot pass mutable '{{piPath}}' to overlapping arguments in '{{method}}()'; clone one argument or make it read-only."
								);
							}
						}
					}
				}
			}
		}
	}
}
