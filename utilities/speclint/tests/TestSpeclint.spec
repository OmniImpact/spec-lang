#! SpecUnit suite for the speclint utility: regression net for
#! the modular lint rules, reflection discovery, and standards walk.

Class of SpecUnitTest is TestSpeclint{

	merge [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope]],
		['specunit', as Assert()],
		['base', 'tooling', 'lint', [Linter, LintIssue]],
		['base', 'compiler', 'lexer', Lexer],
		['base', 'compiler', 'parser', Parser],
		['base', 'compiler', 'ast', ProgramNode]
	];

	replace [Str] is testGroup: ['utilities', 'speclint'];
	replace TestScope is testScope: TestScope:BEHAVIOR;

	## Runs the full lint path over [src] as if it were a file.
	##
	## @param src: The fixture source.
	## @return: The issues the standards walk found.
	Function of [LintIssue] is lintSource(String is src){
		local Lexer is lexer: (source: src);
		local Parser is parser: (tokens: []);
		parser:setLexer(lexer: lexer);
		parser:setSourceFile(file: 'fixture.spec');
		local ProgramNode is program: parser:parseProgram();
		local Linter is linter: ();
		return linter:lint(source: src, program: program);
	}

	## Counts the issues of one severity.
	##
	## @param issues: The issues to filter.
	## @param wantWarnings: True counts warnings, false counts notices.
	## @return: The count of that severity.
	Function of Int is countKind([LintIssue] is issues, Boolean is wantWarnings){
		local Int is n: 0;
		times issues:length() { (Int is ii)
			if { issues:get(index: ii):isWarning == wantWarnings } then {
				n: n + 1;
			}
		}
		return n;
	}

	Function is testCleanFixtureStaysClean(){
		local [LintIssue] is issues: :lintSource(src: "Class is F{\n\tFunction of Int is go(){\n\t\tlocal Int is x: 1;\n\t\treturn x;\n\t}\n}\n");
		Assert:areEqualInt(0, issues:length());
	}

	Function is testSpaceIndentationWarns(){
		local [LintIssue] is issues: :lintSource(src: "Class is F{\n\tFunction is go(){\n\t\t  local Int is x: 1;\n\t}\n}\n");
		Assert:areEqualInt(1, :countKind(issues: issues, wantWarnings: true));
	}

	Function is testTrailingWhitespaceWarns(){
		local [LintIssue] is issues: :lintSource(src: "Class is F{\n\tFunction is go(){ \n\t}\n}\n");
		Assert:areEqualInt(1, :countKind(issues: issues, wantWarnings: true));
		local LintIssue is first: issues:get(index: 0);
		Assert:areEqualString('Trailing whitespace detected.', first:message);
	}

	Function is testClosingBraceDepthWarns(){
		local [LintIssue] is issues: :lintSource(src: "Class is F{\n\tFunction is go(){\n}\n}\n");
		Assert:areEqualInt(1, :countKind(issues: issues, wantWarnings: true));
	}

	Function is testTabIndentedCloserWarns(){
		local [LintIssue] is issues: :lintSource(src: "Class is F{\n\tFunction is go(){\n\t\t\t}\n}\n");
		Assert:areEqualInt(1, :countKind(issues: issues, wantWarnings: true));
	}

	Function is testElseContinuationIsAccepted(){
		local [LintIssue] is issues: :lintSource(src: "Class is F{\n\tFunction is go(){\n\t\titems:each(action: local Function(X is r){\n\t\t\tif(check: { r:p }, then: {\n\t\t\t\ta: a + 1;\n\t\t\t}, else: {\n\t\t\t\tb: b + 1;\n\t\t\t});\n\t\t});\n\t}\n}\n");
		Assert:areEqualInt(0, :countKind(issues: issues, wantWarnings: true));
	}

	Function is testMultilineStringDataIsSkipped(){
		local [LintIssue] is issues: :lintSource(src: "Class is F{\n\tFunction of String is c(){\n\t\treturn '''select *\n    from t\n{\n}\n\t''';\n\t}\n}\n");
		Assert:areEqualInt(0, :countKind(issues: issues, wantWarnings: true));
	}

	Function is testGetStringDefaultIsNotice(){
		local [LintIssue] is issues: :lintSource(src: "Class is F{\n\tFunction of String is pick(Map of String is m){\n\t\treturn m:getString(key: 'k', default: '');\n\t}\n}\n");
		Assert:areEqualInt(0, :countKind(issues: issues, wantWarnings: true));
		Assert:areEqualInt(1, :countKind(issues: issues, wantWarnings: false));

		local [LintIssue] is ok: :lintSource(src: "Class is F{\n\tFunction of String is pick(Map of String is m){\n\t\treturn m:getString(key: 'k', default: 'x');\n\t}\n}\n");
		Assert:areEqualInt(0, :countKind(issues: ok, wantWarnings: false));
	}

	Function is testRandomWithoutRangeIsNotice(){
		local [LintIssue] is issues: :lintSource(src: "Class is F{\n\tFunction of Float is roll(){\n\t\treturn m:random() * 10.0;\n\t}\n}\n");
		Assert:areEqualInt(0, :countKind(issues: issues, wantWarnings: true));
		Assert:areEqualInt(1, :countKind(issues: issues, wantWarnings: false));

		local [LintIssue] is ok: :lintSource(src: "Class is F{\n\tFunction of Float is roll(){\n\t\treturn m:random(min: 0.0, max: 10.0);\n\t}\n}\n");
		Assert:areEqualInt(0, :countKind(issues: ok, wantWarnings: false));
	}

	Function is testLoopConstructionWarns(){
		local [LintIssue] is issues: :lintSource(src: "Class is F{\n\tFunction is go(){\n\t\twhile { true } {\n\t\t\tlocal Widget is w: Widget:init();\n\t\t}\n\t}\n}\n");
		Assert:areEqualInt(1, :countKind(issues: issues, wantWarnings: true));
		Assert:areEqualInt(2, :countKind(issues: issues, wantWarnings: false));
	}

	Function is testEncourageAsConditionalNotice(){
		local [LintIssue] is issues: :lintSource(src: "Class is F{\n\tFunction is go(){\n\t\tConditional:if(check: { true }, then: {\n\t\t\tlocal Int is x: 1;\n\t\t});\n\t}\n}\n");
		Assert:areEqualInt(0, :countKind(issues: issues, wantWarnings: true));
		Assert:areEqualInt(1, :countKind(issues: issues, wantWarnings: false));
	}

	Function is testEncourageAsLoopsNotice(){
		local [LintIssue] is issues: :lintSource(src: "Class is F{\n\tFunction is go(){\n\t\tLoops:while(evaluate: { true }, iterate: {\n\t\t\tlocal Int is x: 1;\n\t\t});\n\t}\n}\n");
		Assert:areEqualInt(0, :countKind(issues: issues, wantWarnings: true));
		Assert:areEqualInt(1, :countKind(issues: issues, wantWarnings: false));
	}

	Function is testBareIfStaysClean(){
		local [LintIssue] is issues: :lintSource(src: "Class is F{\n\tFunction is go(){\n\t\tif { true } {\n\t\t\tlocal Int is x: 1;\n\t\t}\n\t}\n}\n");
		Assert:areEqualInt(0, :countKind(issues: issues, wantWarnings: true));
		Assert:areEqualInt(0, :countKind(issues: issues, wantWarnings: false));
	}

	Function is testModularRuleDiscovery(){
		local Linter is linter: ();
		Assert:isTrue(linter:rules:length() >= 8);
	}

	Function is testBracketIndentationWarns(){
		local [LintIssue] is bad: :lintSource(src: "Class is F{\n\tArray of Int is xs: [\n\t1,\n\t2\n\t\t];\n}\n");
		Assert:isTrue(:countKind(issues: bad, wantWarnings: true) >= 2);
		local [LintIssue] is good: :lintSource(src: "Class is F{\n\tArray of Int is xs: [\n\t\t1,\n\t\t2\n\t];\n}\n");
		Assert:areEqualInt(0, :countKind(issues: good, wantWarnings: true));
	}

	Function is testUnnecessarySelfColonNotice(){
		local [LintIssue] is unshadowed: :lintSource(src: "Class is F{\n\tInt is x: 0;\n\tFunction of Int is get(){\n\t\treturn :x;\n\t}\n}\n");
		Assert:areEqualInt(0, :countKind(issues: unshadowed, wantWarnings: true));
		Assert:areEqualInt(1, :countKind(issues: unshadowed, wantWarnings: false));
		local [LintIssue] is shadowed: :lintSource(src: "Class is F{\n\tInt is x: 0;\n\tFunction of Int is get(Int is x){\n\t\treturn :x;\n\t}\n}\n");
		Assert:areEqualInt(0, :countKind(issues: shadowed, wantWarnings: false));
	}

	Function is testInitShorthandNotice(){
		local [LintIssue] is issues: :lintSource(src: "Class is F{\n\tFunction of Widget is go(){\n\t\treturn Widget:init();\n\t}\n}\n");
		Assert:areEqualInt(0, :countKind(issues: issues, wantWarnings: true));
		Assert:areEqualInt(1, :countKind(issues: issues, wantWarnings: false));
	}

	Function is testPreferShorthandInitializerNotice(){
		local [LintIssue] is issues: :lintSource(src: "Class is F{\n\tBoolEmitter is flag: BoolEmitter(initial: true);\n\tFunction of Base is go(){\n\t\tlocal Base is sub: Child(v: 1);\n\t\treturn sub;\n\t}\n}\n");
		Assert:areEqualInt(0, :countKind(issues: issues, wantWarnings: true));
		Assert:areEqualInt(1, :countKind(issues: issues, wantWarnings: false));
	}

	## Held-error-state fields (the removed Json side channel's shape) are
	## flagged wherever they reappear.
	Function is testHeldErrorStateNotice(){
		local [LintIssue] is issues: :lintSource(src: "Class is F{\n\tBoolean is parseFailed: false;\n\tString is parseError: '';\n\tInt is errorCount: 0;\n}\n");
		local Int is n: 0;
		times issues:length() { (Int is ii)
			if { issues:get(index: ii):message:contains(needle: 'facility-held error state') } then {
				n: n + 1;
			}
		}
		Assert:areEqualInt(2, n);
	}

	Function is testUnusedUsingWarns(){
		local [LintIssue] is issues: :lintSource(src: "Class is F{\n\treplace [[String]] is using: [\n\t\t['base', 'struct', Map]\n\t];\n\tFunction is go(){\n\t\tlocal Int is x: 1;\n\t}\n}\n");
		Assert:areEqualInt(1, :countKind(issues: issues, wantWarnings: true));
	}

	Function is testBlankLinesNotice(){
		local [LintIssue] is issues: :lintSource(src: "Class is F{\n\n\n\n\tFunction of Int is go(){\n\t\tlocal Int is x: 1;\n\t\treturn x;\n\t}\n}");
		Assert:areEqualInt(0, :countKind(issues: issues, wantWarnings: true));
		Assert:areEqualInt(2, :countKind(issues: issues, wantWarnings: false));
	}

	Function is testTemplateStringNotice(){
		local [LintIssue] is bad: :lintSource(src: "Class is F{\n\tFunction of String is greet(String is name){\n\t\treturn 'hi ' . name . '!';\n\t}\n}\n");
		Assert:areEqualInt(0, :countKind(issues: bad, wantWarnings: true));
		Assert:areEqualInt(1, :countKind(issues: bad, wantWarnings: false));

		local [LintIssue] is ok: :lintSource(src: "Class is F{\n\tFunction of String is nl(String is s){\n\t\treturn s . \"\\n\";\n\t}\n}\n");
		Assert:areEqualInt(0, :countKind(issues: ok, wantWarnings: false));

		local [LintIssue] is multi: :lintSource(src: "Class is F{\n\tFunction of String is m(String is a, String is b){\n\t\treturn 'x'\n\t\t\t. a\n\t\t\t. 'y';\n\t}\n}\n");
		Assert:areEqualInt(1, :countKind(issues: multi, wantWarnings: false));

		local [LintIssue] is consec: :lintSource(src: "Class is F{\n\tFunction of String is c(String is a, String is b, String is d){\n\t\tlocal String is out: '';\n\t\tout: out . a;\n\t\tout: out . b;\n\t\tout: out . d;\n\t\treturn out;\n\t}\n}\n");
		Assert:areEqualInt(1, :countKind(issues: consec, wantWarnings: false));
	}

	Function is testMergeUsingNotice(){
		local [LintIssue] is bad: :lintSource(src: "Class is F{\n\treplace [[String]] is using: [\n\t\t['base', 'sys', as Conditional()],\n\t\t['base', 'sys', as Loops()]\n\t];\n\tFunction of Int is go(){\n\t\tlocal Int is x: 1;\n\t\treturn x;\n\t}\n}\n");
		Assert:areEqualInt(0, :countKind(issues: bad, wantWarnings: true));
		Assert:areEqualInt(1, :countKind(issues: bad, wantWarnings: false));
		local [LintIssue] is good: :lintSource(src: "Class is F{\n\tmerge [[String]] is using: [\n\t\t['base', 'struct', Map]\n\t];\n\tFunction of Int is go(Map of Int is m){\n\t\treturn m:length();\n\t}\n}\n");
		Assert:areEqualInt(0, :countKind(issues: good, wantWarnings: false));
	}

	Function is testCompactUsingNotice(){
		local [LintIssue] is bad: :lintSource(src: "Class is F{\n\tmerge [[String]] is using: [\n\t\t['base', 'theo', Panel],\n\t\t['base', 'theo', Row],\n\t\t['base', 'theo', Button]\n\t];\n\tFunction of Int is go(Panel is p, Row is r, Button is b){\n\t\tlocal Int is x: 1;\n\t\treturn x;\n\t}\n}\n");
		Assert:areEqualInt(0, :countKind(issues: bad, wantWarnings: true));
		Assert:areEqualInt(1, :countKind(issues: bad, wantWarnings: false));
		local [LintIssue] is good: :lintSource(src: "Class is F{\n\tmerge [[String]] is using: [\n\t\t['base', 'theo', [Panel, Row, Button]]\n\t];\n\tFunction of Int is go(Panel is p, Row is r, Button is b){\n\t\tlocal Int is x: 1;\n\t\treturn x;\n\t}\n}\n");
		Assert:areEqualInt(0, :countKind(issues: good, wantWarnings: false));
	}

	Function is testNarrowingCastWarnsAndWideningStaysSilent(){
		# Narrowing casts (Int -> Byte, Float -> Float32, Float -> Int) warn
		local [LintIssue] is bad: :lintSource(src: "Class is F{\n\tFunction is go(Int is x, Float is f){\n\t\tlocal Byte is b: x as Byte;\n\t\tlocal Float32 is f32: f as Float32;\n\t\tlocal Int is i: f as Int;\n\t}\n}\n");
		Assert:areEqualInt(3, :countKind(issues: bad, wantWarnings: true));

		# Lossless widening casts (Byte -> Int, UInt8 -> UInt32, Float32 -> Float) and in-range literals stay silent
		local [LintIssue] is good: :lintSource(src: "Class is F{\n\tFunction of Float is go(Byte is b, UInt8 is u, Float32 is f32, Int is n){\n\t\tlocal Int is i: b as Int;\n\t\tlocal UInt32 is u32: u as UInt32;\n\t\tlocal Float is f64: f32 as Float;\n\t\tlocal Float is nf: n as Float;\n\t\tlocal UInt8 is lit: 255 as UInt8;\n\t\treturn (i as Float) + (u32 as Float) + f64 + nf + (lit as Float);\n\t}\n}\n");
		Assert:areEqualInt(0, :countKind(issues: good, wantWarnings: true));
		Assert:areEqualInt(0, :countKind(issues: good, wantWarnings: false));
	}

	Function is testGroupedUnusedUsingWarns(){
		local [LintIssue] is issues: :lintSource(src: "Class is F{\n\tmerge [[String]] is using: [\n\t\t['base', 'struct', [Array, Map]]\n\t];\n\tFunction is go(Array of Int is xs){\n\t\tlocal Int is x: xs:length();\n\t}\n}\n");
		Assert:areEqualInt(1, :countKind(issues: issues, wantWarnings: true));
	}

	Function is testAutoInitNotice(){
		local [LintIssue] is bad: :lintSource(src: "Class is P{\n\tInt is x: 0;\n\tInt is y: 0;\n\treplace Function is init(Int is x, Int is y){\n\t\t:x: x;\n\t\t:y: y;\n\t}\n}\n");
		Assert:areEqualInt(0, :countKind(issues: bad, wantWarnings: true));
		Assert:areEqualInt(1, :countKind(issues: bad, wantWarnings: false));

		local [LintIssue] is good: :lintSource(src: "Class is P{\n\tInt is x: 0;\n\treplace Function is init(Int is x){\n\t\t:x: x + 1;\n\t}\n}\n");
		Assert:areEqualInt(0, :countKind(issues: good, wantWarnings: false));
	}

	Function is testBareInterfaceMethodNotice(){
		local [LintIssue] is bad: :lintSource(src: "Class is Host{\n\tFunction is onSave(){}\n\tFunction is onClose(){}\n}\n");
		Assert:areEqualInt(0, :countKind(issues: bad, wantWarnings: true));
		Assert:areEqualInt(2, :countKind(issues: bad, wantWarnings: false));

		local [LintIssue] is good: :lintSource(src: "Class is Host{\n\tFunction is onSave();\n\tFunction is onClose();\n}\n");
		Assert:areEqualInt(0, :countKind(issues: good, wantWarnings: false));
	}

	Function is testStitchEmitterBindNotice(){
		local [LintIssue] is bad1: :lintSource(src: "Class is V{\n\tFunction is go(){\n\t\tbindText(target: lbl, emitter: txt);\n\t}\n}\n");
		Assert:areEqualInt(0, :countKind(issues: bad1, wantWarnings: true));
		Assert:areEqualInt(1, :countKind(issues: bad1, wantWarnings: false));

		local [LintIssue] is bad2: :lintSource(src: "Class is V{\n\tFunction is go(){\n\t\ttxt:collect(onEmit: local Function(String is v){\n\t\t\tlbl:setText(text: v);\n\t\t});\n\t}\n}\n");
		Assert:areEqualInt(0, :countKind(issues: bad2, wantWarnings: true));
		Assert:areEqualInt(1, :countKind(issues: bad2, wantWarnings: false));
	}

	Function is testPreferCompositionNotice(){
		local [LintIssue] is bad: :lintSource(src: "Class is V{\n\tFunction is go(){\n\t\tlocal Column is col: ();\n\t\tcol:addChild(child: a);\n\t}\n}\n");
		Assert:areEqualInt(0, :countKind(issues: bad, wantWarnings: true));
		Assert:areEqualInt(1, :countKind(issues: bad, wantWarnings: false));
	}

	Function is testHeldConditionalAndLoopsStaySilent(){
		local [LintIssue] is issues: :lintSource(src: "Class is H{\n\theld Function is go(){\n\t\tConditional:if({ true }, {\n\t\t\tLoops:times(count: 1, worker: local Function(Int is i){});\n\t\t});\n\t}\n}\n");
		Assert:areEqualInt(0, :countKind(issues: issues, wantWarnings: true));
		Assert:areEqualInt(0, :countKind(issues: issues, wantWarnings: false));
	}

	Function is testSelfCaptureCycleNotice(){
		local [LintIssue] is bad: :lintSource(src: "Class is W{\n\tFunction is go(){\n\t\tlocal Widget is w: ();\n\t\tw:cb: local Function(){\n\t\t\tlocal String is _t: w:tag;\n\t\t};\n\t}\n}\n");
		Assert:areEqualInt(0, :countKind(issues: bad, wantWarnings: true));
		Assert:areEqualInt(1, :countKind(issues: bad, wantWarnings: false));

		local [LintIssue] is good: :lintSource(src: "Class is W{\n\tFunction is go(){\n\t\tlocal Widget is w: ();\n\t\tlocal String is t: w:tag;\n\t\tw:cb: local Function(){\n\t\t\tlocal String is _s: t;\n\t\t};\n\t}\n}\n");
		Assert:areEqualInt(0, :countKind(issues: good, wantWarnings: false));
	}
}
