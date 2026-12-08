#! Package base:tooling:lint
#! AST-level evaluator for `SpecLintOverrides` (`lintOverrides: [LintOverride]`),
#! filtering suppressed [LintIssue]s centrally in [Linter].

Class is LintOverrideFilter{
	replace [String] is namespace: ['base', 'tooling', 'lint'];

	merge [[String]] is using: [
		['base', 'compiler', 'ast', [ProgramNode, ClassInfo, Member, MemberKind, Expression, CallData, NamedArg]],
		['base', 'struct', [Array, Map]],
		['base', 'tooling', 'lint', [LintIssue, ParsedLintOverride]]
	];

	local Function of Boolean is hasOverridesParent(ClassInfo is c){
		local Boolean is found: false;
		local Int is i: 0;
		while { !found && i < c:baseClasses:length() } {
			local String is bc: c:baseClasses:get(index: i);
			if { bc == 'SpecLintOverrides' || bc:endsWith(suffix: ':SpecLintOverrides') } then {
				found: true;
			}
			i++;
		}
		return found;
	}

	local Function of Int is findBlockEndLine(Array of String is lines, Int is startLine){
		local Int is n: lines:length();
		if { startLine <= 0 || startLine > n } then { return n; }
		local Int is depth: 0;
		local Boolean is sawOpen: false;
		local Int is li: startLine - 1;
		while { li < n } {
			local String is ln: lines:get(index: li, default: '');
			local Boolean is inSingle: false;
			local Boolean is inDouble: false;
			local Boolean is escaped: false;
			local Int is ci: 0;
			local Int is len: ln:length();
			while { ci < len } {
				local String is ch: ln:charAt(index: ci, default: '');
				if { escaped } then {
					escaped: false;
				} else {
					if { inSingle } then {
						if { ch == "\\" } then { escaped: true; } else { if { ch == '\'' } then { inSingle: false; } }
					} else {
						if { inDouble } then {
							if { ch == "\\" } then { escaped: true; } else { if { ch == '"' } then { inDouble: false; } }
						} else {
							if { ch == '#' } then {
								ci: len;
							} else {
								if { ch == '\'' } then { inSingle: true; }
								else { if { ch == '"' } then { inDouble: true; }
								else { if { ch == '{' } then {
									depth++;
									sawOpen: true;
								} else { if { ch == '}' } then {
									depth--;
									if { sawOpen && depth <= 0 } then {
										return li + 1;
									}
								} } } }
							}
						}
					}
				}
				ci++;
			}
			li++;
		}
		return n;
	}

	local Function of String is extractRuleId(Expression is expr){
		local String is variant: '';
		match expr when [
			Expression:Path: local Function([String] is segs){
				if { segs:length() > 0 } then {
					variant: segs:get(index: segs:length() - 1);
				}
			},
			Expression:Ident: local Function(String is name){
				variant: name;
			}
		] default {}
		if { variant == '' } then { return ''; }
		return variant:toLower():replaceAll(search: '_', replacement: '-');
	}

	local Function of String is extractStringLit(Expression is expr){
		local String is out: '';
		match expr when [
			Expression:StringLit: local Function(String is value){ out: value; }
		] default {}
		return out;
	}

	local Function of Int is extractIntLit(Expression is expr){
		local Int is out: 0;
		match expr when [
			Expression:NumberLit: local Function(Int is value, String is text){
				out: if({ value != 0 }, { value }, { text:parseInt(default: 0) });
			}
		] default {}
		return out;
	}

	local Function of Expression is findNamedArg(CallData is cd, String is name, Int is posFallback){
		local Int is i: 0;
		while { i < cd:args:length() } {
			local NamedArg is a: cd:args:get(index: i);
			if { a:name == name } then { return a:value; }
			i++;
		}
		if { posFallback >= 0 && posFallback < cd:args:length() } then {
			return cd:args:get(index: posFallback):value;
		}
		return Expression:Unknown;
	}

	local Function is parseTargetExpr(
		Expression is tExpr,
		String is ruleId,
		Int is classStart,
		Int is classEnd,
		Map of Int is memberStarts,
		Map of Int is memberEnds,
		[ParsedLintOverride] is out
	){
		match tExpr when [
			Expression:Path: local Function([String] is segs){
				if { segs:length() > 0 && segs:get(index: segs:length() - 1) == 'All' } then {
					out:push(item: ParsedLintOverride(
						ruleId: ruleId, targetKind: 'all',
						classStart: classStart, classEnd: classEnd,
						memberStarts: memberStarts, memberEnds: memberEnds
					));
				}
			},
			Expression:Ident: local Function(String is name){
				if { name == 'All' } then {
					out:push(item: ParsedLintOverride(
						ruleId: ruleId, targetKind: 'all',
						classStart: classStart, classEnd: classEnd,
						memberStarts: memberStarts, memberEnds: memberEnds
					));
				}
			},
			Expression:Call: local Function(CallData is cd){
				local String is fnName: cd:name;
				if { fnName == 'Member' } then {
					local String is mName: extractStringLit(expr: findNamedArg(cd: cd, name: 'name', posFallback: 0));
					if { mName != '' } then {
						out:push(item: ParsedLintOverride(
							ruleId: ruleId, targetKind: 'member', targetName: mName,
							classStart: classStart, classEnd: classEnd,
							memberStarts: memberStarts, memberEnds: memberEnds
						));
					}
				} else { if { fnName == 'Local' } then {
					local String is lName: extractStringLit(expr: findNamedArg(cd: cd, name: 'name', posFallback: 0));
					if { lName != '' } then {
						out:push(item: ParsedLintOverride(
							ruleId: ruleId, targetKind: 'local', targetName: lName,
							classStart: classStart, classEnd: classEnd,
							memberStarts: memberStarts, memberEnds: memberEnds
						));
					}
				} else { if { fnName == 'AtLine' } then {
					local Int is ln: extractIntLit(expr: findNamedArg(cd: cd, name: 'line', posFallback: 0));
					if { ln > 0 } then {
						out:push(item: ParsedLintOverride(
							ruleId: ruleId, targetKind: 'line', targetLine: ln,
							classStart: classStart, classEnd: classEnd,
							memberStarts: memberStarts, memberEnds: memberEnds
						));
					}
				} } }
			}
		] default {}
	}

	local Function is parseOverrideItem(
		Expression is item,
		Int is classStart,
		Int is classEnd,
		Map of Int is memberStarts,
		Map of Int is memberEnds,
		[ParsedLintOverride] is out
	){
		match item when [
			Expression:Call: local Function(CallData is cd){
				local String is ruleId: extractRuleId(expr: findNamedArg(cd: cd, name: 'rule', posFallback: 0));
				if { ruleId == '' } then { return; }
				local Expression is targetsExpr: findNamedArg(cd: cd, name: 'targets', posFallback: 1);
				local Boolean is hadTargets: false;
				match targetsExpr when [
					Expression:ArrayLit: local Function([Expression] is items){
						hadTargets: true;
						times items:length() { (Int is ti)
							parseTargetExpr(
								tExpr: items:get(index: ti), ruleId: ruleId,
								classStart: classStart, classEnd: classEnd,
								memberStarts: memberStarts, memberEnds: memberEnds,
								out: out
							);
						}
					}
				] default {}
				if { !hadTargets } then {
					out:push(item: ParsedLintOverride(
						ruleId: ruleId, targetKind: 'all',
						classStart: classStart, classEnd: classEnd,
						memberStarts: memberStarts, memberEnds: memberEnds
					));
				}
			}
		] default {}
	}

	local Function is collectClassOverrides(ClassInfo is classDef, Array of String is lines, [ParsedLintOverride] is out){
		local Int is classStart: classDef:line;
		local Int is classEnd: findBlockEndLine(lines: lines, startLine: classStart);

		if { hasOverridesParent(c: classDef) } then {
			local Map of Int is memberStarts: Map();
			local Map of Int is memberEnds: Map();
			times classDef:members:length() { (Int is mi)
				local Member is m: classDef:members:get(index: mi);
				if { m:name != '' && m:line > 0 } then {
					memberStarts:set(key: m:name, value: m:line);
					if { m:kind == MemberKind:METHOD || m:kind == MemberKind:CLASS } then {
						memberEnds:set(key: m:name, value: findBlockEndLine(lines: lines, startLine: m:line));
					} else {
						memberEnds:set(key: m:name, value: m:line);
					}
				}
			}

			times classDef:members:length() { (Int is mi)
				local Member is m: classDef:members:get(index: mi);
				if { m:kind == MemberKind:FIELD && m:name == 'lintOverrides' && m:hasInit } then {
					match m:initExpr when [
						Expression:ArrayLit: local Function([Expression] is items){
							times items:length() { (Int is ii)
								parseOverrideItem(
									item: items:get(index: ii),
									classStart: classStart, classEnd: classEnd,
									memberStarts: memberStarts, memberEnds: memberEnds,
									out: out
								);
							}
						}
					] default {}
				}
			}
		}

		times classDef:members:length() { (Int is mi)
			local Member is m: classDef:members:get(index: mi);
			if { m:kind == MemberKind:CLASS } then {
				collectClassOverrides(classDef: m:nestedClass, lines: lines, out: out);
			}
		}
	}

	local Function of Boolean is issueMatchesRule(LintIssue is iss, ParsedLintOverride is r){
		if { r:ruleId != 'all' && r:ruleId != iss:ruleId } then { return false; }

		if { r:targetKind == 'line' } then {
			return iss:line == r:targetLine;
		}

		local Boolean is inClass: iss:line == 0 || (iss:line >= r:classStart && iss:line <= r:classEnd);
		if { !inClass } then { return false; }

		if { r:targetKind == 'all' } then {
			return true;
		}

		if { r:targetKind == 'member' } then {
			if { r:memberStarts:has(key: r:targetName) } then {
				local Int is ms: r:memberStarts:get(key: r:targetName, default: 0);
				local Int is me: r:memberEnds:get(key: r:targetName, default: ms);
				if { iss:line >= ms && iss:line <= me } then { return true; }
			}
			if { iss:message:contains(needle: "'{{r:targetName}}'") || iss:message:contains(needle: ":{{r:targetName}}'") } then {
				return true;
			}
			return false;
		}

		if { r:targetKind == 'local' } then {
			return iss:message:contains(needle: "'{{r:targetName}}'");
		}

		return false;
	}

	## Filters [issues] by removing any issue matched by a `SpecLintOverrides`
	## declaration on any class in [program].
	Function of [LintIssue] is filter(String is source, ProgramNode is program, [LintIssue] is issues){
		if { issues:length() == 0 } then { return issues; }
		local Array of String is lines: source:lines();
		local [ParsedLintOverride] is rules: [];
		times program:classes:length() { (Int is ci)
			collectClassOverrides(classDef: program:classes:get(index: ci), lines: lines, out: rules);
		}
		if { rules:length() == 0 } then { return issues; }

		local [LintIssue] is kept: [];
		times issues:length() { (Int is ii)
			local LintIssue is iss: issues:get(index: ii);
			local Boolean is suppressed: false;
			local Int is ri: 0;
			while { !suppressed && ri < rules:length() } {
				if { issueMatchesRule(iss: iss, r: rules:get(index: ri)) } then {
					suppressed: true;
				}
				ri++;
			}
			if { !suppressed } then {
				kept:push(item: iss);
			}
		}
		return kept;
	}
}
