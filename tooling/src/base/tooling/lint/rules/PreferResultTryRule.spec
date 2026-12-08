#! Package base:tooling:lint:rules
#! Suggests using `:try()` (or a caller-returning unwrapper) instead of manual
#! `match ... when [ Result:Ok: ..., Result:Err: ... ]` error-forwarding boilerplate.

Class of LintRule is PreferResultTryRule{
	replace [String] is namespace: ['base', 'tooling', 'lint', 'rules'];

	merge [[String]] is using: [
		['base', 'tooling', 'lint', LintRule],
		['base', 'compiler', 'ast', [Parameter, Type]]
	];

	local Boolean is inResultMethod: false;
	local Int is currentLine: 0;

	replace Function of String is id(){
		return 'prefer-result-try';
	}

	replace Function of String is description(){
		return "Suggests ':try()' instead of manual match-and-forward Result error handling.";
	}

	replace Function of Boolean is isWarning(){
		return false;
	}

	replace Function is checkClass(ClassInfo is classDef, [LintIssue] is issues){
		times classDef:members:length() { (Int is mi)
			local Member is m: classDef:members:get(index: mi);
			match m:kind when [
				MemberKind:METHOD: {
					local Boolean is prev: inResultMethod;
					inResultMethod: m:memberType:name == 'Result' || (
						m:memberType:name == 'Function' && m:memberType:params:length() > 0 && m:memberType:params:get(index: 0):name == 'Result'
					);
					times m:body:length() { (Int is si)
						checkStatement(stmt: m:body:get(index: si), issues: issues);
					}
					inResultMethod: prev;
				},
				MemberKind:CLASS: {
					checkClass(classDef: m:nestedClass, issues: issues);
				},
				else: {}
			]
		}
	}

	local Function of Boolean is isResultVariantKey(Expression is keyExpr, String is variant){
		return match(on: keyExpr, when: [
			Expression:Path: local Function of Boolean([String] is segs){
				return segs:length() >= 2 && segs:get(index: segs:length() - 2) == 'Result' && segs:get(index: segs:length() - 1) == variant;
			},
			else: { false }
		]);
	}

	local Function of Boolean is bodyReturnsResultErr([Statement] is body){
		if { body:length() != 1 } then { return false; }
		return match(on: body:get(index: 0), when: [
			Statement:Return: local Function of Boolean(Expression is re, Boolean is hr){
				if { !hr } then { return false; }
				return match(on: re, when: [
					Expression:Call: local Function of Boolean(CallData is cd){
						return cd:name == 'Err' || match(on: cd:target, when: [
							Expression:Path: local Function of Boolean([String] is segs){
								return segs:length() >= 2 && segs:get(index: segs:length() - 2) == 'Result' && segs:get(index: segs:length() - 1) == 'Err';
							},
							else: { false }
						]);
					},
					else: { false }
				]);
			},
			else: { false }
		]);
	}

	replace Function is checkStatement(Statement is stmt, [LintIssue] is issues){
		local Int is prevLine: currentLine;
		if { stmt:line > 0 } then { currentLine: stmt:line; }
		traverseStatement(stmt: stmt, issues: issues);
		currentLine: prevLine;
	}

	replace Function is checkExpression(Expression is expr, [LintIssue] is issues){
		if { inResultMethod } then {
			match expr when [
				Expression:Call: local Function(CallData is cd){
					if { cd:name == 'match' } then {
						times cd:args:length() { (Int is ai)
							local NamedArg is na: cd:args:get(index: ai);
							if { na:name == 'when' || ai == 1 } then {
								match na:value when [
									Expression:MapLit: local Function([Expression] is keys, [Expression] is vals){
										local Boolean is hasOk: false;
										local Boolean is errForwards: false;
										times keys:length() { (Int is ki)
											if { isResultVariantKey(keyExpr: keys:get(index: ki), variant: 'Ok') } then {
												hasOk: true;
											}
											if { isResultVariantKey(keyExpr: keys:get(index: ki), variant: 'Err') && ki < vals:length() } then {
												match vals:get(index: ki) when [
													Expression:AnonFn: local Function(Type is _rt, [Parameter] is _ps, [Statement] is bd){
														if { bodyReturnsResultErr(body: bd) } then {
															errForwards: true;
														}
													}
												] default {}
											}
										}
										if { hasOk && errForwards } then {
											local Int is ln: if({ expr:line > 0 }, { expr:line }, { currentLine });
											issues:push(item: LintIssue(
												line: ln,
												isWarning: isWarning(),
												message: "Manual Result match forwards Result:Err directly; prefer ':try()' for concise propagation."
											));
										}
									}
								] default {}
							}
						}
					}
				}
			] default {}
		}
		traverseExpression(expr: expr, issues: issues);
	}
}
