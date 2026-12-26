#! specunit: suite
#! Tests Phase 6 lint rules (pure-layer-capability, cimv-boundary, unwind-guard-mismatch)
#! and UnwindAnalyzer transitive SpecError[E] surface detection.

Class of SpecUnitTest is TestCimvAndUnwindLintRules{
	replace [String] is namespace: ['testspeclint'];

	merge [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope, as Assert()]],
		['base', 'compiler', 'ast', [ClassInfo, Member, MemberKind, ProgramNode]],
		['base', 'compiler', 'lexer', Lexer],
		['base', 'compiler', 'parser', Parser],
		['base', 'tooling', 'analysis', [ProjectSourceResolver, WorkspaceIndex, UnwindAnalyzer, UnwindSurface]],
		['base', 'tooling', 'lint', [Linter, LintIssue]]
	];

	replace [Str] is testGroup: ['utilities', 'speclint'];
	replace TestScope is testScope: TestScope:SURFACE;

	local Function of ProgramNode is parseSrc(String is source){
		local Lexer is lex: (source: source);
		local Parser is p: (tokens: []);
		p:setPlugins(plugins: ProjectSourceResolver():defaultPlugins());
		p:setLexer(lexer: lex);
		return p:parseProgram();
	}

	local Function of Boolean is hasRule([LintIssue] is issues, String is ruleId){
		local Boolean is found: false;
		each issues { (LintIssue is iss)
			if { iss:ruleId == ruleId } then { found: true; }
		}
		return found;
	}

	Function is testPureLayerCapabilityFlagsTransitiveIo(){
		local String is src: '''
Class is DiskUtil{
	replace [String] is namespace: ['myapp', 'util'];
	held Function of String is load(){
		return File:fileRead(path: 'a.txt', default: '');
	}
}
Class is DocModel{
	replace [String] is namespace: ['myapp', 'model'];
	Function of String is reload(){
		return DiskUtil:load();
	}
}
''';
		local ProgramNode is prog: parseSrc(source: src);
		local WorkspaceIndex is idx: ();
		idx:indexProgram(program: prog);
		local Linter is linter: ();
		local [LintIssue] is issues: linter:lintWithIndex(source: src, program: prog, index: idx);
		Assert:isTrue(hasRule(issues: issues, ruleId: 'pure-layer-capability'));
	}

	Function is testCimvBoundaryFlagsViewLogicAndInvertedOwnership(){
		local String is src: '''
Class is MyCoord{
	replace [String] is namespace: ['myapp', 'coordinator'];
	SuitView is leakedView;
}
Class is MyView{
	replace [String] is namespace: ['myapp', 'view'];
	Int is badCounter: 0;
	MyCoord is coord;
	Function is render(){
		if { badCounter > 0 } then { }
	}
}
''';
		local ProgramNode is prog: parseSrc(source: src);
		local WorkspaceIndex is idx: ();
		idx:indexProgram(program: prog);
		local Linter is linter: ();
		local [LintIssue] is issues: linter:lintWithIndex(source: src, program: prog, index: idx);
		Assert:isTrue(hasRule(issues: issues, ruleId: 'cimv-boundary'));
	}

	Function is testUnwindGuardMismatchAndAnalyzer(){
		local String is src: '''
Class is SafeOps{
	replace [String] is namespace: ['myapp', 'util'];
	held Function of Int is pureAdd(Int is a, Int is b){
		return a + b;
	}
	held Function is failNet(){
		raiseError(error: SpecError(kind: NetError:TIMEOUT, description: 'timeout'));
	}
	held Function is callFailNet(){
		SafeOps:failNet();
	}
	Function of Int is badTry(){
		return try {
			SafeOps:pureAdd(a: 1, b: 2)
		} guard { (SpecError is _e)
			0
		};
	}
}
''';
		local ProgramNode is prog: parseSrc(source: src);
		local WorkspaceIndex is idx: ();
		idx:indexProgram(program: prog);
		local Linter is linter: ();
		local [LintIssue] is issues: linter:lintWithIndex(source: src, program: prog, index: idx);
		Assert:isTrue(hasRule(issues: issues, ruleId: 'unwind-guard-mismatch'));

		local ClassInfo is cls: idx:findClass(name: 'SafeOps');
		local UnwindAnalyzer is ua: ();
		local String is foundKinds: '';
		each cls:members { (Member is m)
			if { m:kind == MemberKind:METHOD && m:name == 'callFailNet' } then {
				local UnwindSurface is surf: ua:analyzeMethod(cls: cls, m: m, index: idx);
				foundKinds: surf:formatDisplay();
			}
		}
		Assert:areEqualString('NetError', foundKinds);
	}
}
