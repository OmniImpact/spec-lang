#! Package base:compiler:llvm
#! Monomorphizes generic classes (`Class is C of T`, `Class is P of A to B`) and
#! generic methods into distinct concrete specializations per used type argument.

Class is GenericSpecializer{
	replace [String] is namespace: ['base', 'compiler', 'llvm'];

	merge [[String]] is using: [
		['base', 'compiler', 'llvm', GenericAstTransformer],
		['base', 'compiler', 'ast', [ProgramNode, ClassInfo, Member, MemberKind, Parameter, Type, SemType, ClassBindings]],
		['base', 'compiler', 'checker', as SemTypes()],
		['base', 'struct', [Array, Map]]
	];

	ClassBindings is bindings: ClassBindings:init();
	Map of String to ClassInfo is templates: Map:init();
	Map of String to Boolean is seenClassNames: Map:init();
	Map of String to String is specKeyToMangled: Map:init();
	Map of String to String is specBaseMap: Map:init();
	## Templates whose BARE name appears in any emitted type spelling —
	## a receiver, a parameter, a field, a local. Their template copy is
	## still live code (no instantiation exists to serve those sites).
	Map of String to Boolean is bareTemplateUsed: Map:init();
	Map of String to ClassInfo is specClassMap: Map:init();
	Map of String to [Type] is specClassArgsMap: Map();
	Array of String is pendingBaseNames: Array();
	[[Type]] is pendingTypeArgs: [];
	Array of String is pendingMangledNames: Array();

	Map of String to Member is genericMethods: Map:init();
	Map of String to String is genericMethodTypeParam: Map:init();
	Map of String to ClassInfo is genericMethodOwners: Map:init();
	Map of String to String is specMethodKeyToName: Map:init();
	Array of String is pendingMethodOwners: Array();
	Array of String is pendingMethodNames: Array();
	[Type] is pendingMethodArgTypes: [];
	Array of String is pendingMethodMangled: Array();
	String is curOwnerClassName: '';
	local Map of String to SemType is semTypeCache: Map:init();

	Function of SemType is cachedNamedSemType(String is name){
		if({ name == '' }, { return SemTypes:EMPTY; });
		local SemType is hit: semTypeCache:get(key: name, default: SemTypes:EMPTY);
		if({ !hit:isEmpty() }, { return hit; });
		local SemType is st: SemTypes:named(name: name);
		semTypeCache:set(key: name, value: st);
		return st;
	}

	Function of SemType is cachedSemType(Type is t){
		if({ t:name == '' }, { return SemTypes:EMPTY; });
		if({ t:params:length() == 0 }, {
			return :cachedNamedSemType(name: t:name);
		});
		return SemTypes:fromAstType(t: t);
	}

	Function of Type is makeType(String is name, [Type] is params){
		local Type is t: Type(name: name);
		t:params: params;
		return t;
	}

	Function of Type is cloneType(Type is t){
		local [Type] is cps: [];
		times(count: t:params:length(), worker: local Function(Int is i){
			cps:push(item: :cloneType(t: t:params:get(index: i)));
		});
		return :makeType(name: t:name, params: cps);
	}

	Function of String is typeToSymbolSegment(Type is t){
		local Array of String is parts: Array([if({ t:name == '|' }, { 'Union' }, { t:name })]);
		times(count: t:params:length(), worker: local Function(Int is i){
			parts:add(item: typeToSymbolSegment(t: t:params:get(index: i)));
		});
		return parts:join(separator: '_');
	}

	Function of String is typeToResolvedStr(Type is t){
		if({ t:params:length() == 0 }, {
			return t:name;
		});
		local Array of String is parts: Array([t:name]);
		times(count: t:params:length(), worker: local Function(Int is i){
			parts:add(item: typeToResolvedStr(t: t:params:get(index: i)));
		});
		return parts:join(separator: ':');
	}

	local Function of String is specKeyFor(String is baseName, [Type] is typeArgs){
		local Array of String is parts: Array([baseName]);
		times(count: typeArgs:length(), worker: local Function(Int is i){
			parts:add(item: typeToResolvedStr(t: typeArgs:get(index: i)));
		});
		return parts:join(separator: ':');
	}

	local Function of String is allocateMangledClassName(String is baseName, [Type] is typeArgs){
		local Array of String is parts: Array([baseName]);
		times(count: typeArgs:length(), worker: local Function(Int is i){
			parts:add(item: typeToSymbolSegment(t: typeArgs:get(index: i)));
		});
		local String is stem: parts:join(separator: '__');
		local String is cand: stem;
		local Int is suffix: 1;
		while({ seenClassNames:has(key: cand) }, {
			cand: "{{stem}}_{{suffix}}";
			suffix: suffix + 1;
		});
		seenClassNames:set(key: cand, value: true);
		return cand;
	}

	## Any is concrete: it is the lowest-level bare Object, and every
	## type — Function, Class, containers — is implemented on top of
	## it. A bare object derived of Any is valid, so `Map of String
	## to Any` instantiates exactly as any typed argument does.
	Function of Boolean is isConcreteType(Type is t, Map of String to Boolean is tplParams){
		if({ t:name == '' || t:name == 'Void' || tplParams:has(key: t:name) || (t:name != '|' && !seenClassNames:has(key: t:name) && !templates:has(key: t:name)) }, {
			return false;
		});
		local Int is i: 0;
		while({ i < t:params:length() }, {
			if({ !:isConcreteType(t: t:params:get(index: i), tplParams: tplParams) }, {
				return false;
			});
			i++;
		});
		return true;
	}

	Function of Boolean is areAllConcreteTypes([Type] is types, Map of String to Boolean is tplParams){
		local Int is i: 0;
		while({ i < types:length() }, {
			if({ !:isConcreteType(t: types:get(index: i), tplParams: tplParams) }, {
				return false;
			});
			i++;
		});
		return true;
	}

	Function of String is ensureSpecialized(String is baseName, [Type] is typeArgs){
		local String is key: :specKeyFor(baseName: baseName, typeArgs: typeArgs);
		if({ specKeyToMangled:has(key: key) }, {
			return specKeyToMangled:get(key: key, default: baseName);
		});
		local String is mangled: :allocateMangledClassName(baseName: baseName, typeArgs: typeArgs);
		specKeyToMangled:set(key: key, value: mangled);
		specBaseMap:set(key: mangled, value: baseName);
		specClassArgsMap:set(key: mangled, value: typeArgs);
		pendingBaseNames:add(item: baseName);
		pendingTypeArgs:push(item: typeArgs);
		pendingMangledNames:add(item: mangled);
		return mangled;
	}

	Function of String is ensureSpecializedMethod(String is ownerClassName, String is methodName, Type is argType){
		local String is key: "{{ownerClassName}}:{{methodName}}:{{typeToResolvedStr(t: argType)}}";
		if({ specMethodKeyToName:has(key: key) }, {
			return specMethodKeyToName:get(key: key, default: methodName);
		});
		local String is mangled: "{{methodName}}__{{typeToSymbolSegment(t: argType)}}";
		specMethodKeyToName:set(key: key, value: mangled);
		pendingMethodOwners:add(item: ownerClassName);
		pendingMethodNames:add(item: methodName);
		pendingMethodArgTypes:push(item: cloneType(t: argType));
		pendingMethodMangled:add(item: mangled);
		return mangled;
	}

	local Function of Boolean is strListHas([String] is xs, String is target){
		local Int is idx: 0;
		while({ idx < xs:length() }, {
			if({ xs:get(index: idx) == target }, { return true; });
			idx++;
		});
		return false;
	}

	local Function is collectUnboundTypeIdents(Type is t, ClassInfo is cls, Array of String is out){
		local Boolean is isUnbound: t:name != '' && t:name != '|' && t:name != ':field'
			&& !seenClassNames:has(key: t:name) && !strListHas(xs: cls:typeParams, target: t:name)
			&& out:indexOf(search: t:name, default: -1) < 0;
		if({ isUnbound }, {
			out:add(item: t:name);
		});
		times(count: t:params:length(), worker: local Function(Int is i){
			:collectUnboundTypeIdents(t: t:params:get(index: i), cls: cls, out: out);
		});
	}

	local Function of String is detectMethodTypeParam(Member is m, ClassInfo is cls){
		local Map of String to Int is paramCounts: Map();
		times(count: m:params:length(), worker: local Function(Int is pi){
			local Parameter is p: m:params:get(index: pi);
			local Array of String is idents: Array();
			:collectUnboundTypeIdents(t: p:paramType, cls: cls, out: idents);
			times(count: idents:length(), worker: local Function(Int is ii){
				local String is id: idents:get(index: ii, default: '');
				paramCounts:set(key: id, value: paramCounts:get(key: id, default: 0) + 1);
			});
		});
		local Array of String is retIdents: Array();
		:collectUnboundTypeIdents(t: m:memberType, cls: cls, out: retIdents);
		local Array of String is pKeys: paramCounts:keys();
		local Int is ki: 0;
		while({ ki < pKeys:length() }, {
			local String is id: pKeys:get(index: ki, default: '');
			local Int is cnt: paramCounts:get(key: id, default: 0);
			if({ cnt >= 2 || retIdents:indexOf(search: id, default: -1) >= 0 }, {
				return id;
			});
			ki++;
		});
		return '';
	}

	local Function is seedBuiltinClassNames(){
		local [String] is builtins: [
			'Int', 'Int8', 'Int16', 'Int32', 'Int128', 'ISize',
			'Float', 'Float32', 'Boolean', 'String', 'Str', 'Byte',
			'UInt8', 'UInt16', 'UInt32', 'UInt64', 'UInt128', 'USize', 'Rune',
			'RawPtr', 'Void', 'Any', 'Function', 'Array', 'List', 'Map',
			'Class', 'Enum', 'Stringable', 'Loadable'
		];
		times(count: builtins:length(), worker: local Function(Int is bi){
			seenClassNames:set(key: builtins:get(index: bi), value: true);
		});
	}

	local Function is discoverGenericMethodTemplates([ClassInfo] is allClasses){
		local Int is ci: 0;
		while({ ci < allClasses:length() }, {
			local ClassInfo is cls: allClasses:get(index: ci);
			if({ !bindings:isSysinternal(cls: cls) }, {
				local [Member] is kept: [];
				times(count: cls:members:length(), worker: local Function(Int is mi){
					local Member is m: cls:members:get(index: mi);
					if({ m:kind == MemberKind:METHOD }, {
						local String is mtp: detectMethodTypeParam(m: m, cls: cls);
						if({ mtp != '' }, {
							local String is gmKey: "{{cls:name}}:{{m:name}}";
							genericMethods:set(key: gmKey, value: m);
							genericMethodTypeParam:set(key: gmKey, value: mtp);
							genericMethodOwners:set(key: gmKey, value: cls);
						}, {
							kept:push(item: m);
						});
					}, {
						kept:push(item: m);
					});
				});
				cls:members: kept;
			});
			ci++;
		});
	}

	local Function is enqueueNestedSpecClasses(ClassInfo is specCls, ProgramNode is program, [ClassInfo] is allClasses){
		local [ClassInfo] is nestedQueue: [];
		times(count: specCls:members:length(), worker: local Function(Int is nqi){
			local Member is qm: specCls:members:get(index: nqi);
			if({ qm:kind == MemberKind:CLASS }, {
				nestedQueue:push(item: qm:nestedClass);
			});
		});
		while({ nestedQueue:length() > 0 }, {
			local ClassInfo is nq: nestedQueue:pop();
			allClasses:push(item: nq);
			program:classes:push(item: nq);
			times(count: nq:members:length(), worker: local Function(Int is dmi){
				local Member is dm: nq:members:get(index: dmi);
				if({ dm:kind == MemberKind:CLASS }, {
					nestedQueue:push(item: dm:nestedClass);
				});
			});
		});
	}

	local Function is instantiatePendingClass(Int is wi, ProgramNode is program, [ClassInfo] is allClasses, Map of String to Boolean is emptyTpl){
		local String is baseName: pendingBaseNames:get(index: wi, default: '');
		local [Type] is tArgs: pendingTypeArgs:get(index: wi);
		local String is mangledName: pendingMangledNames:get(index: wi, default: '');
		local ClassInfo is tpl: templates:get(key: baseName, default: ClassInfo(name: '', baseClass: '', members: []));
		if({ tpl:name == '' }, { return; });
		curOwnerClassName: mangledName;
		local Map of String to Type is subst: Map();
		local Int is ti: 0;
		while({ ti < tpl:typeParams:length() && ti < tArgs:length() }, {
			subst:set(key: tpl:typeParams:get(index: ti), value: tArgs:get(index: ti));
			ti++;
		});
		local GenericAstTransformer is tx: GenericAstTransformer(
			gs: :,
			subst: subst,
			tplParams: emptyTpl,
			selfTemplateName: baseName,
			selfSpecName: mangledName
		);
		local [Member] is specMembers: [];
		times(count: tpl:members:length(), worker: local Function(Int is mi){
			specMembers:push(item: tx:transformMember(m: tpl:members:get(index: mi)));
		});
		local ClassInfo is specCls: ClassInfo(name: mangledName, baseClass: tpl:baseClass, members: specMembers);
		specCls:withBaseClasses(name: mangledName, baseClasses: tpl:baseClasses, members: specMembers);
		specCls:setOuter(name: tpl:outerName);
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

	local Function is instantiatePendingMethod(Int is mwi, Map of String to Boolean is emptyTpl){
		local String is mOwner: pendingMethodOwners:get(index: mwi, default: '');
		local String is mName: pendingMethodNames:get(index: mwi, default: '');
		local Type is mArgType: pendingMethodArgTypes:get(index: mwi);
		local String is mMangled: pendingMethodMangled:get(index: mwi, default: '');
		local String is gmKey: "{{mOwner}}:{{mName}}";
		local String is selfTplName: '';
		local String is selfSpName: '';
		local Map of String to Type is mSubst: Map();
		local ClassInfo is ownerCls: ClassInfo(name: '', baseClass: '', members: []);
		if({ genericMethods:has(key: gmKey) }, {
			ownerCls: genericMethodOwners:get(key: gmKey, default: ownerCls);
		}, {
			if({ specBaseMap:has(key: mOwner) }, {
				local String is bOwner: specBaseMap:get(key: mOwner, default: '');
				gmKey: "{{bOwner}}:{{mName}}";
				ownerCls: specClassMap:get(key: mOwner, default: ownerCls);
				selfTplName: bOwner;
				selfSpName: mOwner;
				local ClassInfo is bTpl: templates:get(key: bOwner, default: ClassInfo(name: '', baseClass: '', members: []));
				local [Type] is emptyTypes: [];
				local [Type] is bArgs: specClassArgsMap:get(key: mOwner, default: emptyTypes);
				local Int is bti: 0;
				while({ bti < bTpl:typeParams:length() && bti < bArgs:length() }, {
					mSubst:set(key: bTpl:typeParams:get(index: bti, default: ''), value: bArgs:get(index: bti));
					bti++;
				});
			});
		});
		local Member is gm: genericMethods:get(key: gmKey, default: Member(kind: MemberKind:METHOD));
		local String is tpName: genericMethodTypeParam:get(key: gmKey, default: '');
		if({ gm:name != '' && ownerCls:name != '' }, {
			curOwnerClassName: ownerCls:name;
			mSubst:set(key: tpName, value: mArgType);
			local GenericAstTransformer is tx: GenericAstTransformer(
				gs: :,
				subst: mSubst,
				tplParams: emptyTpl,
				selfTemplateName: selfTplName,
				selfSpecName: selfSpName
			);
			local Member is specM: tx:transformMember(m: gm);
			specM:name: mMangled;
			ownerCls:members:push(item: specM);
		});
	}

	Function is specialize(ProgramNode is program, [ClassInfo] is allClasses){
		templates: Map();
		seenClassNames: Map();
		specKeyToMangled: Map();
		pendingBaseNames: Array();
		pendingTypeArgs: [];
		pendingMangledNames: Array();
		genericMethods: Map();
		genericMethodTypeParam: Map();
		genericMethodOwners: Map();
		specMethodKeyToName: Map();
		pendingMethodOwners: Array();
		pendingMethodNames: Array();
		pendingMethodArgTypes: [];
		pendingMethodMangled: Array();

		seedBuiltinClassNames();

		local Int is ci: 0;
		while({ ci < program:classes:length() }, {
			local ClassInfo is pcls: program:classes:get(index: ci);
			seenClassNames:set(key: pcls:name, value: true);
			seenClassNames:set(key: pcls:qualifiedName(), value: true);
			ci++;
		});
		ci: 0;
		while({ ci < allClasses:length() }, {
			local ClassInfo is cls: allClasses:get(index: ci);
			seenClassNames:set(key: cls:name, value: true);
			seenClassNames:set(key: cls:qualifiedName(), value: true);
			if({ cls:typeParams:length() > 0 && !bindings:isSysinternal(cls: cls) }, {
				templates:set(key: cls:name, value: cls);
			});
			ci++;
		});

		discoverGenericMethodTemplates(allClasses: allClasses);
		if({ templates:keys():length() == 0 && genericMethods:keys():length() == 0 }, {
			return;
		});

		local Map of String to Type is emptySubst: Map();
		local Map of String to Boolean is emptyTpl: Map();
		local GenericAstTransformer is baseTx: GenericAstTransformer(
			gs: :,
			subst: emptySubst,
			tplParams: emptyTpl,
			selfTemplateName: '',
			selfSpecName: ''
		);
		ci: 0;
		while({ ci < allClasses:length() }, {
			local ClassInfo is cls: allClasses:get(index: ci);
			if({ cls:typeParams:length() == 0 && !bindings:isSysinternal(cls: cls) }, {
				curOwnerClassName: cls:name;
				local [Member] is newMembers: [];
				times(count: cls:members:length(), worker: local Function(Int is mi){
					newMembers:push(item: baseTx:transformMember(m: cls:members:get(index: mi)));
				});
				cls:members: newMembers;
			});
			ci++;
		});

		local Int is wi: 0;
		local Int is mwi: 0;
		while({ wi < pendingMangledNames:length() || mwi < pendingMethodMangled:length() }, {
			while({ wi < pendingMangledNames:length() }, {
				instantiatePendingClass(wi: wi, program: program, allClasses: allClasses, emptyTpl: emptyTpl);
				wi++;
			});
			while({ mwi < pendingMethodMangled:length() }, {
				instantiatePendingMethod(mwi: mwi, emptyTpl: emptyTpl);
				mwi++;
			});
		});
		curOwnerClassName: '';
	}
}
