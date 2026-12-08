#! Package base:tooling:lint:rules
#! Flags discarded calls to Result-returning functions whose error path would be silently ignored.

Class of LintRule is DiscardedResultRule{
	replace [String] is namespace: ['base', 'tooling', 'lint', 'rules'];

	merge [[String]] is using: [
		['base', 'tooling', 'lint', LintRule]
	];

	local Int is currentLine: 0;

	replace Function of String is id(){
		return 'discarded-result';
	}

	replace Function of String is description(){
		return "Flags discarded Result-returning calls that silently drop potential errors.";
	}

	replace Function of Boolean is isWarning(){
		return true;
	}

	local Function of Boolean is isResultReturningCallName(String is nm){
		return nm == 'fileReadResult' || nm == 'fileWriteResult' || nm == 'openResult'
			|| nm == 'sendResult' || nm == 'getResult' || nm == 'postResult'
			|| nm == 'parseMapResult' || nm == 'parseArrayResult' || nm == 'parseResult'
			|| nm == 'decodeResult' || nm == 'readResult' || nm == 'writeResult';
	}

	replace Function is checkStatement(Statement is stmt, [LintIssue] is issues){
		local Int is prevLine: currentLine;
		if { stmt:line > 0 } then { currentLine: stmt:line; }
		match stmt when [
			Statement:Expr: local Function(Expression is e){
				match e when [
					Expression:Call: local Function(CallData is cd){
						if { isResultReturningCallName(nm: cd:name) } then {
							local Int is ln: if({ e:line > 0 }, { e:line }, { currentLine });
							issues:push(item: LintIssue(
								line: ln,
								isWarning: isWarning(),
								message: "Discarded Result from '{{cd:name}}'; propagate with ':try()', handle with 'match', or use a 'default:' overload."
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
