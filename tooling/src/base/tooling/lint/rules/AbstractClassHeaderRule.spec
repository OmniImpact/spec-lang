#! Package base:tooling:lint:rules
#! Flags concrete `Class` declarations that declare abstract (`;`-terminated) methods
#! and offers safe auto-fixes to `Interface` or `Partial`.

Class of LintRule is AbstractClassHeaderRule{
	replace [String] is namespace: ['base', 'tooling', 'lint', 'rules'];

	merge [[String]] is using: [
		['base', 'compiler', 'lexer', Keyword],
		['base', 'text', TextEdit],
		['base', 'tooling', 'analysis', WorkspaceIndex],
		['base', 'tooling', 'lint', LintRule]
	];

	replace Function of String is id(){
		return 'abstract-class-header';
	}

	replace Function of String is description(){
		return "Flags concrete 'Class' declarations with abstract ';' methods; use 'Interface' or 'Partial'.";
	}

	replace Function of Boolean is isWarning(){
		return true;
	}

	replace Function of Boolean is canFix(){
		return true;
	}

	local Function of String is firstAbstractMethod(ClassInfo is cls, WorkspaceIndex is index){
		local Int is mi: 0;
		while { mi < cls:members:length() } {
			local Member is m: cls:members:get(index: mi);
			if { !m:hasModifier(kw: Keyword:HELD) && index:isAbstractMethod(m: m) } then {
				return m:name;
			}
			mi++;
		}
		return '';
	}

	local Function of String is recommendedHeader(ClassInfo is cls, WorkspaceIndex is index){
		local Int is mi: 0;
		while { mi < cls:members:length() } {
			local Member is m: cls:members:get(index: mi);
			if { m:kind == MemberKind:METHOD && !m:hasModifier(kw: Keyword:HELD) && !index:isAbstractMethod(m: m) } then {
				return 'Partial';
			}
			if { m:kind == MemberKind:FIELD && !m:hasModifier(kw: Keyword:HELD) } then {
				local Boolean is isMeta: m:name == 'namespace' || m:name == 'using' || m:name == 'castable';
				if { !isMeta } then {
					return 'Partial';
				}
			}
			mi++;
		}
		local Int is bi: 0;
		while { bi < cls:baseClasses:length() } {
			local String is bn: cls:baseClasses:get(index: bi);
			if { bn != '' && !index:isImplicitRoot(name: bn) } then {
				local ClassInfo is parent: index:findClassInScope(scopeCls: cls, name: bn);
				if { parent:name == '' || parent:declKind != 'Interface' } then {
					return 'Partial';
				}
			}
			bi++;
		}
		return 'Interface';
	}

	local Function is inspectClass(ClassInfo is cls, WorkspaceIndex is index, [LintIssue] is issues){
		if { cls:declKind == 'Class' && !index:isImplicitRoot(name: cls:name) && !index:isSysInternalClass(cls: cls) } then {
			local String is absName: firstAbstractMethod(cls: cls, index: index);
			if { absName != '' } then {
				local String is target: recommendedHeader(cls: cls, index: index);
				issues:push(item: LintIssue(
					line: cls:line,
					isWarning: isWarning(),
					message: "Concrete Class '{{cls:name}}' declares abstract method '{{absName}}'; declare it as '{{target}}' instead."
				));
			}
		}
		times cls:members:length() { (Int is mi)
			local Member is m: cls:members:get(index: mi);
			if { m:kind == MemberKind:CLASS && m:nestedClass:name != '' } then {
				inspectClass(cls: m:nestedClass, index: index, issues: issues);
			}
		}
	}

	replace Function is checkProgram(ProgramNode is _program, [LintIssue] is _issues){
		return;
	}

	replace Function is checkProgramWithIndex(ProgramNode is program, WorkspaceIndex is index, [LintIssue] is issues){
		times program:classes:length() { (Int is ci)
			inspectClass(cls: program:classes:get(index: ci), index: index, issues: issues);
		}
	}

	local Function is collectClassFixes(ClassInfo is cls, WorkspaceIndex is index, Array of String is srcLines, [LintFix] is fixes){
		if { cls:declKind == 'Class' && !index:isImplicitRoot(name: cls:name) && !index:isSysInternalClass(cls: cls) } then {
			local String is absName: firstAbstractMethod(cls: cls, index: index);
			if { absName != '' && cls:line > 0 && cls:line <= srcLines:length() } then {
				local String is lineText: srcLines:get(index: cls:line - 1);
				local Int is col: 0;
				while { col < lineText:length() && (lineText:charAt(index: col, default: '') == "\t" || lineText:charAt(index: col, default: '') == ' ') } {
					col++;
				}
				if { col + 5 <= lineText:length() && lineText:substring(start: col, end: col + 5) == 'Class' } then {
					local String is target: recommendedHeader(cls: cls, index: index);
					fixes:push(item: LintFix(
						ruleId: id(),
						title: "Change 'Class' to '{{target}}' for '{{cls:name}}'",
						safe: true,
						edits: [TextEdit(startLine: cls:line, startCol: col, endLine: cls:line, endCol: col + 5, newText: target)]
					));
				}
			}
		}
		times cls:members:length() { (Int is mi)
			local Member is m: cls:members:get(index: mi);
			if { m:kind == MemberKind:CLASS && m:nestedClass:name != '' } then {
				collectClassFixes(cls: m:nestedClass, index: index, srcLines: srcLines, fixes: fixes);
			}
		}
	}

	replace Function of [LintFix] is collectFixesWithIndex(String is source, ProgramNode is program, WorkspaceIndex is index, [LintIssue] is _issues){
		local [LintFix] is fixes: [];
		local Array of String is srcLines: source:lines();
		times program:classes:length() { (Int is ci)
			collectClassFixes(cls: program:classes:get(index: ci), index: index, srcLines: srcLines, fixes: fixes);
		}
		return fixes;
	}
}
