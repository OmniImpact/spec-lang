#! Package base:tooling:lint
#! Base class and contract for all speclint rules.

Class is LintRule{
	replace [String] is namespace: ['base', 'tooling', 'lint'];

	replace [[String]] is using: [
		['base', 'tooling', 'lint', LintIssue],
		['base', 'tooling', 'lint', LintFix],
		['base', 'compiler', 'ast', ProgramNode],
		['base', 'compiler', 'ast', ClassInfo],
		['base', 'compiler', 'ast', Member],
		['base', 'compiler', 'ast', MemberKind],
		['base', 'compiler', 'ast', Statement],
		['base', 'compiler', 'ast', Expression],
		['base', 'compiler', 'ast', CallData],
		['base', 'compiler', 'ast', NamedArg],
		['base', 'struct', Array],
		['base', 'sys', as Loops()],
		['base', 'sys', as Conditional()]
	];

	replace Function is init(){
	}

	## Unique identifier for this rule.
	Function of String is id(){
		return '';
	}

	## Human-friendly display name derived from [id] (e.g. `tab-indentation` -> `Tab Indentation`).
	Function of String is displayName(){
		local String is raw: :id();
		if({ raw == '' }, { return 'Rule'; });
		local Array of String is parts: raw:split(delimiter: '-');
		local String is out: '';
		local Int is i: 0;
		while({ i < parts:length() }, {
			local String is seg: parts:get(index: i);
			if({ seg != '' }, {
				local String is head: seg:substring(start: 0, end: 1):toUpper();
				local String is tail: if({ seg:length() > 1 }, { seg:substring(start: 1, end: seg:length()) }, { '' });
				if({ out != '' }, { out: out . ' '; });
				out: out . head . tail;
			});
			i: i + 1;
		});
		return if({ out != '' }, { out }, { raw });
	}

	## Human-readable description of what this rule checks.
	Function of String is description(){
		return '';
	}

	## Whether this rule emits warnings (true) or informational notices (false).
	Function of Boolean is isWarning(){
		return true;
	}

	## Whether this rule can generate automatic fixes.
	Function of Boolean is canFix(){
		return false;
	}

	## Generates concrete [LintFix]es for issues detected in [source]/[program].
	Function of [LintFix] is collectFixes(String is source, ProgramNode is program, [LintIssue] is issues){
		return [];
	}

	## Inspects raw source code text. Override to enforce formatting/indentation.
	Function is checkSource(String is source, [LintIssue] is issues){
		return;
	}

	## Inspects the parsed AST program. Default implementation traverses all classes.
	Function is checkProgram(ProgramNode is program, [LintIssue] is issues){
		:traverseProgram(program: program, issues: issues);
	}

	## Default AST program traversal.
	Function is traverseProgram(ProgramNode is program, [LintIssue] is issues){
		times(count: program:classes:length(), worker: local Function(Int is ci){
			:checkClass(classDef: program:classes:get(index: ci), issues: issues);
		});
	}

	## Inspects a class definition. Default implementation traverses all members.
	Function is checkClass(ClassInfo is classDef, [LintIssue] is issues){
		:traverseClass(classDef: classDef, issues: issues);
	}

	## Default class member traversal.
	Function is traverseClass(ClassInfo is classDef, [LintIssue] is issues){
		times(count: classDef:members:length(), worker: local Function(Int is mi){
			local Member is m: classDef:members:get(index: mi);
			match(on: m:kind, when: [
				MemberKind:METHOD: {
					times(count: m:body:length(), worker: local Function(Int is si){
						:checkStatement(stmt: m:body:get(index: si), issues: issues);
					});
				},
				MemberKind:CLASS: {
					:checkClass(classDef: m:nestedClass, issues: issues);
				},
				else: {}
			]);
		});
	}

	## Inspects a statement node. Default implementation traverses expressions.
	Function is checkStatement(Statement is stmt, [LintIssue] is issues){
		:traverseStatement(stmt: stmt, issues: issues);
	}

	## Default statement traversal.
	Function is traverseStatement(Statement is stmt, [LintIssue] is issues){
		match(on: stmt, when: [
			Statement:VarDecl: local Function([String] is modifiers, Type is varType, String is varName, Expression is initExpr, Boolean is hasInit){
				if({ hasInit }, {
					:checkExpression(expr: initExpr, issues: issues);
				});
			},
			Statement:Assign: local Function(Expression is assignTarget, Expression is assignValue){
				:checkExpression(expr: assignTarget, issues: issues);
				:checkExpression(expr: assignValue, issues: issues);
			},
			Statement:Return: local Function(Expression is returnExpr, Boolean is hasReturnExpr){
				if({ hasReturnExpr }, {
					:checkExpression(expr: returnExpr, issues: issues);
				});
			},
			Statement:ClassDecl: local Function(ClassInfo is nestedClass){
				:checkClass(classDef: nestedClass, issues: issues);
			},
			Statement:Expr: local Function(Expression is exprStmt){
				:checkExpression(expr: exprStmt, issues: issues);
			},
			Statement:Forward: local Function([NamedArg] is forwardArgs){
				times(count: forwardArgs:length(), worker: local Function(Int is fi){
					:checkExpression(expr: forwardArgs:get(index: fi):value, issues: issues);
				});
			}
		]);
	}

	## Inspects an expression node. Default implementation traverses child expressions.
	Function is checkExpression(Expression is expr, [LintIssue] is issues){
		:traverseExpression(expr: expr, issues: issues);
	}

	## Default expression traversal.
	Function is traverseExpression(Expression is expr, [LintIssue] is issues){
		match(on: expr, when: [
			Expression:Call: local Function(CallData is cd){
				:checkExpression(expr: cd:target, issues: issues);
				times(count: cd:args:length(), worker: local Function(Int is ai){
					:checkExpression(expr: cd:args:get(index: ai):value, issues: issues);
				});
			},
			Expression:Binary: local Function(String is op, Expression is leftExpr, Expression is rightExpr){
				:checkExpression(expr: leftExpr, issues: issues);
				:checkExpression(expr: rightExpr, issues: issues);
			},
			Expression:Unary: local Function(String is op, Expression is operand){
				:checkExpression(expr: operand, issues: issues);
			},
			Expression:ArrayLit: local Function([Expression] is items){
				times(count: items:length(), worker: local Function(Int is ii){
					:checkExpression(expr: items:get(index: ii), issues: issues);
				});
			},
			Expression:MapLit: local Function([Expression] is keys, [Expression] is values){
				times(count: keys:length(), worker: local Function(Int is ki){
					:checkExpression(expr: keys:get(index: ki), issues: issues);
				});
				times(count: values:length(), worker: local Function(Int is vi){
					:checkExpression(expr: values:get(index: vi), issues: issues);
				});
			},
			Expression:Cast: local Function(Expression is target, String is targetType, [Expression] is args){
				:checkExpression(expr: target, issues: issues);
				times(count: args:length(), worker: local Function(Int is ai){
					:checkExpression(expr: args:get(index: ai), issues: issues);
				});
			},
			Expression:FieldAccess: local Function(Expression is target, String is field){
				:checkExpression(expr: target, issues: issues);
			},
			Expression:Index: local Function(Expression is target, Expression is index){
				:checkExpression(expr: target, issues: issues);
				:checkExpression(expr: index, issues: issues);
			},
			Expression:AnonFn: local Function(Type is returnType, [Parameter] is params, [Statement] is body){
				times(count: body:length(), worker: local Function(Int is si){
					:checkStatement(stmt: body:get(index: si), issues: issues);
				});
			}
		], default: {});
	}

	## True when [name] starts with an uppercase letter (type naming convention).
	Function of Boolean is isUpperName(String is name){
		if({ name:length() == 0 }, {
			return false;
		});
		local String is first: name:charAt(index: 0, default: '');
		return match(on: first, when: [
			['A', 'B', 'C', 'D', 'E', 'F', 'G', 'H', 'I', 'J', 'K', 'L', 'M']: { true },
			['N', 'O', 'P', 'Q', 'R', 'S', 'T', 'U', 'V', 'W', 'X', 'Y', 'Z']: { true },
			else: { false }
		]);
	}

	## Extracts the bare name from an IDENT or PATH expression.
	Function of String is extractTargetName(Expression is target){
		return match(on: target, when: [
			Expression:Ident: local Function of String(String is name){
				return name;
			},
			Expression:Path: local Function of String([String] is segs){
				if({ segs:length() > 0 }, {
					return segs:get(index: segs:length() - 1);
				});
				return '';
			},
			else: { ''; }
		], default: {});
	}
}
