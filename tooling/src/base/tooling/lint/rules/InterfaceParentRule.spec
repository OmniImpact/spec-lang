#! Package base:tooling:lint:rules
#! Flags `Interface` declarations that extend a non-`Interface` parent type.

Class of LintRule is InterfaceParentRule{
	replace [String] is namespace: ['base', 'tooling', 'lint', 'rules'];

	merge [[String]] is using: [
		['base', 'tooling', 'analysis', WorkspaceIndex],
		['base', 'tooling', 'lint', LintRule]
	];

	replace Function of String is id(){
		return 'interface-parent';
	}

	replace Function of String is description(){
		return "Ensures 'Interface' declarations only extend other 'Interface' types.";
	}

	replace Function of Boolean is isWarning(){
		return true;
	}

	local Function is inspectClass(ClassInfo is cls, WorkspaceIndex is index, [LintIssue] is issues){
		if { cls:declKind == 'Interface' } then {
			times cls:baseClasses:length() { (Int is bi)
				local String is bn: cls:baseClasses:get(index: bi);
				if { bn != '' && !index:isImplicitRoot(name: bn) } then {
					local ClassInfo is parent: index:findClassInScope(scopeCls: cls, name: bn);
					if { parent:name != '' && parent:declKind != 'Interface' } then {
						issues:push(item: LintIssue(
							line: cls:line,
							isWarning: isWarning(),
							message: "Interface '{{cls:name}}' cannot extend {{parent:declKind}} '{{parent:name}}'; interfaces may only extend other interfaces."
						));
					}
				}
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
