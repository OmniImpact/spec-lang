#! Package base:tooling:lint:rules
#! Warns when a closure passed to `spawn(...)` or `Task:run(...)` mutates an outer local variable.

Class of LintRule is SharedMutableCaptureRule{
	replace [String] is namespace: ['base', 'tooling', 'lint', 'rules'];

	merge [[String]] is using: [
		['base', 'tooling', 'lint', LintRule]
	];

	replace Function of String is id(){
		return 'shared-mutable-capture';
	}

	replace Function of String is description(){
		return "Warns when a task closure passed to 'spawn' mutates an outer local variable (potential data race).";
	}

	replace Function of Boolean is isWarning(){
		return true;
	}

	local Function of String is identName(Expression is expr){
		local String is res: '';
		match(on: expr, when: [
			Expression:Ident: local Function(String is n){ res: n; }
		], default: {});
		return res;
	}

	local Function is checkTaskStmts([Statement] is stmts, Map of String to String is outerLocals, Map of String to String is taskLocals, [LintIssue] is issues){
		local Int is si: 0;
		while({ si < stmts:length() }, {
			local Statement is st: stmts:get(index: si);
			match(on: st, when: [
				Statement:VarDecl: local Function([String] is _m, Type is _t, String is vn, Expression is _ie, Boolean is _hi){
					taskLocals:set(key: vn, value: '1');
				},
				Statement:Assign: local Function(Expression is lhs, Expression is _rhs){
					local String is ln: identName(expr: lhs);
					if({ ln != '' && outerLocals:has(key: ln) && !taskLocals:has(key: ln) }, {
						issues:push(item: LintIssue(
							line: st:line,
							isWarning: isWarning(),
							message: "Task closure mutates outer local variable '{{ln}}'; use Atomic/Shared/Channel instead of unsynchronized capture."
						));
					});
				},
				Statement:Expr: local Function(Expression is e){
					checkTaskExpr(expr: e, outerLocals: outerLocals, taskLocals: taskLocals, issues: issues);
				}
			], default: {});
			si++;
		});
	}

	local Function is checkTaskExpr(Expression is expr, Map of String to String is outerLocals, Map of String to String is taskLocals, [LintIssue] is issues){
		match(on: expr, when: [
			Expression:Call: local Function(CallData is cd){
				local Int is ai: 0;
				while({ ai < cd:args:length() }, {
					checkTaskExpr(expr: cd:args:get(index: ai):value, outerLocals: outerLocals, taskLocals: taskLocals, issues: issues);
					ai++;
				});
			},
			Expression:AnonFn: local Function(Type is _rt, [Parameter] is ps, [Statement] is body){
				local Int is pi: 0;
				while({ pi < ps:length() }, {
					taskLocals:set(key: ps:get(index: pi):name, value: '1');
					pi++;
				});
				checkTaskStmts(stmts: body, outerLocals: outerLocals, taskLocals: taskLocals, issues: issues);
			}
		], default: {});
	}

	local Function is scanExprForSpawn(Expression is expr, Map of String to String is outerLocals, [LintIssue] is issues){
		match(on: expr, when: [
			Expression:Call: local Function(CallData is cd){
				if({ !cd:isBareCall && (cd:name == 'spawn' || cd:name == 'run') }, {
					local Int is ai: 0;
					while({ ai < cd:args:length() }, {
						match(on: cd:args:get(index: ai):value, when: [
							Expression:AnonFn: local Function(Type is _rt, [Parameter] is ps, [Statement] is body){
								local Map of String to String is taskLocals: Map();
								local Int is pi: 0;
								while({ pi < ps:length() }, {
									taskLocals:set(key: ps:get(index: pi):name, value: '1');
									pi++;
								});
								checkTaskStmts(stmts: body, outerLocals: outerLocals, taskLocals: taskLocals, issues: issues);
							}
						], default: {});
						ai++;
					});
				});
				local Int is ai2: 0;
				while({ ai2 < cd:args:length() }, {
					scanExprForSpawn(expr: cd:args:get(index: ai2):value, outerLocals: outerLocals, issues: issues);
					ai2++;
				});
			},
			Expression:AnonFn: local Function(Type is _rt, [Parameter] is _ps, [Statement] is body){
				local Int is si: 0;
				while({ si < body:length() }, {
					scanStmtForSpawn(stmt: body:get(index: si), outerLocals: outerLocals, issues: issues);
					si++;
				});
			}
		], default: {});
	}

	local Function is scanStmtForSpawn(Statement is stmt, Map of String to String is outerLocals, [LintIssue] is issues){
		match(on: stmt, when: [
			Statement:VarDecl: local Function([String] is _m, Type is _t, String is vn, Expression is ie, Boolean is hi){
				outerLocals:set(key: vn, value: '1');
				if({ hi }, { scanExprForSpawn(expr: ie, outerLocals: outerLocals, issues: issues); });
			},
			Statement:Expr: local Function(Expression is e){ scanExprForSpawn(expr: e, outerLocals: outerLocals, issues: issues); },
			Statement:Assign: local Function(Expression is _t, Expression is v){ scanExprForSpawn(expr: v, outerLocals: outerLocals, issues: issues); }
		], default: {});
	}

	replace Function is checkClass(ClassInfo is classDef, [LintIssue] is issues){
		local Int is mi: 0;
		while({ mi < classDef:members:length() }, {
			local Member is m: classDef:members:get(index: mi);
			if({ m:kind == MemberKind:METHOD }, {
				local Map of String to String is outerLocals: Map();
				local Int is pi: 0;
				while({ pi < m:params:length() }, {
					outerLocals:set(key: m:params:get(index: pi):name, value: '1');
					pi++;
				});
				local Int is si: 0;
				while({ si < m:body:length() }, {
					scanStmtForSpawn(stmt: m:body:get(index: si), outerLocals: outerLocals, issues: issues);
					si++;
				});
			});
			if({ m:kind == MemberKind:CLASS }, {
				checkClass(classDef: m:nestedClass, issues: issues);
			});
			mi++;
		});
	}
}
