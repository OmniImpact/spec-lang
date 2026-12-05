#! Package speclint
#! Per-file lint result produced by [LintRunner].

Class is LintFileResult{
	replace [String] is namespace: ['speclint'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['speclint', LintIssue]
	];

	String is path: '';
	Array of LintIssue is issues: Array();
	Array of String is syntaxErrors: Array();
	Int is warningCount: 0;
	Int is noticeCount: 0;
	Boolean is broken: false;

	replace Function is init(String is path: ''){
		:path: path;
		:issues: Array();
		:syntaxErrors: Array();
	}
}
