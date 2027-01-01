#! Package base:compiler:checker
#! Verifies the flat C-ABI subset (`*:sysabi*` packages): extern declarations and
#! zero-ARC, foreign-thread-safe flat C callbacks.

Class is SysAbiChecker{
	replace [String] is namespace: ['base', 'compiler', 'checker'];

	merge [[String]] is using: [
		['base', 'compiler', 'ast', [Type, SemType, Expression, CallData, Statement, Parameter, Member, MemberKind, ClassInfo, NamedArg, Primitive]],
		['base', 'compiler', 'lexer', Keyword],
		['base', 'compiler', 'checker', TypeChecker],
		['base', 'compiler', 'checker', as SemTypes()]
	];

	TypeChecker is tc;

	replace Function is init(TypeChecker is tc){
		:tc: tc;
	}

	## True when [st] is a flat C-ABI scalar or `RawPtr` (and optionally `Void`).
	Function of Boolean is isFlatCAbiSem(SemType is st, Boolean is allowVoid: false){
		if { st:isEmpty() } then { return allowVoid; }
		if { st:isVoid() } then { return allowVoid; }
		if { st:isAny() || st:isFunction() || st:isUnion() || st:isReadOnly() || st:isQueue() || st:isLocked() } then {
			return false;
		}
		local Primitive is p: st:primitive();
		if { p == Primitive:NONE || p == Primitive:VOID } then {
			return false;
		}
		return true;
	}

	local Function of Boolean is isAllowedCallbackCall(CallData is cd){
		local String is nm: cd:name;
		if { nm == 'raiseError' || nm == 'try' } then { return false; }
		if { cd:bareProvider == 'Conditional' || cd:bareProvider == 'Loops' } then { return true; }
		if { nm == 'if' || nm == 'unless' || nm == 'match' || nm == 'while' || nm == 'until'
			|| nm == 'repeat' || nm == 'times' || nm == 'range' || nm == 'downto' || nm == 'rangeStep' } then {
			return true;
		}
		local SemType is tgtSem: cd:target:getSemType();
		if { tgtSem:isAtomic() } then { return true; }
		local String is tBase: tgtSem:baseName();
		if { tBase == 'Mem' || cd:bareProvider == 'Mem' } then {
			if { nm == 'strFromBytes' || nm == 'internStr' || nm == 'cstrToStr' || nm == 'typeNameOf' || nm == 'addrToObj' || nm == 'addrToObjOr' } then {
				return false;
			}
			return true;
		}
		if { tBase == 'DynLib' || tBase == 'base:sys:DynLib' || cd:bareProvider == 'DynLib' || cd:bareProvider == 'base:sys:DynLib' } then {
			return nm == 'callI64' || nm == 'callI32' || nm == 'callU32'
				|| nm == 'callI16' || nm == 'callU16'
				|| nm == 'callI8' || nm == 'callU8'
				|| nm == 'callF64' || nm == 'callF32'
				|| nm == 'callPtr' || nm == 'callVoid'
				|| nm == 'callVarI32' || nm == 'callVarI64' || nm == 'callVarVoid'
				|| nm == 'callSret' || nm == 'callStruct' || nm == 'byVal' || nm == 'structVal';
		}
		if { tBase == 'Syscall' || tBase == 'base:sys:Syscall' || cd:bareProvider == 'Syscall' || cd:bareProvider == 'base:sys:Syscall' } then {
			return nm == 'call5';
		}
		if { tBase != '' && tc:isRegisteredClassName(name: tBase) } then {
			local ClassInfo is tCls: tc:findClass(name: tBase);
			if { tCls:isSysAbi() } then { return true; }
		}
		if { cd:isBareCall && isFlatCAbiSem(st: SemTypes:named(name: nm), allowVoid: false) } then { return true; }
		return false;
	}

	local Function is checkFlatCallbackExpr(Expression is expr, String is methodName, Int is line){
		match expr when [
			Expression:StringLit: local Function(String is _s){
				tc:addError(line: line, msg: "sysabi callback '{{methodName}}' cannot allocate String literals; use flat scalars or RawPtr buffers.");
			},
			Expression:ArrayLit: local Function([Expression] is _items){
				tc:addError(line: line, msg: "sysabi callback '{{methodName}}' cannot allocate Array/List literals.");
			},
			Expression:MapLit: local Function([Expression] is _ks, [Expression] is _vs){
				tc:addError(line: line, msg: "sysabi callback '{{methodName}}' cannot allocate Map literals.");
			},
			Expression:AnonClass: local Function(ClassInfo is _c, [NamedArg] is _a){
				tc:addError(line: line, msg: "sysabi callback '{{methodName}}' cannot instantiate anonymous classes.");
			},
			Expression:Binary: local Function(String is _op, Expression is l, Expression is r){
				checkFlatCallbackExpr(expr: l, methodName: methodName, line: line);
				checkFlatCallbackExpr(expr: r, methodName: methodName, line: line);
			},
			Expression:Unary: local Function(String is _op, Expression is o){
				checkFlatCallbackExpr(expr: o, methodName: methodName, line: line);
			},
			Expression:Cast: local Function(Expression is t, String is _ty){
				checkFlatCallbackExpr(expr: t, methodName: methodName, line: line);
			},
			Expression:Call: local Function(CallData is cd){
				if { !isAllowedCallbackCall(cd: cd) } then {
					tc:addError(line: line, msg: "sysabi callback '{{methodName}}' cannot call non-flat method '{{cd:name}}'; only flat C-ABI, Mem, atomic, and inline control-flow calls are permitted.");
				}
				if { !cd:isBareCall } then {
					checkFlatCallbackExpr(expr: cd:target, methodName: methodName, line: line);
				}
				local Boolean is isInlineCf: cd:bareProvider == 'Conditional' || cd:bareProvider == 'Loops'
					|| cd:name == 'if' || cd:name == 'unless' || cd:name == 'match'
					|| cd:name == 'while' || cd:name == 'until' || cd:name == 'repeat'
					|| cd:name == 'times' || cd:name == 'range' || cd:name == 'downto' || cd:name == 'rangeStep';
				times cd:args:length() { (Int is ai)
					local Expression is av: cd:args:get(index: ai):value;
					if { isInlineCf } then {
						match av when [
							Expression:AnonFn: local Function(Type is _rt, [Parameter] is _ps, [Statement] is bd){
								checkFlatCallbackStmts(stmts: bd, methodName: methodName);
							}
						] default {
							checkFlatCallbackExpr(expr: av, methodName: methodName, line: line);
						}
					} else {
						checkFlatCallbackExpr(expr: av, methodName: methodName, line: line);
					}
				}
			},
			Expression:AnonFn: local Function(Type is _rt, [Parameter] is _ps, [Statement] is _bd){
				tc:addError(line: line, msg: "sysabi callback '{{methodName}}' cannot allocate closures.");
			},
			Expression:Ident: local Function(String is id){
				local SemType is sem: expr:getSemType();
				if { !sem:isEmpty() && !sem:isAtomic() && !isFlatCAbiSem(st: sem, allowVoid: true) && !tc:isRegisteredClassName(name: id) } then {
					tc:addError(line: line, msg: "sysabi callback '{{methodName}}' cannot read non-flat value '{{id}}' ('{{sem:toDisplayString()}}').");
				}
			},
			Expression:Path: local Function([String] is _segs){
				local SemType is sem: expr:getSemType();
				if { !sem:isEmpty() && !sem:isAtomic() && !isFlatCAbiSem(st: sem, allowVoid: true) } then {
					tc:addError(line: line, msg: "sysabi callback '{{methodName}}' cannot access non-flat path ('{{sem:toDisplayString()}}').");
				}
			},
			Expression:FieldAccess: local Function(Expression is tgt, String is _fn){
				checkFlatCallbackExpr(expr: tgt, methodName: methodName, line: line);
				local SemType is sem: expr:getSemType();
				if { !sem:isEmpty() && !sem:isAtomic() && !isFlatCAbiSem(st: sem, allowVoid: true) } then {
					tc:addError(line: line, msg: "sysabi callback '{{methodName}}' cannot access non-flat field ('{{sem:toDisplayString()}}').");
				}
			},
			Expression:Index: local Function(Expression is tgt, Expression is idx){
				checkFlatCallbackExpr(expr: tgt, methodName: methodName, line: line);
				checkFlatCallbackExpr(expr: idx, methodName: methodName, line: line);
				tc:addError(line: line, msg: "sysabi callback '{{methodName}}' cannot use heap container indexing; use Mem:load*/store* on RawPtr.");
			},
			else: {}
		]
	}

	local Function is checkFlatCallbackStmts([Statement] is stmts, String is methodName){
		times stmts:length() { (Int is si)
			local Statement is st: stmts:get(index: si);
			match st when [
				Statement:VarDecl: local Function([String] is _m, Type is vt, String is vn, Expression is initE, Boolean is hasInit){
					local SemType is vSem: tc:semTypeFromAst(t: vt);
					if { !vSem:isEmpty() && !vSem:isAtomic() && !isFlatCAbiSem(st: vSem, allowVoid: false) } then {
						tc:addError(line: st:line, msg: "sysabi callback '{{methodName}}' local '{{vn}}' must be a flat scalar, RawPtr, or atomic scalar, found '{{vSem:toDisplayString()}}'.");
					}
					if { hasInit } then {
						checkFlatCallbackExpr(expr: initE, methodName: methodName, line: st:line);
					}
				},
				Statement:Assign: local Function(Expression is tgt, Expression is valE){
					checkFlatCallbackExpr(expr: tgt, methodName: methodName, line: st:line);
					checkFlatCallbackExpr(expr: valE, methodName: methodName, line: st:line);
				},
				Statement:Return: local Function(Expression is retE, Boolean is hasRet){
					if { hasRet } then {
						checkFlatCallbackExpr(expr: retE, methodName: methodName, line: st:line);
					}
				},
				Statement:Expr: local Function(Expression is e){
					checkFlatCallbackExpr(expr: e, methodName: methodName, line: st:line);
				},
				else: {
					tc:addError(line: st:line, msg: "sysabi callback '{{methodName}}' contains a statement form not permitted in flat C callbacks.");
				}
			]
		}
	}

	## Validates all `held` extern declarations and flat/managed C callbacks on a `sysabi` class.
	Function is checkSysAbiClass(ClassInfo is cls){
		if { !cls:isSysAbi() || cls:declKind == 'Interface' } then { return; }
		local Boolean is managed: cls:hasManagedCallbacks();
		times cls:members:length() { (Int is mi)
			local Member is m: cls:members:get(index: mi);
			if { m:kind == MemberKind:METHOD && m:hasModifier(kw: Keyword:HELD) } then {
				local SemType is retSem: tc:semReturnTypeFromAst(t: m:memberType);
				if { !isFlatCAbiSem(st: retSem, allowVoid: true) } then {
					tc:addError(line: m:line, msg: "sysabi function '{{cls:name}}:{{m:name}}' return type '{{retSem:toDisplayString()}}' must be a flat C-ABI scalar, RawPtr, or Void.");
				}
				local Boolean is hasBody: !m:isAbstract;
				times m:params:length() { (Int is pi)
					local Parameter is p: m:params:get(index: pi);
					if { p:isVariadic } then {
						if { hasBody } then {
							tc:addError(line: m:line, msg: "sysabi callback '{{cls:name}}:{{m:name}}' cannot be variadic.");
						}
					} else {
						local SemType is pSem: tc:semTypeFromAst(t: p:paramType);
						if { !isFlatCAbiSem(st: pSem, allowVoid: false) } then {
							tc:addError(line: m:line, msg: "sysabi function '{{cls:name}}:{{m:name}}' parameter '{{p:name}}' type '{{pSem:toDisplayString()}}' must be a flat C-ABI scalar or RawPtr.");
						}
					}
				}
				if { hasBody && !managed } then {
					checkFlatCallbackStmts(stmts: m:body, methodName: "{{cls:name}}:{{m:name}}");
				}
			}
		}
	}
}
