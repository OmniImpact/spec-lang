#! Package base:tooling:lint:rules
#! Flags boilerplate `init` constructors that only assign parameters to same-named fields
#! and can rely on Spec's auto-constructor instead.

Class of LintRule is AutoInitRule{
	replace [String] is namespace: ['base', 'tooling', 'lint', 'rules'];

	replace [[String]] is using: [
		['base', 'tooling', 'lint', LintRule],
		['base', 'tooling', 'lint', LintIssue],
		['base', 'compiler', 'ast', ClassInfo],
		['base', 'compiler', 'ast', Member],
		['base', 'compiler', 'ast', MemberKind],
		['base', 'compiler', 'ast', Parameter],
		['base', 'compiler', 'ast', Statement],
		['base', 'compiler', 'ast', Expression],
		['base', 'struct', Map],
		['base', 'sys', as Loops()],
		['base', 'sys', as Conditional()]
	];

	replace Function of String is id(){
		return 'auto-init';
	}

	replace Function of String is description(){
		return "Flags boilerplate 'init' constructors that only assign parameters to same-named fields.";
	}

	replace Function of Boolean is isWarning(){
		return false;
	}

	local Function of String is selfFieldName(Expression is target){
		local String is name: '';
		match(on: target, when: [
			Expression:Ident: local Function(String is n){
				name: n;
			},
			Expression:FieldAccess: local Function(Expression is recv, String is field){
				match(on: recv, when: [
					Expression:Ident: local Function(String is rn){
						if({ rn == ':' }, { name: field; });
					}
				], default: {});
			},
			Expression:Path: local Function([String] is segs){
				if({ segs:length() == 2 && segs:get(index: 0) == ':' }, {
					name: segs:get(index: 1);
				});
			}
		], default: {});
		return name;
	}

	local Function of String is bareIdentName(Expression is expr){
		local String is name: '';
		match(on: expr, when: [
			Expression:Ident: local Function(String is n){
				name: n;
			}
		], default: {});
		return name;
	}

	replace Function is checkClass(ClassInfo is classDef, [LintIssue] is issues){
		local Map of String to String is fields: Map();
		while([Int is fi: 0], { fi < classDef:members:length() }, {
			local Member is fm: classDef:members:get(index: fi);
			if({ fm:kind == MemberKind:FIELD && fm:name != 'namespace' && fm:name != 'using' }, {
				fields:set(key: fm:name, value: '1');
			});
			fi++;
		});

		while([Int is mi: 0], { mi < classDef:members:length() }, {
			local Member is m: classDef:members:get(index: mi);
			if({ m:kind == MemberKind:METHOD && m:name == 'init' && m:params:length() > 0 && m:body:length() > 0 }, {
				local Map of String to String is paramNames: Map();
				local Boolean is allParamsMatchFields: true;
				while([Int is pi: 0], { pi < m:params:length() }, {
					local String is pn: m:params:get(index: pi):name;
					paramNames:set(key: pn, value: '1');
					if({ !fields:has(key: pn) }, {
						allParamsMatchFields: false;
					});
					pi++;
				});

				if({ allParamsMatchFields }, {
					local Boolean is allFieldAssigns: true;
					while([Int is si: 0], { si < m:body:length() }, {
						local Boolean is okStmt: false;
						match(on: m:body:get(index: si), when: [
							Statement:Assign: local Function(Expression is lhs, Expression is rhs){
								local String is fName: selfFieldName(target: lhs);
								local String is pName: bareIdentName(expr: rhs);
								if({ fName != '' && fName == pName && fields:has(key: fName) && paramNames:has(key: pName) }, {
									okStmt: true;
								});
							}
						], default: {});
						if({ !okStmt }, {
							allFieldAssigns: false;
						});
						si++;
					});

					if({ allFieldAssigns }, {
						issues:push(item: LintIssue(
							line: m:line,
							isWarning: isWarning(),
							message: "Constructor 'init' only assigns parameters to same-named fields; remove it to use Spec's auto-constructor."
						));
					});
				});
			});
			if({ m:kind == MemberKind:CLASS }, {
				checkClass(classDef: m:nestedClass, issues: issues);
			});
			mi++;
		});
	}
}
