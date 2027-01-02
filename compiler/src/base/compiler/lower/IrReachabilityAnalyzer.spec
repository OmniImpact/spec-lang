#! Package base:compiler:lower
#! Extracted helper class for IrBuilder (IrReachabilityAnalyzer).

Class is IrReachabilityAnalyzer{
	replace [String] is namespace: ['base', 'compiler', 'lower'];

	merge [[String]] is using: [
		['base', 'compiler', 'lower', IrBuilder],
		['base', 'compiler', 'ast', [ClassInfo, Member, MemberKind, Parameter, Type, SemType, Statement, Expression, CallData, NamedArg, ContractMethod]],
		['base', 'compiler', 'checker', as SemTypes()],
		['base', 'compiler', 'lexer', Keyword],
		['base', 'compiler', 'ir', [IrBinaryCodec, IrType, IrStruct, LibCachePolicy, LibMetaSummary, PackageCacheKey, SpecDepRecord]],
		['base', 'struct', [Array, Map, as Sort()]]
	];

	IrBuilder is b;
	local Map of Boolean is knownStructs: Map();
	local Map of [String] is parentsOf: Map();
	local Map of [String] is childrenOf: Map();
	local Map of Int is headByKey: Map();
	local Map of [String] is ownersByName: Map();
	local Map of Boolean is seenKeys: Map();
	local Map of Boolean is liveClasses: Map();
	local Map of String is omittedSliceByStruct: Map();
	local Map of [String] is omittedStructsBySlice: Map();
	local Map of Boolean is loadedOmittedSlices: Map();
	local Map of Boolean is visitedSpecDeps: Map();
	local Map of ClassInfo is classByStruct: Map();
	local Map of Boolean is calledAnyMethods: Map();
	local Map[String, [String]] is calledOnStruct: Map();
	local Map of Boolean is calledOnStructSet: Map();
	local Map[String, [String]] is omittedVirtualsOnStruct: Map();
	local Map of Boolean is omittedVirtualsSet: Map();
	local Map of Boolean is seenExtSyms: Map();
	local [String] is queue: [];

	replace Function is init(IrBuilder is b){
		:b: b;
	}

	Function of Boolean is isStdlibClass(ClassInfo is cls){
		return LibCachePolicy:isNoEmitBuiltin(cls: cls);
	}

	local Function is collectUsingBindingsFor(ClassInfo is cls, Map of String is out, Map of Boolean is visited: Map()){
		local String is clsKey: b:fullClassKey(cls: cls);
		if { visited:has(key: clsKey) } then { return; }
		visited:set(key: clsKey, value: true);
		local Boolean is hasReplaceUsing: false;
		local Int is mi: 0;
		while { mi < cls:members:length() } {
			local Member is m: cls:members:get(index: mi);
			if { m:name == 'using' && m:hasInit } then {
				if { m:hasModifier(kw: Keyword:REPLACE) } then {
					hasReplaceUsing: true;
				}
				match m:initExpr when [
					Expression:ArrayLit: local Function([Expression] is items){
						local Int is ii: 0;
						while { ii < items:length() } {
							match items:get(index: ii) when [
								Expression:ArrayLit: local Function([Expression] is segs){
									local String is nsJoined: '';
									local Array of String is bareNames: Array();
									local Array of String is aliasKeys: Array();
									local Array of String is aliasOrigs: Array();
									times segs:length() { (Int is si)
										local Expression is seg: segs:get(index: si);
										match seg when [
											Expression:StringLit: local Function(String is s){
												if { s != '*' } then {
													nsJoined: if({ nsJoined == '' }, { s }, { "{{nsJoined}}:{{s}}" });
												}
											},
											Expression:Ident: local Function(String is s){
												bareNames:add(item: s);
											},
											Expression:Cast: local Function(Expression is ctarget, String is calias, [Expression] is _cargs){
												match ctarget when [
													Expression:Ident: local Function(String is orig){
														if { orig != '' && calias != '' } then {
															aliasKeys:add(item: calias);
															aliasOrigs:add(item: orig);
														}
													}
												] default {}
											},
											Expression:UsingAs: local Function(String is className, [NamedArg] is args){
												if { seg:usingAsAlias == '' } then {
													bareNames:add(item: className);
												}
											},
											Expression:ArrayLit: local Function([Expression] is grpItems){
												times grpItems:length() { (Int is gi)
													local Expression is gseg: grpItems:get(index: gi);
													match gseg when [
														Expression:Ident: local Function(String is gs){
															bareNames:add(item: gs);
														},
														Expression:Cast: local Function(Expression is ctarget, String is calias, [Expression] is _cargs){
															match ctarget when [
																Expression:Ident: local Function(String is orig){
																	if { orig != '' && calias != '' } then {
																		aliasKeys:add(item: calias);
																		aliasOrigs:add(item: orig);
																	}
																}
															] default {}
														},
														Expression:UsingAs: local Function(String is gclassName, [NamedArg] is gargs){
															if { gseg:usingAsAlias == '' } then {
																bareNames:add(item: gclassName);
															}
														}
													] default {}
												}
											}
										] default {}
									}
									if { bareNames:length() == 0 && aliasKeys:length() == 0 && nsJoined != '' && b:nsToClasses:has(key: nsJoined) } then {
										local Array of String is pkgClasses: b:nsToClasses:get(key: nsJoined, default: Array());
										local String is selfNs: cls:namespaceJoined();
										pkgClasses:each(action: local Function(String is pkgClsName){
											if { !(nsJoined == selfNs && pkgClsName == cls:name) && !out:has(key: pkgClsName) } then {
												out:set(key: pkgClsName, value: "{{nsJoined}}:{{pkgClsName}}");
											}
										});
									}
									local Int is ai: 0;
									while { ai < aliasKeys:length() } {
										local String is ak: aliasKeys:get(index: ai);
										local String is ao: aliasOrigs:get(index: ai);
										local String is aqKey: if({ nsJoined != '' }, { "{{nsJoined}}:{{ao}}" }, { ao });
										if { !out:has(key: ak) } then {
											out:set(key: ak, value: aqKey);
										}
										ai++;
									}
									local Int is bi: 0;
									while { bi < bareNames:length() } {
										local String is bname: bareNames:get(index: bi);
										local String is qKey: if({ nsJoined != '' }, { "{{nsJoined}}:{{bname}}" }, { bname });
										if { !out:has(key: bname) } then {
											out:set(key: bname, value: qKey);
										}
										bi++;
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
		if { !hasReplaceUsing } then {
			each cls:baseClasses { (String is bname)
				local ClassInfo is bcls: resolveBaseClass(cls: cls, bname: bname, clsMap: b:clsMap);
				if { b:fullClassKey(cls: bcls) != clsKey } then {
					collectUsingBindingsFor(cls: bcls, out: out, visited: visited);
				}
			}
		}
	}

	local Function of String is directUsingLookupFor(ClassInfo is cls, String is bareName){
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
									local Boolean is hasName: false;
									times segs:length() { (Int is si)
										match segs:get(index: si) when [
											Expression:StringLit: local Function(String is s){
												if { s != '*' } then {
													nsJoined: if({ nsJoined == '' }, { s }, { "{{nsJoined}}:{{s}}" });
												}
											},
											Expression:Ident: local Function(String is s){
												if { s == bareName } then { hasName: true; }
											},
											Expression:ArrayLit: local Function([Expression] is grpItems){
												times grpItems:length() { (Int is gi)
													match grpItems:get(index: gi) when [
														Expression:Ident: local Function(String is gs){
															if { gs == bareName } then { hasName: true; }
														}
													] default {}
												}
											}
										] default {}
									}
									if { hasName && nsJoined != '' } then {
										found: "{{nsJoined}}:{{bareName}}";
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

	Function of String is resolveCollidingInScope(ClassInfo is scopeCls, String is bareName, Boolean is excludeSelf: false){
		if { scopeCls:name == '' } then { return ''; }
		if { !excludeSelf && (scopeCls:qualifiedName() == bareName || scopeCls:name == bareName) } then {
			return b:irStructNameForClass(cls: scopeCls);
		}
		local String is scopeKey: b:fullClassKey(cls: scopeCls);
		local String is curNs: scopeCls:namespaceJoined();
		local Map of String is impMap: b:currentImportMap;
		if { !excludeSelf && scopeKey != b:currentImportMapFor } then {
			impMap: Map();
			collectUsingBindingsFor(cls: scopeCls, out: impMap);
			if { scopeCls:name == b:currentClassInfo:name && scopeKey == b:fullClassKey(cls: b:currentClassInfo) } then {
				b:currentImportMap: impMap;
				b:currentImportMapFor: scopeKey;
			}
		}
		local Int is cIdx: bareName:indexOf(search: ':', default: -1);
		if { cIdx > 0 } then {
			local String is head: bareName:substring(start: 0, end: cIdx);
			local String is tail: bareName:substring(start: cIdx + 1, end: bareName:length());
			local String is impOuter: if({ excludeSelf }, { directUsingLookupFor(cls: scopeCls, bareName: head) }, { impMap:get(key: head, default: '') });
			if { impOuter != '' } then {
				local String is impNested: "{{impOuter}}:{{tail}}";
				if { (!excludeSelf || impNested != scopeKey) && b:fullToIrName:has(key: impNested) } then {
					return b:fullToIrName:get(key: impNested, default: '');
				}
			}
		}
		local String is impQ: if({ excludeSelf }, { directUsingLookupFor(cls: scopeCls, bareName: bareName) }, { impMap:get(key: bareName, default: '') });
		if { impQ != '' && (!excludeSelf || impQ != scopeKey) && b:fullToIrName:has(key: impQ) } then {
			return b:fullToIrName:get(key: impQ, default: '');
		}
		local String is sameQ: if({ curNs != '' }, { "{{curNs}}:{{bareName}}" }, { bareName });
		if { (!excludeSelf || sameQ != scopeKey) && b:fullToIrName:has(key: sameQ) } then {
			return b:fullToIrName:get(key: sameQ, default: '');
		}
		return '';
	}

	Function of ClassInfo is resolveBaseClass(ClassInfo is cls, String is bname, Map of ClassInfo is clsMap){
		if { b:collidingNames:has(key: bname) } then {
			local String is resolvedIr: resolveCollidingInScope(scopeCls: cls, bareName: bname, excludeSelf: true);
			if { resolvedIr != '' && clsMap:has(key: resolvedIr) } then {
				return clsMap:get(key: resolvedIr, default: cls);
			}
		}
		if { clsMap:has(key: bname) } then {
			local ClassInfo is cand: clsMap:get(key: bname, default: cls);
			if { b:fullClassKey(cls: cand) != b:fullClassKey(cls: cls) } then {
				return cand;
			}
		}
		if { cls:outerName != '' } then {
			if { (cls:outerName == bname || cls:outerName:endsWith(suffix: ':' . bname)) && clsMap:has(key: cls:outerName) } then {
				return clsMap:get(key: cls:outerName, default: cls);
			}
			local String is sib: "{{cls:outerName}}:{{bname}}";
			if { clsMap:has(key: sib) } then {
				return clsMap:get(key: sib, default: cls);
			}
		}
		return cls;
	}

	Function is addInheritedFields(IrStruct is st, ClassInfo is cls, Map of ClassInfo is clsMap, Map of Boolean is seenFields){
		times cls:baseClasses:length() { (Int is bi)
			local String is bname: cls:baseClasses:get(index: bi);
			local ClassInfo is bcls: resolveBaseClass(cls: cls, bname: bname, clsMap: clsMap);
			if { b:fullClassKey(cls: bcls) != b:fullClassKey(cls: cls) } then {
				addInheritedFields(st: st, cls: bcls, clsMap: clsMap, seenFields: seenFields);
			}
		}
		local Array of String is anyArcFields: Array();
		times cls:members:length() { (Int is mi)
			local Member is m: cls:members:get(index: mi);
			local Boolean is isNormalField: m:kind == MemberKind:FIELD && m:name != 'using' && m:name != 'namespace' && m:name != 'castable';
			if { isNormalField && !m:hasModifier(kw: Keyword:HELD) && !seenFields:has(key: m:name) } then {
				seenFields:set(key: m:name, value: true);
				local IrType is fty: b:irTypeForNode(t: m:memberType);
				if { fty == IrType:Void } then { fty: IrType:Ptr; }
				local Boolean is fIsArc: b:isArcTypeNode(t: m:memberType);
				times cls:typeParams:length() { (Int is bti)
					if { cls:typeParams:get(index: bti) == m:memberType:name } then { fIsArc: false; }
				}
				local Int is fIdx: st:addFieldArc(name: m:name, ty: fty, isArc: fIsArc);
				b:fieldSemTypes:set(key: "{{st:name}}:{{m:name}}", value: SemTypes:fromAstType(t: m:memberType));
				if { !m:name:startsWith(prefix: '_import_') } then {
					local Int is fflags: 0;
					if { fIsArc } then { fflags: fflags + 1; }
					if { fty == IrType:I1 } then { fflags: fflags + 2; }
					if { fty == IrType:F64 } then { fflags: fflags + 4; }
					if { fty == IrType:I64 } then { fflags: fflags + 8; }
					if { fty == IrType:Ptr } then { fflags: fflags + 16; }
					if { m:hasModifier(kw: Keyword:LOCAL) } then { fflags: fflags + 128; }
					if { m:hasInit } then { fflags: fflags + 256; }
					st:metaFieldNames:push(item: m:name);
					st:metaFieldTypes:push(item: m:memberType:toString());
					st:metaFieldIndices:push(item: fIdx);
					st:metaFieldFlags:push(item: fflags);
				}
				if { m:hasInit && b:isLazyCallExpr(expr: m:initExpr) } then {
					st:addField(name: '_lazy_state_' . m:name, ty: IrType:I64);
					local String is ownerSname: b:irStructNameForClass(cls: cls);
					b:lazyFields:set(key: "{{st:name}}:{{m:name}}", value: ownerSname);
					b:lazyFields:set(key: "{{cls:name}}:{{m:name}}", value: ownerSname);
				}
				if { !b:isUnmanagedClass && m:memberType:isAny() && !m:name:startsWith(prefix: '_import_') } then {
					anyArcFields:add(item: m:name);
				}
			}
		}
		times anyArcFields:length() { (Int is ai)
			st:addField(name: '_arc_' . anyArcFields:get(index: ai), ty: IrType:I1);
		}
	}

	local Function of ClassInfo is primaryBaseOf(ClassInfo is cls, Map of ClassInfo is clsMap){
		local String is selfKey: b:fullClassKey(cls: cls);
		local ClassInfo is classFallback: (name: '', baseClass: '', members: []);
		local ClassInfo is ifaceFallback: (name: '', baseClass: '', members: []);
		times cls:baseClasses:length() { (Int is bi)
			local String is bname: cls:baseClasses:get(index: bi);
			local ClassInfo is bcls: resolveBaseClass(cls: cls, bname: bname, clsMap: clsMap);
			if { bcls:name != '' && b:fullClassKey(cls: bcls) != selfKey } then {
				if { bcls:declKind != 'Interface' } then {
					if { bcls:name != 'Class' } then {
						return bcls;
					}
					if { classFallback:name == '' } then {
						classFallback: bcls;
					}
				} else {
					if { ifaceFallback:name == '' } then {
						ifaceFallback: bcls;
					}
				}
			}
		}
		if { classFallback:name != '' } then { return classFallback; }
		if { cls:declKind == 'Interface' } then { return ifaceFallback; }
		return ClassInfo(name: '', baseClass: '', members: []);
	}

	local Function is applyOwnVtableEntry(IrStruct is st, String is vkey, String is fnSym, Int is existing, Boolean is onlyMissing){
		if { !onlyMissing || existing < 0 } then {
			st:setVtableMethod(mname: vkey, fnName: fnSym);
			return;
		}
		if { fnSym != 'null' && st:vtableFns:get(index: existing) == 'null' } then {
			st:vtableFns:set(index: existing, item: fnSym);
		}
	}

	local Function is addOwnVtableMethods(IrStruct is st, ClassInfo is cls, Boolean is onlyMissing){
		local String is sname: b:irStructNameForClass(cls: cls);
		local Map of Int is mCounts: Map();
		times cls:members:length() { (Int is mi)
			local Member is m: cls:members:get(index: mi);
			if { m:kind == MemberKind:METHOD && !m:isSpecializedGeneric } then {
				local Int is ovIdx: mCounts:get(key: m:name, default: 0);
				mCounts:set(key: m:name, value: ovIdx + 1);
				if { m:name != 'init' && m:name != 'destroy' && !m:hasModifier(kw: Keyword:HELD) } then {
					local String is vkey: if({ ovIdx > 0 }, { "{{m:name}}_{{(ovIdx + 1)}}" }, { m:name });
					local Int is existing: st:vtableSlot(mname: vkey);
					if { !m:hasModifier(kw: Keyword:LOCAL) } then {
						local String is fnSym: if({ m:isAbstract }, { 'null' }, { "{{sname}}_{{vkey}}" });
						applyOwnVtableEntry(st: st, vkey: vkey, fnSym: fnSym, existing: existing, onlyMissing: onlyMissing);
					}
				}
			}
		}
	}

	local Function is applySecondaryBaseVtableMethods(
		IrStruct is st,
		ClassInfo is cur,
		ClassInfo is primaryBase,
		Map of ClassInfo is clsMap,
		Map of Boolean is vis
	){
		local String is pKey: if({ primaryBase:name != '' }, { b:fullClassKey(cls: primaryBase) }, { '' });
		local String is curKey: b:fullClassKey(cls: cur);
		times cur:baseClasses:length() { (Int is bi)
			local String is bname: cur:baseClasses:get(index: bi);
			local ClassInfo is bcls: resolveBaseClass(cls: cur, bname: bname, clsMap: clsMap);
			local String is bKey: if({ bcls:name != '' }, { b:fullClassKey(cls: bcls) }, { '' });
			if { bKey != '' && bKey != curKey && bKey != pKey && !vis:has(key: bKey) } then {
				vis:set(key: bKey, value: true);
				applySecondaryBaseRec(st: st, anc: bcls, clsMap: clsMap, vis: vis);
			}
		}
	}

	local Function is applySecondaryBaseRec(IrStruct is st, ClassInfo is anc, Map of ClassInfo is clsMap, Map of Boolean is vis){
		local String is ancKey: b:fullClassKey(cls: anc);
		addOwnVtableMethods(st: st, cls: anc, onlyMissing: true);
		times anc:baseClasses:length() { (Int is bi)
			local String is bname: anc:baseClasses:get(index: bi);
			local ClassInfo is bcls: resolveBaseClass(cls: anc, bname: bname, clsMap: clsMap);
			local String is bKey: if({ bcls:name != '' }, { b:fullClassKey(cls: bcls) }, { '' });
			if { bKey != '' && bKey != ancKey && !vis:has(key: bKey) } then {
				vis:set(key: bKey, value: true);
				applySecondaryBaseRec(st: st, anc: bcls, clsMap: clsMap, vis: vis);
			}
		}
	}

	local Function is buildPrimaryVtableChain(IrStruct is st, ClassInfo is cur, Map of ClassInfo is clsMap, Map of Boolean is vis){
		local String is curKey: b:fullClassKey(cls: cur);
		if { curKey == '' || vis:has(key: curKey) } then { return; }
		vis:set(key: curKey, value: true);
		local ClassInfo is pBase: primaryBaseOf(cls: cur, clsMap: clsMap);
		if { pBase:name != '' } then {
			buildPrimaryVtableChain(st: st, cur: pBase, clsMap: clsMap, vis: vis);
		}
		addOwnVtableMethods(st: st, cls: cur, onlyMissing: false);
		applySecondaryBaseVtableMethods(st: st, cur: cur, primaryBase: pBase, clsMap: clsMap, vis: Map());
	}

	Function is buildVtable(IrStruct is st, ClassInfo is cls, Map of ClassInfo is clsMap){
		if { b:bindings:isSysinternal(cls: cls) } then { return; }
		if { st:vtableMethodNames:length() == 0 } then {
			st:setVtableMethod(mname: 'toString', fnName: 'null');
			st:setVtableMethod(mname: 'SpecErrorHandler', fnName: 'null');
			st:setVtableMethod(mname: '__itable__', fnName: 'null');
		}
		buildPrimaryVtableChain(st: st, cur: cls, clsMap: clsMap, vis: Map());
	}

	local Function is collectAllAncestors(ClassInfo is cur, Map of ClassInfo is clsMap, Map of Boolean is vis, Map of ClassInfo is out){
		local String is curKey: b:fullClassKey(cls: cur);
		times cur:baseClasses:length() { (Int is bi)
			local String is bname: cur:baseClasses:get(index: bi);
			local ClassInfo is bcls: resolveBaseClass(cls: cur, bname: bname, clsMap: clsMap);
			local String is bKey: if({ bcls:name != '' }, { b:fullClassKey(cls: bcls) }, { '' });
			if { bKey != '' && bKey != curKey && !vis:has(key: bKey) } then {
				vis:set(key: bKey, value: true);
				local String is ancName: b:irStructNameForClass(cls: bcls);
				if { ancName != '' && !out:has(key: ancName) } then {
					out:set(key: ancName, value: bcls);
				}
				collectAllAncestors(cur: bcls, clsMap: clsMap, vis: vis, out: out);
			}
		}
	}

	## Populates interface and secondary-base dispatch tables on [st] after all
	## primary vtables have been constructed.
	Function is buildItables(IrStruct is st, ClassInfo is cls, Map of ClassInfo is clsMap){
		if { b:bindings:isSysinternal(cls: cls) || st:vtableFns:length() == 0 } then { return; }
		local Map of Boolean is primarySet: Map();
		local ClassInfo is walk: cls;
		local Map of Boolean is pVis: Map();
		while { walk:name != '' } {
			local String is wk: b:fullClassKey(cls: walk);
			if { pVis:has(key: wk) } then {
				walk: ClassInfo(name: '', baseClass: '', members: []);
			} else {
				pVis:set(key: wk, value: true);
				primarySet:set(key: b:irStructNameForClass(cls: walk), value: true);
				walk: primaryBaseOf(cls: walk, clsMap: clsMap);
			}
		}
		local Map of ClassInfo is allAncs: Map();
		collectAllAncestors(cur: cls, clsMap: clsMap, vis: Map(), out: allAncs);
		local Array of String is ancNames: allAncs:keys();
		Sort:sortStrings(values: ancNames);
		range 0 ancNames:length() { (Int is ai)
			local String is ancName: ancNames:get(index: ai, default: '');
			if { ancName != '' } then {
				local IrStruct is ancSt: b:mod:findStruct(name: ancName);
				local Int is aLen: ancSt:vtableMethodNames:length();
				local Int is ifaceFieldCount: if({ ancSt:isInterface && ancSt:fieldNames:length() > 2 }, { ancSt:fieldNames:length() - 2 }, { 0 });
				local Boolean is needItable: (!primarySet:has(key: ancName) && aLen > 3) || (ancSt:isInterface && ifaceFieldCount > 0);
				if { ancSt:name != '' && needItable } then {
					local Boolean is matchesPrimary: st:vtableMethodNames:length() >= aLen && ifaceFieldCount == 0;
					local [String] is fns: [];
					fns:push(item: if({ st:vtableFns:length() > 0 }, { st:vtableFns:get(index: 0) }, { 'null' }));
					fns:push(item: if({ st:vtableFns:length() > 1 }, { st:vtableFns:get(index: 1) }, { 'null' }));
					fns:push(item: 'null');
					range 3 aLen { (Int is si)
						local String is mn: ancSt:vtableMethodNames:get(index: si);
						local Int is cSlot: st:vtableSlot(mname: mn);
						if { cSlot != si } then { matchesPrimary: false; }
						local String is fnSym: if({ cSlot >= 0 && cSlot < st:vtableFns:length() }, { st:vtableFns:get(index: cSlot) }, { 'null' });
						fns:push(item: fnSym);
					}
					range 0 ifaceFieldCount { (Int is fi)
						local String is fname: ancSt:fieldNames:get(index: fi + 2);
						local Int is cFieldIdx: st:fieldIndex(name: fname);
						if { cFieldIdx >= 2 } then {
							fns:push(item: "__field__:{{st:name}}:{{cFieldIdx}}");
						} else {
							fns:push(item: 'null');
						}
					}
					if { !matchesPrimary } then {
						st:addItable(ifaceName: ancName, fns: fns);
					}
				}
			}
		}
	}

	local Function of Boolean is reachInheritsFrom(String is sname, String is ancestor, Map of Boolean is visited){
		if { sname == ancestor } then { return true; }
		if { visited:has(key: sname) } then { return false; }
		visited:set(key: sname, value: true);
		local [String] is ps: parentsOf:get(key: sname, default: []);
		local Int is pi: 0;
		while { pi < ps:length() } {
			if { reachInheritsFrom(sname: ps:get(index: pi), ancestor: ancestor, visited: visited) } then {
				return true;
			}
			pi++;
		}
		return false;
	}

	local Function is enqueueReachKey(String is cmKey){
		if { !seenKeys:has(key: cmKey) } then {
			seenKeys:set(key: cmKey, value: true);
			queue:push(item: cmKey);
		}
	}

	local Function is markMethodUp(String is sname, String is mname, Map of Int is headByKey, Map of Boolean is vis){
		if { sname == '' || vis:has(key: sname) } then { return; }
		vis:set(key: sname, value: true);
		local String is k: "{{sname}}:{{mname}}";
		if { headByKey:has(key: k) } then {
			enqueueReachKey(cmKey: k);
		}
		local [String] is ps: parentsOf:get(key: sname, default: []);
		local Int is pi: 0;
		while { pi < ps:length() } {
			markMethodUp(sname: ps:get(index: pi), mname: mname, headByKey: headByKey, vis: vis);
			pi++;
		}
	}

	local Function is markMethodDownLive(
		String is sname,
		String is mname,
		Map of [String] is childrenOf,
		Map of Int is headByKey,
		Map of Boolean is vis
	){
		if { sname == '' || vis:has(key: sname) } then { return; }
		vis:set(key: sname, value: true);
		if { liveClasses:has(key: sname) } then {
			local String is k: "{{sname}}:{{mname}}";
			if { headByKey:has(key: k) } then {
				enqueueReachKey(cmKey: k);
			}
		}
		local [String] is cs: childrenOf:get(key: sname, default: []);
		local Int is ci: 0;
		while { ci < cs:length() } {
			markMethodDownLive(sname: cs:get(index: ci), mname: mname, childrenOf: childrenOf, headByKey: headByKey, vis: vis);
			ci++;
		}
	}

	local Function is enqueueStructMethodsFor(String is sname, [String] is ms){
		each ms { (String is mn)
			local String is k: "{{sname}}:{{mn}}";
			if { headByKey:has(key: k) } then {
				enqueueReachKey(cmKey: k);
			}
		}
	}

	local Function is enqueueInheritedCalledMethods(String is sname){
		local Boolean is sIsOmitted: classByStruct:has(key: sname)
			&& classByStruct:get(key: sname, default: ClassInfo:EMPTY):bodiesOmitted;
		local [String] is stack: [sname];
		local Map of Boolean is vis: Map();
		while { stack:length() > 0 } {
			local String is cur: stack:pop();
			if { !vis:has(key: cur) } then {
				vis:set(key: cur, value: true);
				enqueueStructMethodsFor(sname: sname, ms: calledOnStruct:get(key: cur, default: []));
				if { !sIsOmitted && cur != sname && omittedVirtualsOnStruct:has(key: cur) } then {
					enqueueStructMethodsFor(sname: sname, ms: omittedVirtualsOnStruct:get(key: cur, default: []));
				}
				local [String] is ps: parentsOf:get(key: cur, default: []);
				each ps { (String is p)
					if { !vis:has(key: p) } then { stack:push(item: p); }
				}
				local String is sb: b:specBaseMap:get(key: cur, default: '');
				if { sb != '' && !vis:has(key: sb) } then { stack:push(item: sb); }
			}
		}
		each calledAnyMethods:keys() { (String is am)
			local String is ak: "{{sname}}:{{am}}";
			if { headByKey:has(key: ak) } then {
				enqueueReachKey(cmKey: ak);
			}
		}
	}

	local Function is markLiveErrorHandlerKind(Member is m){
		if { m:kind != MemberKind:METHOD || m:name != ContractMethod:ERROR_HANDLER:value() || m:params:length() != 1 } then { return; }
		local Type is ep: m:params:get(index: 0):paramType;
		local String is kindName: '';
		if { ep:name == 'SpecError' && ep:isGeneric() && ep:params:length() > 0 } then {
			kindName: ep:params:get(index: 0):name;
		} else if { ep:name:startsWith(prefix: 'SpecError__') } then {
			kindName: ep:name:substring(start: 11, end: ep:name:length());
		}
		if { kindName == '' } then { return; }
		local String is kSn: resolveReachStruct(rawName: kindName);
		if { kSn == '' } then { return; }
		markClassLive(sname: kSn);
		each childrenOf:get(key: kSn, default: []) { (String is kSub)
			markClassLive(sname: kSub);
		}
	}

	local Function is markClassLive(String is sname){
		if { sname == '' || liveClasses:has(key: sname) || !knownStructs:has(key: sname) } then { return; }
		liveClasses:set(key: sname, value: true);
		seenKeys:set(key: "{{sname}}:__live__", value: true);
		if { omittedSliceByStruct:has(key: sname) } then {
			local String is osName: omittedSliceByStruct:get(key: sname, default: '');
			if { osName != '' && !loadedOmittedSlices:has(key: osName) } then {
				loadedOmittedSlices:set(key: osName, value: true);
				loadOmittedSliceCallees(sName: osName);
				local [String] is sibStructs: omittedStructsBySlice:get(key: osName, default: []);
				each sibStructs { (String is sibSn)
					markClassLive(sname: sibSn);
				}
			}
		}
		local [String] is ps: parentsOf:get(key: sname, default: []);
		each ps { (String is p)
			markClassLive(sname: p);
		}
		local [String] is life: [
			ContractMethod:INIT:value(),
			ContractMethod:DESTROY:value(),
			ContractMethod:VISIT_ARC:value(),
			ContractMethod:TO_STRING:value(),
			ContractMethod:ERROR_HANDLER:value(),
			ContractMethod:RESOLVE_HELD:value()
		];
		each life { (String is lm)
			local String is lk: "{{sname}}:{{lm}}";
			if { headByKey:has(key: lk) } then {
				enqueueReachKey(cmKey: lk);
			}
		}
		enqueueInheritedCalledMethods(sname: sname);
		if { b:specBaseMap:get(key: sname, default: '') == 'Result' } then {
			local String is okSn: resolveReachStruct(rawName: "{{sname}}_Ok");
			if { okSn != '' } then { markClassLive(sname: okSn); }
			local String is errSn: resolveReachStruct(rawName: "{{sname}}_Err");
			if { errSn != '' } then { markClassLive(sname: errSn); }
		}
		if { classByStruct:has(key: sname) } then {
			local ClassInfo is prevClsInfo: b:currentClassInfo;
			local ClassInfo is cls: classByStruct:get(key: sname, default: ClassInfo(name: '', baseClass: '', members: []));
			b:currentClassInfo: cls;
			local Boolean is hasHeld: false;
			each cls:members { (Member is m)
				local Boolean is isHeldField: m:kind == MemberKind:FIELD && m:hasModifier(kw: Keyword:HELD);
				local Boolean is isResHeld: m:kind == MemberKind:METHOD && m:name == ContractMethod:RESOLVE_HELD:value();
				if { isHeldField || isResHeld } then { hasHeld: true; }
				if { m:kind == MemberKind:FIELD && m:memberType:isQueue() } then {
					markAllPublicClassMethods(sname: 'SyncQueue');
				}
				if { m:kind == MemberKind:FIELD && m:memberType:isLocked() } then {
					markAllPublicClassMethods(sname: 'Locked');
				}
				if { m:kind == MemberKind:FIELD && m:hasInit && m:name != 'using' && m:name != 'namespace' && m:name != 'castable' } then {
					collectRefsInExpr(expr: m:initExpr, curSname: sname);
				}
				if { m:kind == MemberKind:FIELD && m:hasModifier(kw: Keyword:MERGE) && m:name != 'using' } then {
					local String is mSn: resolveReachSemStruct(st: SemTypes:fromAstType(t: m:memberType));
					if { mSn != '' } then {
						markClassMethodHierarchy(sname: mSn, mname: 'merge');
					}
				}
				markLiveErrorHandlerKind(m: m);
			}
			if { hasHeld } then {
				markClassMethodHierarchy(sname: 'Map', mname: 'init');
				markClassMethodHierarchy(sname: 'Map', mname: 'has');
				markClassMethodHierarchy(sname: 'Map', mname: 'get');
				markClassMethodHierarchy(sname: 'Map', mname: 'set');
			}
			b:currentClassInfo: prevClsInfo;
		}
	}

	local Function is markClassMethodHierarchy(String is sname, String is mname){
		if { mname == '' } then { return; }
		if { sname != '' } then {
			local String is pairKey: "{{sname}}:{{mname}}";
			local Boolean is already: calledOnStructSet:has(key: pairKey);
			if { already && liveClasses:has(key: sname) } then { return; }
			if { !already } then {
				calledOnStructSet:set(key: pairKey, value: true);
				local [String] is ms: calledOnStruct:get(key: sname, default: []);
				ms:push(item: mname);
				calledOnStruct:set(key: sname, value: ms);
			}
			markClassLive(sname: sname);
			markMethodUp(sname: sname, mname: mname, headByKey: headByKey, vis: Map());
			markMethodDownLive(sname: sname, mname: mname, childrenOf: childrenOf, headByKey: headByKey, vis: Map());
			return;
		}
		calledAnyMethods:set(key: mname, value: true);
		local [String] is owners: ownersByName:get(key: mname, default: []);
		local Int is oi: 0;
		while { oi < owners:length() } {
			local String is own: owners:get(index: oi);
			if { liveClasses:has(key: own) } then {
				enqueueReachKey(cmKey: "{{own}}:{{mname}}");
			}
			oi++;
		}
	}

	local Function of String is resolveReachStruct(String is rawName){
		if { rawName == '' || rawName == 'Any' || rawName == 'Void' } then { return ''; }
		local String is sn: b:cStructName(qname: rawName);
		if { knownStructs:has(key: sn) } then { return sn; }
		if { b:clsQNameMap:has(key: rawName) } then {
			local String is qn: b:cStructName(qname: b:clsQNameMap:get(key: rawName, default: ''));
			if { knownStructs:has(key: qn) } then { return qn; }
		}
		return '';
	}

	local Function of String is resolveReachSemStruct(SemType is st){
		if { st:isEmpty() || st:isAny() } then { return ''; }
		local String is mSn: '';
		match st when [
			SemType:ArrayOf: local Function(SemType is elem){
				mSn: resolveReachStruct(rawName: "Array__{{elem:baseName()}}");
			},
			SemType:ListOf: local Function(SemType is elem){
				mSn: resolveReachStruct(rawName: "List__{{elem:baseName()}}");
			},
			SemType:MapOf: local Function(SemType is k, SemType is v){
				mSn: resolveReachStruct(rawName: "Map__{{k:baseName()}}__{{v:baseName()}}");
			},
			SemType:Named: local Function([String] is _path, [SemType] is ps){
				if { ps:length() > 0 } then {
					local Array of String is parts: Array([st:baseName()]);
					each ps { (SemType is p)
						parts:add(item: p:baseName());
					}
					mSn: resolveReachStruct(rawName: parts:join(separator: '__'));
				}
			},
			SemType:ReadOnlyOf: local Function(SemType is inner){
				mSn: resolveReachSemStruct(st: inner);
			},
			SemType:QueueOf: local Function(SemType is _elem){
				mSn: resolveReachStruct(rawName: 'SyncQueue');
			},
			SemType:LockedOf: local Function(SemType is _inner){
				mSn: resolveReachStruct(rawName: 'Locked');
			}
		] default {}
		if { mSn != '' } then { return mSn; }
		return resolveReachStruct(rawName: st:baseName());
	}

	local Function is collectRefsInExpr(Expression is expr, String is curSname){
		if { expr:implicitCtorType != '' } then {
			local String is icSn: resolveReachStruct(rawName: expr:implicitCtorType);
			if { icSn != '' } then {
				markClassMethodHierarchy(sname: icSn, mname: 'init');
			}
		}
		if { expr:methodRefName != '' } then {
			local String is mrSn: resolveReachStruct(rawName: expr:methodRefOwner);
			if { mrSn != '' } then {
				markClassMethodHierarchy(sname: mrSn, mname: expr:methodRefName);
			}
		}
		match expr when [
			Expression:Ident: local Function(String is name){
				if { name != '' && name != ':' } then {
					local String is sn: resolveReachStruct(rawName: name);
					if { sn != '' } then {
						markClassMethodHierarchy(sname: sn, mname: 'init');
					}
					if { curSname != '' } then {
						markClassMethodHierarchy(sname: curSname, mname: name);
					}
				}
			},
			Expression:Path: local Function([String] is segments){
				if { segments:length() >= 2 } then {
					local String is lastSeg: segments:get(index: segments:length() - 1);
					local String is prevSeg: segments:get(index: segments:length() - 2);
					local String is recvSn: resolveReachStruct(rawName: prevSeg);
					if { recvSn == '' && segments:length() >= 3 } then {
						local Array of String is qParts: Array();
						range 0 (segments:length() - 1) { (Int is qi)
							qParts:add(item: segments:get(index: qi));
						}
						recvSn: resolveReachStruct(rawName: qParts:join(separator: ':'));
					}
					markClassMethodHierarchy(sname: recvSn, mname: lastSeg);
					local String is varSn: resolveReachStruct(rawName: "{{prevSeg}}_{{lastSeg}}");
					if { varSn != '' } then { markClassLive(sname: varSn); }
					if { recvSn != '' && recvSn != prevSeg } then {
						local String is varSn2: resolveReachStruct(rawName: "{{recvSn}}_{{lastSeg}}");
						if { varSn2 != '' } then { markClassLive(sname: varSn2); }
					}
					if { !expr:semType:isEmpty() && !expr:semType:isAny() } then {
						local String is semSn: resolveReachSemStruct(st: expr:semType);
						if { semSn != '' } then { markClassLive(sname: semSn); }
					}
				}
			},
			Expression:FieldAccess: local Function(Expression is target, String is fieldName){
				local String is tSn: resolveReachSemStruct(st: target:semType);
				markClassMethodHierarchy(sname: tSn, mname: fieldName);
				collectRefsInExpr(expr: target, curSname: curSname);
			},
			Expression:Call: local Function(CallData is call){
				local String is recvSn: '';
				if { call:bareProvider != '' } then {
					recvSn: resolveReachStruct(rawName: call:bareProvider);
				} else {
					if { call:isBareCall } then {
						recvSn: curSname;
					} else {
						match call:target when [
							Expression:Ident: local Function(String is tname){
								if { tname == ':' } then {
									recvSn: curSname;
								} else {
									recvSn: resolveReachStruct(rawName: tname);
								}
							}
						] default {}
						if { recvSn == '' && !call:target:semType:isEmpty() && !call:target:semType:isAny() } then {
							recvSn: resolveReachSemStruct(st: call:target:semType);
						}
					}
				}
				if { call:name != '' } then {
					markClassMethodHierarchy(sname: recvSn, mname: call:name);
					if { recvSn != '' } then {
						local String is cvSn: resolveReachStruct(rawName: "{{recvSn}}_{{call:name}}");
						if { cvSn != '' } then { markClassLive(sname: cvSn); }
					}
					if { !expr:semType:isEmpty() && !expr:semType:isAny() } then {
						local String is retSn: resolveReachSemStruct(st: expr:semType);
						if { retSn != '' } then {
							markClassLive(sname: retSn);
							local String is rvSn: resolveReachStruct(rawName: "{{retSn}}_{{call:name}}");
							if { rvSn != '' } then { markClassLive(sname: rvSn); }
						}
					}
					if { call:name == 'toHex' || call:name == 'toBin' || call:name == 'toOct' || call:name == 'toBase' } then {
						markClassMethodHierarchy(sname: 'Str', mname: 'intToBase');
					}
					if { call:name == 'toString' && call:target:semType:isScalarPrimitive() } then {
						markClassMethodHierarchy(sname: 'Str', mname: 'intToString');
					}
					if { recvSn == 'SyncQueue' || call:target:semType:isQueue() } then {
						markAllPublicClassMethods(sname: 'SyncQueue');
					}
					if { recvSn == 'Locked' || call:target:semType:isLocked() } then {
						markAllPublicClassMethods(sname: 'Locked');
					}
				} else {
					if { recvSn != '' } then {
						markClassMethodHierarchy(sname: recvSn, mname: 'init');
						if { recvSn == 'SyncQueue' } then {
							markAllPublicClassMethods(sname: 'SyncQueue');
						}
						if { recvSn == 'Locked' } then {
							markAllPublicClassMethods(sname: 'Locked');
						}
					}
				}
				collectRefsInExpr(expr: call:target, curSname: curSname);
				times call:args:length() { (Int is ai)
					collectRefsInExpr(expr: call:args:get(index: ai):value, curSname: curSname);
				}
			},
			Expression:ArrayLit: local Function([Expression] is items){
				local SemType is alSem: expr:getSemType();
				local String is alSn: resolveReachSemStruct(st: alSem);
				if { b:isListSem(st: alSem) } then {
					markClassMethodHierarchy(sname: 'List', mname: 'init');
					markClassMethodHierarchy(sname: 'List', mname: 'push');
					if { alSn != '' } then {
						markClassMethodHierarchy(sname: alSn, mname: 'init');
						markClassMethodHierarchy(sname: alSn, mname: 'push');
					}
				} else {
					markClassMethodHierarchy(sname: 'Array', mname: 'init');
					markClassMethodHierarchy(sname: 'Array', mname: 'add');
					if { alSn != '' } then {
						markClassMethodHierarchy(sname: alSn, mname: 'init');
						markClassMethodHierarchy(sname: alSn, mname: 'add');
					}
				}
				times items:length() { (Int is ii)
					collectRefsInExpr(expr: items:get(index: ii), curSname: curSname);
				}
			},
			Expression:MapLit: local Function([Expression] is keys, [Expression] is values){
				if { expr:semType:isTable() } then {
					markClassMethodHierarchy(sname: 'Table', mname: 'init');
					markClassMethodHierarchy(sname: 'Table', mname: 'set');
					markClassMethodHierarchy(sname: 'Table', mname: 'setEntry');
				} else {
					markClassMethodHierarchy(sname: 'Map', mname: 'init');
					markClassMethodHierarchy(sname: 'Map', mname: 'set');
					markClassMethodHierarchy(sname: 'Map', mname: 'setEntry');
				}
				local String is mlSn: resolveReachSemStruct(st: expr:semType);
				if { mlSn != '' } then {
					markClassMethodHierarchy(sname: mlSn, mname: 'init');
					markClassMethodHierarchy(sname: mlSn, mname: 'set');
					markClassMethodHierarchy(sname: mlSn, mname: 'setEntry');
				}
				times keys:length() { (Int is ki)
					collectRefsInExpr(expr: keys:get(index: ki), curSname: curSname);
				}
				times values:length() { (Int is vi)
					collectRefsInExpr(expr: values:get(index: vi), curSname: curSname);
				}
			},
			Expression:Cast: local Function(Expression is inner, String is target, [Expression] is args){
				local SemType is inSem: inner:getSemType();
				if { (target == 'String' || target == 'Str') && !b:isSubtypeByName(sub: inSem:baseName(), base: target) } then {
					markClassMethodHierarchy(sname: 'Str', mname: 'intToString');
				} else if { target == 'Hex' || target == 'Bin' || target == 'Oct' } then {
					if { b:irTypeForSem(st: inSem) == IrType:Ptr } then {
						markClassMethodHierarchy(sname: 'Str', mname: 'parseInt');
					} else {
						markClassMethodHierarchy(sname: 'Str', mname: 'intToBase');
					}
				} else if { b:isIntIrType(ty: b:irTypeFor(specType: target)) && b:hasCastableEntry(st: inSem, targetName: 'Int') } then {
					markClassMethodHierarchy(sname: 'Str', mname: 'parseInt');
				} else if {
					(b:irTypeFor(specType: target) == IrType:F64 || b:irTypeFor(specType: target) == IrType:F32)
					&& b:hasCastableEntry(st: inSem, targetName: 'Float')
				} then {
					markClassMethodHierarchy(sname: 'Str', mname: 'parseFloat');
				}
				collectRefsInExpr(expr: inner, curSname: curSname);
				times args:length() { (Int is ai)
					collectRefsInExpr(expr: args:get(index: ai), curSname: curSname);
				}
			},
			Expression:Index: local Function(Expression is target, Expression is index){
				local SemType is tSem: target:getSemType();
				local String is tType: tSem:baseName();
				if { tSem:isMap() || b:isMapRecvType(specType: tType) } then {
					markClassMethodHierarchy(sname: 'Map', mname: 'get');
					markClassMethodHierarchy(sname: 'Map', mname: 'getChecked');
					markClassMethodHierarchy(sname: 'Map', mname: 'setEntry');
				} else if { tSem:isTable() || b:isTableRecvType(specType: tType) } then {
					markClassMethodHierarchy(sname: 'Table', mname: 'get');
					markClassMethodHierarchy(sname: 'Table', mname: 'getChecked');
					markClassMethodHierarchy(sname: 'Table', mname: 'setEntry');
				} else if { b:isListSem(st: tSem) } then {
					markClassMethodHierarchy(sname: 'List', mname: 'get');
					markClassMethodHierarchy(sname: 'List', mname: 'set');
				} else {
					markClassMethodHierarchy(sname: 'Array', mname: 'get');
					markClassMethodHierarchy(sname: 'Array', mname: 'set');
				}
				collectRefsInExpr(expr: target, curSname: curSname);
				collectRefsInExpr(expr: index, curSname: curSname);
			},
			Expression:Binary: local Function(String is op, Expression is left, Expression is right){
				local SemType is lSem: left:getSemType();
				local SemType is rSem: right:getSemType();
				if { op == '.' } then {
					markClassMethodHierarchy(sname: 'String', mname: 'concat');
					if { !b:isSubtypeByName(sub: lSem:baseName(), base: 'Str') || !b:isSubtypeByName(sub: rSem:baseName(), base: 'Str') } then {
						markClassMethodHierarchy(sname: 'Str', mname: 'intToString');
					}
				} else if { op == '==' || op == '!=' } then {
					if { b:implementsCoreInterface(st: lSem, ifaceName: 'Equatable') } then {
						markClassMethodHierarchy(sname: lSem:baseName(), mname: 'isEqual');
					} else if { b:implementsCoreInterface(st: rSem, ifaceName: 'Equatable') } then {
						markClassMethodHierarchy(sname: rSem:baseName(), mname: 'isEqual');
					}
				} else if { op == '<' || op == '<=' || op == '>' || op == '>=' } then {
					if { b:implementsCoreInterface(st: lSem, ifaceName: 'Comparable') } then {
						markClassMethodHierarchy(sname: lSem:baseName(), mname: 'compareTo');
					} else if { b:implementsCoreInterface(st: rSem, ifaceName: 'Comparable') } then {
						markClassMethodHierarchy(sname: rSem:baseName(), mname: 'compareTo');
					}
				}
				collectRefsInExpr(expr: left, curSname: curSname);
				collectRefsInExpr(expr: right, curSname: curSname);
			},
			Expression:Unary: local Function(String is op, Expression is operand){
				collectRefsInExpr(expr: operand, curSname: curSname);
			},
			Expression:AnonFn: local Function(Type is returnType, [Parameter] is params, [Statement] is body){
				times params:length() { (Int is pi)
					local Parameter is p: params:get(index: pi);
					if { p:hasDefault } then {
						collectRefsInExpr(expr: p:defaultExpr, curSname: curSname);
					}
				}
				collectRefsInStmts(stmts: body, curSname: curSname);
			},
			Expression:AnonClass: local Function(ClassInfo is anonCls, [NamedArg] is inputArgs){
				times inputArgs:length() { (Int is ai)
					collectRefsInExpr(expr: inputArgs:get(index: ai):value, curSname: curSname);
				}
				local String is anonSn: b:irStructNameForClass(cls: anonCls);
				markClassMethodHierarchy(sname: anonSn, mname: 'init');
				markClassMethodHierarchy(sname: anonSn, mname: 'destroy');
				times anonCls:members:length() { (Int is mi)
					local Member is am: anonCls:members:get(index: mi);
					if { am:kind == MemberKind:METHOD } then {
						markClassMethodHierarchy(sname: anonSn, mname: am:name);
					}
				}
			},
			Expression:UsingAs: local Function(String is className, [NamedArg] is args){
				local String is sn: resolveReachStruct(rawName: className);
				if { sn != '' } then {
					markClassMethodHierarchy(sname: sn, mname: 'init');
				}
				times args:length() { (Int is ai)
					collectRefsInExpr(expr: args:get(index: ai):value, curSname: curSname);
				}
			}
		] default {}
	}

	local Function is collectRefsInStmts([Statement] is stmts, String is curSname){
		local Int is si: 0;
		while { si < stmts:length() } {
			match stmts:get(index: si) when [
				Statement:VarDecl: local Function([String] is modifiers, Type is varType, String is varName, Expression is initExpr, Boolean is hasInit){
					if { varType:isQueue() } then {
						markAllPublicClassMethods(sname: 'SyncQueue');
					} else if { varType:isLocked() } then {
						markAllPublicClassMethods(sname: 'Locked');
					} else if { !hasInit } then {
						local String is vtSn: resolveReachStruct(rawName: varType:name);
						if { vtSn != '' } then {
							markClassLive(sname: vtSn);
						}
					}
					if { hasInit } then {
						collectRefsInExpr(expr: initExpr, curSname: curSname);
					}
				},
				Statement:Assign: local Function(Expression is assignTarget, Expression is assignValue){
					collectRefsInExpr(expr: assignTarget, curSname: curSname);
					collectRefsInExpr(expr: assignValue, curSname: curSname);
				},
				Statement:Return: local Function(Expression is returnExpr, Boolean is hasReturnExpr){
					if { hasReturnExpr } then {
						collectRefsInExpr(expr: returnExpr, curSname: curSname);
					}
				},
				Statement:Expr: local Function(Expression is exprStmt){
					collectRefsInExpr(expr: exprStmt, curSname: curSname);
				},
				Statement:Forward: local Function([NamedArg] is forwardArgs){
					times forwardArgs:length() { (Int is fi)
						collectRefsInExpr(expr: forwardArgs:get(index: fi):value, curSname: curSname);
					}
				}
			] default {}
			si++;
		}
	}

	local Function is markAllPublicClassMethods(String is sname){
		if { !classByStruct:has(key: sname) } then { return; }
		local ClassInfo is cls: classByStruct:get(key: sname, default: ClassInfo(name: '', baseClass: '', members: []));
		times cls:members:length() { (Int is mi)
			local Member is m: cls:members:get(index: mi);
			if { m:kind == MemberKind:METHOD && !m:hasModifier(kw: Keyword:LOCAL) } then {
				markClassMethodHierarchy(sname: sname, mname: m:name);
			}
		}
	}

	local Function is resetReachState(){
		knownStructs: Map();
		parentsOf: Map();
		childrenOf: Map();
		headByKey: Map();
		ownersByName: Map();
		seenKeys: Map();
		liveClasses: Map();
		classByStruct: Map();
		calledAnyMethods: Map();
		calledOnStruct: Map();
		calledOnStructSet: Map();
		omittedVirtualsOnStruct: Map();
		omittedVirtualsSet: Map();
		seenExtSyms: Map();
		queue: [];
	}

	Function of Map of Boolean is computeReachableMethods([ClassInfo] is allClasses, Map of ClassInfo is clsMap, String is entryClass){
		resetReachState();
		local [Member] is allMethods: [];
		local [String] is allMethodOwners: [];
		local [Int] is nextSameKey: [];

		local Int is ci: 0;
		while { ci < allClasses:length() } {
			local ClassInfo is cls: allClasses:get(index: ci);
			local String is sname: b:irStructNameForClass(cls: cls);
			knownStructs:set(key: sname, value: true);
			classByStruct:set(key: sname, value: cls);
			ci++;
		}

		ci: 0;
		while { ci < allClasses:length() } {
			local ClassInfo is cls: allClasses:get(index: ci);
			local String is sname: b:irStructNameForClass(cls: cls);
			local [String] is ps: [];
			times cls:baseClasses:length() { (Int is bi)
				local ClassInfo is bcls: resolveBaseClass(cls: cls, bname: cls:baseClasses:get(index: bi), clsMap: clsMap);
				local String is bsname: b:irStructNameForClass(cls: bcls);
				if { bsname != sname && knownStructs:has(key: bsname) } then {
					ps:push(item: bsname);
					local [String] is chs: childrenOf:get(key: bsname, default: []);
					chs:push(item: sname);
					childrenOf:set(key: bsname, value: chs);
				}
			}
			local String is sb: b:specBaseMap:get(key: sname, default: '');
			if { sb != '' && sb != sname && knownStructs:has(key: sb) } then {
				local [String] is sbChs: childrenOf:get(key: sb, default: []);
				sbChs:push(item: sname);
				childrenOf:set(key: sb, value: sbChs);
			}
			parentsOf:set(key: sname, value: ps);
			ci++;
		}

		ci: 0;
		while { ci < allClasses:length() } {
			local ClassInfo is cls: allClasses:get(index: ci);
			local String is sname: b:irStructNameForClass(cls: cls);
			local Int is mi: 0;
			while { mi < cls:members:length() } {
				local Member is m: cls:members:get(index: mi);
				if { m:kind == MemberKind:METHOD } then {
					local String is cmKey: "{{sname}}:{{m:name}}";
					local Int is idx: allMethods:length();
					allMethods:push(item: m);
					allMethodOwners:push(item: sname);
					local Int is prevHead: headByKey:get(key: cmKey, default: -1);
					nextSameKey:push(item: prevHead);
					headByKey:set(key: cmKey, value: idx);
					if { prevHead < 0 } then {
						local [String] is ow: ownersByName:get(key: m:name, default: []);
						ow:push(item: sname);
						ownersByName:set(key: m:name, value: ow);
					}
				}
				mi++;
			}
			ci++;
		}

		seedReachableRoots(allClasses: allClasses, entryClass: entryClass);

		local Int is qHead: 0;
		local Boolean is introExpanded: false;
		local Boolean is instExpanded: false;
		while { qHead < queue:length() } {
			local String is curKey: queue:get(index: qHead);
			qHead++;
			local Int is mIdx: headByKey:get(key: curKey, default: -1);
			while { mIdx >= 0 } {
				local Member is mm: allMethods:get(index: mIdx);
				local String is ownerSn: allMethodOwners:get(index: mIdx);
				local ClassInfo is prevMethodCls: b:currentClassInfo;
				if { classByStruct:has(key: ownerSn) } then {
					b:currentClassInfo: classByStruct:get(key: ownerSn, default: prevMethodCls);
				}
				times mm:params:length() { (Int is pi)
					local Parameter is p: mm:params:get(index: pi);
					if { p:hasDefault } then {
						collectRefsInExpr(expr: p:defaultExpr, curSname: ownerSn);
					}
				}
				collectRefsInStmts(stmts: mm:body, curSname: ownerSn);
				b:currentClassInfo: prevMethodCls;
				mIdx: nextSameKey:get(index: mIdx);
			}
			# Structural reflection contract: if Introspection:instantiate/instantiateSubclasses
			# is reachable, any non-sysinternal class may be constructed dynamically.
			if { !instExpanded && qHead == queue:length() && (seenKeys:has(key: 'Introspection:instantiate') || seenKeys:has(key: 'Introspection:instantiateSubclasses')) } then {
				instExpanded: true;
				expandInstantiateReachable(allClasses: allClasses);
			}
			# Structural reflection contract: if Introspection:invokeVoid is reachable,
			# any non-local zero-parameter Void (or zero-arg Function) method may be invoked dynamically.
			if { !introExpanded && qHead == queue:length() && seenKeys:has(key: 'Introspection:invokeVoid') } then {
				introExpanded: true;
				expandIntrospectionReachable(allClasses: allClasses);
			}
		}

		return seenKeys;
	}

	local Function is seedExternalCalleeSymbol(String is sym){
		if { seenExtSyms:has(key: sym) } then { return; }
		seenExtSyms:set(key: sym, value: true);
		local Int is bestSplit: -1;
		local Int is n: sym:length();
		local Int is scan: n - 1;
		while { scan > 0 && bestSplit < 0 } {
			if { sym:byteAt(index: scan) == 95 } then {
				if { knownStructs:has(key: sym:substring(start: 0, end: scan)) } then {
					bestSplit: scan;
				}
			}
			scan--;
		}
		if { bestSplit <= 0 || bestSplit + 1 >= n } then { return; }
		local String is ownerSn: sym:substring(start: 0, end: bestSplit);
		local String is mname: sym:substring(start: bestSplit + 1, end: n);
		if { mname:startsWith(prefix: '__') } then {
			markClassLive(sname: ownerSn);
			return;
		}
		if { !headByKey:has(key: "{{ownerSn}}:{{mname}}") } then {
			local Int is lastUs: -1;
			local Int is ui: mname:length() - 1;
			while { ui >= 0 && lastUs < 0 } {
				if { mname:byteAt(index: ui) == 95 } then { lastUs: ui; }
				ui--;
			}
			if { lastUs > 0 && lastUs + 1 < mname:length() } then {
				local Boolean is allDigits: true;
				range lastUs + 1 mname:length() { (Int is di)
					local Int is db: mname:byteAt(index: di);
					if { db < 48 || db > 57 } then { allDigits: false; }
				}
				if { allDigits } then {
					mname: mname:substring(start: 0, end: lastUs);
				}
			}
		}
		markClassLive(sname: ownerSn);
		markClassMethodHierarchy(sname: ownerSn, mname: mname);
	}

	local Function is markNonOmittedDownLive(String is sname, String is mname, Map of Boolean is vis){
		if { !childrenOf:has(key: sname) } then { return; }
		local [String] is chs: childrenOf:get(key: sname, default: []);
		each chs { (String is ch)
			if { !vis:has(key: ch) } then {
				vis:set(key: ch, value: true);
				local ClassInfo is chCls: classByStruct:get(key: ch, default: ClassInfo:EMPTY);
				if { !chCls:bodiesOmitted && liveClasses:has(key: ch) && headByKey:has(key: "{{ch}}:{{mname}}") } then {
					enqueueReachKey(cmKey: "{{ch}}:{{mname}}");
				}
				markNonOmittedDownLive(sname: ch, mname: mname, vis: vis);
			}
		}
	}

	local Function is seedOmittedStructVirtuals(String is osn){
		if { !classByStruct:has(key: osn) || !childrenOf:has(key: osn) } then { return; }
		local ClassInfo is ocls: classByStruct:get(key: osn, default: ClassInfo:EMPTY);
		local [String] is ms: omittedVirtualsOnStruct:get(key: osn, default: []);
		local Boolean is msChanged: false;
		each ocls:members { (Member is om)
			if { om:kind == MemberKind:METHOD && !om:hasModifier(kw: Keyword:LOCAL) } then {
				local String is vKey: "{{osn}}:{{om:name}}";
				if { !omittedVirtualsSet:has(key: vKey) } then {
					omittedVirtualsSet:set(key: vKey, value: true);
					ms:push(item: om:name);
					msChanged: true;
					markNonOmittedDownLive(sname: osn, mname: om:name, vis: Map());
				}
			}
		}
		if { msChanged } then {
			omittedVirtualsOnStruct:set(key: osn, value: ms);
		}
	}

	local Function is walkOmittedSpecDeps([String] is initialDeps){
		if { initialDeps:length() == 0 } then { return; }
		local [String] is work: [];
		each initialDeps { (String is sd0) work:push(item: sd0); }
		local String is irDir: PackageCacheKey():irCacheDir();
		local IrBinaryCodec is bc: ();
		local Int is wi: 0;
		while { wi < work:length() } {
			local SpecDepRecord is rec: SpecDepRecord:decode(raw: work:get(index: wi));
			wi++;
			local String is depId: rec:depId();
			if { rec:valid && !visitedSpecDeps:has(key: depId) } then {
				visitedSpecDeps:set(key: depId, value: true);
				local Boolean is alreadyLoaded: loadedOmittedSlices:has(key: rec:depName)
					&& b:precomputedLibKeys:get(key: rec:depName, default: '') == rec:depKey;
				if { !alreadyLoaded } then {
					local LibMetaSummary is sum: b:loadSpecDepMeta(
						depName: rec:depName, depKey: rec:depKey, irDir: irDir, bc: bc
					);
					if { sum:shardCount >= 1 } then {
						each sum:extCallees { (String is sym)
							seedExternalCalleeSymbol(sym: sym);
						}
						each sum:specDeps { (String is nextSd)
							work:push(item: nextSd);
						}
					}
				}
			}
		}
	}

	local Function of Boolean is loadOmittedSliceCallees(String is sName){
		if { !b:preloadedMetaBySlice:has(key: sName) } then { return false; }
		local LibMetaSummary is sum: b:preloadedMetaBySlice:get(key: sName, default: LibMetaSummary());
		if { sum:shardCount < 1 } then { return false; }
		local String is sKey: b:precomputedLibKeys:get(key: sName, default: '');
		if { sKey != '' } then {
			visitedSpecDeps:set(key: "{{sName}}_{{sKey}}", value: true);
		}
		each sum:extCallees { (String is sym)
			seedExternalCalleeSymbol(sym: sym);
		}
		walkOmittedSpecDeps(initialDeps: sum:specDeps);
		# Cached library methods may virtually dispatch to non-local methods on
		# their own classes implemented by downstream non-omitted subclasses
		# (e.g. Partial/Interface hooks like OsDispatch:linux/macos/windows).
		# Never enqueue bodiesOmitted classes themselves (they live in .a slices).
		if { omittedStructsBySlice:has(key: sName) } then {
			local [String] is sliceStructs: omittedStructsBySlice:get(key: sName, default: []);
			each sliceStructs { (String is osn)
				seedOmittedStructVirtuals(osn: osn);
			}
		}
		return true;
	}

	local Function of Boolean is registerOmittedSliceMap([ClassInfo] is allClasses){
		omittedSliceByStruct: Map();
		omittedStructsBySlice: Map();
		loadedOmittedSlices: Map();
		visitedSpecDeps: Map();
		local Boolean is allPresent: true;
		each allClasses { (ClassInfo is oc)
			if { oc:bodiesOmitted && !oc:isAnonymous && !LibCachePolicy:isNoEmitBuiltin(cls: oc) } then {
				local String is sName: '';
				if { oc:outerName != '' && b:specBaseMap:has(key: oc:outerName) } then {
					local String is oNs: oc:namespaceJoined();
					local String is oFull: if({ oNs != '' }, { "{{oNs}}:{{oc:outerName}}" }, { oc:outerName });
					sName: "cls_spec_{{LibCachePolicy:sanitizeKey(raw: oFull)}}";
				} else if { oc:isSpecializedGeneric } then {
					sName: LibCachePolicy:specSliceNameForClass(cls: oc);
				} else {
					sName: LibCachePolicy:sliceNameForClass(cls: oc);
				}
				local String is sn: b:irStructNameForClass(cls: oc);
				if { sn != '' } then {
					omittedSliceByStruct:set(key: sn, value: sName);
					if { !omittedStructsBySlice:has(key: sName) } then {
						omittedStructsBySlice:set(key: sName, value: []);
					}
					omittedStructsBySlice:get(key: sName, default: []):push(item: sn);
				}
				if { !b:preloadedMetaBySlice:has(key: sName) } then { allPresent: false; }
			}
		}
		return allPresent;
	}

	local Function is seedReachableRoots([ClassInfo] is allClasses, String is entryClass){
		local Boolean is hasOmittedLib: false;
		each allClasses { (ClassInfo is oc)
			if { oc:bodiesOmitted } then { hasOmittedLib: true; }
		}
		local Boolean is fallbackOmitted: false;
		if { hasOmittedLib } then {
			fallbackOmitted: !registerOmittedSliceMap(allClasses: allClasses);
		} else {
			omittedSliceByStruct: Map();
			loadedOmittedSlices: Map();
			visitedSpecDeps: Map();
		}
		local Int is ci: 0;
		while { ci < allClasses:length() } {
			local ClassInfo is cls: allClasses:get(index: ci);
			local String is sname: b:irStructNameForClass(cls: cls);
			local Boolean is isSysCls: b:bindings:isSysinternal(cls: cls);
			local Boolean is isColdLibCls: b:useLibCache && !cls:bodiesOmitted && !cls:isSpecializedGeneric && b:libTierForClass(cls: cls) >= 0;
			local Boolean is keepForOmitted: fallbackOmitted && !cls:bodiesOmitted && !cls:isSpecializedGeneric && !cls:isAnonymous && cls:typeParams:length() == 0;
			if { isSysCls || entryClass == '' || isColdLibCls || keepForOmitted } then {
				markClassLive(sname: sname);
				each cls:members { (Member is m)
					if { m:kind == MemberKind:METHOD } then {
						if { isSysCls || entryClass == '' || isColdLibCls || !m:hasModifier(kw: Keyword:LOCAL) } then {
							enqueueReachKey(cmKey: "{{sname}}:{{m:name}}");
						}
						if { (isColdLibCls || keepForOmitted) && !m:hasModifier(kw: Keyword:LOCAL) } then {
							markClassMethodHierarchy(sname: sname, mname: m:name);
						}
					}
				}
			}
			ci++;
		}
		if { entryClass != '' } then {
			local String is entrySn: resolveReachStruct(rawName: entryClass);
			if { entrySn != '' } then {
				markClassMethodHierarchy(sname: entrySn, mname: 'init');
			}
			markClassMethodHierarchy(sname: 'CliArgs', mname: 'fromGlobals');
			markClassMethodHierarchy(sname: 'Class', mname: 'SpecErrorHandler');
			markClassMethodHierarchy(sname: 'Class', mname: 'raiseError');
			markClassMethodHierarchy(sname: 'SpecError', mname: 'init');
			markClassMethodHierarchy(sname: 'SourceLocation', mname: 'init');
			markClassMethodHierarchy(sname: 'StackFrame', mname: 'init');
			markClassMethodHierarchy(sname: 'String', mname: 'concat');
			markClassMethodHierarchy(sname: 'Str', mname: 'stringEquals');
			markClassMethodHierarchy(sname: 'Str', mname: 'intToString');
		}
	}

	local Function is expandInstantiateReachable([ClassInfo] is allClasses){
		each allClasses { (ClassInfo is rcls)
			if { !b:bindings:isSysinternal(cls: rcls) } then {
				markClassLive(sname: b:irStructNameForClass(cls: rcls));
			}
		}
	}

	local Function is expandIntrospectionReachable([ClassInfo] is allClasses){
		local Int is rci: 0;
		while { rci < allClasses:length() } {
			local ClassInfo is rcls: allClasses:get(index: rci);
			local String is rsname: b:irStructNameForClass(cls: rcls);
			local Int is rmi: 0;
			while { rmi < rcls:members:length() } {
				local Member is rm: rcls:members:get(index: rmi);
				local Boolean is isVoidOrFn: rm:memberType:name == 'Void' || (rm:memberType:name == 'Function' && rm:memberType:params:length() == 0);
				if { rm:kind == MemberKind:METHOD && !rm:hasModifier(kw: Keyword:LOCAL) && rm:params:length() == 0 && isVoidOrFn } then {
					markClassLive(sname: rsname);
					enqueueReachKey(cmKey: "{{rsname}}:{{rm:name}}");
				}
				rmi++;
			}
			rci++;
		}
	}

	Function is collectAllClasses(ClassInfo is cls, [ClassInfo] is out){
		out:push(item: cls);
		times cls:members:length() { (Int is mi)
			local Member is m: cls:members:get(index: mi);
			if { m:kind == MemberKind:CLASS } then {
				collectAllClasses(cls: m:nestedClass, out: out);
			}
		}
	}

	## Marks every template whose bare spelling survives anywhere in
	## loaded members — signature types (fields, returns, parameters),
	## local declarations, and expression result types (receiver
	## spellings, bare constructor targets). Such a template's copy
	## stays in emission: with the bare spelling live, the copy is the
	## only code that can serve those sites.
	Function is scanBareTemplateUse([ClassInfo] is classes){
		times classes:length() { (Int is ci)
			local ClassInfo is cls: classes:get(index: ci);
			times cls:members:length() { (Int is mi)
				local Member is m: cls:members:get(index: mi);
				if { m:name != 'using' && m:name != 'namespace' && m:name != 'castable' } then {
					if { m:kind == MemberKind:FIELD || m:kind == MemberKind:METHOD } then {
						markBareTypeUse(t: m:memberType);
						times m:params:length() { (Int is pi)
							markBareTypeUse(t: m:params:get(index: pi):paramType);
						}
					}
					if { m:kind == MemberKind:METHOD && m:body:length() > 0 } then {
						markBareStmtUse(stmts: m:body);
					}
					if { m:kind == MemberKind:FIELD && m:hasInit } then {
						markBareExprUse(expr: m:initExpr);
					}
				}
			}
		}
		# Transitive propagation: if a generic template is kept (bareTemplateUsed),
		# any generic template referenced in its own members/body (even with type
		# args like `EnumCollector of T`) lowers to the bare struct name when the
		# outer template is lowered unspecialized.
		local Boolean is propChanged: true;
		while { propChanged } {
			propChanged: false;
			times classes:length() { (Int is pci)
				local ClassInfo is pcls: classes:get(index: pci);
				if { pcls:typeParams:length() > 0 && b:bareTemplateUsed:has(key: pcls:name) } then {
					local Int is beforeCount: b:bareTemplateUsed:keys():length();
					markAllReferencedTemplates(cls: pcls);
					if { b:bareTemplateUsed:keys():length() > beforeCount } then { propChanged: true; }
				}
			}
		}
	}

	local Function is markAllReferencedTemplates(ClassInfo is cls){
		times cls:members:length() { (Int is mi)
			local Member is m: cls:members:get(index: mi);
			if { m:name != 'using' && m:name != 'namespace' && m:name != 'castable' } then {
				if { m:kind == MemberKind:FIELD || m:kind == MemberKind:METHOD } then {
					markAnyTemplateTypeUse(t: m:memberType);
					times m:params:length() { (Int is pi)
						markAnyTemplateTypeUse(t: m:params:get(index: pi):paramType);
					}
				}
				if { m:kind == MemberKind:METHOD && m:body:length() > 0 } then {
					markAnyTemplateStmtUse(stmts: m:body);
				}
			}
		}
	}

	local Function is markAnyTemplateTypeUse(Type is t){
		if { t:name == '' } then { return; }
		if { b:templateNames:has(key: t:name) } then {
			b:bareTemplateUsed:set(key: t:name, value: true);
		}
		times t:params:length() { (Int is i)
			markAnyTemplateTypeUse(t: t:params:get(index: i));
		}
	}

	local Function is markAnyTemplateStmtUse([Statement] is stmts){
		times stmts:length() { (Int is si)
			match stmts:get(index: si) when [
				Statement:VarDecl: local Function([String] is _mods, Type is t, String is _name, Expression is _initExpr, Boolean is _hasInit){
					markAnyTemplateTypeUse(t: t);
				},
				else: {}
			]
		}
	}

	local Function is markBareTypeUse(Type is t){
		if { t:name == '' } then { return; }
		if { t:params:length() == 0 && b:templateNames:has(key: t:name) } then {
			b:bareTemplateUsed:set(key: t:name, value: true);
		}
		times t:params:length() { (Int is i)
			markBareTypeUse(t: t:params:get(index: i));
		}
	}

	local Function is markBareStmtUse([Statement] is stmts){
		times stmts:length() { (Int is si)
			local Statement is st: stmts:get(index: si);
			match st when [
				Statement:VarDecl: local Function([String] is _mods, Type is t, String is _name, Expression is initExpr, Boolean is hasInit){
					markBareTypeUse(t: t);
					if { hasInit } then { markBareExprUse(expr: initExpr); }
				},
				Statement:Assign: local Function(Expression is t, Expression is v){
					markBareExprUse(expr: t);
					markBareExprUse(expr: v);
				},
				Statement:Expr: local Function(Expression is e){
					markBareExprUse(expr: e);
				},
				Statement:Return: local Function(Expression is e, Boolean is hasE){
					if { hasE } then { markBareExprUse(expr: e); }
				}
			] default {}
		}
	}

	local Function is markBareExprUse(Expression is expr){
		# A receiver or operand spelled in the bare template form names
		# the template's own symbols at the lowering site — except a
		# bare-name constructor: construction is served by the
		# construction machinery, not the template copy.
		local String is rt: expr:getSemType():toKey();
		match expr when [
			Expression:Call: local Function(CallData is cd){
				local String is ctorName: '';
				match cd:target when [
					Expression:Ident: local Function(String is tn){ ctorName: tn; }
				] default {}
				if { b:templateNames:has(key: ctorName) } then {
					times cd:args:length() { (Int is ai)
						markBareExprUse(expr: cd:args:get(index: ai, default: NamedArg(name: '', value: Expression:Unknown)):value);
					}
					return;
				}
				if { b:templateNames:has(key: rt) } then {
					b:bareTemplateUsed:set(key: rt, value: true);
				}
				markBareExprUse(expr: cd:target);
				times cd:args:length() { (Int is aj)
					markBareExprUse(expr: cd:args:get(index: aj, default: NamedArg(name: '', value: Expression:Unknown)):value);
				}
			},
			Expression:Ident: local Function(String is name){
				if { b:templateNames:has(key: name) } then {
					b:bareTemplateUsed:set(key: name, value: true);
				}
			},
			Expression:Path: local Function([String] is segs){
				if { segs:length() > 0 && b:templateNames:has(key: segs:get(index: 0)) } then {
					b:bareTemplateUsed:set(key: segs:get(index: 0), value: true);
				}
			},
			Expression:AnonFn: local Function(Type is rt, [Parameter] is ps, [Statement] is bd){
				markBareTypeUse(t: rt);
				times ps:length() { (Int is pi)
					markBareTypeUse(t: ps:get(index: pi, default: Parameter(name: '', paramType: Type(name: ''))):paramType);
				}
				markBareStmtUse(stmts: bd);
			},
			Expression:AnonClass: local Function(ClassInfo is _anonCls, [NamedArg] is inputArgs){
				times inputArgs:length() { (Int is ai)
					markBareExprUse(expr: inputArgs:get(index: ai):value);
				}
			},
			Expression:Cast: local Function(Expression is inner, String is target, [Expression] is args){
				if { b:templateNames:has(key: target) } then {
					b:bareTemplateUsed:set(key: target, value: true);
				}
				markBareExprUse(expr: inner);
				times args:length() { (Int is ai)
					markBareExprUse(expr: args:get(index: ai, default: Expression:Unknown));
				}
			},
			Expression:ArrayLit: local Function([Expression] is items){
				times items:length() { (Int is ii)
					markBareExprUse(expr: items:get(index: ii, default: Expression:Unknown));
				}
			},
			Expression:MapLit: local Function([Expression] is keys, [Expression] is vals){
				times keys:length() { (Int is ii)
					markBareExprUse(expr: keys:get(index: ii, default: Expression:Unknown));
					markBareExprUse(expr: vals:get(index: ii, default: Expression:Unknown));
				}
			}
		] default {}
	}

}
