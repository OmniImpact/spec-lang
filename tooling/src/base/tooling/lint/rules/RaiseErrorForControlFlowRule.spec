#! Package base:tooling:lint:rules
#! Flags `raiseError(...)` used for recoverable domain errors (JsonError, FileError,
#! HttpError, XmlError) where returning `Result[T, E]` is preferred.

Class of LintRule is RaiseErrorForControlFlowRule{
	replace [String] is namespace: ['base', 'tooling', 'lint', 'rules'];

	merge [[String]] is using: [
		['base', 'tooling', 'lint', LintRule]
	];

	local Int is currentLine: 0;

	replace Function of String is id(){
		return 'raise-error-for-control-flow';
	}

	replace Function of String is description(){
		return "Discourages 'raiseError' for recoverable domain errors; reserve unwinding for faults and ThreadScope supervision.";
	}

	replace Function of Boolean is isWarning(){
		return false;
	}

	local Function of Boolean is isRecoverableErrorKind(Expression is expr){
		local Boolean is hit: false;
		match expr when [
			Expression:Path: local Function([String] is segs){
				if { segs:length() >= 2 } then {
					local String is head: segs:get(index: segs:length() - 2);
					if { head == 'JsonError' || head == 'FileError' || head == 'HttpError' || head == 'XmlError' || head == 'AudioError' } then {
						hit: true;
					}
				}
			},
			Expression:Call: local Function(CallData is cd){
				times cd:args:length() { (Int is ai)
					if { isRecoverableErrorKind(expr: cd:args:get(index: ai):value) } then {
						hit: true;
					}
				}
			}
		] default {}
		return hit;
	}

	replace Function is checkStatement(Statement is stmt, [LintIssue] is issues){
		local Int is prevLine: currentLine;
		if { stmt:line > 0 } then { currentLine: stmt:line; }
		traverseStatement(stmt: stmt, issues: issues);
		currentLine: prevLine;
	}

	replace Function is checkExpression(Expression is expr, [LintIssue] is issues){
		match expr when [
			Expression:Call: local Function(CallData is cd){
				if { cd:name == 'raiseError' } then {
					local Boolean is recoverable: false;
					times cd:args:length() { (Int is ai)
						if { isRecoverableErrorKind(expr: cd:args:get(index: ai):value) } then {
							recoverable: true;
						}
					}
					if { recoverable } then {
						local Int is ln: if({ expr:line > 0 }, { expr:line }, { currentLine });
						issues:push(item: LintIssue(
							line: ln,
							isWarning: isWarning(),
							message: "Recoverable domain error passed to 'raiseError'; return 'Result[T, E]' instead and reserve 'raiseError' for unrecoverable faults."
						));
					}
				}
			}
		] default {}
		traverseExpression(expr: expr, issues: issues);
	}
}
