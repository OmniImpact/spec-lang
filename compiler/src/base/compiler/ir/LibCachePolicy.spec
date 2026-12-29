#! Package base:compiler:ir
#! Single source of truth for library path normalization, tier classification,
#! slice-key sanitization, generic-method eligibility, and cache flag keys.

Class is LibCachePolicy{
	replace [String] is namespace: ['base', 'compiler', 'ir'];

	merge [[String]] is using: [
		['base', 'compiler', 'ast', [ClassInfo, Member, MemberKind, Parameter, Type]],
		['base', 'compiler', 'lexer', Keyword],
		['base', 'struct', [Array, Map, as Sort()]],
		['base', 'sys', [as Process(), as Uri()]],
		['base', 'iterator']
	];

	## Normalizes [rawPath] for consistent cache and library-prefix lookups.
	held Function of String is normPath(String is rawPath){
		if { rawPath == '' } then { return ''; }
		local String is clean: Uri:cleanPath(rawPath: rawPath);
		if { Process:osName() == 'windows' } then {
			return clean:toLower();
		}
		return clean;
	}

	## Converts configured [libDirs] into normalized trailing-slash prefixes.
	held Function of [String] is normalizeDirPrefixes([String] is libDirs){
		local [String] is out: [];
		each libDirs { (String is rawDir)
			local String is clean: LibCachePolicy:normPath(rawPath: rawDir);
			while { clean:length() > 1 && clean:endsWith(suffix: '/') } {
				clean: clean:substring(start: 0, end: clean:length() - 1);
			}
			if { clean != '' } then {
				out:push(item: "{{clean}}/");
			}
		}
		return out;
	}

	held local Function of Boolean is isBuiltinToolchainPath(String is sf){
		return sf:startsWith(prefix: 'stdlib/src/base/') || sf:contains(needle: '/stdlib/src/base/')
			|| sf:startsWith(prefix: 'compiler/src/base/sysinternal/')
			|| sf:startsWith(prefix: 'base/sysinternal/')
			|| sf:contains(needle: '/base/sysinternal/');
	}

	## Returns true when [rawPath] belongs to a built-in toolchain library root
	## (`stdlib/src/base/` or `base/sysinternal/`) and is not overridden by an
	## explicit prefix in [explicitLibPrefixes].
	held Function of Boolean is isStdlibPath(String is rawPath, [String] is explicitLibPrefixes: []){
		local String is sf: LibCachePolicy:normPath(rawPath: rawPath);
		if { sf == '' } then { return false; }
		local Boolean is inExplicit: false;
		each explicitLibPrefixes { (String is pfx)
			if { !inExplicit && pfx != '' && sf:startsWith(prefix: pfx) } then {
				inExplicit: true;
			}
		}
		if { inExplicit } then { return false; }
		return LibCachePolicy:isBuiltinToolchainPath(sf: sf);
	}

	## Returns the 1-based tier index for [rawPath] in [libDirPrefixes], 0 for built-in
	## toolchain libraries (`stdlib` and `base:sysinternal`), or -1 otherwise.
	held Function of Int is pathTierIndex(String is rawPath, [String] is libDirPrefixes){
		local String is sf: LibCachePolicy:normPath(rawPath: rawPath);
		if { sf == '' } then { return -1; }
		local Int is found: -1;
		range 0 libDirPrefixes:length() { (Int is i)
			local String is pfx: libDirPrefixes:get(index: i);
			if { found < 0 && pfx != '' && sf:startsWith(prefix: pfx) } then {
				found: i + 1;
			}
		}
		if { found >= 0 } then { return found; }
		if { LibCachePolicy:isBuiltinToolchainPath(sf: sf) } then {
			return 0;
		}
		return -1;
	}

	## Returns true when [rawPath] belongs to stdlib or any prefix in [libDirPrefixes].
	held Function of Boolean is isLibraryPath(String is rawPath, [String] is libDirPrefixes){
		return LibCachePolicy:pathTierIndex(rawPath: rawPath, libDirPrefixes: libDirPrefixes) >= 0;
	}

	## Sanitizes [raw] into a filesystem-safe identifier consisting of `[A-Za-z0-9_]`.
	held Function of String is sanitizeKey(String is raw){
		local Array of String is parts: Array();
		times raw:length() { (Int is i)
			local Int is b: raw:byteAt(index: i);
			local Boolean is isAlnum: (b >= 48 && b <= 57) || (b >= 65 && b <= 90) || (b >= 97 && b <= 122);
			if { isAlnum } then {
				parts:add(item: raw:substring(start: i, end: i + 1));
			} else {
				parts:add(item: '_');
			}
		}
		return parts:join(separator: '');
	}

	## Computes the canonical sanitized key for [cls] (nested classes roll up to their top-level owner).
	held Function of String is classKeyName(ClassInfo is cls){
		local String is ns: cls:namespaceJoined();
		local String is topName: cls:name;
		if { cls:outerName != '' } then {
			local Int is colonIdx: cls:outerName:indexOf(search: ':', default: -1);
			topName: if({ colonIdx > 0 }, { cls:outerName:substring(start: 0, end: colonIdx) }, { cls:outerName });
		}
		local String is raw: if({ ns != '' }, { "{{ns}}:{{topName}}" }, { topName });
		return LibCachePolicy:sanitizeKey(raw: raw);
	}

	## Returns the cache slice name (`cls_<key>`) for a normal library class [cls].
	held Function of String is sliceNameForClass(ClassInfo is cls){
		return "cls_{{LibCachePolicy:classKeyName(cls: cls)}}";
	}

	## Returns the cache slice name (`cls_spec_<key>`) for a specialized generic class [cls].
	held Function of String is specSliceNameForClass(ClassInfo is cls){
		return "cls_spec_{{LibCachePolicy:classKeyName(cls: cls)}}";
	}

	## Returns true when [ty] references a single-uppercase generic type variable (e.g. `T`, `K`, `V`).
	held Function of Boolean is typeHasSingleUpperVar(Type is ty){
		if { ty:name:length() == 1 } then {
			local Int is b: ty:name:byteAt(index: 0);
			if { b >= 65 && b <= 90 } then { return true; }
		}
		local Boolean is found: false;
		each ty:params { (Type is pt)
			if { !found && LibCachePolicy:typeHasSingleUpperVar(ty: pt) } then { found: true; }
		}
		each ty:fnParams { (Type is fp)
			if { !found && LibCachePolicy:typeHasSingleUpperVar(ty: fp) } then { found: true; }
		}
		return found;
	}

	held Function of Boolean is typeHasUnboundSingleUpperVar(Type is ty, [String] is bound){
		if { ty:name:length() == 1 } then {
			local Int is b: ty:name:byteAt(index: 0);
			if { b >= 65 && b <= 90 } then {
				local Boolean is isBound: false;
				each bound { (String is bp)
					if { bp == ty:name } then { isBound: true; }
				}
				if { !isBound } then { return true; }
			}
		}
		local Boolean is found: false;
		each ty:params { (Type is pt)
			if { !found && LibCachePolicy:typeHasUnboundSingleUpperVar(ty: pt, bound: bound) } then { found: true; }
		}
		each ty:fnParams { (Type is fp)
			if { !found && LibCachePolicy:typeHasUnboundSingleUpperVar(ty: fp, bound: bound) } then { found: true; }
		}
		return found;
	}

	## Returns true when [cls] is a body-less sysinternal floor declaration
	## (all methods abstract and no non-meta held initializers; emits zero IR functions).
	held Function of Boolean is isFloorStub(ClassInfo is cls){
		if { !cls:isSysinternal() } then { return false; }
		local Boolean is hasConcrete: false;
		each cls:members { (Member is m)
			if { !hasConcrete } then {
				if { m:kind == MemberKind:METHOD && (m:body:length() > 0 || (cls:bodiesOmitted && !m:isAbstract)) } then {
					hasConcrete: true;
				} else if { m:kind == MemberKind:FIELD && m:hasModifier(kw: Keyword:HELD) && m:hasInit } then {
					local Boolean is isMeta: m:name == 'namespace' || m:name == 'using' || m:name == 'castable';
					if { !isMeta } then { hasConcrete: true; }
				}
			}
		}
		return !hasConcrete;
	}

	## Returns true when [cls] declares any method-level generic template (explicit or implicit).
	held Function of Boolean is hasGenericMethod(ClassInfo is cls){
		if { LibCachePolicy:isFloorStub(cls: cls) } then { return false; }
		local Boolean is found: false;
		each cls:members { (Member is m)
			if { !found && m:kind == MemberKind:METHOD } then {
				if { m:explicitTypeParams:length() > 0 || LibCachePolicy:typeHasUnboundSingleUpperVar(ty: m:memberType, bound: cls:typeParams) } then {
					found: true;
				}
				each m:params { (Parameter is p)
					if { !found && LibCachePolicy:typeHasUnboundSingleUpperVar(ty: p:paramType, bound: cls:typeParams) } then { found: true; }
				}
			}
		}
		return found;
	}

	## Formats the canonical cache-flags key shared by AST (`.speci`) and IR (`.meta`/`.o`) caches.
	held Function of String is formatLibFlagsKey(
		String is optFlag,
		Boolean is useThinLto,
		Boolean is debugMode,
		Boolean is noOpt,
		Boolean is nativeCpu,
		String is targetOs: ''
	){
		local String is effOs: if({ targetOs != '' }, { targetOs }, { Process:osName() });
		return "opt={{optFlag}}|lto={{useThinLto}}|dbg={{debugMode}}|noopt={{noOpt}}|cpu={{nativeCpu}}|os={{effOs}}";
	}

	## Returns a deterministic `|col=...` suffix when [classes] contains bare-name collisions
	## across distinct namespaces (which switch LLVM symbol prefixes from `Cls` to `ns_Cls`),
	## or `''` when no collisions exist.
	held Function of String is collidingSuffix([ClassInfo] is classes){
		local Map of String is firstFullByQ: Map();
		local Map of Boolean is seenCol: Map();
		local Array of String is cols: Array();
		each classes { (ClassInfo is c)
			if { !c:isAnonymous && !c:isSpecializedGeneric && c:namespaceJoined() != 'base:sysinternal' } then {
				local String is q: c:qualifiedName();
				local String is f: c:fullQualifiedName();
				if { q != '' && f != '' } then {
					if { firstFullByQ:has(key: q) } then {
						if { firstFullByQ:get(key: q, default: '') != f && !seenCol:has(key: q) } then {
							seenCol:set(key: q, value: true);
							cols:add(item: q);
						}
					} else {
						firstFullByQ:set(key: q, value: f);
					}
				}
			}
		}
		if { cols:length() == 0 } then { return ''; }
		Sort:sortStrings(values: cols);
		return "|col={{cols:join(separator: ',')}}";
	}

	## Returns the `.meta` manifest path for [sliceName] and [cacheKey] inside [irDir].
	held Function of String is metaPath(String is irDir, String is sliceName, String is cacheKey){
		return "{{irDir}}/{{sliceName}}_{{cacheKey}}.meta";
	}

	## Returns the `.o` object shard path for [sliceName], [cacheKey], and [shardIndex] inside [irDir].
	held Function of String is objPath(String is irDir, String is sliceName, String is cacheKey, Int is shardIndex){
		return "{{irDir}}/{{sliceName}}_{{cacheKey}}_{{shardIndex}}.o";
	}
}
