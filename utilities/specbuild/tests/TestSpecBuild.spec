#! specunit: suite
#! Comprehensive unit test suite for the SpecBuild build orchestrator.

Class of SpecUnitTest is TestSpecBuild{

	merge [[String]] is using: [
		['specunit', [SpecUnitTest, TestScope]],
		['specunit', as Assert()],
		['base', 'core', Result],
		['base', 'core', SpecError],
		['base', 'data', JsonError],
		['base', 'data', as Json()],
		['base', 'sys', Bundle],
		['base', 'sys', as File()],
		['base', 'sys', as Process()],
		['base', 'sys', as Dir()],
		['base', 'sys', as Uri()]
	];

	replace [Str] is testGroup: ['utilities', 'specbuild'];
	replace TestScope is testScope: TestScope:STRUCTURE;

	replace Function of Int is timeout(){
		return 90;
	}

	Function of String is dirOf(String is path){
		local String is dp: Uri:fromFilePath(filePath: path):dirPath();
		return Uri:fromFilePath(filePath: dp):toFilePath();
	}

	Function of String is resolveRoot(){
		if { fileExists(path: 'utilities/specbuild/src/SpecBuild.spec') } then {
			return '.';
		}
		local String is specEnv: Process:getEnv(key: 'SPEC_BIN', default: '');
		if { specEnv != '' } then {
			local String is d: :dirOf(path: specEnv);
			if { fileExists(path: d . '/../utilities/specbuild/src/SpecBuild.spec') } then {
				return d . '/..';
			}
		}
		local String is exeDir: Dir:exeDir();
		if { exeDir != '' && fileExists(path: exeDir . '/../utilities/specbuild/src/SpecBuild.spec') } then {
			return exeDir . '/..';
		}
		if { fileExists(path: '/home/daniel/Projects/Spec/utilities/specbuild/src/SpecBuild.spec') } then {
			return '/home/daniel/Projects/Spec';
		}
		return '.';
	}

	Function of String is resolveSpecBuild(String is root){
		local String is exeSuf: Uri:exeSuffix();
		local String is cand: root . '/bin/specbuild' . exeSuf;
		if { fileExists(path: cand) } then {
			return cand;
		}
		if { exeSuf != '' && fileExists(path: root . '/bin/specbuild') } then {
			return root . '/bin/specbuild';
		}

		local String is compiler: '';
		local String is specEnv: Process:getEnv(key: 'SPEC_BIN', default: '');
		if { specEnv != '' && fileExists(path: specEnv) } then {
			compiler: specEnv;
		} else {
			if { fileExists(path: root . '/bin/spec' . exeSuf) } then {
				compiler: root . '/bin/spec' . exeSuf;
			} else {
				if { fileExists(path: root . '/bin/spec') } then {
					compiler: root . '/bin/spec';
				} else {
					compiler: 'spec';
				}
			}
		}

		local String is srcPath: root . '/utilities/specbuild/src/SpecBuild.spec';
		if { fileExists(path: srcPath) } then {
			Process:execute(command: compiler, args: Array(['-i', srcPath, '-s', root . '/spec', '-o', cand, '--quiet']));
			if { fileExists(path: cand) } then {
				return cand;
			}
		}

		return cand;
	}

	Function is testSpecBuildConfigParsing(){
		local String is manifest: '{"name": "test_app", "version": "1.2.3", "source": "src/Main.spec", "sourceDirs": ["src", "lib"], "output": "bin/test_app"}';
		local Result[Map of Any, JsonError] is r: Json:parseMapResult(text: manifest);
		local Map of Any is cfg: Map();
		match r when [
			Result:Ok: local Function of Void(Map of Any is v){
				cfg: v;
			},
			Result:Err: local Function of Void(SpecError of JsonError is e){
			}
		]
		Assert:isTrue(cfg:has(key: 'name'));
		Assert:areEqualString('test_app', Json:getString(obj: cfg, key: 'name'));
		Assert:areEqualString('1.2.3', Json:getString(obj: cfg, key: 'version'));
		Assert:areEqualString('src/Main.spec', Json:getString(obj: cfg, key: 'source'));
		Assert:areEqualString('bin/test_app', Json:getString(obj: cfg, key: 'output'));
		local Array is sdirs: Json:getArray(obj: cfg, key: 'sourceDirs');
		Assert:areEqualInt(2, sdirs:length());
		Assert:areEqualString('src', Json:getStringAt(arr: sdirs, index: 0));
		Assert:areEqualString('lib', Json:getStringAt(arr: sdirs, index: 1));
	}

	local Function is removeTree(String is root){
		if { root == '' || !Dir:isDir(path: root) } then { return; }
		local Array of String is stack: Array([root]);
		local Array of String is dirs: Array();
		while { stack:length() > 0 } {
			local String is cur: stack:pop();
			dirs:add(item: cur);
			local Array of String is entries: Dir:dirList(path: cur);
			each entries { (String is name)
				if { name != '.' && name != '..' } then {
					local String is full: "{{cur}}/{{name}}";
					if { Dir:isDir(path: full) } then {
						stack:add(item: full);
					} else {
						fileRemove(path: full);
					}
				}
			}
		}
		local Int is i: dirs:length() - 1;
		while { i >= 0 } {
			Dir:removeDir(path: dirs:get(index: i));
			i: i - 1;
		}
	}

	Function is testBuildAndCleanLifecycle(){
		local String is root: :resolveRoot();
		local String is stdlibDir: "{{root}}/stdlib/src";
		local String is compilerDir: "{{root}}/compiler/src";
		local String is tmpDir: "{{Uri:systemTempDir()}}/sb_lifecycle_{{Process:getPid()}}";
		makeDirAll(path: tmpDir);
		local String is appSrcFile: "{{tmpDir}}/sb_app.spec";
		local String is manifestFile: "{{tmpDir}}/sb_manifest.json";
		local String is outBin: "{{tmpDir}}/sb_app_bin{{Uri:exeSuffix()}}";
		local String is outBinNoExt: "{{tmpDir}}/sb_app_bin";

		local String is appSrc: "Class is SbApp{\n\treplace [[String]] is using: [\n\t\t['base', 'sys', as Output()]\n\t];\n\treplace Function is init(){\n\t\tline('SB_APP_OK');\n\t}\n}\n";
		fileWrite(path: appSrcFile, content: appSrc);
		fileWrite(path: "{{tmpDir}}/icon.svg", content: '<svg viewBox="0 0 16 16"></svg>');

		local String is manifest: '{"name": "sb_app", "displayName": "SB App", "version": "0.1.0", "description": "Test App", "icon": "icon.svg", "plugins": ["specobj", "specstruct"], "source": "sb_app.spec", "sourceDirs": [".", "' . stdlibDir . '", "' . compilerDir . '"], "output": "sb_app_bin"}';
		fileWrite(path: manifestFile, content: manifest);

		if { fileExists(path: outBin) } then {
			fileRemove(path: outBin);
		}
		if { fileExists(path: outBinNoExt) } then {
			fileRemove(path: outBinNoExt);
		}

		local String is sbBin: :resolveSpecBuild(root: root);
		local Int is buildCode: Process:execute(command: sbBin, args: Array([manifestFile]));
		Assert:areEqualInt(0, buildCode);
		Assert:isTrue(fileExists(path: outBin));

		local Bundle is outBundle: (autoLoad: false);
		Assert:isTrue(outBundle:loadFromFile(path: outBin));
		local String is cfgText: outBundle:readText(path: '.specbuild/config.json', default: '');
		Assert:isTrue(cfgText:contains(needle: '"displayName":"SB App"') || cfgText:contains(needle: '"displayName": "SB App"'));
		Assert:isTrue(cfgText:contains(needle: '"buildTimestamp"'));
		local Map of Any is cfgObj: Json:parse(text: cfgText) as Map of Any;
		Assert:isTrue(Json:getInt(obj: cfgObj, key: 'buildTimestamp', default: 0) > 1700000000);
		Assert:areEqualString('<svg viewBox="0 0 16 16"></svg>', outBundle:readText(path: '.specbuild/app-icon.svg', default: ''));

		local Int is runCode: Process:execute(command: outBin, args: Array());
		Assert:areEqualInt(0, runCode);

		local Int is cleanCode: Process:execute(command: sbBin, args: Array([manifestFile, 'clean']));
		Assert:areEqualInt(0, cleanCode);
		Assert:isFalse(fileExists(path: outBin));

		removeTree(root: tmpDir);
	}

	Function is testCustomCompilerPluginBuild(){
		local String is root: :resolveRoot();
		local String is tmpDir: "{{Uri:systemTempDir()}}/sb_plugin_test_{{Process:getPid()}}";
		local String is plDir: "{{tmpDir}}/recplugin";
		local String is plSrcDir: "{{plDir}}/src/demo/plugin";
		makeDirAll(path: plSrcDir);

		local String is plSrc: '''
Class of ICompilerPlugin is RecordPlugin{
	replace [String] is namespace: ['demo', 'plugin'];

	merge [[String]] is using: [
		['base', 'compiler', 'ast', [ClassInfo, Member, MemberKind]],
		['base', 'compiler', 'plugin', [ICompilerPlugin, PluginCheckContext]]
	];

	replace Function of String is pluginName(){ return 'record'; }
	replace Function of [String] is declarationHeaders(){ return ['Record']; }
	replace Function of [String] is enumHeaders(){ return []; }
	replace Function of [String] is valueTypeHeaders(){ return []; }
	replace Function of String is listType(){ return ''; }
	replace Function of String is tableType(){ return ''; }
	replace Function of String is implicitParentFor(String is declKind){ return ''; }
	replace Function of [String] is implicitRootClasses(){ return []; }
	replace Function of ClassInfo is onDesugarEnum(ClassInfo is cls, String is backingType){ return cls; }

	replace Function is onCheckClass(ClassInfo is cls, PluginCheckContext is ctx){
		if { cls:declKind != 'Record' } then { return; }
		times cls:members:length() { (Int is mi)
			local Member is m: cls:members:get(index: mi);
			if { m:kind == MemberKind:METHOD } then {
				ctx:addError(line: m:line, msg: "Record '{{cls:name}}' cannot declare method '{{m:name}}'.");
			}
		}
	}

	replace Function is onCheckInstantiate(ClassInfo is cls, String is site, PluginCheckContext is ctx){}
}
''';
		fileWrite(path: "{{plSrcDir}}/RecordPlugin.spec", content: plSrc);
		fileWrite(path: "{{plDir}}/recplugin.json", content: '{"name":"recplugin","pluginClass":"demo:plugin:RecordPlugin","sourceDirs":["src"]}');

		local String is okAppSrc: '''
Record is DemoUser{
	String is label: 'Ada';
}

Class is DemoRecordApp{
	replace Function is init(){
		local DemoUser is u: (label: 'Spec');
	}
}
''';
		local String is okAppPath: "{{tmpDir}}/DemoRecordApp.spec";
		local String is okManifest: "{{tmpDir}}/ok.json";
		local String is okOut: "{{tmpDir}}/demo_rec_ok{{Uri:exeSuffix()}}";
		fileWrite(path: okAppPath, content: okAppSrc);
		fileWrite(path: okManifest, content: '{"name":"demo_rec_ok","source":"DemoRecordApp.spec","output":"demo_rec_ok","includeDefaultPlugins":true,"plugins":["specobj","specstruct","recplugin"]}');

		local String is sbBin: :resolveSpecBuild(root: root);
		local Int is okCode: Process:execute(command: sbBin, args: Array([okManifest]));
		Assert:areEqualInt(0, okCode);
		Assert:isTrue(fileExists(path: okOut));
		Assert:areEqualInt(0, Process:execute(command: okOut, args: Array()));

		local String is badAppSrc: '''
Record is BadDemoUser{
	String is label: 'Ada';
	Function is mutate(){}
}
Class is BadDemoApp{ replace Function is init(){} }
''';
		local String is badAppPath: "{{tmpDir}}/BadDemoApp.spec";
		local String is badManifest: "{{tmpDir}}/bad.json";
		fileWrite(path: badAppPath, content: badAppSrc);
		fileWrite(path: badManifest, content: '{"name":"demo_rec_bad","source":"BadDemoApp.spec","output":"demo_rec_bad","includeDefaultPlugins":true,"plugins":["specobj","specstruct","recplugin"]}');

		local Int is badCode: Process:execute(command: sbBin, args: Array([badManifest]));
		Assert:isTrue(badCode != 0);
		removeTree(root: tmpDir);
	}

	Function is testDeclarativeSpecBindStep(){
		local String is root: :resolveRoot();
		local String is tmpDir: "{{Uri:systemTempDir()}}/sb_bind_test_{{Process:getPid()}}";
		Dir:makeDirAll(path: "{{tmpDir}}/inc");
		Dir:makeDirAll(path: "{{tmpDir}}/src");

		fileWrite(path: "{{tmpDir}}/inc/demo_bind.h", content: "typedef struct { int a; long long b; } DemoBindStruct;\n#define DEMO_MAGIC 777\n");
		fileWrite(path: "{{tmpDir}}/bindings.json", content: '{"headers":["demo_bind.h"],"defines":[],"enums":["DEMO_MAGIC"],"sizes":["DemoBindStruct"],"structs":{"DemoBindStruct":["a","b"]},"functions":[]}');
		fileWrite(path: "{{tmpDir}}/DemoAbi.spec.tpl", content: '''
Class is DemoAbi{
	replace [String] is namespace: ['demo', 'bind'];
	{{ENUM_CONSTANTS}}
	{{STRUCT_LAYOUTS}}
}
''');
		fileWrite(path: "{{tmpDir}}/src/DemoBindApp.spec", content: '''
Class is DemoBindApp{
	merge [[String]] is using: [
		['demo', 'bind', DemoAbi],
		['base', 'sys', as Process()]
	];
	replace Function is init(){
		if { DemoAbi:DEMO_MAGIC != 777 || DemoAbi:SIZE_DEMOBINDSTRUCT < 16 || DemoAbi:OFF_DEMOBINDSTRUCT_B != 8 } then {
			Process:exit(status: 2);
		}
	}
}
''');
		local String is stdlibPath: "{{root}}/stdlib/src";
		local String is manifestPath: "{{tmpDir}}/demobind.json";
		local String is outBin: "{{tmpDir}}/demobind{{Uri:exeSuffix()}}";
		fileWrite(path: manifestPath, content: '{"name":"demobind","plugins":["specobj","specstruct"],"source":"src/DemoBindApp.spec","sourceDirs":["src","' . stdlibPath . '"],"output":"demobind","bindings":[{"spec":"bindings.json","template":"DemoAbi.spec.tpl","output":"demo/bind/DemoAbi.spec","includeDirs":["inc"]}]}');

		local String is sbBin: :resolveSpecBuild(root: root);
		# First build generates via specbind into build-cache -s dir; second build hits cache.
		Assert:areEqualInt(0, Process:execute(command: sbBin, args: Array([manifestPath])));
		Assert:isTrue(fileExists(path: outBin));
		Assert:areEqualInt(0, Process:execute(command: outBin, args: Array()));
		Assert:areEqualInt(0, Process:execute(command: sbBin, args: Array([manifestPath])));
		removeTree(root: tmpDir);
	}
}
