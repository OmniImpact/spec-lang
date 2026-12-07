#! Package base:tooling:lint:rules
#! Flags empty `onError:` callbacks that silently swallow errors.

Class of LintRule is IgnoredErrorCallbackRule{
	replace [String] is namespace: ['base', 'tooling', 'lint', 'rules'];

	merge [[String]] is using: [
		['base', 'tooling', 'lint', LintRule]
	];

	local String is currentMethod: '';
	local Int is currentLine: 0;

	replace Function of String is id(){
		return 'ignored-error-callback';
	}

	replace Function of String is description(){
		return "Flags empty 'onError:' callbacks that silently swallow errors.";
	}

	replace Function of Boolean is isWarning(){
		return false;
	}

	replace Function is checkClass(ClassInfo is classDef, [LintIssue] is issues){
		local Int is mi: 0;
		while { mi < classDef:members:length() } {
			local Member is m: classDef:members:get(index: mi);
			if { m:kind == MemberKind:METHOD } then {
				local String is prev: currentMethod;
				currentMethod: m:name;
				local Int is si: 0;
				while { si < m:body:length() } {
					checkStatement(stmt: m:body:get(index: si), issues: issues);
					si++;
				}
				currentMethod: prev;
			}
			if { m:kind == MemberKind:CLASS } then {
				checkClass(classDef: m:nestedClass, issues: issues);
			}
			mi++;
		}
	}

	local Function is checkCallExpr(Expression is expr, [LintIssue] is issues){
		match(on: expr, when: [
			Expression:Call: local Function(CallData is cd){
				if { cd:name != 'fileRemove' && cd:name != 'fileDelete' } then {
					local Int is ai: 0;
					while { ai < cd:args:length() } {
						local NamedArg is arg: cd:args:get(index: ai);
						if { arg:name == 'onError' } then {
							match(on: arg:value, when: [
								Expression:AnonFn: local Function(Type is _rt, [Parameter] is _ps, [Statement] is body){
									if { body:length() == 0 } then {
										local Int is ln: if({ expr:line > 0 }, { expr:line }, { currentLine });
										issues:push(item: LintIssue(
											line: ln,
											isWarning: isWarning(),
											message: "Empty 'onError:' callback on discarded call silently swallows errors."
										));
									}
								}
							], default: {});
						}
						ai++;
					}
				}
			}
		], default: {});
	}

	replace Function is checkStatement(Statement is stmt, [LintIssue] is issues){
		local Int is prevLine: currentLine;
		if { stmt:line > 0 } then { currentLine: stmt:line; }
		if { currentMethod != 'destroy' && currentMethod != 'close' } then {
			match(on: stmt, when: [
				Statement:Expr: local Function(Expression is e){
					checkCallExpr(expr: e, issues: issues);
				}
			], default: {});
		}
		traverseStatement(stmt: stmt, issues: issues);
		currentLine: prevLine;
	}

	replace Function is checkExpression(Expression is expr, [LintIssue] is issues){
		traverseExpression(expr: expr, issues: issues);
	}
}
