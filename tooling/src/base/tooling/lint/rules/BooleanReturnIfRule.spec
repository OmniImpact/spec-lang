#! Package base:tooling:lint:rules
#! Flags `if({ cond }, { return true; }, { return false; })` that can be simplified to `return cond;`.

Class of LintRule is BooleanReturnIfRule{
	replace [String] is namespace: ['base', 'tooling', 'lint', 'rules'];

	merge [[String]] is using: [
		['base', 'tooling', 'lint', LintRule]
	];

	replace Function of String is id(){
		return 'boolean-return-if';
	}

	replace Function of String is description(){
		return "Flags 'if({ cond }, { return true; }, { return false; })' that can be simplified to 'return cond;'.";
	}

	replace Function of Boolean is isWarning(){
		return false;
	}

	local Function of Int is returnBoolKind(Expression is branchExpr){
		local Int is kind: 0;
		match branchExpr when [
			Expression:AnonFn: local Function(Type is _rt, [Parameter] is _ps, [Statement] is body){
				if { body:length() == 1 } then {
					match body:get(index: 0) when [
						Statement:Return: local Function(Expression is re, Boolean is hasE){
							if { hasE } then {
								match re when [
									Expression:BoolLit: local Function(Boolean is b){
										kind: if({ b }, { 1 }, { 2 });
									}
								] default {}
							}
						}
					] default {}
				}
			}
		] default {}
		return kind;
	}

	local Int is curMemberLine: 0;

	replace Function is traverseClass(ClassInfo is classDef, [LintIssue] is issues){
		times classDef:members:length() { (Int is mi)
			local Member is m: classDef:members:get(index: mi);
			match m:kind when [
				MemberKind:METHOD: {
					local Int is savedLine: curMemberLine;
					curMemberLine: m:line;
					times m:body:length() { (Int is si)
						checkStatement(stmt: m:body:get(index: si), issues: issues);
					}
					curMemberLine: savedLine;
				},
				MemberKind:CLASS: {
					checkClass(classDef: m:nestedClass, issues: issues);
				},
				else: {}
			]
		}
	}

	replace Function is checkExpression(Expression is expr, [LintIssue] is issues){
		match expr when [
			Expression:Call: local Function(CallData is cd){
				if { cd:name == 'if' && cd:args:length() == 3 } then {
					local Int is k1: returnBoolKind(branchExpr: cd:args:get(index: 1):value);
					local Int is k2: returnBoolKind(branchExpr: cd:args:get(index: 2):value);
					if { (k1 == 1 && k2 == 2) || (k1 == 2 && k2 == 1) } then {
						local Int is ln: if({ expr:line > 0 }, { expr:line }, { curMemberLine });
						issues:push(item: LintIssue(
							line: ln,
							isWarning: isWarning(),
							message: "Redundant 'if' returning boolean literals; return the condition directly."
						));
					}
				}
			}
		] default {}
		traverseExpression(expr: expr, issues: issues);
	}
}
