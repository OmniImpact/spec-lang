#! Package base:tooling:unit
#! Shared protocol constants for SpecUnit directives, work kinds, environment
#! variables, structured report records, and timeout exit codes.

Class is SpecUnitProtocol{
	replace [String] is namespace: ['base', 'tooling', 'unit'];

	merge [[String]] is using: [
		['base', 'struct', Array]
	];

	# Suite directive prefixes in test source files
	held String is DIRECTIVE_SPECUNIT: '#! specunit: ';
	held String is DIRECTIVE_PRIORITY: '#! priorityPosition: ';
	held String is DIRECTIVE_EXPECT: '#! expect: ';
	held String is DIRECTIVE_CASE: '#! case: ';

	# Stripped directive tags (as exposed by doc parsers)
	held String is TAG_SPECUNIT: 'specunit:';
	held String is TAG_PRIORITY: 'priorityPosition:';
	held String is TAG_EXPECT: 'expect:';
	held String is TAG_CASE: 'case:';

	# Suite work kinds
	held String is KIND_SUITE: 'suite';
	held String is KIND_NEGATIVE: 'negative';
	held String is KIND_NEGATIVE_SUITE: 'negative-suite';
	held String is KIND_NEGATIVE_CASE: 'negative-case';
	held String is KIND_RUN_FAIL: 'run-fail';
	held String is KIND_HELPER: 'helper';

	# Environment variables shared between runner and test binaries
	held String is ENV_SPEC_BIN: 'SPEC_BIN';
	held String is ENV_SOURCE_DIRS: 'SPEC_SOURCE_DIRS';
	held String is ENV_REPORT_PATH: 'SPECUNIT_REPORT_PATH';
	held String is ENV_MAX_SCOPE: 'SPECUNIT_MAX_SCOPE';
	held String is ENV_GROUP: 'SPECUNIT_GROUP';

	# Structured TSV report protocol tags
	held String is RECORD_CASE: 'CASE';
	held String is RECORD_SUMMARY: 'SUMMARY';
	held String is FLAG_PASS: '1';
	held String is FLAG_FAIL: '0';

	# Subprocess timeout exit codes
	held Int is EXIT_TIMEOUT_TERM: 124;
	held Int is EXIT_TIMEOUT_KILL: 137;

	## Returns whether [trimmedLine] is a SpecUnit directive metadata line.
	held Function of Boolean is isDirectiveTag(String is trimmedLine){
		return trimmedLine:startsWith(prefix: SpecUnitProtocol:TAG_SPECUNIT)
			|| trimmedLine:startsWith(prefix: SpecUnitProtocol:TAG_CASE)
			|| trimmedLine:startsWith(prefix: SpecUnitProtocol:TAG_EXPECT)
			|| trimmedLine:startsWith(prefix: SpecUnitProtocol:TAG_PRIORITY);
	}

	## Returns the default test directory names probed under a project root.
	held Function of Array of String is defaultTestDirs(){
		return Array(['tests', 'test']);
	}
}
