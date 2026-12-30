#! Package base:tooling:init
#! Reusable Spec project scaffolder creating manifests, source files, and starter unit tests.

Class is ProjectScaffolder{
	replace [String] is namespace: ['base', 'tooling', 'init'];

	merge [[String]] is using: [
		['base', 'data', [as Json(), ToolchainConfig]],
		['base', 'struct', [Array, Map]],
		['base', 'sys', as Dir()],
		['base', 'sys', as File()],
		['base', 'sys', as Path()],
		['base', 'sys', as Process()],
		['base', 'sys', as Uri()],
		['base', 'tooling', 'init', [ScaffoldCheck, ScaffoldResult]]
	];

	local Function of String is joinPath(String is baseDir, String is relPath){
		if { baseDir == '' || baseDir == '.' } then {
			return Uri:fromFilePath(filePath: relPath):toFilePath();
		}
		local Uri is baseUri: Uri:fromFilePath(filePath: "{{baseDir}}/dummy");
		return baseUri:resolve(relativePath: relPath):toFilePath();
	}

	local Function of String is extractProjectName(String is path){
		local String is norm: Uri:fromFilePath(filePath: path):toFilePath();
		local Int is len: norm:length();
		while { len > 1 && (norm:substring(start: len - 1, end: len) == '/' || norm:substring(start: len - 1, end: len) == '\\') } {
			norm: norm:substring(start: 0, end: len - 1);
			len: norm:length();
		}
		local Int is lastSlash: -1;
		times len { (Int is i)
			local String is ch: norm:substring(start: i, end: i + 1);
			if { ch == '/' || ch == '\\' } then { lastSlash: i; }
		}
		if { lastSlash >= 0 && lastSlash + 1 < len } then {
			return norm:substring(start: lastSlash + 1, end: len);
		}
		return norm;
	}

	local Function of String is sanitizeIdent(String is raw, Boolean is isPascal){
		local String is out: '';
		local Boolean is capNext: isPascal;
		times raw:length() { (Int is i)
			local String is ch: raw:substring(start: i, end: i + 1);
			local Int is code: raw:byteAt(index: i, default: 0);
			local Boolean is isLower: code >= 97 && code <= 122;
			local Boolean is isUpper: code >= 65 && code <= 90;
			local Boolean is isDigit: code >= 48 && code <= 57;
			if { isLower || isUpper || isDigit } then {
				if { out == '' && isDigit } then { out: 'p'; }
				match [
					{ capNext && isLower }: { out: "{{out}}{{String:fromCodePoint(code: code - 32)}}"; },
					{ !capNext && isUpper && !isPascal }: { out: "{{out}}{{String:fromCodePoint(code: code + 32)}}"; },
					else: { out: "{{out}}{{ch}}"; }
				]
				capNext: false;
			} else {
				capNext: true;
			}
		}
		if { out == '' } then { return if { isPascal } then { 'App' } else { 'app' }; }
		return out;
	}

	local Function of Boolean is ensureDir(String is dirPath){
		if { dirPath == '' || dirPath == '.' } then { return true; }
		return Dir:makeDirAll(path: dirPath);
	}

	local Function of Boolean is writeTracked(String is path, String is content, ScaffoldResult is res){
		local Boolean is ok: File:fileWriteResult(path: path, content: content):isOk();
		if { ok } then {
			res:createdFiles:add(item: path);
			return true;
		}
		res:errorMessage: "Failed to write '{{path}}'";
		return false;
	}

	local Function of String is buildManifest(
		String is projectName,
		String is entrySource,
		String is outputBin,
		Array of String is sourceDirs,
		Boolean is includeIcon: false
	){
		local Map of Any is manifest: Map();
		manifest['name']: projectName;
		manifest['version']: '0.1.0';
		manifest['plugins']: Array(['specobj', 'specstruct']);
		manifest['source']: entrySource;
		manifest['sourceDirs']: sourceDirs;
		manifest['output']: outputBin;
		if { includeIcon } then {
			manifest['icon']: 'resources/icons/app-icon.svg';
			local Map of Any is bundleEntry: Map();
			bundleEntry['src']: 'resources';
			bundleEntry['dest']: 'resources';
			manifest['bundled']: Array([bundleEntry]);
		}

		local Map of Any is tests: Map();
		tests['dirs']: Array(['tests']);
		tests['runner']: 'specunit';
		manifest['tests']: tests;
		return "{{Json:format(value: manifest)}}\n";
	}

	local Function of String is buildCliJson(String is projectName, Boolean is includeNameOpt){
		local String is s: "{\n  \"name\": \"{{projectName}}\",\n  \"version\": \"0.1.0\",\n";
		s: "{{s}}  \"usage\": \"{{projectName}} [options]\",\n";
		s: "{{s}}  \"options\": [\n";
		if { includeNameOpt } then {
			s: "{{s}}    {\n      \"short\": \"n\",\n      \"long\": \"name\",\n      \"type\": \"string\",\n      \"default\": \"World\",\n      \"arg\": \"name\",\n      \"description\": \"Name to greet\"\n    },\n";
		}
		s: "{{s}}    {\n      \"short\": \"h\",\n      \"long\": \"help\",\n      \"type\": \"bool\",\n      \"description\": \"Show this help message\"\n    }\n";
		s: "{{s}}  ]\n}\n";
		return s;
	}

	local Function of String is buildAppIconSvg(){
		return "<svg xmlns=\"http://www.w3.org/2000/svg\" viewBox=\"0 0 64 64\" width=\"64\" height=\"64\">\n  <rect x=\"4\" y=\"4\" width=\"56\" height=\"56\" rx=\"14\" fill=\"#2563eb\"/>\n  <path d=\"M22 22h20v8H30v4h12v12H22v-8h12v-4H22z\" fill=\"#ffffff\"/>\n</svg>\n";
	}

	local Function of String is buildGitignore(){
		return "bin/\n.spec_cache/\n*.c\n*.o\n";
	}

	local Function of String is buildMainSpec(String is projectName, String is pkgName){
		local String is s: "#! {{projectName}} — Spec Application\n\n";
		s: "{{s}}Class is Main{\n";
		s: "{{s}}\treplace [String] is namespace: ['{{pkgName}}'];\n\n";
		s: "{{s}}\treplace [[String]] is using: [\n";
		s: "{{s}}\t\t['base', 'cli', Cli],\n";
		s: "{{s}}\t\t['base', 'sys', as Output()],\n";
		s: "{{s}}\t\t['base', 'struct', Map]\n";
		s: "{{s}}\t];\n\n";
		s: "{{s}}\treplace Function is init(Map of String is args){\n";
		s: "{{s}}\t\tlocal Cli is cli: Cli():parseOrExit();\n";
		s: "{{s}}\t\tlocal String is name: cli:getString(name: 'name');\n";
		s: "{{s}}\t\tOutput:line(text: \"Hello, \" . name . \" from {{projectName}}!\");\n";
		s: "{{s}}\t}\n";
		s: "{{s}}}\n";
		return s;
	}

	local Function of String is buildLibSpec(String is projectName, String is pkgName, String is className){
		local String is s: "#! {{projectName}} — Spec Library\n\n";
		s: "{{s}}Class is {{className}}{\n";
		s: "{{s}}\treplace [String] is namespace: ['{{pkgName}}'];\n\n";
		s: "{{s}}\tFunction of String is version(){\n";
		s: "{{s}}\t\treturn '0.1.0';\n";
		s: "{{s}}\t}\n\n";
		s: "{{s}}\tFunction of String is greet(String is name){\n";
		s: "{{s}}\t\treturn \"Hello, \" . name . \"!\";\n";
		s: "{{s}}\t}\n";
		s: "{{s}}}\n";
		return s;
	}

	local Function of String is buildAppTestSpec(String is projectName, String is pkgName){
		local String is s: "#! specunit: suite\n";
		s: "{{s}}#! Starter unit tests for {{projectName}}.\n\n";
		s: "{{s}}Class of SpecUnitTest is MainTest{\n";
		s: "{{s}}\treplace [String] is namespace: ['{{pkgName}}', 'tests'];\n\n";
		s: "{{s}}\tmerge [[String]] is using: [\n";
		s: "{{s}}\t\t['specunit', [SpecUnitTest, TestScope, as Assert()]]\n";
		s: "{{s}}\t];\n\n";
		s: "{{s}}\treplace [Str] is testGroup: ['{{pkgName}}'];\n";
		s: "{{s}}\treplace TestScope is testScope: TestScope:SURFACE;\n\n";
		s: "{{s}}\tFunction is testSanity(){\n";
		s: "{{s}}\t\tAssert:isTrue(true);\n";
		s: "{{s}}\t\tAssert:areEqualInt(2, 1 + 1);\n";
		s: "{{s}}\t}\n";
		s: "{{s}}}\n";
		return s;
	}

	local Function of String is buildGuiInterfaceSpec(String is projectName, String is pkgName){
		local String is s: "#! Package {{pkgName}}:coordinator:interfaces\n";
		s: "{{s}}#! Capability contract driving [AppView] for {{projectName}}.\n\n";
		s: "{{s}}## Coordinator interface for [AppView].\n";
		s: "{{s}}Interface is IAppCoordinator{\n";
		s: "{{s}}\treplace [String] is namespace: ['{{pkgName}}', 'coordinator', 'interfaces'];\n\n";
		s: "{{s}}\tmerge [[String]] is using: [\n";
		s: "{{s}}\t\t['base', 'signal', TextEmitter]\n";
		s: "{{s}}\t];\n\n";
		s: "{{s}}\t## Emits the status greeting displayed in the window.\n";
		s: "{{s}}\tFunction of TextEmitter is statusText();\n\n";
		s: "{{s}}\t## Handles the primary action button.\n";
		s: "{{s}}\tFunction is onAction();\n";
		s: "{{s}}}\n";
		return s;
	}

	local Function of String is buildGuiCoordinatorSpec(String is projectName, String is pkgName){
		local String is s: "#! Package {{pkgName}}:coordinator\n";
		s: "{{s}}#! Coordinator managing state for {{projectName}}.\n\n";
		s: "{{s}}## Implementation of [IAppCoordinator].\n";
		s: "{{s}}Class of IAppCoordinator is AppCoordinator{\n";
		s: "{{s}}\treplace [String] is namespace: ['{{pkgName}}', 'coordinator'];\n\n";
		s: "{{s}}\tmerge [[String]] is using: [\n";
		s: "{{s}}\t\t['base', 'signal', TextEmitter],\n";
		s: "{{s}}\t\t['{{pkgName}}', 'coordinator', 'interfaces', IAppCoordinator]\n";
		s: "{{s}}\t];\n\n";
		s: "{{s}}\tlocal TextEmitter is statusEm: (initial: 'Ready');\n";
		s: "{{s}}\tlocal Int is clicks: 0;\n\n";
		s: "{{s}}\treplace Function of TextEmitter is statusText(){ return statusEm; }\n\n";
		s: "{{s}}\treplace Function is onAction(){\n";
		s: "{{s}}\t\tclicks: clicks + 1;\n";
		s: "{{s}}\t\tstatusEm:emit(value: \"Clicked \" . (clicks as String) . \" time(s)\");\n";
		s: "{{s}}\t}\n";
		s: "{{s}}}\n";
		return s;
	}

	local Function of String is buildGuiViewSpec(String is projectName, String is pkgName){
		local String is s: "#! Package {{pkgName}}:view\n";
		s: "{{s}}#! Pure declarative CIMV view for {{projectName}}.\n\n";
		s: "{{s}}## Root [SuitView] bound to [IAppCoordinator].\n";
		s: "{{s}}Class of SuitView is AppView{\n";
		s: "{{s}}\treplace [String] is namespace: ['{{pkgName}}', 'view'];\n\n";
		s: "{{s}}\tmerge [[String]] is using: [\n";
		s: "{{s}}\t\t['base', 'struct', Array],\n";
		s: "{{s}}\t\t['base', 'suit', 'layout', [Center, Column, Node]],\n";
		s: "{{s}}\t\t['base', 'stitch', [Button, Label, Panel, SuitView]],\n";
		s: "{{s}}\t\t['{{pkgName}}', 'coordinator', 'interfaces', IAppCoordinator]\n";
		s: "{{s}}\t];\n\n";
		s: "{{s}}\tIAppCoordinator is coord;\n\n";
		s: "{{s}}\t## Initializes [AppView] with [coord].\n";
		s: "{{s}}\treplace Function is init(IAppCoordinator is coord){\n";
		s: "{{s}}\t\t:coord: coord;\n";
		s: "{{s}}\t}\n\n";
		s: "{{s}}\treplace Function of Node is onCreate(){\n";
		s: "{{s}}\t\treturn Panel(\n";
		s: "{{s}}\t\t\tchild: Center(\n";
		s: "{{s}}\t\t\t\tchild: Column(\n";
		s: "{{s}}\t\t\t\t\tgapPt: 12.0,\n";
		s: "{{s}}\t\t\t\t\tchildren: Array([\n";
		s: "{{s}}\t\t\t\t\t\tLabel(text: coord:statusText()) as Node,\n";
		s: "{{s}}\t\t\t\t\t\tButton(label: 'Click Me', onClick: coord:onAction) as Node\n";
		s: "{{s}}\t\t\t\t\t])\n";
		s: "{{s}}\t\t\t\t)\n";
		s: "{{s}}\t\t\t)\n";
		s: "{{s}}\t\t);\n";
		s: "{{s}}\t}\n";
		s: "{{s}}}\n";
		return s;
	}

	local Function of String is buildGuiMainSpec(String is projectName, String is pkgName){
		local String is s: "#! Package {{pkgName}}\n";
		s: "{{s}}#! Composition root for {{projectName}}.\n\n";
		s: "{{s}}## Launches the {{projectName}} GUI window.\n";
		s: "{{s}}Class is Main{\n";
		s: "{{s}}\treplace [String] is namespace: ['{{pkgName}}'];\n\n";
		s: "{{s}}\treplace [[String]] is using: [\n";
		s: "{{s}}\t\t['base', 'cli', Cli],\n";
		s: "{{s}}\t\t['base', 'struct', Map],\n";
		s: "{{s}}\t\t['base', 'sys', Bundle],\n";
		s: "{{s}}\t\t['base', 'suit', SuitApp],\n";
		s: "{{s}}\t\t['{{pkgName}}', 'coordinator', AppCoordinator],\n";
		s: "{{s}}\t\t['{{pkgName}}', 'view', AppView]\n";
		s: "{{s}}\t];\n\n";
		s: "{{s}}\treplace Function is init(Map of String is args){\n";
		s: "{{s}}\t\tCli():parseOrExit();\n";
		s: "{{s}}\t\tlocal String is iconSvg: Bundle():readText(path: 'resources/icons/app-icon.svg', default: '');\n";
		s: "{{s}}\t\tlocal SuitApp is app: (width: 720, height: 480, title: '{{projectName}}', iconSvg: iconSvg, centerOnOpen: true);\n";
		s: "{{s}}\t\tlocal AppCoordinator is coord: ();\n";
		s: "{{s}}\t\tapp:setRootView(view: AppView(coord: coord));\n";
		s: "{{s}}\t\tapp:run();\n";
		s: "{{s}}\t}\n";
		s: "{{s}}}\n";
		return s;
	}

	local Function of String is buildGuiTestSpec(String is projectName, String is pkgName){
		local String is s: "#! specunit: suite\n";
		s: "{{s}}#! Starter unit tests for {{projectName}}.\n\n";
		s: "{{s}}Class of SpecUnitTest is MainTest{\n";
		s: "{{s}}\treplace [String] is namespace: ['{{pkgName}}', 'tests'];\n\n";
		s: "{{s}}\tmerge [[String]] is using: [\n";
		s: "{{s}}\t\t['specunit', [SpecUnitTest, TestScope, as Assert()]],\n";
		s: "{{s}}\t\t['{{pkgName}}', 'coordinator', AppCoordinator]\n";
		s: "{{s}}\t];\n\n";
		s: "{{s}}\treplace [Str] is testGroup: ['{{pkgName}}'];\n";
		s: "{{s}}\treplace TestScope is testScope: TestScope:SURFACE;\n\n";
		s: "{{s}}\tFunction is testCoordinatorAction(){\n";
		s: "{{s}}\t\tlocal AppCoordinator is coord: ();\n";
		s: "{{s}}\t\tAssert:areEqualString('Ready', coord:statusText():current());\n";
		s: "{{s}}\t\tcoord:onAction();\n";
		s: "{{s}}\t\tAssert:areEqualString('Clicked 1 time(s)', coord:statusText():current());\n";
		s: "{{s}}\t}\n";
		s: "{{s}}}\n";
		return s;
	}

	local Function of String is buildLibTestSpec(String is projectName, String is pkgName, String is className, String is testClass){
		local String is s: "#! specunit: suite\n";
		s: "{{s}}#! Starter unit tests for {{projectName}}.\n\n";
		s: "{{s}}Class of SpecUnitTest is {{testClass}}{\n";
		s: "{{s}}\treplace [String] is namespace: ['{{pkgName}}', 'tests'];\n\n";
		s: "{{s}}\tmerge [[String]] is using: [\n";
		s: "{{s}}\t\t['specunit', [SpecUnitTest, TestScope, as Assert()]],\n";
		s: "{{s}}\t\t['{{pkgName}}', {{className}}]\n";
		s: "{{s}}\t];\n\n";
		s: "{{s}}\treplace [Str] is testGroup: ['{{pkgName}}'];\n";
		s: "{{s}}\treplace TestScope is testScope: TestScope:SURFACE;\n\n";
		s: "{{s}}\tFunction is testLibrary(){\n";
		s: "{{s}}\t\tlocal {{className}} is lib: {{className}}();\n";
		s: "{{s}}\t\tAssert:areEqualString('0.1.0', lib:version());\n";
		s: "{{s}}\t\tAssert:areEqualString('Hello, Spec!', lib:greet(name: 'Spec'));\n";
		s: "{{s}}\t}\n";
		s: "{{s}}}\n";
		return s;
	}

	local Function of Array of String is expectedSpecPaths(
		String is targetPath,
		String is projectName,
		String is pascalName,
		Boolean is isLib,
		Boolean is isGui
	){
		local Array of String is out: Array([
			joinPath(baseDir: targetPath, relPath: "{{projectName}}.json"),
			joinPath(baseDir: targetPath, relPath: 'specbuild.json')
		]);
		local String is srcDir: joinPath(baseDir: targetPath, relPath: 'src');
		local String is testsDir: joinPath(baseDir: targetPath, relPath: 'tests');
		if { isLib } then {
			out:add(item: joinPath(baseDir: srcDir, relPath: "{{pascalName}}.spec"));
			out:add(item: joinPath(baseDir: testsDir, relPath: "{{pascalName}}Test.spec"));
		} else if { isGui } then {
			out:add(item: joinPath(baseDir: srcDir, relPath: 'Main.spec'));
			out:add(item: joinPath(baseDir: srcDir, relPath: 'coordinator/interfaces/IAppCoordinator.spec'));
			out:add(item: joinPath(baseDir: srcDir, relPath: 'coordinator/AppCoordinator.spec'));
			out:add(item: joinPath(baseDir: srcDir, relPath: 'view/AppView.spec'));
			out:add(item: joinPath(baseDir: testsDir, relPath: 'MainTest.spec'));
		} else {
			out:add(item: joinPath(baseDir: srcDir, relPath: 'Main.spec'));
			out:add(item: joinPath(baseDir: testsDir, relPath: 'MainTest.spec'));
		}
		return out;
	}

	## Inspects [targetPath] for existing Spec project conflicts and directory state.
	Function of ScaffoldCheck is checkTarget(
		String is targetPath,
		Boolean is isLib: false,
		Boolean is isGui: false,
		Boolean is force: false
	){
		local ScaffoldCheck is chk: ();
		local String is projectName: extractProjectName(path: targetPath);
		if { projectName == '' || projectName == '.' } then { projectName: 'spec_project'; }
		local String is pascalName: sanitizeIdent(raw: projectName, isPascal: true);

		chk:dirExists: Dir:isDir(path: targetPath);
		if { chk:dirExists } then {
			local Array of String is entries: Dir:dirList(path: targetPath);
			each entries { (String is entry)
				if { entry != '.' && entry != '..' } then { chk:dirNotEmpty: true; }
			}
			if { !force } then {
				local Array of String is specPaths: expectedSpecPaths(
					targetPath: targetPath, projectName: projectName, pascalName: pascalName, isLib: isLib, isGui: isGui
				);
				local String is conflict: '';
				each specPaths { (String is sp)
					if { conflict == '' && File:fileExists(path: sp) } then { conflict: sp; }
				}
				if { conflict != '' } then {
					chk:errorMessage: "Spec project file '{{conflict}}' already exists. Pass --force to overwrite.";
					return chk;
				}
			}
		}
		chk:ok: true;
		return chk;
	}

	local Function of Boolean is installAgenticDocs(String is targetPath, ScaffoldResult is res){
		local String is agenticDir: ToolchainConfig:resolveAgenticDir();
		if { agenticDir == '' && ToolchainConfig:isAgenticDir(dir: '.') } then { agenticDir: '.'; }
		if { agenticDir == '' } then {
			res:errorMessage: "Could not locate Spec agentic reference documents. Run 'specinit install' or set SPEC_HOME.";
			return false;
		}
		local String is stdDir: ToolchainConfig:resolveStdlibDir(projectDir: targetPath);
		if { stdDir == '' && ToolchainConfig:isStdlibDir(dir: 'stdlib/src') } then { stdDir: 'stdlib/src'; }

		local String is docsDir: joinPath(baseDir: targetPath, relPath: 'docs');
		local String is skillDir: joinPath(baseDir: targetPath, relPath: '.agents/skills/spec-arch-review');
		if { !ensureDir(dirPath: docsDir) || !ensureDir(dirPath: skillDir) } then {
			res:errorMessage: "Could not create agentic directories under '{{targetPath}}'";
			return false;
		}

		local Array of String is rootDocs: Array([
			'KNOWLEDGE-SPEC.md', 'KNOWLEDGE-SPECDEV.md',
			'ARCHITECTURE-SPEC.md', 'SPEC-DEBUGGING.md'
		]);
		each rootDocs { (String is docName)
			local String is srcDoc: Path:join(a: agenticDir, b: docName);
			if { File:fileExists(path: srcDoc) } then {
				local String is body: File:fileReadResult(path: srcDoc):unwrapOr(default: '');
				if { !writeTracked(path: joinPath(baseDir: targetPath, relPath: docName), content: body, res: res) } then {
					return false;
				}
			}
		}

		local String is styleSrc: Path:join(a: agenticDir, b: 'docs/STYLE-GUIDE.md');
		if { File:fileExists(path: styleSrc) } then {
			local String is styleBody: File:fileReadResult(path: styleSrc):unwrapOr(default: '');
			if { !writeTracked(path: joinPath(baseDir: docsDir, relPath: 'STYLE-GUIDE.md'), content: styleBody, res: res) } then {
				return false;
			}
		}

		local String is skillSrc: Path:join(a: agenticDir, b: '.agents/skills/spec-arch-review/SKILL.md');
		if { File:fileExists(path: skillSrc) } then {
			local String is skillBody: File:fileReadResult(path: skillSrc):unwrapOr(default: '');
			if { !writeTracked(path: joinPath(baseDir: skillDir, relPath: 'SKILL.md'), content: skillBody, res: res) } then {
				return false;
			}
		}

		local String is hooksDir: joinPath(baseDir: targetPath, relPath: '.agents/hooks');
		if { !ensureDir(dirPath: hooksDir) } then {
			res:errorMessage: "Could not create agentic hooks directory under '{{targetPath}}'";
			return false;
		}
		local String is hooksJsonSrc: Path:join(a: agenticDir, b: '.agents/hooks.json');
		if { File:fileExists(path: hooksJsonSrc) } then {
			local String is hjRaw: File:fileReadResult(path: hooksJsonSrc):unwrapOr(default: '');
			local String is hjBody: hjRaw:replaceAll(
				search: 'if [ -x ../bin/spechook ]; then exec ../bin/spechook;',
				replacement: 'if command -v spechook >/dev/null 2>&1; then exec spechook;'
			);
			if { !writeTracked(path: joinPath(baseDir: targetPath, relPath: '.agents/hooks.json'), content: hjBody, res: res) } then {
				return false;
			}
		}
		local String is nudgeSrc: Path:join(a: agenticDir, b: '.agents/hooks/spec_review_nudge.sh');
		if { File:fileExists(path: nudgeSrc) } then {
			local String is nudgeBody: File:fileReadResult(path: nudgeSrc):unwrapOr(default: '');
			local String is nudgeDst: joinPath(baseDir: hooksDir, relPath: 'spec_review_nudge.sh');
			if { !writeTracked(path: nudgeDst, content: nudgeBody, res: res) } then {
				return false;
			}
			Process:execute(command: 'chmod', args: Array(['+x', nudgeDst]));
		}

		local String is agentsSrc: Path:join(a: agenticDir, b: 'AGENTS.md');
		local String is agentsRaw: File:fileReadResult(path: agentsSrc):unwrapOr(default: '');
		if { agentsRaw != '' } then {
			local String is agentsBody: agentsRaw:replaceAll(search: "\r\n", replacement: "\n");
			agentsBody: agentsBody:replaceAll(search: 'bin/speclint', replacement: 'speclint');
			agentsBody: agentsBody:replaceAll(search: 'bin/specunit', replacement: 'specunit');
			agentsBody: agentsBody:replaceAll(search: 'bin/specdbg', replacement: 'specdbg');
			if { stdDir != '' } then {
				local String is stdSection: "# AGENTS.md\n\n## Standard Library Location\n- Read Spec standard library sources (`base:*`) from: `{{stdDir}}`\n";
				agentsBody: agentsBody:replaceAll(search: "# AGENTS.md\n", replacement: stdSection);
			}
			if { !writeTracked(path: joinPath(baseDir: targetPath, relPath: 'AGENTS.md'), content: agentsBody, res: res) } then {
				return false;
			}
		}
		return true;
	}

	## Scaffolds a new Spec application, GUI app, library, or empty project at [targetPath] and returns a [ScaffoldResult].
	Function of ScaffoldResult is scaffold(
		String is targetPath,
		Boolean is isLib: false,
		Boolean is isGui: false,
		Boolean is isAgentic: false,
		Boolean is force: false,
		Boolean is isEmpty: false
	){
		local ScaffoldResult is res: ();
		res:targetPath: targetPath;
		res:modeLabel: if({ isEmpty }, { 'empty project' }, { if({ isLib }, { 'library' }, { if({ isGui }, { 'GUI application' }, { 'application' }) }) });

		local ScaffoldCheck is chk: checkTarget(targetPath: targetPath, isLib: isLib, isGui: isGui, force: force);
		if { !chk:ok } then {
			res:errorMessage: chk:errorMessage;
			return res;
		}

		local String is projectName: extractProjectName(path: targetPath);
		if { projectName == '' || projectName == '.' } then { projectName: 'spec_project'; }
		res:projectName: projectName;
		local String is pkgName: sanitizeIdent(raw: projectName, isPascal: false);
		local String is pascalName: sanitizeIdent(raw: projectName, isPascal: true);

		local String is manifestName: if({ projectName == 'cli' }, { 'specbuild.json' }, { "{{projectName}}.json" });
		local String is manifestPath: joinPath(baseDir: targetPath, relPath: manifestName);
		res:manifestPath: manifestPath;

		local String is srcDir: joinPath(baseDir: targetPath, relPath: 'src');
		local String is testsDir: joinPath(baseDir: targetPath, relPath: 'tests');
		if { !ensureDir(dirPath: targetPath) || !ensureDir(dirPath: srcDir) || !ensureDir(dirPath: testsDir) } then {
			res:errorMessage: "Could not create project directories under '{{targetPath}}'";
			return res;
		}

		local String is giPath: joinPath(baseDir: targetPath, relPath: '.gitignore');
		if { force || !File:fileExists(path: giPath) } then {
			if { !writeTracked(path: giPath, content: buildGitignore(), res: res) } then { return res; }
		}

		if { isEmpty } then {
			local String is manifestStr: buildManifest(
				projectName: projectName,
				entrySource: "src/{{pascalName}}.spec",
				outputBin: "bin/{{pkgName}}",
				sourceDirs: Array(['src'])
			);
			if { !writeTracked(path: manifestPath, content: manifestStr, res: res) } then { return res; }
		} else if { isLib } then {
			local String is libFile: "{{pascalName}}.spec";
			local String is testClass: "{{pascalName}}Test";
			local String is testFile: "{{testClass}}.spec";
			local String is manifestStr: buildManifest(
				projectName: projectName,
				entrySource: "tests/{{testFile}}",
				outputBin: "bin/{{pkgName}}_tests",
				sourceDirs: Array(['src', 'tests'])
			);
			if { !writeTracked(path: manifestPath, content: manifestStr, res: res) } then { return res; }
			local String is libStr: buildLibSpec(projectName: projectName, pkgName: pkgName, className: pascalName);
			if { !writeTracked(path: joinPath(baseDir: srcDir, relPath: libFile), content: libStr, res: res) } then { return res; }
			local String is testStr: buildLibTestSpec(projectName: projectName, pkgName: pkgName, className: pascalName, testClass: testClass);
			if { !writeTracked(path: joinPath(baseDir: testsDir, relPath: testFile), content: testStr, res: res) } then { return res; }
		} else if { isGui } then {
			local String is ifaceDir: joinPath(baseDir: srcDir, relPath: 'coordinator/interfaces');
			local String is coordDir: joinPath(baseDir: srcDir, relPath: 'coordinator');
			local String is viewDir: joinPath(baseDir: srcDir, relPath: 'view');
			local String is iconsDir: joinPath(baseDir: targetPath, relPath: 'resources/icons');
			if { !ensureDir(dirPath: ifaceDir) || !ensureDir(dirPath: coordDir) || !ensureDir(dirPath: viewDir) || !ensureDir(dirPath: iconsDir) } then {
				res:errorMessage: "Could not create GUI project directories under '{{targetPath}}'";
				return res;
			}
			local String is manifestStr: buildManifest(
				projectName: projectName,
				entrySource: 'src/Main.spec',
				outputBin: "bin/{{pkgName}}",
				sourceDirs: Array(['src']),
				includeIcon: true
			);
			if { !writeTracked(path: manifestPath, content: manifestStr, res: res) } then { return res; }
			local String is cliPath: joinPath(baseDir: targetPath, relPath: 'cli.json');
			if { !writeTracked(path: cliPath, content: buildCliJson(projectName: projectName, includeNameOpt: false), res: res) } then { return res; }
			local String is iconPath: joinPath(baseDir: iconsDir, relPath: 'app-icon.svg');
			if { !writeTracked(path: iconPath, content: buildAppIconSvg(), res: res) } then { return res; }
			local String is ifacePath: joinPath(baseDir: ifaceDir, relPath: 'IAppCoordinator.spec');
			local String is coordPath: joinPath(baseDir: coordDir, relPath: 'AppCoordinator.spec');
			local String is viewPath: joinPath(baseDir: viewDir, relPath: 'AppView.spec');
			local String is mainPath: joinPath(baseDir: srcDir, relPath: 'Main.spec');
			local String is testPath: joinPath(baseDir: testsDir, relPath: 'MainTest.spec');
			if { !writeTracked(path: ifacePath, content: buildGuiInterfaceSpec(projectName: projectName, pkgName: pkgName), res: res) } then { return res; }
			if { !writeTracked(path: coordPath, content: buildGuiCoordinatorSpec(projectName: projectName, pkgName: pkgName), res: res) } then { return res; }
			if { !writeTracked(path: viewPath, content: buildGuiViewSpec(projectName: projectName, pkgName: pkgName), res: res) } then { return res; }
			if { !writeTracked(path: mainPath, content: buildGuiMainSpec(projectName: projectName, pkgName: pkgName), res: res) } then { return res; }
			if { !writeTracked(path: testPath, content: buildGuiTestSpec(projectName: projectName, pkgName: pkgName), res: res) } then { return res; }
		} else {
			local String is manifestStr: buildManifest(
				projectName: projectName,
				entrySource: 'src/Main.spec',
				outputBin: "bin/{{pkgName}}",
				sourceDirs: Array(['src'])
			);
			if { !writeTracked(path: manifestPath, content: manifestStr, res: res) } then { return res; }
			local String is cliPath: joinPath(baseDir: targetPath, relPath: 'cli.json');
			if { !writeTracked(path: cliPath, content: buildCliJson(projectName: projectName, includeNameOpt: true), res: res) } then { return res; }
			local String is mainStr: buildMainSpec(projectName: projectName, pkgName: pkgName);
			if { !writeTracked(path: joinPath(baseDir: srcDir, relPath: 'Main.spec'), content: mainStr, res: res) } then {
				return res;
			}
			local String is appTestStr: buildAppTestSpec(projectName: projectName, pkgName: pkgName);
			if { !writeTracked(path: joinPath(baseDir: testsDir, relPath: 'MainTest.spec'), content: appTestStr, res: res) } then { return res; }
		}

		if { isAgentic } then {
			if { !installAgenticDocs(targetPath: targetPath, res: res) } then { return res; }
		}

		res:ok: true;
		return res;
	}
}
