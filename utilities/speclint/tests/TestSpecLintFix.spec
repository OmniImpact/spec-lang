#! specunit: suite
#! Unit and end-to-end tests for base:text (TextEdit, Patch) and speclint auto-fix.

Class of SpecUnitTest is TestSpecLintFix{
	replace [String] is namespace: ['speclint', 'tests'];

	merge [[String]] is using: [
		['specunit', [SpecUnitTest, as Assert()]],
		['base', 'core', Result],
		['base', 'text', [TextEdit, Patch]],
		['base', 'compiler', 'lexer', Lexer],
		['base', 'compiler', 'parser', Parser],
		['base', 'compiler', 'ast', ProgramNode],
		['base', 'tooling', 'lint', [Linter, LintIssue, LintFixFileResult]],
		['base', 'struct', Array],
		['base', 'sys', as File()],
		['base', 'sys', as Process()]
	];

	local Function of ProgramNode is parseStrict(String is src){
		local Lexer is lexer: Lexer(source: src);
		local Parser is parser: Parser(tokens: []);
		parser:setLexer(lexer: lexer);
		local ProgramNode is prog: parser:parseProgram();
		Assert:isFalse(lexer:hasErrors());
		Assert:isFalse(parser:hasErrors());
		return prog;
	}

	## Verifies TextEdit:applyAll handles out-of-order edits, multi-line deletes, and overlap errors.
	Function is testTextEditApplyAll(){
		local String is src: "alpha beta\ngamma delta\nepsilon\n";
		local [TextEdit] is edits: [
			TextEdit(startLine: 2, startCol: 6, endLine: 2, endCol: 11, newText: 'DELTA'),
			TextEdit(startLine: 1, startCol: 0, endLine: 1, endCol: 5, newText: 'ALPHA')
		];
		local String is updated: '';
		local Boolean is ok: false;
		match(on: TextEdit():applyAll(source: src, edits: edits), when: [
			Result:Ok: local Function(String is v){
				ok: true;
				updated: v;
			},
			Result:Err: local Function(Any is _e){
				ok: false;
			}
		]);
		Assert:isTrue(ok);
		Assert:areEqualString("ALPHA beta\ngamma DELTA\nepsilon\n", updated);

		# Overlapping edits must fail with Err
		local [TextEdit] is badEdits: [
			TextEdit(startLine: 1, startCol: 0, endLine: 1, endCol: 6, newText: 'x'),
			TextEdit(startLine: 1, startCol: 4, endLine: 1, endCol: 8, newText: 'y')
		];
		local Boolean is failed: false;
		match(on: TextEdit():applyAll(source: src, edits: badEdits), when: [
			Result:Ok: local Function(String is _v){ failed: false; },
			Result:Err: local Function(Any is _e){ failed: true; }
		]);
		Assert:isTrue(failed);
	}

	## Verifies Patch:diff, toUnifiedString, parse, and applyTo round-trip across multiple hunks.
	Function is testPatchDiffParseAndApply(){
		local String is orig: "line1\nline2\nline3\nline4\nline5\nline6\nline7\nline8\nline9\nline10\n";
		local String is mod: "line1\nLINE2\nline3\nline4\nline5\nline6\nline7\nline8\nLINE9\nline10\n";

		local Patch is p: Patch():diff(
			oldPath: 'a/Sample.spec',
			newPath: 'b/Sample.spec',
			original: orig,
			updated: mod,
			contextLines: 1
		);
		Assert:isFalse(p:isEmpty());
		Assert:areEqualInt(2, p:hunks:length());

		local String is unified: p:toUnifiedString();
		Assert:isTrue(unified:contains(needle: '--- a/Sample.spec'));
		Assert:isTrue(unified:contains(needle: '+++ b/Sample.spec'));
		Assert:isTrue(unified:contains(needle: '-line2'));
		Assert:isTrue(unified:contains(needle: '+LINE2'));

		# Parse back and apply to original
		local [Patch] is parsed: [];
		match(on: Patch():parse(patchText: unified), when: [
			Result:Ok: local Function([Patch] is ps){ parsed: ps; },
			Result:Err: local Function(Any is _e){ Assert:isTrue(false); }
		]);
		Assert:areEqualInt(1, parsed:length());

		local String is applied: '';
		match(on: parsed:get(index: 0):applyTo(original: orig), when: [
			Result:Ok: local Function(String is s){ applied: s; },
			Result:Err: local Function(Any is _e){ Assert:isTrue(false); }
		]);
		Assert:areEqualString(mod, applied);

		# Applying to mismatched source must fail cleanly
		local Boolean is mismatchErr: false;
		match(on: parsed:get(index: 0):applyTo(original: "different\n"), when: [
			Result:Ok: local Function(String is _s){ mismatchErr: false; },
			Result:Err: local Function(Any is _e){ mismatchErr: true; }
		]);
		Assert:isTrue(mismatchErr);
	}

	## Verifies TrailingWhitespaceRule and TabIndentationRule fixes produce clean code.
	Function is testWhitespaceAndTabIndentationFixes(){
		local String is src: "Class is Foo{\n    Int is x: 1;   \n\tFunction is bar(){\n        x: x + 1;\t\n\t}\n}\n";
		local ProgramNode is prog: :parseStrict(src: src);
		local Linter is linter: Linter();

		local LintFixFileResult is r1: linter:fixSource(path: 'Foo.spec', source: src, program: prog, ruleFilter: 'trailing-whitespace');
		Assert:isTrue(r1:hasChanges());
		local ProgramNode is p1: :parseStrict(src: r1:updatedSource);
		local LintFixFileResult is r2: linter:fixSource(path: 'Foo.spec', source: r1:updatedSource, program: p1, ruleFilter: 'tab-indentation');
		Assert:isTrue(r2:hasChanges());

		local ProgramNode is p2: :parseStrict(src: r2:updatedSource);
		local [LintIssue] is remaining: linter:lint(source: r2:updatedSource, program: p2);
		Assert:areEqualInt(0, linter:countWarnings(issues: remaining));
	}

	## Verifies UnnecessarySelfColonRule strips redundant ':' while preserving shadowed locals and strings.
	Function is testUnnecessarySelfColonFix(){
		local String is src: "Class is Foo{\n\tInt is count: 0;\n\tFunction is bump(Int is count){\n\t\t:count: count + 1;\n\t\t:helper();\n\t\tlocal String is msg: ':helper()';\n\t}\n\tFunction is helper(){\n\t\t:count: :count + 1;\n\t}\n}\n";
		local ProgramNode is prog: :parseStrict(src: src);
		local Linter is linter: Linter();

		local LintFixFileResult is res: linter:fixSource(path: 'Foo.spec', source: src, program: prog, ruleFilter: 'unnecessary-self-colon');
		Assert:isTrue(res:hasChanges());
		# Shadowed ':count' in bump(Int is count) MUST remain ':count'
		Assert:isTrue(res:updatedSource:contains(needle: "\t\t:count: count + 1;"));
		# String literal ':helper()' MUST remain untouched
		Assert:isTrue(res:updatedSource:contains(needle: "':helper()'"));
		# Unshadowed ':helper()' and ':count' in helper() MUST be stripped
		Assert:isTrue(res:updatedSource:contains(needle: "\t\thelper();"));
		Assert:isTrue(res:updatedSource:contains(needle: "\t\tcount: count + 1;"));

		local ProgramNode is fixedProg: :parseStrict(src: res:updatedSource);
		local LintFixFileResult is after: linter:fixSource(path: 'Foo.spec', source: res:updatedSource, program: fixedProg, ruleFilter: 'unnecessary-self-colon');
		Assert:isFalse(after:hasChanges());
	}

	## Verifies UnusedUsingRule removes standalone, alias, and grouped unused imports cleanly.
	Function is testUnusedUsingFix(){
		local String is src: "Class is Foo{\n\t[[String]] is using: [\n\t\t['base', 'struct', [Array, Map]],\n\t\t['base', 'sys', as Output() is Out]\n\t];\n\tFunction is run(){\n\t\tlocal Array of Int is a: Array();\n\t}\n}\n";
		local ProgramNode is prog: :parseStrict(src: src);
		local Linter is linter: Linter();

		local LintFixFileResult is res: linter:fixSource(path: 'Foo.spec', source: src, program: prog, ruleFilter: 'unused-using');
		Assert:isTrue(res:hasChanges());
		Assert:isTrue(res:updatedSource:contains(needle: "['base', 'struct', [Array]]"));
		Assert:isFalse(res:updatedSource:contains(needle: 'Output'));
		Assert:isFalse(res:updatedSource:contains(needle: 'Map'));

		local ProgramNode is fixedProg: :parseStrict(src: res:updatedSource);
		local LintFixFileResult is after: linter:fixSource(path: 'Foo.spec', source: res:updatedSource, program: fixedProg, ruleFilter: 'unused-using');
		Assert:isFalse(after:hasChanges());
	}

	## Verifies InitShorthandRule rewrites ClassName:init(...) to ClassName(...).
	Function is testInitShorthandFix(){
		local String is src: "Class is Foo{\n\t[[String]] is using: [\n\t\t['base', 'struct', Array]\n\t];\n\tFunction is run(){\n\t\tlocal Array of Int is a: Array:init();\n\t}\n}\n";
		local ProgramNode is prog: :parseStrict(src: src);
		local Linter is linter: Linter();

		local LintFixFileResult is res: linter:fixSource(path: 'Foo.spec', source: src, program: prog, ruleFilter: 'init-shorthand');
		Assert:isTrue(res:hasChanges());
		Assert:isTrue(res:updatedSource:contains(needle: 'Array();'));
		Assert:isFalse(res:updatedSource:contains(needle: 'Array:init()'));

		local ProgramNode is fixedProg: :parseStrict(src: res:updatedSource);
		local LintFixFileResult is after: linter:fixSource(path: 'Foo.spec', source: res:updatedSource, program: fixedProg, ruleFilter: 'init-shorthand');
		Assert:isFalse(after:hasChanges());
	}

	## Verifies CompactUsingRule reports a valid line number and groups 3+ imports cleanly.
	Function is testCompactUsingFix(){
		local String is src: "Class is Foo{\n\t[[String]] is using: [\n\t\t['base', 'sys', as Output()],\n\t\t['base', 'sys', as Stderr()],\n\t\t['base', 'sys', as Process()]\n\t];\n\tFunction is run(){\n\t\tOutput:line('ok');\n\t\tStderr:line('err');\n\t\tProcess:exit(status: 0);\n\t}\n}\n";
		local ProgramNode is prog: :parseStrict(src: src);
		local Linter is linter: Linter();

		local [LintIssue] is issues: linter:lint(source: src, program: prog);
		local Int is compactLine: 0;
		local Int is ii: 0;
		while({ ii < issues:length() }, {
			local LintIssue is iss: issues:get(index: ii);
			if({ iss:ruleId == 'compact-using' }, {
				compactLine: iss:line;
			});
			ii++;
		});
		Assert:isTrue(compactLine >= 2);

		local LintFixFileResult is res: linter:fixSource(path: 'Foo.spec', source: src, program: prog, ruleFilter: 'compact-using');
		Assert:isTrue(res:hasChanges());
		Assert:isTrue(res:updatedSource:contains(needle: "['base', 'sys', [as Output(), as Stderr(), as Process()]]"));

		local ProgramNode is fixedProg: :parseStrict(src: res:updatedSource);
		local LintFixFileResult is after: linter:fixSource(path: 'Foo.spec', source: res:updatedSource, program: fixedProg, ruleFilter: 'compact-using');
		Assert:isFalse(after:hasChanges());
	}

	## End-to-end CLI test: speclint --patch and --fix --yes on a temporary file in /tmp.
	Function is testSpeclintCliPatchAndFix(){
		local String is tmpFile: '/tmp/speclint_fix_e2e.spec';
		local String is tmpPatch: '/tmp/speclint_fix_e2e.patch';
		local String is sample: "Class is TempSample{\n\tInt is val: 1;   \n\tFunction is inc(){\n\t\t:val: :val + 1;\n\t}\n}\n";
		fileWrite(path: tmpFile, content: sample);

		local Int is pRc: Process:execute(
			command: 'bin/speclint',
			args: Array(['-i', tmpFile, '--patch', tmpPatch])
		);
		Assert:areEqualInt(0, pRc);
		local String is patchText: fileRead(path: tmpPatch, default: '');
		Assert:isTrue(patchText:contains(needle: '--- a/'));
		Assert:isTrue(patchText:contains(needle: '+++ b/'));
		# --patch must NOT modify the target file
		Assert:areEqualString(sample, fileRead(path: tmpFile, default: ''));

		local Int is fRc: Process:execute(
			command: 'bin/speclint',
			args: Array(['-i', tmpFile, '--fix', '--yes'])
		);
		Assert:areEqualInt(0, fRc);
		local String is fixed: fileRead(path: tmpFile, default: '');
		Assert:isTrue(fixed:contains(needle: "\tInt is val: 1;\n"));
		Assert:isTrue(fixed:contains(needle: "\t\tval: val + 1;\n"));
	}
}
