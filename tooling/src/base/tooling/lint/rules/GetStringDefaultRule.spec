#! Package base:tooling:lint:rules
#! Flags `getString(..., default: '')` calls where the explicit empty string default is redundant.

Class of LintRule is GetStringDefaultRule{
	replace [String] is namespace: ['base', 'tooling', 'lint', 'rules'];

	merge [[String]] is using: [
		['base', 'tooling', 'lint', LintRule]
	];

	replace Function of String is id(){
		return 'get-string-default';
	}

	replace Function of String is description(){
		return "Flags redundant empty default '' on 'getString' calls.";
	}

	replace Function of Boolean is isWarning(){
		return false;
	}

	replace Function is checkExpression(Expression is expr, [LintIssue] is issues){
		match(on: expr, when: [
			Expression:Call: local Function(CallData is cd){
				if { cd:name == 'getString' } then {
					local Boolean is hasEmptyDefault: false;
					local Int is ai: 0;
					while { !hasEmptyDefault && ai < cd:args:length() } {
						local NamedArg is arg: cd:args:get(index: ai);
						if { arg:name == 'default' } then {
							match(on: arg:value, when: [
								Expression:StringLit: local Function(String is v){
									if { v == '' } then { hasEmptyDefault: true; }
								}
							], default: {});
						}
						ai++;
					}
					if { hasEmptyDefault } then {
						issues:push(item: LintIssue(line: expr:line, isWarning: false, message: "Redundant empty default '' on 'getString' call; omit 'default:' since '' is the default."));
					}
				}
			}
		], default: {});

		traverseExpression(expr: expr, issues: issues);
	}
}
