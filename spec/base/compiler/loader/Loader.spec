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

	replace [[String]] is using: [
		['base', 'sys', as Conditional()],
		['base', 'sys', as File()],
		['base', 'compiler', 'ast', ProgramNode],
		['base', 'compiler', 'ast', ClassInfo],
		['base', 'compiler', 'ast', Member],
		['base', 'compiler', 'ast', NamedArg],
		['base', 'compiler', 'ast', CallData],
		['base', 'compiler', 'lexer', Lexer],
		['base', 'compiler', 'parser', Parser],
		['base', 'sys', as Dir()],
		['base', 'struct', Array],
		['base', 'struct', Map],
		['base', 'iterator'],
		['base', 'sys', as Loops()]
,
		['base', 'compiler', 'ast', Expression]
,
		['base', 'compiler', 'ast', Parameter]
,
		['base', 'compiler', 'lexer', Token]
,
		['base', 'compiler', 'ast', Type]
,
		['base', 'compiler', Error],
		['base', 'compiler', ErrorText]
	];

	local Map of String to String is loadedFiles: Map:init();
	local String is rootInputPath: '';
	local [ClassInfo] is loadedClasses: [];
	local Map of String to String is seenClassNames: Map();
	local Map of String to String is seenBareNames: Map();
	local [String] is parseErrors: [];
	local ErrorText is errText: ErrorText();
	local [String] is extraSourceDirs: [];



	replace Function is init(){
		:loadedFiles: Map();
		:loadedClasses: [];
		:seenClassNames: Map();
		:seenBareNames: Map();
		:parseErrors: [];
		:extraSourceDirs: [];
	}

	Function of [String] is getParseErrors(){
		return :parseErrors;
	}

	## Releases loaded class lists and tracking maps after program assembly.
	Function is cleanup(){
		:loadedFiles: Map();
		:loadedClasses: [];
		:seenClassNames: Map:init();
		:seenBareNames: Map:init();
		:parseErrors: [];
		:extraSourceDirs: [];
	}

	## Adds an explicit source directory to scan for packages and modules.
	Function is addSourceDir(String is dir){
		if({ dir != '' }, {
			:extraSourceDirs:push(item: dir);
		});
	}

	## Sets explicit source directories to scan for packages and modules.
	Function is setSourceDirs([String] is dirs){
		:extraSourceDirs: dirs;
	}

	## Recursively reads, tokenizes, and parses a source file and its transitive dependencies.
	##
	## @param filePath: Path to target `.spec` file.
	Function is loadFile(String is filePath){
		if({ :loadedFiles:has(key: filePath) }, {
			return;
		});
		:loadedFiles:set(key: filePath, value: 'true');

		if({ !fileExists(path: filePath) }, {
			:parseErrors:push(item: :errText:errModuleFileNotFound(path: filePath));
			return;
		});

		local String is src: fileRead(path: filePath, default: '');
		local Lexer is lexer: Lexer:init(source: src);
		local Parser is parser: Parser:init(tokens: []);
		parser:setLexer(lexer: lexer);
		parser:setSourceFile(file: filePath);
		local ProgramNode is prog: parser:parseProgram();
		if({ lexer:hasErrors() }, {
			local [Error] is lexErrors: lexer:getErrors();
			times(count: lexErrors:length(), worker: local Function(Int is lei){
				:parseErrors:push(item: '  [LexError] [' . filePath . '] ' . lexErrors:get(index: lei):toString());
			});
		});
		if({ parser:hasErrors() }, {
			local [Error] is parseErrs: parser:getErrors();
			times(count: parseErrs:length(), worker: local Function(Int is pei){
				:parseErrors:push(item: parseErrs:get(index: pei):toString());
			});
		});

		Loops:range(start: 0, end: prog:classes:length(), worker: local Function(Int is pci){
			local ClassInfo is c: prog:classes:get(index: pci);
			times(count: c:members:length(), worker: local Function(Int is mi){
				local Member is m: c:members:get(index: mi);
				m:setSourceFile(file: filePath);
				if({ m:kind == MemberKind:CLASS }, {
					m:nestedClass:setSourceFile(file: filePath);
				});
			});
			# Class identity is namespace-qualified: a base:sys wrapper and
			# its same-name sysinternal floor coexist in one program, and
			# same-bare-name classes from DIFFERENT namespaces (base:theo
			# Widget vs a pkgres fixture Widget) are distinct classes —
			# exact-duplicate detection keys on the qualified name alone.
			# A bare-name dedup here would let a scan-root-loaded class
			# shadow a namespace-matching fixture (the input-dir scan runs
			# after the -s roots), failing the import wholesale.
			local String is qName: c:namespaceJoined() . ':' . c:name;
			local Boolean is isFloor: c:namespaceJoined():endsWith(suffix: ':sysinternal') || c:namespaceJoined() == 'sysinternal';
			local Boolean is dup: :seenClassNames:has(key: qName);
			if({ !dup }, {
				:seenClassNames:set(key: qName, value: 'true');
				:loadedClasses:push(item: c);
			});
			:collectImportsFromClass(c: c);
		});
	}

	## Gathers and loads all `using` imports declared in a class definition.
	##
	## @param c: Target [ClassInfo] definition.
	Function is collectImportsFromClass(ClassInfo is c){
		while([Int is mi: 0], { mi < c:members:length() }, {
			local Member is m: c:members:get(index: mi);
			if({ m:kind == MemberKind:CLASS }, {
				:collectImportsFromClass(c: m:nestedClass);
			});
			if({ m:name == 'using' && m:hasInit }, {
				match(on: m:initExpr, when: [
					Expression:ArrayLit: local Function([Expression] is items){
						while([Int is ii: 0], { ii < items:length() }, {
							local Boolean is handled: match(on: items:get(index: ii), when: [
								Expression:ArrayLit: local Function([Expression] is subItems){
									:loadArrayFormUsing(items: subItems, c: c);
									return true;
								},
								else: { false }
							]);
							if({ !handled }, {
								:parseErrors:push(item: :errText:errMalformedImport(className: c:name));
							});
							ii++;
						});
					},
					else: {}
				]);
			});
			mi++;
		});
		# Also load same-package base classes so `Class of Base is Sub` with
		# `merge [[String]] is using:` resolves Base's file and inherited imports
		# even when Base is not explicitly listed in Sub's `using`.
		local Array of String is ownNs: c:namespaceSegments();
		if({ ownNs:length() > 0 }, {
			each(list: c:baseClasses, action: local Function(String is baseName){
				if({ baseName != '' && baseName != 'Class' && baseName != 'Enum' && baseName != 'Any' && :findLoadedClass(name: baseName):name == '' }, {
					:tryLoadSamePackageBase(parts: ownNs, termClass: baseName);
				});
			});
		});
	}

	## Attempts to load [termClass] from the same namespace [parts] as an
	## inheriting subclass without emitting an error if [termClass] lives
	## elsewhere (e.g., later in the same file or in another package).
	Function is tryLoadSamePackageBase(Array of String is parts, String is termClass){
		if({ !:indexBuilt }, {
			:buildScanIndex();
		});
		local String is nsJoined: '';
		parts:each(action: local Function(String is seg){
			if({ nsJoined == '' }, {
				nsJoined: seg;
			}, {
				nsJoined: nsJoined . ':' . seg;
			});
		});
		if({ :provides(nsJoined: nsJoined, className: termClass) }, {
			return;
		});
		local Array of String is cands: :candidatesFor(className: termClass);
		local Boolean is resolved: false;
		cands:each(action: local Function(String is cand){
			if({ !resolved && !:loadedFiles:has(key: cand) }, {
				local Int is classBefore: :loadedClasses:length();
				:loadFile(filePath: cand);
				if({ :providesFrom(startIdx: classBefore, nsJoined: nsJoined, className: termClass) }, {
					resolved: true;
				}, {
					:unloadClassesFrom(index: classBefore);
					:loadedFiles:remove(key: cand);
				});
			});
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
	local Map of String to String is classPaths: Map:init();

	## Package directories seen while scanning: dir path -> ';'-joined
	## .spec names. The wildcard form (a using entry without a trailing
	## class) resolves through this: everything in the PACKAGE — the
	## classes whose declared namespace matches — loads from here.
	local Map of String to String is packageDirs: Map:init();

	## True once [buildScanIndex] has run.
	local Boolean is indexBuilt: false;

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
		:classPaths: Map:init();
		:packageDirs: Map:init();
		# 0. User-configured source directories (highest priority project roots).
		each(list: :extraSourceDirs, action: local Function(String is d){
			if({ d != '' }, {
				:scanTree(dir: d, depth: 0);
			});
		});
		# 1. The input file's tree (project packages override).
		local String is inDir: :dirOf(path: :rootInputPath);
		if({ inDir != '' }, {
			:scanTree(dir: inDir, depth: 0);
		});
		# 2. The executable's tree — walking UP while the location holds no
		# .spec content (a bin/-layout install keeps the sources at the
		# prefix). no hop count — `dirOf` is pure
		# string work, and the walk terminates at the natural boundary:
		# the filesystem root (`/` yields '' and is never scanned — a
		# root-level fruitless climb would otherwise walk the whole
		# machine). Any install depth works.
		local String is exeDir: Dir:exeDir();
		# The walk-up loop keeps climbing while the executable's locations
		# have yielded no .spec content at all.
		local Int is indexed: 0;
		while({ indexed == 0 && exeDir != '' && exeDir != '/' && exeDir != '\\' && !exeDir:endsWith(suffix: ':') }, {
			:scanTree(dir: exeDir, depth: 0);
			indexed: :classPaths:keys():length();
			if({ indexed == 0 }, {
				exeDir: :dirOf(path: exeDir);
			});
		});
		# 3. The working directory: for a compiler invoked from a project
		# whose packages sit at the cwd, or a stage binary run from the
		# repository root during bootstrap.
		:scanTree(dir: '.', depth: 0);
		:indexBuilt: true;
	}

	## Recursively collects .spec files under [dir] into the scan map.
	## Descends only into directories that list entries (the floor's
	## dirList returns empty for files, pruning them naturally), skips
	## dot-directories, and stops at [depth] 6.
	##
	## @param dir: Directory to scan.
	## @param depth: Current recursion depth.
	Function is scanTree(String is dir, Int is depth){
		# the depth is the SYMLINK-CYCLE guard — a
		# cycle of directory symlinks yields a fresh path string per
		# visit, so no visited set can catch it (the documented exception
		# to terminate-on-revisit). 32 levels is beyond any legitimate
		# package tree; a hit means a loop in the filesystem, not a
		# language limit.
		if({ depth > 32 }, {
			return;
		});
		local Array of String is entries: Dir:dirList(path: dir);
		entries:each(action: local Function(String is name){
			if({ name:startsWith(prefix: '.') }, {
				return;
			});
			local String is child: (dir . '/' . name):copy();
			if({ name:endsWith(suffix: '.spec') }, {
				local String is stem: name:substring(start: 0, end: name:length() - 5);
				if({ :classPaths:has(key: stem) }, {
					:classPaths:set(key: stem, value: :classPaths:getString(key: stem, default: '') . ';' . child);
				}, {
					:classPaths:set(key: stem, value: child);
				});
				if({ :packageDirs:has(key: dir) }, {
					:packageDirs:set(key: dir, value: :packageDirs:getString(key: dir, default: '') . ';' . name);
				}, {
					:packageDirs:set(key: dir, value: name);
				});
				return;
			});
			local Array of String is subEntries: Dir:dirList(path: child);
			if({ subEntries:length() > 0 }, {
				:scanTree(dir: child, depth: depth + 1);
			});
		});
	}

	## The candidate paths recorded for [className], in scan order.
	##
	## @param className: The class whose file is wanted.
	## @return: Candidate paths (first-found wins the try order).
	Function of Array of String is candidatesFor(String is className){
		local String is joined: :classPaths:getString(key: className, default: '');
		# The scan order is the try order; empty segments (doubled or
		# trailing delimiters) carry no candidate and drop out.
		return joined:split(delimiter: ';'):filter(predicate: local Function of Boolean(String is seg){
			return seg:length() > 0;
		});
	}

	## Number of files loaded so far (package-resolution progress metric).
	##
	## @return: The loaded-file count.
	Function of Int is loadedFileCount(){
		return :loadedFiles:length();
	}

	## Rolls the loaded-class set back to [index]: pops every class loaded
	## after it and removes its qualified name from the dedup registry.
	## Used when a resolution candidate fails its namespace check.
	##
	## @param index: The loadedClasses length to restore.
	Function is unloadClassesFrom(Int is index){
		while({ :loadedClasses:length() > index }, {
			local ClassInfo is c: :loadedClasses:pop();
			:seenClassNames:remove(key: c:namespaceJoined() . ':' . c:name);
			if({ c:members:length() > 0 }, {
				local String is sf: c:members:get(index: 0):sourceFile;
				if({ sf != '' }, {
					:loadedFiles:remove(key: sf);
				});
			});
		});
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
		while({ !ok && ci < :loadedClasses:length() }, {
			local ClassInfo is c: :loadedClasses:get(index: ci);
			# A package-form request (no class name) accepts any class
			# declaring the namespace; a class form requires the class.
			if({ className == '' }, {
				if({ c:namespaceJoined() == nsJoined }, {
					ok: true;
				});
			}, {
				if({ c:name == className && c:namespaceJoined() == nsJoined }, {
					ok: true;
				});
			});
			ci++;
		});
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
		if({ !:indexBuilt }, {
			:buildScanIndex();
		});
		local String is nsJoined: '';
		parts:each(action: local Function(String is seg){
			if({ nsJoined == '' }, {
				nsJoined: seg;
			}, {
				nsJoined: nsJoined . ':' . seg;
			});
		});
		local String is wanted: nsJoined . ':' . termClass;
		if({ termClass != '' && :provides(nsJoined: nsJoined, className: termClass) }, {
			return;
		});
		local Array of String is cands: :candidatesFor(className: termClass);
		# Class form: try each candidate file; accept the first whose load
		# declares the requested class in the requested namespace. A failed
		# try UNLOADS its file's classes — a wrong-namespace candidate (the
		# bundled-spec scan root's base:theo Widget shadowing a pkgres
		# fixture Widget) must never stay visible to the checker or to
		# later resolutions.
		local Boolean is resolved: false;
		if({ termClass != '' }, {
			cands:each(action: local Function(String is cand){
				if({ !resolved && !:loadedFiles:has(key: cand) }, {
					local Int is classBefore: :loadedClasses:length();
					:loadFile(filePath: cand);
					if({ :providesFrom(startIdx: classBefore, nsJoined: nsJoined, className: termClass) }, {
						resolved: true;
					}, {
						:unloadClassesFrom(index: classBefore);
						:loadedFiles:remove(key: cand);
					});
				});
			});
		});
		# Wildcard form (no trailing class): everything in the PACKAGE.
		# The package's directory locates the candidates; the namespace is
		# the authority. Class form never reaches here — the map is the
		# whole mechanism, and the convention is one class per named file.
		if({ !resolved && termClass == '' }, {
			local String is dirSuffix: '/' . nsJoined:replaceAll(search: ':', replacement: '/');
			# The keys array is owned (a var-decl init is a consumption
			# position): nested loadFile calls claim hundreds of pool slots
			# and would evict a pool-held keys array mid-iteration.
			local Array of String is allDirs: :packageDirs:keys();
			allDirs:each(action: local Function(String is dirPath){
				if({ dirPath:endsWith(suffix: dirSuffix) }, {
					local String is namesJoined: :packageDirs:getString(key: dirPath, default: '');
					local Array of String is names: namesJoined:split(delimiter: ';');
					names:each(action: local Function(String is name){
						:loadFile(filePath: (dirPath . '/' . name):copy());
					});
				});
			});
			if({ :provides(nsJoined: nsJoined, className: '') }, {
				resolved: true;
			});
		});
		if({ !resolved }, {
			:parseErrors:push(item: :errText:errCannotResolveImport(wanted: wanted, className: c:name));
		});
	}

	## Parses one array-form using entry and resolves it.
	##
	## @param item: The ARRAY expression naming the package segments.
	## @param c: The importing class.
	Function is loadArrayFormUsing([Expression] is items, ClassInfo is c){
		if({ items:length() == 0 }, {
			return;
		});
		local Array of String is parts: Array();
		local String is termClass: '';
		local Array of String is groupedClasses: Array();
		times(count: items:length(), worker: local Function(Int is si){
			match(on: items:get(index: si), when: [
				Expression:Ident: local Function(String is name){
					termClass: name;
				},
				Expression:UsingAs: local Function(String is className, [NamedArg] is args){
					# Instance-import form (§2.1): resolves exactly
					# like the class form; the as-ness stays on the using member
					# for the checker, generator, and audit.
					termClass: className;
				},
				Expression:ArrayLit: local Function([Expression] is grpItems){
					times(count: grpItems:length(), worker: local Function(Int is gi){
						match(on: grpItems:get(index: gi), when: [
							Expression:Ident: local Function(String is gname){
								groupedClasses:add(item: gname);
							},
							Expression:UsingAs: local Function(String is gclassName, [NamedArg] is gargs){
								groupedClasses:add(item: gclassName);
							},
							else: {}
						]);
					});
				},
				Expression:StringLit: local Function(String is value){
					if({ value != '*' }, {
						parts:add(item: value);
					});
				},
				else: {}
			]);
		});
		if({ groupedClasses:length() > 0 }, {
			groupedClasses:each(action: local Function(String is gc){
				:resolveImport(parts: parts, termClass: gc, c: c);
			});
		}, {
			:resolveImport(parts: parts, termClass: termClass, c: c);
		});
	}

	## Directory portion of a file path ('' when the path has no slash).
	Function of String is dirOf(String is path){
		local Int is lastIdx: -1;
		local Int is len: path:length();
		while(
			[Int is pos: 0],
			{ pos < len },
			{
				local String is ch: path:charAt(index: pos, default: '');
				if({ ch == '/' || ch == '\\' }, {
					lastIdx: pos;
				});
				pos++;
			}
		);
		if({ lastIdx < 0 }, {
			return '';
		});
		return path:substring(start: 0, end: lastIdx);
	}

	## True when two members declare the same signature — for methods:
	## parameter count, names, and types all equal; for fields: the declared
	## type (§I.1).
	##
	## @param a: First member.
	## @param b: Second member.
	## @return: true when signatures are identical.
	Function of Boolean is sameSignature(Member is a, Member is b){
		if({ a:kind != b:kind }, {
			return false;
		});
		if({ a:kind == MemberKind:FIELD }, {
			return a:memberType:name == b:memberType:name;
		});
		if({ a:params:length() != b:params:length() }, {
			return false;
		});
		local Boolean is same: true;
		while([Int is idx: 0], { same && idx < a:params:length() }, {
			local Parameter is pa: a:params:get(index: idx);
			local Parameter is pb: b:params:get(index: idx);
			if({ pa:name != pb:name || pa:paramType:name != pb:paramType:name }, {
				same: false;
			});
			idx++;
		});
		return same;
	}

	## Removes a class from the loaded registry (used to dissolve fragments).
	##
	## @param c: [ClassInfo] to remove.
	Function is removeClassFromLoaded(ClassInfo is c){
		local Boolean is found: false;
		while([Int is idx: 0], { !found && idx < :loadedClasses:length() }, {
			local ClassInfo is cur: :loadedClasses:get(index: idx);
			if({ cur == c }, {
				local Int is sh: idx;
				while({ sh + 1 < :loadedClasses:length() }, {
					:loadedClasses:set(index: sh, item: :loadedClasses:get(index: sh + 1));
					sh++;
				});
				:loadedClasses:pop();
				found: true;
			}, {
				idx++;
			});
		});
	}

	Function of ProgramNode is loadProgram(String is rootPath){
		:loadedFiles: Map();
		:loadedClasses: [];
		:seenClassNames: Map:init();
		:seenBareNames: Map:init();
		:parseErrors: [];

		# The input path anchors the scan roots before any resolution.
		:rootInputPath: rootPath;

		# Root class lattice preloads, before any user code. Resolution
		# prefers the migration stdlib (spec/lib) over the legacy lib.
		# Root lattice preloads load the base:sys WRAPPERS; the wrappers'
		# using-imports pull the sysinternal floor in transitively, so the
		# floor is never loaded except behind its wrapper.
		local Array of String is preloads: Array([
			'Any',
			'Loadable',
			'Stringable',
			'Mergeable',
			'Class',
			'Enum',
			'SpecError',
			'Str',
			'String',
			'Array',
			'Map',
			'Buf',
			'Dir',
			'CliArgs',
			'Arc',
			'Slab',
			'Heap',
			'Pool',
			'Arena',
			'Intern',
			'Cleanup'
		]);
		preloads:each(action: local Function(String is cls){
			if({ !:indexBuilt }, {
				:buildScanIndex();
			});
			local Array of String is cands: :candidatesFor(className: cls);
			cands:each(action: local Function(String is cand){
				if({ !:loadedFiles:has(key: cand) }, {
					:loadFile(filePath: cand);
				});
			});
		});

		:loadFile(filePath: rootPath);
		:appendImplicitClass();
		:synthesizeInstanceImports();

		return ProgramNode:init(classes: :loadedClasses);
	}

	## E1/E2 full form: a field-ful class instance-imported
	## via `as X(args)` materializes a real hidden field on the importing
	## class — typed X, initialized `X:init(args)` — so struct layout,
	## per-instance construction, ARC destroy, and constructor-argument
	## checking all run through the ordinary field machinery. Field-less
	## imports synthesize nothing: their methods are self-free and
	## dispatch stays elided (§2.4). Nested classes are included.
	Function is synthesizeInstanceImports(){
		:synthesizeInto(classes: :loadedClasses);
	}

	## Recursive synthesis walk over a class list (nested classes included).
	##
	## @param classes: Candidate [ClassInfo] definitions.
	Function is synthesizeInto([ClassInfo] is classes){
		Loops:range(start: 0, end: classes:length(), worker: local Function(Int is sci){
			local ClassInfo is c: classes:get(index: sci);
			times(count: c:members:length(), worker: local Function(Int is mi){
				local Member is m: c:members:get(index: mi);
				if({ m:name == 'using' && m:hasInit }, {
					match(on: m:initExpr, when: [
						Expression:ArrayLit: local Function([Expression] is items){
							times(count: items:length(), worker: local Function(Int is ii){
								match(on: items:get(index: ii), when: [
									Expression:ArrayLit: local Function([Expression] is subItems){
										local String is pkgPrefix: '';
										times(count: subItems:length(), worker: local Function(Int is si){
											local Expression is seg: subItems:get(index: si);
											match(on: seg, when: [
												Expression:StringLit: local Function(String is value){
													if({ value != '*' }, {
														if({ pkgPrefix == '' }, {
															pkgPrefix: value;
														}, {
															pkgPrefix: pkgPrefix . ':' . value;
														});
													});
												},
												Expression:UsingAs: local Function(String is className, [NamedArg] is args){
													:synthesizeFor(c: c, asExpr: seg, pkgPrefix: pkgPrefix);
												},
												Expression:ArrayLit: local Function([Expression] is grpItems){
													times(count: grpItems:length(), worker: local Function(Int is gi){
														local Expression is g: grpItems:get(index: gi);
														match(on: g, when: [
															Expression:UsingAs: local Function(String is gclassName, [NamedArg] is gargs){
																:synthesizeFor(c: c, asExpr: g, pkgPrefix: pkgPrefix);
															},
															else: {}
														]);
													});
												},
												else: {}
											]);
										});
									},
									else: {}
								]);
							});
						},
						else: {}
					]);
				});
			});
			times(count: c:members:length(), worker: local Function(Int is mi){
				local Member is m: c:members:get(index: mi);
				if({ m:kind == MemberKind:CLASS }, {
					local [ClassInfo] is one: [m:nestedClass];
					:synthesizeInto(classes: one);
				});
			});
			# an inner class inherits the enclosing
			# chain's as-imports — its instances carry their own synthesized
			# fields, so the inherited functions dispatch on the inner.
			:synthesizeInheritedImports(cls: c);
		});
	}

	## Walks [cls]'s base lattice and synthesizes each ancestor's as-entries
	## onto [cls] itself (deduplicated per target by the field-presence
	## check in synthesizeFor).
	##
	## @param cls: The class receiving the inherited imports.
	## @param visited: The visited-class set — the walk marks on entry and
	## terminates on revisit (any depth, cycles included).
	Function is synthesizeInheritedImports(ClassInfo is cls, Map of String to String is visited: Map:init()){
		:synthesizeInheritedImportsFrom(target: cls, cur: cls, visited: visited);
	}

	Function is synthesizeInheritedImportsFrom(ClassInfo is target, ClassInfo is cur, Map of String to String is visited){
		local String is curKey: cur:namespaceJoined() . ':' . cur:name;
		if({ visited:has(key: curKey) }, {
			return;
		});
		visited:set(key: curKey, value: 'true');
		each(list: cur:baseClasses, action: local Function(String is baseName){
			local ClassInfo is base: :findLoadedBaseClass(childCls: cur, baseName: baseName);
			if({ base:name != '' }, {
				times(count: base:members:length(), worker: local Function(Int is mi){
					local Member is m: base:members:get(index: mi);
					if({ m:name == 'using' && m:hasInit }, {
						match(on: m:initExpr, when: [
							Expression:ArrayLit: local Function([Expression] is items){
								times(count: items:length(), worker: local Function(Int is ii){
									match(on: items:get(index: ii), when: [
										Expression:ArrayLit: local Function([Expression] is subItems){
											local String is pkgPrefix: '';
											times(count: subItems:length(), worker: local Function(Int is si){
												local Expression is seg: subItems:get(index: si);
												match(on: seg, when: [
													Expression:StringLit: local Function(String is value){
														if({ value != '*' }, {
															if({ pkgPrefix == '' }, {
																pkgPrefix: value;
															}, {
																pkgPrefix: pkgPrefix . ':' . value;
															});
														});
													},
													Expression:UsingAs: local Function(String is className, [NamedArg] is args){
														:synthesizeFor(c: target, asExpr: seg, pkgPrefix: pkgPrefix);
													},
													Expression:ArrayLit: local Function([Expression] is grpItems){
														times(count: grpItems:length(), worker: local Function(Int is gi){
															local Expression is g: grpItems:get(index: gi);
															match(on: g, when: [
																Expression:UsingAs: local Function(String is gclassName, [NamedArg] is gargs){
																	:synthesizeFor(c: target, asExpr: g, pkgPrefix: pkgPrefix);
																},
																else: {}
															]);
														});
													},
													else: {}
												]);
											});
										},
										else: {}
									]);
								});
							},
							else: {}
						]);
					});
				});
				:synthesizeInheritedImportsFrom(target: target, cur: base, visited: visited);
			});
		});
	}

	## Synthesizes the hidden field for one as-entry when its target is
	## field-ful. The synthesized initializer is the constructor call with
	## the as-form's literal arguments, so argument checking happens
	## through the ordinary field-init path.
	##
	## @param c: The importing class.
	## @param asExpr: The USING_AS expression node.
	Function is synthesizeFor(ClassInfo is c, Expression is asExpr, String is pkgPrefix: ''){
		local String is targetName: '';
		local [NamedArg] is asArgs: [];
		match(on: asExpr, when: [
			Expression:UsingAs: local Function(String is className, [NamedArg] is args){
				targetName: className;
				asArgs: args;
			},
			else: {}
		]);
		local ClassInfo is target: if({ pkgPrefix != '' }, {
			:findLoadedClassInNamespace(name: targetName, nsJoined: pkgPrefix);
		}, {
			:findLoadedClass(name: targetName);
		});
		if({ target:name == '' }, {
			return;
		});
		local String is alias: asExpr:usingAsAlias;
		if({ alias == '' && !:isFieldFul(c: target) }, {
			return;
		});
		local String is fieldName: if({ alias != '' }, { alias }, { '_import_' . targetName });
		local Boolean is already: false;
		local [Member] is members: c:members;
		while([Int is mi: 0], { !already && mi < members:length() }, {
			local Member is m: members:get(index: mi);
			if({ m:name == fieldName }, {
				# an inherited-import synthesis
				# finds the field already synthesized from the class's own
				# using (or a prior ancestor hop) — deduplicate silently. A
				# DECLARED member with that name is still a collision.
				local Boolean is isCallInit: false;
				if({ m:kind == MemberKind:FIELD && m:hasInit }, {
					match(on: m:initExpr, when: [
						Expression:Call: local Function(CallData is call){
							isCallInit: true;
						},
						else: {}
					]);
				});
				if({ isCallInit }, {
					already: true;
				}, {
					:parseErrors:push(item: :errText:errSyntheticImportCollision(fieldName: fieldName, className: c:name));
				});
			});
			mi++;
		});
		if({ already }, {
			return;
		});
		local Member is field: Member(kind: MemberKind:FIELD);
		field:name: fieldName;
		field:memberType: Type(name: targetName);
		local Expression is recv: Expression:Ident(name: targetName);
		local CallData is callData: CallData(target: recv, name: 'init', args: asArgs);
		local Expression is ctor: Expression:Call(call: callData);
		field:hasInit: true;
		field:initExpr: ctor;
		field:setSourceFile(file: c:sourceFile);
		field:setLine(line: asExpr:line);
		members:push(item: field);
	}

	## True when [c] declares real fields (metadata pseudo-members excluded).
	##
	## @param c: Candidate [ClassInfo] definition.
	## @return: true when field-ful.
	Function of Boolean is isFieldFul(ClassInfo is c){
		local Boolean is found: false;
		while([Int is mi: 0], { !found && mi < c:members:length() }, {
			local Member is m: c:members:get(index: mi);
			if({ m:kind == MemberKind:FIELD && m:name != 'using' && m:name != 'namespace' && m:name != 'castable' }, {
				found: true;
			});
			mi++;
		});
		return found;
	}

	## Finds an already-loaded class by name (top level only; nested
	## classes are not importable — one class per named file).
	##
	## @param name: Class name.
	## @return: The [ClassInfo], or an empty-named node when absent.
	Function of ClassInfo is findLoadedClass(String is name){
		local ClassInfo is res: ClassInfo(name: '', baseClass: '', members: []);
		local Boolean is found: false;
		local Int is count: :loadedClasses:length();
		while(
			[Int is idx: 0],
			{ !found && idx < count },
			{
				local ClassInfo is cand: :loadedClasses:get(index: idx);
				idx++;
				if({ cand:name == name }, {
					res: cand;
					found: true;
				});
			}
		);
		return res;
	}

	## Resolves [baseName] as a parent of [childCls], checking [childCls]'s
	## `using` imports first and never returning [childCls] itself.
	Function of ClassInfo is findLoadedBaseClass(ClassInfo is childCls, String is baseName){
		local String is selfKey: childCls:namespaceJoined() . ':' . childCls:name;
		local Int is mi: 0;
		while({ mi < childCls:members:length() }, {
			local Member is m: childCls:members:get(index: mi);
			if({ m:name == 'using' && m:hasInit }, {
				local ClassInfo is impMatch: ClassInfo(name: '', baseClass: '', members: []);
				match(on: m:initExpr, when: [
					Expression:ArrayLit: local Function([Expression] is items){
						local Int is ii: 0;
						while({ impMatch:name == '' && ii < items:length() }, {
							match(on: items:get(index: ii), when: [
								Expression:ArrayLit: local Function([Expression] is subItems){
									local String is nsJoined: '';
									local Boolean is hasName: false;
									times(count: subItems:length(), worker: local Function(Int is si){
										local Expression is seg: subItems:get(index: si);
										match(on: seg, when: [
											Expression:StringLit: local Function(String is s){
												if({ s != '*' }, {
													nsJoined: if({ nsJoined == '' }, { s }, { nsJoined . ':' . s });
												});
											},
											Expression:Ident: local Function(String is s){
												if({ s == baseName }, { hasName: true; });
											},
											Expression:ArrayLit: local Function([Expression] is grpItems){
												times(count: grpItems:length(), worker: local Function(Int is gi){
													match(on: grpItems:get(index: gi), when: [
														Expression:Ident: local Function(String is gs){
															if({ gs == baseName }, { hasName: true; });
														}
													], default: {});
												});
											}
										], default: {});
									});
									if({ hasName && nsJoined != '' }, {
										local ClassInfo is cand: :findLoadedClassInNamespace(name: baseName, nsJoined: nsJoined);
										if({ cand:name != '' && (cand:namespaceJoined() . ':' . cand:name) != selfKey }, {
											impMatch: cand;
										});
									});
								}
							], default: {});
							ii++;
						});
					}
				], default: {});
				if({ impMatch:name != '' }, { return impMatch; });
			});
			mi++;
		});
		local ClassInfo is sameNs: :findLoadedClassInNamespace(name: baseName, nsJoined: childCls:namespaceJoined());
		if({ sameNs:name != '' && (sameNs:namespaceJoined() . ':' . sameNs:name) != selfKey }, {
			return sameNs;
		});
		local Int is count: :loadedClasses:length();
		local Int is idx: 0;
		while({ idx < count }, {
			local ClassInfo is cand: :loadedClasses:get(index: idx);
			idx++;
			if({ cand:name == baseName && (cand:namespaceJoined() . ':' . cand:name) != selfKey }, {
				return cand;
			});
		});
		return ClassInfo(name: '', baseClass: '', members: []);
	}

	## Looks up a loaded class by exact class [name] and colon-joined namespace [nsJoined].
	Function of ClassInfo is findLoadedClassInNamespace(String is name, String is nsJoined){
		local ClassInfo is res: ClassInfo(name: '', baseClass: '', members: []);
		local Boolean is found: false;
		local Int is count: :loadedClasses:length();
		while(
			[Int is idx: 0],
			{ !found && idx < count },
			{
				local ClassInfo is cand: :loadedClasses:get(index: idx);
				idx++;
				if({ cand:name == name && cand:namespaceJoined() == nsJoined }, {
					res: cand;
					found: true;
				});
			}
		);
		return res;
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
		Loops:range(start: 0, end: :loadedClasses:length(), worker: local Function(Int is ci){
			local ClassInfo is c: :loadedClasses:get(index: ci);
			if({ c:baseClass != 'Enum' && c:baseClasses:length() == 0 && c:name != 'Any' }, {
				c:withBaseClasses(name: c:name, baseClasses: ['Class'], members: c:members);
			});
		});
	}

}
