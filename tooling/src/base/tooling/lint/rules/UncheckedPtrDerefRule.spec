#! Package base:tooling:lint:rules
#! Flags `Mem:read*` / `Mem:write*` / `Mem:copy` calls on pointer parameters/fields without a zero-check in the method.

Class of LintRule is UncheckedPtrDerefRule{
	replace [String] is namespace: ['base', 'tooling', 'lint', 'rules'];

	merge [[String]] is using: [
		['base', 'tooling', 'lint', LintRule]
	];

	local Int is currentLine: 0;

	replace Function of String is id(){
		return 'unchecked-ptr-deref';
	}

	replace Function of String is description(){
		return "Flags Mem:read*/write*/copy on pointer parameters/fields without a '!= 0' / '== 0' guard in the method.";
	}

	replace Function of Boolean is isWarning(){
		return false;
	}

	local Function of Boolean is isMemDerefMethod(String is name){
		return name:startsWith(prefix: 'read') || name:startsWith(prefix: 'write') || name == 'copy';
	}

	local Function of String is identName(Expression is expr){
		local String is res: '';
		match(on: expr, when: [
			Expression:Ident: local Function(String is n){ res: n; }
		], default: {});
		return res;
	}

	local Function of Boolean is exprHasZeroCheck(Expression is expr, String is name){
		local Boolean is found: false;
		match(on: expr, when: [
			Expression:Binary: local Function(String is op, Expression is l, Expression is r){
				if({ op == '!=' || op == '==' || op == '<=' || op == '>' }, {
					if({ identName(expr: l) == name || identName(expr: r) == name }, {
						found: true;
					});
				});
				if({ !found }, {
					found: exprHasZeroCheck(expr: l, name: name) || exprHasZeroCheck(expr: r, name: name);
				});
			},
			Expression:Call: local Function(CallData is cd){
				local Int is ai: 0;
				while({ !found && ai < cd:args:length() }, {
					if({ exprHasZeroCheck(expr: cd:args:get(index: ai):value, name: name) }, { found: true; });
					ai++;
				});
			},
			Expression:AnonFn: local Function(Type is _rt, [Parameter] is _ps, [Statement] is body){
				local Int is si: 0;
				while({ !found && si < body:length() }, {
					if({ stmtHasZeroCheck(stmt: body:get(index: si), name: name) }, { found: true; });
					si++;
				});
			}
		], default: {});
		return found;
	}

	local Function of Boolean is stmtHasZeroCheck(Statement is stmt, String is name){
		local Boolean is found: false;
		match(on: stmt, when: [
			Statement:Expr: local Function(Expression is e){ found: exprHasZeroCheck(expr: e, name: name); },
			Statement:VarDecl: local Function([String] is _m, Type is _t, String is _vn, Expression is ie, Boolean is hi){
				if({ hi }, { found: exprHasZeroCheck(expr: ie, name: name); });
			},
			Statement:Assign: local Function(Expression is _t, Expression is v){ found: exprHasZeroCheck(expr: v, name: name); },
			Statement:Return: local Function(Expression is e, Boolean is he){
				if({ he }, { found: exprHasZeroCheck(expr: e, name: name); });
			}
		], default: {});
		return found;
	}

	local Function is scanExpr(Expression is expr, Map of String to String is ptrParams, [Statement] is methodBody, [LintIssue] is issues){
		match(on: expr, when: [
			Expression:Call: local Function(CallData is cd){
				if({ !cd:isBareCall && isMemDerefMethod(name: cd:name) && identName(expr: cd:target) == 'Mem' }, {
					local Int is ai: 0;
					while({ ai < cd:args:length() }, {
						local NamedArg is arg: cd:args:get(index: ai);
						if({ arg:name == 'ptr' || arg:name == 'addr' || arg:name == 'dst' || arg:name == 'src' }, {
							local String is pn: identName(expr: arg:value);
							if({ pn != '' && ptrParams:has(key: pn) }, {
								local Boolean is checked: false;
								local Int is si: 0;
								while({ !checked && si < methodBody:length() }, {
									if({ stmtHasZeroCheck(stmt: methodBody:get(index: si), name: pn) }, {
										checked: true;
									});
									si++;
								});
								if({ !checked }, {
									local Int is ln: if({ expr:line > 0 }, { expr:line }, { currentLine });
									issues:push(item: LintIssue(
										line: ln,
										isWarning: isWarning(),
										message: "Pointer parameter '{{pn}}' passed to 'Mem:{{cd:name}}' without a zero/null check in method."
									));
								});
							});
						});
						ai++;
					});
				});
				scanExpr(expr: cd:target, ptrParams: ptrParams, methodBody: methodBody, issues: issues);
				local Int is ai2: 0;
				while({ ai2 < cd:args:length() }, {
					scanExpr(expr: cd:args:get(index: ai2):value, ptrParams: ptrParams, methodBody: methodBody, issues: issues);
					ai2++;
				});
			},
			Expression:AnonFn: local Function(Type is _rt, [Parameter] is _ps, [Statement] is body){
				local Int is si: 0;
				while({ si < body:length() }, {
					scanStmt(stmt: body:get(index: si), ptrParams: ptrParams, methodBody: methodBody, issues: issues);
					si++;
				});
			},
			Expression:Binary: local Function(String is _op, Expression is l, Expression is r){
				scanExpr(expr: l, ptrParams: ptrParams, methodBody: methodBody, issues: issues);
				scanExpr(expr: r, ptrParams: ptrParams, methodBody: methodBody, issues: issues);
			}
		], default: {});
	}

	local Function is scanStmt(Statement is stmt, Map of String to String is ptrParams, [Statement] is methodBody, [LintIssue] is issues){
		local Int is prevLine: currentLine;
		if({ stmt:line > 0 }, { currentLine: stmt:line; });
		match(on: stmt, when: [
			Statement:Expr: local Function(Expression is e){ scanExpr(expr: e, ptrParams: ptrParams, methodBody: methodBody, issues: issues); },
			Statement:VarDecl: local Function([String] is _m, Type is _t, String is _vn, Expression is ie, Boolean is hi){
				if({ hi }, { scanExpr(expr: ie, ptrParams: ptrParams, methodBody: methodBody, issues: issues); });
			},
			Statement:Assign: local Function(Expression is _t, Expression is v){ scanExpr(expr: v, ptrParams: ptrParams, methodBody: methodBody, issues: issues); },
			Statement:Return: local Function(Expression is e, Boolean is he){
				if({ he }, { scanExpr(expr: e, ptrParams: ptrParams, methodBody: methodBody, issues: issues); });
			}
		], default: {});
		currentLine: prevLine;
	}

	replace Function is checkClass(ClassInfo is classDef, [LintIssue] is issues){
		local Int is mi: 0;
		while({ mi < classDef:members:length() }, {
			local Member is m: classDef:members:get(index: mi);
			if({ m:kind == MemberKind:METHOD }, {
				local Map of String to String is ptrParams: Map();
				local Int is pi: 0;
				while({ pi < m:params:length() }, {
					local String is pn: m:params:get(index: pi):name;
					if({ pn == 'ptr' || pn == 'addr' || pn:endsWith(suffix: 'Ptr') || pn:endsWith(suffix: 'Addr') }, {
						ptrParams:set(key: pn, value: '1');
					});
					pi++;
				});
				if({ ptrParams:length() > 0 }, {
					local Int is si: 0;
					while({ si < m:body:length() }, {
						scanStmt(stmt: m:body:get(index: si), ptrParams: ptrParams, methodBody: m:body, issues: issues);
						si++;
					});
				});
			});
			if({ m:kind == MemberKind:CLASS }, {
				checkClass(classDef: m:nestedClass, issues: issues);
			});
			mi++;
		});
	}
}
