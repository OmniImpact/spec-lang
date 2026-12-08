#! Package base:tooling:lint:rules
#! Suggests target-typed shorthand `(args)` when an initializer repeats the declared type `Type(args)`.

Class of LintRule is PreferShorthandInitializerRule{
	replace [String] is namespace: ['base', 'tooling', 'lint', 'rules'];

	merge [[String]] is using: [
		['base', 'compiler', 'ast', [Parameter, Type]],
		['base', 'text', TextEdit],
		['base', 'tooling', 'lint', [LintRule, SourceMasker]]
	];

	local String is curClassName: '';

	replace Function of String is id(){
		return 'prefer-shorthand-initializer';
	}

	replace Function of String is description(){
		return 'Suggests shorthand `Type is x: (args)` instead of repeating `Type is x: Type(args)`.';
	}

	replace Function of Boolean is isWarning(){
		return false;
	}

	replace Function of Boolean is canFix(){
		return true;
	}

	local Function of Boolean is matchesRedundantCtor(String is declType, Expression is initExpr){
		if { declType == '' || declType == 'Any' || declType == 'Function' || declType == 'List' || declType == 'Array' || declType == 'Map' } then {
			return false;
		}
		return match(on: initExpr, when: [
			Expression:Call: local Function of Boolean(CallData is call){
				if { call:isImplicitCtor || call:isInfixCall } then { return false; }
				if { call:isBareCall && call:name == declType } then { return true; }
				if { call:name == 'init' } then {
					return match(on: call:target, when: [
						Expression:Ident: local Function of Boolean(String is tname){ return tname == declType; },
						else: { false }
					]);
				}
				return false;
			},
			else: { false }
		]);
	}

	local Function is checkInitializer(String is declType, String is varName, Expression is initExpr, Int is line, [LintIssue] is out){
		if { matchesRedundantCtor(declType: declType, initExpr: initExpr) } then {
			local Int is ln: if({ initExpr:line > 0 }, { initExpr:line }, { line });
			out:push(item: LintIssue(
				line: ln,
				isWarning: false,
				message: "Redundant type '{{declType}}' in initializer of '{{varName}}': use shorthand '(...)' instead.",
				ruleId: id()
			));
		}
	}

	local Function is walkStmts([Statement] is stmts, [LintIssue] is out){
		times stmts:length() { (Int is si)
			local Statement is st: stmts:get(index: si);
			match st when [
				Statement:VarDecl: local Function([String] is _mods, Type is vt, String is vn, Expression is ie, Boolean is hasInit){
					if { hasInit } then {
						checkInitializer(declType: vt:name, varName: vn, initExpr: ie, line: st:line, out: out);
						walkExpr(expr: ie, out: out);
					}
				},
				Statement:Assign: local Function(Expression is _t, Expression is v){
					walkExpr(expr: v, out: out);
				},
				Statement:Return: local Function(Expression is re, Boolean is hasRet){
					if { hasRet } then { walkExpr(expr: re, out: out); }
				},
				Statement:Expr: local Function(Expression is ee){
					walkExpr(expr: ee, out: out);
				},
				Statement:ClassDecl: local Function(ClassInfo is nested){
					walkClass(cls: nested, out: out);
				}
			] default {}
		}
	}

	local Function is walkExpr(Expression is expr, [LintIssue] is out){
		match expr when [
			Expression:AnonFn: local Function(Type is _rt, [Parameter] is ps, [Statement] is bd){
				times ps:length() { (Int is pi)
					local Parameter is p: ps:get(index: pi);
					if { p:hasDefault } then {
						checkInitializer(declType: p:paramType:name, varName: p:name, initExpr: p:defaultExpr, line: expr:line, out: out);
						walkExpr(expr: p:defaultExpr, out: out);
					}
				}
				walkStmts(stmts: bd, out: out);
			},
			Expression:Call: local Function(CallData is call){
				walkExpr(expr: call:target, out: out);
				times call:args:length() { (Int is ai)
					walkExpr(expr: call:args:get(index: ai):value, out: out);
				}
			},
			Expression:ArrayLit: local Function([Expression] is items){
				times items:length() { (Int is ii)
					walkExpr(expr: items:get(index: ii), out: out);
				}
			},
			Expression:MapLit: local Function([Expression] is _ks, [Expression] is vs){
				times vs:length() { (Int is vi)
					walkExpr(expr: vs:get(index: vi), out: out);
				}
			}
		] default {}
	}

	local Function is walkClass(ClassInfo is cls, [LintIssue] is out){
		local String is savedClass: curClassName;
		curClassName: cls:name;
		times cls:members:length() { (Int is mi)
			local Member is m: cls:members:get(index: mi);
			if { m:kind == MemberKind:FIELD && m:hasInit } then {
				if { cls:baseClass != 'Enum' } then {
					checkInitializer(declType: m:memberType:name, varName: m:name, initExpr: m:initExpr, line: m:line, out: out);
					walkExpr(expr: m:initExpr, out: out);
				}
			} else {
				if { m:kind == MemberKind:METHOD } then {
					times m:params:length() { (Int is pi)
						local Parameter is p: m:params:get(index: pi);
						if { p:hasDefault } then {
							checkInitializer(declType: p:paramType:name, varName: p:name, initExpr: p:defaultExpr, line: m:line, out: out);
							walkExpr(expr: p:defaultExpr, out: out);
						}
					}
					walkStmts(stmts: m:body, out: out);
				} else {
					if { m:kind == MemberKind:CLASS } then {
						walkClass(cls: m:nestedClass, out: out);
					}
				}
			}
		}
		curClassName: savedClass;
	}

	replace Function is checkProgram(ProgramNode is program, [LintIssue] is issues){
		times program:classes:length() { (Int is ci)
			walkClass(cls: program:classes:get(index: ci), out: issues);
		}
	}

	replace Function of [LintFix] is collectFixes(String is source, ProgramNode is program, [LintIssue] is issues){
		local [LintFix] is fixes: [];
		local Array of String is srcLines: source:lines();
		local [String] is maskedLines: [];
		local SourceMasker is masker: ();
		times srcLines:length() { (Int is i)
			maskedLines:push(item: masker:maskLine(line: srcLines:get(index: i)));
		}

		times issues:length() { (Int is ii)
			local LintIssue is iss: issues:get(index: ii);
			if { iss:line >= 1 && iss:line <= maskedLines:length() } then {
				local Int is q1: iss:message:indexOf(search: "'", default: -1);
				if { q1 >= 0 } then {
					local String is rest: iss:message:substring(start: q1 + 1, end: iss:message:length());
					local Int is q2: rest:indexOf(search: "'", default: -1);
					if { q2 > 0 } then {
						local String is declType: rest:substring(start: 0, end: q2);
						local String is initPat: ": {{declType}}:init(";
						local String is barePat: ": {{declType}}(";
						local Int is maxScan: iss:line + 25;
						if { maxScan > maskedLines:length() } then { maxScan: maskedLines:length(); }
						local Int is scanLn: iss:line;
						local Boolean is matched: false;
						while { !matched && scanLn <= maxScan } {
							local String is mline: maskedLines:get(index: scanLn - 1);
							local Int is pos: mline:indexOf(search: initPat, default: -1);
							local Int is patLen: initPat:length();
							if { pos < 0 } then {
								pos: mline:indexOf(search: barePat, default: -1);
								patLen: barePat:length();
							}
							if { pos >= 0 } then {
								matched: true;
								fixes:push(item: LintFix(
									ruleId: id(),
									title: "Use shorthand initializer '(...)'",
									safe: true,
									edits: [TextEdit(
										startLine: scanLn,
										startCol: pos + 2,
										endLine: scanLn,
										endCol: pos + patLen - 1,
										newText: ''
									)]
								));
							}
							scanLn: scanLn + 1;
						}
					}
				}
			}
		}
		return fixes;
	}
}
