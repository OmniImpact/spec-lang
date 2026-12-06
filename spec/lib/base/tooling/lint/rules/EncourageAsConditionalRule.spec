#! Package base:tooling:lint:rules
#! Flags explicit calls to Conditional methods, encouraging the 'as Conditional()' import.

Class of LintRule is EncourageAsConditionalRule{
	replace [String] is namespace: ['base', 'tooling', 'lint', 'rules'];

	replace [[String]] is using: [
		['base', 'tooling', 'lint', LintRule],
		['base', 'tooling', 'lint', LintIssue],
		['base', 'compiler', 'ast', Expression],
		['base', 'compiler', 'ast', CallData],
		['base', 'compiler', 'ast', ClassInfo],
		['base', 'compiler', 'ast', Member],
		['base', 'compiler', 'ast', MemberKind],
		['base', 'compiler', 'lexer', Keyword],
		['base', 'struct', Array],
		['base', 'sys', as Conditional()],
		['base', 'sys', as Loops()]
	];

	local String is currentClass: '';

	replace Function is init(){
		:currentClass: '';
	}

	replace Function of String is id(){
		return 'encourage-as-conditional';
	}

	replace Function of String is description(){
		return 'Flags qualified calls to Conditional methods, encouraging bare syntax with \'as Conditional()\'.';
	}

	replace Function of Boolean is isWarning(){
		return false;
	}

	replace Function is checkClass(ClassInfo is classDef, [LintIssue] is issues){
		:currentClass: classDef:name;
		# Exclude Conditional definition itself, compiler-synthesized Enums, and held methods (no instance ':')
		if({ :currentClass != 'Conditional' && classDef:baseClass != 'Enum' }, {
			times(count: classDef:members:length(), worker: local Function(Int is mi){
				local Member is m: classDef:members:get(index: mi);
				if({ m:kind == MemberKind:METHOD && !m:hasModifier(kw: Keyword:HELD) }, {
					times(count: m:body:length(), worker: local Function(Int is si){
						:checkStatement(stmt: m:body:get(index: si), issues: issues);
					});
				});
				if({ m:kind == MemberKind:CLASS }, {
					:checkClass(classDef: m:nestedClass, issues: issues);
				});
			});
		});
	}

	replace Function is checkExpression(Expression is expr, [LintIssue] is issues){
		match(on: expr, when: [
			Expression:Call: local Function(CallData is cd){
				local String is targetName: :extractTargetName(target: cd:target);
				if({ targetName == 'Conditional' }, {
					local String is msg: 'Direct call to \'Conditional:' . cd:name . '\': import \'as Conditional()\' in using and use bare \'' . cd:name . '(...)\'.';
					issues:push(item: LintIssue:init(line: expr:line, isWarning: false, message: msg));
				});
			}
		], default: {});

		:traverseExpression(expr: expr, issues: issues);
	}
}
