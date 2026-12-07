#! Package base:tooling:init
#! Reusable Spec project scaffolder creating manifests, source files, and starter unit tests.

Class is ProjectScaffolder{
	replace [String] is namespace: ['base', 'tooling', 'init'];

	merge [[String]] is using: [
		['base', 'data', as Json()],
		['base', 'struct', [Array, Map]],
		['base', 'sys', as File()],
		['base', 'sys', as Process()],
		['base', 'sys', as Uri()],
		['base', 'tooling', 'init', ScaffoldResult]
	];

	local Function of String is joinPath(String is baseDir, String is relPath){
		if({ baseDir == '' || baseDir == '.' }, {
			return Uri:fromFilePath(filePath: relPath):toFilePath();
		});
		local Uri is baseUri: Uri:fromFilePath(filePath: "{{baseDir}}/dummy");
		return baseUri:resolve(relativePath: relPath):toFilePath();
	}

	local Function of String is extractProjectName(String is path){
		local String is norm: Uri:fromFilePath(filePath: path):toFilePath();
		local Int is len: norm:length();
		while({ len > 1 && (norm:substring(start: len - 1, end: len) == '/' || norm:substring(start: len - 1, end: len) == '\\') }, {
			norm: norm:substring(start: 0, end: len - 1);
			len: norm:length();
		});
		local Int is lastSlash: -1;
		times(count: len, worker: local Function(Int is i){
			local String is ch: norm:substring(start: i, end: i + 1);
			if({ ch == '/' || ch == '\\' }, { lastSlash: i; });
		});
		if({ lastSlash >= 0 && lastSlash + 1 < len }, {
			return norm:substring(start: lastSlash + 1, end: len);
		});
		return norm;
	}

	local Function of String is sanitizeIdent(String is raw, Boolean is isPascal){
		local String is out: '';
		local Boolean is capNext: isPascal;
		times(count: raw:length(), worker: local Function(Int is i){
			local String is ch: raw:substring(start: i, end: i + 1);
			local Int is code: raw:byteAt(index: i, default: 0);
			local Boolean is isLower: code >= 97 && code <= 122;
			local Boolean is isUpper: code >= 65 && code <= 90;
			local Boolean is isDigit: code >= 48 && code <= 57;
			if({ isLower || isUpper || isDigit }, {
				if({ out == '' && isDigit }, { out: 'p'; });
				match(when: [
					{ capNext && isLower }: { out: "{{out}}{{String:fromCharCode(code: code - 32)}}"; },
					{ !capNext && isUpper && !isPascal }: { out: "{{out}}{{String:fromCharCode(code: code + 32)}}"; },
					else: { out: "{{out}}{{ch}}"; }
				]);
				capNext: false;
			}, {
				capNext: true;
			});
		});
		if({ out == '' }, { return if({ isPascal }, { 'App' }, { 'app' }); });
		return out;
	}

	local Function of Boolean is ensureDir(String is dirPath){
		if({ dirPath == '' || dirPath == '.' }, { return true; });
		return Process:execute(command: 'mkdir', args: Array(['-p', dirPath])) == 0;
	}

	local Function of Boolean is writeTracked(String is path, String is content, ScaffoldResult is res){
		local Boolean is ok: File:fileWrite(path: path, content: content, onSuccess: {}, onError: {});
		if({ ok }, {
			res:createdFiles:add(item: path);
			return true;
		});
		res:errorMessage: "Failed to write '{{path}}'";
		return false;
	}

	local Function of String is buildManifest(String is projectName, String is entrySource, String is outputBin, Array of String is sourceDirs){
		local Map of String to Any is manifest: [:];
		manifest['name']: projectName;
		manifest['version']: '0.1.0';
		manifest['source']: entrySource;
		manifest['source_dirs']: sourceDirs;
		manifest['output']: outputBin;
		manifest['physicalPixelDimensions']: false;
		manifest['flags']: Array(['--quiet']);

		local Map of String to Any is tests: [:];
		tests['dirs']: Array(['tests']);
		tests['runner']: 'specunit';
		manifest['tests']: tests;
		return "{{Json:format(value: manifest)}}\n";
	}

	local Function of String is buildGitignore(){
		return "bin/\n.spec_cache/\n*.c\n*.o\n";
	}

	local Function of String is buildMainSpec(String is projectName, String is pkgName){
		local String is s: "#! {{projectName}} — Spec Application\n\n";
		s: "{{s}}Class is Main{\n";
		s: "{{s}}\treplace [String] is namespace: ['{{pkgName}}'];\n\n";
		s: "{{s}}\tmerge [[String]] is using: [\n";
		s: "{{s}}\t\t['base', 'sys', as Output()],\n";
		s: "{{s}}\t\t['base', 'struct', Map]\n";
		s: "{{s}}\t];\n\n";
		s: "{{s}}\treplace Function is init(Map of String to String is args){\n";
		s: "{{s}}\t\tOutput:line(text: \"Hello from {{projectName}}!\");\n";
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
		s: "{{s}}\t\t['specunit', [SpecUnitTest, as Assert()]]\n";
		s: "{{s}}\t];\n\n";
		s: "{{s}}\tFunction is testSanity(){\n";
		s: "{{s}}\t\tAssert:isTrue(true);\n";
		s: "{{s}}\t\tAssert:areEqualInt(2, 1 + 1);\n";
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
		s: "{{s}}\t\t['specunit', [SpecUnitTest, as Assert()]],\n";
		s: "{{s}}\t\t['{{pkgName}}', {{className}}]\n";
		s: "{{s}}\t];\n\n";
		s: "{{s}}\tFunction is testLibrary(){\n";
		s: "{{s}}\t\tlocal {{className}} is lib: {{className}}();\n";
		s: "{{s}}\t\tAssert:areEqualString('0.1.0', lib:version());\n";
		s: "{{s}}\t\tAssert:areEqualString('Hello, Spec!', lib:greet(name: 'Spec'));\n";
		s: "{{s}}\t}\n";
		s: "{{s}}}\n";
		return s;
	}

	## Scaffolds a new Spec application or library at [targetPath] and returns a [ScaffoldResult].
	Function of ScaffoldResult is scaffold(String is targetPath, Boolean is isLib: false, Boolean is force: false){
		local ScaffoldResult is res: ScaffoldResult();
		res:targetPath: targetPath;
		res:modeLabel: if({ isLib }, { 'library' }, { 'application' });

		local String is projectName: extractProjectName(path: targetPath);
		if({ projectName == '' || projectName == '.' }, { projectName: 'spec_project'; });
		res:projectName: projectName;
		local String is pkgName: sanitizeIdent(raw: projectName, isPascal: false);
		local String is pascalName: sanitizeIdent(raw: projectName, isPascal: true);

		local String is manifestPath: joinPath(baseDir: targetPath, relPath: "{{projectName}}.json");
		res:manifestPath: manifestPath;
		if({ File:fileExists(path: manifestPath) && !force }, {
			res:errorMessage: "'{{manifestPath}}' already exists. Pass --force to overwrite.";
			return res;
		});

		local String is srcDir: joinPath(baseDir: targetPath, relPath: 'src');
		local String is testsDir: joinPath(baseDir: targetPath, relPath: 'tests');
		if({ !ensureDir(dirPath: targetPath) || !ensureDir(dirPath: srcDir) || !ensureDir(dirPath: testsDir) }, {
			res:errorMessage: "Could not create project directories under '{{targetPath}}'";
			return res;
		});

		if({ !writeTracked(path: joinPath(baseDir: targetPath, relPath: '.gitignore'), content: buildGitignore(), res: res) }, {
			return res;
		});

		if({ isLib }, {
			local String is libFile: "{{pascalName}}.spec";
			local String is testClass: "{{pascalName}}Test";
			local String is testFile: "{{testClass}}.spec";
			local String is manifestStr: buildManifest(
				projectName: projectName,
				entrySource: "tests/{{testFile}}",
				outputBin: "bin/{{pkgName}}_tests",
				sourceDirs: Array(['src', 'tests'])
			);
			if({ !writeTracked(path: manifestPath, content: manifestStr, res: res) }, { return res; });
			local String is libStr: buildLibSpec(projectName: projectName, pkgName: pkgName, className: pascalName);
			if({ !writeTracked(path: joinPath(baseDir: srcDir, relPath: libFile), content: libStr, res: res) }, { return res; });
			local String is testStr: buildLibTestSpec(projectName: projectName, pkgName: pkgName, className: pascalName, testClass: testClass);
			if({ !writeTracked(path: joinPath(baseDir: testsDir, relPath: testFile), content: testStr, res: res) }, { return res; });
		}, {
			local String is manifestStr: buildManifest(
				projectName: projectName,
				entrySource: 'src/Main.spec',
				outputBin: "bin/{{pkgName}}",
				sourceDirs: Array(['src'])
			);
			if({ !writeTracked(path: manifestPath, content: manifestStr, res: res) }, { return res; });
			local String is mainStr: buildMainSpec(projectName: projectName, pkgName: pkgName);
			if({ !writeTracked(path: joinPath(baseDir: srcDir, relPath: 'Main.spec'), content: mainStr, res: res) }, {
				return res;
			});
			local String is appTestStr: buildAppTestSpec(projectName: projectName, pkgName: pkgName);
			if({ !writeTracked(path: joinPath(baseDir: testsDir, relPath: 'MainTest.spec'), content: appTestStr, res: res) }, { return res; });
		});

		res:ok: true;
		return res;
	}
}
