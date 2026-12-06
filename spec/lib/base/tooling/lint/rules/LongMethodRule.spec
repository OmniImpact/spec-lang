#! Package base:tooling:lint:rules
#! Flags methods spanning more than 120 lines.

Class of LintRule is LongMethodRule{
	replace [String] is namespace: ['base', 'tooling', 'lint', 'rules'];

	merge [[String]] is using: [
		['base', 'tooling', 'lint', LintRule]
	];

	replace Function of String is id(){
		return 'long-method';
	}

	replace Function of String is description(){
		return 'Flags methods spanning more than 120 lines.';
	}

	replace Function of Boolean is isWarning(){
		return false;
	}

	local Function of Int is maxLineInExpr(Expression is expr, Int is curMax){
		local Int is best: if({ expr:line > curMax }, { expr:line }, { curMax });
		match(on: expr, when: [
			Expression:Call: local Function(CallData is cd){
				best: maxLineInExpr(expr: cd:target, curMax: best);
				local Int is ai: 0;
				while({ ai < cd:args:length() }, {
					best: maxLineInExpr(expr: cd:args:get(index: ai):value, curMax: best);
					ai++;
				});
			},
			Expression:AnonFn: local Function(Type is _rt, [Parameter] is _ps, [Statement] is body){
				local Int is si: 0;
				while({ si < body:length() }, {
					best: maxLineInStmt(stmt: body:get(index: si), curMax: best);
					si++;
				});
			}
		], default: {});
		return best;
	}

	local Function of Int is maxLineInStmt(Statement is stmt, Int is curMax){
		local Int is best: if({ stmt:line > curMax }, { stmt:line }, { curMax });
		match(on: stmt, when: [
			Statement:VarDecl: local Function([String] is _m, Type is _t, String is _vn, Expression is ie, Boolean is hi){
				if({ hi }, { best: maxLineInExpr(expr: ie, curMax: best); });
			},
			Statement:Assign: local Function(Expression is _t, Expression is v){
				best: maxLineInExpr(expr: v, curMax: best);
			},
			Statement:Expr: local Function(Expression is e){
				best: maxLineInExpr(expr: e, curMax: best);
			},
			Statement:Return: local Function(Expression is e, Boolean is he){
				if({ he }, { best: maxLineInExpr(expr: e, curMax: best); });
			}
		], default: {});
		return best;
	}

	replace Function is checkClass(ClassInfo is classDef, [LintIssue] is issues){
		local Int is mi: 0;
		while({ mi < classDef:members:length() }, {
			local Member is m: classDef:members:get(index: mi);
			if({ m:kind == MemberKind:METHOD && m:line > 0 && m:body:length() > 0 }, {
				local Int is maxLn: m:line;
				local Int is si: 0;
				while({ si < m:body:length() }, {
					maxLn: maxLineInStmt(stmt: m:body:get(index: si), curMax: maxLn);
					si++;
				});
				local Int is span: maxLn - m:line + 1;
				if({ span > 120 }, {
					issues:push(item: LintIssue(
						line: m:line,
						isWarning: isWarning(),
						message: "Method '{{m:name}}' spans {{span}} lines (> 120); consider splitting into smaller helpers."
					));
				});
			});
			if({ m:kind == MemberKind:CLASS }, {
				checkClass(classDef: m:nestedClass, issues: issues);
			});
			mi++;
		});
	}
}
