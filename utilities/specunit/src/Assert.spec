#! Package specunit
#! The assertion surface: held functions appending CheckRecords into the
#! SpecUnitState registry — UNCONDITIONALLY (the ok flag carries the
#! outcome; the runner interprets records in endTest). Held bodies cannot
#! branch, so the records are data by design. Held functions do not
#! overload, so the equality asserts are typed by name — the invoke
#! ladder's future Any-marshal rung is what unifies them.
#! See KNOWLEDGE-SPECDEV.md §4a.

Class is Assert{
	replace [String] is namespace: ['specunit'];

	replace [[String]] is using: [
		['specunit', [SpecUnitState, CheckRecord, AssertHelper]],
		['base', 'sys', [File, Process, Introspection]],
		['base', 'struct', Array]
	];

	## Returns the directory for temporary test files.
	## On Windows, uses 'bin' to stay within the repo root and avoid MSYS2 /tmp
	## path translation mismatches; on POSIX systems, uses '/tmp'.
	##
	## @return: The directory path ('bin' or '/tmp').
	held Function of String is tempDir(){
		local AssertHelper is helper: ();
		return helper:resolveTempDir();
	}

	## Normalizes path separators to forward slashes for cross-platform
	## command execution under shells.
	##
	## @param path: The path to normalize.
	## @return: The normalized path with '/' separators.
	held Function of String is normalizePath(String is path){
		return path:replaceAll(search: '\\', replacement: '/');
	}

	## Returns the path to the Spec compiler binary to invoke for test assertions.
	##
	## @return: The binary path (e.g. 'bin/spec' or 'bin/spec.exe').
	held Function of String is specBin(){
		local AssertHelper is helper: ();
		return helper:resolveSpecBin();
	}

	## Asserts that compiling [source] fails with a diagnostic containing [expect].
	##
	## @param source: The Spec code snippet to compile.
	## @param expect: The expected diagnostic substring.
	held Function is compilerRejects(String is source, String is expect){
		local Process is proc: ();
		local File is files: ();
		local AssertHelper is helper: ();
		local String is stem: helper:nextStem();
		local String is tmp: helper:workPath(suffix: '.spec', stem: stem);
		local String is outPath: helper:workPath(suffix: '.out', stem: stem);
		files:fileWriteResult(path: tmp, content: source):isOk();
		local String is bin: helper:resolveSpecBin();
		local String is srcFlags: helper:resolveSourceDirFlags();
		local Array of String is args: Array(['-c', 'cd "." && "' . bin . '" --quiet --check-only --threads 1' . srcFlags . ' -i "' . tmp . '" > "' . outPath . '" 2>&1']);
		local Int is status: proc:execute(command: 'sh', args: args);
		local String is output: files:fileReadResult(path: outPath):unwrapOr(default: '');
		files:fileRemove(path: tmp);
		files:fileRemove(path: outPath);

		local Boolean is ok: status != 0 && output:contains(needle: expect);
		local String is msg: "expected compile error containing '{{expect}}', exit {{status}}, got: {{output}}";
		SpecUnitState:checks:add(item: CheckRecord(ok: ok, msg: msg));
	}

	## Asserts that compiling [source] once fails with diagnostics containing every substring in [expects].
	##
	## @param source: The Spec code snippet to compile.
	## @param expects: The list of expected diagnostic substrings.
	held Function is compilerRejectsAll(String is source, Array of String is expects){
		local Process is proc: ();
		local File is files: ();
		local AssertHelper is helper: ();
		local String is stem: helper:nextStem();
		local String is tmp: helper:workPath(suffix: '.spec', stem: stem);
		local String is outPath: helper:workPath(suffix: '.out', stem: stem);
		files:fileWriteResult(path: tmp, content: source):isOk();
		local String is bin: helper:resolveSpecBin();
		local String is srcFlags: helper:resolveSourceDirFlags();
		local Array of String is args: Array(['-c', 'cd "." && "' . bin . '" --quiet --check-only --threads 1' . srcFlags . ' -i "' . tmp . '" > "' . outPath . '" 2>&1']);
		local Int is status: proc:execute(command: 'sh', args: args);
		local String is output: files:fileReadResult(path: outPath):unwrapOr(default: '');
		files:fileRemove(path: tmp);
		files:fileRemove(path: outPath);

		local Int is i: 0;
		while { i < expects:length() } {
			local String is expect: expects:get(index: i);
			local Boolean is ok: status != 0 && output:contains(needle: expect);
			local String is msg: "expected compile error containing '{{expect}}', exit {{status}}, got: {{output}}";
			SpecUnitState:checks:add(item: CheckRecord(ok: ok, msg: msg));
			i: i + 1;
		}
	}

	## Asserts that compiling [filePath] fails with a diagnostic containing [expect].
	##
	## @param filePath: The Spec file to compile.
	## @param expect: The expected diagnostic substring.
	held Function is compilerRejectsFile(String is filePath, String is expect){
		local Process is proc: ();
		local File is files: ();
		local AssertHelper is helper: ();
		local String is stem: helper:nextStem();
		local String is outPath: helper:workPath(suffix: '.out', stem: stem);
		local String is bin: helper:resolveSpecBin();
		local String is srcFlags: helper:resolveSourceDirFlags();
		local String is inPath: filePath:replaceAll(search: '\\', replacement: '/');
		local Array of String is args: Array(['-c', 'cd "." && "' . bin . '" --quiet --check-only --threads 1' . srcFlags . ' -i "' . inPath . '" > "' . outPath . '" 2>&1']);
		local Int is status: proc:execute(command: 'sh', args: args);
		local String is output: files:fileReadResult(path: outPath):unwrapOr(default: '');
		files:fileRemove(path: outPath);

		local Boolean is ok: status != 0 && output:contains(needle: expect);
		local String is msg: "expected compile error for {{filePath}} containing '{{expect}}', exit {{status}}, got: {{output}}";
		SpecUnitState:checks:add(item: CheckRecord(ok: ok, msg: msg));
	}

	## Asserts that compiling and running [source] aborts with [expect].
	##
	## @param source: The Spec code snippet to run.
	## @param expect: The expected runtime error substring.
	held Function is runFails(String is source, String is expect){
		local AssertHelper is helper: ();
		SpecUnitState:checks:add(item: helper:runSnippetCheck(source: source, expect: expect, expectZeroExit: false));
	}

	## Compiles [source] once and asserts that each CLI argument in [caseArgs] aborts with its matching [expects] substring.
	##
	## @param source: The Spec code snippet to compile once.
	## @param caseArgs: Per-case CLI argument strings passed to the compiled binary.
	## @param expects: Expected runtime error substrings matching [caseArgs].
	held Function is runFailsCases(String is source, Array of String is caseArgs, Array of String is expects){
		local AssertHelper is helper: ();
		local Array of CheckRecord is results: helper:runSnippetCases(source: source, caseArgs: caseArgs, expects: expects, expectZeroExit: false);
		local Int is i: 0;
		while { i < results:length() } {
			SpecUnitState:checks:add(item: results:get(index: i));
			i: i + 1;
		}
	}

	## Asserts that compiling and running [source] succeeds with [expect] in output.
	##
	## @param source: The Spec code snippet to run.
	## @param expect: The expected runtime output substring.
	held Function is runSucceeds(String is source, String is expect){
		local AssertHelper is helper: ();
		SpecUnitState:checks:add(item: helper:runSnippetCheck(source: source, expect: expect, expectZeroExit: true));
	}

	## Records an unconditional failure.
	##
	## @param message: The failure message.
	held Function is fail(String is message){
		AssertHelper():recordCheck(ok: false, msg: message);
	}

	## Integer equality: [expected] must equal [actual].
	##
	## @param expected: The expected value.
	## @param actual: The actual value.
	held Function is areEqualInt(Int is expected, Int is actual){
		AssertHelper():recordCheck(ok: expected == actual, msg: "expected {{expected}}, got {{actual}} (areEqualInt)");
	}

	## Integer inequality: [notExpected] must differ from [actual].
	##
	## @param notExpected: The forbidden value.
	## @param actual: The actual value.
	held Function is areNotEqualInt(Int is notExpected, Int is actual){
		AssertHelper():recordCheck(ok: notExpected != actual, msg: "expected anything but {{actual}} (areNotEqualInt)");
	}

	## String equality: [expected] must equal [actual].
	##
	## @param expected: The expected value.
	## @param actual: The actual value.
	held Function is areEqualString(String is expected, String is actual){
		AssertHelper():recordCheck(ok: expected == actual, msg: "expected '{{expected}}', got '{{actual}}' (areEqualString)");
	}

	## Float closeness within [delta] — never raw == on doubles.
	##
	## @param expected: The expected value.
	## @param actual: The actual value.
	## @param delta: The inclusive tolerance.
	held Function is areClose(Float is expected, Float is actual, Float is delta){
		local Boolean is ok: !((expected - actual) > delta || (actual - expected) > delta);
		AssertHelper():recordCheck(ok: ok, msg: "expected {{expected}} +/- {{delta}}, got {{actual}} (areClose)");
	}

	## Boolean truth.
	##
	## @param condition: The condition that must hold.
	held Function is isTrue(Boolean is condition, String is msg: 'isTrue failed'){
		AssertHelper():recordCheck(ok: condition, msg: msg);
	}

	## Boolean falsity.
	##
	## @param condition: The condition that must not hold.
	held Function is isFalse(Boolean is condition){
		AssertHelper():recordCheck(ok: !condition, msg: 'isFalse failed');
	}

	## Boolean equality: [expected] must equal [actual].
	##
	## @param expected: The expected boolean.
	## @param actual: The actual boolean.
	held Function is areEqualBoolean(Boolean is expected, Boolean is actual){
		AssertHelper():recordCheck(ok: expected == actual, msg: "expected {{expected}}, got {{actual}} (areEqualBoolean)");
	}

	## Float equality within [delta] (default 1e-6).
	##
	## @param expected: The expected value.
	## @param actual: The actual value.
	## @param delta: Inclusive tolerance.
	held Function is areEqualFloat(Float is expected, Float is actual, Float is delta: 0.000001){
		local Boolean is ok: !((expected - actual) > delta || (actual - expected) > delta);
		AssertHelper():recordCheck(ok: ok, msg: "expected {{expected}} +/- {{delta}}, got {{actual}} (areEqualFloat)");
	}

	## String inequality: [notExpected] must differ from [actual].
	##
	## @param notExpected: The forbidden string.
	## @param actual: The actual string.
	held Function is areNotEqualString(String is notExpected, String is actual){
		AssertHelper():recordCheck(ok: notExpected != actual, msg: "expected anything but '{{actual}}' (areNotEqualString)");
	}

	## Substring containment: [text] must contain [needle].
	##
	## @param text: The outer string to search.
	## @param needle: The required substring.
	held Function is contains(String is text, String is needle){
		AssertHelper():recordCheck(ok: text:contains(needle: needle), msg: "expected '{{text}}' to contain '{{needle}}' (contains)");
	}

	## Substring absence: [text] must not contain [needle].
	##
	## @param text: The outer string to search.
	## @param needle: The forbidden substring.
	held Function is notContains(String is text, String is needle){
		AssertHelper():recordCheck(ok: !text:contains(needle: needle), msg: "expected '{{text}}' not to contain '{{needle}}' (notContains)");
	}

	## Reference identity: [expected] and [actual] must be the same object.
	##
	## @param expected: The expected object reference.
	## @param actual: The actual object reference.
	held Function is areSame(Any is expected, Any is actual){
		AssertHelper():recordCheck(ok: Introspection:sameRef(a: expected, b: actual), msg: 'expected same object reference (areSame)');
	}

	## Reference inequality: [notExpected] and [actual] must be distinct objects.
	##
	## @param notExpected: The forbidden object reference.
	## @param actual: The actual object reference.
	held Function is areNotSame(Any is notExpected, Any is actual){
		AssertHelper():recordCheck(ok: !Introspection:sameRef(a: notExpected, b: actual), msg: 'expected distinct object references (areNotSame)');
	}

	## Integer strict lower bound: [actual] > [threshold].
	held Function is isGreaterInt(Int is actual, Int is threshold){
		AssertHelper():recordCheck(ok: actual > threshold, msg: "expected {{actual}} > {{threshold}} (isGreaterInt)");
	}

	## Integer strict upper bound: [actual] < [threshold].
	held Function is isLessInt(Int is actual, Int is threshold){
		AssertHelper():recordCheck(ok: actual < threshold, msg: "expected {{actual}} < {{threshold}} (isLessInt)");
	}

	## Integer inclusive lower bound: [actual] >= [min].
	held Function is isAtLeastInt(Int is actual, Int is min){
		AssertHelper():recordCheck(ok: actual >= min, msg: "expected {{actual}} >= {{min}} (isAtLeastInt)");
	}

	## Integer inclusive upper bound: [actual] <= [max].
	held Function is isAtMostInt(Int is actual, Int is max){
		AssertHelper():recordCheck(ok: actual <= max, msg: "expected {{actual}} <= {{max}} (isAtMostInt)");
	}

	## Asserts that invoking [action] raises a [SpecError] (and optionally that
	## its string representation contains [expect]).
	##
	## @param action: The block expected to raise a SpecError.
	## @param expect: Optional substring required in the raised error's text.
	held Function is raisesError(Function is action, String is expect: ''){
		local AssertHelper is helper: ();
		SpecUnitState:checks:add(item: helper:checkRaisesError(action: action, expect: expect));
	}
}
