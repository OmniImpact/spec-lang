#! Package base:compiler:ir
#! Computes deterministic, dependency-closed ABI fingerprints for per-class IR caching.
#! Shared between Driver (Stage 2 .speci / typecheck skip) and IrBuilder (Stage 3 .o lookup)
#! so both stages compute the exact same cache key for every library class.

Class is ClassAbiHash{
	replace [String] is namespace: ['base', 'compiler', 'ir'];

	merge [[String]] is using: [
		['base', 'compiler', as WellKnown()],
		['base', 'compiler', 'ast', [ClassInfo, Member, MemberKind, Parameter, Type, Expression, Statement, CallData, NamedArg]],
		['base', 'compiler', 'lexer', Keyword],
		['base', 'struct', [Array, Map, as Sort()]],
		['base', 'iterator']
	];

	local Map of ClassInfo is clsByFqn: Map();
	local Map of Array of String is clsByName: Map();
	local Map of Array of String is clsByNs: Map();
	local Map of Int is qnameCounts: Map();
	local Map of Int is selfHashes: Map();
	local Map of Array of String is directDeps: Map();

	## Indexes [classes] (including nested classes) so subsequent
	## [hashClassGroup] calls can compute transitive dependency ABI hashes.
	##
	## @param classes: All loaded [ClassInfo] entries in the program.
	Function is prepare([ClassInfo] is classes){
		clsByFqn: Map();
		clsByName: Map();
		clsByNs: Map();
		qnameCounts: Map();
		selfHashes: Map();
		directDeps: Map();
		each classes { (ClassInfo is cls)
			registerClass(cls: cls);
		}
		each clsByName:keys() { (String is nm)
			local Array of String is list: clsByName:get(key: nm, default: Array());
			Sort:sortStrings(values: list);
		}
		each clsByNs:keys() { (String is ns)
			local Array of String is list: clsByNs:get(key: ns, default: Array());
			Sort:sortStrings(values: list);
		}
	}

	## Computes the dependency-closed ABI hash string for a cached class slice [clsGroup].
	## Changes whenever any class in [clsGroup] or any transitively referenced class changes
	## its struct layout, base classes, method signatures, default parameter expressions, or
	## destructor/ARC eligibility; unchanged when only method bodies change.
	##
	## @param clsName: Canonical sanitized slice key for the class group.
	## @param clsGroup: Top-level (and optional nested/anonymous) classes belonging to the slice.
	## @return: Deterministic ABI fingerprint string suitable for [PackageCacheKey:computePackageKey].
	Function of String is hashClassGroup(String is clsName, [ClassInfo] is clsGroup){
		local Map of Boolean is visited: Map();
		local Array of String is queue: Array();
		local Array of String is reachable: Array();
		each clsGroup { (ClassInfo is cls)
			if { !cls:isAnonymous && !cls:isSpecializedGeneric } then {
				enqueueWithNested(cls: cls, visited: visited, queue: queue);
			}
		}
		local Int is qi: 0;
		while { qi < queue:length() } {
			local String is fqn: queue:get(index: qi, default: '');
			qi++;
			reachable:add(item: fqn);
			local Array of String is deps: depsOf(fqn: fqn);
			range 0 deps:length() { (Int is di)
				local String is depFqn: deps:get(index: di, default: '');
				if { depFqn != '' && !visited:has(key: depFqn) } then {
					visited:set(key: depFqn, value: true);
					queue:add(item: depFqn);
				}
			}
		}
		Sort:sortStrings(values: reachable);
		local Int is h: -3750763034362895579;
		h: mixStr(h: h, s: 'per-cls-abi-v2');
		h: mixStr(h: h, s: clsName);
		range 0 reachable:length() { (Int is ri)
			local String is rfqn: reachable:get(index: ri, default: '');
			h: mixStr(h: h, s: rfqn);
			h: mixInt(h: h, v: selfHashOf(fqn: rfqn));
		}
		return "{{h}}";
	}

	## Computes the dependency-closed ABI hash string for a monomorphized generic class [specCls]
	## instantiated from [baseTemplateName] with concrete [typeArgs].
	Function of String is hashSpecializedClass(
		String is clsName,
		ClassInfo is specCls,
		String is baseTemplateName,
		[Type] is typeArgs
	){
		local Map of Boolean is visited: Map();
		local Array of String is queue: Array();
		local Map of String is importedByName: Map();
		local String is curNs: specCls:namespaceJoined();
		each specCls:members { (Member is m0)
			if { m0:kind == MemberKind:FIELD && m0:name == 'using' && m0:hasInit } then {
				addUsingDeps(usingExpr: m0:initExpr, importedByName: importedByName, seen: visited, out: queue);
			}
		}
		if { baseTemplateName != '' } then {
			resolveTypeName(rawName: baseTemplateName, curNs: curNs, importedByName: importedByName, seen: visited, out: queue);
		}
		each typeArgs { (Type is ta)
			addTypeDeps(ty: ta, curNs: curNs, importedByName: importedByName, seen: visited, out: queue);
		}
		each specCls:baseClasses { (String is bc)
			resolveTypeName(rawName: bc, curNs: curNs, importedByName: importedByName, seen: visited, out: queue);
		}
		each specCls:baseTypeNodes { (Type is bt)
			addTypeDeps(ty: bt, curNs: curNs, importedByName: importedByName, seen: visited, out: queue);
		}
		each specCls:members { (Member is m)
			if { m:kind == MemberKind:FIELD && m:name != 'using' && m:name != 'namespace' && m:name != 'castable' } then {
				addTypeDeps(ty: m:memberType, curNs: curNs, importedByName: importedByName, seen: visited, out: queue);
			}
			if { m:kind == MemberKind:METHOD } then {
				addTypeDeps(ty: m:memberType, curNs: curNs, importedByName: importedByName, seen: visited, out: queue);
				each m:params { (Parameter is p)
					addTypeDeps(ty: p:paramType, curNs: curNs, importedByName: importedByName, seen: visited, out: queue);
				}
			}
		}
		local Array of String is reachable: Array();
		local Int is qi: 0;
		while { qi < queue:length() } {
			local String is fqn: queue:get(index: qi, default: '');
			qi++;
			reachable:add(item: fqn);
			local Array of String is deps: depsOf(fqn: fqn);
			range 0 deps:length() { (Int is di)
				local String is depFqn: deps:get(index: di, default: '');
				if { depFqn != '' && !visited:has(key: depFqn) } then {
					visited:set(key: depFqn, value: true);
					queue:add(item: depFqn);
				}
			}
		}
		Sort:sortStrings(values: reachable);
		local Int is h: -3750763034362895579;
		h: mixStr(h: h, s: 'spec-cls-abi-v2');
		h: mixStr(h: h, s: clsName);
		h: mixStr(h: h, s: specCls:fullQualifiedName());
		h: mixInt(h: h, v: if({ qnameCounts:get(key: specCls:qualifiedName(), default: 0) > 1 }, { 1 }, { 0 }));
		h: mixInt(h: h, v: if({ specCls:isContained }, { 1 }, { 0 }));
		h: mixStr(h: h, s: baseTemplateName);
		h: mixInt(h: h, v: typeArgs:length());
		each typeArgs { (Type is ta2)
			h: mixStr(h: h, s: ta2:toString());
		}
		h: mixStr(h: h, s: specCls:declKind);
		h: mixInt(h: h, v: specCls:baseClasses:length());
		each specCls:baseClasses { (String is bc2)
			h: mixStr(h: h, s: bc2);
		}
		h: mixInt(h: h, v: specCls:baseTypeNodes:length());
		each specCls:baseTypeNodes { (Type is bt2)
			h: mixStr(h: h, s: bt2:toString());
		}
		each specCls:members { (Member is sm)
			if { !sm:isSpecializedGeneric } then {
				h: mixMember(h: h, m: sm);
			}
		}
		range 0 reachable:length() { (Int is ri)
			local String is rfqn: reachable:get(index: ri, default: '');
			h: mixStr(h: h, s: rfqn);
			h: mixInt(h: h, v: selfHashOf(fqn: rfqn));
		}
		return "{{h}}";
	}

	local Function is enqueueWithNested(ClassInfo is cls, Map of Boolean is visited, Array of String is queue){
		local String is fqn: cls:fullQualifiedName();
		if { fqn != '' && clsByFqn:has(key: fqn) && !visited:has(key: fqn) } then {
			visited:set(key: fqn, value: true);
			queue:add(item: fqn);
		}
		each cls:members { (Member is m)
			if { m:kind == MemberKind:CLASS || m:kind == MemberKind:ENUM } then {
				enqueueWithNested(cls: m:nestedClass, visited: visited, queue: queue);
			}
		}
	}

	local Function is registerClass(ClassInfo is cls){
		if { cls:isAnonymous || cls:isSpecializedGeneric } then { return; }
		local String is fqn: cls:fullQualifiedName();
		if { fqn == '' || clsByFqn:has(key: fqn) } then { return; }
		clsByFqn:set(key: fqn, value: cls);
		if { !clsByName:has(key: cls:name) } then {
			clsByName:set(key: cls:name, value: Array());
		}
		clsByName:get(key: cls:name, default: Array()):add(item: fqn);
		local String is ns: cls:namespaceJoined();
		if { !clsByNs:has(key: ns) } then {
			clsByNs:set(key: ns, value: Array());
		}
		clsByNs:get(key: ns, default: Array()):add(item: fqn);
		if { ns != 'base:sysinternal' && !ns:startsWith(prefix: 'base:sysinternal:') } then {
			local String is cq: cls:qualifiedName();
			qnameCounts:set(key: cq, value: qnameCounts:get(key: cq, default: 0) + 1);
		}
		each cls:members { (Member is m)
			if { m:kind == MemberKind:CLASS || m:kind == MemberKind:ENUM } then {
				registerClass(cls: m:nestedClass);
			}
		}
	}

	local Function of Int is selfHashOf(String is fqn){
		if { selfHashes:has(key: fqn) } then {
			return selfHashes:get(key: fqn, default: 0);
		}
		local ClassInfo is cls: clsByFqn:get(key: fqn, default: ClassInfo(name: '', baseClass: '', members: []));
		local Int is h: -3750763034362895579;
		h: mixStr(h: h, s: 'self-abi-v4');
		h: mixStr(h: h, s: fqn);
		h: mixInt(h: h, v: if({ qnameCounts:get(key: cls:qualifiedName(), default: 0) > 1 }, { 1 }, { 0 }));
		h: mixStr(h: h, s: cls:declKind);
		h: mixInt(h: h, v: if({ cls:isContained }, { 1 }, { 0 }));
		h: mixInt(h: h, v: cls:typeParams:length());
		each cls:typeParams { (String is tp)
			h: mixStr(h: h, s: tp);
		}
		h: mixInt(h: h, v: cls:typeParamDefaults:length());
		each cls:typeParamDefaults { (Type is td)
			h: mixStr(h: h, s: td:toString());
		}
		h: mixInt(h: h, v: cls:baseClasses:length());
		each cls:baseClasses { (String is bc)
			h: mixStr(h: h, s: bc);
		}
		h: mixInt(h: h, v: cls:baseTypeNodes:length());
		each cls:baseTypeNodes { (Type is bt)
			h: mixStr(h: h, s: bt:toString());
		}
		each cls:members { (Member is m)
			if { !m:isSpecializedGeneric } then {
				h: mixMember(h: h, m: m);
			}
		}
		selfHashes:set(key: fqn, value: h);
		return h;
	}

	local Function of Int is mixMember(Int is h, Member is m){
		if { m:kind == MemberKind:FIELD } then {
			if { m:name == 'using' || m:name == 'namespace' } then {
				return h;
			}
			if { m:name == 'castable' } then {
				local Int is cr: mixStr(h: h, s: 'CAST');
				if { m:hasInit } then { cr: mixExpr(h: cr, expr: m:initExpr, depth: 0); }
				return cr;
			}
			local Int is r: mixStr(h: h, s: 'F');
			r: mixStr(h: r, s: m:name);
			r: mixInt(h: r, v: if({ m:hasModifier(kw: Keyword:HELD) }, { 1 }, { 0 }));
			r: mixInt(h: r, v: if({ m:hasModifier(kw: Keyword:LOCAL) }, { 1 }, { 0 }));
			r: mixInt(h: r, v: if({ m:hasModifier(kw: Keyword:CONTAINED) }, { 1 }, { 0 }));
			r: mixInt(h: r, v: if({ m:hasModifier(kw: Keyword:MERGE) }, { 1 }, { 0 }));
			r: mixInt(h: r, v: if({ m:hasModifier(kw: Keyword:REPLACE) }, { 1 }, { 0 }));
			r: mixStr(h: r, s: m:memberType:toString());
			r: mixInt(h: r, v: if({ m:hasInit }, { 1 }, { 0 }));
			if { m:hasInit } then {
				if { isLazyInit(expr: m:initExpr) } then {
					r: mixStr(h: r, s: 'LAZY');
				} else if { m:hasModifier(kw: Keyword:MERGE) } then {
					r: mixStr(h: r, s: 'MERGE');
				} else {
					r: mixExpr(h: r, expr: m:initExpr, depth: 0);
				}
			}
			return r;
		}
		if { m:kind == MemberKind:METHOD } then {
			local Int is r: mixStr(h: h, s: 'M');
			r: mixStr(h: r, s: m:name);
			r: mixInt(h: r, v: if({ m:hasModifier(kw: Keyword:HELD) }, { 1 }, { 0 }));
			r: mixInt(h: r, v: if({ m:hasModifier(kw: Keyword:LOCAL) }, { 1 }, { 0 }));
			r: mixInt(h: r, v: if({ m:hasModifier(kw: Keyword:REPLACE) }, { 1 }, { 0 }));
			r: mixInt(h: r, v: if({ m:hasModifier(kw: Keyword:MERGE) }, { 1 }, { 0 }));
			r: mixInt(h: r, v: if({ m:hasModifier(kw: Keyword:AS) }, { 1 }, { 0 }));
			r: mixInt(h: r, v: if({ m:hasModifier(kw: Keyword:CONTAINED) }, { 1 }, { 0 }));
			r: mixInt(h: r, v: if({ m:isAbstract }, { 1 }, { 0 }));
			r: mixStr(h: r, s: m:memberType:toString());
			r: mixInt(h: r, v: m:explicitTypeParams:length());
			each m:explicitTypeParams { (String is etp)
				r: mixStr(h: r, s: etp);
			}
			r: mixInt(h: r, v: m:params:length());
			each m:params { (Parameter is p)
				r: mixStr(h: r, s: p:name);
				r: mixStr(h: r, s: p:paramType:toString());
				r: mixInt(h: r, v: if({ p:isVariadic }, { 1 }, { 0 }));
				r: mixInt(h: r, v: if({ p:hasDefault }, { 1 }, { 0 }));
				if { p:hasDefault } then {
					r: mixExpr(h: r, expr: p:defaultExpr, depth: 0);
				}
			}
			return r;
		}
		if { m:kind == MemberKind:CLASS || m:kind == MemberKind:ENUM } then {
			local Int is r: mixStr(h: h, s: 'N');
			return mixStr(h: r, s: m:nestedClass:fullQualifiedName());
		}
		return h;
	}

	local Function of Boolean is isLazyInit(Expression is expr){
		local String is selfId: WellKnown:selfIdent();
		return match(on: expr, when: [
			Expression:Call: local Function of Boolean(CallData is call){
				if { call:name == 'lazy' || call:name == 'Lazy' } then {
					return match(on: call:target, when: [
						Expression:Ident: local Function of Boolean(String is nm){
							return nm == selfId || nm == 'Lazy';
						},
						Expression:Path: local Function of Boolean([String] is segs){
							return segs:length() > 0 && segs:get(index: segs:length() - 1) == 'Lazy';
						},
						else: { false }
					]);
				}
				if { call:name == 'eval' } then {
					return match(on: call:target, when: [
						Expression:Path: local Function of Boolean([String] is segs){
							return segs:length() >= 2
								&& segs:get(index: segs:length() - 1) == 'Lazy'
								&& segs:get(index: segs:length() - 2) == 'sysinternal';
						},
						else: { false }
					]);
				}
				return match(on: call:target, when: [
					Expression:Ident: local Function of Boolean(String is nm){
						return nm == 'Lazy';
					},
					else: { false }
				]);
			},
			else: { false }
		]);
	}

	local Function of Int is mixCallHead(Int is h, CallData is call, Int is depth){
		if { call:isImplicitCtor } then {
			return mixStr(h: h, s: 'IC');
		}
		local String is selfId: WellKnown:selfIdent();
		local [String] is segs: [];
		local Boolean is normalized: false;
		match call:target when [
			Expression:Ident: local Function(String is nm){
				normalized: true;
				if { nm != selfId } then { segs:push(item: nm); }
				if { call:name != '' && call:name != 'init' } then { segs:push(item: call:name); }
			},
			Expression:Path: local Function([String] is ps){
				normalized: true;
				each ps { (String is seg) segs:push(item: seg); }
				if { call:name != '' && call:name != 'init' } then { segs:push(item: call:name); }
			},
			else: {}
		]
		if { normalized } then {
			local Int is r: mixInt(h: mixStr(h: h, s: 'CN'), v: segs:length());
			each segs { (String is seg) r: mixStr(h: r, s: seg); }
			return r;
		}
		return mixStr(h: mixExpr(h: mixStr(h: h, s: 'C'), expr: call:target, depth: depth + 1), s: call:name);
	}

	local Function of Int is mixExpr(Int is h, Expression is expr, Int is depth){
		if { depth > 12 } then { return mixStr(h: h, s: '...'); }
		return match(on: expr, when: [
			Expression:NumberLit: local Function of Int(Int is value, String is text){ return mixStr(h: mixInt(h: mixStr(h: h, s: 'I'), v: value), s: text); },
			Expression:FloatLit: local Function of Int(String is text){ return mixStr(h: mixStr(h: h, s: 'D'), s: text); },
			Expression:StringLit: local Function of Int(String is value){ return mixStr(h: mixStr(h: h, s: 'S'), s: value); },
			Expression:BoolLit: local Function of Int(Boolean is value){ return mixInt(h: mixStr(h: h, s: 'B'), v: if({ value }, { 1 }, { 0 })); },
			Expression:Ident: local Function of Int(String is name){ return mixStr(h: mixStr(h: h, s: 'V'), s: name); },
			Expression:Path: local Function of Int([String] is segments){
				local Int is r: mixInt(h: mixStr(h: h, s: 'P'), v: segments:length());
				each segments { (String is seg) r: mixStr(h: r, s: seg); }
				return r;
			},
			Expression:Unary: local Function of Int(String is op, Expression is operand){
				return mixExpr(h: mixStr(h: mixStr(h: h, s: 'U'), s: op), expr: operand, depth: depth + 1);
			},
			Expression:Binary: local Function of Int(String is op, Expression is left, Expression is right){
				local Int is r: mixExpr(h: mixStr(h: mixStr(h: h, s: 'O'), s: op), expr: left, depth: depth + 1);
				return mixExpr(h: r, expr: right, depth: depth + 1);
			},
			Expression:FieldAccess: local Function of Int(Expression is target, String is fieldName){
				return mixStr(h: mixExpr(h: mixStr(h: h, s: 'A'), expr: target, depth: depth + 1), s: fieldName);
			},
			Expression:Index: local Function of Int(Expression is target, Expression is index){
				local Int is r: mixExpr(h: mixStr(h: h, s: 'X'), expr: target, depth: depth + 1);
				return mixExpr(h: r, expr: index, depth: depth + 1);
			},
			Expression:Cast: local Function of Int(Expression is inner, String is target, [Expression] is args){
				local Int is r: mixStr(h: mixExpr(h: mixStr(h: h, s: 'K'), expr: inner, depth: depth + 1), s: target);
				each args { (Expression is a) r: mixExpr(h: r, expr: a, depth: depth + 1); }
				return r;
			},
			Expression:Call: local Function of Int(CallData is call){
				local Int is r: mixCallHead(h: h, call: call, depth: depth);
				each call:args { (NamedArg is na)
					r: mixExpr(h: mixStr(h: r, s: na:name), expr: na:value, depth: depth + 1);
				}
				return r;
			},
			Expression:ArrayLit: local Function of Int([Expression] is items){
				local Int is r: mixInt(h: mixStr(h: h, s: 'L'), v: items:length());
				each items { (Expression is it)
					r: mixExpr(h: r, expr: it, depth: depth + 1);
				}
				return r;
			},
			Expression:MapLit: local Function of Int([Expression] is keys, [Expression] is values){
				local Int is r: mixInt(h: mixStr(h: h, s: 'ML'), v: keys:length());
				range 0 keys:length() { (Int is mi)
					r: mixExpr(h: r, expr: keys:get(index: mi), depth: depth + 1);
					r: mixExpr(h: r, expr: values:get(index: mi), depth: depth + 1);
				}
				return r;
			},
			Expression:UsingAs: local Function of Int(String is className, [NamedArg] is args){
				local Int is r: mixStr(h: mixStr(h: h, s: 'UA'), s: className);
				each args { (NamedArg is na)
					r: mixExpr(h: mixStr(h: r, s: na:name), expr: na:value, depth: depth + 1);
				}
				return r;
			},
			Expression:AnonFn: local Function of Int(Type is returnType, [Parameter] is params, [Statement] is _body){
				local Int is r: mixStr(h: mixStr(h: h, s: 'AF'), s: returnType:toString());
				each params { (Parameter is p) r: mixStr(h: r, s: p:paramType:toString()); }
				return r;
			},
			else: { mixStr(h: h, s: 'E') }
		]);
	}

	local Function of Array of String is depsOf(String is fqn){
		if { directDeps:has(key: fqn) } then {
			return directDeps:get(key: fqn, default: Array());
		}
		local ClassInfo is cls: clsByFqn:get(key: fqn, default: ClassInfo(name: '', baseClass: '', members: []));
		local Map of Boolean is seen: Map();
		local Map of String is importedByName: Map();
		local Array of String is out: Array();
		local String is curNs: cls:namespaceJoined();
		each cls:members { (Member is m0)
			if { m0:kind == MemberKind:FIELD && m0:name == 'using' && m0:hasInit } then {
				addUsingDeps(usingExpr: m0:initExpr, importedByName: importedByName, seen: seen, out: out);
			}
		}
		if { cls:outerName != '' } then {
			resolveTypeName(rawName: cls:outerName, curNs: cls:outerNamespace, importedByName: importedByName, seen: seen, out: out);
		}
		if { cls:baseClasses:length() == 0 && fqn != 'base:core:Class' && fqn != 'base:core:Object' } then {
			addFqn(fqn: 'base:core:Class', seen: seen, out: out);
		}
		each cls:typeParamDefaults { (Type is td)
			addTypeDeps(ty: td, curNs: curNs, importedByName: importedByName, seen: seen, out: out);
		}
		each cls:baseClasses { (String is bc)
			resolveTypeName(rawName: bc, curNs: curNs, importedByName: importedByName, seen: seen, out: out);
		}
		each cls:baseTypeNodes { (Type is bt)
			addTypeDeps(ty: bt, curNs: curNs, importedByName: importedByName, seen: seen, out: out);
		}
		each cls:members { (Member is m)
			if { !m:isSpecializedGeneric } then {
				if { m:kind == MemberKind:FIELD && m:name == 'castable' && m:hasInit } then {
					addCastableDeps(expr: m:initExpr, curNs: curNs, importedByName: importedByName, seen: seen, out: out);
				}
				if { m:kind == MemberKind:FIELD && m:name != 'using' && m:name != 'namespace' && m:name != 'castable' } then {
					addTypeDeps(ty: m:memberType, curNs: curNs, importedByName: importedByName, seen: seen, out: out);
				}
				if { m:kind == MemberKind:METHOD } then {
					addTypeDeps(ty: m:memberType, curNs: curNs, importedByName: importedByName, seen: seen, out: out);
					each m:params { (Parameter is p)
						addTypeDeps(ty: p:paramType, curNs: curNs, importedByName: importedByName, seen: seen, out: out);
					}
				}
				if { m:kind == MemberKind:CLASS || m:kind == MemberKind:ENUM } then {
					addFqn(fqn: m:nestedClass:fullQualifiedName(), seen: seen, out: out);
				}
			}
		}
		Sort:sortStrings(values: out);
		directDeps:set(key: fqn, value: out);
		return out;
	}

	local Function is addFqn(String is fqn, Map of Boolean is seen, Array of String is out){
		if { fqn != '' && clsByFqn:has(key: fqn) && !seen:has(key: fqn) } then {
			seen:set(key: fqn, value: true);
			out:add(item: fqn);
		}
	}

	local Function is resolveTypeName(
		String is rawName,
		String is curNs,
		Map of String is importedByName,
		Map of Boolean is seen,
		Array of String is out
	){
		if { rawName == '' } then { return; }
		if { clsByFqn:has(key: rawName) } then {
			addFqn(fqn: rawName, seen: seen, out: out);
			return;
		}
		if { importedByName:has(key: rawName) } then {
			addFqn(fqn: importedByName:get(key: rawName, default: ''), seen: seen, out: out);
			return;
		}
		if { curNs != '' } then {
			local String is sameNs: "{{curNs}}:{{rawName}}";
			if { clsByFqn:has(key: sameNs) } then {
				addFqn(fqn: sameNs, seen: seen, out: out);
				return;
			}
		}
		local [String] is corePrefixes: ['base:core', 'base:struct', 'base:sys'];
		each corePrefixes { (String is cp)
			local String is cand: "{{cp}}:{{rawName}}";
			if { clsByFqn:has(key: cand) } then {
				addFqn(fqn: cand, seen: seen, out: out);
				return;
			}
		}
		if { clsByName:has(key: rawName) } then {
			local Array of String is matches: clsByName:get(key: rawName, default: Array());
			if { matches:length() == 1 } then {
				addFqn(fqn: matches:get(index: 0, default: ''), seen: seen, out: out);
			}
		}
	}

	local Function is addTypeDeps(
		Type is ty,
		String is curNs,
		Map of String is importedByName,
		Map of Boolean is seen,
		Array of String is out
	){
		if { ty:name != '' } then {
			resolveTypeName(rawName: ty:name, curNs: curNs, importedByName: importedByName, seen: seen, out: out);
		}
		each ty:params { (Type is pt)
			addTypeDeps(ty: pt, curNs: curNs, importedByName: importedByName, seen: seen, out: out);
		}
		each ty:fnParams { (Type is fp)
			addTypeDeps(ty: fp, curNs: curNs, importedByName: importedByName, seen: seen, out: out);
		}
	}

	local Function is addUsingDeps(
		Expression is usingExpr,
		Map of String is importedByName,
		Map of Boolean is seen,
		Array of String is out
	){
		match usingExpr when [
			Expression:ArrayLit: local Function([Expression] is entries){
				each entries { (Expression is entry)
					match entry when [
						Expression:ArrayLit: local Function([Expression] is segs){
							addUsingEntry(segs: segs, importedByName: importedByName, seen: seen, out: out);
						},
						else: {}
					]
				}
			},
			else: {}
		]
	}

	local Function is recordUsingTarget(
		String is pkgPrefix,
		String is shortName,
		Map of String is importedByName,
		Map of Boolean is seen,
		Array of String is out
	){
		if { shortName == '' } then { return; }
		local String is targetFqn: if({ pkgPrefix != '' }, { "{{pkgPrefix}}:{{shortName}}" }, { shortName });
		if { clsByFqn:has(key: targetFqn) } then {
			importedByName:set(key: shortName, value: targetFqn);
			addFqn(fqn: targetFqn, seen: seen, out: out);
		} else {
			resolveTypeName(rawName: shortName, curNs: pkgPrefix, importedByName: importedByName, seen: seen, out: out);
		}
	}

	local Function is addCastableDeps(
		Expression is expr,
		String is curNs,
		Map of String is importedByName,
		Map of Boolean is seen,
		Array of String is out
	){
		match expr when [
			Expression:ArrayLit: local Function([Expression] is items){
				each items { (Expression is it)
					match it when [
						Expression:Ident: local Function(String is nm){
							resolveTypeName(rawName: nm, curNs: curNs, importedByName: importedByName, seen: seen, out: out);
						},
						Expression:StringLit: local Function(String is s){
							resolveTypeName(rawName: s, curNs: curNs, importedByName: importedByName, seen: seen, out: out);
						},
						else: {}
					]
				}
			},
			else: {}
		]
	}

	local Function is recordUsingAlias(
		String is pkgPrefix,
		Expression is inner,
		String is aliasName,
		Map of String is importedByName,
		Map of Boolean is seen,
		Array of String is out
	){
		match inner when [
			Expression:Ident: local Function(String is origName){
				recordUsingTarget(pkgPrefix: pkgPrefix, shortName: origName, importedByName: importedByName, seen: seen, out: out);
				local String is targetFqn: if({ pkgPrefix != '' }, { "{{pkgPrefix}}:{{origName}}" }, { origName });
				if { aliasName != '' && clsByFqn:has(key: targetFqn) } then {
					importedByName:set(key: aliasName, value: targetFqn);
				}
			},
			else: {}
		]
	}

	local Function is addUsingEntry(
		[Expression] is segs,
		Map of String is importedByName,
		Map of Boolean is seen,
		Array of String is out
	){
		local String is pkgPrefix: '';
		local Boolean is hasSpecific: false;
		local Boolean is isWildcard: false;
		each segs { (Expression is seg)
			match seg when [
				Expression:StringLit: local Function(String is value){
					if { value == '*' } then {
						isWildcard: true;
					} else {
						pkgPrefix: if({ pkgPrefix == '' }, { value }, { "{{pkgPrefix}}:{{value}}" });
					}
				},
				Expression:Ident: local Function(String is name){
					hasSpecific: true;
					recordUsingTarget(pkgPrefix: pkgPrefix, shortName: name, importedByName: importedByName, seen: seen, out: out);
				},
				Expression:Cast: local Function(Expression is inner, String is target, [Expression] is _args){
					hasSpecific: true;
					recordUsingAlias(pkgPrefix: pkgPrefix, inner: inner, aliasName: target, importedByName: importedByName, seen: seen, out: out);
				},
				Expression:UsingAs: local Function(String is className, [NamedArg] is _args){
					hasSpecific: true;
					recordUsingTarget(pkgPrefix: pkgPrefix, shortName: className, importedByName: importedByName, seen: seen, out: out);
				},
				Expression:ArrayLit: local Function([Expression] is grp){
					hasSpecific: true;
					each grp { (Expression is g)
						match g when [
							Expression:Ident: local Function(String is gname){
								recordUsingTarget(pkgPrefix: pkgPrefix, shortName: gname, importedByName: importedByName, seen: seen, out: out);
							},
							Expression:Cast: local Function(Expression is gInner, String is gTarget, [Expression] is _gArgs){
								recordUsingAlias(pkgPrefix: pkgPrefix, inner: gInner, aliasName: gTarget, importedByName: importedByName, seen: seen, out: out);
							},
							Expression:UsingAs: local Function(String is gcls, [NamedArg] is _ga){
								recordUsingTarget(pkgPrefix: pkgPrefix, shortName: gcls, importedByName: importedByName, seen: seen, out: out);
							},
							else: {}
						]
					}
				},
				else: {}
			]
		}
		if { (isWildcard || !hasSpecific) && pkgPrefix != '' && clsByNs:has(key: pkgPrefix) } then {
			local Array of String is nsList: clsByNs:get(key: pkgPrefix, default: Array());
			range 0 nsList:length() { (Int is ni)
				local String is nf: nsList:get(index: ni, default: '');
				addFqn(fqn: nf, seen: seen, out: out);
				local ClassInfo is ncls: clsByFqn:get(key: nf, default: ClassInfo(name: '', baseClass: '', members: []));
				if { ncls:name != '' && !importedByName:has(key: ncls:name) } then {
					importedByName:set(key: ncls:name, value: nf);
				}
			}
		}
	}

	local Function of Int is mixStr(Int is h, String is s){
		local Int is r: h;
		local Int is n: s:length();
		local Int is i: 0;
		while { i < n } {
			r: (r ^ s:byteAt(index: i)) * 1099511628211;
			i++;
		}
		r: (r ^ 255) * 1099511628211;
		return r;
	}

	local Function of Int is mixInt(Int is h, Int is v){
		return (h ^ v) * 1099511628211;
	}
}
