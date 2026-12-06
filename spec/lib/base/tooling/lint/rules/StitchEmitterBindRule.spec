#! Package base:tooling:lint:rules
#! Encourages passing reactive emitters directly as union widget props in `base:stitch` views
#! instead of retired `bind*` helpers or single-setter `collect(onEmit: ...)` boilerplate.

Class of LintRule is StitchEmitterBindRule{
	replace [String] is namespace: ['base', 'tooling', 'lint', 'rules'];

	replace [[String]] is using: [
		['base', 'tooling', 'lint', LintRule],
		['base', 'tooling', 'lint', LintIssue],
		['base', 'compiler', 'ast', ClassInfo],
		['base', 'compiler', 'ast', Member],
		['base', 'compiler', 'ast', MemberKind],
		['base', 'compiler', 'ast', Statement],
		['base', 'compiler', 'ast', Expression],
		['base', 'compiler', 'ast', CallData],
		['base', 'compiler', 'ast', NamedArg],
		['base', 'sys', as Loops()],
		['base', 'sys', as Conditional()]
	];

	local Boolean is inStitchFramework: false;

	replace Function of String is id(){
		return 'stitch-emitter-bind';
	}

	replace Function of String is description(){
		return 'Flags retired bind* helpers and single-setter emitter:collect(...) calls that can be passed directly as widget props.';
	}

	replace Function of Boolean is isWarning(){
		return false;
	}

	local Function of Boolean is isFrameworkNamespace(ClassInfo is classDef){
		local Boolean is res: false;
		while([Int is mi: 0], { mi < classDef:members:length() }, {
			local Member is m: classDef:members:get(index: mi);
			if({ m:name == 'namespace' && m:hasInit }, {
				match(on: m:initExpr, when: [
					Expression:ArrayLit: local Function([Expression] is items){
						if({ items:length() >= 2 }, {
							local String is s0: '';
							local String is s1: '';
							match(on: items:get(index: 0), when: [
								Expression:StringLit: local Function(String is v){ s0: v; }
							], default: {});
							match(on: items:get(index: 1), when: [
								Expression:StringLit: local Function(String is v){ s1: v; }
							], default: {});
							if({ s0 == 'base' && (s1 == 'stitch' || s1 == 'signal' || s1 == 'scrap' || s1 == 'suit') }, {
								res: true;
							});
						});
					}
				], default: {});
			});
			mi++;
		});
		return res;
	}

	local Function of Boolean is isRetiredBindHelper(String is name){
		return match(on: name, when: [
			['bindText', 'bindEnabled', 'bindVisible', 'bindChecked', 'bindValue', 'bindLabel', 'bindTitle', 'bindProgress', 'bindItems', 'bindSelected']: { true },
			else: { false }
		]);
	}

	local Function of Boolean is isWidgetPropSetter(String is name){
		return match(on: name, when: [
			['setText', 'setVisible', 'setEnabled', 'setChecked', 'setValue', 'setLabel', 'setTitle', 'setProgress']: { true },
			else: { false }
		]);
	}

	local Function of String is singleSetterCallName([Statement] is body){
		if({ body:length() != 1 }, {
			return '';
		});
		local String is found: '';
		match(on: body:get(index: 0), when: [
			Statement:Expr: local Function(Expression is e){
				match(on: e, when: [
					Expression:Call: local Function(CallData is cd){
						if({ !cd:isBareCall && isWidgetPropSetter(name: cd:name) }, {
							found: cd:name;
						});
					}
				], default: {});
			}
		], default: {});
		return found;
	}

	replace Function is checkClass(ClassInfo is classDef, [LintIssue] is issues){
		local Boolean is prev: inStitchFramework;
		inStitchFramework: isFrameworkNamespace(classDef: classDef);
		if({ !inStitchFramework }, {
			traverseClass(classDef: classDef, issues: issues);
		});
		inStitchFramework: prev;
	}

	replace Function is checkExpression(Expression is expr, [LintIssue] is issues){
		match(on: expr, when: [
			Expression:Call: local Function(CallData is cd){
				if({ isRetiredBindHelper(name: cd:name) }, {
					issues:push(item: LintIssue(
						line: expr:line,
						isWarning: isWarning(),
						message: "Retired helper '" . cd:name . "(...)'; pass the emitter directly as a widget prop instead."
					));
				});
				if({ !cd:isBareCall && cd:name == 'collect' && cd:args:length() == 1 }, {
					match(on: cd:args:get(index: 0):value, when: [
						Expression:AnonFn: local Function(Type is _rt, [Parameter] is _ps, [Statement] is body){
							local String is setter: singleSetterCallName(body: body);
							if({ setter != '' }, {
								issues:push(item: LintIssue(
									line: expr:line,
									isWarning: isWarning(),
									message: "Single-setter 'collect' calling '" . setter . "(...)'; pass the emitter directly as a widget prop if supported."
								));
							});
						}
					], default: {});
				});
			}
		], default: {});
		traverseExpression(expr: expr, issues: issues);
	}
}
