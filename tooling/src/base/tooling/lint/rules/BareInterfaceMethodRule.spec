#! Package base:tooling:lint:rules
#! Flags empty `{}` method bodies on interface-style classes, recommending bare `;` declarations.

Class of LintRule is BareInterfaceMethodRule{
	replace [String] is namespace: ['base', 'tooling', 'lint', 'rules'];

	merge [[String]] is using: [
		['base', 'tooling', 'lint', [LintRule, SourceMasker]],
		['base', 'compiler', 'lexer', Keyword]
	];

	local [String] is maskedLines: [];

	replace Function of String is id(){
		return 'bare-interface-method';
	}

	replace Function of String is description(){
		return "Flags empty '{}' method bodies on interface classes; use bare ';' declarations instead.";
	}

	replace Function of Boolean is isWarning(){
		return false;
	}

	replace Function is checkSource(String is source, [LintIssue] is _issues){
		maskedLines: [];
		local SourceMasker is masker: SourceMasker();
		local Array of String is rawLines: source:split(delimiter: "\n");
		while([Int is i: 0], { i < rawLines:length() }, {
			maskedLines:push(item: masker:maskLine(line: rawLines:get(index: i)));
			i++;
		});
	}

	replace Function is checkClass(ClassInfo is classDef, [LintIssue] is issues){
		local Boolean is hasDataFields: false;
		local Boolean is hasNonEmptyMethod: false;
		local Int is methodCount: 0;

		while([Int is mi: 0], { mi < classDef:members:length() }, {
			local Member is m: classDef:members:get(index: mi);
			if { m:kind == MemberKind:FIELD && m:name != 'namespace' && m:name != 'using' } then {
				hasDataFields: true;
			}
			if { m:kind == MemberKind:METHOD && m:name != 'init' } then {
				methodCount++;
				if { m:body:length() > 0 } then {
					hasNonEmptyMethod: true;
				}
			}
			if { m:kind == MemberKind:CLASS } then {
				checkClass(classDef: m:nestedClass, issues: issues);
			}
			mi++;
		});

		if { !hasDataFields && methodCount > 0 && !hasNonEmptyMethod } then {
			while([Int is mi: 0], { mi < classDef:members:length() }, {
				local Member is m: classDef:members:get(index: mi);
				if { m:kind == MemberKind:METHOD && m:name != 'init' && !m:hasModifier(kw: Keyword:REPLACE) && m:line > 0 && m:line <= maskedLines:length() } then {
					local String is ln: maskedLines:get(index: m:line - 1);
					if { ln:sContains(needle: '{') } then {
						issues:push(item: LintIssue(
							line: m:line,
							isWarning: isWarning(),
							message: "Interface method '{{m:name}}' has an empty '{}' body; use a bare ';' declaration instead."
						));
					}
				}
				mi++;
			});
		}
	}
}
