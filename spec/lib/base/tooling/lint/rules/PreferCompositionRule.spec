#! Package base:tooling:lint:rules
#! Flags imperative `addChild` / `addWidget` / `addPanel` / `addRow` layout building
#! when declarative composition (`children: Array([...])` or `setChildren(...)`) can be used.

Class of LintRule is PreferCompositionRule{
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
		['base', 'struct', Map],
		['base', 'sys', as Loops()],
		['base', 'sys', as Conditional()]
	];

	local Map of String to String is localVars: Map();

	replace Function of String is id(){
		return 'prefer-composition';
	}

	replace Function of String is description(){
		return "Flags imperative 'addChild(...)' layout mutations when declarative composition can be used.";
	}

	replace Function of Boolean is isWarning(){
		return false;
	}

	local Function of Boolean is isLayoutFrameworkNamespace(ClassInfo is classDef){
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
							if({ s0 == 'base' && (s1 == 'suit' || s1 == 'scrap' || s1 == 'stitch' || s1 == 'wardrobe') }, {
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

	local Function of Boolean is isImperativeChildMethod(String is name){
		return match(on: name, when: [
			['addChild', 'addWidget', 'addPanel', 'addRow']: { true },
			else: { false }
		]);
	}

	replace Function is checkClass(ClassInfo is classDef, [LintIssue] is issues){
		if({ isLayoutFrameworkNamespace(classDef: classDef) }, {
			return;
		});
		while([Int is mi: 0], { mi < classDef:members:length() }, {
			local Member is m: classDef:members:get(index: mi);
			if({ m:kind == MemberKind:METHOD && m:name != 'addChild' }, {
				localVars: Map();
				while([Int is si: 0], { si < m:body:length() }, {
					match(on: m:body:get(index: si), when: [
						Statement:VarDecl: local Function([String] is _mods, Type is _t, String is varName, Expression is _init, Boolean is _hasInit){
							localVars:set(key: varName, value: '1');
						}
					], default: {});
					checkStatement(stmt: m:body:get(index: si), issues: issues);
					si++;
				});
			});
			if({ m:kind == MemberKind:CLASS }, {
				checkClass(classDef: m:nestedClass, issues: issues);
			});
			mi++;
		});
	}

	replace Function is checkExpression(Expression is expr, [LintIssue] is issues){
		match(on: expr, when: [
			Expression:Call: local Function(CallData is cd){
				if({ !cd:isBareCall && isImperativeChildMethod(name: cd:name) }, {
					local String is recv: extractTargetName(target: cd:target);
					if({ recv != '' && localVars:has(key: recv) }, {
						issues:push(item: LintIssue(
							line: expr:line,
							isWarning: isWarning(),
							message: "Prefer declarative composition ('children: Array([...])') when constructing '" . recv . "' instead of imperative '" . cd:name . "(...)'."
						));
					}, {
						issues:push(item: LintIssue(
							line: expr:line,
							isWarning: isWarning(),
							message: "Prefer declarative composition ('children:' or 'setChildren(...)') instead of imperative '" . cd:name . "(...)'."
						));
					});
				});
			}
		], default: {});
		traverseExpression(expr: expr, issues: issues);
	}
}
