#! Package base:tooling:lint:rules
#! Enforces CIMV (Coordinator-Interface-Model-View) architectural boundaries from
#! ARCHITECTURE-SPEC.md across applications structured with `model/`, `coordinator/`,
#! and `view/` namespaces.

Class of LintRule is CimvBoundaryRule{
	replace [String] is namespace: ['base', 'tooling', 'lint', 'rules'];

	merge [[String]] is using: [
		['base', 'tooling', 'analysis', WorkspaceIndex],
		['base', 'tooling', 'lint', [LintRule, LintIssue]],
		['base', 'compiler', 'ast', [ProgramNode, ClassInfo, Member, MemberKind, Statement, Expression, CallData, NamedArg]],
		['base', 'compiler', 'lexer', Keyword]
	];

	replace Function of String is id(){
		return 'cimv-boundary';
	}

	replace Function of String is description(){
		return 'Flags CIMV architectural boundary violations (View logic/mutable state, Model UI/IO imports, inverted Coordinator->View references, and concrete Coordinator coupling).';
	}

	replace Function of Boolean is isWarning(){
		return true;
	}

	local Function of String is cimvLayer(ClassInfo is cls){
		local Array of String is segs: cls:namespaceSegments();
		if { segs:length() == 0 || segs:get(index: 0, default: '') == 'base' } then { return ''; }
		local String is layer: '';
		times segs:length() { (Int is si)
			local String is s: segs:get(index: si, default: '');
			if { s == 'interfaces' && layer == 'coordinator' } then {
				layer: 'interface';
			} else if { s == 'model' || s == 'coordinator' || s == 'view' } then {
				layer: s;
			}
		}
		return layer;
	}

	replace Function is checkProgramWithIndex(ProgramNode is program, WorkspaceIndex is index, [LintIssue] is issues){
		each program:classes { (ClassInfo is cls)
			local String is layer: cimvLayer(cls: cls);
			if { layer == 'view' } then {
				checkViewClass(cls: cls, index: index, issues: issues);
			} else if { layer == 'model' } then {
				checkModelClass(cls: cls, issues: issues);
			} else if { layer == 'coordinator' } then {
				checkCoordinatorClass(cls: cls, index: index, issues: issues);
			}
		}
	}

	local Function is checkViewClass(ClassInfo is cls, WorkspaceIndex is index, [LintIssue] is issues){
		each cls:members { (Member is m)
			if { m:kind == MemberKind:FIELD && !m:hasModifier(kw: Keyword:HELD) } then {
				local Boolean is isMeta: m:name == 'namespace' || m:name == 'using' || m:name == 'castable';
				if { !isMeta } then {
					local String is ftn: m:memberType:name;
					local ClassInfo is fcls: index:findClass(name: ftn);
					if { fcls:name != '' && cimvLayer(cls: fcls) == 'coordinator' && fcls:declKind != 'Interface' } then {
						issues:push(item: LintIssue(
							line: m:line,
							isWarning: true,
							message: "CIMV View '{{cls:name}}' depends on concrete Coordinator '{{ftn}}'; depend on a cohesive Interface in coordinator/interfaces/ instead."
						));
					}
					if { ftn == 'Int' || ftn == 'Float' || ftn == 'Boolean' || ftn == 'String' || ftn == 'Array' || ftn == 'List' || ftn == 'Map' } then {
						issues:push(item: LintIssue(
							line: m:line,
							isWarning: true,
							message: "CIMV View '{{cls:name}}' declares mutable state field '{{m:name}}' ({{ftn}}); move state into a Coordinator and bind via base:signal Emitters."
						));
					}
				}
			} else if { m:kind == MemberKind:METHOD && m:name != 'init' && m:body:length() > 0 } then {
				scanViewLogicInStmts(clsName: cls:name, methodName: m:name, stmts: m:body, issues: issues);
			}
		}
	}

	local Function is scanViewLogicInStmts(String is clsName, String is methodName, [Statement] is stmts, [LintIssue] is issues){
		each stmts { (Statement is st)
			match st when [
				Statement:Expr: local Function(Expression is e){
					scanViewLogicInExpr(clsName: clsName, methodName: methodName, expr: e, line: st:line, issues: issues);
				},
				Statement:VarDecl: local Function([String] is _m, Type is _t, String is _n, Expression is initExpr, Boolean is hasInit){
					if { hasInit } then {
						scanViewLogicInExpr(clsName: clsName, methodName: methodName, expr: initExpr, line: st:line, issues: issues);
					}
				},
				Statement:Return: local Function(Expression is val, Boolean is hasVal){
					if { hasVal } then {
						scanViewLogicInExpr(clsName: clsName, methodName: methodName, expr: val, line: st:line, issues: issues);
					}
				}
			] default {}
		}
	}

	local Function is scanViewLogicInExpr(String is clsName, String is methodName, Expression is expr, Int is line, [LintIssue] is issues){
		match expr when [
			Expression:Call: local Function(CallData is call){
				local String is nm: call:name;
				if { nm == 'if' || nm == 'unless' || nm == 'match' || nm == 'while' || nm == 'each' || nm == 'times' || nm == 'range' || nm == 'repeat' || nm == 'until' } then {
					issues:push(item: LintIssue(
						line: line,
						isWarning: true,
						message: "CIMV View '{{clsName}}:{{methodName}}' contains control-flow '{{nm}}'; Views must be pure declarative boundaries with zero state branching or domain loops."
					));
				}
				each call:args { (NamedArg is na)
					scanViewLogicInExpr(clsName: clsName, methodName: methodName, expr: na:value, line: line, issues: issues);
				}
			},
			Expression:ArrayLit: local Function([Expression] is items){
				each items { (Expression is it)
					scanViewLogicInExpr(clsName: clsName, methodName: methodName, expr: it, line: line, issues: issues);
				}
			},
			Expression:AnonFn: local Function(Type is _rt, [Parameter] is _ps, [Statement] is body){
				scanViewLogicInStmts(clsName: clsName, methodName: methodName, stmts: body, issues: issues);
			}
		] default {}
	}

	local Function is checkModelClass(ClassInfo is cls, [LintIssue] is issues){
		each cls:members { (Member is m)
			if { m:kind == MemberKind:FIELD && m:name == 'using' && m:hasInit } then {
				checkModelUsingExpr(clsName: cls:name, expr: m:initExpr, line: m:line, issues: issues);
			}
		}
	}

	local Function is checkModelUsingExpr(String is clsName, Expression is expr, Int is line, [LintIssue] is issues){
		match expr when [
			Expression:ArrayLit: local Function([Expression] is items){
				each items { (Expression is it)
					match it when [
						Expression:ArrayLit: local Function([Expression] is segs){
							if { segs:length() >= 2 } then {
								local String is s0: extractStrLit(expr: segs:get(index: 0));
								local String is s1: extractStrLit(expr: segs:get(index: 1));
								if { s0 == 'base' && (s1 == 'suit' || s1 == 'scrap' || s1 == 'stitch' || s1 == 'wardrobe' || s1 == 'theo' || s1 == 'net') } then {
									issues:push(item: LintIssue(
										line: line,
										isWarning: true,
										message: "CIMV Model '{{clsName}}' imports UI/transport package 'base:{{s1}}'; Models must be pure domain logic with zero UI or transport imports."
									));
								}
							}
						}
					] default {}
				}
			}
		] default {}
	}

	local Function of String is extractStrLit(Expression is expr){
		return match(on: expr, when: [
			Expression:StringLit: local Function of String(String is s){ s },
			else: { '' }
		]);
	}

	local Function is checkCoordinatorClass(ClassInfo is cls, WorkspaceIndex is index, [LintIssue] is issues){
		each cls:members { (Member is m)
			if { m:kind == MemberKind:FIELD && !m:hasModifier(kw: Keyword:HELD) } then {
				local String is ftn: m:memberType:name;
				local ClassInfo is fcls: if({ ftn != '' }, { index:findClass(name: ftn) }, { ClassInfo:EMPTY });
				local Boolean is isSuitNode: ftn == 'Node' && fcls:name != '' && fcls:namespaceJoined():startsWith(prefix: 'base:suit');
				if { ftn == 'SuitView' || isSuitNode } then {
					issues:push(item: LintIssue(
						line: m:line,
						isWarning: true,
						message: "CIMV Coordinator '{{cls:name}}' holds UI type '{{ftn}}' in field '{{m:name}}'; Coordinators must never hold Views or UI nodes (use Emitters or narrow port Interfaces)."
					));
				} else if { fcls:name != '' && cimvLayer(cls: fcls) == 'view' } then {
					issues:push(item: LintIssue(
						line: m:line,
						isWarning: true,
						message: "CIMV Coordinator '{{cls:name}}' holds View '{{ftn}}' in field '{{m:name}}'; ownership must remain unidirectional (View -> Interface -> Coordinator -> Model)."
					));
				}
			}
		}
	}
}
