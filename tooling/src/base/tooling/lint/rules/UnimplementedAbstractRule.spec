#! Package base:tooling:lint:rules
#! Flags concrete `Class` declarations missing implementations of abstract methods
#! inherited from transitive `Interface` or `Partial` ancestors.

Class of LintRule is UnimplementedAbstractRule{
	replace [String] is namespace: ['base', 'tooling', 'lint', 'rules'];

	merge [[String]] is using: [
		['base', 'tooling', 'analysis', WorkspaceIndex],
		['base', 'tooling', 'lint', LintRule]
	];

	replace Function of String is id(){
		return 'unimplemented-abstract';
	}

	replace Function of String is description(){
		return "Ensures concrete 'Class' declarations implement all abstract methods from transitive ancestors.";
	}

	replace Function of Boolean is isWarning(){
		return true;
	}

	local Function is inspectClass(ClassInfo is cls, WorkspaceIndex is index, [LintIssue] is issues){
		if { cls:declKind == 'Class' && !index:isImplicitRoot(name: cls:name) && !index:isSysInternalClass(cls: cls) } then {
			local [Member] is missing: index:unimplementedAbstractsOf(cls: cls);
			times missing:length() { (Int is mi)
				local Member is am: missing:get(index: mi);
				issues:push(item: LintIssue(
					line: cls:line,
					isWarning: isWarning(),
					message: "Class '{{cls:name}}' must implement abstract method '{{am:name}}'."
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
}
