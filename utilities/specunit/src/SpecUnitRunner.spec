#! Package specunit
#! The SpecUnit runner: reflection-driven discovery over the Introspection
#! class registry, per-test fresh instances (the xUnit rule), lifecycle
#! hooks by convention, and the report table. An INSTANCE class — the
#! suite entry (SpecUnitTest's argv-Map init) constructs it and calls
#! runAll; the mutable state lives on the SpecUnitState registry
#! singleton (see KNOWLEDGE-SPECDEV.md §4a).

Class is SpecUnitRunner{
	replace [String] is namespace: ['specunit'];

	merge [[String]] is using: [
		['base', 'tooling', 'unit', SpecUnitProtocol],
		['specunit', [SpecUnitState, TestResult, CheckRecord, TestScope]],
		['base', 'core', SpecError],
		['base', 'cli', 'cleo', [Cleo, CleoSection, CleoColor]],
		['base', 'cli', 'cleo', as CleoColor()],
		['base', 'cli', 'cleo', as CleoWidth()],
		['base', 'sys', as Mem()],
		['base', 'sys', as Introspection()],
		['base', 'sys', as Ansi()],
		['base', 'sys', as Output()],
		['base', 'sys', as Process()],
		['base', 'sys', as File()]
	];

	local Function of String is escapeReportField(String is s){
		local String is out: s:replaceAll(search: '\\', replacement: '\\\\');
		out: out:replaceAll(search: "\t", replacement: '\\t');
		out: out:replaceAll(search: "\r", replacement: '\\r');
		out: out:replaceAll(search: "\n", replacement: '\\n');
		return out;
	}

	## Discovers and runs every runnable test class whose source basename
	## starts with [sourcePrefix] — the root file's basename, so a suite
	## file's binary runs exactly that file's classes — then reports and
	## exits (1 when any test failed). A class extending the base with no
	## `test*` methods contributes nothing and is skipped; a suite with
	## no runnable test classes at all is diagnosed and fails the CI
	## contract instead of reporting a silent all-green.
	##
	## @param sourcePrefix: The root source basename prefix.
	## @param timeoutMs: Maximum allowed duration per test in milliseconds (default: 30000ms).
	local Function of Boolean is groupMatchesPrefix(List of Str is grp, String is prefixRaw){
		if { prefixRaw == '' } then { return true; }
		local Array of String is wantParts: prefixRaw:split(delimiter: ':');
		if { grp:length() < wantParts:length() } then { return false; }
		local Int is i: 0;
		while { i < wantParts:length() } {
			if { grp:get(index: i) != wantParts:get(index: i, default: '') } then {
				return false;
			}
			i++;
		}
		return true;
	}

	local Function of Boolean is groupMatchesFilter(List of Str is grp, String is filterRaw){
		if { filterRaw == '' } then { return true; }
		local Array of String is patterns: filterRaw:split(delimiter: ',');
		local Int is pi: 0;
		while { pi < patterns:length() } {
			local String is pat: patterns:get(index: pi, default: ''):trim();
			if { pat != '' && :groupMatchesPrefix(grp: grp, prefixRaw: pat) } then {
				return true;
			}
			pi++;
		}
		return false;
	}

	local Function of Boolean is matchesRuntimeFilter(String is className, Int is maxScope, String is groupFilter){
		if { maxScope < 0 && groupFilter == '' } then { return true; }
		local Any is inst: instantiate(className: className);
		# testScope is an enum: compare its ordinal. Casting the field
		# straight to Int yields the variant object's address, which
		# exceeds every scope and silently filters out all classes.
		# Fields that reflect as null (inner classes read this way) leave
		# the class unfiltered rather than panicking the whole suite.
		if { maxScope >= 0 } then {
			local Any is rawScope: getField(obj: inst, name: 'testScope');
			if { typeIdentity(obj: rawScope) == 'TestScope' } then {
				local TestScope is ts: rawScope as TestScope;
				if { ts:ordinal() > maxScope } then { return false; }
			}
		}
		if { groupFilter != '' } then {
			local Any is rawGroup: getField(obj: inst, name: 'testGroup');
			if { typeIdentity(obj: rawGroup) != '' } then {
				local List of Str is grp: rawGroup as List;
				if { !:groupMatchesFilter(grp: grp, filterRaw: groupFilter) } then { return false; }
			}
		}
		return true;
	}

	Function is runAll(String is sourcePrefix, Int is timeoutMs: 30000){
		local String is maxScopeStr: Process:getEnv(key: SpecUnitProtocol:ENV_MAX_SCOPE, default: '');
		local Int is maxScope: if({ maxScopeStr != '' }, { maxScopeStr:parseInt(default: -1) }, { -1 });
		local String is groupFilter: Process:getEnv(key: SpecUnitProtocol:ENV_GROUP, default: '');
		local Int is found: 0;
		local Int is matchingSource: 0;
		classNames():each(action: local Function(String is cn){
			if { :isTestClass(className: cn, sourcePrefix: sourcePrefix) } then {
				matchingSource: matchingSource + 1;
				if { :matchesRuntimeFilter(className: cn, maxScope: maxScope, groupFilter: groupFilter) } then {
					found: found + 1;
					:runClass(className: cn, timeoutMs: timeoutMs);
				}
			}
		});
		if { found == 0 } then {
			if { matchingSource > 0 && (maxScope >= 0 || groupFilter != '') } then {
				:report();
				return;
			}
			line('No test classes found in ' . sourcePrefix);
			exit(status: 1);
		}
		:report();
	}

	## Whether [className] is a runnable test class: it extends the
	## SpecUnitTest base, its source matches [sourcePrefix], and it
	## declares at least one `test*` method (own or inherited).
	##
	## @param className: The candidate class name.
	## @param sourcePrefix: The root source basename prefix.
	## @return: True when the class contributes at least one test.
	Function of Boolean is isTestClass(String is className, String is sourcePrefix){
		if { !extendsClass(className: className, baseName: 'SpecUnitTest') } then {
			return false;
		}
		if { !classSourceFile(className: className):startsWith(prefix: sourcePrefix) } then {
			return false;
		}
		local Boolean is has: false;
		functions(className: className):each(action: local Function(Array of String is path){
			if { path:get(index: 1):startsWith(prefix: 'test') } then {
				has: true;
			}
		});
		return has;
	}

	local Function is recordUnhandledError(Int is errAddr, String is phase){
		if { errAddr == 0 } then { return; }
		local SpecError is err: Mem:addrToObj(addr: errAddr, default: Mem:scalarToAny(val: 0)) as SpecError;
		local Array of TestResult is cell: SpecUnitState:currentCell;
		if { cell:length() > 0 } then {
			local TestResult is r: cell:get(index: 0);
			r:passed: false;
			r:failures:push(item: "Unhandled SpecError in {{phase}}: {{err:toString()}}");
		}
		Mem:releaseAddr(objAddr: errAddr);
	}

	## Runs one test class: every `test*` method on a fresh instance,
	## bracketed by `beforeEach`/`afterEach` when the class declares
	## them (lifecycle by convention — hasMethod, no annotations).
	## Unhandled [SpecError]s are caught at each phase boundary so
	## `afterEach` cleanup and `:endTest` always execute.
	##
	## @param className: The test class name.
	## @param timeoutMs: Maximum allowed duration per test in milliseconds (default: 30000ms).
	Function is runClass(String is className, Int is timeoutMs: 30000){
		local Boolean is hasBefore: hasMethod(className: className, methodName: 'beforeEach');
		local Boolean is hasAfter: hasMethod(className: className, methodName: 'afterEach');
		functions(className: className):each(action: local Function(Array of String is path){
			local String is m: path:get(index: 1);
			if { m:startsWith(prefix: 'test') } then {
				:beginTest(name: className . '.' . m);
				local Any is instance: instantiate(className: className);
				local Int is beforeErrAddr: 0;
				if { hasBefore } then {
					beforeErrAddr: Mem:callCatching(action: local Function(){
						invokeVoid(instance: instance, methodName: 'beforeEach');
					});
				}
				if { beforeErrAddr != 0 } then {
					:recordUnhandledError(errAddr: beforeErrAddr, phase: 'beforeEach');
				} else {
					local Int is testErrAddr: Mem:callCatching(action: local Function(){
						invokeVoid(instance: instance, methodName: m);
					});
					if { testErrAddr != 0 } then {
						:recordUnhandledError(errAddr: testErrAddr, phase: m);
					}
				}
				if { hasAfter } then {
					local Int is afterErrAddr: Mem:callCatching(action: local Function(){
						invokeVoid(instance: instance, methodName: 'afterEach');
					});
					if { afterErrAddr != 0 } then {
						:recordUnhandledError(errAddr: afterErrAddr, phase: 'afterEach');
					}
				}
				:endTest(timeoutMs: timeoutMs);
			}
		});
	}

	## Opens a result for the named test and makes it current.
	##
	## @param name: The "ClassName.methodName" identity.
	Function is beginTest(String is name){
		local TestResult is r: (testName: name);
		r:startedAtMs: clockMs();
		r:checksBefore: SpecUnitState:checks:length();
		SpecUnitState:results:add(item: r);
		SpecUnitState:currentCell:clear();
		SpecUnitState:currentCell:add(item: r);
	}

	local Function of Int is timeoutScale(){
		local String is raw: Process:getEnv(key: 'SPECUNIT_TIMEOUT_SCALE', default: '1'):trim();
		if { raw == '2' } then { return 2; }
		if { raw == '3' } then { return 3; }
		if { raw == '4' } then { return 4; }
		return 1;
	}

	## Closes the current result: stamps the duration.
	## Interprets this test's assertion span (the CheckRecords since
	## checksBefore): a failing record flips the result and joins its
	## failure list. Runs in the runner, where branching is available —
	## the held-side Assert appended records unconditionally.
	Function is endTest(Int is timeoutMs: 30000){
		local Array of TestResult is cell: SpecUnitState:currentCell;
		if { cell:length() > 0 } then {
			local TestResult is r: cell:get(index: 0);
			r:durationMs: clockMs() - r:startedAtMs;
			local Int is effTimeoutMs: timeoutMs * :timeoutScale();
			if { effTimeoutMs > 0 && r:durationMs > effTimeoutMs } then {
				r:passed: false;
				r:failures:push(item: "test exceeded timeout of {{effTimeoutMs}}ms ({{r:durationMs}}ms)");
			}
			range r:checksBefore SpecUnitState:checks:length() { (Int is idx)
				local CheckRecord is rec: SpecUnitState:checks:get(index: idx);
				if { !rec:ok } then {
					r:passed: false;
					r:failures:push(item: rec:msg);
				}
			}
		}
	}

	## Prints the report table and exits: 1 when any test failed, 0
	## otherwise — the CI contract.
	Function is report(){
		local Int is passed: 0;
		local Int is failed: 0;
		local Int is totalMs: 0;
		local Int is nameLen: 12;
		SpecUnitState:results:each(action: local Function(TestResult is r){
			if { r:name:length() > nameLen } then {
				nameLen: r:name:length();
			}
			if { r:passed } then {
				passed: passed + 1;
			} else {
				failed: failed + 1;
			}
			totalMs: totalMs + r:durationMs;
		});
		local String is reportPath: Process:getEnv(key: SpecUnitProtocol:ENV_REPORT_PATH, default: '');
		if { reportPath != '' } then {
			local Array of String is bufParts: Array();
			SpecUnitState:results:each(action: local Function(TestResult is r){
				local Array of String is failParts: Array();
				each r:failures { (String is f)
					failParts:add(item: f);
				}
				local String is joinedFail: failParts:join(separator: "\n");
				local String is pFlag: if(check: { r:passed }, then: { SpecUnitProtocol:FLAG_PASS }, else: { SpecUnitProtocol:FLAG_FAIL });
				bufParts:add(item: "{{SpecUnitProtocol:RECORD_CASE}}\t{{pFlag}}\t{{r:durationMs}}\t{{escapeReportField(s: r:name)}}\t{{escapeReportField(s: joinedFail)}}\n");
			});
			bufParts:add(item: "{{SpecUnitProtocol:RECORD_SUMMARY}}\t{{passed}}\t{{failed}}\t{{totalMs}}\n");
			local Boolean is _wr: fileWriteResult(path: reportPath, content: bufParts:join(separator: '')):isOk();
			local Int is exitCode: if(check: { failed > 0 }, then: { 1 }, else: { 0 });
			exit(status: exitCode);
			return;
		}

		local Cleo is ui: Cleo:toolUi(title: ' SpecUnit ');
		local CleoSection is rSec: ui:addToolSection(title: ' Results ');
		SpecUnitState:results:each(action: local Function(TestResult is r){
			local String is status: if(check: { r:passed }, then: { '[PASS]' }, else: { '[FAIL]' });
			local CleoColor is c: if(check: { r:passed }, then: { CleoColor:ansi(code: 114) }, else: { CleoColor:ansi(code: 203) });
			rSec:addLine(text: "{{status}} {{r:name}}", color: c, rightText: "{{r:durationMs}}ms");
			if { !r:passed } then {
				each r:failures { (String is f)
					local Array of String is lines: f:split(delimiter: "\n");
					local Int is li: 0;
					while { li < lines:length() } {
						local String is prefix: if(check: { li == 0 }, then: { '       - ' }, else: { '       ' });
						rSec:addLine(text: prefix . lines:get(index: li), color: CleoColor:ansi(code: 203), wrap: true);
						li: li + 1;
					}
				}
			}
		});
		local String is verdict: if(check: { failed == 0 }, then: { 'ALL PASSED' }, else: { 'FAILED' });
		local CleoColor is vColor: if(check: { failed == 0 }, then: { CleoColor:ansi(code: 114) }, else: { CleoColor:ansi(code: 203) });
		# A test GROUP is a class (the "Class" prefix of each
		# "Class.method" result); a TEST is one method's execution. A
		# class's tests run consecutively, so the group count is the
		# number of prefix transitions. Both numbers report separately.
		local Int is groups: 0;
		local String is lastGroup: '';
		SpecUnitState:results:each(action: local Function(TestResult is r){
			local Int is dot: r:name:indexOf(search: '.', default: -1);
			if { dot > 0 } then {
				local String is g: r:name:substring(start: 0, end: dot);
				if { g != lastGroup } then {
					groups: groups + 1;
					lastGroup: g;
				}
			}
		});
		local CleoSection is sumSec: ui:addToolSection(title: ' Summary ');
		sumSec:addLine(
			text: "{{groups}} test groups · {{passed}} passed · {{failed}} failed · {{totalMs}}ms",
			color: vColor,
			rightText: verdict
		);
		ui:render();
		# the branch-yield works in local-init position; nested as a call
		# argument the builtin if emits statement-form, so bind first.
		local Int is exitCode: if(check: { failed > 0 }, then: { 1 }, else: { 0 });
		exit(status: exitCode);
	}
}
