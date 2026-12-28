#! Package specifide:util
#! Generates manifest JSON and starter source/test files for all 12 `specifide` project templates.

## Stateless generator for `specifide` starter project templates and `specbuild` manifests.
Class is ProjectTemplateGenerator{
	replace [String] is namespace: ['specifide', 'util'];

	merge [[String]] is using: [
		['base', 'data', [as Json(), JsonBool]],
		['base', 'struct', [Array, Map]],
		['specifide', 'model', [PlannedFile, ProjectTemplate, WizardConfig]],
		['specifide', 'util', IdeIcons]
	];

	## Returns all 12 [ProjectTemplate] variants in display order.
	held Function of Array of ProjectTemplate is allTemplates(){
		return Array([
			ProjectTemplate:EMPTY,
			ProjectTemplate:CIMV_BASE,
			ProjectTemplate:CLEO_TUI,
			ProjectTemplate:THEO_TUI,
			ProjectTemplate:SUIT_GUI,
			ProjectTemplate:SPEC_LIBRARY,
			ProjectTemplate:SYSTEM_SERVICE,
			ProjectTemplate:HEADLESS_UTILITY,
			ProjectTemplate:SERVICE_WITH_TUI,
			ProjectTemplate:SERVICE_WITH_GUI,
			ProjectTemplate:UTILITY_WITH_TUI,
			ProjectTemplate:UTILITY_WITH_GUI
		]);
	}

	## Returns the display title for [tmpl].
	held Function of String is templateTitle(ProjectTemplate is tmpl){
		local String is out: 'Default: CIMV Base';
		match tmpl when [
			ProjectTemplate:EMPTY: { out: 'Empty'; },
			ProjectTemplate:CIMV_BASE: { out: 'Default: CIMV Base'; },
			ProjectTemplate:CLEO_TUI: { out: 'Command Line Enhanced Output TUI (Cleo)'; },
			ProjectTemplate:THEO_TUI: { out: 'Text-Based Holistic Enhanced Output TUI (Theo)'; },
			ProjectTemplate:SUIT_GUI: { out: 'CIMV Desktop GUI (Suit)'; },
			ProjectTemplate:SPEC_LIBRARY: { out: 'Spec Library'; },
			ProjectTemplate:SYSTEM_SERVICE: { out: 'Spec-Based System Service'; },
			ProjectTemplate:HEADLESS_UTILITY: { out: 'Headless Utility'; },
			ProjectTemplate:SERVICE_WITH_TUI: { out: 'Service With TUI'; },
			ProjectTemplate:SERVICE_WITH_GUI: { out: 'Service With Desktop GUI'; },
			ProjectTemplate:UTILITY_WITH_TUI: { out: 'Utility With TUI'; },
			ProjectTemplate:UTILITY_WITH_GUI: { out: 'Utility With Desktop GUI'; }
		]
		return out;
	}

	## Returns a concise description of [tmpl].
	held Function of String is templateDescription(ProjectTemplate is tmpl){
		local String is out: '';
		match tmpl when [
			ProjectTemplate:EMPTY: { out: 'Minimal <projectname>.spec entry file with a single line() printing the project name.'; },
			ProjectTemplate:CIMV_BASE: { out: 'Clean CIMV console application with coordinator interface, view boundary, and unit tests.'; },
			ProjectTemplate:CLEO_TUI: { out: 'Terminal application rendering styled output using base:cli:cleo (Cleo:toolUi).'; },
			ProjectTemplate:THEO_TUI: { out: 'Interactive full-screen terminal UI built on base:theo with q/Ctrl+C exit and headless test.'; },
			ProjectTemplate:SUIT_GUI: { out: 'CIMV desktop GUI application built with base:suit, base:stitch, and SuitApp.'; },
			ProjectTemplate:SPEC_LIBRARY: { out: 'Reusable Spec library package with public class API and SpecUnit test suite.'; },
			ProjectTemplate:SYSTEM_SERVICE: { out: 'Starter Spec system service with explicit ServiceHost lifecycle coordinator and unit tests.'; },
			ProjectTemplate:HEADLESS_UTILITY: { out: 'CLI utility with cli.json option schema and unit tests.'; },
			ProjectTemplate:SERVICE_WITH_TUI: { out: 'System service lifecycle paired with an interactive Theo TUI frontend.'; },
			ProjectTemplate:SERVICE_WITH_GUI: { out: 'System service lifecycle paired with a CIMV Suit desktop GUI control window.'; },
			ProjectTemplate:UTILITY_WITH_TUI: { out: 'CLI utility (cli.json) paired with an interactive Theo TUI interface.'; },
			ProjectTemplate:UTILITY_WITH_GUI: { out: 'CLI utility (cli.json) paired with a CIMV Suit desktop GUI frontend.'; }
		]
		return out;
	}

	## Escapes backslashes and single quotes for embedding [raw] in a Spec single-quoted literal.
	held local Function of String is escapeSpecStr(String is raw){
		local String is out: '';
		times raw:length() { (Int is i)
			local String is ch: raw:substring(start: i, end: i + 1);
			if { ch == '\\' } then {
				out: "{{out}}\\\\";
			} else if { ch == '\'' } then {
				out: "{{out}}\\'";
			} else {
				out: "{{out}}{{ch}}";
			}
		}
		return out;
	}

	## Sanitizes [raw] into a Spec PascalCase or camelCase identifier.
	held Function of String is sanitizeIdent(String is raw, Boolean is isPascal){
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
		if { out == '' } then { return if({ isPascal }, { 'App' }, { 'app' }); }
		return out;
	}

	## Returns `true` if [tmpl] includes a Suit desktop GUI frontend.
	held Function of Boolean is usesGui(ProjectTemplate is tmpl){
		return tmpl == ProjectTemplate:SUIT_GUI
			|| tmpl == ProjectTemplate:SERVICE_WITH_GUI
			|| tmpl == ProjectTemplate:UTILITY_WITH_GUI;
	}

	## Returns `true` if [tmpl] includes a `cli.json` schema.
	held Function of Boolean is usesCliJson(ProjectTemplate is tmpl){
		return tmpl == ProjectTemplate:HEADLESS_UTILITY
			|| tmpl == ProjectTemplate:UTILITY_WITH_TUI
			|| tmpl == ProjectTemplate:UTILITY_WITH_GUI;
	}

	## Returns the relative entry `.spec` path for [cfg].
	held Function of String is entrySourceFor(WizardConfig is cfg){
		local String is pascalName: ProjectTemplateGenerator:sanitizeIdent(raw: cfg:projectName, isPascal: true);
		if { cfg:template == ProjectTemplate:EMPTY } then {
			return "src/{{pascalName}}.spec";
		}
		if { cfg:template == ProjectTemplate:SPEC_LIBRARY } then {
			return "tests/{{pascalName}}Test.spec";
		}
		return 'src/Main.spec';
	}

	## Builds the configured `specbuild` JSON manifest text for [cfg].
	held Function of String is buildManifestJson(WizardConfig is cfg){
		local String is name: cfg:projectName:trim();
		local String is pkgName: ProjectTemplateGenerator:sanitizeIdent(raw: name, isPascal: false);
		local Map of Any is m: Map();
		m['name']: name;
		m['version']: cfg:version:trim();
		if { cfg:description:trim() != '' } then { m['description']: cfg:description:trim(); }
		if { cfg:category:trim() != '' } then { m['category']: cfg:category:trim(); }
		m['source']: ProjectTemplateGenerator:entrySourceFor(cfg: cfg);

		local Array of String is srcDirs: Array(['src']);
		if { cfg:template == ProjectTemplate:SPEC_LIBRARY } then {
			srcDirs:add(item: 'tests');
		}
		local String is stdPath: cfg:effectiveStdlibPath();
		if { !cfg:useDefaultStdlib && stdPath != '' } then {
			srcDirs:add(item: stdPath);
		}
		m['sourceDirs']: srcDirs;

		if { cfg:template == ProjectTemplate:SPEC_LIBRARY } then {
			m['output']: "bin/{{pkgName}}_tests";
		} else {
			m['output']: "bin/{{pkgName}}";
		}

		if { cfg:physicalPixelDimensions } then {
			m['physicalPixelDimensions']: JsonBool(value: true);
		}

		local Array of String is libs: Array();
		if { cfg:enableStbImage } then { libs:add(item: 'stb_image'); }
		if { cfg:enableMiniaudio } then { libs:add(item: 'miniaudio'); }
		if { cfg:enableFfmpeg } then { libs:add(item: 'ffmpeg'); }
		if { libs:length() > 0 } then {
			m['libs']: libs;
		}

		if { cfg:compilerPath:trim() != '' } then { m['compiler']: cfg:compilerPath:trim(); }
		if { cfg:speclintPath:trim() != '' } then { m['linter']: cfg:speclintPath:trim(); }
		if { cfg:specunitPath:trim() != '' } then { m['specunit']: cfg:specunitPath:trim(); }
		if { cfg:useSpecSourceRepo && cfg:specSourcePath:trim() != '' } then {
			m['specSourcePath']: cfg:specSourcePath:trim();
		}

		if { ProjectTemplateGenerator:usesGui(tmpl: cfg:template) } then {
			m['icon']: 'resources/icons/app-icon.svg';
			local Map of Any is b: Map();
			b['src']: 'resources';
			b['dest']: 'resources';
			m['bundled']: Array([b]);
		}

		if { cfg:template != ProjectTemplate:EMPTY } then {
			local Map of Any is tests: Map();
			tests['dirs']: Array(['tests']);
			tests['runner']: 'specunit';
			m['tests']: tests;
		}
		return "{{Json:format(value: m)}}\n";
	}

	## Builds the `cli.json` option schema text for [name] and [version].
	held local Function of String is buildCliJson(String is name, String is version){
		local Map of Any is helpOpt: Map();
		helpOpt['short']: 'h';
		helpOpt['long']: 'help';
		helpOpt['type']: 'bool';
		helpOpt['description']: 'Show this help message';
		local Map of Any is cliMap: Map();
		cliMap['name']: name;
		cliMap['version']: version;
		cliMap['usage']: "{{name}} [options]";
		cliMap['options']: Array([helpOpt]);
		return "{{Json:format(value: cliMap)}}\n";
	}

	## Generates all template [PlannedFile]s (including manifest) for [cfg].
	held Function of Array of PlannedFile is generateFiles(WizardConfig is cfg){
		local Array of PlannedFile is files: Array();
		local String is name: cfg:projectName:trim();
		local String is escName: ProjectTemplateGenerator:escapeSpecStr(raw: name);
		local String is escVer: ProjectTemplateGenerator:escapeSpecStr(raw: cfg:version:trim());
		local String is pkgName: ProjectTemplateGenerator:sanitizeIdent(raw: name, isPascal: false);
		local String is pascalName: ProjectTemplateGenerator:sanitizeIdent(raw: name, isPascal: true);

		files:add(item: PlannedFile(relPath: cfg:manifestFileName(), content: ProjectTemplateGenerator:buildManifestJson(cfg: cfg)));

		if { ProjectTemplateGenerator:usesCliJson(tmpl: cfg:template) } then {
			files:add(item: PlannedFile(relPath: 'cli.json', content: ProjectTemplateGenerator:buildCliJson(name: name, version: cfg:version:trim())));
		}

		if { ProjectTemplateGenerator:usesGui(tmpl: cfg:template) } then {
			files:add(item: PlannedFile(relPath: 'resources/icons/app-icon.svg', content: IdeIcons:DEFAULT_APP_SVG));
		}

		match cfg:template when [
			ProjectTemplate:EMPTY: {
				files:add(item: PlannedFile(
					relPath: "src/{{pascalName}}.spec",
					content: "#! Package {{pkgName}}\n#! Minimal entry point for {{name}}.\n\n## Entry point class printing the project name.\nClass is {{pascalName}}{\n\treplace [String] is namespace: ['{{pkgName}}'];\n\n\tmerge [[String]] is using: [\n\t\t['base', 'sys', as Output()]\n\t];\n\n\treplace Function is init(){\n\t\tline('{{escName}}');\n\t}\n}\n"
				));
				return files;
			},
			ProjectTemplate:CIMV_BASE: {
				files:add(item: PlannedFile(
					relPath: 'src/coordinator/interfaces/IAppCoordinator.spec',
					content: "#! Package {{pkgName}}:coordinator:interfaces\n#! Coordinator contract for {{name}}.\n\n## Narrow coordinator interface consumed by views.\nInterface is IAppCoordinator{\n\treplace [String] is namespace: ['{{pkgName}}', 'coordinator', 'interfaces'];\n\n\t## Returns the greeting message for display.\n\tFunction of String is greeting();\n}\n"
				));
				files:add(item: PlannedFile(
					relPath: 'src/coordinator/AppCoordinator.spec',
					content: "#! Package {{pkgName}}:coordinator\n#! Default [IAppCoordinator] implementation for {{name}}.\n\n## Supplies application state and greeting text.\nClass of IAppCoordinator is AppCoordinator{\n\treplace [String] is namespace: ['{{pkgName}}', 'coordinator'];\n\n\tmerge [[String]] is using: [\n\t\t['{{pkgName}}', 'coordinator', 'interfaces', IAppCoordinator]\n\t];\n\n\treplace Function of String is greeting(){ 'Hello from {{escName}}!' }\n}\n"
				));
				files:add(item: PlannedFile(
					relPath: 'src/view/CliView.spec',
					content: "#! Package {{pkgName}}:view\n#! Pure console output boundary for {{name}}.\n\n## Writes rendered text to stdout.\nClass is CliView{\n\treplace [String] is namespace: ['{{pkgName}}', 'view'];\n\n\tmerge [[String]] is using: [\n\t\t['base', 'sys', as Output()]\n\t];\n\n\t## Prints [text] to stdout.\n\tFunction is render(String is text){\n\t\tline(text);\n\t}\n}\n"
				));
				files:add(item: PlannedFile(
					relPath: 'src/Main.spec',
					content: "#! Package {{pkgName}}\n#! Composition root wiring [AppCoordinator] and [CliView].\n\n## Entry point for {{name}}.\nClass is Main{\n\treplace [String] is namespace: ['{{pkgName}}'];\n\n\tmerge [[String]] is using: [\n\t\t['{{pkgName}}', 'coordinator', AppCoordinator],\n\t\t['{{pkgName}}', 'view', CliView]\n\t];\n\n\treplace Function is init(){\n\t\tlocal AppCoordinator is coord: ();\n\t\tCliView():render(text: coord:greeting());\n\t}\n}\n"
				));
				files:add(item: PlannedFile(
					relPath: 'tests/MainTest.spec',
					content: "#! specunit: suite\n\n## Unit tests for [AppCoordinator].\nClass of SpecUnitTest is MainTest{\n\treplace [String] is namespace: ['{{pkgName}}', 'tests'];\n\n\tmerge [[String]] is using: [\n\t\t['specunit', [SpecUnitTest, as Assert()]],\n\t\t['{{pkgName}}', 'coordinator', AppCoordinator]\n\t];\n\n\tFunction is testGreeting(){\n\t\tAssert:areEqualString('Hello from {{escName}}!', AppCoordinator():greeting());\n\t}\n}\n"
				));
				return files;
			},
			ProjectTemplate:CLEO_TUI: {
				files:add(item: PlannedFile(
					relPath: 'src/Main.spec',
					content: "#! Package {{pkgName}}\n#! Entry point rendering styled terminal output with Cleo.\n\n## Terminal application built with `base:cli:cleo`.\nClass is Main{\n\treplace [String] is namespace: ['{{pkgName}}'];\n\n\tmerge [[String]] is using: [\n\t\t['base', 'cli', 'cleo', [Cleo, CleoSection]]\n\t];\n\n\t## Builds the configured [Cleo] output surface.\n\theld Function of Cleo is buildSurface(){\n\t\tlocal Cleo is tui: Cleo:toolUi(title: '{{escName}}');\n\t\tlocal CleoSection is sec: tui:addSection(title: '{{escName}}');\n\t\tsec:addLine(text: '{{escName}}');\n\t\ttui\n\t}\n\n\treplace Function is init(){\n\t\tMain:buildSurface():render();\n\t}\n}\n"
				));
				files:add(item: PlannedFile(
					relPath: 'tests/MainTest.spec',
					content: "#! specunit: suite\n\n## Smoke tests for the Cleo output surface.\nClass of SpecUnitTest is MainTest{\n\treplace [String] is namespace: ['{{pkgName}}', 'tests'];\n\n\tmerge [[String]] is using: [\n\t\t['specunit', [SpecUnitTest, as Assert()]],\n\t\t['base', 'struct', Array],\n\t\t['{{pkgName}}', Main]\n\t];\n\n\tFunction is testRendersProjectName(){\n\t\tlocal Array of String is lines: Main:buildSurface():buildFrameLines();\n\t\tlocal String is joined: lines:join(separator: \"\\n\");\n\t\tAssert:isTrue(joined:contains(needle: '{{escName}}'));\n\t}\n}\n"
				));
				return files;
			},
			ProjectTemplate:THEO_TUI: {
				files:add(item: PlannedFile(
					relPath: 'src/view/MainFrame.spec',
					content: ProjectTemplateGenerator:buildTheoFrameSpec(pkgName: pkgName, className: 'MainFrame', title: name, message: "Welcome to {{name}} (Theo TUI)")
				));
				files:add(item: PlannedFile(
					relPath: 'src/Main.spec',
					content: "#! Package {{pkgName}}\n#! Entry point for the {{name}} Theo TUI application.\n\n## Composition root launching [MainFrame] inside [TheoApp].\nClass is Main{\n\treplace [String] is namespace: ['{{pkgName}}'];\n\n\tmerge [[String]] is using: [\n\t\t['base', 'theo', [TheoApp, TheoScreen]],\n\t\t['{{pkgName}}', 'view', MainFrame]\n\t];\n\n\treplace Function is init(){\n\t\tlocal TheoApp is app: ();\n\t\tapp:run(screen: TheoScreen(root: MainFrame(onQuit: app:quit)));\n\t}\n}\n"
				));
				files:add(item: PlannedFile(
					relPath: 'tests/MainTest.spec',
					content: ProjectTemplateGenerator:buildTheoTestSpec(pkgName: pkgName, frameClass: 'MainFrame')
				));
				return files;
			},
			ProjectTemplate:SPEC_LIBRARY: {
				files:add(item: PlannedFile(
					relPath: "src/{{pascalName}}.spec",
					content: "#! Package {{pkgName}}\n#! Public entry class for the {{name}} library.\n\n## Public API for {{name}}.\nClass is {{pascalName}}{\n\treplace [String] is namespace: ['{{pkgName}}'];\n\n\t## Returns the library version string.\n\tFunction of String is version(){ '{{escVer}}' }\n}\n"
				));
				files:add(item: PlannedFile(
					relPath: "tests/{{pascalName}}Test.spec",
					content: "#! specunit: suite\n\n## Unit tests for [{{pascalName}}].\nClass of SpecUnitTest is {{pascalName}}Test{\n\treplace [String] is namespace: ['{{pkgName}}', 'tests'];\n\n\tmerge [[String]] is using: [\n\t\t['specunit', [SpecUnitTest, as Assert()]],\n\t\t['{{pkgName}}', {{pascalName}}]\n\t];\n\n\tFunction is testVersion(){\n\t\tAssert:areEqualString('{{escVer}}', {{pascalName}}():version());\n\t}\n}\n"
				));
				return files;
			},
			else: {
				ProjectTemplateGenerator:appendCompositeTemplate(files: files, cfg: cfg, pkgName: pkgName, name: name, escName: escName);
				return files;
			}
		]
		return files;
	}

	## Appends GUI, Service, and Utility composite template files to [files].
	held local Function is appendCompositeTemplate(
		Array of PlannedFile is files,
		WizardConfig is cfg,
		String is pkgName,
		String is name,
		String is escName
	){
		local ProjectTemplate is t: cfg:template;
		if { ProjectTemplateGenerator:usesGui(tmpl: t) } then {
			files:add(item: PlannedFile(
				relPath: 'src/coordinator/interfaces/IAppCoordinator.spec',
				content: "#! Package {{pkgName}}:coordinator:interfaces\n#! Coordinator contract for {{name}}.\n\n## Narrow coordinator interface consumed by [AppView].\nInterface is IAppCoordinator{\n\treplace [String] is namespace: ['{{pkgName}}', 'coordinator', 'interfaces'];\n\n\tmerge [[String]] is using: [\n\t\t['base', 'signal', TextEmitter]\n\t];\n\n\t## Emits the status message displayed by the view.\n\tFunction of TextEmitter is statusText();\n}\n"
			));
			files:add(item: PlannedFile(
				relPath: 'src/coordinator/AppCoordinator.spec',
				content: "#! Package {{pkgName}}:coordinator\n#! Default [IAppCoordinator] implementation for {{name}}.\n\n## Manages reactive UI state for {{name}}.\nClass of IAppCoordinator is AppCoordinator{\n\treplace [String] is namespace: ['{{pkgName}}', 'coordinator'];\n\n\tmerge [[String]] is using: [\n\t\t['base', 'signal', TextEmitter],\n\t\t['{{pkgName}}', 'coordinator', 'interfaces', IAppCoordinator]\n\t];\n\n\tlocal TextEmitter is statusEm: (initial: 'Hello from {{escName}}!');\n\n\treplace Function of TextEmitter is statusText(){ statusEm }\n}\n"
			));
			files:add(item: PlannedFile(
				relPath: 'src/view/AppView.spec',
				content: "#! Package {{pkgName}}:view\n#! Pure CIMV [SuitView] bound to [IAppCoordinator].\n\n## Root desktop GUI view for {{name}}.\nClass of SuitView is AppView{\n\treplace [String] is namespace: ['{{pkgName}}', 'view'];\n\n\tmerge [[String]] is using: [\n\t\t['base', 'stitch', SuitView],\n\t\t['{{pkgName}}', 'coordinator', 'interfaces', IAppCoordinator]\n\t];\n\n\tIAppCoordinator is coord;\n\n\t## Initializes [AppView] with hoisted [coord].\n\treplace Function is init(IAppCoordinator is coord){\n\t\t:coord: coord;\n\t}\n\n\treplace Function of Node is onCreate(){\n\t\tPanel(\n\t\t\tchild: Center(\n\t\t\t\tchild: Label(text: coord:statusText())\n\t\t\t)\n\t\t)\n\t}\n}\n"
			));
			if { t == ProjectTemplate:SERVICE_WITH_GUI } then {
				files:add(item: PlannedFile(
					relPath: 'src/service/ServiceHost.spec',
					content: ProjectTemplateGenerator:buildServiceHostSpec(pkgName: pkgName, name: name)
				));
				files:add(item: PlannedFile(
					relPath: 'src/Main.spec',
					content: "#! Package {{pkgName}}\n#! Composition root wiring [ServiceHost], [AppCoordinator], and [AppView].\n\n## Entry point for the {{name}} desktop service app.\nClass is Main{\n\treplace [String] is namespace: ['{{pkgName}}'];\n\n\tmerge [[String]] is using: [\n\t\t['base', 'suit', SuitApp],\n\t\t['base', 'sys', Bundle],\n\t\t['{{pkgName}}', 'service', ServiceHost],\n\t\t['{{pkgName}}', 'coordinator', AppCoordinator],\n\t\t['{{pkgName}}', 'view', AppView]\n\t];\n\n\treplace Function is init(){\n\t\tlocal ServiceHost is host: ();\n\t\thost:start();\n\t\tlocal String is icon: Bundle(autoLoad: true):readText(path: 'resources/icons/app-icon.svg', default: '');\n\t\tSuitApp(title: '{{escName}} Service', iconSvg: icon, width: 640, height: 400):setRootView(view: AppView(coord: AppCoordinator())):run();\n\t\thost:stop();\n\t}\n}\n"
				));
			} else if { t == ProjectTemplate:UTILITY_WITH_GUI } then {
				files:add(item: PlannedFile(
					relPath: 'src/Main.spec',
					content: "#! Package {{pkgName}}\n#! Composition root parsing CLI flags and launching [AppView].\n\n## Entry point for the {{name}} desktop utility.\nClass is Main{\n\treplace [String] is namespace: ['{{pkgName}}'];\n\n\tmerge [[String]] is using: [\n\t\t['base', 'cli', Cli],\n\t\t['base', 'struct', Map],\n\t\t['base', 'suit', SuitApp],\n\t\t['base', 'sys', Bundle],\n\t\t['{{pkgName}}', 'coordinator', AppCoordinator],\n\t\t['{{pkgName}}', 'view', AppView]\n\t];\n\n\treplace Function is init(Map of String is args){\n\t\tCli():parseOrExit();\n\t\tlocal String is icon: Bundle(autoLoad: true):readText(path: 'resources/icons/app-icon.svg', default: '');\n\t\tSuitApp(title: '{{escName}}', iconSvg: icon, width: 640, height: 400):setRootView(view: AppView(coord: AppCoordinator())):run();\n\t}\n}\n"
				));
			} else {
				files:add(item: PlannedFile(
					relPath: 'src/Main.spec',
					content: "#! Package {{pkgName}}\n#! Composition root wiring [AppCoordinator] and [AppView].\n\n## Entry point for the {{name}} desktop GUI app.\nClass is Main{\n\treplace [String] is namespace: ['{{pkgName}}'];\n\n\tmerge [[String]] is using: [\n\t\t['base', 'suit', SuitApp],\n\t\t['base', 'sys', Bundle],\n\t\t['{{pkgName}}', 'coordinator', AppCoordinator],\n\t\t['{{pkgName}}', 'view', AppView]\n\t];\n\n\treplace Function is init(){\n\t\tlocal String is icon: Bundle(autoLoad: true):readText(path: 'resources/icons/app-icon.svg', default: '');\n\t\tSuitApp(title: '{{escName}}', iconSvg: icon, width: 640, height: 400):setRootView(view: AppView(coord: AppCoordinator())):run();\n\t}\n}\n"
				));
			}
			files:add(item: PlannedFile(
				relPath: 'tests/MainTest.spec',
				content: "#! specunit: suite\n\n## Unit tests for [AppCoordinator].\nClass of SpecUnitTest is MainTest{\n\treplace [String] is namespace: ['{{pkgName}}', 'tests'];\n\n\tmerge [[String]] is using: [\n\t\t['specunit', [SpecUnitTest, as Assert()]],\n\t\t['{{pkgName}}', 'coordinator', AppCoordinator]\n\t];\n\n\tFunction is testStatusText(){\n\t\tAssert:areEqualString('Hello from {{escName}}!', AppCoordinator():statusText():current());\n\t}\n}\n"
			));
			return;
		}

		if { t == ProjectTemplate:SYSTEM_SERVICE || t == ProjectTemplate:SERVICE_WITH_TUI } then {
			files:add(item: PlannedFile(
				relPath: 'src/service/ServiceHost.spec',
				content: ProjectTemplateGenerator:buildServiceHostSpec(pkgName: pkgName, name: name)
			));
			if { t == ProjectTemplate:SERVICE_WITH_TUI } then {
				files:add(item: PlannedFile(
					relPath: 'src/view/ServiceTuiFrame.spec',
					content: ProjectTemplateGenerator:buildTheoFrameSpec(pkgName: pkgName, className: 'ServiceTuiFrame', title: "{{name}} Service", message: "{{name}} service running")
				));
				files:add(item: PlannedFile(
					relPath: 'src/Main.spec',
					content: "#! Package {{pkgName}}\n#! Entry point for the {{name}} service with Theo TUI.\n\n## Composition root managing [ServiceHost] and [ServiceTuiFrame].\nClass is Main{\n\treplace [String] is namespace: ['{{pkgName}}'];\n\n\tmerge [[String]] is using: [\n\t\t['base', 'theo', [TheoApp, TheoScreen]],\n\t\t['{{pkgName}}', 'service', ServiceHost],\n\t\t['{{pkgName}}', 'view', ServiceTuiFrame]\n\t];\n\n\treplace Function is init(){\n\t\tlocal ServiceHost is host: ();\n\t\thost:start();\n\t\tlocal TheoApp is app: ();\n\t\tapp:run(screen: TheoScreen(root: ServiceTuiFrame(onQuit: app:quit)));\n\t\thost:stop();\n\t}\n}\n"
				));
				files:add(item: PlannedFile(
					relPath: 'tests/MainTest.spec',
					content: ProjectTemplateGenerator:buildTheoTestSpec(pkgName: pkgName, frameClass: 'ServiceTuiFrame')
				));
			} else {
				local String is statusLine: 'line("{{title}} service: {{host:statusText()}}");';
				files:add(item: PlannedFile(
					relPath: 'src/Main.spec',
					content: "#! Package {{pkgName}}\n#! Entry point for the {{name}} system service.\n\n## Composition root driving [ServiceHost].\nClass is Main{\n\treplace [String] is namespace: ['{{pkgName}}'];\n\n\tmerge [[String]] is using: [\n\t\t['base', 'sys', as Output()],\n\t\t['{{pkgName}}', 'service', ServiceHost]\n\t];\n\n\treplace Function is init(){\n\t\tlocal ServiceHost is host: ();\n\t\thost:start();\n\t\tlocal String is title: '{{escName}}';\n\t\t{{statusLine}}\n\t\thost:stop();\n\t}\n}\n"
				));
				files:add(item: PlannedFile(
					relPath: 'tests/MainTest.spec',
					content: "#! specunit: suite\n\n## Lifecycle tests for [ServiceHost].\nClass of SpecUnitTest is MainTest{\n\treplace [String] is namespace: ['{{pkgName}}', 'tests'];\n\n\tmerge [[String]] is using: [\n\t\t['specunit', [SpecUnitTest, as Assert()]],\n\t\t['{{pkgName}}', 'service', ServiceHost]\n\t];\n\n\tFunction is testServiceLifecycle(){\n\t\tlocal ServiceHost is host: ();\n\t\tAssert:isFalse(host:isRunning());\n\t\thost:start();\n\t\tAssert:isTrue(host:isRunning());\n\t\tAssert:areEqualString('Running', host:statusText());\n\t\thost:stop();\n\t\tAssert:isFalse(host:isRunning());\n\t\tAssert:areEqualString('Stopped', host:statusText());\n\t}\n}\n"
				));
			}
			return;
		}

		if { t == ProjectTemplate:UTILITY_WITH_TUI } then {
			files:add(item: PlannedFile(
				relPath: 'src/view/UtilityTuiFrame.spec',
				content: ProjectTemplateGenerator:buildTheoFrameSpec(pkgName: pkgName, className: 'UtilityTuiFrame', title: name, message: "Utility TUI ready ({{name}})")
			));
			files:add(item: PlannedFile(
				relPath: 'src/Main.spec',
				content: "#! Package {{pkgName}}\n#! Entry point parsing CLI flags and launching [UtilityTuiFrame].\n\n## Composition root for the {{name}} CLI + Theo TUI utility.\nClass is Main{\n\treplace [String] is namespace: ['{{pkgName}}'];\n\n\tmerge [[String]] is using: [\n\t\t['base', 'cli', Cli],\n\t\t['base', 'struct', Map],\n\t\t['base', 'theo', [TheoApp, TheoScreen]],\n\t\t['{{pkgName}}', 'view', UtilityTuiFrame]\n\t];\n\n\treplace Function is init(Map of String is args){\n\t\tCli():parseOrExit();\n\t\tlocal TheoApp is app: ();\n\t\tapp:run(screen: TheoScreen(root: UtilityTuiFrame(onQuit: app:quit)));\n\t}\n}\n"
			));
			files:add(item: PlannedFile(
				relPath: 'tests/MainTest.spec',
				content: ProjectTemplateGenerator:buildTheoTestSpec(pkgName: pkgName, frameClass: 'UtilityTuiFrame')
			));
		} else {
			files:add(item: PlannedFile(
				relPath: 'src/Main.spec',
				content: "#! Package {{pkgName}}\n#! Entry point for the {{name}} headless CLI utility.\n\n## CLI utility entry point.\nClass is Main{\n\treplace [String] is namespace: ['{{pkgName}}'];\n\n\tmerge [[String]] is using: [\n\t\t['base', 'cli', Cli],\n\t\t['base', 'struct', Map],\n\t\t['base', 'sys', as Output()]\n\t];\n\n\t## Returns the utility display name.\n\theld Function of String is appTitle(){ '{{escName}}' }\n\n\treplace Function is init(Map of String is args){\n\t\tCli():parseOrExit();\n\t\tline(Main:appTitle());\n\t}\n}\n"
			));
			files:add(item: PlannedFile(
				relPath: 'tests/MainTest.spec',
				content: "#! specunit: suite\n\n## Smoke tests for [Main].\nClass of SpecUnitTest is MainTest{\n\treplace [String] is namespace: ['{{pkgName}}', 'tests'];\n\n\tmerge [[String]] is using: [\n\t\t['specunit', [SpecUnitTest, as Assert()]],\n\t\t['{{pkgName}}', Main]\n\t];\n\n\tFunction is testAppTitle(){\n\t\tAssert:areEqualString('{{escName}}', Main:appTitle());\n\t}\n}\n"
			));
		}
	}

	## Builds the `ServiceHost` lifecycle class for service templates.
	held local Function of String is buildServiceHostSpec(String is pkgName, String is name){
		return "#! Package {{pkgName}}:service\n#! Lifecycle host for the {{name}} service.\n\n## Manages explicit start/stop state for the {{name}} service.\nClass is ServiceHost{\n\treplace [String] is namespace: ['{{pkgName}}', 'service'];\n\n\tBoolean is running: false;\n\n\t## Starts the service.\n\tFunction is start(){\n\t\trunning: true;\n\t}\n\n\t## Stops the service.\n\tFunction is stop(){\n\t\trunning: false;\n\t}\n\n\t## Returns `true` while the service is running.\n\tFunction of Boolean is isRunning(){ running }\n\n\t## Returns a human-readable status label.\n\tFunction of String is statusText(){\n\t\tif { running } then { 'Running' } else { 'Stopped' }\n\t}\n}\n";
	}

	## Builds a [Frame] subclass with `ui()` and `q`/`Ctrl+C` quit handling for Theo TUI templates.
	held Function of String is buildTheoFrameSpec(String is pkgName, String is className, String is title, String is message){
		local String is escTitle: ProjectTemplateGenerator:escapeSpecStr(raw: title);
		local String is escMsg: ProjectTemplateGenerator:escapeSpecStr(raw: message);
		return "#! Package {{pkgName}}:view\n#! Theo TUI root frame for {{title}}.\n\n## Root [Frame] rendering the main panel and handling quit keys.\nClass of Frame is {{className}}{\n\treplace [String] is namespace: ['{{pkgName}}', 'view'];\n\n\tmerge [[String]] is using: [\n\t\t['base', 'theo', [Frame, KeyEvent, Panel, TextLine, Widget]]\n\t];\n\n\tFunction() is onQuit: local Function(){};\n\n\t## Initializes [{{className}}] with an optional [onQuit] callback.\n\treplace Function is init(Function() is onQuit: local Function(){}){\n\t\t:onQuit: onQuit;\n\t}\n\n\treplace Function of Boolean is onKey(KeyEvent is event){\n\t\tif { event:isChar() && (event:key == 'q' || event:key == 'Q' || (event:ctrl && (event:key == 'c' || event:key == 'C'))) } then {\n\t\t\tonQuit();\n\t\t\treturn true;\n\t\t}\n\t\tfalse\n\t}\n\n\treplace Function of Widget is ui(){\n\t\tPanel(topTitle: '{{escTitle}}', border: true, child: TextLine(value: '{{escMsg}} (press q or Ctrl+C to quit)'))\n\t}\n}\n";
	}

	## Builds a headless SpecUnit test file for Theo TUI [frameClass].
	held local Function of String is buildTheoTestSpec(String is pkgName, String is frameClass){
		return "#! specunit: suite\n\n## Headless tests for [{{frameClass}}].\nClass of SpecUnitTest is MainTest{\n\treplace [String] is namespace: ['{{pkgName}}', 'tests'];\n\n\tmerge [[String]] is using: [\n\t\t['specunit', [SpecUnitTest, as Assert()]],\n\t\t['base', 'theo', [KeyEvent, KeyKind, TheoApp, TheoBuffer, TheoScreen]],\n\t\t['{{pkgName}}', 'view', {{frameClass}}]\n\t];\n\n\tFunction is testFrameRendersAndQuits(){\n\t\tlocal Boolean is quitCalled: false;\n\t\tlocal {{frameClass}} is frame: (onQuit: local Function(){ quitCalled: true; });\n\t\tlocal TheoBuffer is buf: TheoApp():runHeadless(\n\t\t\tscreen: TheoScreen(root: frame),\n\t\t\tkeys: [KeyEvent(kind: KeyKind:CHAR, key: 'q')]\n\t\t);\n\t\tAssert:isTrue(quitCalled);\n\t\tAssert:isTrue(buf:width > 0 && buf:height > 0);\n\t}\n}\n";
	}
}
