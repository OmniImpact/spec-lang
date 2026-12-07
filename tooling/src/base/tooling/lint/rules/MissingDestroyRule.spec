#! Package base:tooling:lint:rules
#! Warns when a class allocates raw memory (`Mem:alloc`/`Mem:calloc`) into a field without defining `destroy()`.

Class of LintRule is MissingDestroyRule{
	replace [String] is namespace: ['base', 'tooling', 'lint', 'rules'];

	merge [[String]] is using: [
		['base', 'tooling', 'lint', LintRule]
	];

	replace Function of String is id(){
		return 'missing-destroy-for-raw-handle';
	}

	replace Function of String is description(){
		return "Warns when a class stores raw Mem:alloc/Mem:calloc handles in fields without a 'destroy()' method.";
	}

	replace Function of Boolean is isWarning(){
		return true;
	}

	local Function of Boolean is isMemAllocCall(Expression is expr){
		local Boolean is ok: false;
		match(on: expr, when: [
			Expression:Call: local Function(CallData is cd){
				if({ !cd:isBareCall && (cd:name == 'alloc' || cd:name == 'calloc') }, {
					match(on: cd:target, when: [
						Expression:Ident: local Function(String is t){
							if({ t == 'Mem' }, { ok: true; });
						}
					], default: {});
				});
			}
		], default: {});
		return ok;
	}

	local Function of String is targetFieldName(Expression is expr){
		local String is res: '';
		match(on: expr, when: [
			Expression:Ident: local Function(String is n){ res: n; },
			Expression:FieldAccess: local Function(Expression is _t, String is f){ res: f; },
			Expression:Path: local Function([String] is segs){
				if({ segs:length() == 2 && segs:get(index: 0) == ':' }, { res: segs:get(index: 1); });
			}
		], default: {});
		return res;
	}

	replace Function is checkClass(ClassInfo is classDef, [LintIssue] is issues){
		local Map of String to String is classFields: Map();
		local Boolean is hasDestroy: false;
		local Int is mi: 0;
		while({ mi < classDef:members:length() }, {
			local Member is m: classDef:members:get(index: mi);
			if({ m:kind == MemberKind:FIELD && m:name != 'namespace' && m:name != 'using' }, {
				classFields:set(key: m:name, value: '1');
			});
			if({ m:kind == MemberKind:METHOD && m:name == 'destroy' }, {
				hasDestroy: true;
			});
			if({ m:kind == MemberKind:CLASS }, {
				checkClass(classDef: m:nestedClass, issues: issues);
			});
			mi++;
		});

		if({ hasDestroy }, { return; });

		mi: 0;
		while({ mi < classDef:members:length() }, {
			local Member is m: classDef:members:get(index: mi);
			if({ m:kind == MemberKind:METHOD }, {
				local Int is si: 0;
				while({ si < m:body:length() }, {
					match(on: m:body:get(index: si), when: [
						Statement:Assign: local Function(Expression is lhs, Expression is rhs){
							local String is fn: targetFieldName(expr: lhs);
							if({ fn != '' && classFields:has(key: fn) && isMemAllocCall(expr: rhs) }, {
								issues:push(item: LintIssue(
									line: m:body:get(index: si):line,
									isWarning: isWarning(),
									message: "Class '{{classDef:name}}' stores 'Mem:alloc'/'Mem:calloc' in field '{{fn}}' without defining 'destroy()'."
								));
							});
						}
					], default: {});
					si++;
				});
			});
			mi++;
		});
	}
}
