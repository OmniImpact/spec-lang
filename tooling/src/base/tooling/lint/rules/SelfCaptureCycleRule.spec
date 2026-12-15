#! Package base:tooling:lint:rules
#! Warns when an inline closure assigned to an object's field captures that same object (ARC reference cycle).

Class of LintRule is SelfCaptureCycleRule{
	replace [String] is namespace: ['base', 'tooling', 'lint', 'rules'];

	merge [[String]] is using: [
		['base', 'compiler', 'ast', Parameter],
		['base', 'tooling', 'lint', LintRule]
	];

	replace Function of String is id(){
		return 'self-capture-cycle';
	}

	replace Function of String is description(){
		return "Warns when an inline closure assigned to an object's field captures that same object (ARC reference cycle).";
	}

	replace Function of Boolean is isWarning(){
		return false;
	}

	local Function of Boolean is bodyCapturesIdent([Statement] is body, [Parameter] is params, String is targetName){
		local Map of Boolean is shadowed: Map();
		each params { (Parameter is p)
			shadowed:set(key: p:name, value: true);
		}
		if { shadowed:has(key: targetName) } then { return false; }

		local [Statement] is stmtWork: [];
		if { body:length() > 0 } then {
			downto (body:length() - 1) 0 { (Int is bi)
				stmtWork:push(item: body:get(index: bi));
			}
		}
		local [Expression] is exprWork: [];
		local Boolean is pendingShadow: false;

		while { stmtWork:length() > 0 || exprWork:length() > 0 } {
			if { exprWork:length() > 0 } then {
				local Expression is e: exprWork:pop();
				local Boolean is hit: false;
				match e when [
					Expression:Ident: local Function(String is n){
						if { n == targetName && !shadowed:has(key: targetName) } then { hit: true; }
					},
					Expression:Path: local Function([String] is segs){
						if { segs:length() > 0 && segs:get(index: 0) == targetName && !shadowed:has(key: targetName) } then { hit: true; }
					},
					Expression:FieldAccess: local Function(Expression is tgt, String is _fld){
						exprWork:push(item: tgt);
					},
					Expression:Index: local Function(Expression is tgt, Expression is idx){
						exprWork:push(item: tgt);
						exprWork:push(item: idx);
					},
					Expression:Call: local Function(CallData is cd){
						if { !cd:isBareCall } then { exprWork:push(item: cd:target); }
						each cd:args { (NamedArg is na)
							exprWork:push(item: na:value);
						}
					},
					Expression:Binary: local Function(String is _op, Expression is l, Expression is r){
						exprWork:push(item: l);
						exprWork:push(item: r);
					},
					Expression:Unary: local Function(String is _op, Expression is opnd){
						exprWork:push(item: opnd);
					},
					Expression:ArrayLit: local Function([Expression] is items){
						each items { (Expression is it) exprWork:push(item: it); }
					},
					Expression:MapLit: local Function([Expression] is keys, [Expression] is vals){
						each keys { (Expression is k) exprWork:push(item: k); }
						each vals { (Expression is v) exprWork:push(item: v); }
					},
					Expression:Cast: local Function(Expression is tgt, String is _tt, [Expression] is args){
						exprWork:push(item: tgt);
						each args { (Expression is a) exprWork:push(item: a); }
					},
					Expression:AnonFn: local Function(Type is _rt, [Parameter] is innerPs, [Statement] is innerBody){
						local Boolean is innerShadows: false;
						each innerPs { (Parameter is ip)
							if { ip:name == targetName } then { innerShadows: true; }
						}
						if { !innerShadows && innerBody:length() > 0 } then {
							downto (innerBody:length() - 1) 0 { (Int is ibi)
								stmtWork:push(item: innerBody:get(index: ibi));
							}
						}
					}
				] default {}
				if { hit } then { return true; }
			} else {
				if { pendingShadow } then {
					shadowed:set(key: targetName, value: true);
					pendingShadow: false;
				}
				local Statement is st: stmtWork:pop();
				match st when [
					Statement:VarDecl: local Function([String] is _m, Type is _t, String is vn, Expression is ie, Boolean is hi){
						if { hi } then { exprWork:push(item: ie); }
						if { vn == targetName } then { pendingShadow: true; }
					},
					Statement:Assign: local Function(Expression is lhs, Expression is rhs){
						exprWork:push(item: lhs);
						exprWork:push(item: rhs);
					},
					Statement:Expr: local Function(Expression is ex){
						exprWork:push(item: ex);
					},
					Statement:Return: local Function(Expression is rv, Boolean is hv){
						if { hv } then { exprWork:push(item: rv); }
					}
				] default {}
			}
		}
		return false;
	}

	local Function is checkAssignStmt(Statement is st, Expression is lhs, Expression is rhs, [LintIssue] is issues){
		local String is objName: '';
		local String is fieldName: '';
		match lhs when [
			Expression:FieldAccess: local Function(Expression is tgt, String is fld){
				match tgt when [
					Expression:Ident: local Function(String is n){
						objName: n;
						fieldName: fld;
					}
				] default {}
			},
			Expression:Path: local Function([String] is segs){
				if { segs:length() == 2 } then {
					objName: segs:get(index: 0);
					fieldName: segs:get(index: 1);
				}
			}
		] default {}
		if { objName == '' || objName == ':' } then { return; }

		match rhs when [
			Expression:AnonFn: local Function(Type is _rt, [Parameter] is ps, [Statement] is body){
				if { bodyCapturesIdent(body: body, params: ps, targetName: objName) } then {
					issues:push(item: LintIssue(
						line: st:line,
						isWarning: isWarning(),
						message: "Closure assigned to '{{objName}}:{{fieldName}}' captures '{{objName}}' (ARC reference cycle); clear on teardown or use a bound method reference."
					));
				}
			}
		] default {}
	}

	local Function is scanMethodBody([Statement] is body, [LintIssue] is issues){
		local [Statement] is work: [];
		each body { (Statement is s) work:push(item: s); }
		while { work:length() > 0 } {
			local Statement is st: work:pop();
			match st when [
				Statement:Assign: local Function(Expression is lhs, Expression is rhs){
					checkAssignStmt(st: st, lhs: lhs, rhs: rhs, issues: issues);
				},
				Statement:Expr: local Function(Expression is ex){
					match ex when [
						Expression:Call: local Function(CallData is cd){
							each cd:args { (NamedArg is na)
								match na:value when [
									Expression:AnonFn: local Function(Type is _rt, [Parameter] is _ps, [Statement] is b){
										each b { (Statement is bs) work:push(item: bs); }
									}
								] default {}
							}
						}
					] default {}
				}
			] default {}
		}
	}

	replace Function is checkClass(ClassInfo is classDef, [LintIssue] is issues){
		local [ClassInfo] is clsWork: [classDef];
		while { clsWork:length() > 0 } {
			local ClassInfo is cur: clsWork:pop();
			each cur:members { (Member is m)
				if { m:kind == MemberKind:METHOD } then {
					scanMethodBody(body: m:body, issues: issues);
				}
				if { m:kind == MemberKind:CLASS } then {
					clsWork:push(item: m:nestedClass);
				}
			}
		}
	}
}
