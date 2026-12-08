#! Package base:tooling:lint:rules
#! Flags `getString(..., default: '')` calls where the explicit empty string default is redundant.

Class of LintRule is GetStringDefaultRule{
	replace [String] is namespace: ['base', 'tooling', 'lint', 'rules'];

	merge [[String]] is using: [
		['base', 'text', TextEdit],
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

	replace Function of Boolean is canFix(){
		return true;
	}

	replace Function of [LintFix] is collectFixes(String is source, ProgramNode is program, [LintIssue] is issues){
		local [LintFix] is fixes: [];
		local Array of String is srcLines: source:lines();
		local Int is lineNum: 0;
		srcLines:each(action: local Function(String is line){
			lineNum: lineNum + 1;
			if { !line:contains(needle: 'getString(') } then { return; }
			local Int is pos: line:indexOf(search: ", default: ''", default: -1);
			local Int is needleLen: 13;
			if { pos < 0 } then {
				pos: line:indexOf(search: ', default: ""', default: -1);
			}
			if { pos >= 0 } then {
				fixes:push(item: LintFix(
					ruleId: id(),
					title: "Remove redundant default: '' on getString",
					safe: true,
					edits: [TextEdit(startLine: lineNum, startCol: pos, endLine: lineNum, endCol: pos + needleLen, newText: '')]
				));
			}
		});
		return fixes;
	}

	replace Function is checkExpression(Expression is expr, [LintIssue] is issues){
		match expr when [
			Expression:Call: local Function(CallData is cd){
				if { cd:name == 'getString' } then {
					local Boolean is hasEmptyDefault: false;
					local Int is ai: 0;
					while { !hasEmptyDefault && ai < cd:args:length() } {
						local NamedArg is arg: cd:args:get(index: ai);
						if { arg:name == 'default' } then {
							match arg:value when [
								Expression:StringLit: local Function(String is v){
									if { v == '' } then { hasEmptyDefault: true; }
								}
							] default {}
						}
						ai++;
					}
					if { hasEmptyDefault } then {
						issues:push(item: LintIssue(line: expr:line, isWarning: false, message: "Redundant empty default '' on 'getString' call; omit 'default:' since '' is the default."));
					}
				}
			}
		] default {}

		traverseExpression(expr: expr, issues: issues);
	}
}
