#! Package base:compiler:loader
#! Resolves and loads multi-file package imports across the Spec project
#! and standard library.
##
## Loads the root source file, walks its `using` declarations (array-form
## package paths, wildcard stdlib groups, and plain file paths), and
## produces one unified ProgramNode: source classes plus every loaded
## floor/lib class — the FULL class set the code generator's registries
## require. Group fragments merge into their targets after loading.

Class is Loader{
	replace [String] is namespace: ['base', 'compiler', 'loader'];

	merge [[String]] is using: [
		['base', 'sys', as File()],
		['base', 'sys', as Dir()],
		['base', 'sys', as Process()],
		['base', 'sys', as Uri()],
		['base', 'compiler', 'ast', [AstBinaryCodec, ProgramNode, ClassInfo, Member, MemberKind, NamedArg, Expression, Parameter, Statement, CallData, Type]],
		['base', 'compiler', 'ir', [LibCachePolicy, as PackageCacheKey()]],
		['base', 'compiler', 'lexer', Lexer],
		['base', 'compiler', 'loader', ScopeSpecializer],
		['base', 'compiler', 'parser', [Parser, InfixRegistry]],
		['base', 'compiler', 'plugin', [PluginRegistry, PluginScopeMap]],
		['base', 'struct', [Array, Map]],
		['base', 'iterator'],
		['base', 'compiler', [Error, ErrorCode, ErrorText]],
		['base', 'sys', SourceLocation],
		['base', 'compiler', 'loader', [InstanceImportSynthesizer, Pass2BodyParser, SpeciWaveDecoder, SpeciWaveItem]],
		['base', 'core', SpecError],
		['base', 'sys', 'thread', ThreadScope]
	];

	local Map of String is loadedFiles: Map();
	local String is rootInputPath: '';
	local [ClassInfo] is loadedClasses: [];
	local Map of String is seenClassNames: Map();
	local [String] is parseErrors: [];
	local [Error] is diagnosticErrors: [];
	local ErrorText is errText: ();
	local [String] is extraSourceDirs: [];
	local InfixRegistry is lastInfixRegistry: ();
	local PluginRegistry is plugins: ();
	local PluginScopeMap is pluginScopes: ();
	String is astCacheDir: '';
	String is astCacheCompilerId: '';
	String is astCacheFlags: '';
	Int is astCacheHits: 0;
	local Map of Boolean is astCacheHitFiles: Map();
	local Map of String is pendingAstCacheKeys: Map();
	local Map of String is memLibAstCache: Map();
	local Map of String is diskSpeciBlobs: Map();
	[String] is libDirs: [];
	local [String] is libDirPrefixes: [];
	local String is lastScanInputDir: '';
	local Map of Boolean is scannedDirs: Map();
	local Map of ClassInfo is loadedByName: Map();
	local Map of ClassInfo is loadedByFull: Map();
	local Map of SpeciWaveItem is waveDecoded: Map();
	local Int is waveThreads: 1;
	local Boolean is suppressAstCache: false;

	## Returns the map of parsed source paths to their pending `.speci` cache keys.
	Function of Map of String is getPendingAstCacheKeys(){
		return pendingAstCacheKeys;
	}

	## True when the in-memory library AST cache already holds an entry for [normKey].
	Function of Boolean is hasMemLibAst(String is normKey){
		return memLibAstCache:has(key: normKey);
	}

	## Promotes a disk `.speci` blob for [normKey] into the in-memory library AST cache.
	## Returns true if a disk blob existed and was promoted.
	Function of Boolean is promoteDiskSpeciToMem(String is normKey){
		if { !diskSpeciBlobs:has(key: normKey) } then { return false; }
		memLibAstCache:set(key: normKey, value: diskSpeciBlobs:get(key: normKey, default: ''));
		return true;
	}

	## Stores an encoded `.speci` blob in the in-memory library AST cache for [normKey].
	Function is cacheMemLibAst(String is normKey, String is blob){
		memLibAstCache:set(key: normKey, value: blob);
	}

	## Sets the [PluginRegistry] forwarded to every [Parser] invoked by this loader.
	Function is setPlugins(PluginRegistry is plugins){
		:plugins: plugins;
		pluginScopes:setDefault(reg: plugins);
	}

	## Sets the per-source-root [PluginScopeMap] forwarded to every [Parser] invoked by this loader.
	Function is setPluginScopes(PluginScopeMap is scopes){
		pluginScopes: scopes;
		plugins: scopes:defaultPlugins;
	}

	local Function of String is astFlagsForFile(String is filePath){
		local String is psig: pluginScopes:forFile(filePath: filePath):pluginSignature();
		if { psig == '' } then { return astCacheFlags; }
		return "{{astCacheFlags}}|p={{psig}}";
	}

	replace Function is init(){
		loadedFiles: Map();
		loadedClasses: [];
		loadedByName: Map();
		loadedByFull: Map();
		seenClassNames: Map();
		parseErrors: [];
		diagnosticErrors: [];
		extraSourceDirs: [];
		lastInfixRegistry: InfixRegistry();
		astCacheHits: 0;
		astCacheHitFiles: Map();
		pendingAstCacheKeys: Map();
		memLibAstCache: Map();
		diskSpeciBlobs: Map();
		libDirs: [];
		libDirPrefixes: [];
		lastScanInputDir: '';
	}

	Function of [String] is getParseErrors(){
		return parseErrors;
	}

	Function of [Error] is getDiagnosticErrors(){
		return diagnosticErrors;
	}

	## Returns the [InfixRegistry] built during Pass 1 of the most recent load.
	Function of InfixRegistry is getInfixRegistry(){
		return lastInfixRegistry;
	}

	## Returns extra source directories registered on this loader.
	Function of [String] is getExtraSourceDirs(){
		return extraSourceDirs;
	}

	## Releases loaded class lists and tracking maps after program assembly.
	Function is cleanup(){
		loadedFiles: Map();
		loadedClasses: [];
		loadedByName: Map();
		loadedByFull: Map();
		seenClassNames: Map();
		parseErrors: [];
		diagnosticErrors: [];
		extraSourceDirs: [];
		lastInfixRegistry: InfixRegistry();
		astCacheHits: 0;
		astCacheHitFiles: Map();
		pendingAstCacheKeys: Map();
		memLibAstCache: Map();
		diskSpeciBlobs: Map();
		libDirs: [];
		libDirPrefixes: [];
		lastScanInputDir: '';
		indexBuilt: false;
	}

	## Resets per-program loading state for the next batch file while preserving
	## [memLibAstCache], [libDirs], source directories, and the scan index when
	## the input directory is unchanged.
	Function is resetForNextProgram(String is nextRootPath){
		loadedFiles: Map();
		loadedClasses: [];
		loadedByName: Map();
		loadedByFull: Map();
		seenClassNames: Map();
		parseErrors: [];
		diagnosticErrors: [];
		lastInfixRegistry: InfixRegistry();
		astCacheHits: 0;
		astCacheHitFiles: Map();
		pendingAstCacheKeys: Map();
		diskSpeciBlobs: Map();
		if { dirOf(path: nextRootPath) != lastScanInputDir } then {
			indexBuilt: false;
		}
	}

	## Normalizes [rawPath] for consistent cache and library-prefix lookups.
	Function of String is normPathKey(String is rawPath){
		return LibCachePolicy:normPath(rawPath: rawPath);
	}

	## Configures library source directories eligible for in-memory AST caching.
	String is entryFilePath: '';

	Function is setLibDirs([String] is dirs){
		libDirs: dirs;
		libDirPrefixes: LibCachePolicy:normalizeDirPrefixes(libDirs: dirs);
	}

	## Returns true when [filePath] belongs to stdlib or any configured library directory.
	Function of Boolean is isLibraryPath(String is filePath){
		if { entryFilePath != '' && LibCachePolicy:normPath(rawPath: filePath) == entryFilePath } then {
			return false;
		}
		return LibCachePolicy:isLibraryPath(rawPath: filePath, libDirPrefixes: libDirPrefixes);
	}

	## Adds an explicit source directory to scan for packages and modules.
	Function is addSourceDir(String is dir){
		if { dir != '' } then {
			extraSourceDirs:push(item: dir);
		}
	}

	## Sets explicit source directories to scan for packages and modules.
	Function is setSourceDirs([String] is dirs){
		extraSourceDirs: dirs;
	}

	## Recursively reads, tokenizes, and parses a source file and its transitive dependencies.
	##
	## @param filePath: Path to target `.spec` file.
	Function is loadFile(String is filePath){
		if { loadedFiles:has(key: filePath) } then {
			return;
		}
		loadedFiles:set(key: filePath, value: 'true');
		if { waveDecoded:has(key: filePath) } then {
			local SpeciWaveItem is it: waveDecoded:get(key: filePath, default: SpeciWaveItem());
			waveDecoded:remove(key: filePath);
			applyWaveItem(it: it);
			return;
		}

		local Boolean is isLib: isLibraryPath(filePath: filePath);
		local String is normKey: if({ isLib }, { normPathKey(rawPath: filePath) }, { '' });
		if { !suppressAstCache && isLib && memLibAstCache:has(key: normKey) } then {
			local String is memRaw: memLibAstCache:get(key: normKey, default: '');
			local [ClassInfo] is memClasses: AstBinaryCodec():decodeClasses(data: memRaw);
			if { memClasses:length() > 0 } then {
				astCacheHitFiles:set(key: filePath, value: true);
				astCacheHits: astCacheHitFiles:length();
				range 0 memClasses:length() { (Int is mci)
					registerLoadedClass(c: memClasses:get(index: mci), filePath: filePath);
				}
				return;
			}
		}

		if { !fileExists(path: filePath) } then {
			local Error is notFoundErr: (
				code: ErrorCode:LOAD_ERROR,
				message: errText:errModuleFileNotFound(path: filePath),
				location: SourceLocation(file: filePath, line: 0, col: 0, length: 0)
			);
			diagnosticErrors:push(item: notFoundErr);
			parseErrors:push(item: notFoundErr:toString());
			return;
		}

		local String is src: fileRead(path: filePath, default: '');
		if { astCacheDir != '' && astCacheCompilerId != '' } then {
			local String is fKey: PackageCacheKey:fileAstCacheKey(
				compilerId: astCacheCompilerId, flagsKey: astFlagsForFile(filePath: filePath), filePath: filePath, source: src
			);
			local String is cachePath: "{{astCacheDir}}/{{fKey}}.speci";
			if { fileExists(path: cachePath) } then {
				local String is rawAst: fileRead(path: cachePath, default: '');
				local [ClassInfo] is cachedClasses: AstBinaryCodec():decodeClasses(data: rawAst);
				if { cachedClasses:length() > 0 } then {
					if { isLib && normKey != '' } then {
						diskSpeciBlobs:set(key: normKey, value: rawAst);
					}
					astCacheHitFiles:set(key: filePath, value: true);
					astCacheHits: astCacheHitFiles:length();
					range 0 cachedClasses:length() { (Int is cci)
						registerLoadedClass(c: cachedClasses:get(index: cci), filePath: filePath);
					}
					return;
				}
			}
			pendingAstCacheKeys:set(key: filePath, value: fKey);
		}
		parseFileHeadersFromSource(filePath: filePath, src: src);
	}

	local Function is parseFileHeadersFromSource(String is filePath, String is src){
		local Lexer is lexer: (source: src);
		lexer:setSourceFile(file: filePath);
		local Parser is parser: (tokens: []);
		parser:setPlugins(plugins: pluginScopes:forFile(filePath: filePath));
		parser:setLexer(lexer: lexer);
		parser:setSourceFile(file: filePath);
		local ProgramNode is prog: parser:parseProgramHeaders();
		if { lexer:hasErrors() } then {
			local [Error] is lexErrors: lexer:getErrors();
			times lexErrors:length() { (Int is lei)
				local Error is le: lexErrors:get(index: lei);
				diagnosticErrors:push(item: le);
				parseErrors:push(item: le:toString());
			}
		}
		if { parser:hasErrors() } then {
			local [Error] is parseErrs: parser:getErrors();
			times parseErrs:length() { (Int is pei)
				local Error is pe: parseErrs:get(index: pei);
				diagnosticErrors:push(item: pe);
				parseErrors:push(item: pe:toString());
			}
		}

		range 0 prog:classes:length() { (Int is pci)
			registerLoadedClass(c: prog:classes:get(index: pci), filePath: filePath);
		}
	}

	local Function is applyWaveItem(SpeciWaveItem is it){
		if { !it:exists } then {
			local Error is notFoundErr: (
				code: ErrorCode:LOAD_ERROR,
				message: errText:errModuleFileNotFound(path: it:filePath),
				location: SourceLocation(file: it:filePath, line: 0, col: 0, length: 0)
			);
			diagnosticErrors:push(item: notFoundErr);
			parseErrors:push(item: notFoundErr:toString());
			return;
		}
		if { it:hit } then {
			if { !it:memHit && it:isLib && it:normKey != '' } then {
				diskSpeciBlobs:set(key: it:normKey, value: it:rawSpeci);
			}
			astCacheHitFiles:set(key: it:filePath, value: true);
			astCacheHits: astCacheHitFiles:length();
			range 0 it:classes:length() { (Int is cci)
				registerLoadedClass(c: it:classes:get(index: cci), filePath: it:filePath);
			}
			return;
		}
		if { it:fKey != '' } then {
			pendingAstCacheKeys:set(key: it:filePath, value: it:fKey);
		}
		parseFileHeadersFromSource(filePath: it:filePath, src: it:source);
	}

	local Function is registerLoadedClass(ClassInfo is c, String is filePath){
		c:sourceFile: filePath;
		times c:members:length() { (Int is mi)
			local Member is m: c:members:get(index: mi);
			m:setSourceFile(file: filePath);
			if { m:kind == MemberKind:CLASS } then {
				m:nestedClass:setSourceFile(file: filePath);
			}
		}
		local String is qName: c:namespaceJoined() . ':' . c:name;
		local Boolean is dup: seenClassNames:has(key: qName);
		if { !dup } then {
			seenClassNames:set(key: qName, value: 'true');
			loadedClasses:push(item: c);
			loadedByFull:set(key: qName, value: c);
			if { !loadedByName:has(key: c:name) } then {
				loadedByName:set(key: c:name, value: c);
			}
		}
		:collectImportsFromClass(c: c);
	}

	local Function is prefetchPathsWithScope([String] is rawPaths, ThreadScope is scope, Int is threads){
		if { threads <= 1 || astCacheDir == '' || astCacheCompilerId == '' } then { return; }
		local [String] is todo: [];
		local Map of Boolean is seen: Map();
		each rawPaths { (String is p)
			if { p != '' && !loadedFiles:has(key: p) && !waveDecoded:has(key: p) && !seen:has(key: p) } then {
				seen:set(key: p, value: true);
				todo:push(item: p);
			}
		}
		if { todo:length() < 8 } then { return; }
		local [SpeciWaveItem] is items: SpeciWaveDecoder():decodeWave(
			wave: todo, astCacheDir: astCacheDir, compId: astCacheCompilerId,
			flags: astCacheFlags, libDirPrefixes: libDirPrefixes,
			memLibAstCache: memLibAstCache, scope: scope, threads: threads,
			entryFilePath: entryFilePath
		);
		each items { (SpeciWaveItem is it)
			waveDecoded:set(key: it:filePath, value: it);
		}
	}

	local Function is collectUsingTargetNames(Expression is expr, [String] is outNames){
		match expr when [
			Expression:Ident: local Function(String is nm){ outNames:push(item: nm); },
			Expression:UsingAs: local Function(String is clsName, [NamedArg] is _a){ outNames:push(item: clsName); },
			Expression:Cast: local Function(Expression is inner, String is _target, [Expression] is _args){
				collectUsingTargetNames(expr: inner, outNames: outNames);
			},
			Expression:ArrayLit: local Function([Expression] is items){
				each items { (Expression is sub)
					collectUsingTargetNames(expr: sub, outNames: outNames);
				}
			},
			else: {}
		]
	}

	local Function is collectPrefetchTargetNames(
		ClassInfo is c,
		Boolean is useSurfaceFilter,
		Map of Boolean is surfSet,
		[String] is outNames
	){
		times c:members:length() { (Int is mi)
			local Member is m: c:members:get(index: mi);
			if { m:name == 'using' && m:hasInit } then {
				if { !useSurfaceFilter } then {
					collectUsingTargetNames(expr: m:initExpr, outNames: outNames);
				} else {
					match m:initExpr when [
						Expression:ArrayLit: local Function([Expression] is items){
							each items { (Expression is it)
								match it when [
									Expression:ArrayLit: local Function([Expression] is subItems){
										if { usingEntryMatchesSurface(subItems: subItems, surfSet: surfSet) } then {
											local [Expression] is filt: filterSurfaceUsingEntry(subItems: subItems, surfSet: surfSet);
											each filt { (Expression is fseg)
												collectUsingTargetNames(expr: fseg, outNames: outNames);
											}
										}
									},
									else: {}
								]
							}
						},
						else: {}
					]
				}
			}
		}
	}

	local Function is prefetchClassImports(ClassInfo is c, Boolean is useSurfaceFilter, Map of Boolean is surfSet){
		if { waveThreads <= 1 || astCacheDir == '' || astCacheCompilerId == '' } then { return; }
		local [String] is names: [];
		collectPrefetchTargetNames(c: c, useSurfaceFilter: useSurfaceFilter, surfSet: surfSet, outNames: names);
		if { names:length() < 8 } then { return; }
		if { !indexBuilt } then { :buildScanIndex(); }
		local [String] is candPaths: [];
		each names { (String is nm)
			local Array of String is cands: :candidatesFor(className: nm);
			cands:each(action: local Function(String is cp){ candPaths:push(item: cp); });
		}
		local [String] is todo: [];
		local Map of Boolean is seen: Map();
		each candPaths { (String is p)
			if { p != '' && !loadedFiles:has(key: p) && !waveDecoded:has(key: p) && !seen:has(key: p) } then {
				seen:set(key: p, value: true);
				todo:push(item: p);
			}
		}
		if { todo:length() < 8 } then { return; }
		local Int is wt: waveThreads;
		ThreadScope:open(
			body: local Function(ThreadScope is subScope){
				prefetchPathsWithScope(rawPaths: todo, scope: subScope, threads: wt);
			},
			onError: local Function of Boolean(SpecError is _e){ return false; }
		);
	}

	local Function of Boolean is usingEntryMatchesSurface([Expression] is subItems, Map of Boolean is surfSet){
		if { subItems:length() == 0 } then { return true; }
		local Boolean is hasExplicitTarget: false;
		local Boolean is matched: false;
		each subItems { (Expression is seg)
			match seg when [
				Expression:StringLit: local Function(String is v){
					if { v == '*' } then { matched: true; }
				},
				Expression:Ident: local Function(String is nm){
					hasExplicitTarget: true;
					if { surfSet:has(key: nm) } then { matched: true; }
				},
				Expression:UsingAs: local Function(String is _cn, [NamedArg] is _a){
					matched: true;
				},
				Expression:Cast: local Function(Expression is _ci, String is _ct, [Expression] is _ca){
					matched: true;
				},
				Expression:ArrayLit: local Function([Expression] is grp){
					hasExplicitTarget: true;
					each grp { (Expression is g)
						match g when [
							Expression:Ident: local Function(String is gnm){
								if { surfSet:has(key: gnm) } then { matched: true; }
							},
							Expression:UsingAs: local Function(String is _gcn, [NamedArg] is _ga){
								matched: true;
							},
							Expression:Cast: local Function(Expression is _gci, String is _gct, [Expression] is _gca){
								matched: true;
							},
							else: {}
						]
					}
				},
				else: {}
			]
		}
		return !hasExplicitTarget || matched;
	}

	local Function of [Expression] is filterSurfaceUsingEntry([Expression] is subItems, Map of Boolean is surfSet){
		local [Expression] is out: [];
		local Boolean is keepWholeEntry: false;
		each subItems { (Expression is seg)
			match seg when [
				Expression:ArrayLit: local Function([Expression] is grp){
					local [Expression] is kept: [];
					each grp { (Expression is g)
						local Boolean is keepG: match(on: g, when: [
							Expression:Ident: local Function of Boolean(String is gnm){
								if { !surfSet:has(key: gnm) } then { return false; }
								if { :candidatesFor(className: gnm):length() == 0 } then {
									keepWholeEntry: true;
								}
								return true;
							},
							Expression:UsingAs: local Function of Boolean(String is _gcn, [NamedArg] is _ga){ return true; },
							else: { true }
						]);
						if { keepG } then { kept:push(item: g); }
					}
					if { kept:length() > 0 } then {
						out:push(item: Expression:ArrayLit(items: kept));
					}
				},
				else: { out:push(item: seg); }
			]
		}
		if { keepWholeEntry } then { return subItems; }
		return out;
	}

	## Gathers and loads all `using` imports declared in a class definition.
	## When [c] was loaded from a cached `bodiesOmitted` `.speci` with [surfaceDeps],
	## implementation-only `using` entries are skipped for demand-driven lazy loading.
	##
	## @param c: Target [ClassInfo] definition.
	Function is collectImportsFromClass(ClassInfo is c){
		local Boolean is useSurfaceFilter: c:bodiesOmitted && c:hasSurfaceDeps;
		local Map of Boolean is surfSet: Map();
		if { useSurfaceFilter } then {
			each c:surfaceDeps { (String is sd) surfSet:set(key: sd, value: true); }
		}
		prefetchClassImports(c: c, useSurfaceFilter: useSurfaceFilter, surfSet: surfSet);
		local Int is mi: 0;
		while { mi < c:members:length() } {
			local Member is m: c:members:get(index: mi);
			if { m:kind == MemberKind:CLASS } then {
				:collectImportsFromClass(c: m:nestedClass);
			}
			if { m:name == 'using' && m:hasInit } then {
				match m:initExpr when [
					Expression:ArrayLit: local Function([Expression] is items){
						local Int is ii: 0;
						while { ii < items:length() } {
							local Boolean is handled: match(on: items:get(index: ii), when: [
								Expression:ArrayLit: local Function([Expression] is subItems){
									if { !useSurfaceFilter } then {
										:loadArrayFormUsing(items: subItems, c: c);
									} else if { usingEntryMatchesSurface(subItems: subItems, surfSet: surfSet) } then {
										local [Expression] is filtered: filterSurfaceUsingEntry(subItems: subItems, surfSet: surfSet);
										:loadArrayFormUsing(items: filtered, c: c);
									}
									return true;
								},
								else: { false }
							]);
							if { !handled } then {
								parseErrors:push(item: errText:errMalformedImport(className: c:name));
							}
							ii++;
						}
					},
					else: {}
				]
			}
			mi++;
		}
		# Also load same-package base classes so `Class of Base is Sub` with
		# `merge [[String]] is using:` resolves Base's file and inherited imports
		# even when Base is not explicitly listed in Sub's `using`.
		local Array of String is ownNs: c:namespaceSegments();
		if { ownNs:length() > 0 } then {
			each c:baseClasses { (String is baseName)
				if { baseName != '' && baseName != 'Class' && baseName != 'Enum' && baseName != 'Any' && :findLoadedClass(name: baseName):name == '' } then {
					:tryLoadSamePackageBase(parts: ownNs, termClass: baseName);
				}
			}
		}
	}

	## Attempts to load [termClass] from the same namespace [parts] as an
	## inheriting subclass without emitting an error if [termClass] lives
	## elsewhere (e.g., later in the same file or in another package).
	Function is tryLoadSamePackageBase(Array of String is parts, String is termClass){
		if { !indexBuilt } then {
			:buildScanIndex();
		}
		local String is nsJoined: '';
		parts:each(action: local Function(String is seg){
			if { nsJoined == '' } then {
				nsJoined: seg;
			} else {
				nsJoined: nsJoined . ':' . seg;
			}
		});
		if { :provides(nsJoined: nsJoined, className: termClass) } then {
			return;
		}
		local Array of String is cands: :candidatesFor(className: termClass);
		local Boolean is resolved: false;
		cands:each(action: local Function(String is cand){
			if { !resolved && !loadedFiles:has(key: cand) } then {
				local Int is classBefore: loadedClasses:length();
				:loadFile(filePath: cand);
				if { :providesFrom(startIdx: classBefore, nsJoined: nsJoined, className: termClass) } then {
					resolved: true;
				} else {
					:unloadClassesFrom(index: classBefore);
					loadedFiles:remove(key: cand);
				}
			}
		});
	}

	## Resolves one array-form using entry against the scan roots (the spec
	## executable's directory and the input file's directory). String segments
	## name the package; the last element being a bare class identifier loads
	## that one class, a string loads the whole package directory.
	## The scan map: class name -> ';'-joined candidate file paths. Built
	## once from the two scan trees (the input file's tree first, then the
	## executable's tree), so an import is a single map lookup and the
	## namespace check at load time is the acceptance test.
	local Map of Array of String is classPaths: Map();

	## Package directories seen while scanning: dir path -> ';'-joined
	## .spec names. The wildcard form (a using entry without a trailing
	## class) resolves through this: everything in the PACKAGE — the
	## classes whose declared namespace matches — loads from here.
	local Map of Array of String is packageDirs: Map();

	## True once [buildScanIndex] has run.
	local Boolean is indexBuilt: false;

	## True once the fallback scan of the executable prefix and cwd (`.`) has run.
	local Boolean is fallbackScanned: false;

	## Builds the scan map. Two trees, per the resolution model:
	##
	## 1. The directory of the .spec file being compiled, recursively.
	## 2. The directory of the spec executable, recursively — plus its
	##    parent when the executable sits in a bin/-style layout (its own
	##    directory holds no .spec content; the sources live at the prefix).
	##
	## Descent prunes locations with no .spec files or directories and
	## skips dot-directories. The namespace declared inside a file — not
	## its path — determines the package it provides; the map only says
	## where to find candidates, and resolution verifies the namespace.
	Function is buildScanIndex(){
		classPaths: Map();
		packageDirs: Map();
		scannedDirs: Map();
		fallbackScanned: false;
		# 0. User-configured source directories (highest priority project roots).
		each extraSourceDirs { (String is d)
			if { d != '' } then {
				:scanTree(dir: d, depth: 0);
			}
		}
		# 1. The input file's tree (project packages override).
		local String is inDir: :dirOf(path: rootInputPath);
		if { inDir != '' } then {
			:scanTree(dir: inDir, depth: 0);
		}
		# 2. If no explicit source dirs were configured, scan the executable's tree immediately.
		if { extraSourceDirs:length() == 0 } then {
			:scanExeTree();
		}
		lastScanInputDir: inDir;
		indexBuilt: true;
	}

	local Function is scanExeTree(){
		local String is exeDir: Dir:exeDir();
		local Int is before: classPaths:keys():length();
		local Int is indexed: before;
		while { indexed == before && exeDir != '' && exeDir != '/' && exeDir != '\\' && !exeDir:endsWith(suffix: ':') } {
			:scanTree(dir: exeDir, depth: 0);
			indexed: classPaths:keys():length();
			if { indexed == before } then {
				exeDir: :dirOf(path: exeDir);
			}
		}
	}

	local Function is ensureFallbackScan(){
		if { fallbackScanned } then { return; }
		fallbackScanned: true;
		:scanTree(dir: '.', depth: 0);
	}

	## Recursively collects .spec files under [dir] into the scan map.
	## Descends only into directories that list entries (the floor's
	## dirList returns empty for files, pruning them naturally), skips
	## dot-directories, and stops at [depth] 32.
	##
	## @param dir: Directory to scan.
	## @param depth: Current recursion depth.
	Function is scanTree(String is dir, Int is depth){
		if { depth > 32 } then {
			return;
		}
		local String is normDir: normPathKey(rawPath: dir);
		if { scannedDirs:has(key: normDir) } then {
			return;
		}
		scannedDirs:set(key: normDir, value: true);
		local Array of String is entries: Dir:dirList(path: dir);
		entries:each(action: local Function(String is name){
			if { name:startsWith(prefix: '.') } then {
				return;
			}
			local String is child: "{{dir}}/{{name}}";
			if { name:endsWith(suffix: '.spec') } then {
				local String is stem: name:substring(start: 0, end: name:length() - 5);
				if { classPaths:has(key: stem) } then {
					classPaths:get(key: stem, default: Array()):add(item: child);
				} else {
					classPaths:set(key: stem, value: Array([child]));
				}
				if { packageDirs:has(key: dir) } then {
					packageDirs:get(key: dir, default: Array()):add(item: name);
				} else {
					packageDirs:set(key: dir, value: Array([name]));
				}
				return;
			}
			if { Dir:isDir(path: child) } then {
				:scanTree(dir: child, depth: depth + 1);
			}
		});
	}

	## The candidate paths recorded for [className], in scan order.
	## Pure index lookup — callers that require fallback scanning (e.g. [resolveImport])
	## invoke [ensureFallbackScan] explicitly on miss so speculative lookups and
	## wildcard imports never trigger a full working-directory tree walk.
	##
	## @param className: The class whose file is wanted.
	## @return: Candidate paths (first-found wins the try order).
	Function of Array of String is candidatesFor(String is className){
		if { className == '' } then { return Array(); }
		return classPaths:get(key: className, default: Array());
	}

	## Number of files loaded so far (package-resolution progress metric).
	##
	## @return: The loaded-file count.
	Function of Int is loadedFileCount(){
		return loadedFiles:length();
	}

	## Rolls the loaded-class set back to [index]: pops every class loaded
	## after it and removes its qualified name from the dedup registry.
	## Used when a resolution candidate fails its namespace check.
	##
	## @param index: The loadedClasses length to restore.
	local Function is rebuildLoadedIndexes(){
		loadedByName: Map();
		loadedByFull: Map();
		times loadedClasses:length() { (Int is i)
			local ClassInfo is c: loadedClasses:get(index: i);
			local String is qName: "{{c:namespaceJoined()}}:{{c:name}}";
			loadedByFull:set(key: qName, value: c);
			if { !loadedByName:has(key: c:name) } then {
				loadedByName:set(key: c:name, value: c);
			}
		}
	}

	Function is unloadClassesFrom(Int is index){
		local Boolean is popped: false;
		while { loadedClasses:length() > index } {
			local ClassInfo is c: loadedClasses:pop();
			popped: true;
			seenClassNames:remove(key: c:namespaceJoined() . ':' . c:name);
			local String is sf: if({ c:members:length() > 0 }, { c:members:get(index: 0):sourceFile }, { c:sourceFile });
			if { sf == '' } then { sf: c:sourceFile; }
			if { sf != '' } then {
				loadedFiles:remove(key: sf);
				if { astCacheHitFiles:has(key: sf) } then {
					astCacheHitFiles:remove(key: sf);
					astCacheHits: astCacheHitFiles:length();
				}
			}
		}
		if { popped } then { :rebuildLoadedIndexes(); }
	}

	## True when the loaded program now provides [className] declaring the
	## namespace [nsJoined] — the namespace IS the package, so this is the
	## resolution's acceptance test.
	##
	## @param nsJoined: The requested namespace, colon-joined.
	## @param className: The requested class name.
	## @return: true when provided.
	Function of Boolean is provides(String is nsJoined, String is className){
		return :providesFrom(startIdx: 0, nsJoined: nsJoined, className: className);
	}

	Function of Boolean is providesFrom(Int is startIdx, String is nsJoined, String is className){
		local Boolean is ok: false;
		local Int is ci: startIdx;
		while { !ok && ci < loadedClasses:length() } {
			local ClassInfo is c: loadedClasses:get(index: ci);
			# A package-form request (no class name) accepts any class
			# declaring the namespace; a class form requires the class.
			if { className == '' } then {
				if { c:namespaceJoined() == nsJoined } then {
					ok: true;
				}
			} else {
				if { c:name == className && c:namespaceJoined() == nsJoined } then {
					ok: true;
				}
			}
			ci++;
		}
		return ok;
	}

	## Resolves one array-form using entry through the scan map: look up
	## the class name, try each candidate file, and accept the first whose
	## load declares the requested class in the requested namespace.
	##
	## @param parts: The package path segments.
	## @param termClass: The trailing class identifier.
	## @param c: The importing class (for diagnostics).
	Function is resolveImport(Array of String is parts, String is termClass, ClassInfo is c){
		if { !indexBuilt } then {
			:buildScanIndex();
		}
		local String is nsJoined: '';
		parts:each(action: local Function(String is seg){
			if { nsJoined == '' } then {
				nsJoined: seg;
			} else {
				nsJoined: nsJoined . ':' . seg;
			}
		});
		local String is wanted: nsJoined . ':' . termClass;
		if { termClass != '' && :provides(nsJoined: nsJoined, className: termClass) } then {
			return;
		}
		# Class form: try each candidate file; accept the first whose load
		# declares the requested class in the requested namespace. A failed
		# try UNLOADS its file's classes — a wrong-namespace candidate (the
		# bundled-spec scan root's base:theo Widget shadowing a pkgres
		# fixture Widget) must never stay visible to the checker or to
		# later resolutions.
		local Boolean is resolved: false;
		if { termClass != '' } then {
			local Array of String is cands: :candidatesFor(className: termClass);
			local Function is tryCandidates: local Function(Array of String is candList){
				candList:each(action: local Function(String is cand){
					if { !resolved && !loadedFiles:has(key: cand) } then {
						local Int is classBefore: loadedClasses:length();
						:loadFile(filePath: cand);
						if { :providesFrom(startIdx: classBefore, nsJoined: nsJoined, className: termClass) } then {
							resolved: true;
						} else {
							:unloadClassesFrom(index: classBefore);
							loadedFiles:remove(key: cand);
							astCacheHitFiles:remove(key: cand);
							astCacheHits: astCacheHitFiles:length();
						}
					}
				});
			};
			tryCandidates(candList: cands);
			if { !resolved && !fallbackScanned } then {
				:ensureFallbackScan();
				tryCandidates(candList: :candidatesFor(className: termClass));
			}
		}
		# Wildcard form (no trailing class): everything in the PACKAGE.
		# The package's directory locates the candidates; the namespace is
		# the authority. Class form never reaches here — the map is the
		# whole mechanism, and the convention is one class per named file.
		if { !resolved && termClass == '' } then {
			local String is dirSuffix: '/' . nsJoined:replaceAll(search: ':', replacement: '/');
			local Function is tryWildcardDirs: local Function(){
				# The keys array is owned (a var-decl init is a consumption
				# position): nested loadFile calls claim hundreds of pool slots
				# and would evict a pool-held keys array mid-iteration.
				local Array of String is allDirs: packageDirs:keys();
				allDirs:each(action: local Function(String is dirPath){
					if { dirPath:endsWith(suffix: dirSuffix) } then {
						local Array of String is names: packageDirs:get(key: dirPath, default: Array());
						names:each(action: local Function(String is name){
							:loadFile(filePath: (dirPath . '/' . name):copy());
						});
					}
				});
				if { :provides(nsJoined: nsJoined, className: '') } then {
					resolved: true;
				}
			};
			tryWildcardDirs();
			if { !resolved && !fallbackScanned } then {
				:ensureFallbackScan();
				tryWildcardDirs();
			}
		}
		if { !resolved } then {
			parseErrors:push(item: errText:errCannotResolveImport(wanted: wanted, className: c:name));
		}
	}

	## Parses one array-form using entry and resolves it.
	##
	## @param item: The ARRAY expression naming the package segments.
	## @param c: The importing class.
	Function is loadArrayFormUsing([Expression] is items, ClassInfo is c){
		if { items:length() == 0 } then {
			return;
		}
		local Array of String is parts: Array();
		local String is termClass: '';
		local Array of String is groupedClasses: Array();
		times items:length() { (Int is si)
			match items:get(index: si) when [
				Expression:Ident: local Function(String is name){
					termClass: name;
				},
				Expression:Cast: local Function(Expression is inner, String is target, [Expression] is args){
					match inner when [
						Expression:Ident: local Function(String is orig){
							termClass: orig;
						}
					] default {}
				},
				Expression:UsingAs: local Function(String is className, [NamedArg] is args){
					# Instance-import form (§2.1): resolves exactly
					# like the class form; the as-ness stays on the using member
					# for the checker, generator, and audit.
					termClass: className;
				},
				Expression:ArrayLit: local Function([Expression] is grpItems){
					times grpItems:length() { (Int is gi)
						match grpItems:get(index: gi) when [
							Expression:Ident: local Function(String is gname){
								groupedClasses:add(item: gname);
							},
							Expression:Cast: local Function(Expression is inner, String is target, [Expression] is args){
								match inner when [
									Expression:Ident: local Function(String is orig){
										groupedClasses:add(item: orig);
									}
								] default {}
							},
							Expression:UsingAs: local Function(String is gclassName, [NamedArg] is gargs){
								groupedClasses:add(item: gclassName);
							},
							else: {}
						]
					}
				},
				Expression:StringLit: local Function(String is value){
					if { value != '*' } then {
						parts:add(item: value);
					}
				},
				else: {}
			]
		}
		if { groupedClasses:length() > 0 } then {
			groupedClasses:each(action: local Function(String is gc){
				:resolveImport(parts: parts, termClass: gc, c: c);
			});
		} else {
			:resolveImport(parts: parts, termClass: termClass, c: c);
		}
	}

	## Directory portion of a file path ('' when the path has no slash).
	Function of String is dirOf(String is path){
		local Int is lastIdx: -1;
		local Int is len: path:length();
		local Int is pos: 0;
		while { pos < len } {
			local String is ch: path:charAt(index: pos, default: '');
			if { ch == '/' || ch == '\\' } then {
				lastIdx: pos;
			}
			pos++;
		}
		if { lastIdx < 0 } then {
			return '';
		}
		return path:substring(start: 0, end: lastIdx);
	}

	## Pass 1 (serial): resolves the full import graph using header/signature parsing,
	## appends implicit `Class` inheritance, synthesizes `as Class()` backing fields,
	## and builds the [InfixRegistry] for Pass 2.
	local Function of InfixRegistry is runPass1(String is rootPath){
		loadedFiles: Map();
		astCacheHitFiles: Map();
		astCacheHits: 0;
		loadedClasses: [];
		loadedByName: Map();
		loadedByFull: Map();
		seenClassNames: Map();
		parseErrors: [];
		diagnosticErrors: [];

		# The input path anchors the scan roots before any resolution.
		rootInputPath: rootPath;

		# Root class lattice preloads, before any user code. Resolution
		# prefers the migration stdlib (spec/lib) over the legacy lib.
		# Root lattice preloads load the base:sys WRAPPERS; the wrappers'
		# using-imports pull the sysinternal floor in transitively, so the
		# floor is never loaded except behind its wrapper.
		local Array of String is preloads: Array([
			'Any',
			'Loadable',
			'Stringable',
			'Object',
			'Mergeable',
			'Class',
			'Partial',
			'Interface',
			'Enum',
			'SpecError',
			'Result',
			'Byte',
			'Str',
			'String',
			'Array',
			'Map',
			'Table',
			'Buf',
			'CliArgs',
			'Arc',
			'Slab',
			'Heap',
			'Pool',
			'Intern',
			'Cleanup',
			'SyncQueue',
			'Locked'
		]);
		preloads:each(action: local Function(String is cls){
			if { !indexBuilt } then {
				:buildScanIndex();
			}
			local Array of String is cands: :candidatesFor(className: cls);
			if { cands:length() == 0 && !fallbackScanned } then {
				:ensureFallbackScan();
				cands: :candidatesFor(className: cls);
			}
			cands:each(action: local Function(String is cand){
				if { !loadedFiles:has(key: cand) } then {
					:loadFile(filePath: cand);
				}
			});
		});

		:loadFile(filePath: rootPath);
		:appendImplicitClass();

		lastInfixRegistry: Pass2BodyParser():buildInfixRegistry(loader: :, classes: loadedClasses);
		return lastInfixRegistry;
	}

	## Loads [rootPath] and all transitive imports using two-pass parsing
	## (Pass 1 headers/signatures, Pass 2 serial body parsing).
	Function of ProgramNode is loadProgram(String is rootPath){
		local InfixRegistry is reg: :runPass1(rootPath: rootPath);
		local [String] is bodyErrs: Pass2BodyParser():parseBodiesSerial(classes: loadedClasses, registry: reg);
		times bodyErrs:length() { (Int is ei)
			parseErrors:push(item: bodyErrs:get(index: ei));
		}
		:synthesizeInstanceImports();
		:hoistAnonymousClasses();
		:appendImplicitClass();
		ScopeSpecializer():specializeClasses(classes: loadedClasses);
		return ProgramNode(classes: loadedClasses);
	}

	local Function of InfixRegistry is runPass1Scoped(String is rootPath, ThreadScope is scope, Int is threads){
		if { threads <= 1 || astCacheDir == '' || astCacheCompilerId == '' } then {
			return :runPass1(rootPath: rootPath);
		}
		waveDecoded: Map();
		waveThreads: threads;
		rootInputPath: rootPath;
		if { !indexBuilt } then { :buildScanIndex(); }
		local Array of String is preloads: Array([
			'Any', 'Loadable', 'Stringable', 'Object', 'Mergeable', 'Class',
			'Partial', 'Interface', 'Enum', 'SpecError', 'Result', 'Byte', 'Str',
			'String', 'Array', 'Map', 'Table', 'Buf', 'CliArgs', 'Arc',
			'Slab', 'Heap', 'Pool', 'Intern', 'Cleanup', 'SyncQueue', 'Locked'
		]);
		local [String] is seedPaths: [];
		preloads:each(action: local Function(String is cls){
			local Array of String is cands: :candidatesFor(className: cls);
			if { cands:length() == 0 && !fallbackScanned } then {
				:ensureFallbackScan();
				cands: :candidatesFor(className: cls);
			}
			cands:each(action: local Function(String is cand){ seedPaths:push(item: cand); });
		});
		seedPaths:push(item: rootPath);
		prefetchPathsWithScope(rawPaths: seedPaths, scope: scope, threads: threads);
		local InfixRegistry is reg: :runPass1(rootPath: rootPath);
		waveThreads: 1;
		waveDecoded: Map();
		return reg;
	}

	## Loads [rootPath] and all transitive imports using two-pass parsing with
	## Pass 1 `.speci` decoding and Pass 2 body parsing parallelized across [threads] workers.
	Function of ProgramNode is loadProgramScoped(String is rootPath, ThreadScope is scope, Int is threads: 1){
		local InfixRegistry is reg: :runPass1Scoped(rootPath: rootPath, scope: scope, threads: threads);
		local [String] is bodyErrs: Pass2BodyParser():parseBodiesScoped(
			classes: loadedClasses,
			registry: reg,
			scope: scope,
			threads: threads,
			pluginScopes: pluginScopes
		);
		times bodyErrs:length() { (Int is ei)
			parseErrors:push(item: bodyErrs:get(index: ei));
		}
		:synthesizeInstanceImports();
		:hoistAnonymousClasses();
		:appendImplicitClass();
		ScopeSpecializer():specializeClasses(classes: loadedClasses);
		return ProgramNode(classes: loadedClasses);
	}

	## Re-parses [paths] from source with full method bodies and replaces their
	## interface-only `bodiesOmitted` [ClassInfo] entries in [program].
	Function is reparseOmittedFiles(ProgramNode is program, [String] is paths, ThreadScope is scope, Int is threads: 1){
		if { paths:length() == 0 } then { return; }
		local [ClassInfo] is freshClasses: [];
		each paths { (String is fp)
			if { fileExists(path: fp) } then {
				local String is src: fileRead(path: fp, default: '');
				local Lexer is lexer: (source: src);
				lexer:setSourceFile(file: fp);
				local Parser is parser: (tokens: []);
				parser:setPlugins(plugins: pluginScopes:forFile(filePath: fp));
				parser:setLexer(lexer: lexer);
				parser:setSourceFile(file: fp);
				local ProgramNode is prog: parser:parseProgramHeaders();
				range 0 prog:classes:length() { (Int is pci)
					local ClassInfo is c: prog:classes:get(index: pci);
					times c:members:length() { (Int is mi)
						local Member is m: c:members:get(index: mi);
						m:setSourceFile(file: fp);
						if { m:kind == MemberKind:CLASS } then {
							m:nestedClass:setSourceFile(file: fp);
						}
					}
					freshClasses:push(item: c);
				}
			}
		}
		if { freshClasses:length() == 0 } then { return; }
		local Map of ClassInfo is byKey: Map();
		each freshClasses { (ClassInfo is fc)
			byKey:set(key: "{{fc:sourceFile}}|{{fc:namespaceJoined()}}|{{fc:name}}", value: fc);
		}
		local Int is beforeLen: loadedClasses:length();
		range 0 loadedClasses:length() { (Int is li)
			local ClassInfo is oldC: loadedClasses:get(index: li);
			local String is k: "{{oldC:sourceFile}}|{{oldC:namespaceJoined()}}|{{oldC:name}}";
			if { byKey:has(key: k) } then {
				loadedClasses:set(index: li, item: byKey:get(key: k, default: oldC));
			}
		}
		local String is savedAstDir: astCacheDir;
		astCacheDir: '';
		suppressAstCache: true;
		each freshClasses { (ClassInfo is fc2)
			:collectImportsFromClass(c: fc2);
		}
		suppressAstCache: false;
		astCacheDir: savedAstDir;
		:rebuildLoadedIndexes();
		:appendImplicitClass();
		lastInfixRegistry: Pass2BodyParser():buildInfixRegistry(loader: :, classes: loadedClasses);
		local [ClassInfo] is toParse: [];
		each freshClasses { (ClassInfo is fc3) toParse:push(item: fc3); }
		local [ClassInfo] is extraNew: [];
		if { loadedClasses:length() > beforeLen } then {
			range beforeLen loadedClasses:length() { (Int is eni)
				local ClassInfo is ec: loadedClasses:get(index: eni);
				extraNew:push(item: ec);
				toParse:push(item: ec);
			}
		}
		local [String] is reparseErrs: Pass2BodyParser():parseBodiesScoped(
			classes: toParse,
			registry: lastInfixRegistry,
			scope: scope,
			threads: threads,
			pluginScopes: pluginScopes
		);
		each reparseErrs { (String is pe)
			parseErrors:push(item: pe);
		}
		:rebuildLoadedIndexes();
		:synthesizeInstanceImports();
		:hoistAnonymousClassesFor(classes: toParse);
		:appendImplicitClass();
		ScopeSpecializer():specializeClasses(classes: loadedClasses);
		program:classes: loadedClasses;
	}

	## Deterministically hoists all anonymous `Class of ... { ... }` expressions
	## into [loadedClasses] so inheritance, type checking, generic specialization,
	## and IR lowering process them as first-class [ClassInfo] nodes.
	local Function is hoistAnonymousClasses(){
		hoistAnonymousClassesFor(classes: loadedClasses);
	}

	local Function is hoistAnonymousClassesFor([ClassInfo] is classes){
		local Int is ci: 0;
		while { ci < classes:length() } {
			local ClassInfo is owner: classes:get(index: ci);
			local Array of Int is seqBox: Array([0]);
			times owner:members:length() { (Int is mi)
				local Member is m: owner:members:get(index: mi);
				if { m:hasInit } then {
					hoistAnonInExpr(expr: m:initExpr, owner: owner, seqBox: seqBox);
				}
				hoistAnonInStmts(stmts: m:body, owner: owner, seqBox: seqBox);
			}
			ci++;
		}
	}

	local Function is hoistAnonInStmts([Statement] is stmts, ClassInfo is owner, Array of Int is seqBox){
		times stmts:length() { (Int is si)
			match stmts:get(index: si) when [
				Statement:VarDecl: local Function([String] is _m, Type is _t, String is _n, Expression is initE, Boolean is hasI){
					if { hasI } then { hoistAnonInExpr(expr: initE, owner: owner, seqBox: seqBox); }
				},
				Statement:Assign: local Function(Expression is tgt, Expression is val){
					hoistAnonInExpr(expr: tgt, owner: owner, seqBox: seqBox);
					hoistAnonInExpr(expr: val, owner: owner, seqBox: seqBox);
				},
				Statement:Return: local Function(Expression is retE, Boolean is hasR){
					if { hasR } then { hoistAnonInExpr(expr: retE, owner: owner, seqBox: seqBox); }
				},
				Statement:Expr: local Function(Expression is e){
					hoistAnonInExpr(expr: e, owner: owner, seqBox: seqBox);
				},
				Statement:Forward: local Function([NamedArg] is args){
					times args:length() { (Int is ai)
						hoistAnonInExpr(expr: args:get(index: ai):value, owner: owner, seqBox: seqBox);
					}
				}
			] default {}
		}
	}

	local Function is hoistAnonInExpr(Expression is expr, ClassInfo is owner, Array of Int is seqBox){
		match expr when [
			Expression:AnonClass: local Function(ClassInfo is anonCls, [NamedArg] is inputArgs){
				times inputArgs:length() { (Int is ai)
					hoistAnonInExpr(expr: inputArgs:get(index: ai):value, owner: owner, seqBox: seqBox);
				}
				local Int is seq: seqBox:get(index: 0);
				seqBox:set(index: 0, item: seq + 1);
				local String is uniqueName: "{{owner:name}}__Anon_{{anonCls:line}}_{{seq}}";
				anonCls:name: uniqueName;
				anonCls:outerNamespace: owner:namespaceJoined();
				# Inherit enclosing class's namespace and using declarations so imports resolve identically.
				local Boolean is hasNs: false;
				local Boolean is hasUsing: false;
				times anonCls:members:length() { (Int is ami)
					local String is amn: anonCls:members:get(index: ami):name;
					if { amn == 'namespace' } then { hasNs: true; }
					if { amn == 'using' } then { hasUsing: true; }
				}
				times owner:members:length() { (Int is omi)
					local Member is om: owner:members:get(index: omi);
					if { om:name == 'namespace' && !hasNs } then {
						anonCls:members:push(item: om);
						hasNs: true;
					}
					if { om:name == 'using' && !hasUsing } then {
						anonCls:members:push(item: om);
						hasUsing: true;
					}
				}
				loadedClasses:push(item: anonCls);
				loadedByName:set(key: uniqueName, value: anonCls);
				loadedByFull:set(key: "{{anonCls:namespaceJoined()}}:{{uniqueName}}", value: anonCls);
			},
			Expression:Call: local Function(CallData is c){
				hoistAnonInExpr(expr: c:target, owner: owner, seqBox: seqBox);
				times c:args:length() { (Int is ai)
					hoistAnonInExpr(expr: c:args:get(index: ai):value, owner: owner, seqBox: seqBox);
				}
			},
			Expression:AnonFn: local Function(Type is _rt, [Parameter] is _ps, [Statement] is body){
				hoistAnonInStmts(stmts: body, owner: owner, seqBox: seqBox);
			},
			Expression:FieldAccess: local Function(Expression is tgt, String is _fn){
				hoistAnonInExpr(expr: tgt, owner: owner, seqBox: seqBox);
			},
			Expression:Index: local Function(Expression is tgt, Expression is idx){
				hoistAnonInExpr(expr: tgt, owner: owner, seqBox: seqBox);
				hoistAnonInExpr(expr: idx, owner: owner, seqBox: seqBox);
			},
			Expression:Binary: local Function(String is _op, Expression is l, Expression is r){
				hoistAnonInExpr(expr: l, owner: owner, seqBox: seqBox);
				hoistAnonInExpr(expr: r, owner: owner, seqBox: seqBox);
			},
			Expression:Unary: local Function(String is _op, Expression is opd){
				hoistAnonInExpr(expr: opd, owner: owner, seqBox: seqBox);
			},
			Expression:Cast: local Function(Expression is inner, String is _t, [Expression] is args){
				hoistAnonInExpr(expr: inner, owner: owner, seqBox: seqBox);
				times args:length() { (Int is ai)
					hoistAnonInExpr(expr: args:get(index: ai), owner: owner, seqBox: seqBox);
				}
			},
			Expression:ArrayLit: local Function([Expression] is items){
				times items:length() { (Int is ii)
					hoistAnonInExpr(expr: items:get(index: ii), owner: owner, seqBox: seqBox);
				}
			},
			Expression:MapLit: local Function([Expression] is keys, [Expression] is vals){
				times keys:length() { (Int is ki)
					hoistAnonInExpr(expr: keys:get(index: ki), owner: owner, seqBox: seqBox);
				}
				times vals:length() { (Int is vi)
					hoistAnonInExpr(expr: vals:get(index: vi), owner: owner, seqBox: seqBox);
				}
			}
		] default {}
	}

	## E1/E2 full form: a field-ful class instance-imported
	## via `as X(args)` materializes a real hidden field on the importing
	## class — typed X, initialized `X:init(args)` — so struct layout,
	## per-instance construction, ARC destroy, and constructor-argument
	## checking all run through the ordinary field machinery. Field-less
	## imports synthesize nothing: their methods are self-free and
	## dispatch stays elided (§2.4). Nested classes are included.
	Function is synthesizeInstanceImports(){
		InstanceImportSynthesizer(loader: :):synthesizeInto(classes: loadedClasses);
	}

	## Appends a diagnostic message to the loader error list.
	Function is addParseError(String is item){
		parseErrors:push(item: item);
	}
	## Finds an already-loaded class by name (top level only; nested
	## classes are not importable — one class per named file).
	##
	## @param name: Class name.
	## @return: The [ClassInfo], or an empty-named node when absent.
	Function of ClassInfo is findLoadedClass(String is name){
		return loadedByName:get(key: name, default: ClassInfo(name: '', baseClass: '', members: []));
	}

	## Resolves [baseName] as a parent of [childCls], checking [childCls]'s
	## `using` imports first and never returning [childCls] itself.
	Function of ClassInfo is findLoadedBaseClass(ClassInfo is childCls, String is baseName){
		local String is selfKey: childCls:namespaceJoined() . ':' . childCls:name;
		local Int is mi: 0;
		while { mi < childCls:members:length() } {
			local Member is m: childCls:members:get(index: mi);
			if { m:name == 'using' && m:hasInit } then {
				local ClassInfo is impMatch: (name: '', baseClass: '', members: []);
				match m:initExpr when [
					Expression:ArrayLit: local Function([Expression] is items){
						local Int is ii: 0;
						while { impMatch:name == '' && ii < items:length() } {
							match items:get(index: ii) when [
								Expression:ArrayLit: local Function([Expression] is subItems){
									local String is nsJoined: '';
									local Boolean is hasName: false;
									times subItems:length() { (Int is si)
										local Expression is seg: subItems:get(index: si);
										match seg when [
											Expression:StringLit: local Function(String is s){
												if { s != '*' } then {
													nsJoined: if({ nsJoined == '' }, { s }, { nsJoined . ':' . s });
												}
											},
											Expression:Ident: local Function(String is s){
												if { s == baseName } then { hasName: true; }
											},
											Expression:ArrayLit: local Function([Expression] is grpItems){
												times grpItems:length() { (Int is gi)
													match grpItems:get(index: gi) when [
														Expression:Ident: local Function(String is gs){
															if { gs == baseName } then { hasName: true; }
														}
													] default {}
												}
											}
										] default {}
									}
									if { hasName && nsJoined != '' } then {
										local ClassInfo is cand: :findLoadedClassInNamespace(name: baseName, nsJoined: nsJoined);
										if { cand:name != '' && (cand:namespaceJoined() . ':' . cand:name) != selfKey } then {
											impMatch: cand;
										}
									}
								}
							] default {}
							ii++;
						}
					}
				] default {}
				if { impMatch:name != '' } then { return impMatch; }
			}
			mi++;
		}
		local ClassInfo is sameNs: :findLoadedClassInNamespace(name: baseName, nsJoined: childCls:namespaceJoined());
		if { sameNs:name != '' && (sameNs:namespaceJoined() . ':' . sameNs:name) != selfKey } then {
			return sameNs;
		}
		local Int is count: loadedClasses:length();
		local Int is idx: 0;
		while { idx < count } {
			local ClassInfo is cand: loadedClasses:get(index: idx);
			idx++;
			if { cand:name == baseName && (cand:namespaceJoined() . ':' . cand:name) != selfKey } then {
				return cand;
			}
		}
		return ClassInfo(name: '', baseClass: '', members: []);
	}

	## Looks up a loaded class by exact class [name] and colon-joined namespace [nsJoined].
	Function of ClassInfo is findLoadedClassInNamespace(String is name, String is nsJoined){
		return loadedByFull:get(key: "{{nsJoined}}:{{name}}", default: ClassInfo(name: '', baseClass: '', members: []));
	}

	## Appends `Class` as the parent of every class without explicit parents
	## (enums excluded). The implicit parent is
	## `Class` (the declaration root) so the machinery and the default
	## rendering reach every class; "at the lowest level, anything is
	## Any" holds transitively (Class -> Stringable -> Loadable -> Any).
	## `Any` is the one root and is skipped (a rootless Any plus the
	## implicit Class would cycle). Enum keeps its own root per the
	## enumHeader contract.
	Function is appendImplicitClass(){
		range 0 loadedClasses:length() { (Int is ci)
			local ClassInfo is c: loadedClasses:get(index: ci);
			if { c:name == 'Any' } then {
				# Universal top root has no parent.
			} else {
				if { c:declKind == 'Any' || c:declKind == 'Object' } then {
					if { c:name != c:declKind } then {
						local Boolean is alreadyHas: false;
						local [String] is nb: [];
						times c:baseClasses:length() { (Int is bi)
							local String is bn: c:baseClasses:get(index: bi);
							if { bn == c:declKind } then { alreadyHas: true; }
							nb:push(item: bn);
						}
						if { !alreadyHas } then {
							nb:push(item: c:declKind);
							c:withBaseClasses(name: c:name, baseClasses: nb, members: c:members);
						}
					}
				} else {
					if { c:baseClass != 'Enum' } then {
						local PluginRegistry is cPlugs: pluginScopes:forFile(filePath: c:sourceFile);
						local String is impParent: cPlugs:implicitParentFor(cls: c);
						if { impParent == '' && cPlugs:isEmpty() && !cPlugs:explicitEmpty } then {
							impParent: if({ c:declKind == 'Interface' || c:declKind == 'Partial' }, { c:declKind }, { 'Class' });
						}
						if { impParent != '' && c:name != impParent } then {
							if { c:baseClasses:length() == 0 } then {
								c:withBaseClasses(name: c:name, baseClasses: [impParent], members: c:members);
							} else {
								if { impParent == 'Class' || impParent == 'Partial' } then {
									local Boolean is allContractsOnly: true;
									local Boolean is alreadyHasImp: false;
									local [String] is nb: [];
									times c:baseClasses:length() { (Int is bi)
										local String is bn: c:baseClasses:get(index: bi);
										nb:push(item: bn);
										if { bn == impParent } then { alreadyHasImp: true; }
										local ClassInfo is pc: :findLoadedClass(name: bn);
										if { pc:name == '' } then {
											allContractsOnly: false;
										} else {
											if { pc:declKind != 'Interface' } then {
												allContractsOnly: false;
											}
										}
									}
									if { !alreadyHasImp && allContractsOnly } then {
										nb:push(item: impParent);
										c:withBaseClasses(name: c:name, baseClasses: nb, members: c:members);
									}
								}
							}
						}
					}
				}
			}
		}
	}

}
