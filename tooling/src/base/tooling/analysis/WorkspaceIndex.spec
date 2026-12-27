#! Package base:tooling:analysis
#! Cross-file class, inheritance, and member index shared by `speclint`,
#! `speclsp`, and IDE tooling (diagnostics, quick-fixes, and autocomplete).

Class is WorkspaceIndex{
	replace [String] is namespace: ['base', 'tooling', 'analysis'];

	merge [[String]] is using: [
		['base', 'compiler', 'ast', [ClassInfo, Expression, Member, MemberKind, NamedArg, ProgramNode]],
		['base', 'compiler', 'lexer', Keyword],
		['base', 'compiler', 'loader', Loader],
		['base', 'struct', Map],
		['base', 'tooling', 'analysis', ProjectSourceResolver]
	];

	local Map of ClassInfo is byName: Map();
	local Boolean is populated: false;

	## True when no classes have been indexed yet.
	Function of Boolean is isEmpty(){
		return !populated;
	}

	## True when [name] is a built-in compiler/stdlib root type.
	Function of Boolean is isImplicitRoot(String is name){
		return name == 'Any' || name == 'Object' || name == 'Class'
			|| name == 'Partial' || name == 'Interface' || name == 'Enum' || name == 'Form'
			|| name == 'Stringable' || name == 'Loadable';
	}

	## True when [cls] belongs to the `base:sysinternal` C-runtime floor namespace
	## (where `;`-terminated methods denote native runtime bindings).
	Function of Boolean is isSysInternalClass(ClassInfo is cls){
		local String is ns: cls:namespaceJoined();
		if { ns == 'base:sysinternal' || ns:startsWith(prefix: 'base:sysinternal:') } then {
			return true;
		}
		return cls:sourceFile:contains(needle: 'base/sysinternal/');
	}

	## True when [m] is a bodyless (abstract / interface) method signature.
	Function of Boolean is isAbstractMethod(Member is m){
		return m:kind == MemberKind:METHOD && m:isAbstract;
	}

	## Indexes all top-level and nested classes declared in [program].
	Function is indexProgram(ProgramNode is program){
		times program:classes:length() { (Int is ci)
			indexClass(cls: program:classes:get(index: ci));
		}
	}

	## Indexes [cls] and any nested classes under both short and qualified names.
	Function is indexClass(ClassInfo is cls){
		if { cls:name == '' } then { return; }
		byName[cls:name]: cls;
		local String is full: cls:fullQualifiedName();
		if { full != '' && full != cls:name } then {
			byName[full]: cls;
		}
		populated: true;
		times cls:members:length() { (Int is mi)
			local Member is m: cls:members:get(index: mi);
			if { m:kind == MemberKind:CLASS && m:nestedClass:name != '' } then {
				indexClass(cls: m:nestedClass);
			}
		}
	}

	## Loads [filePath] and all of its transitive imports via [Loader] and indexes them.
	Function is indexFromLoader(String is filePath, String is workspaceRoot: ''){
		if { filePath == '' } then { return; }
		local Loader is loader: ();
		ProjectSourceResolver():configureLoader(loader: loader, startPath: filePath, workspaceRoot: workspaceRoot);
		local ProgramNode is prog: loader:loadProgram(rootPath: filePath);
		loader:cleanup();
		indexProgram(program: prog);
	}

	## Looks up a [ClassInfo] by short or qualified [name], or [ClassInfo:EMPTY] if absent.
	Function of ClassInfo is findClass(String is name){
		if { name == '' } then { return ClassInfo:EMPTY; }
		if { byName:has(key: name) } then {
			return byName:get(key: name, default: ClassInfo:EMPTY);
		}
		if { name:contains(needle: ':') } then {
			local Int is lastColon: -1;
			times name:length() { (Int is ci)
				if { name:charAt(index: ci, default: '') == ':' } then { lastColon: ci; }
			}
			if { lastColon >= 0 && lastColon + 1 < name:length() } then {
				local String is shortName: name:substring(start: lastColon + 1, end: name:length());
				if { byName:has(key: shortName) } then {
					return byName:get(key: shortName, default: ClassInfo:EMPTY);
				}
			}
		}
		return ClassInfo:EMPTY;
	}

	local Function of Boolean is groupImportsName([Expression] is items, String is target){
		local Int is i: 0;
		while { i < items:length() } {
			local Boolean is matched: match(on: items:get(index: i), when: [
				Expression:Ident: local Function of Boolean(String is name){ return name == target; },
				Expression:UsingAs: local Function of Boolean(String is className, [NamedArg] is _args){ return className == target; },
				else: { false }
			]);
			if { matched } then { return true; }
			i++;
		}
		return false;
	}

	local Function of ClassInfo is findImportedClass(ClassInfo is scopeCls, String is name){
		local Int is mi: 0;
		while { mi < scopeCls:members:length() } {
			local Member is m: scopeCls:members:get(index: mi);
			if { m:name == 'using' && m:hasInit } then {
				local ClassInfo is hit: ClassInfo:EMPTY;
				match m:initExpr when [
					Expression:ArrayLit: local Function([Expression] is entries){
						local Int is ei: 0;
						while { hit:name == '' && ei < entries:length() } {
							match entries:get(index: ei) when [
								Expression:ArrayLit: local Function([Expression] is segs){
									local Int is nSegs: segs:length();
									if { nSegs >= 2 } then {
										local String is pkg: '';
										local Int is si: 0;
										while { si < nSegs - 1 } {
											local String is part: match(on: segs:get(index: si), when: [
												Expression:StringLit: local Function of String(String is value){ return value; },
												Expression:Ident: local Function of String(String is id){ return id; },
												else: { '' }
											]);
											if { part != '' } then {
												if { pkg == '' } then {
													pkg: part;
												} else {
													pkg: "{{pkg}}:{{part}}";
												}
											}
											si++;
										}
										if { pkg != '' } then {
											local Expression is tail: segs:get(index: nSegs - 1);
											local Boolean is imported: match(on: tail, when: [
												Expression:Ident: local Function of Boolean(String is id){ return id == name; },
												Expression:UsingAs: local Function of Boolean(String is className, [NamedArg] is _args){ return className == name; },
												Expression:ArrayLit: local Function of Boolean([Expression] is group){ return groupImportsName(items: group, target: name); },
												Expression:StringLit: local Function of Boolean(String is value){ return value == '*'; },
												else: { false }
											]);
											if { imported } then {
												local String is qualified: "{{pkg}}:{{name}}";
												if { byName:has(key: qualified) } then {
													hit: byName:get(key: qualified, default: ClassInfo:EMPTY);
												}
											}
										}
									}
								},
								else: {}
							]
							ei++;
						}
					},
					else: {}
				]
				if { hit:name != '' } then { return hit; }
			}
			mi++;
		}
		return ClassInfo:EMPTY;
	}

	## Resolves [name] in the lexical scope of [scopeCls] (qualified name,
	## [scopeCls]'s `using` imports, same namespace, then bare-name fallback).
	Function of ClassInfo is findClassInScope(ClassInfo is scopeCls, String is name){
		if { name == '' } then { return ClassInfo:EMPTY; }
		if { name:contains(needle: ':') && byName:has(key: name) } then {
			return byName:get(key: name, default: ClassInfo:EMPTY);
		}
		local ClassInfo is imported: findImportedClass(scopeCls: scopeCls, name: name);
		if { imported:name != '' } then {
			return imported;
		}
		local String is scopeNs: scopeCls:namespaceJoined();
		if { scopeNs != '' } then {
			local String is samePkg: "{{scopeNs}}:{{name}}";
			if { byName:has(key: samePkg) } then {
				return byName:get(key: samePkg, default: ClassInfo:EMPTY);
			}
		}
		return findClass(name: name);
	}

	local Function is pushResolvedParents(ClassInfo is cls, [ClassInfo] is queue, Map of Boolean is queued){
		times cls:baseClasses:length() { (Int is bi)
			local String is bn: cls:baseClasses:get(index: bi);
			if { bn != '' } then {
				local ClassInfo is anc: findClassInScope(scopeCls: cls, name: bn);
				if { anc:name != '' } then {
					local String is key: anc:fullQualifiedName();
					if { !queued:has(key: key) } then {
						queued[key]: true;
						queue:push(item: anc);
					}
				}
			}
		}
		if { cls:baseClass != '' } then {
			local ClassInfo is anc: findClassInScope(scopeCls: cls, name: cls:baseClass);
			if { anc:name != '' } then {
				local String is key: anc:fullQualifiedName();
				if { !queued:has(key: key) } then {
					queued[key]: true;
					queue:push(item: anc);
				}
			}
		}
	}

	## Returns all resolved transitive ancestors of [cls] in breadth-first order (cycle-safe).
	Function of [ClassInfo] is ancestorsOf(ClassInfo is cls){
		local [ClassInfo] is result: [];
		local [ClassInfo] is queue: [];
		local Map of Boolean is queued: Map();
		local String is selfKey: cls:fullQualifiedName();
		if { selfKey != '' } then { queued[selfKey]: true; }
		pushResolvedParents(cls: cls, queue: queue, queued: queued);
		local Int is qi: 0;
		while { qi < queue:length() } {
			local ClassInfo is anc: queue:get(index: qi);
			result:push(item: anc);
			pushResolvedParents(cls: anc, queue: queue, queued: queued);
			qi++;
		}
		return result;
	}

	## Returns all visible members of [cls] (declared plus non-local inherited),
	## with subclass members shadowing ancestor members of the same name.
	Function of [Member] is allMembersOf(ClassInfo is cls){
		local [Member] is out: [];
		local Map of Boolean is seen: Map();
		times cls:members:length() { (Int is mi)
			local Member is m: cls:members:get(index: mi);
			if { m:name != '' } then {
				seen[m:name]: true;
				out:push(item: m);
			}
		}
		local [ClassInfo] is ancestors: ancestorsOf(cls: cls);
		times ancestors:length() { (Int is ai)
			local ClassInfo is anc: ancestors:get(index: ai);
			times anc:members:length() { (Int is ami)
				local Member is am: anc:members:get(index: ami);
				if { am:name != '' && !am:hasModifier(kw: Keyword:LOCAL) && !seen:has(key: am:name) } then {
					seen[am:name]: true;
					out:push(item: am);
				}
			}
		}
		return out;
	}

	## True when [cls] or any non-Interface ancestor provides a concrete implementation of [methodName].
	Function of Boolean is hasConcreteImpl(ClassInfo is cls, String is methodName){
		local Int is mi: 0;
		while { mi < cls:members:length() } {
			local Member is m: cls:members:get(index: mi);
			if { m:kind == MemberKind:METHOD && m:name == methodName && !isAbstractMethod(m: m) } then {
				return true;
			}
			mi++;
		}
		local [ClassInfo] is ancestors: ancestorsOf(cls: cls);
		local Int is ai: 0;
		while { ai < ancestors:length() } {
			local ClassInfo is anc: ancestors:get(index: ai);
			if { anc:declKind != 'Interface' } then {
				local Int is ami: 0;
				while { ami < anc:members:length() } {
					local Member is am: anc:members:get(index: ami);
					if { am:kind == MemberKind:METHOD && am:name == methodName && !isAbstractMethod(m: am) } then {
						return true;
					}
					ami++;
				}
			}
			ai++;
		}
		return false;
	}

	## Returns all abstract methods required by transitive `Interface` / `Partial`
	## ancestors of [cls] that [cls] does not yet concretely implement.
	Function of [Member] is unimplementedAbstractsOf(ClassInfo is cls){
		local [Member] is missing: [];
		local Map of Boolean is reported: Map();
		local [ClassInfo] is ancestors: ancestorsOf(cls: cls);
		times ancestors:length() { (Int is ai)
			local ClassInfo is anc: ancestors:get(index: ai);
			if { anc:declKind == 'Interface' || anc:declKind == 'Partial' } then {
				times anc:members:length() { (Int is ami)
					local Member is am: anc:members:get(index: ami);
					if { !am:hasModifier(kw: Keyword:HELD) && isAbstractMethod(m: am) && !reported:has(key: am:name) } then {
						if { !hasConcreteImpl(cls: cls, methodName: am:name) } then {
							reported[am:name]: true;
							missing:push(item: am);
						}
					}
				}
			}
		}
		return missing;
	}
}
