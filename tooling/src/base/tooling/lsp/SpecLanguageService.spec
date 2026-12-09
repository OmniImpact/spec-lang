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
		['base', 'compiler', 'plugin', PluginRegistry],
		['base', 'plugin', 'specobj', SpecObjPlugin],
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

	LspProtocol is proto: ();
	String is workspaceRoot: '';
	Map of String is docTexts: [:];
	Map of String is docPaths: [:];
	Map of ProgramNode is docPrograms: [:];

	local Function is addDirIfExists(Loader is loader, String is dirPath){
		if { dirPath != '' && fileExists(path: dirPath) } then {
			loader:addSourceDir(dir: dirPath);
		}
	}

	local Function is addProjectSourceDirs(Loader is loader, String is parentDir){
		local String is dir: parentDir;
		forever {
			if { dir == '' } then { return false; }
			local Array of String is parts: dir:split(delimiter: '/');
			local String is baseName: parts:get(index: parts:length() - 1, default: '');
			local String is namedPath: "{{dir}}/{{baseName}}.json";
			local String is manifestPath: if({ baseName != '' && fileExists(path: namedPath) }, { namedPath }, { "{{dir}}/specbuild.json" });
			if { fileExists(path: manifestPath) } then {
				local String is raw: fileRead(path: manifestPath, default: '');
				if { raw != '' } then {
					match Json:parseMapResult(text: raw) when [
						Result:Ok: local Function(Map is parsed){
							local Array is srcDirs: Json:getArray(obj: parsed, key: 'sourceDirs');
							if { srcDirs:length() == 0 } then {
								srcDirs: Json:getArray(obj: parsed, key: 'source_dirs');
							}
							times srcDirs:length() { (Int is i)
								local String is sd: Json:getStringAt(arr: srcDirs, index: i, default: '');
								if { sd != '' } then { addDirIfExists(loader: loader, dirPath: "{{dir}}/{{sd}}"); }
							}
						},
						Result:Err: local Function(SpecError of JsonError is _e){}
					]
				}
				return false;
			}
			if { workspaceRoot != '' && dir == workspaceRoot } then { return false; }
			local String is up: Uri:fromFilePath(filePath: Uri:fromFilePath(filePath: dir):dirPath()):toFilePath();
			if { up == '' || up == dir } then { return false; }
			dir: up;
			return true;
		}

		if { workspaceRoot != '' } then {
			addDirIfExists(loader: loader, dirPath: "{{workspaceRoot}}/stdlib/src");
			addDirIfExists(loader: loader, dirPath: "{{workspaceRoot}}/compiler/src");
			addDirIfExists(loader: loader, dirPath: "{{workspaceRoot}}/plugins/specobj/src");
			addDirIfExists(loader: loader, dirPath: "{{workspaceRoot}}/tooling/src");
			addDirIfExists(loader: loader, dirPath: "{{workspaceRoot}}/utilities/specunit/src");
		}
		local String is exeDir: Dir:exeDir();
		if { exeDir != '' } then {
			addDirIfExists(loader: loader, dirPath: "{{exeDir}}/../stdlib/src");
			addDirIfExists(loader: loader, dirPath: "{{exeDir}}/../compiler/src");
			addDirIfExists(loader: loader, dirPath: "{{exeDir}}/../plugins/specobj/src");
			addDirIfExists(loader: loader, dirPath: "{{exeDir}}/../tooling/src");
			addDirIfExists(loader: loader, dirPath: "{{exeDir}}/../utilities/specunit/src");
		}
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
		if { filePath == '' || !fileExists(path: filePath) } then { return diags; }

		local Loader is loader: ();
		local String is parentDir: Uri:fromFilePath(filePath: Uri:fromFilePath(filePath: filePath):dirPath()):toFilePath();
		if { parentDir != '' } then { loader:addSourceDir(dir: parentDir); }
		if { workspaceRoot != '' } then { loader:addSourceDir(dir: workspaceRoot); }
		if { parentDir != '' } then { addProjectSourceDirs(loader: loader, parentDir: parentDir); }

		local ProgramNode is prog: loader:loadProgram(rootPath: filePath);
		local [String] is parseErrors: loader:getParseErrors();
		if { parseErrors:length() > 0 } then {
			each parseErrors { (String is errStr)
				diags:add(item: proto:makeDiagnosticJson(line: 1, col: 1, length: 1, message: errStr, severity: 1));
			}
			loader:cleanup();
			docPrograms[uri]: prog;
			return diags;
		}
		loader:cleanup();

		local TypeChecker is tc: ();
		local [TypeError] is typeErrors: tc:checkProgram(program: prog);
		tc:cleanup();

		times typeErrors:length() { (Int is tei)
			local TypeError is te: typeErrors:get(index: tei);
			if { te:file == '' || te:file == filePath } then {
				diags:add(item: proto:makeDiagnosticJson(line: te:line, col: te:col, length: te:length, message: te:message, severity: 1));
			}
		}

		docPrograms[uri]: prog;
		return diags;
	}

	local Function of PluginRegistry is defaultPlugins(){
		local PluginRegistry is reg: ();
		reg:register(plugin: SpecObjPlugin());
		return reg;
	}

	## Runs fast `Lexer` + `Parser` syntax analysis on in-memory [text].
	Function of Array of String is analyzeSyntaxOnly(String is text){
		local Array of String is diags: Array();
		local Lexer is lx: (source: text);
		local Parser is p: (tokens: lx:tokenize());
		p:setPlugins(plugins: defaultPlugins());
		if { lx:hasErrors() } then {
			local [Error] is lErrs: lx:getErrors();
			times lErrs:length() { (Int is lei)
				local Error is err: lErrs:get(index: lei);
				local SourceLocation is loc: err:getLocation();
				diags:add(item: proto:makeDiagnosticJson(
					line: loc:getLine(),
					col: loc:getCol(),
					length: loc:getLength(),
					message: err:getMessage(),
					severity: 1
				));
			}
		}
		p:parseProgram();
		if { p:hasErrors() } then {
			local [Error] is pErrs: p:getErrors();
			times pErrs:length() { (Int is pei)
				local Error is err: pErrs:get(index: pei);
				local SourceLocation is loc: err:getLocation();
				diags:add(item: proto:makeDiagnosticJson(
					line: loc:getLine(),
					col: loc:getCol(),
					length: loc:getLength(),
					message: err:getMessage(),
					severity: 1
				));
			}
		}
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
		while { !found && i <= len } {
			local Boolean is isEnd: i == len;
			local Int is b: if({ !isEnd }, { text:byteAt(index: i, default: 0) }, { 10 });
			if { b == 10 || isEnd } then {
				if { curLine == targetLine0 } then {
					local Int is endIdx: if({ i > lineStart && text:byteAt(index: i - 1, default: 0) == 13 }, { i - 1 }, { i });
					result: text:substring(start: lineStart, end: endIdx);
					found: true;
				}
				curLine: curLine + 1;
				lineStart: i + 1;
			}
			i: i + 1;
		}
		return result;
	}

	local Function of Array of String is extractSymbolAt(String is text, Int is line0, Int is char0){
		local String is lineStr: getLineAt(text: text, targetLine0: line0);
		local Int is len: lineStr:length();
		if { len == 0 } then { return Array(['', '']); }
		local Int is pos: if({ char0 >= len }, { len - 1 }, { if({ char0 < 0 }, { 0 }, { char0 }) });

		local Int is start: pos;
		while { start > 0 && isIdentChar(b: lineStr:byteAt(index: start - 1, default: 0)) } { start: start - 1; }
		local Int is end: pos;
		while { end < len && isIdentChar(b: lineStr:byteAt(index: end, default: 0)) } { end: end + 1; }
		local String is word: lineStr:substring(start: start, end: end);
		local String is qualifier: '';

		if { start >= 2 && lineStr:byteAt(index: start - 1, default: 0) == 58 } then {
			local Int is qEnd: start - 1;
			local Int is qStart: qEnd;
			while { qStart > 0 && isIdentChar(b: lineStr:byteAt(index: qStart - 1, default: 0)) } { qStart: qStart - 1; }
			qualifier: lineStr:substring(start: qStart, end: qEnd);
		}
		return Array([qualifier, word]);
	}

	local Function of String is formatType(Type is t){
		if { t:params:length() == 0 } then { return t:name; }
		if { t:name == '|' } then {
			local Array of String is parts: Array();
			times t:params:length() { (Int is pi)
				parts:add(item: formatType(t: t:params:get(index: pi)));
			}
			return parts:join(separator: '|');
		}
		if { t:name == 'List' && t:params:length() == 1 } then {
			return "[{{formatType(t: t:params:get(index: 0))}}]";
		}
		if { t:name == 'Map' && t:params:length() == 2 } then {
			return "Map[{{formatType(t: t:params:get(index: 0))}}, {{formatType(t: t:params:get(index: 1))}}]";
		}
		return "{{t:name}} of {{formatType(t: t:params:get(index: 0))}}";
	}

	local Function of String is formatMemberSig(ClassInfo is cls, Member is m){
		if { m:kind == MemberKind:METHOD } then {
			local String is sig: 'Function';
			if { m:memberType:name == 'Function' } then {
				if { m:memberType:params:length() > 0 } then {
					sig: "{{sig}} of {{formatType(t: m:memberType:params:get(index: 0))}}";
				}
			} else {
				if { m:memberType:name != '' && m:memberType:name != 'Void' } then {
					sig: "{{sig}} of {{formatType(t: m:memberType)}}";
				}
			}
			local Array of String is paramParts: Array();
			times m:params:length() { (Int is pi)
				local Parameter is p: m:params:get(index: pi);
				paramParts:add(item: "{{formatType(t: p:paramType)}} is {{p:name}}");
			}
			return "{{sig}} is {{cls:name}}:{{m:name}}({{paramParts:join(separator: ', ')}})";
		}
		if { m:kind == MemberKind:FIELD } then {
			return "{{formatType(t: m:memberType)}} is {{cls:name}}:{{m:name}}";
		}
		return "Class {{cls:name}}:{{m:name}}";
	}

	local Function of ClassInfo is findClass(ProgramNode is prog, String is name){
		local ClassInfo is found: (name: '', baseClass: '', members: []);
		local Int is ci: 0;
		while { found:name == '' && ci < prog:classes:length() } {
			local ClassInfo is c: prog:classes:get(index: ci);
			if { c:name == name } then { found: c; }
			ci: ci + 1;
		}
		return found;
	}

	## Returns Markdown hover documentation for the symbol at ([line0], [char0]) in [uri], or `''`.
	Function of String is hoverAt(String is uri, Int is line0, Int is char0){
		if { !docTexts:has(key: uri) || !docPrograms:has(key: uri) } then { return ''; }
		local String is text: docTexts:get(key: uri, default: '');
		local [ClassInfo] is emptyClasses: [];
		local ProgramNode is prog: docPrograms:get(key: uri, default: ProgramNode(classes: emptyClasses));
		local Array of String is sym: extractSymbolAt(text: text, line0: line0, char0: char0);
		local String is qual: sym:get(index: 0, default: '');
		local String is word: sym:get(index: 1, default: '');
		if { word == '' } then { return ''; }

		local String is hoverMd: '';
		if { qual != '' } then {
			local ClassInfo is qc: findClass(prog: prog, name: qual);
			if { qc:name != '' } then {
				local Int is mi: 0;
				while { hoverMd == '' && mi < qc:members:length() } {
					local Member is m: qc:members:get(index: mi);
					if { m:name == word } then { hoverMd: "```spec\n{{formatMemberSig(cls: qc, m: m)}}\n```"; }
					mi: mi + 1;
				}
			}
		}

		if { hoverMd == '' } then {
			local ClassInfo is cls: findClass(prog: prog, name: word);
			if { cls:name != '' } then {
				if { cls:baseClasses:length() == 1 && cls:baseClasses:get(index: 0) == 'Enum' } then {
					hoverMd: "```spec\nEnum is {{cls:name}}\n```";
				} else {
					local String is parents: '';
					if { cls:baseClasses:length() > 0 } then {
						local Array of String is baseParts: Array();
						times cls:baseClasses:length() { (Int is bi)
							baseParts:add(item: cls:baseClasses:get(index: bi));
						}
						parents: " of {{baseParts:join(separator: ', ')}}";
					}
					hoverMd: "```spec\nClass{{parents}} is {{cls:name}}\n```";
				}
			}
		}

		if { hoverMd == '' } then {
			local String is filePath: docPaths:get(key: uri, default: '');
			local Int is ci: 0;
			while { hoverMd == '' && ci < prog:classes:length() } {
				local ClassInfo is c: prog:classes:get(index: ci);
				if { c:sourceFile == filePath } then {
					local Int is mi: 0;
					while { hoverMd == '' && mi < c:members:length() } {
						local Member is m: c:members:get(index: mi);
						if { m:name == word } then { hoverMd: "```spec\n{{formatMemberSig(cls: c, m: m)}}\n```"; }
						mi: mi + 1;
					}
				}
				ci: ci + 1;
			}
		}

		return hoverMd;
	}

	## Resolves go-to-definition for the symbol at ([line0], [char0]) in [uri], returning an LSP Location JSON or `''`.
	Function of String is definitionJsonAt(String is uri, Int is line0, Int is char0){
		if { !docTexts:has(key: uri) || !docPrograms:has(key: uri) } then { return ''; }
		local String is text: docTexts:get(key: uri, default: '');
		local [ClassInfo] is emptyClasses: [];
		local ProgramNode is prog: docPrograms:get(key: uri, default: ProgramNode(classes: emptyClasses));
		local Array of String is sym: extractSymbolAt(text: text, line0: line0, char0: char0);
		local String is qual: sym:get(index: 0, default: '');
		local String is word: sym:get(index: 1, default: '');
		if { word == '' } then { return ''; }

		local String is targetFile: '';
		local Int is targetLine: 0;

		if { qual != '' } then {
			local ClassInfo is qc: findClass(prog: prog, name: qual);
			if { qc:name != '' } then {
				local Int is mi: 0;
				while { targetFile == '' && mi < qc:members:length() } {
					local Member is m: qc:members:get(index: mi);
					if { m:name == word && m:line > 0 } then {
						targetFile: if({ m:sourceFile != '' }, { m:sourceFile }, { qc:sourceFile });
						targetLine: m:line;
					}
					mi: mi + 1;
				}
			}
		}

		if { targetFile == '' } then {
			local ClassInfo is cls: findClass(prog: prog, name: word);
			if { cls:name != '' && cls:sourceFile != '' && cls:line > 0 } then {
				targetFile: cls:sourceFile;
				targetLine: cls:line;
			}
		}

		if { targetFile == '' } then {
			local String is filePath: docPaths:get(key: uri, default: '');
			local Int is ci: 0;
			while { targetFile == '' && ci < prog:classes:length() } {
				local ClassInfo is c: prog:classes:get(index: ci);
				if { c:sourceFile == filePath } then {
					local Member is hit: findClassMember(cls: c, word: word);
					if { hit:line > 0 } then {
						targetFile: if({ hit:sourceFile != '' }, { hit:sourceFile }, { c:sourceFile });
						targetLine: hit:line;
					}
				}
				ci: ci + 1;
			}
		}

		if { targetFile == '' } then { return ''; }
		return "{\"uri\":{{Json:stringify(value: proto:pathToUri(filePath: targetFile))}},\"range\":{{proto:makeRangeJson(line1Based: targetLine, col1Based: 1, length: word:length())}}}";
	}

	local Function of Member is findClassMember(ClassInfo is cls, String is word){
		local Int is mi: 0;
		while { mi < cls:members:length() } {
			local Member is m: cls:members:get(index: mi);
			if { m:name == word && m:line > 0 } then { return m; }
			mi: mi + 1;
		}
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

		if { cPos > 0 && lineStr:byteAt(index: cPos - 1, default: 0) == 58 } then {
			local Int is rEnd: cPos - 1;
			local Int is rStart: rEnd;
			while { rStart > 0 && isIdentChar(b: lineStr:byteAt(index: rStart - 1, default: 0)) } { rStart: rStart - 1; }
			local String is receiverName: lineStr:substring(start: rStart, end: rEnd);
			if { receiverName != '' } then {
				local ClassInfo is rc: findClass(prog: prog, name: receiverName);
				if { rc:name != '' } then {
					times rc:members:length() { (Int is mi)
						local Member is m: rc:members:get(index: mi);
						local Int is kind: if({ m:kind == MemberKind:METHOD }, { 2 }, { 5 });
						items:add(item: proto:makeCompletionItemJson(label: m:name, kind: kind, detail: formatMemberSig(cls: rc, m: m)));
					}
				}
				return items;
			}
		}

		times SpecLanguageService:SPEC_KEYWORDS:length() { (Int is i)
			items:add(item: proto:makeCompletionItemJson(label: SpecLanguageService:SPEC_KEYWORDS:get(index: i), kind: 14, detail: 'keyword'));
		}
		times SpecLanguageService:SPEC_PRIMITIVES:length() { (Int is i)
			items:add(item: proto:makeCompletionItemJson(label: SpecLanguageService:SPEC_PRIMITIVES:get(index: i), kind: 7, detail: 'primitive type'));
		}
		times prog:classes:length() { (Int is ci)
			items:add(item: proto:makeCompletionItemJson(label: prog:classes:get(index: ci):name, kind: 7, detail: 'Class'));
		}
		return items;
	}
}
