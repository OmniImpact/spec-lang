#! Package base:tooling:lint:rules
#! Detects trailing whitespace characters at the end of lines.

Class of LintRule is TrailingWhitespaceRule{
	replace [String] is namespace: ['base', 'tooling', 'lint', 'rules'];

	replace [[String]] is using: [
		['base', 'text', TextEdit],
		['base', 'tooling', 'lint', LintRule],
		['base', 'tooling', 'lint', LintIssue],
		['base', 'tooling', 'lint', LintFix],
		['base', 'tooling', 'lint', SourceMasker],
		['base', 'compiler', 'ast', ProgramNode],
		['base', 'struct', Array],
		['base', 'sys', as Conditional()]
	];

	replace Function of String is id(){
		return 'trailing-whitespace';
	}

	replace Function of String is description(){
		return 'Detects trailing spaces or tabs at line ends.';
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
			if({ !masker:isInsideString() && line:length() > 0 }, {
				local Int is endIdx: line:length();
				while({ endIdx > 0 && (line:charAt(index: endIdx - 1, default: '') == ' ' || line:charAt(index: endIdx - 1, default: '') == "\t") }, {
					endIdx--;
				});
				if({ endIdx < line:length() }, {
					fixes:push(item: LintFix(
						ruleId: :id(),
						title: 'Remove trailing whitespace',
						safe: true,
						edits: [TextEdit(startLine: lineNum, startCol: endIdx, endLine: lineNum, endCol: line:length(), newText: '')]
					));
				});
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
			if({ !masker:isInsideString() }, {
				if({ line:length() > 0 && (line:charAt(index: line:length() - 1, default: ' ') == ' ' || line:charAt(index: line:length() - 1, default: ' ') == "\t") }, {
					issues:push(item: LintIssue:init(line: lineNum, isWarning: true, message: 'Trailing whitespace detected.'));
				});
			});
		});
	}
}
