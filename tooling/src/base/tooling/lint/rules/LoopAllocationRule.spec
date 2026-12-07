#! Package base:tooling:lint:rules
#! Flags constructing stateless/reusable helpers (`Regex`, `SourceMasker`, `Json`) inside loop bodies.

Class of LintRule is LoopAllocationRule{
	replace [String] is namespace: ['base', 'tooling', 'lint', 'rules'];

	merge [[String]] is using: [
		['base', 'tooling', 'lint', LintRule]
	];

	replace Function of String is id(){
		return 'loop-allocation';
	}

	replace Function of String is description(){
		return "Flags allocating reusable helpers (Regex, SourceMasker, Json) inside loop bodies.";
	}

	replace Function of Boolean is isWarning(){
		return false;
	}

	local Function of Boolean is isLoopCall(String is name){
		return name == 'while' || name == 'times' || name == 'each' || name == 'forever' || name == 'repeat' || name == 'for';
	}

	local Function of Boolean is isHoistableCtor(String is name){
		return name == 'Regex' || name == 'SourceMasker' || name == 'Json';
	}

	local Function is scanLoopExpr(Expression is expr, [LintIssue] is issues){
		match(on: expr, when: [
			Expression:Call: local Function(CallData is cd){
				if({ cd:isBareCall && isHoistableCtor(name: cd:name) }, {
					issues:push(item: LintIssue(
						line: expr:line,
						isWarning: isWarning(),
						message: "Allocating '{{cd:name}}(...)' inside a loop; hoist it above the loop if reusable."
					));
				});
				scanLoopExpr(expr: cd:target, issues: issues);
				local Int is ai: 0;
				while({ ai < cd:args:length() }, {
					scanLoopExpr(expr: cd:args:get(index: ai):value, issues: issues);
					ai++;
				});
			},
			Expression:AnonFn: local Function(Type is _rt, [Parameter] is _ps, [Statement] is body){
				local Int is si: 0;
				while({ si < body:length() }, {
					scanLoopStmt(stmt: body:get(index: si), issues: issues);
					si++;
				});
			},
			Expression:Binary: local Function(String is _op, Expression is l, Expression is r){
				scanLoopExpr(expr: l, issues: issues);
				scanLoopExpr(expr: r, issues: issues);
			}
		], default: {});
	}

	local Function is scanLoopStmt(Statement is stmt, [LintIssue] is issues){
		match(on: stmt, when: [
			Statement:VarDecl: local Function([String] is _m, Type is _t, String is _vn, Expression is ie, Boolean is hi){
				if({ hi }, { scanLoopExpr(expr: ie, issues: issues); });
			},
			Statement:Assign: local Function(Expression is _t, Expression is v){
				scanLoopExpr(expr: v, issues: issues);
			},
			Statement:Expr: local Function(Expression is e){
				scanLoopExpr(expr: e, issues: issues);
			},
			Statement:Return: local Function(Expression is e, Boolean is he){
				if({ he }, { scanLoopExpr(expr: e, issues: issues); });
			}
		], default: {});
	}

	replace Function is checkExpression(Expression is expr, [LintIssue] is issues){
		match(on: expr, when: [
			Expression:Call: local Function(CallData is cd){
				if({ isLoopCall(name: cd:name) }, {
					local Int is ai: 0;
					while({ ai < cd:args:length() }, {
						local NamedArg is arg: cd:args:get(index: ai);
						if({ arg:name != 'cond' }, {
							match(on: arg:value, when: [
								Expression:AnonFn: local Function(Type is _rt, [Parameter] is _ps, [Statement] is body){
									local Int is si: 0;
									while({ si < body:length() }, {
										scanLoopStmt(stmt: body:get(index: si), issues: issues);
										si++;
									});
								}
							], default: {});
						});
						ai++;
					});
				});
			}
		], default: {});
		traverseExpression(expr: expr, issues: issues);
	}
}
