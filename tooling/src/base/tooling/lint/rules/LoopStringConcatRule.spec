#! Package base:tooling:lint:rules
#! Flags O(n^2) string concatenation (`s: s . ...;`) inside loops when `s` is declared outside the loop.

Class of LintRule is LoopStringConcatRule{
	replace [String] is namespace: ['base', 'tooling', 'lint', 'rules'];

	merge [[String]] is using: [
		['base', 'tooling', 'lint', LintRule]
	];

	replace Function of String is id(){
		return 'loop-string-concat';
	}

	replace Function of String is description(){
		return "Flags accumulating string concatenation ('s: s . ...') inside loops; prefer Buf or Array:join.";
	}

	replace Function of Boolean is isWarning(){
		return false;
	}

	local Function of Boolean is isLoopCall(String is name){
		return name == 'while' || name == 'times' || name == 'each' || name == 'forever' || name == 'repeat' || name == 'for';
	}

	local Function of String is identName(Expression is expr){
		local String is res: '';
		match(on: expr, when: [
			Expression:Ident: local Function(String is n){ res: n; }
		], default: {});
		return res;
	}

	local Function of Boolean is isSelfConcatRhs(Expression is expr, String is targetName){
		local Boolean is ok: false;
		match(on: expr, when: [
			Expression:Binary: local Function(String is op, Expression is l, Expression is r){
				if({ op == '.' }, {
					if({ identName(expr: l) == targetName || identName(expr: r) == targetName }, {
						ok: true;
					}, {
						ok: isSelfConcatRhs(expr: l, targetName: targetName) || isSelfConcatRhs(expr: r, targetName: targetName);
					});
				});
			}
		], default: {});
		return ok;
	}

	local Function is scanLoopBody([Statement] is stmts, Map of String to String is loopLocals, [LintIssue] is issues){
		local Int is si: 0;
		while({ si < stmts:length() }, {
			local Statement is st: stmts:get(index: si);
			match(on: st, when: [
				Statement:VarDecl: local Function([String] is _m, Type is _t, String is vn, Expression is _ie, Boolean is _hi){
					loopLocals:set(key: vn, value: '1');
				},
				Statement:Assign: local Function(Expression is lhs, Expression is rhs){
					local String is ln: identName(expr: lhs);
					if({ ln != '' && !loopLocals:has(key: ln) && isSelfConcatRhs(expr: rhs, targetName: ln) }, {
						issues:push(item: LintIssue(
							line: st:line,
							isWarning: isWarning(),
							message: "Loop string concatenation on '{{ln}}' is O(n^2); consider using Buf or Array:join."
						));
					});
				}
			], default: {});
			si++;
		});
	}

	local Function of String is classNamespace(ClassInfo is c){
		local Int is mi: 0;
		while({ mi < c:members:length() }, {
			local Member is m: c:members:get(index: mi);
			if({ m:name == 'namespace' && m:hasInit }, {
				local Array of String is segs: Array();
				match(on: m:initExpr, when: [
					Expression:ArrayLit: local Function([Expression] is items){
						local Int is ii: 0;
						while({ ii < items:length() }, {
							match(on: items:get(index: ii), when: [
								Expression:StringLit: local Function(String is v){ segs:add(item: v); }
							], default: {});
							ii++;
						});
					}
				], default: {});
				if({ segs:length() > 0 }, { return segs:join(separator: ':'); });
			});
			mi++;
		});
		return '';
	}

	replace Function is checkClass(ClassInfo is classDef, [LintIssue] is issues){
		if({ classNamespace(c: classDef) == 'base:core' || classDef:name == 'Array' }, {
			return;
		});
		traverseClass(classDef: classDef, issues: issues);
	}

	replace Function is checkExpression(Expression is expr, [LintIssue] is issues){
		match(on: expr, when: [
			Expression:Call: local Function(CallData is cd){
				if({ isLoopCall(name: cd:name) }, {
					local Int is ai: 0;
					while({ ai < cd:args:length() }, {
						local NamedArg is arg: cd:args:get(index: ai);
						if({ arg:name != 'cond' }, {
							match(on: arg:value, when: [
								Expression:AnonFn: local Function(Type is _rt, [Parameter] is _ps, [Statement] is body){
									local Map of String to String is loopLocals: Map();
									scanLoopBody(stmts: body, loopLocals: loopLocals, issues: issues);
								}
							], default: {});
						});
						ai++;
					});
				});
			}
		], default: {});
		traverseExpression(expr: expr, issues: issues);
	}
}
