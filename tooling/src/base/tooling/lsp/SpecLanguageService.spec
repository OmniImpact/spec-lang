#! Package base:tooling:lsp
#! Pure in-process Spec semantic analysis service (diagnostics, hover, go-to-definition,
#! and completions) shared by [SpecLspServer] and GUI IDEs such as `SpecToolkit`.
##
## Example:
## ```spec
## local SpecLanguageService is svc: SpecLanguageService();
## svc:workspaceRoot: '/path/to/project';
## local Array of String is diags: svc:openDocument(uri: 'file:///path/to/Main.spec', text: src);
## local String is md: svc:hoverAt(uri: 'file:///path/to/Main.spec', line0: 4, char0: 10);
## ```

Class is SpecLanguageService{
	replace [String] is namespace: ['base', 'tooling', 'lsp'];

	merge [[String]] is using: [
		['base', 'compiler', Error],
		['base', 'compiler', 'ast', [ClassInfo, Member, MemberKind, Parameter, ProgramNode, Type]],
		['base', 'compiler', 'checker', [TypeChecker, TypeError]],
		['base', 'compiler', 'lexer', Lexer],
		['base', 'compiler', 'loader', Loader],
		['base', 'compiler', 'parser', Parser],
		['base', 'core', [Result, SpecError]],
		['base', 'data', JsonError],
		['base', 'data', as Json()],
		['base', 'struct', [Array, Map]],
		['base', 'sys', SourceLocation],
		['base', 'sys', as Dir()],
		['base', 'sys', as File()],
		['base', 'sys', as Uri()],
		['base', 'tooling', 'lsp', LspProtocol]
	];

	held Array of String is SPEC_KEYWORDS: Array([
		'local', 'contained', 'replace', 'merge', 'held', 'is', 'as', 'of', 'to', 'return', 'Class', 'Enum'
	]);
	held Array of String is SPEC_PRIMITIVES: Array([
		'Int', 'Int8', 'Int16', 'Int32', 'Int128', 'ISize',
		'UInt8', 'UInt16', 'UInt32', 'UInt64', 'UInt128', 'USize',
		'Byte', 'Rune', 'Float', 'Float32', 'Boolean', 'String', 'RawPtr', 'Void', 'Function', 'Any'
	]);

	LspProtocol is proto: LspProtocol();
	String is workspaceRoot: '';
	Map of String to String is docTexts: [:];
	Map of String to String is docPaths: [:];
	Map of String to ProgramNode is docPrograms: [:];

	local Function is addDirIfExists(Loader is loader, String is dirPath){
		if({ dirPath != '' && fileExists(path: dirPath) }, {
			loader:addSourceDir(dir: dirPath);
		});
	}

	local Function is addProjectSourceDirs(Loader is loader, String is parentDir){
		local String is dir: parentDir;
		forever(worker: {
			if({ dir == '' }, { return false; });
			local Array of String is parts: dir:split(delimiter: '/');
			local String is baseName: parts:get(index: parts:length() - 1, default: '');
			local String is namedPath: "{{dir}}/{{baseName}}.json";
			local String is manifestPath: if({ baseName != '' && fileExists(path: namedPath) }, { namedPath }, { "{{dir}}/specbuild.json" });
			if({ fileExists(path: manifestPath) }, {
				local String is raw: fileRead(path: manifestPath, default: '');
				if({ raw != '' }, {
					match(on: Json:parseMapResult(text: raw), when: [
						Result:Ok: local Function(Map is parsed){
							local Array is srcDirs: Json:getArray(obj: parsed, key: 'sourceDirs');
							if({ srcDirs:length() == 0 }, {
								srcDirs: Json:getArray(obj: parsed, key: 'source_dirs');
							});
							times(count: srcDirs:length(), worker: local Function(Int is i){
								local String is sd: Json:getStringAt(arr: srcDirs, index: i, default: '');
								if({ sd != '' }, { addDirIfExists(loader: loader, dirPath: "{{dir}}/{{sd}}"); });
							});
						},
						Result:Err: local Function(SpecError of JsonError is _e){}
					]);
				});
				return false;
			});
			if({ workspaceRoot != '' && dir == workspaceRoot }, { return false; });
			local String is up: Uri:fromFilePath(filePath: Uri:fromFilePath(filePath: dir):dirPath()):toFilePath();
			if({ up == '' || up == dir }, { return false; });
			dir: up;
			return true;
		});

		if({ workspaceRoot != '' }, {
			addDirIfExists(loader: loader, dirPath: "{{workspaceRoot}}/stdlib/src");
			addDirIfExists(loader: loader, dirPath: "{{workspaceRoot}}/compiler/src");
			addDirIfExists(loader: loader, dirPath: "{{workspaceRoot}}/tooling/src");
			addDirIfExists(loader: loader, dirPath: "{{workspaceRoot}}/utilities/specunit/src");
		});
		local String is exeDir: Dir:exeDir();
		if({ exeDir != '' }, {
			addDirIfExists(loader: loader, dirPath: "{{exeDir}}/../stdlib/src");
			addDirIfExists(loader: loader, dirPath: "{{exeDir}}/../compiler/src");
			addDirIfExists(loader: loader, dirPath: "{{exeDir}}/../tooling/src");
			addDirIfExists(loader: loader, dirPath: "{{exeDir}}/../utilities/specunit/src");
		});
	}

	## Opens [uri] with [text] and runs full compiler/type-checker analysis, returning LSP diagnostic JSONs.
	Function of Array of String is openDocument(String is uri, String is text){
		local String is fPath: proto:uriToPath(uri: uri);
		docTexts[uri]: text;
		docPaths[uri]: fPath;
		return analyzeFullFile(uri: uri, filePath: fPath);
	}

	## Updates open document [uri] with unsaved [text] and runs fast syntax-only analysis.
	Function of Array of String is updateDocument(String is uri, String is text){
		docTexts[uri]: text;
		return analyzeSyntaxOnly(text: text);
	}

	## Re-runs full compiler/type-checker analysis after saving [uri].
	Function of Array of String is saveDocument(String is uri){
		local String is fPath: docPaths:get(key: uri, default: proto:uriToPath(uri: uri));
		return analyzeFullFile(uri: uri, filePath: fPath);
	}

	## Removes [uri] from the open document store.
	Function is closeDocument(String is uri){
		docTexts:remove(key: uri);
		docPaths:remove(key: uri);
		docPrograms:remove(key: uri);
	}

	## Runs full `Loader` + `TypeChecker` analysis for [filePath] and caches its AST under [uri].
	Function of Array of String is analyzeFullFile(String is uri, String is filePath){
		local Array of String is diags: Array();
		if({ filePath == '' || !fileExists(path: filePath) }, { return diags; });

		local Loader is loader: Loader();
		local String is parentDir: Uri:fromFilePath(filePath: Uri:fromFilePath(filePath: filePath):dirPath()):toFilePath();
		if({ parentDir != '' }, { loader:addSourceDir(dir: parentDir); });
		if({ workspaceRoot != '' }, { loader:addSourceDir(dir: workspaceRoot); });
		if({ parentDir != '' }, { addProjectSourceDirs(loader: loader, parentDir: parentDir); });

		local ProgramNode is prog: loader:loadProgram(rootPath: filePath);
		local [String] is parseErrors: loader:getParseErrors();
		if({ parseErrors:length() > 0 }, {
			each(list: parseErrors, action: local Function(String is errStr){
				diags:add(item: proto:makeDiagnosticJson(line: 1, col: 1, length: 1, message: errStr, severity: 1));
			});
			loader:cleanup();
			docPrograms[uri]: prog;
			return diags;
		});
		loader:cleanup();

		local TypeChecker is tc: TypeChecker();
		local [TypeError] is typeErrors: tc:checkProgram(program: prog);
		tc:cleanup();

		times(count: typeErrors:length(), worker: local Function(Int is tei){
			local TypeError is te: typeErrors:get(index: tei);
			if({ te:file == '' || te:file == filePath }, {
				diags:add(item: proto:makeDiagnosticJson(line: te:line, col: te:col, length: te:length, message: te:message, severity: 1));
			});
		});

		docPrograms[uri]: prog;
		return diags;
	}

	## Runs fast `Lexer` + `Parser` syntax analysis on in-memory [text].
	Function of Array of String is analyzeSyntaxOnly(String is text){
		local Array of String is diags: Array();
		local Lexer is lx: Lexer(source: text);
		local Parser is p: Parser(tokens: lx:tokenize());
		if({ lx:hasErrors() }, {
			local [Error] is lErrs: lx:getErrors();
			times(count: lErrs:length(), worker: local Function(Int is lei){
				local Error is err: lErrs:get(index: lei);
				local SourceLocation is loc: err:getLocation();
				diags:add(item: proto:makeDiagnosticJson(
					line: loc:getLine(),
					col: loc:getCol(),
					length: loc:getLength(),
					message: err:getMessage(),
					severity: 1
				));
			});
		});
		p:parseProgram();
		if({ p:hasErrors() }, {
			local [Error] is pErrs: p:getErrors();
			times(count: pErrs:length(), worker: local Function(Int is pei){
				local Error is err: pErrs:get(index: pei);
				local SourceLocation is loc: err:getLocation();
				diags:add(item: proto:makeDiagnosticJson(
					line: loc:getLine(),
					col: loc:getCol(),
					length: loc:getLength(),
					message: err:getMessage(),
					severity: 1
				));
			});
		});
		return diags;
	}

	local Function of Boolean is isIdentChar(Int is b){
		return (b >= 97 && b <= 122) || (b >= 65 && b <= 90) || (b >= 48 && b <= 57) || b == 95;
	}

	local Function of String is getLineAt(String is text, Int is targetLine0){
		local Int is len: text:length();
		local Int is curLine: 0;
		local Int is lineStart: 0;
		local Int is i: 0;
		local String is result: '';
		local Boolean is found: false;
		while({ !found && i <= len }, {
			local Boolean is isEnd: i == len;
			local Int is b: if({ !isEnd }, { text:byteAt(index: i, default: 0) }, { 10 });
			if({ b == 10 || isEnd }, {
				if({ curLine == targetLine0 }, {
					local Int is endIdx: if({ i > lineStart && text:byteAt(index: i - 1, default: 0) == 13 }, { i - 1 }, { i });
					result: text:substring(start: lineStart, end: endIdx);
					found: true;
				});
				curLine: curLine + 1;
				lineStart: i + 1;
			});
			i: i + 1;
		});
		return result;
	}

	local Function of Array of String is extractSymbolAt(String is text, Int is line0, Int is char0){
		local String is lineStr: getLineAt(text: text, targetLine0: line0);
		local Int is len: lineStr:length();
		if({ len == 0 }, { return Array(['', '']); });
		local Int is pos: if({ char0 >= len }, { len - 1 }, { if({ char0 < 0 }, { 0 }, { char0 }) });

		local Int is start: pos;
		while({ start > 0 && isIdentChar(b: lineStr:byteAt(index: start - 1, default: 0)) }, { start: start - 1; });
		local Int is end: pos;
		while({ end < len && isIdentChar(b: lineStr:byteAt(index: end, default: 0)) }, { end: end + 1; });
		local String is word: lineStr:substring(start: start, end: end);
		local String is qualifier: '';

		if({ start >= 2 && lineStr:byteAt(index: start - 1, default: 0) == 58 }, {
			local Int is qEnd: start - 1;
			local Int is qStart: qEnd;
			while({ qStart > 0 && isIdentChar(b: lineStr:byteAt(index: qStart - 1, default: 0)) }, { qStart: qStart - 1; });
			qualifier: lineStr:substring(start: qStart, end: qEnd);
		});
		return Array([qualifier, word]);
	}

	local Function of String is formatType(Type is t){
		if({ t:params:length() == 0 }, { return t:name; });
		if({ t:name == '|' }, {
			local Array of String is parts: Array();
			times(count: t:params:length(), worker: local Function(Int is pi){
				parts:add(item: formatType(t: t:params:get(index: pi)));
			});
			return parts:join(separator: '|');
		});
		if({ t:name == 'List' && t:params:length() == 1 }, {
			return "[{{formatType(t: t:params:get(index: 0))}}]";
		});
		if({ t:name == 'Map' && t:params:length() == 2 }, {
			return "Map of {{formatType(t: t:params:get(index: 0))}} to {{formatType(t: t:params:get(index: 1))}}";
		});
		return "{{t:name}} of {{formatType(t: t:params:get(index: 0))}}";
	}

	local Function of String is formatMemberSig(ClassInfo is cls, Member is m){
		if({ m:kind == MemberKind:METHOD }, {
			local String is sig: 'Function';
			if({ m:memberType:name == 'Function' }, {
				if({ m:memberType:params:length() > 0 }, {
					sig: "{{sig}} of {{formatType(t: m:memberType:params:get(index: 0))}}";
				});
			}, {
				if({ m:memberType:name != '' && m:memberType:name != 'Void' }, {
					sig: "{{sig}} of {{formatType(t: m:memberType)}}";
				});
			});
			local Array of String is paramParts: Array();
			times(count: m:params:length(), worker: local Function(Int is pi){
				local Parameter is p: m:params:get(index: pi);
				paramParts:add(item: "{{formatType(t: p:paramType)}} is {{p:name}}");
			});
			return "{{sig}} is {{cls:name}}:{{m:name}}({{paramParts:join(separator: ', ')}})";
		});
		if({ m:kind == MemberKind:FIELD }, {
			return "{{formatType(t: m:memberType)}} is {{cls:name}}:{{m:name}}";
		});
		return "Class {{cls:name}}:{{m:name}}";
	}

	local Function of ClassInfo is findClass(ProgramNode is prog, String is name){
		local ClassInfo is found: ClassInfo(name: '', baseClass: '', members: []);
		local Int is ci: 0;
		while({ found:name == '' && ci < prog:classes:length() }, {
			local ClassInfo is c: prog:classes:get(index: ci);
			if({ c:name == name }, { found: c; });
			ci: ci + 1;
		});
		return found;
	}

	## Returns Markdown hover documentation for the symbol at ([line0], [char0]) in [uri], or `''`.
	Function of String is hoverAt(String is uri, Int is line0, Int is char0){
		if({ !docTexts:has(key: uri) || !docPrograms:has(key: uri) }, { return ''; });
		local String is text: docTexts:get(key: uri, default: '');
		local [ClassInfo] is emptyClasses: [];
		local ProgramNode is prog: docPrograms:get(key: uri, default: ProgramNode(classes: emptyClasses));
		local Array of String is sym: extractSymbolAt(text: text, line0: line0, char0: char0);
		local String is qual: sym:get(index: 0, default: '');
		local String is word: sym:get(index: 1, default: '');
		if({ word == '' }, { return ''; });

		local String is hoverMd: '';
		if({ qual != '' }, {
			local ClassInfo is qc: findClass(prog: prog, name: qual);
			if({ qc:name != '' }, {
				local Int is mi: 0;
				while({ hoverMd == '' && mi < qc:members:length() }, {
					local Member is m: qc:members:get(index: mi);
					if({ m:name == word }, { hoverMd: "```spec\n{{formatMemberSig(cls: qc, m: m)}}\n```"; });
					mi: mi + 1;
				});
			});
		});

		if({ hoverMd == '' }, {
			local ClassInfo is cls: findClass(prog: prog, name: word);
			if({ cls:name != '' }, {
				if({ cls:baseClasses:length() == 1 && cls:baseClasses:get(index: 0) == 'Enum' }, {
					hoverMd: "```spec\nEnum is {{cls:name}}\n```";
				}, {
					local String is parents: '';
					if({ cls:baseClasses:length() > 0 }, {
						local Array of String is baseParts: Array();
						times(count: cls:baseClasses:length(), worker: local Function(Int is bi){
							baseParts:add(item: cls:baseClasses:get(index: bi));
						});
						parents: " of {{baseParts:join(separator: ', ')}}";
					});
					hoverMd: "```spec\nClass{{parents}} is {{cls:name}}\n```";
				});
			});
		});

		if({ hoverMd == '' }, {
			local String is filePath: docPaths:get(key: uri, default: '');
			local Int is ci: 0;
			while({ hoverMd == '' && ci < prog:classes:length() }, {
				local ClassInfo is c: prog:classes:get(index: ci);
				if({ c:sourceFile == filePath }, {
					local Int is mi: 0;
					while({ hoverMd == '' && mi < c:members:length() }, {
						local Member is m: c:members:get(index: mi);
						if({ m:name == word }, { hoverMd: "```spec\n{{formatMemberSig(cls: c, m: m)}}\n```"; });
						mi: mi + 1;
					});
				});
				ci: ci + 1;
			});
		});

		return hoverMd;
	}

	## Resolves go-to-definition for the symbol at ([line0], [char0]) in [uri], returning an LSP Location JSON or `''`.
	Function of String is definitionJsonAt(String is uri, Int is line0, Int is char0){
		if({ !docTexts:has(key: uri) || !docPrograms:has(key: uri) }, { return ''; });
		local String is text: docTexts:get(key: uri, default: '');
		local [ClassInfo] is emptyClasses: [];
		local ProgramNode is prog: docPrograms:get(key: uri, default: ProgramNode(classes: emptyClasses));
		local Array of String is sym: extractSymbolAt(text: text, line0: line0, char0: char0);
		local String is qual: sym:get(index: 0, default: '');
		local String is word: sym:get(index: 1, default: '');
		if({ word == '' }, { return ''; });

		local String is targetFile: '';
		local Int is targetLine: 0;

		if({ qual != '' }, {
			local ClassInfo is qc: findClass(prog: prog, name: qual);
			if({ qc:name != '' }, {
				local Int is mi: 0;
				while({ targetFile == '' && mi < qc:members:length() }, {
					local Member is m: qc:members:get(index: mi);
					if({ m:name == word && m:line > 0 }, {
						targetFile: if({ m:sourceFile != '' }, { m:sourceFile }, { qc:sourceFile });
						targetLine: m:line;
					});
					mi: mi + 1;
				});
			});
		});

		if({ targetFile == '' }, {
			local ClassInfo is cls: findClass(prog: prog, name: word);
			if({ cls:name != '' && cls:sourceFile != '' && cls:line > 0 }, {
				targetFile: cls:sourceFile;
				targetLine: cls:line;
			});
		});

		if({ targetFile == '' }, {
			local String is filePath: docPaths:get(key: uri, default: '');
			local Int is ci: 0;
			while({ targetFile == '' && ci < prog:classes:length() }, {
				local ClassInfo is c: prog:classes:get(index: ci);
				if({ c:sourceFile == filePath }, {
					local Member is hit: findClassMember(cls: c, word: word);
					if({ hit:line > 0 }, {
						targetFile: if({ hit:sourceFile != '' }, { hit:sourceFile }, { c:sourceFile });
						targetLine: hit:line;
					});
				});
				ci: ci + 1;
			});
		});

		if({ targetFile == '' }, { return ''; });
		return "{\"uri\":{{Json:stringify(value: proto:pathToUri(filePath: targetFile))}},\"range\":{{proto:makeRangeJson(line1Based: targetLine, col1Based: 1, length: word:length())}}}";
	}

	local Function of Member is findClassMember(ClassInfo is cls, String is word){
		local Int is mi: 0;
		while({ mi < cls:members:length() }, {
			local Member is m: cls:members:get(index: mi);
			if({ m:name == word && m:line > 0 }, { return m; });
			mi: mi + 1;
		});
		return Member(name: '', line: 0);
	}

	## Computes LSP CompletionItem JSON entries at ([line0], [char0]) in [uri].
	Function of Array of String is completionsAt(String is uri, Int is line0, Int is char0){
		local Array of String is items: Array();
		local String is text: docTexts:get(key: uri, default: '');
		local [ClassInfo] is emptyClasses: [];
		local ProgramNode is prog: docPrograms:get(key: uri, default: ProgramNode(classes: emptyClasses));

		local String is lineStr: getLineAt(text: text, targetLine0: line0);
		local Int is cPos: if({ char0 > lineStr:length() }, { lineStr:length() }, { char0 });

		if({ cPos > 0 && lineStr:byteAt(index: cPos - 1, default: 0) == 58 }, {
			local Int is rEnd: cPos - 1;
			local Int is rStart: rEnd;
			while({ rStart > 0 && isIdentChar(b: lineStr:byteAt(index: rStart - 1, default: 0)) }, { rStart: rStart - 1; });
			local String is receiverName: lineStr:substring(start: rStart, end: rEnd);
			if({ receiverName != '' }, {
				local ClassInfo is rc: findClass(prog: prog, name: receiverName);
				if({ rc:name != '' }, {
					times(count: rc:members:length(), worker: local Function(Int is mi){
						local Member is m: rc:members:get(index: mi);
						local Int is kind: if({ m:kind == MemberKind:METHOD }, { 2 }, { 5 });
						items:add(item: proto:makeCompletionItemJson(label: m:name, kind: kind, detail: formatMemberSig(cls: rc, m: m)));
					});
				});
				return items;
			});
		});

		times(count: SpecLanguageService:SPEC_KEYWORDS:length(), worker: local Function(Int is i){
			items:add(item: proto:makeCompletionItemJson(label: SpecLanguageService:SPEC_KEYWORDS:get(index: i), kind: 14, detail: 'keyword'));
		});
		times(count: SpecLanguageService:SPEC_PRIMITIVES:length(), worker: local Function(Int is i){
			items:add(item: proto:makeCompletionItemJson(label: SpecLanguageService:SPEC_PRIMITIVES:get(index: i), kind: 7, detail: 'primitive type'));
		});
		times(count: prog:classes:length(), worker: local Function(Int is ci){
			items:add(item: proto:makeCompletionItemJson(label: prog:classes:get(index: ci):name, kind: 7, detail: 'Class'));
		});
		return items;
	}
}
