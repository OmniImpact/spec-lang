#! Package base:tooling:lint:rules
#! Flags `local` variables declared in a method that are never read.

Class of LintRule is UnusedLocalRule{
	replace [String] is namespace: ['base', 'tooling', 'lint', 'rules'];

	merge [[String]] is using: [
		['base', 'tooling', 'lint', LintRule]
	];

	replace Function of String is id(){
		return 'unused-local';
	}

	replace Function of String is description(){
		return "Flags declared 'local' variables (not prefixed with '_') that are never read.";
	}

	replace Function of Boolean is isWarning(){
		return false;
	}

	local Function is markExprReads(Expression is expr, Map of String is reads){
		match expr when [
			Expression:Ident: local Function(String is n){
				reads:set(key: n, value: '1');
			},
			Expression:Path: local Function([String] is segs){
				if { segs:length() > 0 } then {
					reads:set(key: segs:get(index: 0), value: '1');
				}
			},
			Expression:Call: local Function(CallData is cd){
				local Boolean is bareCall: match(on: cd:target, when: [
					Expression:Ident: local Function of Boolean(String is n){ return n == '' || n == ':' || n == 'this' || n == 'self'; },
					Expression:Path: { false },
					Expression:Call: { false },
					Expression:FieldAccess: { false },
					Expression:Index: { false },
					Expression:Cast: { false }
				], default: { true });
				if { bareCall && cd:name != '' } then {
					reads:set(key: cd:name, value: '1');
				}
				markExprReads(expr: cd:target, reads: reads);
				local Int is ai: 0;
				while { ai < cd:args:length() } {
					markExprReads(expr: cd:args:get(index: ai):value, reads: reads);
					ai++;
				}
			},
			Expression:Binary: local Function(String is _op, Expression is l, Expression is r){
				markExprReads(expr: l, reads: reads);
				markExprReads(expr: r, reads: reads);
			},
			Expression:Unary: local Function(String is _op, Expression is operand){
				markExprReads(expr: operand, reads: reads);
			},
			Expression:FieldAccess: local Function(Expression is t, String is _f){
				markExprReads(expr: t, reads: reads);
			},
			Expression:Index: local Function(Expression is t, Expression is idx){
				markExprReads(expr: t, reads: reads);
				markExprReads(expr: idx, reads: reads);
			},
			Expression:Cast: local Function(Expression is t, String is _tt, [Expression] is args){
				markExprReads(expr: t, reads: reads);
				local Int is ai: 0;
				while { ai < args:length() } {
					markExprReads(expr: args:get(index: ai), reads: reads);
					ai++;
				}
			},
			Expression:ArrayLit: local Function([Expression] is items){
				local Int is ii: 0;
				while { ii < items:length() } {
					markExprReads(expr: items:get(index: ii), reads: reads);
					ii++;
				}
			},
			Expression:MapLit: local Function([Expression] is ks, [Expression] is vs){
				local Int is ki: 0;
				while { ki < ks:length() } {
					markExprReads(expr: ks:get(index: ki), reads: reads);
					ki++;
				}
				local Int is vi: 0;
				while { vi < vs:length() } {
					markExprReads(expr: vs:get(index: vi), reads: reads);
					vi++;
				}
			},
			Expression:AnonFn: local Function(Type is _rt, [Parameter] is _ps, [Statement] is body){
				local Int is si: 0;
				while { si < body:length() } {
					markStmtReads(stmt: body:get(index: si), reads: reads);
					si++;
				}
			},
			Expression:AnonClass: local Function(ClassInfo is _anonCls, [NamedArg] is inputArgs){
				times inputArgs:length() { (Int is ai)
					markExprReads(expr: inputArgs:get(index: ai):value, reads: reads);
				}
			}
		] default {}
	}

	local Function is markStmtReads(Statement is stmt, Map of String is reads){
		match stmt when [
			Statement:VarDecl: local Function([String] is _m, Type is _t, String is _vn, Expression is ie, Boolean is hi){
				if { hi } then { markExprReads(expr: ie, reads: reads); }
			},
			Statement:Assign: local Function(Expression is lhs, Expression is rhs){
				# Only count rhs (and non-bare lhs targets like arr[i] or obj:field).
				match lhs when [
					Expression:Ident: local Function(String is _n){},
					Expression:Path: local Function([String] is segs){
						if { segs:length() > 1 } then {
							reads:set(key: segs:get(index: 0), value: '1');
						}
					},
					Expression:FieldAccess: local Function(Expression is t, String is _f){ markExprReads(expr: t, reads: reads); },
					Expression:Index: local Function(Expression is t, Expression is idx){
						markExprReads(expr: t, reads: reads);
						markExprReads(expr: idx, reads: reads);
					}
				] default {}
				markExprReads(expr: rhs, reads: reads);
			},
			Statement:Expr: local Function(Expression is e){
				markExprReads(expr: e, reads: reads);
			},
			Statement:Return: local Function(Expression is e, Boolean is he){
				if { he } then { markExprReads(expr: e, reads: reads); }
			},
			Statement:Forward: local Function([NamedArg] is forwardArgs){
				local Int is fi: 0;
				while { fi < forwardArgs:length() } {
					markExprReads(expr: forwardArgs:get(index: fi):value, reads: reads);
					fi++;
				}
			}
		] default {}
	}

	local Function is collectDeclStmts([Statement] is stmts, [String] is declNames, [Int] is declLines){
		local Int is si: 0;
		while { si < stmts:length() } {
			match stmts:get(index: si) when [
				Statement:VarDecl: local Function([String] is _m, Type is _t, String is vn, Expression is _ie, Boolean is _hi){
					if { !vn:startsWith(prefix: '_') } then {
						declNames:push(item: vn);
						declLines:push(item: stmts:get(index: si):line);
					}
				}
			] default {}
			si++;
		}
	}

	replace Function is checkClass(ClassInfo is classDef, [LintIssue] is issues){
		local Int is mi: 0;
		while { mi < classDef:members:length() } {
			local Member is m: classDef:members:get(index: mi);
			if { m:kind == MemberKind:METHOD } then {
				local [String] is declNames: [];
				local [Int] is declLines: [];
				local Map of String is reads: Map();
				collectDeclStmts(stmts: m:body, declNames: declNames, declLines: declLines);
				local Int is si: 0;
				while { si < m:body:length() } {
					markStmtReads(stmt: m:body:get(index: si), reads: reads);
					si++;
				}
				local Int is di: 0;
				while { di < declNames:length() } {
					local String is dn: declNames:get(index: di);
					if { !reads:has(key: dn) } then {
						issues:push(item: LintIssue(
							line: declLines:get(index: di),
							isWarning: isWarning(),
							message: "Local variable '{{dn}}' is declared but never read."
						));
					}
					di++;
				}
			}
			if { m:kind == MemberKind:CLASS } then {
				checkClass(classDef: m:nestedClass, issues: issues);
			}
			mi++;
		}
	}
}
