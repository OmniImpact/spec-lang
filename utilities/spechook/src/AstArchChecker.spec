#! Package spechook
#! AST-level architecture and Spec idiom checks emitting exact line:col diagnostics.

## Walks a parsed [ProgramNode] via [Introspection] to flag CIMV architecture
## violations, god-classes, `Array`-vs-`List` usage, and index-driven `while` loops
## with exact `file:line:col` coordinates.
Class is AstArchChecker{
	replace [String] is namespace: ['spechook'];

	merge [[String]] is using: [
		['base', 'compiler', 'ast', [CallData, ClassInfo, Expression, Member, MemberKind, NamedArg, Parameter, ProgramNode, Statement, Type]],
		['base', 'struct', [Array, List]],
		['base', 'sys', as Introspection()],
		['spechook', HookDiagnostic]
	];

	## Maximum method count before flagging `arch:god-class`.
	held Int is MAX_CLASS_METHODS: 25;

	## Maximum source line count before flagging `arch:large-file`.
	held Int is MAX_CLASS_LINES: 600;

	local String is curFile: '';
	local [String] is curSrcLines: [];
	local String is curClsName: '';
	local String is curMethodName: '';
	local Boolean is curIsView: false;
	local Boolean is curIsStdlib: false;
	local Boolean is curIsTest: false;
	local [HookDiagnostic] is curOut: [];

	## Runs all AST-level architecture and idiom checks on [program].
	Function is check(String is file, [String] is srcLines, ProgramNode is program, [HookDiagnostic] is out){
		curFile: file;
		curSrcLines: srcLines;
		curOut: out;
		curIsStdlib: file:contains(needle: 'stdlib/src/') || file:contains(needle: 'compiler/src/');
		curIsTest: file:contains(needle: '/tests/') || file:contains(needle: '/test/')
			|| file:startsWith(prefix: 'tests/') || file:startsWith(prefix: 'test/');

		each program:classes { (ClassInfo is cls)
			checkClass(cls: cls);
		}
	}

	local Function is checkClass(ClassInfo is cls){
		if { cls:name == '' } then { return; }
		local String is prevCls: curClsName;
		local Boolean is prevView: curIsView;
		curClsName: cls:name;
		curIsView: !curIsStdlib && !curIsTest && isViewClass(cls: cls);

		local Int is methodCount: 0;
		each cls:members { (Member is m)
			if { m:kind == MemberKind:METHOD } then {
				methodCount: methodCount + 1;
				local String is prevMethod: curMethodName;
				curMethodName: m:name;
				each m:body { (Statement is st)
					walkAny(node: st);
				}
				curMethodName: prevMethod;
			}
			if { m:kind == MemberKind:FIELD } then {
				if { m:name == 'using' && curIsView && m:hasInit } then {
					checkViewImports(usingLine: m:line, expr: m:initExpr);
				}
				if { !curIsStdlib && !curIsTest && m:memberType:name == 'Array' } then {
					emit(
						line: m:line,
						col: findTokenCol(line: m:line, needle: 'Array'),
						severity: 'NOTICE',
						rule: 'idiom:prefer-list',
						message: "Field '{{m:name}}' uses Array; prefer [T] (List) unless Array-specific APIs are required."
					);
				}
			}
			if { m:kind == MemberKind:CLASS && m:nestedClass:name != '' } then {
				checkClass(cls: m:nestedClass);
			}
		}

		if { !curIsStdlib && !curIsTest && methodCount > AstArchChecker:MAX_CLASS_METHODS } then {
			emit(
				line: cls:line,
				col: findTokenCol(line: cls:line, needle: cls:name),
				severity: 'WARNING',
				rule: 'arch:god-class',
				message: "Class '{{cls:name}}' has {{methodCount}} methods (limit {{AstArchChecker:MAX_CLASS_METHODS}}); split cohesive responsibilities."
			);
		}
		if { !curIsStdlib && !curIsTest && curSrcLines:length() > AstArchChecker:MAX_CLASS_LINES && cls:outerName == '' } then {
			emit(
				line: cls:line,
				col: findTokenCol(line: cls:line, needle: cls:name),
				severity: 'NOTICE',
				rule: 'arch:large-file',
				message: "Class '{{cls:name}}' file is {{curSrcLines:length()}} lines (guideline <= {{AstArchChecker:MAX_CLASS_LINES}}); consider extracting helpers."
			);
		}

		curClsName: prevCls;
		curIsView: prevView;
	}

	local Function is emit(Int is line, Int is col, String is severity, String is rule, String is message){
		curOut:push(item: HookDiagnostic(
			file: curFile,
			line: line,
			col: col,
			severity: severity,
			rule: rule,
			message: message
		));
	}

	local Function of Boolean is isViewClass(ClassInfo is cls){
		if { cls:name:endsWith(suffix: 'View') || cls:name:endsWith(suffix: 'Panel') || cls:name:endsWith(suffix: 'Dialog') } then {
			return true;
		}
		local Boolean is found: false;
		each cls:baseClasses { (String is b)
			if { b == 'View' || b == 'SuitView' || b == 'Node' || b == 'SuitWindow' || b == 'Popover' || b == 'Dialog' } then {
				found: true;
			}
		}
		return found;
	}

	local Function is checkViewImports(Int is usingLine, Expression is expr){
		match expr when [
			Expression:ArrayLit: { ([Expression] is items)
				each items { (Expression is it)
					checkViewImports(usingLine: usingLine, expr: it);
				}
			},
			Expression:Ident: { (String is name)
				if { isDomainIoSymbol(name: name) } then {
					emitViewIo(usingLine: usingLine, expr: expr, sym: name);
				}
			},
			Expression:UsingAs: { (String is className, [NamedArg] is _args)
				if { isDomainIoSymbol(name: className) } then {
					emitViewIo(usingLine: usingLine, expr: expr, sym: className);
				}
			},
			else: { }
		];
	}

	local Function is emitViewIo(Int is usingLine, Expression is expr, String is sym){
		local Int is line: expr:line;
		if { line <= 0 } then {
			line: findTokenLineFrom(startLine: usingLine, needle: sym);
		}
		local Int is col: if({ expr:col > 0 }, { expr:col }, { findTokenCol(line: line, needle: sym) });
		emit(
			line: line,
			col: col,
			severity: 'WARNING',
			rule: 'arch:view-io',
			message: "CIMV View '{{curClsName}}' imports domain I/O '{{sym}}'; move I/O to a Coordinator or Service."
		);
	}

	local Function of Boolean is isDomainIoSymbol(String is name){
		return name == 'File' || name == 'Dir' || name == 'Process' || name == 'ProcessPipe'
			|| name == 'Http' || name == 'HttpClient' || name == 'Tcp' || name == 'Udp'
			|| name == 'Socket' || name == 'WebSocket' || name == 'Sqlite';
	}

	local Function of Boolean is isViewControlFlowCall(String is name){
		return name == 'if' || name == 'unless' || name == 'match' || name == 'while'
			|| name == 'until' || name == 'each' || name == 'times' || name == 'repeat'
			|| name == 'range' || name == 'downto' || name == 'rangeStep' || name == 'forever';
	}

	local Function is walkAny(Any is node){
		local String is t: Introspection:typeIdentity(obj: node);
		if { t == '' } then { return; }

		if { node is ClassInfo } then {
			checkClass(cls: node as ClassInfo);
			return;
		}
		if { node is List } then {
			local List of Any is lst: node as List;
			if { !lst:isByteMode() } then {
				times lst:length() { (Int is i)
					walkAny(node: lst:get(index: i));
				}
			}
			return;
		}
		if { node is Statement } then {
			inspectStatement(st: node as Statement);
			walkChildren(node: node);
			return;
		}
		if { node is Expression } then {
			inspectExpression(expr: node as Expression);
			walkChildren(node: node);
			return;
		}
		if { node is CallData || node is NamedArg } then {
			walkChildren(node: node);
		}
	}

	local Function is walkChildren(Any is node){
		local Array of String is fields: Introspection:fieldNames(obj: node);
		times fields:length() { (Int is i)
			local String is fn: fields:get(index: i, default: '');
			local String is ft: Introspection:fieldType(obj: node, name: fn);
			if { isWalkableField(fieldName: fn, fieldType: ft) } then {
				walkAny(node: Introspection:getField(obj: node, name: fn));
			}
		}
	}

	local Function of Boolean is isWalkableField(String is fieldName, String is fieldType){
		if { fieldName == 'modifiers' || fieldName == 'segments' || fieldName == 'params'
			|| fieldName == 'deferredBodyTokens' || fieldName == 'semType' || fieldName == 'castTargetType' } then {
			return false;
		}
		return fieldType == 'Expression' || fieldType == 'Statement' || fieldType == 'CallData'
			|| fieldType == 'NamedArg' || fieldType == 'ClassInfo' || fieldType == 'List';
	}

	local Function is inspectStatement(Statement is st){
		match st when [
			Statement:VarDecl: { ([String] is _mods, Type is vt, String is vn, Expression is _init, Boolean is _has)
				if { !curIsStdlib && !curIsTest && vt:name == 'Array' } then {
					local Int is col: if({ st:col > 0 }, { st:col }, { findTokenCol(line: st:line, needle: 'Array') });
					emit(
						line: st:line,
						col: col,
						severity: 'NOTICE',
						rule: 'idiom:prefer-list',
						message: "Local '{{vn}}' in {{curClsName}}:{{curMethodName}} uses Array; prefer [T] (List) unless Array-specific APIs are required."
					);
				}
			},
			else: { }
		];
	}

	local Function is inspectExpression(Expression is expr){
		match expr when [
			Expression:Call: { (CallData is c)
				local Int is col: if({ expr:col > 0 }, { expr:col }, { findTokenCol(line: expr:line, needle: c:name) });
				if { curIsView && isViewControlFlowCall(name: c:name) } then {
					emit(
						line: expr:line,
						col: col,
						severity: 'WARNING',
						rule: 'arch:view-logic',
						message: "CIMV View '{{curClsName}}:{{curMethodName}}' contains '{{c:name}}' branching/loop; move state logic into Coordinator/ViewModel."
					);
				}
				if { !curIsStdlib && !curIsTest && c:name == 'while' && isIndexLengthWhile(args: c:args) } then {
					emit(
						line: expr:line,
						col: col,
						severity: 'NOTICE',
						rule: 'idiom:index-while',
						message: "Index-based while loop against :length() in {{curClsName}}:{{curMethodName}}; prefer `each` or `times`."
					);
				}
			},
			else: { }
		];
	}

	local Function of Boolean is isIndexLengthWhile([NamedArg] is args){
		if { args:isEmpty() } then { return false; }
		local Expression is condFn: args:get(index: 0):value;
		return match condFn when [
			Expression:AnonFn: { (Type is _rt, [Parameter] is _ps, [Statement] is body)
				local Boolean is hit: false;
				each body { (Statement is st)
					match st when [
						Statement:Expr: { (Expression is e)
							if { isLengthCompare(expr: e) } then { hit: true; }
						},
						Statement:Return: { (Expression is e, Boolean is has)
							if { has && isLengthCompare(expr: e) } then { hit: true; }
						},
						else: { }
					];
				}
				hit
			},
			else: { false }
		];
	}

	local Function of Boolean is isLengthCompare(Expression is expr){
		return match expr when [
			Expression:Binary: { (String is op, Expression is left, Expression is right)
				if { op != '<' && op != '<=' && op != '>' && op != '>=' } then { false }
				else { isLengthCall(expr: left) || isLengthCall(expr: right) }
			},
			else: { false }
		];
	}

	local Function of Boolean is isLengthCall(Expression is expr){
		return match expr when [
			Expression:Call: { (CallData is c)
				c:name == 'length'
			},
			else: { false }
		];
	}

	local Function of Int is findTokenLineFrom(Int is startLine, String is needle){
		local Int is fromIdx: if({ startLine > 1 }, { startLine - 1 }, { 0 });
		local Int is total: curSrcLines:length();
		local Int is found: startLine;
		local Boolean is scanning: true;
		times total - fromIdx { (Int is offset)
			if { scanning } then {
				local Int is idx: fromIdx + offset;
				if { curSrcLines:get(index: idx):contains(needle: needle) } then {
					found: idx + 1;
					scanning: false;
				}
			}
		}
		return found;
	}

	local Function of Int is findTokenCol(Int is line, String is needle){
		if { line <= 0 || line > curSrcLines:length() } then { return 1; }
		local String is text: curSrcLines:get(index: line - 1);
		if { needle != '' } then {
			local Int is idx: text:indexOf(search: needle);
			if { idx >= 0 } then { return idx + 1; }
		}
		local Int is col: 1;
		local Boolean is scanning: true;
		times text:length() { (Int is i)
			if { scanning } then {
				local Int is ch: text:charCodeAt(index: i);
				if { ch == 9 || ch == 32 } then {
					col: col + 1;
				} else {
					scanning: false;
				}
			}
		}
		return col;
	}
}
