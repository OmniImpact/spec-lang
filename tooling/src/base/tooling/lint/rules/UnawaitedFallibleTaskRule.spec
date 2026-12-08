#! Package base:tooling:lint:rules
#! Flags discarded async Task-returning network calls whose failure could go unobserved.

Class of LintRule is UnawaitedFallibleTaskRule{
	replace [String] is namespace: ['base', 'tooling', 'lint', 'rules'];

	merge [[String]] is using: [
		['base', 'tooling', 'lint', LintRule]
	];

	local Int is currentLine: 0;

	replace Function of String is id(){
		return 'unawaited-fallible-task';
	}

	replace Function of String is description(){
		return "Flags discarded async Task-returning calls whose Result or error may go unobserved.";
	}

	replace Function of Boolean is isWarning(){
		return true;
	}

	local Function of Boolean is isFallibleTaskCall(CallData is cd){
		local String is tgt: extractTargetName(target: cd:target);
		if { tgt == 'Http' && (cd:name == 'get' || cd:name == 'post' || cd:name == 'request' || cd:name == 'getResult' || cd:name == 'postResult' || cd:name == 'requestResult') } then {
			return true;
		}
		return cd:name:endsWith(suffix: 'Async') || cd:name:endsWith(suffix: 'Task');
	}

	replace Function is checkStatement(Statement is stmt, [LintIssue] is issues){
		local Int is prevLine: currentLine;
		if { stmt:line > 0 } then { currentLine: stmt:line; }
		match stmt when [
			Statement:Expr: local Function(Expression is e){
				match e when [
					Expression:Call: local Function(CallData is cd){
						if { isFallibleTaskCall(cd: cd) } then {
							local Int is ln: if({ e:line > 0 }, { e:line }, { currentLine });
							issues:push(item: LintIssue(
								line: ln,
								isWarning: isWarning(),
								message: "Discarded async Task from '{{cd:name}}'; bind and await the Task so failures are observed."
							));
						}
					}
				] default {}
			}
		] default {}
		traverseStatement(stmt: stmt, issues: issues);
		currentLine: prevLine;
	}
}
