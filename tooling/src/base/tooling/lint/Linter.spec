#! Package base:tooling:lint
#! Pure-Spec modular code linter with reflection-based rule discovery
#! and Phase 0.5 instance-model audit.

Class is Linter{
	replace [String] is namespace: ['base', 'tooling', 'lint'];

	merge [[String]] is using: [
		['base', 'compiler', 'ast', [ProgramNode, ClassInfo, Member, MemberKind, Statement, Expression, CallData, NamedArg]],
		['base', 'compiler', 'lexer', Keyword],
		['base', 'iterator'],
		['base', 'sys', as Output()],
		['base', 'tooling', 'analysis', WorkspaceIndex],
		['base', 'tooling', 'lint', [LintIssue, LintFix, LintRule, LintFixFileResult, FixApplier, as FixApplier(), LintOverrideFilter]],
		['base', 'tooling', 'lint', 'rules'],
		['base', 'tooling', 'lint', 'rules', [TabIndentationRule, TrailingWhitespaceRule, BraceAlignmentRule, LoopConstructionRule, GetStringDefaultRule, MathRandomRule, EncourageAsConditionalRule, EncourageAsLoopsRule, EncourageInfixNotationRule, BracketIndentationRule, BlankLinesRule, UnnecessarySelfColonRule, InitShorthandRule, PreferShorthandInitializerRule, UnusedUsingRule, HeldErrorStateRule, TemplateStringRule, MergeUsingRule, CompactUsingRule, NarrowingCastRule, AutoInitRule, BareInterfaceMethodRule, StitchEmitterBindRule, PreferCompositionRule, LockWithoutDeferRule, MissingDeferFreeRule, LoopStringConcatRule, IgnoredErrorCallbackRule, BooleanReturnIfRule, LineLengthRule, MissingDestroyRule, UncheckedPtrDerefRule, UnjoinedThreadScopeRule, SharedMutableCaptureRule, SelfCaptureCycleRule, LoopAllocationRule, RepeatedMapLookupRule, DeepNestingRule, LongMethodRule, UnusedLocalRule, PreferResultTryRule, DiscardedResultRule, PreferResultOverCallbackRule, RaiseErrorForControlFlowRule, UnawaitedFallibleTaskRule, AbstractClassHeaderRule, InterfaceParentRule, UnimplementedAbstractRule, PureLayerCapabilityRule, CimvBoundaryRule, UnwindGuardMismatchRule]]
	];

	## Registered lint rules discovered via reflection or fallback.
	[LintRule] is rules: [];

	## Audit name sets (Phase 0.5): every enum and class name in
	## the loaded program, nested classes included.
	local Map of String is auditEnums: Map();
	local Map of String is auditClasses: Map();

	## Worklist notices gathered by the audit pass.
	local [LintIssue] is auditIssues: [];

	## The class whose members are currently being audited (with save and
	## restore around nested-class recursion).
	local ClassInfo is auditOwner: (name: '', baseClass: '', members: []);

	## Loaded class nodes by name, for the inherited-import walk.
	local Map of ClassInfo is auditClassNodes: Map();
	local [ClassInfo] is auditClassList: [];

	## Lowercase floor singletons routed by name.
	local [String] is floorAliases: [];

	## Type-level exempt receivers (X3): primitives, base
	## conversion targets, containers.
	local [String] is exemptClasses: [];

	replace Function is init(){
		rules: [];
		auditEnums: Map();
		auditClasses: Map();
		auditClassNodes: Map();
		auditClassList: [];
		auditIssues: [];
		floorAliases: [];
		exemptClasses: [
			'Int', 'Int8', 'Int16', 'Int32', 'Int128', 'ISize',
			'UInt8', 'UInt16', 'UInt32', 'UInt64', 'UInt128', 'USize',
			'Byte', 'Rune', 'Float', 'Float32', 'Boolean', 'String', 'Str',
			'RawPtr', 'Void', 'Any', 'Hex', 'Bin', 'Oct', 'Array', 'Map', 'List'
		];
		discoverRules();
	}

	## Discovers rules via reflection over the class registry, falling
	## back to explicit registration if reflection finds none.
	Function is discoverRules(){
		rules: [];
		classNames():each(action: local Function(String is cn){
			if { extendsClass(className: cn, baseName: 'LintRule') && cn != 'LintRule' } then {
				local LintRule is rule: instantiate(className: cn) as LintRule;
				rules:push(item: rule);
			}
		});
		if { rules:length() == 0 } then {
			registerDefaultRules();
		}
	}

	## Explicit fallback registration of default rules.
	Function is registerDefaultRules(){
		rules:push(item: TabIndentationRule());
		rules:push(item: TrailingWhitespaceRule());
		rules:push(item: BraceAlignmentRule());
		rules:push(item: LoopConstructionRule());
		rules:push(item: GetStringDefaultRule());
		rules:push(item: MathRandomRule());
		rules:push(item: EncourageAsConditionalRule());
		rules:push(item: EncourageAsLoopsRule());
		rules:push(item: EncourageInfixNotationRule());
		rules:push(item: BracketIndentationRule());
		rules:push(item: BlankLinesRule());
		rules:push(item: UnnecessarySelfColonRule());
		rules:push(item: InitShorthandRule());
		rules:push(item: PreferShorthandInitializerRule());
		rules:push(item: UnusedUsingRule());
		rules:push(item: TemplateStringRule());
		rules:push(item: MergeUsingRule());
		rules:push(item: CompactUsingRule());
		rules:push(item: AutoInitRule());
		rules:push(item: BareInterfaceMethodRule());
		rules:push(item: StitchEmitterBindRule());
		rules:push(item: PreferCompositionRule());
		rules:push(item: HeldErrorStateRule());
		rules:push(item: NarrowingCastRule());
		rules:push(item: LockWithoutDeferRule());
		rules:push(item: MissingDeferFreeRule());
		rules:push(item: LoopStringConcatRule());
		rules:push(item: IgnoredErrorCallbackRule());
		rules:push(item: BooleanReturnIfRule());
		rules:push(item: LineLengthRule());
		rules:push(item: MissingDestroyRule());
		rules:push(item: UncheckedPtrDerefRule());
		rules:push(item: UnjoinedThreadScopeRule());
		rules:push(item: SharedMutableCaptureRule());
		rules:push(item: SelfCaptureCycleRule());
		rules:push(item: LoopAllocationRule());
		rules:push(item: RepeatedMapLookupRule());
		rules:push(item: DeepNestingRule());
		rules:push(item: LongMethodRule());
		rules:push(item: UnusedLocalRule());
		rules:push(item: PreferResultTryRule());
		rules:push(item: DiscardedResultRule());
		rules:push(item: PreferResultOverCallbackRule());
		rules:push(item: RaiseErrorForControlFlowRule());
		rules:push(item: UnawaitedFallibleTaskRule());
		rules:push(item: AbstractClassHeaderRule());
		rules:push(item: InterfaceParentRule());
		rules:push(item: UnimplementedAbstractRule());
		rules:push(item: PureLayerCapabilityRule());
		rules:push(item: CimvBoundaryRule());
		rules:push(item: UnwindGuardMismatchRule());
	}

	## Adds a custom rule to the linter.
	##
	## @param rule: [LintRule] instance to add.
	Function is addRule(LintRule is rule){
		rules:push(item: rule);
	}

	## Analyzes source code text and optional AST, returning all detected lint issues.
	##
	## @param source: Raw source code string.
	## @param program: Parsed [ProgramNode] AST.
	## @return: List of [LintIssue] items.
	Function of [LintIssue] is lint(String is source, ProgramNode is program){
		return lintWithIndex(source: source, program: program, index: WorkspaceIndex());
	}

	## Analyzes [source] and [program] with cross-file [index] context.
	Function of [LintIssue] is lintWithIndex(String is source, ProgramNode is program, WorkspaceIndex is index){
		local [LintIssue] is issues: [];

		# 1. Source-level checks across registered rules
		times rules:length() { (Int is ri)
			local LintRule is rule: rules:get(index: ri);
			local Int is beforeCount: issues:length();
			rule:checkSource(source: source, issues: issues);
			stampIssues(issues: issues, from: beforeCount, rule: rule);
		}

		# 2. AST-level checks across registered rules
		times rules:length() { (Int is ri)
			local LintRule is rule: rules:get(index: ri);
			local Int is beforeCount: issues:length();
			rule:checkProgram(program: program, issues: issues);
			if { !index:isEmpty() } then {
				rule:checkProgramWithIndex(program: program, index: index, issues: issues);
			}
			stampIssues(issues: issues, from: beforeCount, rule: rule);
		}

		return LintOverrideFilter():filter(source: source, program: program, issues: issues);
	}

	local Function is stampIssues([LintIssue] is issues, Int is from, LintRule is rule){
		local String is rid: rule:id();
		local String is rname: rule:displayName();
		local Int is k: from;
		while { k < issues:length() } {
			local LintIssue is iss: issues:get(index: k);
			if { iss:ruleId == '' } then { iss:ruleId: rid; }
			if { iss:ruleName == '' } then { iss:ruleName: rname; }
			k: k + 1;
		}
	}

	## Collects structured [LintFix]es from all fixable rules (optionally filtered by [ruleFilter]).
	Function of [LintFix] is collectFixes(String is source, ProgramNode is program, String is ruleFilter: ''){
		return collectFixesWithIndex(source: source, program: program, index: WorkspaceIndex(), ruleFilter: ruleFilter);
	}

	## Collects structured [LintFix]es with cross-file [index] context.
	Function of [LintFix] is collectFixesWithIndex(String is source, ProgramNode is program, WorkspaceIndex is index, String is ruleFilter: ''){
		local [LintFix] is fixes: [];
		local LintOverrideFilter is overrideFilter: ();
		times rules:length() { (Int is ri)
			local LintRule is rule: rules:get(index: ri);
			if { rule:canFix() && (ruleFilter == '' || rule:id() == ruleFilter) } then {
				local [LintIssue] is ruleIssues: [];
				rule:checkSource(source: source, issues: ruleIssues);
				rule:checkProgram(program: program, issues: ruleIssues);
				if { !index:isEmpty() } then {
					rule:checkProgramWithIndex(program: program, index: index, issues: ruleIssues);
				}
				local String is rid: rule:id();
				times ruleIssues:length() { (Int is ki)
					if { ruleIssues:get(index: ki):ruleId == '' } then { ruleIssues:get(index: ki):ruleId: rid; }
				}
				ruleIssues: overrideFilter:filter(source: source, program: program, issues: ruleIssues);
				if { ruleIssues:length() > 0 } then {
					local [LintFix] is produced: if({ index:isEmpty() }, {
						rule:collectFixes(source: source, program: program, issues: ruleIssues)
					}, {
						rule:collectFixesWithIndex(source: source, program: program, index: index, issues: ruleIssues)
					});
					times produced:length() { (Int is fi)
						local LintFix is f: produced:get(index: fi);
						if { f:ruleId == '' } then { f:ruleId: rid; }
						fixes:push(item: f);
					}
				}
			}
		}
		return fixes;
	}

	## Computes non-overlapping fixes and a unified [Patch] for [source].
	Function of LintFixFileResult is fixSource(String is path, String is source, ProgramNode is program, String is ruleFilter: ''){
		local [LintFix] is fixes: collectFixes(source: source, program: program, ruleFilter: ruleFilter);
		return FixApplier():applyFixes(path: path, source: source, fixes: fixes);
	}

	## Computes non-overlapping fixes and a unified [Patch] for [source] using [index].
	Function of LintFixFileResult is fixSourceWithIndex(
		String is path,
		String is source,
		ProgramNode is program,
		WorkspaceIndex is index,
		String is ruleFilter: ''
	){
		local [LintFix] is fixes: collectFixesWithIndex(source: source, program: program, index: index, ruleFilter: ruleFilter);
		return FixApplier():applyFixes(path: path, source: source, fixes: fixes);
	}

	## Counts the total number of warnings in an issues list.
	##
	## @param issues: Issues list.
	## @return: Count of warnings.
	Function of Int is countWarnings([LintIssue] is issues){
		local Int is res: 0;
		times issues:length() { (Int is ii)
			if { issues:get(index: ii):isWarning } then {
				res: res + 1;
			}
		}
		return res;
	}

	## Counts the total number of notices in an issues list.
	##
	## @param issues: Issues list.
	## @return: Count of notices.
	Function of Int is countNotices([LintIssue] is issues){
		local Int is res: 0;
		times issues:length() { (Int is ii)
			if { !issues:get(index: ii):isWarning } then {
				res: res + 1;
			}
		}
		return res;
	}

	## Prints formatted lint diagnostics to standard output.
	##
	## @param filePath: Source file path.
	## @param issues: List of detected [LintIssue] items.
	Function is report(String is filePath, [LintIssue] is issues){
		Output:line("Checking '{{filePath}}' for Spec code standards...");
		times issues:length() { (Int is ii)
			Output:line(issues:get(index: ii):toString());
		}

		local Int is warnings: countWarnings(issues: issues);
		local Int is notices: countNotices(issues: issues);
		Output:line("\nLint summary for {{filePath}}: {{warnings}} warning(s), {{notices}} notice(s).");
		if { warnings == 0 } then {
			Output:line('All standard checks passed successfully.');
		}
	}

	## =========================================================================
	## Phase 0.5 Worklist Audit (Instance-Model Transition)
	## =========================================================================

	## Phase 0.5 worklist audit: reports every call whose receiver names a class
	## (or floor alias) with a non-init method, excluding the exempt strata.
	##
	## @param program: Loaded [ProgramNode].
	## @return: List of [LintIssue] worklist notices.
	Function of [LintIssue] is auditProgram(ProgramNode is program){
		auditIssues: [];
		buildAuditNameSets(classes: program:classes);
		times program:classes:length() { (Int is ci)
			auditClass(classDef: program:classes:get(index: ci));
		}
		return auditIssues;
	}

	## Registers one class or enum name, nested classes included.
	Function is registerAuditName(ClassInfo is c){
		if { c:baseClass == 'Enum' } then {
			auditEnums:set(key: c:name, value: 'true');
		} else {
			auditClasses:set(key: c:name, value: 'true');
		}
		auditClassNodes:set(key: c:name, value: c);
		auditClassList:push(item: c);
		times c:members:length() { (Int is mi)
			local Member is m: c:members:get(index: mi);
			if { m:kind == MemberKind:CLASS } then {
				registerAuditName(c: m:nestedClass);
			}
		}
	}

	## Collects class and enum names into the audit sets.
	Function is buildAuditNameSets([ClassInfo] is classes){
		times classes:length() { (Int is ci)
			registerAuditName(c: classes:get(index: ci));
		}
	}

	## Audits every method body of a class definition, nested classes included.
	Function is auditClass(ClassInfo is classDef){
		local ClassInfo is savedOwner: auditOwner;
		auditOwner: classDef;
		times classDef:members:length() { (Int is mi)
			local Member is m: classDef:members:get(index: mi);
			match m:kind when [
				MemberKind:METHOD: {
					times m:body:length() { (Int is si)
						auditStatement(stmt: m:body:get(index: si), file: m:sourceFile);
					}
				},
				MemberKind:CLASS: {
					auditClass(classDef: m:nestedClass);
				},
				else: {}
			]
		}
		auditOwner: savedOwner;
	}

	## Walks one statement, auditing every expression it contains.
	Function is auditStatement(Statement is stmt, String is file){
		match stmt when [
			Statement:VarDecl: local Function([String] is modifiers, Type is varType, String is varName, Expression is initExpr, Boolean is hasInit){
				if { hasInit } then {
					auditExpression(expr: initExpr, file: file);
				}
			},
			Statement:Assign: local Function(Expression is assignTarget, Expression is assignValue){
				auditExpression(expr: assignTarget, file: file);
				auditExpression(expr: assignValue, file: file);
			},
			Statement:Return: local Function(Expression is returnExpr, Boolean is hasReturnExpr){
				if { hasReturnExpr } then {
					auditExpression(expr: returnExpr, file: file);
				}
			},
			Statement:ClassDecl: local Function(ClassInfo is nestedClass){
				auditClass(classDef: nestedClass);
			},
			Statement:Expr: local Function(Expression is exprStmt){
				auditExpression(expr: exprStmt, file: file);
			},
			Statement:Forward: local Function([NamedArg] is forwardArgs){
				local Int is fi: 0;
				while { fi < forwardArgs:length() } {
					auditExpression(expr: forwardArgs:get(index: fi):value, file: file);
					fi++;
				}
			}
		]
	}

	## Walks one expression, auditing calls it contains.
	Function is auditExpression(Expression is expr, String is file){
		match expr when [
			Expression:Call: local Function(CallData is cd){
				auditReceiver(call: cd, file: file);
				auditExpression(expr: cd:target, file: file);
				local Int is ai: 0;
				while { ai < cd:args:length() } {
					auditExpression(expr: cd:args:get(index: ai):value, file: file);
					ai++;
				}
			},
			Expression:Binary: local Function(String is op, Expression is leftExpr, Expression is rightExpr){
				auditExpression(expr: leftExpr, file: file);
				auditExpression(expr: rightExpr, file: file);
			},
			Expression:Unary: local Function(String is op, Expression is operand){
				auditExpression(expr: operand, file: file);
			},
			Expression:ArrayLit: local Function([Expression] is items){
				local Int is ii: 0;
				while { ii < items:length() } {
					auditExpression(expr: items:get(index: ii), file: file);
					ii++;
				}
			},
			Expression:MapLit: local Function([Expression] is keys, [Expression] is values){
				local Int is ki: 0;
				while { ki < keys:length() } {
					auditExpression(expr: keys:get(index: ki), file: file);
					ki++;
				}
				local Int is vi: 0;
				while { vi < values:length() } {
					auditExpression(expr: values:get(index: vi), file: file);
					vi++;
				}
			},
			Expression:Cast: local Function(Expression is target, String is targetType, [Expression] is args){
				auditExpression(expr: target, file: file);
				local Int is ai: 0;
				while { ai < args:length() } {
					auditExpression(expr: args:get(index: ai), file: file);
					ai++;
				}
			},
			Expression:FieldAccess: local Function(Expression is target, String is field){
				auditExpression(expr: target, file: file);
			},
			Expression:Index: local Function(Expression is target, Expression is index){
				auditExpression(expr: target, file: file);
				auditExpression(expr: index, file: file);
			},
			Expression:AnonFn: local Function(Type is returnType, [Parameter] is params, [Statement] is body){
				local Int is si: 0;
				while { si < body:length() } {
					auditStatement(stmt: body:get(index: si), file: file);
					si++;
				}
			}
		] default {}
	}

	## Classifies one call's receiver: flags class-named calls invoking non-init members.
	Function is auditReceiver(CallData is call, String is file){
		local String is name: '';
		local Boolean is isFloorChain: false;
		local Boolean is recognizedTarget: false;
		match call:target when [
			Expression:Ident: local Function(String is targetName){
				name: targetName;
				recognizedTarget: true;
			},
			Expression:Path: local Function([String] is segs){
				if { segs:length() > 0 } then {
					name: segs:get(index: segs:length() - 1);
					each segs { (String is seg)
						if { seg == 'sysinternal' } then {
							isFloorChain: true;
						}
					}
					recognizedTarget: true;
				}
			}
		] default {}
		if { !recognizedTarget || isFloorChain || name == '' || name == ':' } then {
			return;
		}
		if { call:name == 'init' } then {
			return;
		}
		if { isUpperName(name: name) } then {
			if { auditEnums:has(key: name) } then {
				return;
			}
			local Boolean is isExempt: false;
			each exemptClasses { (String is e)
				if { e == name } then {
					isExempt: true;
				}
			}
			if { isExempt } then {
				return;
			}
			if { !auditClasses:has(key: name) } then {
				return;
			}
			if { auditOwnerImportsAs(name: name) } then {
				return;
			}
			if { isHeldMember(clsName: name, memberName: call:name) } then {
				return;
			}
		} else {
			local Boolean is isAlias: false;
			each floorAliases { (String is a)
				if { a == name } then {
					isAlias: true;
				}
			}
			if { !isAlias } then {
				return;
			}
		}
		local String is msg: "Instance-model worklist: '{{name}}:{{call:name}}' calls a member through a class name ({{file}}).";
		auditIssues:push(item: LintIssue(line: 0, isWarning: false, message: msg));
	}

	## True when the class under audit, or any ancestor, instance-imports [name].
	Function of Boolean is auditOwnerImportsAs(String is name){
		return auditImportsAsAnywhere(clsName: auditOwner:name, targetName: name);
	}

	## Recursive import search over the audit's ancestor lattice.
	Function of Boolean is auditImportsAsAnywhere(String is clsName, String is targetName, Map of String is visited: Map()){
		if { clsName == '' || clsName == 'Any' || visited:has(key: clsName) } then {
			return false;
		}
		visited:set(key: clsName, value: 'true');
		local ClassInfo is cls: auditClassNodes:get(key: clsName, default: auditOwner);
		if { cls:name != clsName } then {
			return false;
		}
		if { cls:instanceImportsAs(name: targetName) } then {
			return true;
		}
		local Boolean is viaParent: false;
		each cls:baseClasses { (String is baseName)
			if { !viaParent && auditImportsAsAnywhere(clsName: baseName, targetName: targetName, visited: visited) } then {
				viaParent: true;
			}
		}
		return viaParent;
	}

	## True when [memberName] is a held member on [clsName] or any of its ancestors.
	Function of Boolean is isHeldMember(String is clsName, String is memberName, Map of String is visited: Map()){
		if { clsName == '' || clsName == 'Any' || visited:has(key: clsName) } then {
			return false;
		}
		visited:set(key: clsName, value: 'true');
		local Boolean is found: false;
		local Int is ci: 0;
		while { !found && ci < auditClassList:length() } {
			local ClassInfo is cls: auditClassList:get(index: ci);
			if { cls:name == clsName } then {
				local Int is mi: 0;
				while { !found && mi < cls:members:length() } {
					local Member is m: cls:members:get(index: mi);
					if { m:name == memberName && m:hasModifier(kw: Keyword:HELD) } then {
						found: true;
					}
					mi++;
				}
				if { !found } then {
					each cls:baseClasses { (String is baseName)
						if { !found && isHeldMember(clsName: baseName, memberName: memberName, visited: visited) } then {
							found: true;
						}
					}
				}
			}
			ci++;
		}
		return found;
	}

	## True when [name] starts with an uppercase letter.
	Function of Boolean is isUpperName(String is name){
		if { name:length() == 0 } then {
			return false;
		}
		local String is first: name:charAt(index: 0, default: '');
		return match(on: first, when: [
			['A', 'B', 'C', 'D', 'E', 'F', 'G', 'H', 'I', 'J', 'K', 'L', 'M']: { true },
			['N', 'O', 'P', 'Q', 'R', 'S', 'T', 'U', 'V', 'W', 'X', 'Y', 'Z']: { true },
			else: { false }
		]);
	}

	## Prints the audit worklist: per-site lines, then the total count.
	Function is auditReport(String is filePath, [LintIssue] is issues){
		Output:line("Instance-model audit of '{{filePath}}':");
		times issues:length() { (Int is ii)
			Output:line(issues:get(index: ii):toString());
		}
		Output:line("Instance-model worklist: {{issues:length()}} call site(s) must migrate (Phase 0.5).");
	}
}
