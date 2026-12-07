#! Package base:tooling:lint:rules
#! Warns when a lock is acquired without a `defer` unlock guard or has an unguarded early return.

Class of LintRule is LockWithoutDeferRule{
	replace [String] is namespace: ['base', 'tooling', 'lint', 'rules'];

	merge [[String]] is using: [
		['base', 'tooling', 'lint', [LintRule, SourceMasker]]
	];

	local [String] is maskedLines: [];

	replace Function is checkSource(String is source, [LintIssue] is issues){
		maskedLines: [];
		local SourceMasker is masker: SourceMasker();
		source:lines():each(action: local Function(String is line){
			maskedLines:push(item: masker:maskLine(line: line));
		});
	}

	replace Function of String is id(){
		return 'lock-without-defer-unlock';
	}

	replace Function of String is description(){
		return "Warns when 'lock()' is called without a matching 'defer' unlock guard.";
	}

	replace Function of Boolean is isWarning(){
		return true;
	}

	local Function of Boolean is isDirectMethodCall(Statement is stmt, String is methodName){
		local Boolean is found: false;
		match(on: stmt, when: [
			Statement:Expr: local Function(Expression is e){
				match(on: e, when: [
					Expression:Call: local Function(CallData is cd){
						if { cd:name == methodName } then { found: true; }
					}
				], default: {});
			}
		], default: {});
		return found;
	}

	local Function of Boolean is exprCallsMethod(Expression is expr, String is methodName){
		local Boolean is found: false;
		match(on: expr, when: [
			Expression:Call: local Function(CallData is cd){
				if { cd:name == methodName } then {
					found: true;
				}
				if { !found && exprCallsMethod(expr: cd:target, methodName: methodName) } then {
					found: true;
				}
				local Int is ai: 0;
				while { !found && ai < cd:args:length() } {
					if { exprCallsMethod(expr: cd:args:get(index: ai):value, methodName: methodName) } then {
						found: true;
					}
					ai++;
				}
			},
			Expression:AnonFn: local Function(Type is _rt, [Parameter] is _ps, [Statement] is body){
				local Int is si: 0;
				while { !found && si < body:length() } {
					if { stmtCallsMethod(stmt: body:get(index: si), methodName: methodName) } then {
						found: true;
					}
					si++;
				}
			},
			Expression:Binary: local Function(String is _op, Expression is l, Expression is r){
				found: exprCallsMethod(expr: l, methodName: methodName) || exprCallsMethod(expr: r, methodName: methodName);
			},
			Expression:Unary: local Function(String is _op, Expression is op){
				found: exprCallsMethod(expr: op, methodName: methodName);
			}
		], default: {});
		return found;
	}

	local Function of Boolean is stmtCallsMethod(Statement is stmt, String is methodName){
		local Boolean is found: false;
		match(on: stmt, when: [
			Statement:Expr: local Function(Expression is e){
				found: exprCallsMethod(expr: e, methodName: methodName);
			},
			Statement:VarDecl: local Function([String] is _m, Type is _t, String is _vn, Expression is initExpr, Boolean is hasInit){
				if { hasInit } then { found: exprCallsMethod(expr: initExpr, methodName: methodName); }
			},
			Statement:Assign: local Function(Expression is _t, Expression is v){
				found: exprCallsMethod(expr: v, methodName: methodName);
			},
			Statement:Return: local Function(Expression is e, Boolean is hasE){
				if { hasE } then { found: exprCallsMethod(expr: e, methodName: methodName); }
			}
		], default: {});
		return found;
	}

	local Function of Boolean is isDeferUnlock(Statement is stmt){
		local Boolean is ok: false;
		match(on: stmt, when: [
			Statement:Expr: local Function(Expression is e){
				match(on: e, when: [
					Expression:Call: local Function(CallData is cd){
						if { (cd:name == 'defer' || cd:name == 'push') && exprCallsMethod(expr: e, methodName: 'unlock') } then {
							ok: true;
						}
					}
				], default: {});
			}
		], default: {});
		return ok;
	}

	local Function of Boolean is lineHasReturnKeyword(Int is ln){
		if { ln < 1 || ln > maskedLines:length() } then { return false; }
		return maskedLines:get(index: ln - 1):contains(needle: 'return');
	}

	local Function of Boolean is stmtHasReturn(Statement is stmt){
		local Boolean is found: false;
		match(on: stmt, when: [
			Statement:Return: local Function(Expression is _e, Boolean is _h){
				found: true;
			},
			Statement:Expr: local Function(Expression is e){
				match(on: e, when: [
					Expression:Call: local Function(CallData is cd){
						local Int is ai: 0;
						while { !found && ai < cd:args:length() } {
							match(on: cd:args:get(index: ai):value, when: [
								Expression:AnonFn: local Function(Type is _rt, [Parameter] is _ps, [Statement] is body){
									local Int is si: 0;
									while { !found && si < body:length() } {
										local Statement is bs: body:get(index: si);
										if { lineHasReturnKeyword(ln: bs:line) && stmtHasReturn(stmt: bs) } then { found: true; }
										si++;
									}
								}
							], default: {});
							ai++;
						}
					}
				], default: {});
			}
		], default: {});
		return found;
	}

	local Function is checkBlock([Statement] is stmts, [LintIssue] is issues){
		local Int is si: 0;
		while { si < stmts:length() } {
			local Statement is st: stmts:get(index: si);
			if { isDirectMethodCall(stmt: st, methodName: 'lock') } then {
				local Boolean is hasDefer: false;
				local Boolean is hasUnlock: false;
				local Boolean is hasEarlyReturn: false;
				local Int is j: si + 1;
				while { j < stmts:length() } {
					local Statement is nxt: stmts:get(index: j);
					if { isDeferUnlock(stmt: nxt) } then { hasDefer: true; }
					if { isDirectMethodCall(stmt: nxt, methodName: 'unlock') } then { hasUnlock: true; }
					if { !hasUnlock && stmtHasReturn(stmt: nxt) } then { hasEarlyReturn: true; }
					j++;
				}
				if { !hasDefer && (!hasUnlock || hasEarlyReturn) } then {
					issues:push(item: LintIssue(
						line: st:line,
						isWarning: isWarning(),
						message: "Lock acquired via 'lock()' without a 'defer' unlock guard; risk of deadlock on early return."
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
