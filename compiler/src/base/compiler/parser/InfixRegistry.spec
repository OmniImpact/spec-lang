#! Package base:compiler:parser
#! Read-only-after-freeze registry of `as Function` infix signatures and
#! per-class `as Class()` provider chains, built at the end of Pass 1 and
#! shared across parallel Pass 2 body-parsing workers.

Class is InfixRegistry{
	replace [String] is namespace: ['base', 'compiler', 'parser'];

	merge [[String]] is using: [
		['base', 'compiler', 'lexer', [Lexer, Keyword]],
		['base', 'compiler', 'ast', [ClassInfo, Member, MemberKind, Parameter, ProgramNode]],
		['base', 'compiler', 'parser', [InfixSignature, Parser]],
		['base', 'data', ToolchainConfig],
		['base', 'struct', Map],
		['base', 'sys', [File, Dir, Thread, as Process()]],
		['base', 'sys', 'thread', Mutex]
	];

	## Thread-safe lazy cache of built-in `as Function` signatures parsed once from
	## `stdlib/src/base/sys/{Conditional,Loops}.spec` headers for standalone single-file callers.
	held Mutex is builtinInitLock: ();
	held |Boolean| is builtinLoaded: false;
	held |Int| is builtinInitOwnerTid: -1;
	held Map[String, [InfixSignature]] is builtinCache: Map();

	## Provider class key (`ns:ClassName`) -> all `as Function` overloads declared on that provider.
	local Map of [InfixSignature] is providerSignatures: Map();

	## Importing class key (`ns:ClassName`) -> resolved provider class keys in scope
	## (including direct `as Provider()` imports, inherited imports, and self).
	local Map of [String] is classProviders: Map();

	## Frozen flag (maps are frozen via Process:mapFreeze before parallel Pass 2).
	local Boolean is frozen: false;

	replace Function is init(){
		providerSignatures: Map();
		classProviders: Map();
		frozen: false;
	}

	## Records an `as Function` signature declared on [providerKey].
	Function is addProviderSignature(String is providerKey, InfixSignature is sig){
		local [InfixSignature] is empty: [];
		if { providerSignatures:has(key: providerKey) } then {
			local [InfixSignature] is list: providerSignatures:get(key: providerKey, default: empty);
			list:push(item: sig);
		} else {
			providerSignatures:set(key: providerKey, value: [sig]);
		}
	}

	## Records the resolved list of provider class keys available in [classKey].
	Function is setClassProviders(String is classKey, [String] is providers){
		classProviders:set(key: classKey, value: providers);
	}

	## Freezes internal maps for lock-free concurrent reads during parallel Pass 2.
	Function is freeze(){
		if { !frozen } then {
			Process:mapFreeze(m: providerSignatures);
			Process:mapFreeze(m: classProviders);
			frozen: true;
		}
	}

	## True when no `as Function` signatures are registered anywhere in the program.
	Function of Boolean is isEmpty(){
		return providerSignatures:length() == 0;
	}

	## Returns all `as Function` overloads named [name] visible in [classKey].
	Function of [InfixSignature] is lookupInfix(String is classKey, String is name){
		local [InfixSignature] is out: [];
		if { providerSignatures:length() == 0 || classKey == '' } then {
			return out;
		}
		local [String] is emptyProv: [];
		if { !classProviders:has(key: classKey) } then {
			return out;
		}
		local [String] is providers: classProviders:get(key: classKey, default: emptyProv);
		local [InfixSignature] is emptySigs: [];
		local Int is pi: 0;
		while { pi < providers:length() } {
			local String is pKey: providers:get(index: pi);
			if { providerSignatures:has(key: pKey) } then {
				local [InfixSignature] is sigs: providerSignatures:get(key: pKey, default: emptySigs);
				local Int is si: 0;
				while { si < sigs:length() } {
					local InfixSignature is sig: sigs:get(index: si);
					if { sig:name == name } then {
						out:push(item: sig);
					}
					si++;
				}
			}
			pi++;
		}
		return out;
	}

	## True when [name] resolves to at least one `as Function` overload in [classKey].
	Function of Boolean is hasInfix(String is classKey, String is name){
		if { providerSignatures:length() == 0 || classKey == '' } then {
			return false;
		}
		if { !classProviders:has(key: classKey) } then {
			return false;
		}
		local [String] is emptyProv: [];
		local [String] is providers: classProviders:get(key: classKey, default: emptyProv);
		local [InfixSignature] is emptySigs: [];
		local Int is pi: 0;
		while { pi < providers:length() } {
			local String is pKey: providers:get(index: pi);
			if { providerSignatures:has(key: pKey) } then {
				local [InfixSignature] is sigs: providerSignatures:get(key: pKey, default: emptySigs);
				local Int is si: 0;
				while { si < sigs:length() } {
					if { sigs:get(index: si):name == name } then {
						return true;
					}
					si++;
				}
			}
			pi++;
		}
		return false;
	}

	local held Function is collectHeaderInfix(ClassInfo is c, Map[String, [InfixSignature]] is cache){
		times c:members:length() { (Int is mi)
			local Member is m: c:members:get(index: mi);
			if { m:kind == MemberKind:CLASS } then {
				InfixRegistry:collectHeaderInfix(c: m:nestedClass, cache: cache);
			}
			if { m:kind == MemberKind:METHOD && m:hasModifier(kw: Keyword:AS) } then {
				local Int is minArity: 0;
				local Int is maxArity: m:params:length();
				local [String] is paramNames: [];
				local [Boolean] is paramIsFn: [];
				times maxArity { (Int is pi)
					local Parameter is p: m:params:get(index: pi);
					if { !p:hasDefault && !p:isVariadic } then {
						minArity: minArity + 1;
					}
					paramNames:push(item: p:name);
					paramIsFn:push(item: p:paramType:name == 'Function');
				}
				local InfixSignature is sig: (
					name: m:name,
					minArity: minArity,
					maxArity: maxArity,
					paramNames: paramNames,
					paramIsFunction: paramIsFn
				);
				local [InfixSignature] is empty: [];
				if { cache:has(key: m:name) } then {
					cache:get(key: m:name, default: empty):push(item: sig);
				} else {
					cache:set(key: m:name, value: [sig]);
				}
			}
		}
	}

	local held Function is loadProviderFileHeaders(String is path, Map[String, [InfixSignature]] is cache){
		local File is fs: ();
		if { !fs:fileExists(path: path) } then { return; }
		local String is src: fs:fileRead(path: path, default: '');
		if { src == '' } then { return; }
		local Lexer is lexer: (source: src);
		lexer:setSourceFile(file: path);
		local Parser is parser: (tokens: []);
		parser:setLexer(lexer: lexer);
		parser:setSourceFile(file: path);
		local ProgramNode is prog: parser:parseProgramHeaders();
		times prog:classes:length() { (Int is ci)
			InfixRegistry:collectHeaderInfix(c: prog:classes:get(index: ci), cache: cache);
		}
	}

	local held Function of String is resolveStdlibSrcDir(){
		local File is fs: ();
		if { fs:fileExists(path: 'stdlib/src/base/sys/Conditional.spec') } then {
			return 'stdlib/src';
		}
		local Dir is dir: ();
		local String is exe: dir:exePath();
		local Int is binIdx: exe:indexOf(search: '/bin/', default: -1);
		if { binIdx > 0 } then {
			local String is cand: "{{exe:substring(start: 0, end: binIdx)}}/stdlib/src";
			if { fs:fileExists(path: "{{cand}}/base/sys/Conditional.spec") } then {
				return cand;
			}
		}
		return ToolchainConfig:resolveStdlibDir(projectDir: '.');
	}

	local held Function is ensureBuiltinInfixLoaded(){
		local Thread is th: ();
		local Int is tid: th:currentId();
		if { InfixRegistry:builtinInitOwnerTid:get() == tid } then { return; }
		InfixRegistry:builtinInitLock:lock();
		if { !InfixRegistry:builtinLoaded:get() } then {
			InfixRegistry:builtinInitOwnerTid:set(value: tid);
			local String is stdlibDir: InfixRegistry:resolveStdlibSrcDir();
			if { stdlibDir != '' } then {
				InfixRegistry:loadProviderFileHeaders(path: "{{stdlibDir}}/base/sys/Conditional.spec", cache: InfixRegistry:builtinCache);
				InfixRegistry:loadProviderFileHeaders(path: "{{stdlibDir}}/base/sys/Loops.spec", cache: InfixRegistry:builtinCache);
			}
			Process:mapFreeze(m: InfixRegistry:builtinCache);
			InfixRegistry:builtinLoaded:set(value: true);
			InfixRegistry:builtinInitOwnerTid:set(value: -1);
		}
		InfixRegistry:builtinInitLock:unlock();
	}

	## Fallback built-in `as Function` signatures inherited from `Class`
	## (`Conditional` and `Loops`), lazily parsed once from stdlib headers into a frozen
	## in-memory cache for standalone single-file `Parser` callers (`speclint`, `speclsp`, parser tests).
	Function of [InfixSignature] is lookupBuiltinInfix(String is name){
		if { !InfixRegistry:builtinLoaded:get() } then {
			local Thread is th: ();
			if { InfixRegistry:builtinInitOwnerTid:get() == th:currentId() } then {
				return [];
			}
			InfixRegistry:ensureBuiltinInfixLoaded();
		}
		local [InfixSignature] is empty: [];
		return InfixRegistry:builtinCache:get(key: name, default: empty);
	}
}
