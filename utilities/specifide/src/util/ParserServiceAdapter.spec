#! Package specifide:util
#! Background headless Spec parser service adapter running inside [ThreadScope].

## Runs `Lexer` + `Parser` (headers-only) off the UI thread over request/response channels.
Class of IParserService is ParserServiceAdapter{
	replace [String] is namespace: ['specifide', 'util'];

	merge [[String]] is using: [
		['base', 'struct', [Array, Map]],
		['base', 'sys', [as Dir(), as Process()]],
		['base', 'tooling', 'build', BuildManifest],
		['specifide', 'coordinator', 'interfaces', [IIdeHost, IParserService, NoOpIdeHost]],
		['specifide', 'model', [EntryPointInfo, ParserRequest, ParserRequestKind, ParserResult]],
		['specifide', 'util', [EntryPointClassifier, IdePaths]]
	];

	local Function is spawnTask: local Function(Function is _task){};
	local >>ParserRequest<< is reqChannel: ();
	local >>ParserResult<< is resChannel: ();
	local |Boolean| is stopping: false;
	local |Boolean| is workerRunning: false;
	local Int is nextReqId: 1;
	local Boolean is started: false;

	## Initializes [ParserServiceAdapter] with a [ThreadScope] task spawner.
	replace Function is init(
		Function is spawnTask: local Function(Function is _task){}
	){
		:spawnTask: spawnTask;
	}

	local Function of String is relativeToProject(String is projectDir, String is fullPath){
		local String is normProj: projectDir;
		if { !normProj:endsWith(suffix: '/') && !normProj:endsWith(suffix: '\\') } then {
			normProj: "{{normProj}}/";
		}
		if { fullPath:startsWith(prefix: normProj) } then {
			return fullPath:substring(start: normProj:length(), end: fullPath:length());
		}
		return fullPath;
	}

	local Function of Array of EntryPointInfo is sortByRelPath(Array of EntryPointInfo is items){
		local Int is i: 1;
		while { i < items:length() } {
			local EntryPointInfo is cur: items:get(index: i);
			local String is curKey: cur:relPath:toLower();
			local Int is j: i - 1;
			while { j >= 0 && items:get(index: j):relPath:toLower() > curKey } {
				items:set(index: j + 1, item: items:get(index: j));
				j: j - 1;
			}
			items:set(index: j + 1, item: cur);
			i: i + 1;
		}
		return items;
	}

	local Function of Array of String is resolveScanDirs(String is projectDir, BuildManifest is mf){
		local Array of String is out: Array();
		if { mf:ok && mf:sourceDirs:length() > 0 } then {
			times mf:sourceDirs:length() { (Int is i)
				local String is rel: mf:sourceDirs:get(index: i):trim();
				# Skip external sibling/parent library dirs (e.g. ../../stdlib/src)
				if { rel != '' && !rel:startsWith(prefix: '..') && !rel:startsWith(prefix: '/') } then {
					local String is full: IdePaths:joinPath(dirPath: projectDir, entry: rel);
					if { Dir:isDir(path: full) } then {
						out:add(item: full);
					}
				}
			}
		}
		if { out:length() == 0 } then {
			local String is srcDir: IdePaths:joinPath(dirPath: projectDir, entry: 'src');
			if { Dir:isDir(path: srcDir) } then {
				out:add(item: srcDir);
			} else if { Dir:isDir(path: projectDir) } then {
				out:add(item: projectDir);
			}
		}
		return out;
	}

	local Function is visitDirEntries(
		String is projectDir,
		String is dir,
		[String] is stack,
		Map of Boolean is seenFiles,
		Array of EntryPointInfo is extra
	){
		local Array of String is names: Dir:dirList(path: dir);
		times names:length() { (Int is ni)
			local String is name: names:get(index: ni);
			local Boolean is skip: name == '' || name:startsWith(prefix: '.') || name == 'tests';
			if { !skip } then {
				local String is full: IdePaths:joinPath(dirPath: dir, entry: name);
				if { Dir:isDir(path: full) } then {
					stack:push(item: full);
				} else if { name:endsWith(suffix: '.spec') && !seenFiles:has(key: full) } then {
					seenFiles:set(key: full, value: true);
					local String is rel: relativeToProject(projectDir: projectDir, fullPath: full);
					local EntryPointInfo is ep: EntryPointClassifier:classifyFile(filePath: full, relPath: rel);
					if { ep:filePath != '' } then {
						extra:add(item: ep);
					}
				}
			}
		}
	}

	local Function of Array of EntryPointInfo is scanProjectSync(String is projectDir, String is manifestPath){
		local Array of EntryPointInfo is results: Array();
		local Map of Boolean is seenFiles: Map();
		if { projectDir == '' || !Dir:isDir(path: projectDir) } then { return results; }

		local String is mfPath: if({ manifestPath != '' }, { manifestPath }, { IdePaths:findManifestPath(dirPath: projectDir) });
		local BuildManifest is mf: ();
		if { mfPath != '' } then {
			mf: BuildManifest():load(path: mfPath);
		}
		if { mf:ok && mf:source:trim() != '' } then {
			local String is relSrc: mf:source:trim();
			local String is fullSrc: IdePaths:joinPath(dirPath: projectDir, entry: relSrc);
			local String is label: "{{mf:name}} ({{relSrc}})";
			local EntryPointInfo is primary: EntryPointClassifier:classifyFile(
				filePath: fullSrc,
				relPath: relSrc,
				isManifestSource: true,
				labelOverride: label
			);
			if { primary:filePath != '' } then {
				seenFiles:set(key: fullSrc, value: true);
				results:add(item: primary);
			}
		}

		local Array of EntryPointInfo is extra: Array();
		local Array of String is scanDirs: resolveScanDirs(projectDir: projectDir, mf: mf);
		local [String] is stack: [];
		local Map of Boolean is visitedDirs: Map();
		times scanDirs:length() { (Int is i)
			stack:push(item: scanDirs:get(index: i));
		}
		while { stack:length() > 0 && !stopping:get() } {
			local String is dir: stack:pop();
			if { !visitedDirs:has(key: dir) && Dir:isDir(path: dir) } then {
				visitedDirs:set(key: dir, value: true);
				visitDirEntries(projectDir: projectDir, dir: dir, stack: stack, seenFiles: seenFiles, extra: extra);
			}
		}
		extra: sortByRelPath(items: extra);
		times extra:length() { (Int is i)
			results:add(item: extra:get(index: i));
		}
		return results;
	}

	replace Function is start(IIdeHost is host){
		if { started } then { return; }
		started: true;
		stopping:set(value: false);
		workerRunning:set(value: true);
		local >>ParserServiceAdapter<< is selfQ: ();
		selfQ:push(item: :);
		local >>IIdeHost<< is hostQ: ();
		hostQ:push(item: host);
		local Function is spawner: spawnTask;
		spawner(local Function(){
			local ParserServiceAdapter is wSelf: selfQ:pop(default: ParserServiceAdapter());
			local IIdeHost is wHost: hostQ:pop(default: NoOpIdeHost());
			forever {
				if { wSelf:stopping:get() } then {
					wSelf:workerRunning:set(value: false);
					return false;
				}
				local Boolean is handled: false;
				wSelf:reqChannel:tryPop(action: local Function(ParserRequest is req){
					handled: true;
					if { req:kind == ParserRequestKind:STOP } then {
						wSelf:stopping:set(value: true);
					} else if { req:kind == ParserRequestKind:SCAN_PROJECT_ENTRY_POINTS } then {
						local Array of EntryPointInfo is eps: wSelf:scanProjectSync(
							projectDir: req:projectDir,
							manifestPath: req:manifestPath
						);
						if { !wSelf:stopping:get() } then {
							wSelf:resChannel:push(item: ParserResult(
								requestId: req:requestId,
								kind: req:kind,
								projectDir: req:projectDir,
								entryPoints: eps,
								ok: true
							));
							wHost:requestUiRedraw();
						}
					}
				});
				if { wSelf:stopping:get() } then {
					wSelf:workerRunning:set(value: false);
					return false;
				}
				if { !handled } then {
					Process:sleep(milliseconds: 12);
				}
				return true;
			}
		});
	}

	replace Function of Int is requestScanEntryPoints(String is projectDir, String is manifestPath){
		local Int is id: nextReqId;
		nextReqId: nextReqId + 1;
		reqChannel:push(item: ParserRequest(
			requestId: id,
			kind: ParserRequestKind:SCAN_PROJECT_ENTRY_POINTS,
			projectDir: projectDir,
			manifestPath: manifestPath
		));
		return id;
	}

	replace Function of Array of ParserResult is drainResults(){
		local Array of ParserResult is out: Array();
		local Boolean is more: true;
		local Int is budget: 8;
		while { budget > 0 && more } {
			more: resChannel:tryPop(action: local Function(ParserResult is res){
				out:add(item: res);
			});
			budget: budget - 1;
		}
		return out;
	}

	replace Function is stop(){
		if { !started } then { return; }
		stopping:set(value: true);
		reqChannel:push(item: ParserRequest(kind: ParserRequestKind:STOP));
		local Int is waitMs: 0;
		while { workerRunning:get() && waitMs < 500 } {
			Process:sleep(milliseconds: 5);
			waitMs: waitMs + 5;
		}
		started: false;
	}
}
