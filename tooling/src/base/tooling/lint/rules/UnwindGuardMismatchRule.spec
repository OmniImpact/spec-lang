#! Package base:tooling:lint:rules
#! Flags `try { ... } guard { (SpecError is err) ... }` blocks that wrap non-unwinding
#! code or check for concrete `SpecError` kinds that cannot unwind from the guarded block.
#! Reports only when `UnwindSurface:hasUnknown == false` to avoid false positives on
#! polymorphic Interface or closure calls.

Class of LintRule is UnwindGuardMismatchRule{
	replace [String] is namespace: ['base', 'tooling', 'lint', 'rules'];

	merge [[String]] is using: [
		['base', 'tooling', 'analysis', [WorkspaceIndex, UnwindAnalyzer, UnwindSurface]],
		['base', 'tooling', 'lint', [LintRule, LintIssue]],
		['base', 'compiler', 'ast', [ProgramNode, ClassInfo, Member, MemberKind, Statement, Expression, CallData, NamedArg]]
	];

	replace Function of String is id(){
		return 'unwind-guard-mismatch';
	}

	replace Function of String is description(){
		return 'Flags try/guard blocks that wrap code proven not to unwind any SpecError (when hasUnknown == false).';
	}

	replace Function of Boolean is isWarning(){
		return true;
	}

	replace Function is checkProgramWithIndex(ProgramNode is program, WorkspaceIndex is index, [LintIssue] is issues){
		local UnwindAnalyzer is analyzer: ();
		each program:classes { (ClassInfo is cls)
			each cls:members { (Member is m)
				if { m:kind == MemberKind:METHOD && m:body:length() > 0 } then {
					scanStmts(stmts: m:body, owner: cls, index: index, analyzer: analyzer, issues: issues);
				}
			}
		}
	}

	local Function is scanStmts([Statement] is stmts, ClassInfo is owner, WorkspaceIndex is index, UnwindAnalyzer is analyzer, [LintIssue] is issues){
		each stmts { (Statement is st)
			match st when [
				Statement:Expr: local Function(Expression is e){
					scanExpr(expr: e, owner: owner, index: index, analyzer: analyzer, line: st:line, issues: issues);
				},
				Statement:VarDecl: local Function([String] is _m, Type is _t, String is _n, Expression is initExpr, Boolean is hasInit){
					if { hasInit } then {
						scanExpr(expr: initExpr, owner: owner, index: index, analyzer: analyzer, line: st:line, issues: issues);
					}
				},
				Statement:Assign: local Function(Expression is _t, Expression is val){
					scanExpr(expr: val, owner: owner, index: index, analyzer: analyzer, line: st:line, issues: issues);
				},
				Statement:Return: local Function(Expression is val, Boolean is hasVal){
					if { hasVal } then {
						scanExpr(expr: val, owner: owner, index: index, analyzer: analyzer, line: st:line, issues: issues);
					}
				}
			] default {}
		}
	}

	local Function is scanExpr(Expression is expr, ClassInfo is owner, WorkspaceIndex is index, UnwindAnalyzer is analyzer, Int is line, [LintIssue] is issues){
		match expr when [
			Expression:Call: local Function(CallData is call){
				if { call:name == 'try' && call:args:length() == 2 } then {
					checkTryGuard(call: call, owner: owner, index: index, analyzer: analyzer, line: line, issues: issues);
				}
				each call:args { (NamedArg is na)
					scanExpr(expr: na:value, owner: owner, index: index, analyzer: analyzer, line: line, issues: issues);
				}
			},
			Expression:AnonFn: local Function(Type is _rt, [Parameter] is _ps, [Statement] is body){
				scanStmts(stmts: body, owner: owner, index: index, analyzer: analyzer, issues: issues);
			}
		] default {}
	}

	local Function is checkTryGuard(CallData is call, ClassInfo is owner, WorkspaceIndex is index, UnwindAnalyzer is analyzer, Int is line, [LintIssue] is issues){
		local Expression is tryArg: call:args:get(index: 0):value;
		match tryArg when [
			Expression:AnonFn: local Function(Type is _rt, [Parameter] is _ps, [Statement] is body){
				local UnwindSurface is surf: analyzer:analyzeBlock(owner: owner, stmts: body, index: index);
				if { !surf:hasUnknown && surf:kinds:length() == 0 && body:length() > 0 } then {
					issues:push(item: LintIssue(
						line: line,
						isWarning: true,
						message: "Unnecessary 'try/guard': guarded block in '{{owner:name}}' is proven not to unwind any SpecError."
					));
				}
			}
		] default {}
	}
}
