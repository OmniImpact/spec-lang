#! Package base:tooling:lint:rules
#! Suggests compact grouped syntax when importing several items separately from the same package.

Class of LintRule is CompactUsingRule{
	replace [String] is namespace: ['base', 'tooling', 'lint', 'rules'];

	replace [[String]] is using: [
		['base', 'text', TextEdit],
		['base', 'tooling', 'lint', [LintRule, LintIssue, LintFix, SourceMasker]],
		['base', 'compiler', 'ast', [ProgramNode, ClassInfo, Member, MemberKind, Expression, NamedArg]],
		['base', 'struct', [Array, Map]],
		['base', 'sys', as Conditional()],
		['base', 'sys', as Loops()]
	];

	replace Function of String is id(){
		'compact-using';
	}

	replace Function of String is description(){
		'Suggests compact grouped import syntax when importing 3 or more items separately from the same package.';
	}

	replace Function of Boolean is isWarning(){
		false;
	}

	replace Function of Boolean is canFix(){
		true;
	}

	local Function of String is extractPkgKey(String is msg){
		local Int is q1: msg:indexOf(search: "from '", default: -1);
		if({ q1 < 0 }, { return ''; });
		local String is rest: msg:substring(start: q1 + 6, end: msg:length());
		local Int is q2: rest:indexOf(search: "'", default: -1);
		if({ q2 <= 0 }, { return ''; });
		return rest:substring(start: 0, end: q2);
	}

	local Function of String is extractDisp(String is msg){
		local Int is b1: msg:indexOf(search: ": [", default: -1);
		if({ b1 < 0 }, { return ''; });
		local String is rest: msg:substring(start: b1 + 3, end: msg:length());
		local Int is b2: rest:indexOf(search: ", [", default: -1);
		if({ b2 <= 0 }, { return ''; });
		return rest:substring(start: 0, end: b2);
	}

	local Function of String is leadingIndent(String is line){
		local Int is i: 0;
		while({ i < line:length() && (line:charAt(index: i, default: '') == "\t" || line:charAt(index: i, default: '') == ' ') }, {
			i++;
		});
		return line:substring(start: 0, end: i);
	}

	local Function of [Int] is findUsingBlocks(ProgramNode is program){
		local [Int] is starts: [];
		times(count: program:classes:length(), worker: local Function(Int is ci){
			collectUsingLines(cls: program:classes:get(index: ci), out: starts);
		});
		return starts;
	}

	local Function is collectUsingLines(ClassInfo is cls, [Int] is out){
		times(count: cls:members:length(), worker: local Function(Int is mi){
			local Member is m: cls:members:get(index: mi);
			if({ m:name == 'using' && m:hasInit && m:line > 0 }, {
				out:push(item: m:line);
			});
			if({ m:kind == MemberKind:CLASS }, {
				collectUsingLines(cls: m:nestedClass, out: out);
			});
		});
	}

	replace Function of [LintFix] is collectFixes(String is source, ProgramNode is program, [LintIssue] is issues){
		local [LintFix] is fixes: [];
		local Array of String is srcLines: source:lines();
		local [String] is maskedLines: [];
		local SourceMasker is masker: SourceMasker();
		times(count: srcLines:length(), worker: local Function(Int is i){
			maskedLines:push(item: masker:maskLine(line: srcLines:get(index: i)));
		});
		local [Int] is usingStarts: findUsingBlocks(program: program);

		local Int is ii: 0;
		while({ ii < issues:length() }, {
			local LintIssue is iss: issues:get(index: ii);
			local String is pkgKey: extractPkgKey(msg: iss:message);
			local String is disp: extractDisp(msg: iss:message);
			if({ pkgKey != '' && disp != '' && iss:line >= 1 && iss:line <= srcLines:length() }, {
				# Locate the `using: [ ... ];` block covering iss:line
				local Int is blockStart: iss:line;
				local Int is ui: 0;
				while({ ui < usingStarts:length() }, {
					local Int is cand: usingStarts:get(index: ui);
					if({ cand <= iss:line && cand > blockStart }, {
						blockStart: cand;
					}, {
						if({ cand <= iss:line && blockStart == iss:line }, {
							blockStart: cand;
						});
					});
					ui++;
				});
				local Int is blockEnd: blockStart;
				while({ blockEnd <= maskedLines:length() && !maskedLines:get(index: blockEnd - 1):contains(needle: '];') }, {
					blockEnd++;
				});
				if({ blockEnd > maskedLines:length() }, { blockEnd: maskedLines:length(); });

				local String is prefixPat: "[" . disp . ", ";
				local [Int] is matchLines: [];
				local [String] is items: [];
				local Int is entryCountAfterFirst: 0;
				local Int is ln: blockStart;
				while({ ln <= blockEnd }, {
					local String is raw: srcLines:get(index: ln - 1);
					local String is trimmed: raw:trim();
					if({ trimmed:startsWith(prefix: prefixPat) }, {
						local Int is pIdx: raw:indexOf(search: prefixPat, default: -1);
						local Int is closeIdx: raw:length() - 1;
						while({ closeIdx >= 0 && raw:charAt(index: closeIdx, default: '') != ']' }, {
							closeIdx--;
						});
						if({ pIdx >= 0 && closeIdx > pIdx + prefixPat:length() }, {
							local String is targetPart: raw:substring(start: pIdx + prefixPat:length(), end: closeIdx):trim();
							if({ !targetPart:contains(needle: "'") }, {
								if({ targetPart:startsWith(prefix: '[') && targetPart:endsWith(suffix: ']') }, {
									local String is inner: targetPart:substring(start: 1, end: targetPart:length() - 1):trim();
									if({ inner != '' }, {
										items:push(item: inner);
									});
								}, {
									items:push(item: targetPart);
								});
								matchLines:push(item: ln);
							});
						});
					}, {
						if({ matchLines:length() > 0 && trimmed:startsWith(prefix: '[') }, {
							entryCountAfterFirst++;
						});
					});
					ln++;
				});

				if({ matchLines:length() >= 2 && items:length() >= 2 }, {
					local Int is firstLn: matchLines:get(index: 0);
					local String is firstRaw: srcLines:get(index: firstLn - 1);
					local String is indent: leadingIndent(line: firstRaw);
					local Int is lastLn: matchLines:get(index: matchLines:length() - 1);
					local Boolean is lastMatchHadComma: srcLines:get(index: lastLn - 1):trim():endsWith(suffix: ',');
					local String is trailingComma: if({ lastMatchHadComma || entryCountAfterFirst > 0 }, { ',' }, { '' });
					local String is joinedItems: '';
					local Int is ti: 0;
					while({ ti < items:length() }, {
						if({ ti > 0 }, { joinedItems: joinedItems . ', '; });
						joinedItems: joinedItems . items:get(index: ti);
						ti++;
					});
					local String is replacement: "{{indent}}[{{disp}}, [{{joinedItems}}]]{{trailingComma}}";
					local [TextEdit] is edits: [
						TextEdit(startLine: firstLn, startCol: 0, endLine: firstLn, endCol: firstRaw:length(), newText: replacement)
					];
					local Int is mi: 1;
					while({ mi < matchLines:length() }, {
						local Int is delLn: matchLines:get(index: mi);
						if({ delLn < srcLines:length() }, {
							edits:push(item: TextEdit(startLine: delLn, startCol: 0, endLine: delLn + 1, endCol: 0, newText: ''));
						});
						mi++;
					});
					fixes:push(item: LintFix(
						ruleId: :id(),
						title: "Compact '{{pkgKey}}' imports into one grouped line",
						safe: true,
						edits: edits
					));
				});
			});
			ii++;
		});
		return fixes;
	}

	replace Function is checkClass(ClassInfo is classDef, [LintIssue] is issues){
		times(count: classDef:members:length(), worker: local Function(Int is mi){
			local Member is m: classDef:members:get(index: mi);
			if({ m:name == 'using' && m:hasInit }, {
				local Map of String to Int is pkgCounts: Map();
				local Map of String to Int is pkgFirstLine: Map();
				local Map of String to String is pkgDisplay: Map();
				local [String] is pkgOrder: [];

				match(on: m:initExpr, when: [
					Expression:ArrayLit: local Function([Expression] is items){
						times(count: items:length(), worker: local Function(Int is ii){
							local Expression is item: items:get(index: ii);
							match(on: item, when: [
								Expression:ArrayLit: local Function([Expression] is segs){
									local [String] is nsSegs: [];
									local Boolean is hasTarget: false;
									local Boolean is isWildcard: false;
									times(count: segs:length(), worker: local Function(Int is si){
										match(on: segs:get(index: si), when: [
											Expression:StringLit: local Function(String is s){
												if({ s == '*' }, {
													isWildcard: true;
												}, {
													nsSegs:push(item: s);
												});
											},
											Expression:Ident: local Function(String is _name){
												hasTarget: true;
											},
											Expression:UsingAs: local Function(String is _cn, [NamedArg] is _args){
												hasTarget: true;
											},
											Expression:ArrayLit: local Function([Expression] is _grp){
												hasTarget: true;
											}
										], default: {});
									});
									if({ nsSegs:length() > 0 && hasTarget && !isWildcard }, {
										local String is key: '';
										times(count: nsSegs:length(), worker: local Function(Int is ni){
											if({ ni > 0 }, { key: key . ':'; });
											key: key . nsSegs:get(index: ni);
										});
										if({ !pkgCounts:has(key: key) }, {
											pkgOrder:push(item: key);
											pkgCounts:set(key: key, value: 1);
											local Int is firstLn: if({ item:line > 0 }, { item:line }, { m:line });
											pkgFirstLine:set(key: key, value: firstLn);
											local String is dispStr: '';
											times(count: nsSegs:length(), worker: local Function(Int is ni){
												if({ ni > 0 }, { dispStr: dispStr . ', '; });
												dispStr: dispStr . "'" . nsSegs:get(index: ni) . "'";
											});
											pkgDisplay:set(key: key, value: dispStr);
										}, {
											pkgCounts:set(key: key, value: pkgCounts:get(key: key, default: 0) + 1);
										});
									});
								}
							], default: {});
						});
					}
				], default: {});

				each(list: pkgOrder, action: local Function(String is key){
					local Int is count: pkgCounts:get(key: key, default: 0);
					if({ count >= 3 }, {
						local Int is line: pkgFirstLine:get(key: key, default: m:line);
						if({ line <= 0 }, { line: m:line; });
						local String is disp: pkgDisplay:getString(key: key, default: key);
						issues:push(item: LintIssue(
							line: line,
							isWarning: :isWarning(),
							message: "Importing " . (count as String) . " items separately from '" . key . "'; use compact grouped syntax: [" . disp . ", [A, B, ...]]."
						));
					});
				});
			});
			if({ m:kind == MemberKind:CLASS }, {
				checkClass(classDef: m:nestedClass, issues: issues);
			});
		});
	}
}
