#! Package base:tooling:lint:rules
#! Flags control-flow nesting deeper than 5 levels inside a method.

Class of LintRule is DeepNestingRule{
	replace [String] is namespace: ['base', 'tooling', 'lint', 'rules'];

	merge [[String]] is using: [
		['base', 'tooling', 'lint', LintRule]
	];

	local Int is maxDepthSeen: 0;
	local Int is deepestLine: 0;
	local Int is currentLine: 0;

	replace Function of String is id(){
		return 'deep-nesting';
	}

	replace Function of String is description(){
		return 'Flags control-flow nesting deeper than 5 levels inside a method.';
	}

	replace Function of Boolean is isWarning(){
		return false;
	}

	local Function of Boolean is isControlCall(String is name){
		return name == 'if' || name == 'unless' || name == 'while' || name == 'times' || name == 'each' || name == 'forever' || name == 'repeat' || name == 'for' || name == 'match';
	}

	local Function of Boolean is isElseIfBranch(NamedArg is arg, Int is argIndex, String is callName){
		if { callName != 'if' } then { return false; }
		if { arg:name != 'else' && !(arg:name == '' && argIndex == 2) } then { return false; }
		return match(on: arg:value, when: [
			Expression:AnonFn: local Function of Boolean(Type is _rt, [Parameter] is _ps, [Statement] is body){
				if { body:length() != 1 } then { return false; }
				return match(on: body:get(index: 0), when: [
					Statement:Expr: local Function of Boolean(Expression is e){
						return match(on: e, when: [
							Expression:Call: local Function of Boolean(CallData is inner){ return inner:name == 'if'; }
						], default: { false });
					}
				], default: { false });
			}
		], default: { false });
	}

	local Function is walkExpr(Expression is expr, Int is depth){
		match(on: expr, when: [
			Expression:Call: local Function(CallData is cd){
				local Int is nextDepth: depth;
				if { isControlCall(name: cd:name) } then {
					nextDepth: depth + 1;
					if { nextDepth > maxDepthSeen } then {
						maxDepthSeen: nextDepth;
						local Int is ln: if({ expr:line > 0 }, { expr:line }, { currentLine });
						if { ln > 0 } then { deepestLine: ln; }
					}
				}
				walkExpr(expr: cd:target, depth: depth);
				local Int is ai: 0;
				while { ai < cd:args:length() } {
					local NamedArg is arg: cd:args:get(index: ai);
					local Int is argDepth: if({ arg:name == 'cond' || isElseIfBranch(arg: arg, argIndex: ai, callName: cd:name) }, { depth }, { nextDepth });
					walkExpr(expr: arg:value, depth: argDepth);
					ai++;
				}
			},
			Expression:AnonFn: local Function(Type is _rt, [Parameter] is _ps, [Statement] is body){
				local Int is si: 0;
				while { si < body:length() } {
					walkStmt(stmt: body:get(index: si), depth: depth);
					si++;
				}
			},
			Expression:Binary: local Function(String is _op, Expression is l, Expression is r){
				walkExpr(expr: l, depth: depth);
				walkExpr(expr: r, depth: depth);
			}
		], default: {});
	}

	local Function is walkStmt(Statement is stmt, Int is depth){
		local Int is prevLine: currentLine;
		if { stmt:line > 0 } then { currentLine: stmt:line; }
		match(on: stmt, when: [
			Statement:VarDecl: local Function([String] is _m, Type is _t, String is _vn, Expression is ie, Boolean is hi){
				if { hi } then { walkExpr(expr: ie, depth: depth); }
			},
			Statement:Assign: local Function(Expression is _t, Expression is v){
				walkExpr(expr: v, depth: depth);
			},
			Statement:Expr: local Function(Expression is e){
				walkExpr(expr: e, depth: depth);
			},
			Statement:Return: local Function(Expression is e, Boolean is he){
				if { he } then { walkExpr(expr: e, depth: depth); }
			}
		], default: {});
		currentLine: prevLine;
	}

	replace Function is checkClass(ClassInfo is classDef, [LintIssue] is issues){
		local Int is mi: 0;
		while { mi < classDef:members:length() } {
			local Member is m: classDef:members:get(index: mi);
			if { m:kind == MemberKind:METHOD } then {
				maxDepthSeen: 0;
				deepestLine: m:line;
				local Int is si: 0;
				while { si < m:body:length() } {
					walkStmt(stmt: m:body:get(index: si), depth: 0);
					si++;
				}
				if { maxDepthSeen > 5 } then {
					issues:push(item: LintIssue(
						line: deepestLine,
						isWarning: isWarning(),
						message: "Control-flow nesting depth {{maxDepthSeen}} in '{{m:name}}' exceeds 5 levels; consider extracting helpers or early returns."
					));
				}
			}
			if { m:kind == MemberKind:CLASS } then {
				checkClass(classDef: m:nestedClass, issues: issues);
			}
			mi++;
		}
	}
}
