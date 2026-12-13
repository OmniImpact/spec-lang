#! specunit: suite
#! Unit tests for utilities/spechook (ReviewHookProcessor).

Class of SpecUnitTest is TestSpecHook{
	merge [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope]],
		['specunit', as Assert()],
		['base', 'sys', as Dir()],
		['base', 'sys', as File()],
		['spechook', [HookDiagnostic, ReviewHookProcessor, SpecFileAnalyzer]]
	];

	replace [Str] is testGroup: ['utilities', 'spechook'];
	replace TestScope is testScope: TestScope:STRUCTURE;

	local Function of String is makeTempDir(String is suffix, String is convId){
		local String is path: "/tmp/spec_test_spechook_{{suffix}}";
		Dir:makeDirAll(path: path);
		File:fileRemove(path: "{{path}}/{{convId}}.idiom");
		File:fileRemove(path: "{{path}}/{{convId}}.turn");
		File:fileRemove(path: "{{path}}/{{convId}}.checkpoint");
		return path;
	}

	local Function is cleanupConv(String is dir, String is convId){
		File:fileRemove(path: "{{dir}}/{{convId}}.idiom");
		File:fileRemove(path: "{{dir}}/{{convId}}.turn");
		File:fileRemove(path: "{{dir}}/{{convId}}.checkpoint");
		Dir:removeDir(path: dir);
	}

	Function is testNonSpecEditIsIgnored(){
		local String is dir: makeTempDir(suffix: 'nonspec', convId: 'c1');
		local ReviewHookProcessor is proc: (stateDir: dir);

		local String is r1: proc:process(payloadJson: '{"hookEventName":"PostToolUse","conversationId":"c1","toolCall":{"name":"edit_file","args":{"Path":"README.md"}}}');
		Assert:areEqualString(actual: r1, expected: '{}');

		local String is r2: proc:process(payloadJson: '{"hookEventName":"PostInvocation","conversationId":"c1"}');
		Assert:areEqualString(actual: r2, expected: '{}');

		local String is r3: proc:process(payloadJson: '{"hookEventName":"Stop","conversationId":"c1","terminationReason":"NO_TOOL_CALL","continuationActive":false}');
		Assert:areEqualString(actual: r3, expected: '{}');

		cleanupConv(dir: dir, convId: 'c1');
	}

	Function is testSpecEditNudgesTier1AndTier2Once(){
		local String is dir: makeTempDir(suffix: 'tiers', convId: 'c2');
		local ReviewHookProcessor is proc: (stateDir: dir);

		local String is r1: proc:process(payloadJson: '{"hookEventName":"PostToolUse","conversationId":"c2","toolCall":{"name":"edit_file","args":{"Path":"examples/specdraw/src/Foo.spec"}}}');
		Assert:areEqualString(actual: r1, expected: '{}');

		local String is r2: proc:process(payloadJson: '{"hookEventName":"PostInvocation","conversationId":"c2"}');
		Assert:contains(text: r2, needle: 'injectSteps');
		Assert:contains(text: r2, needle: 'spec-idiom-reviewer');
		Assert:contains(text: r2, needle: 'examples/specdraw/src/Foo.spec');

		local String is r3: proc:process(payloadJson: '{"hookEventName":"PostInvocation","conversationId":"c2"}');
		Assert:areEqualString(actual: r3, expected: '{}');

		local String is r4: proc:process(payloadJson: '{"hookEventName":"Stop","conversationId":"c2","terminationReason":"NO_TOOL_CALL","continuationActive":false}');
		Assert:contains(text: r4, needle: '"decision":"continue"');
		Assert:contains(text: r4, needle: 'spec-checkpoint-reviewer');

		local String is r5: proc:process(payloadJson: '{"hookEventName":"Stop","conversationId":"c2","terminationReason":"NO_TOOL_CALL","continuationActive":true}');
		Assert:areEqualString(actual: r5, expected: '{}');

		cleanupConv(dir: dir, convId: 'c2');
	}

	Function is testProactiveReviewerClearsNudgesAndErrorSkips(){
		local String is dir: makeTempDir(suffix: 'clear', convId: 'c3');
		local ReviewHookProcessor is proc: (stateDir: dir);

		proc:process(payloadJson: '{"hookEventName":"PostToolUse","conversationId":"c3","error":"boom","toolCall":{"name":"edit_file","args":{"Path":"a/B.spec"}}}');
		Assert:areEqualString(actual: proc:process(payloadJson: '{"hookEventName":"PostInvocation","conversationId":"c3"}'), expected: '{}');

		proc:process(payloadJson: '{"hookEventName":"PostToolUse","conversationId":"c3","error":false,"toolCall":{"name":"write_file","args":{"Path":"a/C.spec"}}}');
		proc:process(payloadJson: '{"hookEventName":"PostToolUse","conversationId":"c3","toolCall":{"name":"invoke_subagent","args":{"TypeName":"spec-idiom-reviewer"}}}');
		Assert:areEqualString(actual: proc:process(payloadJson: '{"hookEventName":"PostInvocation","conversationId":"c3"}'), expected: '{}');

		proc:process(payloadJson: '{"hookEventName":"PostToolUse","conversationId":"c3","toolCall":{"name":"invoke_subagent","args":{"TypeName":"spec-checkpoint-reviewer"}}}');
		local String is stopJson: '{"hookEventName":"Stop","conversationId":"c3","terminationReason":"NO_TOOL_CALL","continuationActive":false}';
		Assert:areEqualString(actual: proc:process(payloadJson: stopJson), expected: '{}');

		cleanupConv(dir: dir, convId: 'c3');
	}

	Function is testUtf8DeduplicationAndNonNormalStop(){
		local String is dir: makeTempDir(suffix: 'utf8', convId: 'conv_4');
		local ReviewHookProcessor is proc: (stateDir: dir);

		proc:process(payloadJson: '{"hookEventName":"PostToolUse","conversationId":"conv_é4","toolCall":{"name":"edit_file","args":{"Path":"café/A.spec"}}}');
		proc:process(payloadJson: '{"hookEventName":"PostToolUse","conversationId":"conv_é4","toolCall":{"name":"edit_file","args":{"Path":"café/A.spec"}}}');
		proc:process(payloadJson: '{"hookEventName":"PostToolUse","conversationId":"conv_é4","toolCall":{"name":"edit_file","args":{"Path":"dir/B.spec"}}}');

		local String is r1: proc:process(payloadJson: '{"hookEventName":"PostInvocation","conversationId":"conv_é4"}');
		Assert:contains(text: r1, needle: 'café/A.spec, dir/B.spec');

		local String is cancelStop: '{"hookEventName":"Stop","conversationId":"conv_é4","terminationReason":"USER_CANCELED","continuationActive":false}';
		Assert:areEqualString(actual: proc:process(payloadJson: cancelStop), expected: '{}');

		cleanupConv(dir: dir, convId: 'conv_4');
	}

	Function is testInProcessLinterAndAstDiagnosticsEmitLineAndCol(){
		local String is dir: makeTempDir(suffix: 'analyze', convId: 'c5');
		local String is badFile: "{{dir}}/BadSampleView.spec";
		local [Byte] is src: [];
		src:appendString(value: "Class is BadSampleView{\n");
		src:appendString(value: "\treplace [[String]] is using: [\n");
		src:appendString(value: "\t\t['base', 'struct', Array],\n");
		src:appendString(value: "\t\t['base', 'sys', as File()]\n");
		src:appendString(value: "\t];\n");
		src:appendString(value: "\tArray of String is items: Array();\n");
		src:appendString(value: "\tFunction is render(){\n");
		src:appendString(value: "\t\tlocal Int is i: 0;\n");
		src:appendString(value: "\t\twhile { i < items:length() } {\n");
		src:appendString(value: "\t\t\ti: i + 1;\n");
		src:appendString(value: "\t\t}\n");
		src:appendString(value: "\t\tlocal [Int] is xs: [if({ i > 0 }, { 1 }, { 0 })];\n");
		src:appendString(value: "\t}\n");
		src:appendString(value: "}\n");
		File:fileWrite(path: badFile, content: src:toString());

		local SpecFileAnalyzer is analyzer: ();
		local [HookDiagnostic] is diags: analyzer:analyze(paths: [badFile]);
		local String is summary: analyzer:formatSummary(diagnostics: diags);

		Assert:contains(text: summary, needle: '[arch:view-io]');
		Assert:contains(text: summary, needle: '[arch:view-logic]');
		Assert:contains(text: summary, needle: '[idiom:prefer-list]');
		Assert:contains(text: summary, needle: '[idiom:index-while]');
		Assert:contains(text: summary, needle: "{{badFile}}:4:");
		Assert:contains(text: summary, needle: "{{badFile}}:6:");
		Assert:contains(text: summary, needle: "{{badFile}}:9:");
		Assert:contains(text: summary, needle: "{{badFile}}:12:");

		File:fileRemove(path: badFile);
		cleanupConv(dir: dir, convId: 'c5');
	}
}
