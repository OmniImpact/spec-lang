#! Package specifide:util
#! Persistent [IProjectSettingsStore] backed by `<projectDir>/.specifide/specifide.json`.

## Reads and atomically writes per-project IDE settings inside `<projectDir>/.specifide/specifide.json`.
Class of IProjectSettingsStore is ProjectSettingsStoreAdapter{
	replace [String] is namespace: ['specifide', 'util'];

	merge [[String]] is using: [
		['base', 'core', SpecError],
		['base', 'data', [Json, JsonBool, JsonNumber]],
		['base', 'struct', [Array, Map]],
		['base', 'sys', [as Dir(), as File()]],
		['specifide', 'coordinator', 'interfaces', IProjectSettingsStore],
		['specifide', 'model', [ProjectSettings, RunConfig]],
		['specifide', 'util', IdePaths]
	];

	held String is SETTINGS_DIR: '.specifide';
	held String is SETTINGS_FILE: 'specifide.json';

	## Returns the `<projectDir>/.specifide/specifide.json` path.
	held Function of String is settingsPath(String is projectDir){
		local String is dir: IdePaths:joinPath(dirPath: projectDir, entry: ProjectSettingsStoreAdapter:SETTINGS_DIR);
		return IdePaths:joinPath(dirPath: dir, entry: ProjectSettingsStoreAdapter:SETTINGS_FILE);
	}

	local Function of RunConfig is decodeRunConfig(Json is j, Map of Any is obj){
		local String is id: j:getString(obj: obj, key: 'id');
		local String is name: j:getString(obj: obj, key: 'name');
		if { id == '' || name == '' } then { return RunConfig(); }
		return RunConfig(
			id: id,
			name: name,
			isBuiltIn: false,
			command: RunConfig:parseCommand(commandKey: j:getString(obj: obj, key: 'command')),
			entryOverride: j:getString(obj: obj, key: 'entryOverride'),
			optLevel: j:getString(obj: obj, key: 'optLevel'),
			debug: j:getBool(obj: obj, key: 'debug', default: false),
			release: j:getBool(obj: obj, key: 'release', default: false),
			lto: RunConfig:parseLto(ltoKey: j:getString(obj: obj, key: 'lto')),
			noCache: j:getBool(obj: obj, key: 'noCache', default: false),
			verbose: j:getBool(obj: obj, key: 'verbose', default: false),
			extraFlags: j:getString(obj: obj, key: 'extraFlags'),
			programArgs: j:getString(obj: obj, key: 'programArgs'),
			workingDir: j:getString(obj: obj, key: 'workingDir'),
			customCompiler: j:getString(obj: obj, key: 'customCompiler'),
			customLinter: j:getString(obj: obj, key: 'customLinter'),
			launchMode: RunConfig:parseLaunchMode(modeKey: j:getString(obj: obj, key: 'launchMode'))
		);
	}

	local Function of Map of Any is encodeRunConfig(RunConfig is cfg){
		local Map of Any is m: Map();
		m['id']: cfg:id;
		m['name']: cfg:name;
		m['command']: RunConfig:commandKey(kind: cfg:command);
		m['entryOverride']: cfg:entryOverride;
		m['optLevel']: cfg:optLevel;
		m['debug']: JsonBool(value: cfg:debug);
		m['release']: JsonBool(value: cfg:release);
		m['lto']: RunConfig:ltoKey(mode: cfg:lto);
		m['noCache']: JsonBool(value: cfg:noCache);
		m['verbose']: JsonBool(value: cfg:verbose);
		m['extraFlags']: cfg:extraFlags;
		m['programArgs']: cfg:programArgs;
		m['workingDir']: cfg:workingDir;
		m['customCompiler']: cfg:customCompiler;
		m['customLinter']: cfg:customLinter;
		m['launchMode']: RunConfig:launchModeKey(mode: cfg:launchMode);
		return m;
	}

	replace Function of ProjectSettings is load(String is projectDir){
		local ProjectSettings is out: ();
		if { projectDir:trim() == '' } then { return out; }
		local String is path: ProjectSettingsStoreAdapter:settingsPath(projectDir: projectDir);
		if { !File:fileExists(path: path) } then { return out; }
		local String is raw: File:fileReadResult(path: path):unwrapOr(default: '');
		if { raw:trim() == '' } then { return out; }

		local Json is j: ();
		local Map of Any is root: Map();
		try {
			root: j:parseObjectText(text: raw);
		} guard { (SpecError is _err) of Any
			return out;
		}
		out:schemaVersion: j:getInt(obj: root, key: 'schemaVersion', default: 1);
		local String is activeCfg: j:getString(obj: root, key: 'activeRunConfigId');
		if { activeCfg != '' } then { out:activeRunConfigId: activeCfg; }
		out:activeEntryPath: j:getString(obj: root, key: 'activeEntryPath');

		local Array of Any is arr: j:getArray(obj: root, key: 'runConfigs');
		times arr:length() { (Int is i)
			local Map of Any is obj: j:getObjectAt(arr: arr, index: i);
			if { obj:length() > 0 } then {
				local RunConfig is cfg: decodeRunConfig(j: j, obj: obj);
				if { cfg:id != '' } then {
					out:customRunConfigs:add(item: cfg);
				}
			}
		}
		local Array of Any is bpArr: j:getArray(obj: root, key: 'breakpoints');
		times bpArr:length() { (Int is i)
			local String is bp: j:getStringAt(arr: bpArr, index: i);
			if { bp:trim() != '' } then { out:breakpoints:add(item: bp:trim()); }
		}
		local Array of Any is wArr: j:getArray(obj: root, key: 'watches');
		times wArr:length() { (Int is i)
			local String is w: j:getStringAt(arr: wArr, index: i);
			if { w:trim() != '' } then { out:watches:add(item: w:trim()); }
		}
		return out;
	}

	replace Function of Boolean is save(String is projectDir, ProjectSettings is settings){
		if { projectDir:trim() == '' } then { return false; }
		local String is dir: IdePaths:joinPath(dirPath: projectDir, entry: ProjectSettingsStoreAdapter:SETTINGS_DIR);
		Dir:makeDirAll(path: dir);
		local String is path: ProjectSettingsStoreAdapter:settingsPath(projectDir: projectDir);

		local Json is j: ();
		local Map of Any is root: Map();
		if { File:fileExists(path: path) } then {
			local String is existingRaw: File:fileReadResult(path: path):unwrapOr(default: '');
			if { existingRaw:trim() != '' } then {
				try {
					root: j:parseObjectText(text: existingRaw);
				} guard { (SpecError is _err) of Any
					root: Map();
				}
			}
		}
		root['schemaVersion']: JsonNumber(rawText: "{{settings:schemaVersion}}", isFloating: false);
		root['activeRunConfigId']: settings:activeRunConfigId;
		root['activeEntryPath']: settings:activeEntryPath;

		local Array of Any is cfgs: Array();
		times settings:customRunConfigs:length() { (Int is i)
			local RunConfig is cfg: settings:customRunConfigs:get(index: i);
			if { !cfg:isBuiltIn } then {
				cfgs:add(item: encodeRunConfig(cfg: cfg));
			}
		}
		root['runConfigs']: cfgs;
		local Array of Any is bpOut: Array();
		times settings:breakpoints:length() { (Int is i)
			bpOut:add(item: settings:breakpoints:get(index: i));
		}
		root['breakpoints']: bpOut;
		local Array of Any is wOut: Array();
		times settings:watches:length() { (Int is i)
			wOut:add(item: settings:watches:get(index: i));
		}
		root['watches']: wOut;
		return IdePaths:writeFileAtomic(path: path, content: "{{j:format(value: root)}}\n");
	}
}
