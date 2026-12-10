#! specunit: suite
#! Tests cross-file WorkspaceIndex queries and OOP strictness lint rules
#! (abstract-class-header with auto-fix, interface-parent, unimplemented-abstract).

Class of SpecUnitTest is TestWorkspaceIndexLintRules{
	replace [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope]],
		['specunit', as Assert()],
		['base', 'compiler', 'ast', [ClassInfo, Member, ProgramNode]],
		['base', 'compiler', 'lexer', Lexer],
		['base', 'compiler', 'parser', Parser],
		['base', 'tooling', 'analysis', [ProjectSourceResolver, WorkspaceIndex]],
		['base', 'tooling', 'lint', [Linter, LintFixFileResult, LintIssue]]
	];

	replace [Str] is testGroup: ['utilities', 'speclint'];
	replace TestScope is testScope: TestScope:STRUCTURE;

	local Function of ProgramNode is parseSrc(String is source){
		local Lexer is lex: (source: source);
		local Parser is p: (tokens: []);
		p:setPlugins(plugins: ProjectSourceResolver():defaultPlugins());
		p:setLexer(lexer: lex);
		return p:parseProgram();
	}

	local Function of Boolean is hasRule([LintIssue] is issues, String is ruleId){
		local Int is i: 0;
		while { i < issues:length() } {
			if { issues:get(index: i):ruleId == ruleId } then {
				return true;
			}
			i++;
		}
		return false;
	}

	Function is testAbstractClassHeaderAutoFix(){
		local String is ifaceCandidate: '''
Class is PureContract{
	Function of Int is score();
}
''';
		local ProgramNode is p1: parseSrc(source: ifaceCandidate);
		local WorkspaceIndex is idx1: ();
		idx1:indexProgram(program: p1);

		local Linter is linter: ();
		local [LintIssue] is iss1: linter:lintWithIndex(source: ifaceCandidate, program: p1, index: idx1);
		Assert:isTrue(hasRule(issues: iss1, ruleId: 'abstract-class-header'));

		local LintFixFileResult is fix1: linter:fixSourceWithIndex(
			path: 'PureContract.spec',
			source: ifaceCandidate,
			program: p1,
			index: idx1,
			ruleFilter: 'abstract-class-header'
		);
		Assert:isTrue(fix1:hasChanges());
		Assert:isTrue(fix1:updatedSource:contains(needle: 'Interface is PureContract'));

		local String is partialCandidate: '''
Class is StatefulBase{
	Int is total: 0;
	Function of Int is step();
}
''';
		local ProgramNode is p2: parseSrc(source: partialCandidate);
		local WorkspaceIndex is idx2: ();
		idx2:indexProgram(program: p2);
		local LintFixFileResult is fix2: linter:fixSourceWithIndex(
			path: 'StatefulBase.spec',
			source: partialCandidate,
			program: p2,
			index: idx2,
			ruleFilter: 'abstract-class-header'
		);
		Assert:isTrue(fix2:hasChanges());
		Assert:isTrue(fix2:updatedSource:contains(needle: 'Partial is StatefulBase'));
	}

	Function is testCrossFileInterfaceParentAndTransitiveAbstracts(){
		local String is baseFile: '''
Class is ConcreteBase{
	Int is value: 1;
	local Int is secret: 2;
	Function of Int is readValue(){ return value; }
}
Interface is IRootContract{
	Function of Int is rootOp();
}
Interface of IRootContract is ISubContract{
	Function of Int is subOp();
}
''';
		local String is badFile: '''
Interface of ConcreteBase is BadChildIface{
	Function is ping();
}
Class of ISubContract is IncompleteImpl{
	replace Function of Int is subOp(){ return 2; }
}
Class of ConcreteBase is GoodSub{
	Function of Int is extra(){ return 3; }
}
''';
		local ProgramNode is baseProg: parseSrc(source: baseFile);
		local ProgramNode is badProg: parseSrc(source: badFile);
		local WorkspaceIndex is idx: ();
		idx:indexProgram(program: baseProg);
		idx:indexProgram(program: badProg);

		local Linter is linter: ();
		local [LintIssue] is issues: linter:lintWithIndex(source: badFile, program: badProg, index: idx);
		Assert:isTrue(hasRule(issues: issues, ruleId: 'interface-parent'));
		Assert:isTrue(hasRule(issues: issues, ruleId: 'unimplemented-abstract'));

		# Verify WorkspaceIndex:allMembersOf exposes inherited public members (excluding local)
		local ClassInfo is goodSub: idx:findClass(name: 'GoodSub');
		local [Member] is members: idx:allMembersOf(cls: goodSub);
		local Boolean is sawExtra: false;
		local Boolean is sawReadValue: false;
		local Boolean is sawSecret: false;
		times members:length() { (Int is mi)
			local String is mn: members:get(index: mi):name;
			if { mn == 'extra' } then { sawExtra: true; }
			if { mn == 'readValue' } then { sawReadValue: true; }
			if { mn == 'secret' } then { sawSecret: true; }
		}
		Assert:isTrue(sawExtra);
		Assert:isTrue(sawReadValue);
		Assert:isFalse(sawSecret);
	}

	Function is testCrossPackageSameInterfaceNameDoesNotCollide(){
		local String is pkgA: '''
Interface is ICoordinator{
	replace [String] is namespace: ['app_a', 'interfaces'];
	Function of Int is alpha();
}
Class of ICoordinator is AlphaImpl{
	replace [String] is namespace: ['app_a'];
	merge [[String]] is using: [['app_a', 'interfaces', ICoordinator]];
	replace Function of Int is alpha(){ return 1; }
}
''';
		local String is pkgB: '''
Interface is ICoordinator{
	replace [String] is namespace: ['app_b', 'interfaces'];
	Function of Int is beta();
}
Class of ICoordinator is BetaImpl{
	replace [String] is namespace: ['app_b'];
	merge [[String]] is using: [['app_b', 'interfaces', ICoordinator]];
	replace Function of Int is beta(){ return 2; }
}
''';
		local ProgramNode is progA: parseSrc(source: pkgA);
		local ProgramNode is progB: parseSrc(source: pkgB);
		local WorkspaceIndex is idx: ();
		idx:indexProgram(program: progA);
		idx:indexProgram(program: progB);

		local Linter is linter: ();
		local [LintIssue] is issuesA: linter:lintWithIndex(source: pkgA, program: progA, index: idx);
		local [LintIssue] is issuesB: linter:lintWithIndex(source: pkgB, program: progB, index: idx);
		Assert:isFalse(hasRule(issues: issuesA, ruleId: 'unimplemented-abstract'));
		Assert:isFalse(hasRule(issues: issuesB, ruleId: 'unimplemented-abstract'));
	}
}
