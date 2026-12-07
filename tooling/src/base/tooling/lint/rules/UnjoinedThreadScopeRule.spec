#! Package base:tooling:lint:rules
#! Warns when a local `ThreadScope` spawns tasks without `join()`/`await()` (or `defer`) in the same method.

Class of LintRule is UnjoinedThreadScopeRule{
	replace [String] is namespace: ['base', 'tooling', 'lint', 'rules'];

	merge [[String]] is using: [
		['base', 'tooling', 'lint', LintRule]
	];

	replace Function of String is id(){
		return 'unjoined-thread-scope';
	}

	replace Function of String is description(){
		return "Warns when a local ThreadScope spawns work without calling 'join()' in the same method.";
	}

	replace Function of Boolean is isWarning(){
		return true;
	}

	local Function of Boolean is exprCallsOn(Expression is expr, String is recv, String is methodName){
		local Boolean is found: false;
		match(on: expr, when: [
			Expression:Call: local Function(CallData is cd){
				if { !cd:isBareCall && cd:name == methodName } then {
					match(on: cd:target, when: [
						Expression:Ident: local Function(String is rn){
							if { rn == recv } then { found: true; }
						}
					], default: {});
				}
				if { !found } then {
					local Int is ai: 0;
					while { !found && ai < cd:args:length() } {
						if { exprCallsOn(expr: cd:args:get(index: ai):value, recv: recv, methodName: methodName) } then {
							found: true;
						}
						ai++;
					}
				}
			},
			Expression:AnonFn: local Function(Type is _rt, [Parameter] is _ps, [Statement] is body){
				local Int is si: 0;
				while { !found && si < body:length() } {
					if { stmtCallsOn(stmt: body:get(index: si), recv: recv, methodName: methodName) } then {
						found: true;
					}
					si++;
				}
			}
		], default: {});
		return found;
	}

	local Function of Boolean is stmtCallsOn(Statement is stmt, String is recv, String is methodName){
		local Boolean is found: false;
		match(on: stmt, when: [
			Statement:Expr: local Function(Expression is e){ found: exprCallsOn(expr: e, recv: recv, methodName: methodName); },
			Statement:VarDecl: local Function([String] is _m, Type is _t, String is _vn, Expression is ie, Boolean is hi){
				if { hi } then { found: exprCallsOn(expr: ie, recv: recv, methodName: methodName); }
			},
			Statement:Assign: local Function(Expression is _t, Expression is v){ found: exprCallsOn(expr: v, recv: recv, methodName: methodName); }
		], default: {});
		return found;
	}

	local Function is checkMethodScopes(Member is m, [LintIssue] is issues){
		local Int is si: 0;
		while { si < m:body:length() } {
			local String is scopeVar: '';
			match(on: m:body:get(index: si), when: [
				Statement:VarDecl: local Function([String] is _m, Type is vt, String is vn, Expression is _ie, Boolean is _hi){
					if { vt:name == 'ThreadScope' } then {
						scopeVar: vn;
					}
				}
			], default: {});
			if { scopeVar != '' } then {
				local Boolean is hasSpawn: false;
				local Boolean is hasJoin: false;
				local Int is j: si + 1;
				while { j < m:body:length() } {
					local Statement is nxt: m:body:get(index: j);
					if { stmtCallsOn(stmt: nxt, recv: scopeVar, methodName: 'spawn') } then { hasSpawn: true; }
					if { stmtCallsOn(stmt: nxt, recv: scopeVar, methodName: 'join') } then { hasJoin: true; }
					j++;
				}
				if { hasSpawn && !hasJoin } then {
					issues:push(item: LintIssue(
						line: m:body:get(index: si):line,
						isWarning: isWarning(),
						message: "Local ThreadScope '{{scopeVar}}' spawns tasks without a 'join()' call in the same method."
					));
				}
			}
			si++;
		}
	}

	replace Function is checkClass(ClassInfo is classDef, [LintIssue] is issues){
		local Int is mi: 0;
		while { mi < classDef:members:length() } {
			local Member is m: classDef:members:get(index: mi);
			if { m:kind == MemberKind:METHOD } then {
				checkMethodScopes(m: m, issues: issues);
			}
			if { m:kind == MemberKind:CLASS } then {
				checkClass(classDef: m:nestedClass, issues: issues);
			}
			mi++;
		}
	}
}
