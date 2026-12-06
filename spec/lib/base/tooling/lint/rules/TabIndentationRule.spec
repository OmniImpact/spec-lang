#! Package base:tooling:lint:rules
#! Enforces tab-based indentation across source files.

Class of LintRule is TabIndentationRule{
	replace [String] is namespace: ['base', 'tooling', 'lint', 'rules'];

	replace [[String]] is using: [
		['base', 'text', TextEdit],
		['base', 'tooling', 'lint', LintRule],
		['base', 'tooling', 'lint', LintIssue],
		['base', 'tooling', 'lint', LintFix],
		['base', 'tooling', 'lint', SourceMasker],
		['base', 'compiler', 'ast', ProgramNode],
		['base', 'struct', Array],
		['base', 'sys', as Loops()],
		['base', 'sys', as Conditional()]
	];

	replace Function of String is id(){
		return 'tab-indentation';
	}

	replace Function of String is description(){
		return 'Enforces tab-based indentation (spaces after tabs are forbidden).';
	}

	replace Function of Boolean is isWarning(){
		return true;
	}

	replace Function of Boolean is canFix(){
		return true;
	}

	replace Function of [LintFix] is collectFixes(String is source, ProgramNode is program, [LintIssue] is issues){
		local [LintFix] is fixes: [];
		local SourceMasker is masker: SourceMasker:init();
		local Int is lineNum: 0;
		local Array of String is srcLines: source:lines();
		srcLines:each(action: local Function(String is line){
			lineNum: lineNum + 1;
			if({ masker:isInsideString() }, {
				masker:maskLine(line: line);
				return;
			});
			masker:maskLine(line: line);
			local Int is tabs: line:countLeading(search: "\t");
			local String is rest: line:substring(start: tabs, end: line:length());
			local Int is spaces: rest:countLeading(search: ' ');
			if({ spaces > 0 }, {
				local Int is tabCount: (spaces + 3) / 4;
				local String is rep: '';
				times(count: tabCount, worker: local Function(Int is _ti){
					rep: rep . "\t";
				});
				fixes:push(item: LintFix(
					ruleId: :id(),
					title: 'Convert space indentation to tabs',
					safe: true,
					edits: [TextEdit(startLine: lineNum, startCol: tabs, endLine: lineNum, endCol: tabs + spaces, newText: rep)]
				));
			});
		});
		return fixes;
	}

	replace Function is checkSource(String is source, [LintIssue] is issues){
		local SourceMasker is masker: SourceMasker:init();
		local Int is lineNum: 0;
		local Array of String is srcLines: source:lines();
		srcLines:each(action: local Function(String is line){
			lineNum: lineNum + 1;
			if({ masker:isInsideString() }, {
				masker:maskLine(line: line);
				return;
			});
			masker:maskLine(line: line);
			local Int is tabs: line:countLeading(search: "\t");
			local String is rest: line:substring(start: tabs, end: line:length());
			local Int is spaces: rest:countLeading(search: ' ');
			if({ spaces > 0 }, {
				local String is msg: 'Space-based indentation detected (' . (spaces as String) . ' space(s)). Spec standard requires tabs.';
				issues:push(item: LintIssue:init(line: lineNum, isWarning: true, message: msg));
			});
		});
	}
}
