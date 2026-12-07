#! Package base:tooling:lint:rules
#! Flags boilerplate `init` constructors that only assign parameters to same-named fields
#! and can rely on Spec's auto-constructor instead.

Class of LintRule is AutoInitRule{
	replace [String] is namespace: ['base', 'tooling', 'lint', 'rules'];

	merge [[String]] is using: [
		['base', 'tooling', 'lint', LintRule],
		['base', 'compiler', 'ast', Parameter],
		['base', 'compiler', 'lexer', Keyword]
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
						if { rn == ':' } then { name: field; }
					}
				], default: {});
			},
			Expression:Path: local Function([String] is segs){
				if { segs:length() == 2 && segs:get(index: 0) == ':' } then {
					name: segs:get(index: 1);
				}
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

	local Function of Boolean is isNonZeroDefault(Expression is expr){
		local Boolean is nonZero: false;
		match(on: expr, when: [
			Expression:BoolLit: local Function(Boolean is b){
				if { b } then { nonZero: true; }
			},
			Expression:NumberLit: local Function(Int is val, String is _t){
				if { val != 0 } then { nonZero: true; }
			},
			Expression:FloatLit: local Function(String is txt){
				if { txt != '0.0' && txt != '0' } then { nonZero: true; }
			},
			Expression:StringLit: local Function(String is v){
				if { v != '' } then { nonZero: true; }
			},
			Expression:Call: local Function(CallData is _cd){
				nonZero: true;
			}
		], default: {});
		return nonZero;
	}

	replace Function is checkClass(ClassInfo is classDef, [LintIssue] is issues){
		if { classDef:baseClass != '' && classDef:baseClass != 'Class' } then {
			return;
		}
		local Map of String is fields: Map();
		local Boolean is hasUninitializedField: false;
		local Int is initCount: 0;
		while([Int is fi: 0], { fi < classDef:members:length() }, {
			local Member is fm: classDef:members:get(index: fi);
			if({ fm:kind == MemberKind:FIELD && fm:name != 'namespace' && fm:name != 'using' && !fm:hasModifier(kw: Keyword:LOCAL) &&
				!fm:hasModifier(kw: Keyword:HELD) }, {
				fields:set(key: fm:name, value: '1');
				if { !fm:hasInit } then { hasUninitializedField: true; }
			});
			if { fm:kind == MemberKind:METHOD && fm:name == 'init' } then {
				initCount++;
			}
			fi++;
		});
		if { hasUninitializedField } then { return; }

		while([Int is mi: 0], { mi < classDef:members:length() }, {
			local Member is m: classDef:members:get(index: mi);
			if { initCount == 1 && m:kind == MemberKind:METHOD && m:name == 'init' && m:params:length() > 0 && m:body:length() > 0 } then {
				local Map of String is paramNames: Map();
				local Boolean is allParamsMatchFields: true;
				while([Int is pi: 0], { pi < m:params:length() }, {
					local Parameter is p: m:params:get(index: pi);
					local String is pn: p:name;
					paramNames:set(key: pn, value: '1');
					if { !fields:has(key: pn) || (p:hasDefault && isNonZeroDefault(expr: p:defaultExpr)) } then {
						allParamsMatchFields: false;
					}
					pi++;
				});

				if { allParamsMatchFields } then {
					local Boolean is allFieldAssigns: true;
					while([Int is si: 0], { si < m:body:length() }, {
						local Boolean is okStmt: false;
						match(on: m:body:get(index: si), when: [
							Statement:Assign: local Function(Expression is lhs, Expression is rhs){
								local String is fName: selfFieldName(target: lhs);
								local String is pName: bareIdentName(expr: rhs);
								if { fName != '' && fName == pName && fields:has(key: fName) && paramNames:has(key: pName) } then {
									okStmt: true;
								}
							}
						], default: {});
						if { !okStmt } then {
							allFieldAssigns: false;
						}
						si++;
					});

					if { allFieldAssigns } then {
						issues:push(item: LintIssue(
							line: m:line,
							isWarning: isWarning(),
							message: "Constructor 'init' only assigns parameters to same-named fields; remove it to use Spec's auto-constructor."
						));
					}
				}
			}
			if { m:kind == MemberKind:CLASS } then {
				checkClass(classDef: m:nestedClass, issues: issues);
			}
			mi++;
		});
	}
}
