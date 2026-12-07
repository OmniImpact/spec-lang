#! Package base:tooling:lint:rules
#! Flags `if({ m:has(key: k) }, { ... m:get(key: k) ... })` double map lookups.

Class of LintRule is RepeatedMapLookupRule{
	replace [String] is namespace: ['base', 'tooling', 'lint', 'rules'];

	merge [[String]] is using: [
		['base', 'tooling', 'lint', LintRule]
	];

	replace Function of String is id(){
		return 'repeated-map-lookup';
	}

	replace Function of String is description(){
		return "Flags 'if({ m:has(key: k) }, { ... m:get(key: k) ... })' double hash lookups.";
	}

	replace Function of Boolean is isWarning(){
		return false;
	}

	local Function of String is identName(Expression is expr){
		local String is res: '';
		match(on: expr, when: [
			Expression:Ident: local Function(String is n){ res: n; }
		], default: {});
		return res;
	}

	local Function is collectMapCalls(Expression is expr, String is methodName, [String] is outKeys){
		match(on: expr, when: [
			Expression:Call: local Function(CallData is cd){
				if { !cd:isBareCall && cd:name == methodName && cd:args:length() >= 1 } then {
					local String is recv: identName(expr: cd:target);
					local String is arg0: identName(expr: cd:args:get(index: 0):value);
					if { recv != '' && arg0 != '' } then {
						outKeys:push(item: "{{recv}}:{{arg0}}");
					}
				}
				local Int is ai: 0;
				while { ai < cd:args:length() } {
					collectMapCalls(expr: cd:args:get(index: ai):value, methodName: methodName, outKeys: outKeys);
					ai++;
				}
			},
			Expression:Binary: local Function(String is _op, Expression is l, Expression is r){
				collectMapCalls(expr: l, methodName: methodName, outKeys: outKeys);
				collectMapCalls(expr: r, methodName: methodName, outKeys: outKeys);
			},
			Expression:Unary: local Function(String is _op, Expression is op){
				collectMapCalls(expr: op, methodName: methodName, outKeys: outKeys);
			}
		], default: {});
	}

	local Function of Boolean is blockHasGet(Expression is expr, String is pairKey){
		local Boolean is found: false;
		match(on: expr, when: [
			Expression:AnonFn: local Function(Type is _rt, [Parameter] is _ps, [Statement] is body){
				local [String] is gets: [];
				local Int is si: 0;
				while { si < body:length() } {
					match(on: body:get(index: si), when: [
						Statement:Expr: local Function(Expression is e){ collectMapCalls(expr: e, methodName: 'get', outKeys: gets); },
						Statement:VarDecl: local Function([String] is _m, Type is _t, String is _vn, Expression is ie, Boolean is hi){
							if { hi } then { collectMapCalls(expr: ie, methodName: 'get', outKeys: gets); }
						},
						Statement:Assign: local Function(Expression is _t, Expression is v){ collectMapCalls(expr: v, methodName: 'get', outKeys: gets); },
						Statement:Return: local Function(Expression is e, Boolean is he){
							if { he } then { collectMapCalls(expr: e, methodName: 'get', outKeys: gets); }
						}
					], default: {});
					si++;
				}
				local Int is gi: 0;
				while { !found && gi < gets:length() } {
					if { gets:get(index: gi) == pairKey } then { found: true; }
					gi++;
				}
			}
		], default: {});
		return found;
	}

	replace Function is checkExpression(Expression is expr, [LintIssue] is issues){
		match(on: expr, when: [
			Expression:Call: local Function(CallData is cd){
				if { cd:name == 'if' && cd:args:length() >= 2 } then {
					local [String] is hasKeys: [];
					match(on: cd:args:get(index: 0):value, when: [
						Expression:AnonFn: local Function(Type is _rt, [Parameter] is _ps, [Statement] is body){
							if { body:length() == 1 } then {
								match(on: body:get(index: 0), when: [
									Statement:Expr: local Function(Expression is ce){
										collectMapCalls(expr: ce, methodName: 'has', outKeys: hasKeys);
									}
								], default: {});
							}
						}
					], default: {});
					if { hasKeys:length() > 0 } then {
						local Expression is thenBr: cd:args:get(index: 1):value;
						local Int is hi: 0;
						local Boolean is reported: false;
						while { !reported && hi < hasKeys:length() } {
							if { blockHasGet(expr: thenBr, pairKey: hasKeys:get(index: hi)) } then {
								reported: true;
								issues:push(item: LintIssue(
									line: expr:line,
									isWarning: isWarning(),
									message: "Double map lookup ('has' followed by 'get'); consider 'get(..., default: ...)'."
								));
							}
							hi++;
						}
					}
				}
			}
		], default: {});
		traverseExpression(expr: expr, issues: issues);
	}
}
