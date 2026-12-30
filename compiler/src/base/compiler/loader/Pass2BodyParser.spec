#! Package base:compiler:loader
#! Pass 2 of two-pass parsing: builds the frozen [InfixRegistry] from Pass 1
#! class/method headers and parses deferred method bodies across worker threads
#! with deterministic error ordering.

Class is Pass2BodyParser{
	replace [String] is namespace: ['base', 'compiler', 'loader'];

	merge [[String]] is using: [
		['base', 'compiler', 'ast', [ClassInfo, Member, MemberKind, Parameter, Expression, NamedArg]],
		['base', 'compiler', 'lexer', [Keyword, TokenKind, Operator, Punctuation]],
		['base', 'compiler', 'parser', [Parser, InfixRegistry, InfixSignature, PrecedenceLevel]],
		['base', 'compiler', 'plugin', PluginScopeMap],
		['base', 'compiler', 'loader', Loader],
		['base', 'compiler', Error],
		['base', 'sys', 'thread', [ThreadScope, Task]],
		['base', 'struct', Map],
		['base', 'iterator']
	];

	## Per-class parse errors collected by a parallel Pass 2 worker, keyed by class index.
	Map[Int, [String]] is workerClassErrors: Map();

	replace Function is init(){
		workerClassErrors: Map();
	}

	## Builds the Pass 1 [InfixRegistry] over all loaded classes (and nested classes),
	## recording every `as Function` signature and each class's resolved `as Class()`
	## provider chain (direct + inherited via `baseClasses`).
	Function of InfixRegistry is buildInfixRegistry(Loader is loader, [ClassInfo] is classes){
		local InfixRegistry is reg: ();
		times classes:length() { (Int is ci)
			collectProviderSignatures(c: classes:get(index: ci), reg: reg);
		}
		if { reg:isEmpty() } then {
			return reg;
		}
		times classes:length() { (Int is ci)
			collectClassProviders(c: classes:get(index: ci), loader: loader, reg: reg);
		}
		return reg;
	}

	local Function is collectProviderSignatures(ClassInfo is c, InfixRegistry is reg){
		local String is clsKey: c:namespaceJoined() . ':' . c:name;
		times c:members:length() { (Int is mi)
			local Member is m: c:members:get(index: mi);
			if { m:kind == MemberKind:CLASS } then {
				collectProviderSignatures(c: m:nestedClass, reg: reg);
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
				reg:addProviderSignature(
					providerKey: clsKey,
					sig: InfixSignature(
						name: m:name,
						minArity: minArity,
						maxArity: maxArity,
						paramNames: paramNames,
						paramIsFunction: paramIsFn
					)
				);
			}
		}
	}

	local Function is collectClassProviders(ClassInfo is c, Loader is loader, InfixRegistry is reg){
		local String is clsKey: c:namespaceJoined() . ':' . c:name;
		local [String] is providers: [];
		local Map of String is seenProv: Map();
		local Map of String is visited: Map();
		seenProv:set(key: clsKey, value: 'true');
		providers:push(item: clsKey);
		walkProvidersFrom(cur: c, loader: loader, providers: providers, seenProv: seenProv, visited: visited);
		reg:setClassProviders(classKey: clsKey, providers: providers);
		times c:members:length() { (Int is mi)
			local Member is m: c:members:get(index: mi);
			if { m:kind == MemberKind:CLASS } then {
				collectClassProviders(c: m:nestedClass, loader: loader, reg: reg);
			}
		}
	}

	local Function is walkProvidersFrom(
		ClassInfo is cur,
		Loader is loader,
		[String] is providers,
		Map of String is seenProv,
		Map of String is visited
	){
		local String is curKey: cur:namespaceJoined() . ':' . cur:name;
		if { visited:has(key: curKey) } then {
			return;
		}
		visited:set(key: curKey, value: 'true');
		extractUsingAsProviders(c: cur, loader: loader, providers: providers, seenProv: seenProv);
		each cur:baseClasses { (String is baseName)
			local ClassInfo is base: loader:findLoadedBaseClass(childCls: cur, baseName: baseName);
			if { base:name != '' } then {
				local String is baseKey: base:namespaceJoined() . ':' . base:name;
				if { !seenProv:has(key: baseKey) } then {
					seenProv:set(key: baseKey, value: 'true');
					providers:push(item: baseKey);
				}
				walkProvidersFrom(cur: base, loader: loader, providers: providers, seenProv: seenProv, visited: visited);
			}
		}
	}

	local Function is extractUsingAsProviders(
		ClassInfo is c,
		Loader is loader,
		[String] is providers,
		Map of String is seenProv
	){
		times c:members:length() { (Int is mi)
			local Member is m: c:members:get(index: mi);
			if { m:name == 'using' && m:hasInit } then {
				match m:initExpr when [
					Expression:ArrayLit: local Function([Expression] is items){
						times items:length() { (Int is ii)
							match items:get(index: ii) when [
								Expression:ArrayLit: local Function([Expression] is subItems){
									local String is pkgPrefix: '';
									times subItems:length() { (Int is si)
										local Expression is seg: subItems:get(index: si);
										match seg when [
											Expression:StringLit: local Function(String is value){
												if { value != '*' } then {
													pkgPrefix: if({ pkgPrefix == '' }, { value }, { pkgPrefix . ':' . value });
												}
											},
											Expression:UsingAs: local Function(String is className, [NamedArg] is args){
												recordResolvedProvider(targetName: className, pkgPrefix: pkgPrefix, loader: loader, providers: providers, seenProv: seenProv);
											},
											Expression:ArrayLit: local Function([Expression] is grpItems){
												times grpItems:length() { (Int is gi)
													match grpItems:get(index: gi) when [
														Expression:UsingAs: local Function(String is gclassName, [NamedArg] is gargs){
															recordResolvedProvider(targetName: gclassName, pkgPrefix: pkgPrefix, loader: loader, providers: providers, seenProv: seenProv);
														},
														else: {}
													]
												}
											},
											else: {}
										]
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

	local Function is recordResolvedProvider(
		String is targetName,
		String is pkgPrefix,
		Loader is loader,
		[String] is providers,
		Map of String is seenProv
	){
		local ClassInfo is target: if({ pkgPrefix != '' }, {
			loader:findLoadedClassInNamespace(name: targetName, nsJoined: pkgPrefix);
		}, {
			loader:findLoadedClass(name: targetName);
		});
		if { target:name == '' } then {
			return;
		}
		local String is tKey: target:namespaceJoined() . ':' . target:name;
		if { !seenProv:has(key: tKey) } then {
			seenProv:set(key: tKey, value: 'true');
			providers:push(item: tKey);
		}
	}

	## Parses all deferred method bodies in [c] (and any nested classes) using [registry] and [pluginScopes].
	Function is parseClassBodies(
		ClassInfo is c,
		InfixRegistry is registry,
		[String] is errOut,
		PluginScopeMap is pluginScopes: PluginScopeMap()
	){
		local String is clsKey: c:namespaceJoined() . ':' . c:name;
		times c:members:length() { (Int is mi)
			local Member is m: c:members:get(index: mi);
			if { m:kind == MemberKind:CLASS } then {
				parseClassBodies(c: m:nestedClass, registry: registry, errOut: errOut, pluginScopes: pluginScopes);
			}
			if { m:kind == MemberKind:METHOD && m:hasDeferredBody } then {
				local Parser is p: (tokens: m:deferredBodyTokens);
				local String is sf: if({ m:sourceFile != '' }, { m:sourceFile }, { c:sourceFile });
				p:setPlugins(plugins: pluginScopes:forFile(filePath: sf));
				p:setSourceFile(file: sf);
				p:setInfixContext(registry: registry, classKey: clsKey);
				m:body: p:parseMethodBody(params: m:params);
				m:clearDeferredBody();
				if { p:hasErrors() } then {
					local [Error] is errs: p:getErrors();
					times errs:length() { (Int is ei)
						errOut:push(item: errs:get(index: ei):toString());
					}
				}
			}
		}
	}

	## Serial Pass 2: parses all deferred method bodies in deterministic class order.
	Function of [String] is parseBodiesSerial(
		[ClassInfo] is classes,
		InfixRegistry is registry,
		PluginScopeMap is pluginScopes: PluginScopeMap()
	){
		local [String] is errs: [];
		times classes:length() { (Int is ci)
			parseClassBodies(c: classes:get(index: ci), registry: registry, errOut: errs, pluginScopes: pluginScopes);
		}
		return errs;
	}

	local Function of Int is countClassBodyTokens(ClassInfo is c){
		local Int is total: 0;
		times c:members:length() { (Int is mi)
			local Member is m: c:members:get(index: mi);
			if { m:kind == MemberKind:CLASS } then {
				total: total + countClassBodyTokens(c: m:nestedClass);
			}
			if { m:kind == MemberKind:METHOD && m:hasDeferredBody } then {
				total: total + m:deferredBodyTokens:length();
			}
		}
		return total;
	}

	local Function of [[Int]] is partitionClassesByBodyTokens([ClassInfo] is classes, Int is nWorkers){
		local Int is nCls: classes:length();
		local [Int] is weights: [];
		local [Int] is order: [];
		times nCls { (Int is i)
			weights:push(item: countClassBodyTokens(c: classes:get(index: i)));
			order:push(item: i);
		}
		# Insertion sort descending by token weight (LPT scheduling).
		local Int is si: 1;
		while { si < nCls } {
			local Int is keyIdx: order:get(index: si);
			local Int is keyW: weights:get(index: keyIdx);
			local Int is j: si - 1;
			while { j >= 0 && weights:get(index: order:get(index: j)) < keyW } {
				order:set(index: j + 1, item: order:get(index: j));
				j--;
			}
			order:set(index: j + 1, item: keyIdx);
			si++;
		}
		local [[Int]] is buckets: [];
		local [Int] is loads: [];
		times nWorkers { (Int is wi)
			buckets:push(item: []);
			loads:push(item: 0);
		}
		times nCls { (Int is oi)
			local Int is clsIdx: order:get(index: oi);
			local Int is bestW: 0;
			local Int is bestLoad: loads:get(index: 0);
			local Int is wi: 1;
			while { wi < nWorkers } {
				local Int is l: loads:get(index: wi);
				if { l < bestLoad } then {
					bestLoad: l;
					bestW: wi;
				}
				wi++;
			}
			buckets:get(index: bestW):push(item: clsIdx);
			loads:set(index: bestW, item: bestLoad + weights:get(index: clsIdx));
		}
		return buckets;
	}

	local Function of Task of Pass2BodyParser is spawnBodyWorker(
		ThreadScope is scope,
		[Int] is myBucket,
		[ClassInfo] is classes,
		InfixRegistry is registry,
		PluginScopeMap is pluginScopes
	){
		local >>[Int]<< is myIdxQ: ();
		myIdxQ:push(item: myBucket);
		local >>[ClassInfo]<< is clsQ: ();
		clsQ:push(item: classes);
		local >>InfixRegistry<< is regQ: ();
		regQ:push(item: registry);
		local >>PluginScopeMap<< is scopeQ: ();
		scopeQ:push(item: pluginScopes);
		return scope:spawnTyped(task: local Function of Pass2BodyParser(){
			local Pass2BodyParser is worker: ();
			local [Int] is myIndices: myIdxQ:pop(default: []);
			local [ClassInfo] is classesLocal: clsQ:pop(default: []);
			local InfixRegistry is regLocal: regQ:pop(default: InfixRegistry());
			local PluginScopeMap is scopesLocal: scopeQ:pop(default: PluginScopeMap());
			times myIndices:length() { (Int is k)
				local Int is clsIdx: myIndices:get(index: k);
				local [String] is clsErrs: [];
				worker:parseClassBodies(c: classesLocal:get(index: clsIdx), registry: regLocal, errOut: clsErrs, pluginScopes: scopesLocal);
				if { clsErrs:length() > 0 } then {
					worker:workerClassErrors:set(key: clsIdx, value: clsErrs);
				}
			}
			return worker;
		});
	}

	## Parallel Pass 2: parses all deferred method bodies across [threads] workers
	## inside [scope], merging parse errors in deterministic class index order.
	Function of [String] is parseBodiesScoped(
		[ClassInfo] is classes,
		InfixRegistry is registry,
		ThreadScope is scope,
		Int is threads: 1,
		PluginScopeMap is pluginScopes: PluginScopeMap()
	){
		local Int is nCls: classes:length();
		if { threads <= 1 || nCls <= 1 } then {
			return parseBodiesSerial(classes: classes, registry: registry, pluginScopes: pluginScopes);
		}

		# Warm up enum held slots on the main thread before spawning workers.
		local Int is _warm: PrecedenceLevel:values():length()
			+ Operator:values():length()
			+ Punctuation:values():length()
			+ Keyword:values():length()
			+ TokenKind:values():length();

		registry:freeze();
		pluginScopes:freeze();

		local Int is nWorkers: if({ threads < nCls }, { threads }, { nCls });
		local [[Int]] is buckets: partitionClassesByBodyTokens(classes: classes, nWorkers: nWorkers);

		local [Task of Pass2BodyParser] is workerTasks: [];
		local Int is w: 0;
		while { w < nWorkers } {
			workerTasks:push(item: spawnBodyWorker(
				scope: scope,
				myBucket: buckets:get(index: w),
				classes: classes,
				registry: registry,
				pluginScopes: pluginScopes
			));
			w++;
		}

		local Map[Int, [String]] is allClassErrs: Map();
		local [String] is emptyErrs: [];
		times workerTasks:length() { (Int is wi)
			local Pass2BodyParser is doneWorker: workerTasks:get(index: wi):await();
			local Array of Int is errKeys: doneWorker:workerClassErrors:keys();
			errKeys:each(action: local Function(Int is ck){
				allClassErrs:set(key: ck, value: doneWorker:workerClassErrors:get(key: ck, default: emptyErrs));
			});
		}

		local [String] is merged: [];
		times nCls { (Int is ci)
			if { allClassErrs:has(key: ci) } then {
				local [String] is clsErrs: allClassErrs:get(key: ci, default: emptyErrs);
				times clsErrs:length() { (Int is ei)
					merged:push(item: clsErrs:get(index: ei));
				}
			}
		}
		return merged;
	}
}
