#! Package base:compiler:llvm
#! Monomorphizes generic classes (`Class is C of T`, `Class is P of A to B`) and
#! generic methods into distinct concrete specializations per used type argument.

Class is GenericSpecializer{
	replace [String] is namespace: ['base', 'compiler', 'llvm'];

	merge [[String]] is using: [
		['base', 'compiler', 'llvm', GenericAstTransformer],
		['base', 'compiler', 'ast', [ProgramNode, ClassInfo, Member, MemberKind, Parameter, Type, SemType, ClassBindings, Expression]],
		['base', 'compiler', 'checker', as SemTypes()],
		['base', 'struct', [Array, Map]]
	];

	ClassBindings is bindings: ();
	Map of ClassInfo is templates: Map:init();
	Map of ClassInfo is templatesByFull: Map:init();
	Map of ClassInfo is allClassesByFull: Map:init();
	Map of Boolean is collidingTemplateNames: Map:init();
	ClassInfo is curOwnerClass: ClassInfo:EMPTY;
	Map of Boolean is seenClassNames: Map:init();
	Map of String is specKeyToMangled: Map:init();
	Map of String is specBaseMap: Map:init();
	## Templates whose BARE name appears in any emitted type spelling —
	## a receiver, a parameter, a field, a local. Their template copy is
	## still live code (no instantiation exists to serve those sites).
	Map of Boolean is bareTemplateUsed: Map:init();
	Map of ClassInfo is specClassMap: Map:init();
	Map of [Type] is specClassArgsMap: Map();
	Array of String is pendingBaseNames: Array();
	[[Type]] is pendingTypeArgs: [];
	Array of String is pendingMangledNames: Array();

	Map of Member is genericMethods: Map:init();
	Map of [String] is genericMethodTypeParams: Map:init();
	Map of ClassInfo is genericMethodOwners: Map:init();
	Map of String is specMethodKeyToName: Map:init();
	Array of String is pendingMethodOwners: Array();
	Array of String is pendingMethodNames: Array();
	[[Type]] is pendingMethodArgTypes: [];
	Array of String is pendingMethodMangled: Array();
	String is curOwnerClassName: '';
	local Map of SemType is semTypeCache: Map:init();

	Function of SemType is cachedNamedSemType(String is name){
		if { name == '' } then { return SemTypes:EMPTY; }
		local SemType is hit: semTypeCache:get(key: name, default: SemTypes:EMPTY);
		if { !hit:isEmpty() } then { return hit; }
		local SemType is st: SemTypes:named(name: name);
		semTypeCache:set(key: name, value: st);
		return st;
	}

	Function of SemType is cachedSemType(Type is t){
		if { t:name == '' } then { return SemTypes:EMPTY; }
		if { t:params:length() == 0 && !t:hasFnParams } then {
			return :cachedNamedSemType(name: t:name);
		}
		return SemTypes:fromAstType(t: t);
	}

	Function of Type is makeType(String is name, [Type] is params){
		local Type is t: (name: name);
		t:params: params;
		return t;
	}

	Function of Type is cloneType(Type is t){
		local [Type] is cps: [];
		times t:params:length() { (Int is i)
			cps:push(item: :cloneType(t: t:params:get(index: i)));
		}
		local Type is out: :makeType(name: t:name, params: cps);
		out:kind: t:kind;
		if { t:hasFnParams } then {
			local [Type] is cfp: [];
			times t:fnParams:length() { (Int is fi)
				cfp:push(item: :cloneType(t: t:fnParams:get(index: fi)));
			}
			out:fnParams: cfp;
			out:hasFnParams: true;
		}
		return out;
	}

	Function of String is typeToSymbolSegment(Type is t){
		if { t:isReadOnly() && t:params:length() >= 1 } then {
			return "RO_{{typeToSymbolSegment(t: t:params:get(index: 0))}}";
		}
		if { t:isQueue() && t:params:length() >= 1 } then {
			return "Q_{{typeToSymbolSegment(t: t:params:get(index: 0))}}";
		}
		if { t:isAtomic() && t:params:length() >= 1 } then {
			return "AT_{{typeToSymbolSegment(t: t:params:get(index: 0))}}";
		}
		local Array of String is parts: Array([if({ t:name == '|' }, { 'Union' }, { t:name })]);
		times t:params:length() { (Int is i)
			parts:add(item: typeToSymbolSegment(t: t:params:get(index: i)));
		}
		return parts:join(separator: '_');
	}

	local Function of String is specKeyFor(String is baseName, [Type] is typeArgs){
		local Array of String is parts: Array([baseName]);
		times typeArgs:length() { (Int is i)
			parts:add(item: :cachedSemType(t: typeArgs:get(index: i)):toKey());
		}
		return parts:join(separator: ':');
	}

	local Function of String is directUsingForOwner(ClassInfo is cls, String is bareName){
		local String is found: '';
		local Int is mi: 0;
		while { found == '' && mi < cls:members:length() } {
			local Member is m: cls:members:get(index: mi);
			if { m:name == 'using' && m:hasInit } then {
				match m:initExpr when [
					Expression:ArrayLit: local Function([Expression] is items){
						local Int is ii: 0;
						while { found == '' && ii < items:length() } {
							match items:get(index: ii) when [
								Expression:ArrayLit: local Function([Expression] is segs){
									local String is nsJoined: '';
									local String is targetOrig: '';
									times segs:length() { (Int is si)
										match segs:get(index: si) when [
											Expression:StringLit: local Function(String is s){
												if { s != '*' } then {
													nsJoined: if({ nsJoined == '' }, { s }, { "{{nsJoined}}:{{s}}" });
												}
											},
											Expression:Ident: local Function(String is s){
												if { s == bareName } then { targetOrig: s; }
											},
											Expression:Cast: local Function(Expression is inner, String is target, [Expression] is args){
												if { target == bareName } then {
													match inner when [
														Expression:Ident: local Function(String is orig){ targetOrig: orig; }
													] default {}
												}
											},
											Expression:ArrayLit: local Function([Expression] is grpItems){
												times grpItems:length() { (Int is gi)
													match grpItems:get(index: gi) when [
														Expression:Ident: local Function(String is gs){
															if { gs == bareName } then { targetOrig: gs; }
														},
														Expression:Cast: local Function(Expression is inner, String is target, [Expression] is args){
															if { target == bareName } then {
																match inner when [
																	Expression:Ident: local Function(String is orig){ targetOrig: orig; }
																] default {}
															}
														}
													] default {}
												}
											}
										] default {}
									}
									if { targetOrig != '' && nsJoined != '' } then {
										found: "{{nsJoined}}:{{targetOrig}}";
									}
								}
							] default {}
							ii++;
						}
					}
				] default {}
			}
			mi++;
		}
		return found;
	}

	local Function of String is templateCanonicalKey(ClassInfo is tpl){
		if { collidingTemplateNames:has(key: tpl:name) } then {
			return tpl:fullQualifiedName();
		}
		return tpl:name;
	}

	Function of String is resolveGenericMethodOwner(String is recvCls){
		if { recvCls == '' || recvCls:contains(needle: ':') } then {
			return recvCls;
		}
		if { curOwnerClass:name != '' } then {
			local String is impFull: directUsingForOwner(cls: curOwnerClass, bareName: recvCls);
			if { impFull != '' && allClassesByFull:has(key: impFull) } then {
				return impFull;
			}
			local String is curNs: curOwnerClass:namespaceJoined();
			if { curNs != '' } then {
				local String is sibFull: "{{curNs}}:{{recvCls}}";
				if { allClassesByFull:has(key: sibFull) } then {
					return sibFull;
				}
			}
		}
		return recvCls;
	}

	Function of String is resolveTemplateKey(String is name){
		if { name == '' } then { return ''; }
		if { name:contains(needle: ':') && templatesByFull:has(key: name) } then {
			return templateCanonicalKey(tpl: templatesByFull:get(key: name, default: ClassInfo:EMPTY));
		}
		if { curOwnerClass:name != '' } then {
			local String is impFull: directUsingForOwner(cls: curOwnerClass, bareName: name);
			if { impFull != '' } then {
				if { templatesByFull:has(key: impFull) } then {
					return templateCanonicalKey(tpl: templatesByFull:get(key: impFull, default: ClassInfo:EMPTY));
				}
				if { allClassesByFull:has(key: impFull) } then { return ''; }
			}
			local String is curNs: curOwnerClass:namespaceJoined();
			local String is sameFull: if({ curNs != '' }, { "{{curNs}}:{{name}}" }, { name });
			if { templatesByFull:has(key: sameFull) } then {
				return templateCanonicalKey(tpl: templatesByFull:get(key: sameFull, default: ClassInfo:EMPTY));
			}
			if { allClassesByFull:has(key: sameFull) } then { return ''; }
		}
		if { templates:has(key: name) } then {
			return templateCanonicalKey(tpl: templates:get(key: name, default: ClassInfo:EMPTY));
		}
		return '';
	}

	Function of ClassInfo is findTemplate(String is key){
		if { templatesByFull:has(key: key) } then {
			return templatesByFull:get(key: key, default: ClassInfo(name: '', baseClass: '', members: []));
		}
		return templates:get(key: key, default: ClassInfo(name: '', baseClass: '', members: []));
	}

	Function of String is templateManglePrefix(String is key){
		return key:replaceAll(search: ':', replacement: '_');
	}

	local Function of String is allocateMangledClassName(String is baseName, [Type] is typeArgs){
		local Array of String is parts: Array([baseName:replaceAll(search: ':', replacement: '_')]);
		times typeArgs:length() { (Int is i)
			parts:add(item: typeToSymbolSegment(t: typeArgs:get(index: i)));
		}
		local String is stem: parts:join(separator: '__');
		local String is cand: stem;
		local Int is suffix: 1;
		while { seenClassNames:has(key: cand) } {
			cand: "{{stem}}_{{suffix}}";
			suffix: suffix + 1;
		}
		seenClassNames:set(key: cand, value: true);
		return cand;
	}

	## Any is concrete: it is the lowest-level bare Object, and every
	## type — Function, Class, containers — is implemented on top of
	## it. A bare object derived of Any is valid, so `Map of String
	## to Any` instantiates exactly as any typed argument does.
	Function of Boolean is isConcreteType(Type is t, Map of Boolean is tplParams){
		if {
			t:name == '' || t:name == 'Void' || tplParams:has(key: t:name)
			|| (t:name != '|' && !seenClassNames:has(key: t:name) && !templates:has(key: t:name))
		} then {
			return false;
		}
		local Int is i: 0;
		while { i < t:params:length() } {
			if { !:isConcreteType(t: t:params:get(index: i), tplParams: tplParams) } then {
				return false;
			}
			i++;
		}
		return true;
	}

	Function of Boolean is areAllConcreteTypes([Type] is types, Map of Boolean is tplParams){
		local Int is i: 0;
		while { i < types:length() } {
			if { !:isConcreteType(t: types:get(index: i), tplParams: tplParams) } then {
				return false;
			}
			i++;
		}
		return true;
	}

	Function of String is ensureSpecialized(String is baseName, [Type] is typeArgs){
		local String is key: :specKeyFor(baseName: baseName, typeArgs: typeArgs);
		if { specKeyToMangled:has(key: key) } then {
			return specKeyToMangled:get(key: key, default: baseName);
		}
		local String is mangled: :allocateMangledClassName(baseName: baseName, typeArgs: typeArgs);
		specKeyToMangled:set(key: key, value: mangled);
		specBaseMap:set(key: mangled, value: baseName);
		specClassArgsMap:set(key: mangled, value: typeArgs);
		pendingBaseNames:add(item: baseName);
		pendingTypeArgs:push(item: typeArgs);
		pendingMangledNames:add(item: mangled);
		return mangled;
	}

	Function of String is ensureSpecializedMethod(String is ownerClassName, String is methodName, [Type] is argTypes){
		local Array of String is keyParts: Array([ownerClassName, methodName]);
		local Array of String is symParts: Array();
		local [Type] is clonedArgs: [];
		times argTypes:length() { (Int is ai)
			local Type is at: argTypes:get(index: ai);
			keyParts:add(item: :cachedSemType(t: at):toKey());
			symParts:add(item: typeToSymbolSegment(t: at));
			clonedArgs:push(item: cloneType(t: at));
		}
		local String is key: keyParts:join(separator: ':');
		if { specMethodKeyToName:has(key: key) } then {
			return specMethodKeyToName:get(key: key, default: methodName);
		}
		local String is mangled: "{{methodName}}__{{symParts:join(separator: '_')}}";
		specMethodKeyToName:set(key: key, value: mangled);
		pendingMethodOwners:add(item: ownerClassName);
		pendingMethodNames:add(item: methodName);
		pendingMethodArgTypes:push(item: clonedArgs);
		pendingMethodMangled:add(item: mangled);
		return mangled;
	}

	local Function of Boolean is strListHas([String] is xs, String is target){
		local Int is idx: 0;
		while { idx < xs:length() } {
			if { xs:get(index: idx) == target } then { return true; }
			idx++;
		}
		return false;
	}

	local Function is collectUnboundTypeIdents(Type is t, ClassInfo is cls, Array of String is out){
		local Boolean is isUnbound: t:name != '' && t:name != '|' && t:name != ':field'
			&& !t:isReadOnly() && !t:isQueue() && !t:isAtomic()
			&& !seenClassNames:has(key: t:name) && !strListHas(xs: cls:typeParams, target: t:name)
			&& out:indexOf(search: t:name, default: -1) < 0;
		if { isUnbound } then {
			out:add(item: t:name);
		}
		times t:params:length() { (Int is i)
			:collectUnboundTypeIdents(t: t:params:get(index: i), cls: cls, out: out);
		}
		if { t:hasFnParams } then {
			times t:fnParams:length() { (Int is fi)
				:collectUnboundTypeIdents(t: t:fnParams:get(index: fi), cls: cls, out: out);
			}
		}
	}

	local Function of [String] is detectMethodTypeParams(Member is m, ClassInfo is cls){
		local [String] is result: [];
		times m:explicitTypeParams:length() { (Int is ei)
			local String is ep: m:explicitTypeParams:get(index: ei);
			if { ep != '' && !strListHas(xs: result, target: ep) } then {
				result:push(item: ep);
			}
		}
		local Map of Int is paramCounts: Map();
		local [String] is order: [];
		times m:params:length() { (Int is pi)
			local Parameter is p: m:params:get(index: pi);
			local Array of String is idents: Array();
			:collectUnboundTypeIdents(t: p:paramType, cls: cls, out: idents);
			times idents:length() { (Int is ii)
				local String is id: idents:get(index: ii, default: '');
				if { !paramCounts:has(key: id) } then { order:push(item: id); }
				paramCounts:set(key: id, value: paramCounts:get(key: id, default: 0) + 1);
			}
		}
		local Array of String is retIdents: Array();
		:collectUnboundTypeIdents(t: m:memberType, cls: cls, out: retIdents);
		local Int is ki: 0;
		while { ki < order:length() } {
			local String is id: order:get(index: ki);
			local Int is cnt: paramCounts:get(key: id, default: 0);
			if { (cnt >= 2 || retIdents:indexOf(search: id, default: -1) >= 0) && !strListHas(xs: result, target: id) } then {
				result:push(item: id);
			}
			ki++;
		}
		return result;
	}

	local Function is seedBuiltinClassNames(){
		local [String] is builtins: [
			'Int', 'Int8', 'Int16', 'Int32', 'Int128', 'ISize',
			'Float', 'Float32', 'Boolean', 'String', 'Str', 'Byte',
			'UInt8', 'UInt16', 'UInt32', 'UInt64', 'UInt128', 'USize', 'Rune',
			'RawPtr', 'Void', 'Any', 'Function', 'Array', 'List', 'Map',
			'Class', 'Object', 'Partial', 'Interface', 'Enum', 'Stringable', 'Loadable'
		];
		times builtins:length() { (Int is bi)
			seenClassNames:set(key: builtins:get(index: bi), value: true);
		}
	}

	local Function is discoverGenericMethodTemplates([ClassInfo] is allClasses){
		local Int is ci: 0;
		while { ci < allClasses:length() } {
			local ClassInfo is cls: allClasses:get(index: ci);
			if { !bindings:isSysinternal(cls: cls) } then {
				local [Member] is kept: [];
				times cls:members:length() { (Int is mi)
					local Member is m: cls:members:get(index: mi);
					if { m:kind == MemberKind:METHOD } then {
						local [String] is mtps: detectMethodTypeParams(m: m, cls: cls);
						if { mtps:length() > 0 } then {
							local String is gmKey: "{{cls:name}}:{{m:name}}";
							genericMethods:set(key: gmKey, value: m);
							genericMethodTypeParams:set(key: gmKey, value: mtps);
							genericMethodOwners:set(key: gmKey, value: cls);
							local String is qCls: cls:qualifiedName();
							if { qCls != cls:name } then {
								local String is qKey: "{{qCls}}:{{m:name}}";
								genericMethods:set(key: qKey, value: m);
								genericMethodTypeParams:set(key: qKey, value: mtps);
								genericMethodOwners:set(key: qKey, value: cls);
							}
							local String is fullCls: cls:fullQualifiedName();
							if { fullCls != cls:name && fullCls != qCls } then {
								local String is fullKey: "{{fullCls}}:{{m:name}}";
								genericMethods:set(key: fullKey, value: m);
								genericMethodTypeParams:set(key: fullKey, value: mtps);
								genericMethodOwners:set(key: fullKey, value: cls);
							}
						} else {
							kept:push(item: m);
						}
					} else {
						kept:push(item: m);
					}
				}
				cls:members: kept;
			}
			ci++;
		}
	}

	local Function is enqueueNestedSpecClasses(ClassInfo is specCls, ProgramNode is program, [ClassInfo] is allClasses){
		local [ClassInfo] is nestedQueue: [];
		times specCls:members:length() { (Int is nqi)
			local Member is qm: specCls:members:get(index: nqi);
			if { qm:kind == MemberKind:CLASS } then {
				nestedQueue:push(item: qm:nestedClass);
			}
		}
		while { nestedQueue:length() > 0 } {
			local ClassInfo is nq: nestedQueue:pop();
			nq:setOuterNamespace(ns: specCls:namespaceJoined());
			allClasses:push(item: nq);
			program:classes:push(item: nq);
			times nq:members:length() { (Int is dmi)
				local Member is dm: nq:members:get(index: dmi);
				if { dm:kind == MemberKind:CLASS } then {
					nestedQueue:push(item: dm:nestedClass);
				}
			}
		}
	}

	local Function is instantiatePendingClass(Int is wi, ProgramNode is program, [ClassInfo] is allClasses, Map of Boolean is emptyTpl){
		local String is baseName: pendingBaseNames:get(index: wi, default: '');
		local [Type] is tArgs: pendingTypeArgs:get(index: wi);
		local String is mangledName: pendingMangledNames:get(index: wi, default: '');
		local ClassInfo is tpl: findTemplate(key: baseName);
		if { tpl:name == '' } then { return; }
		curOwnerClassName: mangledName;
		curOwnerClass: tpl;
		local Map of Type is subst: Map();
		local Int is ti: 0;
		while { ti < tpl:typeParams:length() && ti < tArgs:length() } {
			subst:set(key: tpl:typeParams:get(index: ti), value: tArgs:get(index: ti));
			ti++;
		}
		local GenericAstTransformer is tx: (
			gs: :,
			subst: subst,
			tplParams: emptyTpl,
			selfTemplateName: tpl:name,
			selfSpecName: mangledName
		);
		local [Member] is specMembers: [];
		times tpl:members:length() { (Int is mi)
			specMembers:push(item: tx:transformMember(m: tpl:members:get(index: mi)));
		}
		local ClassInfo is specCls: (name: mangledName, baseClass: tpl:baseClass, members: specMembers);
		local [String] is specBases: [];
		times tpl:baseClasses:length() { (Int is sbi)
			if { sbi < tpl:baseTypeNodes:length() } then {
				local Type is sbt: tx:transformType(t: tpl:baseTypeNodes:get(index: sbi));
				specBases:push(item: sbt:name);
			} else {
				specBases:push(item: tpl:baseClasses:get(index: sbi));
			}
		}
		specCls:withBaseClasses(name: mangledName, baseClasses: specBases, members: specMembers);
		specCls:setOuter(name: tpl:outerName);
		specCls:setOuterNamespace(ns: tpl:namespaceJoined());
		specCls:setLine(line: tpl:line);
		specCls:setSourceFile(file: tpl:sourceFile);
		specCls:setTypeParams(params: []);
		specBaseMap:set(key: mangledName, value: baseName);
		specClassMap:set(key: mangledName, value: specCls);
		specClassArgsMap:set(key: mangledName, value: tArgs);
		allClasses:push(item: specCls);
		program:classes:push(item: specCls);
		enqueueNestedSpecClasses(specCls: specCls, program: program, allClasses: allClasses);
	}

	local Function is instantiatePendingMethod(Int is mwi, Map of Boolean is emptyTpl){
		local String is mOwner: pendingMethodOwners:get(index: mwi, default: '');
		local String is mName: pendingMethodNames:get(index: mwi, default: '');
		local [Type] is mArgTypes: pendingMethodArgTypes:get(index: mwi);
		local String is mMangled: pendingMethodMangled:get(index: mwi, default: '');
		local String is gmKey: "{{mOwner}}:{{mName}}";
		local String is selfTplName: '';
		local String is selfSpName: '';
		local Map of Type is mSubst: Map();
		local ClassInfo is ownerCls: (name: '', baseClass: '', members: []);
		if { genericMethods:has(key: gmKey) } then {
			ownerCls: genericMethodOwners:get(key: gmKey, default: ownerCls);
		} else {
			if { specBaseMap:has(key: mOwner) } then {
				local String is bOwner: specBaseMap:get(key: mOwner, default: '');
				gmKey: "{{bOwner}}:{{mName}}";
				ownerCls: specClassMap:get(key: mOwner, default: ownerCls);
				selfTplName: bOwner;
				selfSpName: mOwner;
				local ClassInfo is bTpl: findTemplate(key: bOwner);
				local [Type] is emptyTypes: [];
				local [Type] is bArgs: specClassArgsMap:get(key: mOwner, default: emptyTypes);
				local Int is bti: 0;
				while { bti < bTpl:typeParams:length() && bti < bArgs:length() } {
					mSubst:set(key: bTpl:typeParams:get(index: bti, default: ''), value: bArgs:get(index: bti));
					bti++;
				}
			}
		}
		local Member is gm: genericMethods:get(key: gmKey, default: Member(kind: MemberKind:METHOD));
		local [String] is emptyTps: [];
		local [String] is tpNames: genericMethodTypeParams:get(key: gmKey, default: emptyTps);
		if { gm:name != '' && ownerCls:name != '' } then {
			curOwnerClassName: ownerCls:name;
			curOwnerClass: ownerCls;
			local Int is tpi: 0;
			while { tpi < tpNames:length() && tpi < mArgTypes:length() } {
				mSubst:set(key: tpNames:get(index: tpi), value: mArgTypes:get(index: tpi));
				tpi++;
			}
			local GenericAstTransformer is tx: (
				gs: :,
				subst: mSubst,
				tplParams: emptyTpl,
				selfTemplateName: selfTplName,
				selfSpecName: selfSpName
			);
			local Member is specM: tx:transformMember(m: gm);
			specM:name: mMangled;
			ownerCls:members:push(item: specM);
		}
	}

	Function is specialize(ProgramNode is program, [ClassInfo] is allClasses){
		templates: Map();
		templatesByFull: Map();
		allClassesByFull: Map();
		collidingTemplateNames: Map();
		curOwnerClass: ClassInfo:EMPTY;
		seenClassNames: Map();
		specKeyToMangled: Map();
		pendingBaseNames: Array();
		pendingTypeArgs: [];
		pendingMangledNames: Array();
		genericMethods: Map();
		genericMethodTypeParams: Map();
		genericMethodOwners: Map();
		specMethodKeyToName: Map();
		pendingMethodOwners: Array();
		pendingMethodNames: Array();
		pendingMethodArgTypes: [];
		pendingMethodMangled: Array();

		seedBuiltinClassNames();

		local Int is ci: 0;
		while { ci < program:classes:length() } {
			local ClassInfo is pcls: program:classes:get(index: ci);
			seenClassNames:set(key: pcls:name, value: true);
			seenClassNames:set(key: pcls:qualifiedName(), value: true);
			ci++;
		}
		ci: 0;
		while { ci < allClasses:length() } {
			local ClassInfo is cls: allClasses:get(index: ci);
			seenClassNames:set(key: cls:name, value: true);
			seenClassNames:set(key: cls:qualifiedName(), value: true);
			if { !bindings:isSysinternal(cls: cls) } then {
				local String is cFull: cls:fullQualifiedName();
				allClassesByFull:set(key: cFull, value: cls);
				if { cls:typeParams:length() > 0 } then {
					if { templates:has(key: cls:name) } then {
						collidingTemplateNames:set(key: cls:name, value: true);
					}
					templatesByFull:set(key: cFull, value: cls);
					if { !templates:has(key: cls:name) || cls:namespaceJoined() != '' } then {
						templates:set(key: cls:name, value: cls);
					}
				}
			}
			ci++;
		}

		discoverGenericMethodTemplates(allClasses: allClasses);
		if { templates:keys():length() == 0 && genericMethods:keys():length() == 0 } then {
			return;
		}

		local Map of Type is emptySubst: Map();
		local Map of Boolean is emptyTpl: Map();
		local GenericAstTransformer is baseTx: (
			gs: :,
			subst: emptySubst,
			tplParams: emptyTpl,
			selfTemplateName: '',
			selfSpecName: ''
		);
		ci: 0;
		while { ci < allClasses:length() } {
			local ClassInfo is cls: allClasses:get(index: ci);
			if { cls:typeParams:length() == 0 && !bindings:isSysinternal(cls: cls) } then {
				curOwnerClassName: cls:name;
				curOwnerClass: cls;
				local [Member] is newMembers: [];
				times cls:members:length() { (Int is mi)
					newMembers:push(item: baseTx:transformMember(m: cls:members:get(index: mi)));
				}
				cls:members: newMembers;
				if { cls:baseTypeNodes:length() > 0 } then {
					local [String] is newBases: [];
					times cls:baseClasses:length() { (Int is bi)
						if { bi < cls:baseTypeNodes:length() } then {
							local Type is btNew: baseTx:transformType(t: cls:baseTypeNodes:get(index: bi));
							newBases:push(item: btNew:name);
						} else {
							newBases:push(item: cls:baseClasses:get(index: bi));
						}
					}
					cls:withBaseClasses(name: cls:name, baseClasses: newBases, members: cls:members);
				}
			}
			ci++;
		}

		local Int is wi: 0;
		local Int is mwi: 0;
		while { wi < pendingMangledNames:length() || mwi < pendingMethodMangled:length() } {
			while { wi < pendingMangledNames:length() } {
				instantiatePendingClass(wi: wi, program: program, allClasses: allClasses, emptyTpl: emptyTpl);
				wi++;
			}
			while { mwi < pendingMethodMangled:length() } {
				instantiatePendingMethod(mwi: mwi, emptyTpl: emptyTpl);
				mwi++;
			}
		}
		curOwnerClassName: '';
	}
}
