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
		match(on: branchExpr, when: [
			Expression:AnonFn: local Function(Type is _rt, [Parameter] is _ps, [Statement] is body){
				if { body:length() == 1 } then {
					match(on: body:get(index: 0), when: [
						Statement:Return: local Function(Expression is re, Boolean is hasE){
							if { hasE } then {
								match(on: re, when: [
									Expression:BoolLit: local Function(Boolean is b){
										kind: if({ b }, { 1 }, { 2 });
									}
								], default: {});
							}
						}
					], default: {});
				}
			}
		], default: {});
		return kind;
	}

	replace Function is checkExpression(Expression is expr, [LintIssue] is issues){
		match(on: expr, when: [
			Expression:Call: local Function(CallData is cd){
				if { cd:name == 'if' && cd:args:length() == 3 } then {
					local Int is k1: returnBoolKind(branchExpr: cd:args:get(index: 1):value);
					local Int is k2: returnBoolKind(branchExpr: cd:args:get(index: 2):value);
					if { (k1 == 1 && k2 == 2) || (k1 == 2 && k2 == 1) } then {
						issues:push(item: LintIssue(
							line: expr:line,
							isWarning: isWarning(),
							message: "Redundant 'if' returning boolean literals; return the condition directly."
						));
					}
				}
			}
		], default: {});
		traverseExpression(expr: expr, issues: issues);
	}
}
