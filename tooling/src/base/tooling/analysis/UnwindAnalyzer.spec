#! Package base:tooling:analysis
#! Lightweight AST-level transitive SpecError[E] unwind-surface analyzer shared by
#! `speclint` (`UnwindGuardMismatchRule`) and `speclsp` (`SpecLanguageService` hover).

Class is UnwindSurface{
	replace [String] is namespace: ['base', 'tooling', 'analysis'];

	[String] is kinds: [];
	Boolean is hasUnknown: false;

	## Formats the unwind surface for hover/diagnostic display, or `''` when never unwinding.
	Function of String is formatDisplay(){
		if { kinds:length() == 0 && !hasUnknown } then { return ''; }
		local Array of String is parts: Array();
		each kinds { (String is k) parts:add(item: k); }
		if { hasUnknown } then {
			parts:add(item: 'dynamic');
		}
		return parts:join(separator: ', ');
	}
}

Class is UnwindAnalyzer{
	replace [String] is namespace: ['base', 'tooling', 'analysis'];

	merge [[String]] is using: [
		['base', 'compiler', 'ast', [ClassInfo, Member, MemberKind, Statement, Expression, CallData, NamedArg]],
		['base', 'struct', Map],
		['base', 'tooling', 'analysis', [WorkspaceIndex, UnwindSurface]]
	];

	## Computes the transitive unwind surface for method [m] on [cls] using [index].
	Function of UnwindSurface is analyzeMethod(ClassInfo is cls, Member is m, WorkspaceIndex is index){
		local UnwindSurface is out: ();
		local Map of Boolean is seenMethods: Map();
		seenMethods:set(key: "{{cls:name}}:{{m:name}}", value: true);
		local Map of Boolean is seenKinds: Map();
		scanStmts(stmts: m:body, owner: cls, index: index, seenMethods: seenMethods, seenKinds: seenKinds, out: out);
		return out;
	}

	## Computes the transitive unwind surface for a statement block [stmts] inside [owner].
	Function of UnwindSurface is analyzeBlock(ClassInfo is owner, [Statement] is stmts, WorkspaceIndex is index){
		local UnwindSurface is out: ();
		local Map of Boolean is seenMethods: Map();
		local Map of Boolean is seenKinds: Map();
		scanStmts(stmts: stmts, owner: owner, index: index, seenMethods: seenMethods, seenKinds: seenKinds, out: out);
		return out;
	}

	local Function is addKindSorted(UnwindSurface is out, Map of Boolean is seenKinds, String is kind){
		if { kind == '' || seenKinds:has(key: kind) } then { return; }
		seenKinds:set(key: kind, value: true);
		out:kinds:push(item: kind);
		local Int is i: out:kinds:length() - 1;
		while { i > 0 } {
			local String is a: out:kinds:get(index: i - 1);
			local String is b: out:kinds:get(index: i);
			if { a > b } then {
				out:kinds:set(index: i - 1, item: b);
				out:kinds:set(index: i, item: a);
				i--;
			} else {
				i: 0;
			}
		}
	}

	local Function is scanStmts(
		[Statement] is stmts,
		ClassInfo is owner,
		WorkspaceIndex is index,
		Map of Boolean is seenMethods,
		Map of Boolean is seenKinds,
		UnwindSurface is out
	){
		each stmts { (Statement is st)
			match st when [
				Statement:VarDecl: local Function([String] is _m, Type is _t, String is _n, Expression is initExpr, Boolean is hasInit){
					if { hasInit } then {
						scanExpr(expr: initExpr, owner: owner, index: index, seenMethods: seenMethods, seenKinds: seenKinds, out: out);
					}
				},
				Statement:Assign: local Function(Expression is target, Expression is val){
					scanExpr(expr: target, owner: owner, index: index, seenMethods: seenMethods, seenKinds: seenKinds, out: out);
					scanExpr(expr: val, owner: owner, index: index, seenMethods: seenMethods, seenKinds: seenKinds, out: out);
				},
				Statement:Return: local Function(Expression is val, Boolean is hasVal){
					if { hasVal } then {
						scanExpr(expr: val, owner: owner, index: index, seenMethods: seenMethods, seenKinds: seenKinds, out: out);
					}
				},
				Statement:Expr: local Function(Expression is e){
					scanExpr(expr: e, owner: owner, index: index, seenMethods: seenMethods, seenKinds: seenKinds, out: out);
				}
			] default {}
		}
	}

	local Function of String is extractSpecErrorKindFromExpr(Expression is expr){
		return match(on: expr, when: [
			Expression:Call: local Function of String(CallData is call){
				if { call:name == 'init' || call:name == 'SpecError' } then {
					local String is kindArg: '';
					each call:args { (NamedArg is na)
						if { na:name == 'kind' || (na:name == '' && kindArg == '') } then {
							match na:value when [
								Expression:Path: local Function([String] is segs){
									if { segs:length() >= 2 } then {
										kindArg: segs:get(index: segs:length() - 2);
									}
								},
								Expression:FieldAccess: local Function(Expression is tgt, String is _f){
									match tgt when [
										Expression:Ident: local Function(String is id){ kindArg: id; }
									] default {}
								}
							] default {}
						}
					}
					return kindArg;
				}
				return '';
			},
			else: { '' }
		]);
	}

	local Function of Boolean is isInlineControlFlowName(String is nm){
		return nm == 'if' || nm == 'unless' || nm == 'match' || nm == 'while'
			|| nm == 'each' || nm == 'times' || nm == 'range' || nm == 'repeat'
			|| nm == 'until' || nm == 'downto' || nm == 'rangeStep' || nm == 'forever';
	}

	local Function is scanCall(
		CallData is call,
		ClassInfo is owner,
		WorkspaceIndex is index,
		Map of Boolean is seenMethods,
		Map of Boolean is seenKinds,
		UnwindSurface is out
	){
		local String is nm: call:name;
		if { nm == 'callCatching' } then { return; }
		if { nm == 'try' } then {
			if { call:args:length() >= 2 } then {
				scanExpr(expr: call:args:get(index: 1):value, owner: owner, index: index, seenMethods: seenMethods, seenKinds: seenKinds, out: out);
			}
			return;
		}
		if { nm == 'raiseError' } then {
			local String is ek: if({ call:args:length() > 0 }, { extractSpecErrorKindFromExpr(expr: call:args:get(index: 0):value) }, { '' });
			if { ek != '' } then {
				addKindSorted(out: out, seenKinds: seenKinds, kind: ek);
			} else {
				out:hasUnknown: true;
			}
			return;
		}
		if { nm == 'raisePendingError' || nm == 'raisePendingErrorAddr' } then {
			out:hasUnknown: true;
			return;
		}
		scanExpr(expr: call:target, owner: owner, index: index, seenMethods: seenMethods, seenKinds: seenKinds, out: out);
		each call:args { (NamedArg is na)
			scanExpr(expr: na:value, owner: owner, index: index, seenMethods: seenMethods, seenKinds: seenKinds, out: out);
		}
		if { isInlineControlFlowName(nm: nm) } then { return; }
		# Follow direct same-class or known-class method calls in WorkspaceIndex.
		local ClassInfo is targetCls: resolveCallTargetClass(call: call, owner: owner, index: index);
		if { targetCls:name == '' || targetCls:declKind == 'Interface' } then {
			out:hasUnknown: true;
			return;
		}
		local String is mKey: "{{targetCls:fullQualifiedName()}}:{{nm}}";
		if { seenMethods:has(key: mKey) } then { return; }
		seenMethods:set(key: mKey, value: true);
		local Boolean is foundBody: false;
		each targetCls:members { (Member is tm)
			if { tm:kind == MemberKind:METHOD && tm:name == nm && tm:body:length() > 0 } then {
				foundBody: true;
				scanStmts(stmts: tm:body, owner: targetCls, index: index, seenMethods: seenMethods, seenKinds: seenKinds, out: out);
			}
		}
		if { !foundBody } then {
			out:hasUnknown: true;
		}
	}

	local Function of ClassInfo is resolveCallTargetClass(CallData is call, ClassInfo is owner, WorkspaceIndex is index){
		if { call:isBareCall } then { return owner; }
		return match(on: call:target, when: [
			Expression:Ident: local Function of ClassInfo(String is id){
				if { id == ':' || id == 'self' } then { return owner; }
				return index:findClass(name: id);
			},
			else: { ClassInfo:EMPTY }
		]);
	}

	local Function is scanExpr(
		Expression is expr,
		ClassInfo is owner,
		WorkspaceIndex is index,
		Map of Boolean is seenMethods,
		Map of Boolean is seenKinds,
		UnwindSurface is out
	){
		match expr when [
			Expression:Call: local Function(CallData is call){
				scanCall(call: call, owner: owner, index: index, seenMethods: seenMethods, seenKinds: seenKinds, out: out);
			},
			Expression:Binary: local Function(String is _op, Expression is l, Expression is r){
				scanExpr(expr: l, owner: owner, index: index, seenMethods: seenMethods, seenKinds: seenKinds, out: out);
				scanExpr(expr: r, owner: owner, index: index, seenMethods: seenMethods, seenKinds: seenKinds, out: out);
			},
			Expression:Unary: local Function(String is _op, Expression is operand){
				scanExpr(expr: operand, owner: owner, index: index, seenMethods: seenMethods, seenKinds: seenKinds, out: out);
			},
			Expression:AnonFn: local Function(Type is _rt, [Parameter] is _ps, [Statement] is body){
				scanStmts(stmts: body, owner: owner, index: index, seenMethods: seenMethods, seenKinds: seenKinds, out: out);
			},
			Expression:ArrayLit: local Function([Expression] is items){
				each items { (Expression is it)
					scanExpr(expr: it, owner: owner, index: index, seenMethods: seenMethods, seenKinds: seenKinds, out: out);
				}
			},
			Expression:MapLit: local Function([Expression] is ks, [Expression] is vs){
				each ks { (Expression is k) scanExpr(expr: k, owner: owner, index: index, seenMethods: seenMethods, seenKinds: seenKinds, out: out); }
				each vs { (Expression is v) scanExpr(expr: v, owner: owner, index: index, seenMethods: seenMethods, seenKinds: seenKinds, out: out); }
			},
			Expression:FieldAccess: local Function(Expression is tgt, String is _f){
				scanExpr(expr: tgt, owner: owner, index: index, seenMethods: seenMethods, seenKinds: seenKinds, out: out);
			},
			Expression:Index: local Function(Expression is tgt, Expression is idx){
				scanExpr(expr: tgt, owner: owner, index: index, seenMethods: seenMethods, seenKinds: seenKinds, out: out);
				scanExpr(expr: idx, owner: owner, index: index, seenMethods: seenMethods, seenKinds: seenKinds, out: out);
			},
			Expression:Cast: local Function(Expression is inner, String is _t, [Expression] is args){
				scanExpr(expr: inner, owner: owner, index: index, seenMethods: seenMethods, seenKinds: seenKinds, out: out);
				each args { (Expression is a) scanExpr(expr: a, owner: owner, index: index, seenMethods: seenMethods, seenKinds: seenKinds, out: out); }
			}
		] default {}
	}
}
