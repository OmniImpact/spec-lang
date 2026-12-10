#! Package specunit:coordinator
#! Discovers, classifies, filters, and orders SpecUnit test suites from target directories.

Class is TestDiscovery{
	replace [String] is namespace: ['specunit', 'coordinator'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'sys', as Dir()],
		['base', 'sys', as File()],
		['specunit', 'model', WorkItem]
	];

	Int is maxScopeLevel: 4;
	String is groupFilter: '';
	Array of WorkItem is items: Array();
	String is missingDir: '';

	## Initializes a [TestDiscovery] scanner bounded by [maxScopeLevel] and [groupFilter].
	replace Function is init(Int is maxScopeLevel: 4, String is groupFilter: ''){
		:maxScopeLevel: maxScopeLevel;
		:groupFilter: groupFilter;
		items: Array();
		missingDir: '';
	}

	## Resolves [relOrAbs] against [root] when it is not an absolute path.
	Function of String is resolveItemPath(String is root, String is relOrAbs){
		if { relOrAbs:startsWith(prefix: '/') || (relOrAbs:length() >= 2 && relOrAbs:substring(start: 1, end: 2) == ':') } then {
			return relOrAbs;
		}
		return root . '/' . relOrAbs;
	}

	## Scans every comma/newline-separated directory in [dirsRaw] under [root].
	## Returns `false` and sets [missingDir] if any target directory does not exist.
	Function of Boolean is scanDirs(String is dirsRaw, String is root){
		local Boolean is ok: true;
		dirsRaw:split(delimiter: "\n"):each(action: local Function(String is segRaw){
			if { !ok } then { return; }
			local String is seg: if({ segRaw:endsWith(suffix: "\r") }, { segRaw:substring(start: 0, end: segRaw:length() - 1) }, { segRaw });
			seg:split(delimiter: ','):each(action: local Function(String is dirRaw){
				if { !ok } then { return; }
				local String is dir: if({ dirRaw:endsWith(suffix: "\r") }, { dirRaw:substring(start: 0, end: dirRaw:length() - 1) }, { dirRaw });
				if { dir != '' } then {
					local String is absDir: :resolveItemPath(root: root, relOrAbs: dir);
					if { !fileExists(path: absDir) } then {
						missingDir: dir;
						ok: false;
						return;
					}
					:scanTree(absDir: absDir, relDir: dir . '/');
				}
			});
		});
		if { ok } then {
			:sortItemsByScopeAndPriority();
		}
		return ok;
	}

	local Function is scanTree(String is absDir, String is relDir){
		Dir:dirList(path: absDir):each(action: local Function(String is name){
			if { name:startsWith(prefix: '.') } then { return; }
			local String is childAbs: absDir . '/' . name;
			local String is childRel: relDir . name;
			local Array of String is children: Dir:dirList(path: childAbs);
			if { children:length() > 0 } then {
				:scanTree(absDir: childAbs, relDir: childRel . '/');
			} else {
				if { name:endsWith(suffix: '.spec') && fileRead(path: childAbs, default: '') != '' } then {
					:classifyFile(absPath: childAbs, relPath: childRel);
				}
			}
		});
	}

	## Stable insertion sort by `(scopeLevel ASC, priorityPosition ASC)` so earlier
	## scopes always enter the compile pipeline first while keeping priority order inside each scope.
	Function is sortItemsByScopeAndPriority(){
		local Int is n: items:length();
		range 1 n { (Int is i)
			local WorkItem is key: items:get(index: i);
			local Int is j: i - 1;
			while {
				j >= 0 && (
					items:get(index: j):scopeLevel > key:scopeLevel
					|| (items:get(index: j):scopeLevel == key:scopeLevel && items:get(index: j):priorityPosition > key:priorityPosition)
				)
			} {
				items:set(index: j + 1, item: items:get(index: j));
				j: j - 1;
			}
			items:set(index: j + 1, item: key);
		}
	}

	## Counts test methods declared in a suite source file (`Function is test...(`).
	Function of Int is estimateTestCount(String is content){
		local Int is count: 0;
		content:split(delimiter: "\n"):each(action: local Function(String is segRaw){
			local String is t: segRaw:trim();
			if { t:startsWith(prefix: 'Function is test') && t:contains(needle: '(') } then {
				count: count + 1;
			}
		});
		return if({ count > 0 }, { count }, { 1 });
	}

	local Function of Boolean is isSuiteClassSource(String is content){
		local Boolean is found: false;
		content:split(delimiter: "\n"):each(action: local Function(String is segRaw){
			if { found } then { return; }
			local String is trimmed: segRaw:trim();
			if { trimmed:startsWith(prefix: 'Class of ') && trimmed:contains(needle: 'SpecUnitTest') } then {
				found: true;
			}
		});
		return found;
	}

	local Function of Int is parseScopeLit(String is raw){
		if { raw:contains(needle: 'TestScope:SURFACE') } then { return 0; }
		if { raw:contains(needle: 'TestScope:STRUCTURE') } then { return 1; }
		if { raw:contains(needle: 'TestScope:BEHAVIOR') } then { return 2; }
		if { raw:contains(needle: 'TestScope:STRESS') } then { return 3; }
		if { raw:contains(needle: 'TestScope:DEEP') } then { return 4; }
		return 2;
	}

	local Function of String is extractGroupJoined(String is exprText){
		local Int is tgPos: exprText:indexOf(search: 'testGroup:', default: -1);
		local String is afterColon: if({ tgPos >= 0 }, { exprText:substring(start: tgPos + 10, end: exprText:length()) }, { exprText });
		local Int is lb: afterColon:indexOf(search: '[', default: -1);
		local Int is rb: afterColon:indexOf(search: ']', default: -1);
		if { lb < 0 || rb <= lb } then { return ''; }
		local String is inside: afterColon:substring(start: lb + 1, end: rb);
		local Array of String is parts: Array();
		inside:split(delimiter: ','):each(action: local Function(String is raw){
			local String is t: raw:trim();
			if { t:length() >= 2 && ((t:startsWith(prefix: "'") && t:endsWith(suffix: "'")) || (t:startsWith(prefix: '"') && t:endsWith(suffix: '"'))) } then {
				parts:add(item: t:substring(start: 1, end: t:length() - 1));
			}
		});
		return parts:join(separator: ':');
	}

	local Function of Boolean is suiteMatchesGroup(String is grpJoined){
		if { groupFilter == '' } then { return true; }
		local Array of String is wantList: groupFilter:split(delimiter: ',');
		local Boolean is ok: false;
		wantList:each(action: local Function(String is pat){
			if { !ok && pat != '' && (grpJoined == pat || grpJoined:startsWith(prefix: pat . ':')) } then {
				ok: true;
			}
		});
		return ok;
	}

	local Function of Int is matchingMinScope(String is content){
		local Int is minScope: 99;
		local Boolean is inSuite: false;
		local Int is curScope: 2;
		local String is curGroup: '';
		local String is pendingGroup: '';
		local Boolean is collectingGroup: false;
		content:split(delimiter: "\n"):each(action: local Function(String is segRaw){
			local String is t: segRaw:trim();
			if { segRaw:startsWith(prefix: 'Class of ') && segRaw:contains(needle: 'SpecUnitTest') } then {
				if { inSuite && curScope <= maxScopeLevel && :suiteMatchesGroup(grpJoined: curGroup) && curScope < minScope } then {
					minScope: curScope;
				}
				inSuite: true;
				curScope: 2;
				curGroup: '';
				collectingGroup: false;
			} else {
				if { inSuite } then {
					if { collectingGroup } then {
						pendingGroup: pendingGroup . ' ' . t;
						if { t:contains(needle: ']') } then {
							curGroup: :extractGroupJoined(exprText: pendingGroup);
							collectingGroup: false;
						}
					} else {
						if { t:contains(needle: 'is testGroup:') } then {
							if { t:contains(needle: ']') } then {
								curGroup: :extractGroupJoined(exprText: t);
							} else {
								pendingGroup: t;
								collectingGroup: true;
							}
						} else {
							if { t:contains(needle: 'is testScope:') } then {
								curScope: :parseScopeLit(raw: t);
							}
						}
					}
				}
			}
		});
		if { inSuite && curScope <= maxScopeLevel && :suiteMatchesGroup(grpJoined: curGroup) && curScope < minScope } then {
			minScope: curScope;
		}
		return minScope;
	}

	local Function is classifyFile(String is absPath, String is relPath){
		local String is content: fileRead(path: absPath, default: '');
		if { content == '' || !:isSuiteClassSource(content: content) } then { return; }
		local Int is minScope: :matchingMinScope(content: content);
		if { minScope > maxScopeLevel } then { return; }
		local Int is prio: 0;
		content:split(delimiter: "\n"):each(action: local Function(String is segRaw){
			local String is seg: if({ segRaw:endsWith(suffix: "\r") }, { segRaw:substring(start: 0, end: segRaw:length() - 1) }, { segRaw });
			if { seg:startsWith(prefix: '#! priorityPosition: ') } then {
				prio: seg:substring(start: 21, end: seg:length()):trim():parseInt(default: 0);
			}
		});
		local Int is estTests: :estimateTestCount(content: content);
		items:add(item: WorkItem(
			itemPath: relPath,
			itemKind: 'suite',
			itemExpect: [],
			source: '',
			expectedTests: estTests,
			priorityPosition: prio,
			scopeLevel: minScope
		));
	}
}
