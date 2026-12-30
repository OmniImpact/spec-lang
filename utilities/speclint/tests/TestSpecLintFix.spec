#! specunit: suite
#! Unit and end-to-end tests for base:text (TextEdit, Patch) and speclint auto-fix.

Class of SpecUnitTest is TestSpecLintFix{
	replace [String] is namespace: ['speclint', 'tests'];

	merge [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope, as Assert()]],
		['base', 'core', Result],
		['base', 'text', [TextEdit, Patch]],
		['base', 'compiler', 'lexer', Lexer],
		['base', 'compiler', 'parser', Parser],
		['base', 'compiler', 'plugin', PluginRegistry],
		['base', 'plugin', 'specobj', SpecObjPlugin],
		['base', 'plugin', 'specstruct', SpecStructPlugin],
		['base', 'compiler', 'ast', ProgramNode],
		['base', 'tooling', 'lint', [Linter, LintIssue, LintFixFileResult]],
		['base', 'struct', Array],
		['base', 'sys', as File()],
		['base', 'sys', as Process()]
	];

	replace [Str] is testGroup: ['utilities', 'speclint'];
	replace TestScope is testScope: TestScope:BEHAVIOR;

	local Function of ProgramNode is parseStrict(String is src){
		local Lexer is lexer: (source: src);
		local PluginRegistry is plugins: ();
		plugins:register(plugin: SpecObjPlugin());
		plugins:register(plugin: SpecStructPlugin());
		local Parser is parser: (tokens: []);
		parser:setPlugins(plugins: plugins);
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
		match TextEdit():applyAll(source: src, edits: edits) when [
			Result:Ok: local Function(String is v){
				ok: true;
				updated: v;
			},
			Result:Err: local Function(Any is _e){
				ok: false;
			}
		]
		Assert:isTrue(ok);
		Assert:areEqualString("ALPHA beta\ngamma DELTA\nepsilon\n", updated);

		# Overlapping edits must fail with Err
		local [TextEdit] is badEdits: [
			TextEdit(startLine: 1, startCol: 0, endLine: 1, endCol: 6, newText: 'x'),
			TextEdit(startLine: 1, startCol: 4, endLine: 1, endCol: 8, newText: 'y')
		];
		local Boolean is failed: false;
		match TextEdit():applyAll(source: src, edits: badEdits) when [
			Result:Ok: local Function(String is _v){ failed: false; },
			Result:Err: local Function(Any is _e){ failed: true; }
		]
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
		match Patch():parse(patchText: unified) when [
			Result:Ok: local Function([Patch] is ps){ parsed: ps; },
			Result:Err: local Function(Any is _e){ Assert:isTrue(false); }
		]
		Assert:areEqualInt(1, parsed:length());

		local String is applied: '';
		match parsed:get(index: 0):applyTo(original: orig) when [
			Result:Ok: local Function(String is s){ applied: s; },
			Result:Err: local Function(Any is _e){ Assert:isTrue(false); }
		]
		Assert:areEqualString(mod, applied);

		# Applying to mismatched source must fail cleanly
		local Boolean is mismatchErr: false;
		match parsed:get(index: 0):applyTo(original: "different\n") when [
			Result:Ok: local Function(String is _s){ mismatchErr: false; },
			Result:Err: local Function(Any is _e){ mismatchErr: true; }
		]
		Assert:isTrue(mismatchErr);
	}

	## Verifies TrailingWhitespaceRule and TabIndentationRule fixes produce clean code.
	Function is testWhitespaceAndTabIndentationFixes(){
		local String is src: "Class is Foo{\n    Int is x: 1;   \n\tFunction is bar(){\n        x: x + 1;\t\n\t}\n}\n";
		local ProgramNode is prog: :parseStrict(src: src);
		local Linter is linter: ();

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
		local Linter is linter: ();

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
		local Linter is linter: ();

		local LintFixFileResult is res: linter:fixSource(path: 'Foo.spec', source: src, program: prog, ruleFilter: 'unused-using');
		Assert:isTrue(res:hasChanges());
		Assert:isTrue(res:updatedSource:contains(needle: "['base', 'struct', [Array]]"));
		Assert:isFalse(res:updatedSource:contains(needle: 'Output'));
		Assert:isFalse(res:updatedSource:contains(needle: 'Map'));

		local ProgramNode is fixedProg: :parseStrict(src: res:updatedSource);
		local LintFixFileResult is after: linter:fixSource(path: 'Foo.spec', source: res:updatedSource, program: fixedProg, ruleFilter: 'unused-using');
		Assert:isFalse(after:hasChanges());
	}

	## Verifies UnusedUsingRule treats parameter types inside Function(...) signatures as used.
	Function is testUnusedUsingKeepsFunctionParamType(){
		local String is src: "Interface is Foo{\n\t[[String]] is using: [\n\t\t['base', 'fabric', PixelCanvas]\n\t];\n\tFunction is withFrame(Function(PixelCanvas) is fn);\n}\n";
		local ProgramNode is prog: :parseStrict(src: src);
		local Linter is linter: ();
		local LintFixFileResult is res: linter:fixSource(path: 'Foo.spec', source: src, program: prog, ruleFilter: 'unused-using');
		Assert:isFalse(res:hasChanges());
	}

	## Verifies InitShorthandRule rewrites ClassName:init(...) to ClassName(...).
	Function is testInitShorthandFix(){
		local String is src: "Class is Foo{\n\t[[String]] is using: [\n\t\t['base', 'struct', Array]\n\t];\n\tFunction is run(){\n\t\tlocal Array of Int is a: Array:init();\n\t}\n}\n";
		local ProgramNode is prog: :parseStrict(src: src);
		local Linter is linter: ();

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
		local String is src: "Class is Foo{\n\t[[String]] is using: [\n\t\t['base', 'sys', File],\n\t\t['base', 'sys', Dir],\n\t\t['base', 'sys', Path]\n\t];\n\tFunction is run(){\n\t\tlocal String is p: Path:join(a: 'a', b: 'b');\n\t}\n}\n";
		local ProgramNode is prog: :parseStrict(src: src);
		local Linter is linter: ();

		local [LintIssue] is issues: linter:lint(source: src, program: prog);
		local Int is compactLine: 0;
		local Int is ii: 0;
		while { ii < issues:length() } {
			local LintIssue is iss: issues:get(index: ii);
			if { iss:ruleId == 'compact-using' } then {
				compactLine: iss:line;
			}
			ii++;
		}
		Assert:isTrue(compactLine >= 2);

		local LintFixFileResult is res: linter:fixSource(path: 'Foo.spec', source: src, program: prog, ruleFilter: 'compact-using');
		Assert:isTrue(res:hasChanges());
		Assert:isTrue(res:updatedSource:contains(needle: "['base', 'sys', [File, Dir, Path]]"));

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

	local Function of Boolean is hasRule([LintIssue] is issues, String is ruleId){
		local Int is i: 0;
		while { i < issues:length() } {
			if { issues:get(index: i):ruleId == ruleId } then { return true; }
			i++;
		}
		return false;
	}

	## Verifies UnusedLocalRule handles unary !x, Path LHS/RHS, bare local calls, and Forward, while flagging dead locals.
	Function is testUnusedLocalRuleFixes(){
		local String is src: "Class is Sample{\n"
			. "\tFunction is helper(){}\n"
			. "\tFunction is run(Boolean is flag, Any is obj){\n"
			. "\t\tlocal Boolean is ok: !flag;\n"
			. "\t\tlocal Int is usedByPath: 0;\n"
			. "\t\tusedByPath: 1;\n"
			. "\t\tobj:val: usedByPath;\n"
			. "\t\tif({ ok }, { helper(); });\n"
			. "\t\tlocal Int is deadVar: 42;\n"
			. "\t}\n"
			. "}\n";
		local ProgramNode is prog: :parseStrict(src: src);
		local Linter is linter: ();
		local [LintIssue] is issues: linter:lint(source: src, program: prog);
		local Int is unusedCount: 0;
		local Boolean is flaggedDeadVar: false;
		local Int is i: 0;
		while { i < issues:length() } {
			local LintIssue is iss: issues:get(index: i);
			if { iss:ruleId == 'unused-local' } then {
				unusedCount++;
				if { iss:message:contains(needle: 'deadVar') } then { flaggedDeadVar: true; }
			}
			i++;
		}
		Assert:areEqualInt(1, unusedCount);
		Assert:isTrue(flaggedDeadVar);
	}

	## Verifies DeepNestingRule does not penalize else-if chains while still flagging 6-deep nested blocks.
	Function is testDeepNestingElseIfChain(){
		local String is chainSrc: "Class is Chain{\n"
			. "\tFunction of Int is f(Int is x){\n"
			. "\t\tif({ x == 1 }, { return 1; }, { if({ x == 2 }, { return 2; }, { if({ x == 3 }, { return 3; }, {\n"
			. "\t\t\tif({ x == 4 }, { return 4; }, { if({ x == 5 }, { return 5; }, { if({ x == 6 }, { return 6; }, { return 0; }); }); });\n"
			. "\t\t}); }); });\n"
			. "\t}\n"
			. "}\n";
		local Linter is linter: ();
		local [LintIssue] is chainIssues: linter:lint(source: chainSrc, program: :parseStrict(src: chainSrc));
		Assert:isFalse(hasRule(issues: chainIssues, ruleId: 'deep-nesting'));

		local String is deepSrc: "Class is Deep{\n"
			. "\tFunction is f(Boolean is a){\n"
			. "\t\tif({ a }, { if({ a }, { if({ a }, { if({ a }, { if({ a }, { if({ a }, { local Int is z: 1; }); }); }); }); }); });\n"
			. "\t}\n"
			. "}\n";
		local [LintIssue] is deepIssues: linter:lint(source: deepSrc, program: :parseStrict(src: deepSrc));
		Assert:isTrue(hasRule(issues: deepIssues, ruleId: 'deep-nesting'));
	}

	## Verifies LockWithoutDeferRule accepts Defer:push unlock and flags unguarded lock calls.
	Function is testLockWithoutDeferRule(){
		local String is goodSrc: "Class is GoodLock{\n"
			. "\tFunction is f(Any is m){\n"
			. "\t\tm:lock();\n"
			. "\t\tDefer:push(fn: local Function(){ m:unlock(); });\n"
			. "\t}\n"
			. "}\n";
		local Linter is linter: ();
		Assert:isFalse(hasRule(issues: linter:lint(source: goodSrc, program: :parseStrict(src: goodSrc)), ruleId: 'lock-without-defer-unlock'));

		local String is badSrc: "Class is BadLock{\n"
			. "\tFunction is f(Any is m){\n"
			. "\t\tm:lock();\n"
			. "\t}\n"
			. "}\n";
		Assert:isTrue(hasRule(issues: linter:lint(source: badSrc, program: :parseStrict(src: badSrc)), ruleId: 'lock-without-defer-unlock'));
	}

	## Verifies MissingDeferFreeRule and UncheckedPtrDerefRule handle zero-checks and Defer:push/storeI64 escapes.
	Function is testMissingDeferFreeAndUncheckedPtr(){
		local String is goodSrc: "Class is GoodPtr{\n"
			. "\tFunction is f(Int is table){\n"
			. "\t\tlocal Int is p: Mem:alloc(bytes: 64);\n"
			. "\t\tif({ p == 0 }, { return; });\n"
			. "\t\tMem:storeI64(ptr: table, byteOffset: 0, val: p);\n"
			. "\t}\n"
			. "}\n";
		local Linter is linter: ();
		local [LintIssue] is goodIssues: linter:lint(source: goodSrc, program: :parseStrict(src: goodSrc));
		Assert:isFalse(hasRule(issues: goodIssues, ruleId: 'missing-defer-free'));
		Assert:isFalse(hasRule(issues: goodIssues, ruleId: 'unchecked-ptr-deref'));

		local String is badSrc: "Class is BadPtr{\n"
			. "\tFunction of Int is f(Int is rawPtr){\n"
			. "\t\tlocal Int is buf: Mem:alloc(bytes: 64);\n"
			. "\t\tlocal Int is v: Mem:readI32(ptr: rawPtr, offset: 0);\n"
			. "\t\treturn v;\n"
			. "\t}\n"
			. "}\n";
		local [LintIssue] is badIssues: linter:lint(source: badSrc, program: :parseStrict(src: badSrc));
		Assert:isTrue(hasRule(issues: badIssues, ruleId: 'missing-defer-free'));
		Assert:isTrue(hasRule(issues: badIssues, ruleId: 'unchecked-ptr-deref'));
	}

	## Verifies IgnoredErrorCallbackRule and LoopStringConcatRule detection and clean alternatives.
	Function is testIgnoredErrorCallbackAndLoopConcat(){
		local String is goodSrc: "Class is GoodIo{\n"
			. "\tFunction of String is f(Int is n){\n"
			. "\t\tlocal String is s: File:fileRead(path: 'a', onSuccess: local Function(String is _v){}, onError: local Function(Any is _e){}, default: '');\n"
			. "\t\tlocal Array of String is parts: Array();\n"
			. "\t\tlocal Int is i: 0;\n"
			. "\t\twhile({ i < n }, { parts:add(item: s); i++; });\n"
			. "\t\treturn parts:join(separator: ',');\n"
			. "\t}\n"
			. "}\n";
		local Linter is linter: ();
		local [LintIssue] is goodIssues: linter:lint(source: goodSrc, program: :parseStrict(src: goodSrc));
		Assert:isFalse(hasRule(issues: goodIssues, ruleId: 'ignored-error-callback'));
		Assert:isFalse(hasRule(issues: goodIssues, ruleId: 'loop-string-concat'));

		local String is badSrc: "Class is BadIo{\n"
			. "\tFunction of String is f(Int is n){\n"
			. "\t\tFile:fileRead(path: 'a', onSuccess: local Function(String is _v){}, onError: local Function(Any is _e){});\n"
			. "\t\tlocal String is out: '';\n"
			. "\t\tlocal Int is i: 0;\n"
			. "\t\twhile({ i < n }, { out: out . 'x'; i++; });\n"
			. "\t\treturn out;\n"
			. "\t}\n"
			. "}\n";
		local [LintIssue] is badIssues: linter:lint(source: badSrc, program: :parseStrict(src: badSrc));
		Assert:isTrue(hasRule(issues: badIssues, ruleId: 'ignored-error-callback'));
		Assert:isTrue(hasRule(issues: badIssues, ruleId: 'loop-string-concat'));
	}

	Function is testEncourageInfixNotationMultiLineAndLoops(){
		local String is src: "Class is Demo{\n"
			. "\tFunction is run(Int is a, Int is b){\n"
			. "\t\tif({ a < b }, {\n"
			. "\t\t\ta++;\n"
			. "\t\t}, {\n"
			. "\t\t\tb++;\n"
			. "\t\t});\n"
			. "\t\trepeat(count: 5, worker: {\n"
			. "\t\t\ta++;\n"
			. "\t\t});\n"
			. "\t\ttimes(count: b, worker: local Function(Int is i){\n"
			. "\t\t\ta: a + i;\n"
			. "\t\t});\n"
			. "\t\trange(start: a + 1, end: b, worker: local Function(Int is i){\n"
			. "\t\t\tb: b + i;\n"
			. "\t\t});\n"
			. "\t}\n"
			. "}\n";
		local Linter is linter: ();
		local LintFixFileResult is res: linter:fixSource(
			path: 'Demo.spec',
			source: src,
			program: :parseStrict(src: src),
			ruleFilter: 'encourage-infix-notation'
		);
		Assert:areEqualInt(4, res:appliedFixes:length());
		Assert:isTrue(res:updatedSource:contains(needle: "\t\tif { a < b } then {\n\t\t\ta++;\n\t\t} else {\n\t\t\tb++;\n\t\t}\n"));
		Assert:isTrue(res:updatedSource:contains(needle: "\t\trepeat 5 {\n\t\t\ta++;\n\t\t}\n"));
		Assert:isTrue(res:updatedSource:contains(needle: "\t\ttimes b { (Int is i)\n\t\t\ta: a + i;\n\t\t}\n"));
		Assert:isTrue(res:updatedSource:contains(needle: "\t\trange (a + 1) b { (Int is i)\n\t\t\tb: b + i;\n\t\t}\n"));
		# Fixed source must re-parse cleanly and have 0 warnings from BraceAlignment/TrailingWhitespace.
		local ProgramNode is reParsed: :parseStrict(src: res:updatedSource);
		local [LintIssue] is afterIssues: linter:lint(source: res:updatedSource, program: reParsed);
		Assert:areEqualInt(0, linter:countWarnings(issues: afterIssues));
		Assert:isFalse(hasRule(issues: afterIssues, ruleId: 'encourage-infix-notation'));
	}
}
