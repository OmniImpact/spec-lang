#! Package base:tooling:lint:rules
#! Checks `using` declarations against ancestor classes so inherited imports are absorbed via `merge`.

Class of LintRule is MergeUsingRule{
	replace [String] is namespace: ['base', 'tooling', 'lint', 'rules'];

	merge [[String]] is using: [
		['base', 'text', TextEdit],
		['base', 'tooling', 'lint', LintRule],
		['base', 'compiler', 'lexer', Keyword]
	];

	Map of ClassInfo is knownClasses: Map();

	replace Function is init(){
		knownClasses: Map();
	}

	replace Function of String is id(){
		'merge-using';
	}

	replace Function of String is description(){
		'Systematically checks if `using` imports can be absorbed from ancestor classes via `merge`.';
	}

	replace Function of Boolean is isWarning(){
		false;
	}

	replace Function of Boolean is canFix(){
		true;
	}

	replace Function of [LintFix] is collectFixes(String is source, ProgramNode is program, [LintIssue] is issues){
		local [LintFix] is fixes: [];
		local Array of String is srcLines: source:lines();
		local [LintIssue] is localIssues: [];
		checkProgram(program: program, issues: localIssues);
		times localIssues:length() { (Int is ii)
			local LintIssue is iss: localIssues:get(index: ii);
			if { iss:message:startsWith(prefix: "Use 'merge' instead of 'replace' on 'using'") } then {
				local Int is ln: iss:line;
				if { ln >= 1 && ln <= srcLines:length() } then {
					local String is line: srcLines:get(index: ln - 1);
					local Int is repIdx: line:indexOf(search: 'replace ', default: -1);
					if { repIdx >= 0 && line:contains(needle: 'is using') } then {
						fixes:push(item: LintFix(
							ruleId: id(),
							title: "Change 'replace' to 'merge' on 'using'",
							safe: true,
							edits: [TextEdit(startLine: ln, startCol: repIdx, endLine: ln, endCol: repIdx + 7, newText: 'merge')]
						));
					}
				}
			}
			if { iss:message:contains(needle: 'as Conditional()') || iss:message:contains(needle: 'as Loops()') } then {
				collectRedundantUsingFixes(iss: iss, srcLines: srcLines, fixes: fixes);
			}
		}
		return fixes;
	}

	local Function is collectRedundantUsingFixes(LintIssue is iss, Array of String is srcLines, [LintFix] is fixes){
		local Boolean is hasCond: iss:message:contains(needle: 'as Conditional()');
		local Boolean is hasLoops: iss:message:contains(needle: 'as Loops()');
		local Int is scanLn: iss:line + 1;
		while { scanLn <= srcLines:length() } {
			local String is sTrim: srcLines:get(index: scanLn - 1):trim();
			if { sTrim == '];' } then { return; }
			local Boolean is isRedund: (hasCond && sTrim == "['base', 'sys', as Conditional()],")
				|| (hasLoops && sTrim == "['base', 'sys', as Loops()],");
			local Boolean is isLast: (hasCond && sTrim == "['base', 'sys', as Conditional()]")
				|| (hasLoops && sTrim == "['base', 'sys', as Loops()]");
			if { isRedund } then {
				fixes:push(item: LintFix(
					ruleId: id(),
					title: "Remove redundant inherited import from 'using'",
					safe: true,
					edits: [TextEdit(startLine: scanLn, startCol: 0, endLine: scanLn + 1, endCol: 0, newText: '')]
				));
			} else { if { isLast && scanLn > iss:line + 1 } then {
				local String is prevLine: srcLines:get(index: scanLn - 2);
				local Int is commaIdx: prevLine:length() - 1;
				if { commaIdx >= 0 && prevLine:charAt(index: commaIdx, default: '') == ',' } then {
					fixes:push(item: LintFix(
						ruleId: id(),
						title: "Remove trailing redundant inherited import from 'using'",
						safe: true,
						edits: [
							TextEdit(startLine: scanLn - 1, startCol: commaIdx, endLine: scanLn - 1, endCol: commaIdx + 1, newText: ''),
							TextEdit(startLine: scanLn, startCol: 0, endLine: scanLn + 1, endCol: 0, newText: '')
						]
					));
				}
			} }
			scanLn: scanLn + 1;
		}
	}

	## Registers loaded classes from an external class table (e.g. Linter audit) for cross-file parent lookup.
	Function is setKnownClasses(Map of ClassInfo is classes){
		knownClasses: classes;
	}

	local Function of String is leafKey(Expression is expr){
		local String is out: '';
		match expr when [
			Expression:Ident: local Function(String is name){ out: name; },
			Expression:StringLit: local Function(String is value){ out: value; },
			Expression:UsingAs: local Function(String is className, [NamedArg] is _args){
				if { expr:usingAsAlias == '' } then {
					out: "as {{className}}()";
				} else {
					out: "as {{className}} is {{expr:usingAsAlias}}";
				}
			}
		] default {}
		return out;
	}

	local Function of Array of String is extractUsingKeys(Expression is initExpr){
		local Array of String is keys: Array();
		match initExpr when [
			Expression:ArrayLit: local Function([Expression] is items){
				local Int is ii: 0;
				while { ii < items:length() } {
					match items:get(index: ii) when [
						Expression:ArrayLit: local Function([Expression] is segs){
							local String is prefix: '';
							local Int is n: segs:length();
							if { n > 0 } then {
								local Expression is lastSeg: segs:get(index: n - 1);
								local Int is pi: 0;
								while { pi < n - 1 } {
									local String is pk: leafKey(expr: segs:get(index: pi));
									if { pk != '' } then {
										prefix: if({ prefix == '' }, { pk }, { prefix . ':' . pk });
									}
									pi++;
								}
								match lastSeg when [
									Expression:ArrayLit: local Function([Expression] is grpItems){
										local Int is gi: 0;
										while { gi < grpItems:length() } {
											local String is gk: leafKey(expr: grpItems:get(index: gi));
											if { gk != '' } then {
												keys:add(item: if({ prefix == '' }, { gk }, { prefix . ':' . gk }));
											}
											gi++;
										}
									}
								] default {
									local String is lk: leafKey(expr: lastSeg);
									if { lk != '' } then {
										keys:add(item: if({ prefix == '' }, { lk }, { prefix . ':' . lk }));
									}
								}
							}
						}
					] default {}
					ii++;
				}
			}
		] default {}
		return keys;
	}

	local Function of String is classNamespace(ClassInfo is c){
		local Int is mi: 0;
		while { mi < c:members:length() } {
			local Member is m: c:members:get(index: mi);
			if { m:name == 'namespace' && m:hasInit } then {
				local Array of String is segs: Array();
				match m:initExpr when [
					Expression:ArrayLit: local Function([Expression] is items){
						local Int is ii: 0;
						while { ii < items:length() } {
							local String is s: leafKey(expr: items:get(index: ii));
							if { s != '' } then { segs:add(item: s); }
							ii++;
						}
					}
				] default {}
				if { segs:length() > 0 } then {
					return segs:join(separator: ':');
				}
			}
			mi++;
		}
		return '';
	}

	local Function of String is qualifiedName(ClassInfo is c){
		local String is ns: classNamespace(c: c);
		if { ns != '' } then { return ns . ':' . c:name; }
		return c:name;
	}

	local Function of String is resolveParentKey(ClassInfo is child, String is baseName){
		local Int is mi: 0;
		while { mi < child:members:length() } {
			local Member is m: child:members:get(index: mi);
			if { m:name == 'using' && m:hasInit } then {
				local Array of String is keys: extractUsingKeys(initExpr: m:initExpr);
				local Int is ki: 0;
				while { ki < keys:length() } {
					local String is k: keys:get(index: ki);
					if { k == baseName || k:endsWith(suffix: ':' . baseName) } then {
						return k;
					}
					ki++;
				}
			}
			mi++;
		}
		local String is ns: classNamespace(c: child);
		if { ns != '' } then { return ns . ':' . baseName; }
		return baseName;
	}

	local Function is registerClassesFromProgram(ProgramNode is program, Map of ClassInfo is out){
		local Int is i: 0;
		while { i < program:classes:length() } {
			local ClassInfo is c: program:classes:get(index: i);
			out:set(key: qualifiedName(c: c), value: c);
			local Int is mi: 0;
			while { mi < c:members:length() } {
				local Member is m: c:members:get(index: mi);
				if { m:kind == MemberKind:CLASS } then {
					out:set(key: qualifiedName(c: m:nestedClass), value: m:nestedClass);
				}
				mi++;
			}
			i++;
		}
	}

	local Function is visitAncestorParent(
		ClassInfo is curClass,
		String is curName,
		Map of ClassInfo is classMap,
		Map of Boolean is visited,
		Array of ClassInfo is work,
		Map of String is out
	){
		if { curName == '' || curName == 'Class' || curName == 'Enum' } then { return; }
		local String is lookupKey: resolveParentKey(child: curClass, baseName: curName);
		if { visited:has(key: lookupKey) } then { return; }
		visited:set(key: lookupKey, value: true);
		local ClassInfo is parent: classMap:get(key: lookupKey, default: ClassInfo(name: '', baseClass: '', members: []));
		if { parent:name == '' } then {
			parent: classMap:get(key: curName, default: ClassInfo(name: '', baseClass: '', members: []));
		}
		if { parent:name == '' || qualifiedName(c: parent) == qualifiedName(c: curClass) } then { return; }
		times parent:members:length() { (Int is mi)
			local Member is pm: parent:members:get(index: mi);
			if { pm:name == 'using' && pm:hasInit } then {
				addMissingKeys(keys: extractUsingKeys(initExpr: pm:initExpr), provider: parent:name, out: out);
			}
		}
		work:add(item: parent);
	}

	local Function is collectAncestorUsing(ClassInfo is classDef, Map of ClassInfo is classMap, Map of String is out){
		# Every non-Enum class implicitly inherits `as Conditional()` and `as Loops()` from Class.
		out:set(key: 'base:sys:as Conditional()', value: 'Class');
		out:set(key: 'base:sys:as Loops()', value: 'Class');

		local Map of Boolean is visited: Map();
		local Array of ClassInfo is work: Array([classDef]);
		local Int is wi: 0;
		while { wi < work:length() } {
			local ClassInfo is curClass: work:get(index: wi);
			wi++;
			if { curClass:baseClasses:length() > 0 } then {
				times curClass:baseClasses:length() { (Int is bi)
					visitAncestorParent(
						curClass: curClass, curName: curClass:baseClasses:get(index: bi),
						classMap: classMap, visited: visited, work: work, out: out
					);
				}
			} else {
				visitAncestorParent(
					curClass: curClass, curName: curClass:baseClass,
					classMap: classMap, visited: visited, work: work, out: out
				);
			}
		}
	}

	local Function is addMissingKeys(Array of String is keys, String is provider, Map of String is out){
		local Int is ki: 0;
		while { ki < keys:length() } {
			local String is k: keys:get(index: ki);
			if { !out:has(key: k) } then {
				out:set(key: k, value: provider);
			}
			ki++;
		}
	}

	replace Function is checkProgram(ProgramNode is program, [LintIssue] is issues){
		local Map of ClassInfo is classMap: Map();
		local Array of String is kKeys: knownClasses:keys();
		local Int is ki: 0;
		while { ki < kKeys:length() } {
			local String is kn: kKeys:get(index: ki);
			classMap:set(key: kn, value: knownClasses:get(key: kn, default: ClassInfo(name: '', baseClass: '', members: [])));
			ki++;
		}
		registerClassesFromProgram(program: program, out: classMap);

		local Int is ci: 0;
		while { ci < program:classes:length() } {
			checkClassWithMap(classDef: program:classes:get(index: ci), classMap: classMap, issues: issues);
			ci++;
		}
	}

	local Function of Boolean is isBootstrapOrEnum(ClassInfo is c){
		if { c:baseClass == 'Enum' } then { return true; }
		local String is n: c:name;
		if { n == 'Class' || n == 'Enum' || n == 'Conditional' || n == 'Loops' || n == 'Introspection' } then {
			return true;
		}
		local String is ns: classNamespace(c: c);
		if { ns == 'base:core' || ns == 'base:struct' || ns == 'base:sys' } then {
			return true;
		}
		return false;
	}

	local Function is checkClassWithMap(ClassInfo is classDef, Map of ClassInfo is classMap, [LintIssue] is issues){
		if { isBootstrapOrEnum(c: classDef) } then { return; }
		local Map of String is inherited: Map();
		collectAncestorUsing(classDef: classDef, classMap: classMap, out: inherited);

		local Int is mi: 0;
		while { mi < classDef:members:length() } {
			local Member is m: classDef:members:get(index: mi);
			if { m:name == 'using' && m:hasInit } then {
				local Array of String is ownKeys: extractUsingKeys(initExpr: m:initExpr);
				local Array of String is redundant: Array();
				local String is firstProvider: '';
				local Int is oi: 0;
				while { oi < ownKeys:length() } {
					local String is k: ownKeys:get(index: oi);
					if { inherited:has(key: k) } then {
						redundant:add(item: k);
						if { firstProvider == '' } then {
							firstProvider: inherited:get(key: k, default: 'parent');
						}
					}
					oi++;
				}
				if { redundant:length() > 0 } then {
					local String is listStr: redundant:join(separator: ', ');
					if { m:hasModifier(kw: Keyword:REPLACE) && !m:hasModifier(kw: Keyword:MERGE) } then {
						issues:push(item: LintIssue(
							line: m:line,
							isWarning: isWarning(),
							message: "Use 'merge' instead of 'replace' on 'using' and remove inherited import(s) from {{firstProvider}}: {{listStr}}"
						));
					} else { if { m:hasModifier(kw: Keyword:MERGE) } then {
						issues:push(item: LintIssue(
							line: m:line,
							isWarning: isWarning(),
							message: "Redundant 'using' import(s) already inherited via 'merge' from {{firstProvider}}: {{listStr}}"
						));
					} }
				}
			}
			if { m:kind == MemberKind:CLASS } then {
				checkClassWithMap(classDef: m:nestedClass, classMap: classMap, issues: issues);
			}
			mi++;
		}
	}
}
