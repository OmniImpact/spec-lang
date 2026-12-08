#! Package base:tooling:lint:rules
#! Enforces tab indentation inside multi-line `[...]` arrays/maps and `(...)` call/group blocks.

Class of LintRule is BracketIndentationRule{
	replace [String] is namespace: ['base', 'tooling', 'lint', 'rules'];

	merge [[String]] is using: [
		['base', 'text', TextEdit],
		['base', 'tooling', 'lint', [LintRule, SourceMasker]]
	];

	replace Function of String is id(){
		return 'bracket-indentation';
	}

	replace Function of String is description(){
		return 'Enforces +1 tab indentation inside multi-line [...] and (...) blocks and aligned closing delimiters.';
	}

	replace Function of Boolean is isWarning(){
		return true;
	}

	replace Function of Boolean is canFix(){
		return true;
	}

	local Function of String is makeTabs(Int is count){
		local Array of String is parts: Array();
		times count { (Int is _i)
			parts:add(item: "\t");
		}
		return parts:join(separator: '');
	}

	replace Function of [LintFix] is collectFixes(String is source, ProgramNode is program, [LintIssue] is issues){
		local [LintFix] is fixes: [];
		local Int is lineNum: 0;
		local [Int] is openTabs: [];
		local [Int] is openLines: [];
		local [String] is openChars: [];
		local SourceMasker is masker: ();
		local Array of String is srcLines: source:lines();

		srcLines:each(action: local Function(String is line){
			lineNum: lineNum + 1;
			local Boolean is wasInStr: masker:isInsideString();
			local String is masked: masker:maskLine(line: line);
			if { wasInStr && masker:isInsideString() } then {
				return;
			}
			local Int is tabs: line:countLeading(search: "\t");
			local String is trimmed: masked:trim();
			local String is firstCh: trimmed:charAt(index: 0, default: '');
			local Int is effectiveTabs: tabs;

			if { !wasInStr && trimmed:length() > 0 && openTabs:length() > 0 } then {
				local Int is topIdx: openTabs:length() - 1;
				local Int is expBase: openTabs:get(index: topIdx);
				local Int is openedAt: openLines:get(index: topIdx);
				local String is openCh: openChars:get(index: topIdx);
				local String is closeCh: if({ openCh == '[' }, { ']' }, { ')' });

				if { lineNum > openedAt } then {
					if { firstCh == closeCh } then {
						if { tabs != expBase } then {
							effectiveTabs: expBase;
							fixes:push(item: LintFix(
								ruleId: id(),
								title: "Align closing '{{closeCh}}' to {{expBase}} tab(s)",
								safe: true,
								edits: [TextEdit(startLine: lineNum, startCol: 0, endLine: lineNum, endCol: tabs, newText: makeTabs(count: expBase))]
							));
						}
					} else {
						if { firstCh != '}' && tabs < expBase + 1 } then {
							effectiveTabs: expBase + 1;
							fixes:push(item: LintFix(
								ruleId: id(),
								title: "Indent line inside '{{openCh}}...' block to {{expBase + 1}} tab(s)",
								safe: true,
								edits: [TextEdit(startLine: lineNum, startCol: 0, endLine: lineNum, endCol: tabs, newText: makeTabs(count: expBase + 1))]
							));
						}
					}
				}
			}

			times masked:length() { (Int is i)
				local String is ch: masked:charAt(index: i, default: '');
				if { ch == '[' || ch == '(' } then {
					openTabs:push(item: effectiveTabs);
					openLines:push(item: lineNum);
					openChars:push(item: ch);
				} else {
					if { ch == ']' || ch == ')' } then {
						if { openTabs:length() > 0 } then {
							openTabs:pop();
							openLines:pop();
							openChars:pop();
						}
					}
				}
			}
		});
		return fixes;
	}

	replace Function is checkSource(String is source, [LintIssue] is issues){
		local Int is lineNum: 0;
		local [Int] is openTabs: [];
		local [Int] is openLines: [];
		local [String] is openChars: [];
		local SourceMasker is masker: ();
		local Array of String is srcLines: source:lines();

		srcLines:each(action: local Function(String is line){
			lineNum: lineNum + 1;
			local Boolean is wasInStr: masker:isInsideString();
			local String is masked: masker:maskLine(line: line);
			if { wasInStr && masker:isInsideString() } then {
				return;
			}
			local Int is tabs: line:countLeading(search: "\t");
			local String is trimmed: masked:trim();
			local String is firstCh: trimmed:charAt(index: 0, default: '');

			if { !wasInStr && trimmed:length() > 0 && openTabs:length() > 0 } then {
				local Int is topIdx: openTabs:length() - 1;
				local Int is expBase: openTabs:get(index: topIdx);
				local Int is openedAt: openLines:get(index: topIdx);
				local String is openCh: openChars:get(index: topIdx);
				local String is closeCh: if({ openCh == '[' }, { ']' }, { ')' });

				if { lineNum > openedAt } then {
					if { firstCh == closeCh } then {
						if { tabs != expBase } then {
							issues:push(item: LintIssue(
								line: lineNum,
								isWarning: isWarning(),
								message: "Closing '{{closeCh}}' at tab depth {{tabs}} should align with opening '{{openCh}}' at tab depth {{expBase}} (line {{openedAt}})."
							));
						}
					} else {
						if { firstCh != '}' && tabs < expBase + 1 } then {
							issues:push(item: LintIssue(
								line: lineNum,
								isWarning: isWarning(),
								message: "Line inside multi-line '{{openCh}}...' block (opened on line {{openedAt}}) should be indented at least {{expBase + 1}} tab(s), found {{tabs}}."
							));
						}
					}
				}
			}

			times masked:length() { (Int is i)
				local String is ch: masked:charAt(index: i, default: '');
				if { ch == '[' || ch == '(' } then {
					openTabs:push(item: tabs);
					openLines:push(item: lineNum);
					openChars:push(item: ch);
				} else {
					if { ch == ']' || ch == ')' } then {
						if { openTabs:length() > 0 } then {
							openTabs:pop();
							openLines:pop();
							openChars:pop();
						}
					}
				}
			}
		});
	}
}
