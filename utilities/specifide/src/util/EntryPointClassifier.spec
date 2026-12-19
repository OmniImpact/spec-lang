#! Package specifide:util
#! Pure AST-based classifier determining whether a parsed Spec class is a runnable entry point.

## Uses `base:compiler:lexer:Lexer` and `base:compiler:parser:Parser` (headers-only)
## to detect runnable entry-point classes following the compiler's exact `init` rule.
Class is EntryPointClassifier{
	replace [String] is namespace: ['specifide', 'util'];

	merge [[String]] is using: [
		['base', 'compiler', 'ast', [ClassInfo, Member, MemberKind, Parameter, ProgramNode]],
		['base', 'compiler', 'lexer', Lexer],
		['base', 'compiler', 'parser', Parser],
		['base', 'sys', as File()],
		['specifide', 'model', [AppKind, EntryPointInfo]]
	];

	held local Function of Boolean is isTestOrNonClass(ClassInfo is cls){
		if { cls:declKind != 'Class' || cls:name == '' || cls:outerName != '' } then {
			return true;
		}
		local Boolean is isTest: false;
		times cls:baseClasses:length() { (Int is i)
			local String is base: cls:baseClasses:get(index: i);
			if { base == 'SpecUnitTest' } then {
				isTest: true;
			}
		}
		return isTest;
	}

	held local Function of Boolean is isMapTypeName(String is typeName){
		return typeName == 'Map' || typeName:startsWith(prefix: 'Map[');
	}

	held local Function of Boolean is isRunnableInit(Member is m){
		local Int is reqCount: 0;
		local Boolean is singleReqIsMap: false;
		times m:params:length() { (Int is i)
			local Parameter is p: m:params:get(index: i);
			if { !p:hasDefault && !p:isVariadic } then {
				reqCount: reqCount + 1;
				if { reqCount == 1 && EntryPointClassifier:isMapTypeName(typeName: p:paramType:name) } then {
					singleReqIsMap: true;
				}
			}
		}
		return reqCount == 0 || (reqCount == 1 && singleReqIsMap);
	}

	## Returns `true` when [cls] satisfies the compiler's entry-point `init` rule.
	held Function of Boolean is isRunnableClass(ClassInfo is cls){
		if { EntryPointClassifier:isTestOrNonClass(cls: cls) } then { return false; }
		local Boolean is sawInit: false;
		local Boolean is hasRunnableInit: false;
		times cls:members:length() { (Int is i)
			local Member is m: cls:members:get(index: i);
			if { m:kind == MemberKind:METHOD && m:name == 'init' } then {
				sawInit: true;
				if { EntryPointClassifier:isRunnableInit(m: m) } then {
					hasRunnableInit: true;
				}
			}
		}
		return !sawInit || hasRunnableInit;
	}

	## Parses [source] with headers-only mode and returns the first runnable class name, or `''`.
	held Function of String is detectRunnableClassName(String is source, String is filePath: ''){
		if { source:trim() == '' } then { return ''; }
		local Lexer is lex: (source: source as Str);
		lex:setSourceFile(file: filePath);
		local Parser is p: (tokens: []);
		p:setLexer(lexer: lex);
		p:setSourceFile(file: filePath);
		local ProgramNode is prog: p:parseProgramHeaders();
		local String is found: '';
		times prog:classes:length() { (Int is i)
			if { found == '' } then {
				local ClassInfo is cls: prog:classes:get(index: i);
				if { EntryPointClassifier:isRunnableClass(cls: cls) } then {
					found: cls:name;
				}
			}
		}
		return found;
	}

	## Detects whether [source] imports desktop GUI (`base:suit`/`SuitApp`) or screen-based TUI (`base:theo`/`TheoApp`).
	held Function of AppKind is detectAppKind(String is source){
		if { source:contains(needle: 'SuitApp') || source:contains(needle: "'suit'") || source:contains(needle: 'SuitView') } then {
			return AppKind:GUI;
		}
		if { source:contains(needle: 'TheoApp') || source:contains(needle: "'theo'") || source:contains(needle: 'TheoScreen') } then {
			return AppKind:THEO_TUI;
		}
		return AppKind:CLI_TUI;
	}

	## Reads [filePath] and returns an [EntryPointInfo] if it declares a runnable class.
	held Function of EntryPointInfo is classifyFile(
		String is filePath,
		String is relPath,
		Boolean is isManifestSource: false,
		String is labelOverride: ''
	){
		if { filePath == '' || !File:fileExists(path: filePath) } then {
			return EntryPointInfo();
		}
		local String is src: File:fileReadResult(path: filePath):unwrapOr(default: '');
		local String is clsName: EntryPointClassifier:detectRunnableClassName(source: src, filePath: filePath);
		if { clsName == '' && !isManifestSource } then {
			return EntryPointInfo();
		}
		local String is displayCls: if({ clsName != '' }, { clsName }, { relPath });
		local String is label: if({ labelOverride != '' }, { labelOverride }, { "{{displayCls}} ({{relPath}})" });
		return EntryPointInfo(
			filePath: filePath,
			relPath: relPath,
			className: clsName,
			label: label,
			isManifestSource: isManifestSource,
			appKind: EntryPointClassifier:detectAppKind(source: src)
		);
	}
}
