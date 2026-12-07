#! Package base:tooling:lint:rules
#! Warns when a local raw allocation (`Mem:alloc` / `Mem:calloc`) is not freed via `defer` or before early returns.

Class of LintRule is MissingDeferFreeRule{
	replace [String] is namespace: ['base', 'tooling', 'lint', 'rules'];

	merge [[String]] is using: [
		['base', 'tooling', 'lint', LintRule]
	];

	replace Function of String is id(){
		return 'missing-defer-free';
	}

	replace Function of String is description(){
		return "Warns when 'Mem:alloc'/'Mem:calloc' is assigned to a local without a 'defer' 'Mem:free' or matching free.";
	}

	replace Function of Boolean is isWarning(){
		return true;
	}

	local Function of Boolean is isMemAllocCall(Expression is expr){
		local Boolean is ok: false;
		match(on: expr, when: [
			Expression:Call: local Function(CallData is cd){
				if { !cd:isBareCall && (cd:name == 'alloc' || cd:name == 'calloc') } then {
					match(on: cd:target, when: [
						Expression:Ident: local Function(String is t){
							if { t == 'Mem' } then { ok: true; }
						}
					], default: {});
				}
			}
		], default: {});
		return ok;
	}

	local Function of Boolean is exprMentions(Expression is expr, String is name){
		local Boolean is found: false;
		match(on: expr, when: [
			Expression:Ident: local Function(String is n){
				if { n == name } then { found: true; }
			},
			Expression:Call: local Function(CallData is cd){
				if { exprMentions(expr: cd:target, name: name) } then { found: true; }
				local Int is ai: 0;
				while { !found && ai < cd:args:length() } {
					if { exprMentions(expr: cd:args:get(index: ai):value, name: name) } then { found: true; }
					ai++;
				}
			},
			Expression:AnonFn: local Function(Type is _rt, [Parameter] is _ps, [Statement] is body){
				local Int is si: 0;
				while { !found && si < body:length() } {
					if { stmtMentions(stmt: body:get(index: si), name: name) } then { found: true; }
					si++;
				}
			},
			Expression:Binary: local Function(String is _op, Expression is l, Expression is r){
				found: exprMentions(expr: l, name: name) || exprMentions(expr: r, name: name);
			},
			Expression:Unary: local Function(String is _op, Expression is op){
				found: exprMentions(expr: op, name: name);
			}
		], default: {});
		return found;
	}

	local Function of Boolean is stmtMentions(Statement is stmt, String is name){
		local Boolean is found: false;
		match(on: stmt, when: [
			Statement:Expr: local Function(Expression is e){ found: exprMentions(expr: e, name: name); },
			Statement:VarDecl: local Function([String] is _m, Type is _t, String is _vn, Expression is initExpr, Boolean is hasInit){
				if { hasInit } then { found: exprMentions(expr: initExpr, name: name); }
			},
			Statement:Assign: local Function(Expression is _t, Expression is v){ found: exprMentions(expr: v, name: name); },
			Statement:Return: local Function(Expression is e, Boolean is hasE){
				if { hasE } then { found: exprMentions(expr: e, name: name); }
			}
		], default: {});
		return found;
	}

	local Function of Boolean is exprHasMemFree(Expression is expr){
		local Boolean is found: false;
		match(on: expr, when: [
			Expression:Call: local Function(CallData is cd){
				if { !cd:isBareCall && cd:name == 'free' } then {
					match(on: cd:target, when: [
						Expression:Ident: local Function(String is t){
							if { t == 'Mem' } then { found: true; }
						}
					], default: {});
				}
				local Int is ai: 0;
				while { !found && ai < cd:args:length() } {
					if { exprHasMemFree(expr: cd:args:get(index: ai):value) } then { found: true; }
					ai++;
				}
			},
			Expression:AnonFn: local Function(Type is _rt, [Parameter] is _ps, [Statement] is body){
				local Int is si: 0;
				while { !found && si < body:length() } {
					if { stmtHasMemFree(stmt: body:get(index: si)) } then { found: true; }
					si++;
				}
			}
		], default: {});
		return found;
	}

	local Function of Boolean is stmtHasMemFree(Statement is stmt){
		local Boolean is found: false;
		match(on: stmt, when: [
			Statement:Expr: local Function(Expression is e){ found: exprHasMemFree(expr: e); }
		], default: {});
		return found;
	}

	local Function of Boolean is isDeferFree(Statement is stmt, String is varName){
		local Boolean is ok: false;
		match(on: stmt, when: [
			Statement:Expr: local Function(Expression is e){
				match(on: e, when: [
					Expression:Call: local Function(CallData is cd){
						if { cd:name == 'defer' && exprHasMemFree(expr: e) && exprMentions(expr: e, name: varName) } then {
							ok: true;
						}
					}
				], default: {});
			}
		], default: {});
		return ok;
	}

	local Function of Boolean is exprTransfersOwnership(Expression is expr, String is varName){
		local Boolean is transferred: false;
		match(on: expr, when: [
			Expression:Call: local Function(CallData is cd){
				local Boolean is isMemHelper: false;
				if { !cd:isBareCall } then {
					match(on: cd:target, when: [
						Expression:Ident: local Function(String is t){
							if { t == 'Mem' && cd:name != 'storeI64' && cd:name != 'storeI32' && cd:name != 'storePtr' } then {
								isMemHelper: true;
							}
						}
					], default: {});
				}
				if { !isMemHelper } then {
					local Int is ai: 0;
					while { !transferred && ai < cd:args:length() } {
						if { exprMentions(expr: cd:args:get(index: ai):value, name: varName) } then {
							transferred: true;
						}
						ai++;
					}
				}
			}
		], default: {});
		return transferred;
	}

	local Function of Boolean is escapesScope(Statement is stmt, String is varName){
		local Boolean is esc: false;
		match(on: stmt, when: [
			Statement:Return: local Function(Expression is e, Boolean is hasE){
				if { hasE && exprMentions(expr: e, name: varName) } then { esc: true; }
			},
			Statement:VarDecl: local Function([String] is _m, Type is _t, String is _vn, Expression is ie, Boolean is hi){
				if { hi && exprTransfersOwnership(expr: ie, varName: varName) } then { esc: true; }
			},
			Statement:Expr: local Function(Expression is e){
				if { exprTransfersOwnership(expr: e, varName: varName) } then { esc: true; }
			},
			Statement:Assign: local Function(Expression is lhs, Expression is rhs){
				if { exprMentions(expr: rhs, name: varName) } then {
					# Assigning to a field or non-local target means ownership may escape.
					match(on: lhs, when: [
						Expression:Ident: local Function(String is ln){
							if { ln != varName } then { esc: true; }
						},
						Expression:FieldAccess: local Function(Expression is _t, String is _f){ esc: true; },
						Expression:Path: local Function([String] is _s){ esc: true; }
					], default: {});
				}
			}
		], default: {});
		return esc;
	}

	local Function is checkBlock([Statement] is stmts, [LintIssue] is issues){
		local Int is si: 0;
		while { si < stmts:length() } {
			local Statement is st: stmts:get(index: si);
			local String is allocVar: '';
			match(on: st, when: [
				Statement:VarDecl: local Function([String] is _m, Type is _t, String is varName, Expression is initExpr, Boolean is hasInit){
					if { hasInit && isMemAllocCall(expr: initExpr) } then {
						allocVar: varName;
					}
				}
			], default: {});
			if { allocVar != '' } then {
				local Boolean is hasDefer: false;
				local Boolean is hasFree: false;
				local Boolean is escaped: false;
				local Boolean is earlyReturn: false;
				local Int is j: si + 1;
				while { j < stmts:length() } {
					local Statement is nxt: stmts:get(index: j);
					if { isDeferFree(stmt: nxt, varName: allocVar) } then { hasDefer: true; }
					if { stmtHasMemFree(stmt: nxt) && stmtMentions(stmt: nxt, name: allocVar) } then { hasFree: true; }
					if { escapesScope(stmt: nxt, varName: allocVar) } then { escaped: true; }
					match(on: nxt, when: [
						Statement:Return: local Function(Expression is _e, Boolean is _h){
							if { !hasFree } then { earlyReturn: true; }
						}
					], default: {});
					j++;
				}
				if { !escaped && !hasDefer && (!hasFree || earlyReturn) } then {
					issues:push(item: LintIssue(
						line: st:line,
						isWarning: isWarning(),
						message: "Raw allocation '{{allocVar}}' via 'Mem:alloc'/'Mem:calloc' lacks a 'defer' 'Mem:free' guard."
					));
				}
			}
			si++;
		}
	}

	replace Function is checkClass(ClassInfo is classDef, [LintIssue] is issues){
		traverseClass(classDef: classDef, issues: issues);
		local Int is mi: 0;
		while { mi < classDef:members:length() } {
			local Member is m: classDef:members:get(index: mi);
			if { m:kind == MemberKind:METHOD } then {
				checkBlock(stmts: m:body, issues: issues);
			}
			mi++;
		}
	}

	replace Function is checkExpression(Expression is expr, [LintIssue] is issues){
		match(on: expr, when: [
			Expression:AnonFn: local Function(Type is _rt, [Parameter] is _ps, [Statement] is body){
				checkBlock(stmts: body, issues: issues);
			}
		], default: {});
		traverseExpression(expr: expr, issues: issues);
	}
}
