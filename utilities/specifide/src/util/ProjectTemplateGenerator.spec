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
			ProjectTemplate:CIMV_BASE: { out: 'Clean CIMV console application with coordinator, view boundary, and unit tests.'; },
			ProjectTemplate:CLEO_TUI: { out: 'Terminal application rendering styled output using base:cli:cleo (Cleo).'; },
			ProjectTemplate:THEO_TUI: { out: 'Interactive full-screen terminal UI application built on base:theo (TheoApp).'; },
			ProjectTemplate:SUIT_GUI: { out: 'CIMV desktop GUI application built with base:suit, base:stitch, and SuitApp.'; },
			ProjectTemplate:SPEC_LIBRARY: { out: 'Reusable Spec library package with public class API and SpecUnit test suite.'; },
			ProjectTemplate:SYSTEM_SERVICE: { out: 'Long-running Spec system service with lifecycle coordinator and signal handling.'; },
			ProjectTemplate:HEADLESS_UTILITY: { out: 'CLI utility with cli.json option schema, coordinator, and headless tests.'; },
			ProjectTemplate:SERVICE_WITH_TUI: { out: 'System service paired with an interactive Theo TUI status/control frontend.'; },
			ProjectTemplate:SERVICE_WITH_GUI: { out: 'System service paired with a CIMV Suit desktop GUI control window.'; },
			ProjectTemplate:UTILITY_WITH_TUI: { out: 'CLI utility (cli.json) paired with an interactive Theo TUI interface.'; },
			ProjectTemplate:UTILITY_WITH_GUI: { out: 'CLI utility (cli.json) paired with a CIMV Suit desktop GUI frontend.'; }
		]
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
		local Map of Any is m: [:];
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

		if { cfg:specbuildPath:trim() != '' } then { m['compiler']: cfg:specbuildPath:trim(); }
		if { cfg:speclintPath:trim() != '' } then { m['linter']: cfg:speclintPath:trim(); }
		if { cfg:specunitPath:trim() != '' } then { m['specunit']: cfg:specunitPath:trim(); }
		if { cfg:useSpecSourceRepo && cfg:specSourcePath:trim() != '' } then {
			m['specSourcePath']: cfg:specSourcePath:trim();
		}

		if { ProjectTemplateGenerator:usesGui(tmpl: cfg:template) } then {
			m['icon']: 'resources/icons/app-icon.svg';
			local Map of Any is b: [:];
			b['src']: 'resources';
			b['dest']: 'resources';
			m['bundled']: Array([b]);
		}

		local Map of Any is tests: [:];
		tests['dirs']: Array(['tests']);
		tests['runner']: 'specunit';
		m['tests']: tests;
		return "{{Json:format(value: m)}}\n";
	}

	## Generates all template [PlannedFile]s (including manifest) for [cfg].
	held Function of Array of PlannedFile is generateFiles(WizardConfig is cfg){
		local Array of PlannedFile is files: Array();
		local String is name: cfg:projectName:trim();
		local String is pkgName: ProjectTemplateGenerator:sanitizeIdent(raw: name, isPascal: false);
		local String is pascalName: ProjectTemplateGenerator:sanitizeIdent(raw: name, isPascal: true);

		files:add(item: PlannedFile(relPath: cfg:manifestFileName(), content: ProjectTemplateGenerator:buildManifestJson(cfg: cfg)));

		if { ProjectTemplateGenerator:usesCliJson(tmpl: cfg:template) } then {
			local String is cliJson: "{\n  \"name\": \"{{name}}\",\n  \"version\": \"{{cfg:version:trim()}}\",\n  \"usage\": \"{{name}} [options]\",\n  \"options\": [\n    {\n      \"short\": \"h\",\n      \"long\": \"help\",\n      \"type\": \"bool\",\n      \"description\": \"Show this help message\"\n    }\n  ]\n}\n";
			files:add(item: PlannedFile(relPath: 'cli.json', content: cliJson));
		}

		if { ProjectTemplateGenerator:usesGui(tmpl: cfg:template) } then {
			files:add(item: PlannedFile(relPath: 'resources/icons/app-icon.svg', content: IdeIcons:DEFAULT_APP_SVG));
		}

		match cfg:template when [
			ProjectTemplate:EMPTY: {
				files:add(item: PlannedFile(
					relPath: "src/{{pascalName}}.spec",
					content: "#! Package {{pkgName}}\n\nClass is {{pascalName}}{\n\treplace [String] is namespace: ['{{pkgName}}'];\n\n\tmerge [[String]] is using: [\n\t\t['base', 'sys', as Output()]\n\t];\n\n\treplace Function is init(){\n\t\tline('{{name}}');\n\t}\n}\n"
				));
				return files;
			},
			ProjectTemplate:CIMV_BASE: {
				files:add(item: PlannedFile(
					relPath: 'src/coordinator/AppCoordinator.spec',
					content: "#! Package {{pkgName}}:coordinator\n\nClass is AppCoordinator{\n\treplace [String] is namespace: ['{{pkgName}}', 'coordinator'];\n\n\tFunction of String is greeting(){\n\t\treturn 'Hello from {{name}}!';\n\t}\n}\n"
				));
				files:add(item: PlannedFile(
					relPath: 'src/view/CliView.spec',
					content: "#! Package {{pkgName}}:view\n\nClass is CliView{\n\treplace [String] is namespace: ['{{pkgName}}', 'view'];\n\n\tmerge [[String]] is using: [\n\t\t['base', 'sys', as Output()]\n\t];\n\n\tFunction is render(String is text){\n\t\tline(text);\n\t}\n}\n"
				));
				files:add(item: PlannedFile(
					relPath: 'src/Main.spec',
					content: "#! Package {{pkgName}}\n\nClass is Main{\n\treplace [String] is namespace: ['{{pkgName}}'];\n\n\tmerge [[String]] is using: [\n\t\t['{{pkgName}}', 'coordinator', AppCoordinator],\n\t\t['{{pkgName}}', 'view', CliView]\n\t];\n\n\treplace Function is init(){\n\t\tlocal AppCoordinator is coord: ();\n\t\tCliView():render(text: coord:greeting());\n\t}\n}\n"
				));
				files:add(item: PlannedFile(
					relPath: 'tests/MainTest.spec',
					content: "#! specunit: suite\n\nClass of SpecUnitTest is MainTest{\n\treplace [String] is namespace: ['{{pkgName}}', 'tests'];\n\n\tmerge [[String]] is using: [\n\t\t['specunit', [SpecUnitTest, as Assert()]],\n\t\t['{{pkgName}}', 'coordinator', AppCoordinator]\n\t];\n\n\tFunction is testGreeting(){\n\t\tAssert:areEqualString('Hello from {{name}}!', AppCoordinator():greeting());\n\t}\n}\n"
				));
				return files;
			},
			ProjectTemplate:CLEO_TUI: {
				files:add(item: PlannedFile(
					relPath: 'src/Main.spec',
					content: "#! Package {{pkgName}}\n\nClass is Main{\n\treplace [String] is namespace: ['{{pkgName}}'];\n\n\tmerge [[String]] is using: [\n\t\t['base', 'cli', 'cleo', [Cleo, CleoSection]]\n\t];\n\n\treplace Function is init(){\n\t\tlocal Cleo is tui: (title: '{{name}}');\n\t\tlocal CleoSection is sec: tui:addSection(title: '{{name}}');\n\t\tsec:addLine(text: '{{name}}');\n\t\ttui:render();\n\t}\n}\n"
				));
				files:add(item: PlannedFile(
					relPath: 'tests/MainTest.spec',
					content: ProjectTemplateGenerator:buildSimpleTestSpec(pkgName: pkgName, name: name)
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
					content: "#! Package {{pkgName}}\n\nClass is Main{\n\treplace [String] is namespace: ['{{pkgName}}'];\n\n\tmerge [[String]] is using: [\n\t\t['base', 'theo', [Frame, TheoApp, TheoScreen]],\n\t\t['{{pkgName}}', 'view', MainFrame]\n\t];\n\n\treplace Function is init(){\n\t\tTheoApp():run(screen: TheoScreen(root: MainFrame() as Frame));\n\t}\n}\n"
				));
				files:add(item: PlannedFile(
					relPath: 'tests/MainTest.spec',
					content: ProjectTemplateGenerator:buildSimpleTestSpec(pkgName: pkgName, name: name)
				));
				return files;
			},
			ProjectTemplate:SPEC_LIBRARY: {
				files:add(item: PlannedFile(
					relPath: "src/{{pascalName}}.spec",
					content: "#! Package {{pkgName}}\n\nClass is {{pascalName}}{\n\treplace [String] is namespace: ['{{pkgName}}'];\n\n\tFunction of String is version(){\n\t\treturn '{{cfg:version:trim()}}';\n\t}\n}\n"
				));
				files:add(item: PlannedFile(
					relPath: "tests/{{pascalName}}Test.spec",
					content: "#! specunit: suite\n\nClass of SpecUnitTest is {{pascalName}}Test{\n\treplace [String] is namespace: ['{{pkgName}}', 'tests'];\n\n\tmerge [[String]] is using: [\n\t\t['specunit', [SpecUnitTest, as Assert()]],\n\t\t['{{pkgName}}', {{pascalName}}]\n\t];\n\n\tFunction is testVersion(){\n\t\tAssert:areEqualString('{{cfg:version:trim()}}', {{pascalName}}():version());\n\t}\n}\n"
				));
				return files;
			},
			else: {
				ProjectTemplateGenerator:appendCompositeTemplate(files: files, cfg: cfg, pkgName: pkgName, name: name);
				return files;
			}
		]
		return files;
	}

	## Appends GUI, Service, and Utility composite template files to [files].
	held Function is appendCompositeTemplate(
		Array of PlannedFile is files,
		WizardConfig is cfg,
		String is pkgName,
		String is name
	){
		local ProjectTemplate is t: cfg:template;
		if { ProjectTemplateGenerator:usesGui(tmpl: t) } then {
			files:add(item: PlannedFile(
				relPath: 'src/coordinator/interfaces/IAppCoordinator.spec',
				content: "#! Package {{pkgName}}:coordinator:interfaces\n\nInterface is IAppCoordinator{\n\treplace [String] is namespace: ['{{pkgName}}', 'coordinator', 'interfaces'];\n\n\tmerge [[String]] is using: [\n\t\t['base', 'signal', TextEmitter]\n\t];\n\n\tFunction of TextEmitter is statusText();\n}\n"
			));
			files:add(item: PlannedFile(
				relPath: 'src/coordinator/AppCoordinator.spec',
				content: "#! Package {{pkgName}}:coordinator\n\nClass of IAppCoordinator is AppCoordinator{\n\treplace [String] is namespace: ['{{pkgName}}', 'coordinator'];\n\n\tmerge [[String]] is using: [\n\t\t['base', 'signal', TextEmitter],\n\t\t['{{pkgName}}', 'coordinator', 'interfaces', IAppCoordinator]\n\t];\n\n\tlocal TextEmitter is statusEm: (initial: 'Hello from {{name}}!');\n\n\treplace Function of TextEmitter is statusText(){\n\t\treturn statusEm;\n\t}\n}\n"
			));
			files:add(item: PlannedFile(
				relPath: 'src/view/AppView.spec',
				content: "#! Package {{pkgName}}:view\n\nClass of SuitView is AppView{\n\treplace [String] is namespace: ['{{pkgName}}', 'view'];\n\n\tmerge [[String]] is using: [\n\t\t['base', 'suit', 'layout', [Center, Node]],\n\t\t['base', 'stitch', [Label, SuitView]],\n\t\t['{{pkgName}}', 'coordinator', 'interfaces', IAppCoordinator]\n\t];\n\n\tIAppCoordinator is coord;\n\n\treplace Function is init(IAppCoordinator is coord){\n\t\t:coord: coord;\n\t}\n\n\treplace Function of Node is onCreate(){\n\t\treturn Center(child: Label(text: coord:statusText()) as Node) as Node;\n\t}\n}\n"
			));
			if { t == ProjectTemplate:SERVICE_WITH_GUI } then {
				files:add(item: PlannedFile(
					relPath: 'src/service/ServiceHost.spec',
					content: "#! Package {{pkgName}}:service\n\nClass is ServiceHost{\n\treplace [String] is namespace: ['{{pkgName}}', 'service'];\n\n\tBoolean is running: true;\n\n\tFunction is stop(){\n\t\trunning: false;\n\t}\n}\n"
				));
				files:add(item: PlannedFile(
					relPath: 'src/Main.spec',
					content: "#! Package {{pkgName}}\n\nClass is Main{\n\treplace [String] is namespace: ['{{pkgName}}'];\n\n\tmerge [[String]] is using: [\n\t\t['base', 'suit', SuitApp],\n\t\t['{{pkgName}}', 'service', ServiceHost],\n\t\t['{{pkgName}}', 'coordinator', AppCoordinator],\n\t\t['{{pkgName}}', 'view', AppView]\n\t];\n\n\treplace Function is init(){\n\t\tlocal ServiceHost is host: ();\n\t\tlocal AppCoordinator is coord: ();\n\t\tlocal SuitApp is app: (title: '{{name}} Service', width: 640, height: 400);\n\t\tapp:setRootView(view: AppView(coord: coord));\n\t\tapp:run(durationMs: 0);\n\t\thost:stop();\n\t}\n}\n"
				));
			} else if { t == ProjectTemplate:UTILITY_WITH_GUI } then {
				files:add(item: PlannedFile(
					relPath: 'src/Main.spec',
					content: "#! Package {{pkgName}}\n\nClass is Main{\n\treplace [String] is namespace: ['{{pkgName}}'];\n\n\tmerge [[String]] is using: [\n\t\t['base', 'cli', Cli],\n\t\t['base', 'suit', SuitApp],\n\t\t['{{pkgName}}', 'coordinator', AppCoordinator],\n\t\t['{{pkgName}}', 'view', AppView]\n\t];\n\n\treplace Function is init(){\n\t\tlocal Cli is _cli: Cli():parseOrExit();\n\t\tlocal AppCoordinator is coord: ();\n\t\tlocal SuitApp is app: (title: '{{name}}', width: 640, height: 400);\n\t\tapp:setRootView(view: AppView(coord: coord));\n\t\tapp:run(durationMs: 0);\n\t}\n}\n"
				));
			} else {
				files:add(item: PlannedFile(
					relPath: 'src/Main.spec',
					content: "#! Package {{pkgName}}\n\nClass is Main{\n\treplace [String] is namespace: ['{{pkgName}}'];\n\n\tmerge [[String]] is using: [\n\t\t['base', 'suit', SuitApp],\n\t\t['{{pkgName}}', 'coordinator', AppCoordinator],\n\t\t['{{pkgName}}', 'view', AppView]\n\t];\n\n\treplace Function is init(){\n\t\tlocal AppCoordinator is coord: ();\n\t\tlocal SuitApp is app: (title: '{{name}}', width: 640, height: 400);\n\t\tapp:setRootView(view: AppView(coord: coord));\n\t\tapp:run(durationMs: 0);\n\t}\n}\n"
				));
			}
			files:add(item: PlannedFile(relPath: 'tests/MainTest.spec', content: ProjectTemplateGenerator:buildSimpleTestSpec(pkgName: pkgName, name: name)));
			return;
		}

		if { t == ProjectTemplate:SYSTEM_SERVICE || t == ProjectTemplate:SERVICE_WITH_TUI } then {
			files:add(item: PlannedFile(
				relPath: 'src/service/ServiceHost.spec',
				content: "#! Package {{pkgName}}:service\n\nClass is ServiceHost{\n\treplace [String] is namespace: ['{{pkgName}}', 'service'];\n\n\tBoolean is running: true;\n\n\tFunction is stop(){\n\t\trunning: false;\n\t}\n}\n"
			));
			if { t == ProjectTemplate:SERVICE_WITH_TUI } then {
				files:add(item: PlannedFile(
					relPath: 'src/view/ServiceTuiFrame.spec',
					content: ProjectTemplateGenerator:buildTheoFrameSpec(pkgName: pkgName, className: 'ServiceTuiFrame', title: "{{name}} Service", message: "{{name}} service running")
				));
				files:add(item: PlannedFile(
					relPath: 'src/Main.spec',
					content: "#! Package {{pkgName}}\n\nClass is Main{\n\treplace [String] is namespace: ['{{pkgName}}'];\n\n\tmerge [[String]] is using: [\n\t\t['base', 'theo', [Frame, TheoApp, TheoScreen]],\n\t\t['{{pkgName}}', 'service', ServiceHost],\n\t\t['{{pkgName}}', 'view', ServiceTuiFrame]\n\t];\n\n\treplace Function is init(){\n\t\tlocal ServiceHost is host: ();\n\t\tTheoApp():run(screen: TheoScreen(root: ServiceTuiFrame() as Frame));\n\t\thost:stop();\n\t}\n}\n"
				));
			} else {
				files:add(item: PlannedFile(
					relPath: 'src/Main.spec',
					content: "#! Package {{pkgName}}\n\nClass is Main{\n\treplace [String] is namespace: ['{{pkgName}}'];\n\n\tmerge [[String]] is using: [\n\t\t['base', 'sys', as Output()],\n\t\t['{{pkgName}}', 'service', ServiceHost]\n\t];\n\n\treplace Function is init(){\n\t\tlocal ServiceHost is host: ();\n\t\tline('{{name}} service started.');\n\t\thost:stop();\n\t}\n}\n"
				));
			}
			files:add(item: PlannedFile(relPath: 'tests/MainTest.spec', content: ProjectTemplateGenerator:buildSimpleTestSpec(pkgName: pkgName, name: name)));
			return;
		}

		if { t == ProjectTemplate:UTILITY_WITH_TUI } then {
			files:add(item: PlannedFile(
				relPath: 'src/view/UtilityTuiFrame.spec',
				content: ProjectTemplateGenerator:buildTheoFrameSpec(pkgName: pkgName, className: 'UtilityTuiFrame', title: name, message: "Utility TUI ready ({{name}})")
			));
			files:add(item: PlannedFile(
				relPath: 'src/Main.spec',
				content: "#! Package {{pkgName}}\n\nClass is Main{\n\treplace [String] is namespace: ['{{pkgName}}'];\n\n\tmerge [[String]] is using: [\n\t\t['base', 'cli', Cli],\n\t\t['base', 'theo', [Frame, TheoApp, TheoScreen]],\n\t\t['{{pkgName}}', 'view', UtilityTuiFrame]\n\t];\n\n\treplace Function is init(){\n\t\tlocal Cli is _cli: Cli():parseOrExit();\n\t\tTheoApp():run(screen: TheoScreen(root: UtilityTuiFrame() as Frame));\n\t}\n}\n"
			));
		} else {
			files:add(item: PlannedFile(
				relPath: 'src/Main.spec',
				content: "#! Package {{pkgName}}\n\nClass is Main{\n\treplace [String] is namespace: ['{{pkgName}}'];\n\n\tmerge [[String]] is using: [\n\t\t['base', 'cli', Cli],\n\t\t['base', 'sys', as Output()]\n\t];\n\n\treplace Function is init(){\n\t\tlocal Cli is _cli: Cli():parseOrExit();\n\t\tline('{{name}}');\n\t}\n}\n"
			));
		}
		files:add(item: PlannedFile(relPath: 'tests/MainTest.spec', content: ProjectTemplateGenerator:buildSimpleTestSpec(pkgName: pkgName, name: name)));
	}

	## Builds a [Frame] subclass for Theo TUI templates.
	held Function of String is buildTheoFrameSpec(String is pkgName, String is className, String is title, String is message){
		return "#! Package {{pkgName}}:view\n\nClass of Frame is {{className}}{\n\treplace [String] is namespace: ['{{pkgName}}', 'view'];\n\n\tmerge [[String]] is using: [\n\t\t['base', 'theo', [Frame, Panel, TextLine, Widget]]\n\t];\n\n\treplace Function of Widget is build(){\n\t\treturn Panel(topTitle: '{{title}}', border: true, child: TextLine(value: '{{message}}') as Widget) as Widget;\n\t}\n}\n";
	}

	## Builds a starter SpecUnit smoke test file for [pkgName].
	held Function of String is buildSimpleTestSpec(String is pkgName, String is name){
		return "#! specunit: suite\n\nClass of SpecUnitTest is MainTest{\n\treplace [String] is namespace: ['{{pkgName}}', 'tests'];\n\n\tmerge [[String]] is using: [\n\t\t['specunit', [SpecUnitTest, as Assert()]]\n\t];\n\n\tFunction is testSmoke(){\n\t\tAssert:isTrue('{{name}}' != '');\n\t}\n}\n";
	}
}
