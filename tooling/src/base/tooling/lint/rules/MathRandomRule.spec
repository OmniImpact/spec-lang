#! Package base:tooling:lint:rules
#! Advises on random method calls regarding min/max parameters.

Class of LintRule is MathRandomRule{
	replace [String] is namespace: ['base', 'tooling', 'lint', 'rules'];

	merge [[String]] is using: [
		['base', 'tooling', 'lint', LintRule]
	];

	replace Function of String is id(){
		return 'math-random';
	}

	replace Function of String is description(){
		return 'Suggests using math:random(min:, max:) instead of scaling math:random() manually.';
	}

	replace Function of Boolean is isWarning(){
		return false;
	}

	local Function of Boolean is isZeroArgRandomCall(Expression is expr){
		local Boolean is res: false;
		match expr when [
			Expression:Call: local Function(CallData is cd){
				if { cd:name == 'random' && cd:args:length() == 0 } then { res: true; }
			}
		] default {}
		return res;
	}

	replace Function is checkExpression(Expression is expr, [LintIssue] is issues){
		match expr when [
			Expression:Binary: local Function(String is op, Expression is left, Expression is right){
				if { op == '*' && (isZeroArgRandomCall(expr: left) || isZeroArgRandomCall(expr: right)) } then {
					issues:push(item: LintIssue(
						line: expr:line,
						isWarning: false,
						message: "Use math:random(min:, max:) instead of manually scaling math:random()."
					));
				}
			}
		] default {}

		traverseExpression(expr: expr, issues: issues);
	}
}
