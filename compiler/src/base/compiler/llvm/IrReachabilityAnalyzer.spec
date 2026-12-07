#! Package base:compiler:llvm
#! Extracted helper class for IrBuilder (IrReachabilityAnalyzer).

Class is IrReachabilityAnalyzer{
	replace [String] is namespace: ['base', 'compiler', 'llvm'];

	merge [[String]] is using: [
		['base', 'compiler', 'llvm', IrBuilder],
		['base', 'compiler', 'ast', [ClassInfo, Member, MemberKind, Parameter, Primitive, Type, Statement, Expression, CallData, NamedArg]],
		['base', 'compiler', 'checker', as SemTypes()],
		['base', 'compiler', 'lexer', Keyword],
		['base', 'compiler', 'ir', [IrType, IrStruct]],
		['base', 'struct', [Array, Map]]
	];

	IrBuilder is b;
	local Map of String to Boolean is knownStructs: Map();
	local Map of String to [String] is parentsOf: Map();
	local Map of String to [String] is childrenOf: Map();
	local Map of String to Int is headByKey: Map();
	local Map of String to [String] is ownersByName: Map();
	local Map of String to Boolean is seenKeys: Map();
	local [String] is queue: [];

	replace Function is init(IrBuilder is b){
		:b: b;
	}

	Function of Boolean is isStdlibClass(ClassInfo is cls){
		if({ b:bindings:isSysinternal(cls: cls) }, {
			return !b:hasMethodBodies(cls: cls);
		});
		local Primitive is cp: Primitive:of(cls:name);
		if({ (cp != Primitive:NONE && cp != Primitive:STRING) || cls:name == 'Object' }, { return true; });
		return false;
	}

	local Function is collectUsingBindingsFor(ClassInfo is cls, Map of String to String is out, Map of String to Boolean is visited: Map:init()){
		local String is clsKey: b:fullClassKey(cls: cls);
		if({ visited:has(key: clsKey) }, { return; });
		visited:set(key: clsKey, value: true);
		local Boolean is hasReplaceUsing: false;
		local Int is mi: 0;
		while({ mi < cls:members:length() }, {
			local Member is m: cls:members:get(index: mi);
			if({ m:name == 'using' && m:hasInit }, {
				if({ m:hasModifier(kw: Keyword:REPLACE) }, {
					hasReplaceUsing: true;
				});
				match(on: m:initExpr, when: [
					Expression:ArrayLit: local Function([Expression] is items){
						local Int is ii: 0;
						while({ ii < items:length() }, {
							match(on: items:get(index: ii), when: [
								Expression:ArrayLit: local Function([Expression] is segs){
									local String is nsJoined: '';
									local Array of String is bareNames: Array();
									local Array of String is aliasKeys: Array();
									local Array of String is aliasOrigs: Array();
									times(count: segs:length(), worker: local Function(Int is si){
										local Expression is seg: segs:get(index: si);
										match(on: seg, when: [
											Expression:StringLit: local Function(String is s){
												if({ s != '*' }, {
													nsJoined: if({ nsJoined == '' }, { s }, { "{{nsJoined}}:{{s}}" });
												});
											},
											Expression:Ident: local Function(String is s){
												bareNames:add(item: s);
											},
											Expression:Cast: local Function(Expression is ctarget, String is calias, [Expression] is _cargs){
												match(on: ctarget, when: [
													Expression:Ident: local Function(String is orig){
														if({ orig != '' && calias != '' }, {
															aliasKeys:add(item: calias);
															aliasOrigs:add(item: orig);
														});
													}
												], default: {});
											},
											Expression:UsingAs: local Function(String is className, [NamedArg] is args){
												if({ seg:usingAsAlias == '' }, {
													bareNames:add(item: className);
												});
											},
											Expression:ArrayLit: local Function([Expression] is grpItems){
												times(count: grpItems:length(), worker: local Function(Int is gi){
													local Expression is gseg: grpItems:get(index: gi);
													match(on: gseg, when: [
														Expression:Ident: local Function(String is gs){
															bareNames:add(item: gs);
														},
														Expression:Cast: local Function(Expression is ctarget, String is calias, [Expression] is _cargs){
															match(on: ctarget, when: [
																Expression:Ident: local Function(String is orig){
																	if({ orig != '' && calias != '' }, {
																		aliasKeys:add(item: calias);
																		aliasOrigs:add(item: orig);
																	});
																}
															], default: {});
														},
														Expression:UsingAs: local Function(String is gclassName, [NamedArg] is gargs){
															if({ gseg:usingAsAlias == '' }, {
																bareNames:add(item: gclassName);
															});
														}
													], default: {});
												});
											}
										], default: {});
									});
									if({ bareNames:length() == 0 && aliasKeys:length() == 0 && nsJoined != '' && b:nsToClasses:has(key: nsJoined) }, {
										local Array of String is pkgClasses: b:nsToClasses:get(key: nsJoined, default: Array());
										local String is selfNs: cls:namespaceJoined();
										pkgClasses:each(action: local Function(String is pkgClsName){
											if({ !(nsJoined == selfNs && pkgClsName == cls:name) && !out:has(key: pkgClsName) }, {
												out:set(key: pkgClsName, value: "{{nsJoined}}:{{pkgClsName}}");
											});
										});
									});
									local Int is ai: 0;
									while({ ai < aliasKeys:length() }, {
										local String is ak: aliasKeys:get(index: ai);
										local String is ao: aliasOrigs:get(index: ai);
										local String is aqKey: if({ nsJoined != '' }, { "{{nsJoined}}:{{ao}}" }, { ao });
										if({ !out:has(key: ak) }, {
											out:set(key: ak, value: aqKey);
										});
										ai++;
									});
									local Int is bi: 0;
									while({ bi < bareNames:length() }, {
										local String is bname: bareNames:get(index: bi);
										local String is qKey: if({ nsJoined != '' }, { "{{nsJoined}}:{{bname}}" }, { bname });
										if({ !out:has(key: bname) }, {
											out:set(key: bname, value: qKey);
										});
										bi++;
									});
								}
							], default: {});
							ii++;
						});
					}
				], default: {});
			});
			mi++;
		});
		if({ !hasReplaceUsing }, {
			each(list: cls:baseClasses, action: local Function(String is bname){
				local ClassInfo is bcls: resolveBaseClass(cls: cls, bname: bname, clsMap: b:clsMap);
				if({ b:fullClassKey(cls: bcls) != clsKey }, {
					collectUsingBindingsFor(cls: bcls, out: out, visited: visited);
				});
			});
		});
	}

	local Function of String is directUsingLookupFor(ClassInfo is cls, String is bareName){
		local String is found: '';
		local Int is mi: 0;
		while({ found == '' && mi < cls:members:length() }, {
			local Member is m: cls:members:get(index: mi);
			if({ m:name == 'using' && m:hasInit }, {
				match(on: m:initExpr, when: [
					Expression:ArrayLit: local Function([Expression] is items){
						local Int is ii: 0;
						while({ found == '' && ii < items:length() }, {
							match(on: items:get(index: ii), when: [
								Expression:ArrayLit: local Function([Expression] is segs){
									local String is nsJoined: '';
									local Boolean is hasName: false;
									times(count: segs:length(), worker: local Function(Int is si){
										match(on: segs:get(index: si), when: [
											Expression:StringLit: local Function(String is s){
												if({ s != '*' }, {
													nsJoined: if({ nsJoined == '' }, { s }, { "{{nsJoined}}:{{s}}" });
												});
											},
											Expression:Ident: local Function(String is s){
												if({ s == bareName }, { hasName: true; });
											},
											Expression:ArrayLit: local Function([Expression] is grpItems){
												times(count: grpItems:length(), worker: local Function(Int is gi){
													match(on: grpItems:get(index: gi), when: [
														Expression:Ident: local Function(String is gs){
															if({ gs == bareName }, { hasName: true; });
														}
													], default: {});
												});
											}
										], default: {});
									});
									if({ hasName && nsJoined != '' }, {
										found: "{{nsJoined}}:{{bareName}}";
									});
								}
							], default: {});
							ii++;
						});
					}
				], default: {});
			});
			mi++;
		});
		return found;
	}

	Function of String is resolveCollidingInScope(ClassInfo is scopeCls, String is bareName, Boolean is excludeSelf: false){
		if({ scopeCls:name == '' }, { return ''; });
		if({ !excludeSelf && (scopeCls:qualifiedName() == bareName || scopeCls:name == bareName) }, {
			return b:irStructNameForClass(cls: scopeCls);
		});
		local String is scopeKey: b:fullClassKey(cls: scopeCls);
		local String is impQ: '';
		if({ excludeSelf }, {
			impQ: directUsingLookupFor(cls: scopeCls, bareName: bareName);
		}, {
			local Map of String to String is impMap: b:currentImportMap;
			if({ scopeKey != b:currentImportMapFor }, {
				impMap: Map();
				collectUsingBindingsFor(cls: scopeCls, out: impMap);
				if({ scopeCls:name == b:currentClassInfo:name && scopeKey == b:fullClassKey(cls: b:currentClassInfo) }, {
					b:currentImportMap: impMap;
					b:currentImportMapFor: scopeKey;
				});
			});
			impQ: impMap:get(key: bareName, default: '');
		});
		if({ impQ != '' && (!excludeSelf || impQ != scopeKey) && b:fullToIrName:has(key: impQ) }, {
			return b:fullToIrName:get(key: impQ, default: '');
		});
		local String is curNs: scopeCls:namespaceJoined();
		if({ curNs != '' }, {
			local String is sameQ: "{{curNs}}:{{bareName}}";
			if({ (!excludeSelf || sameQ != scopeKey) && b:fullToIrName:has(key: sameQ) }, {
				return b:fullToIrName:get(key: sameQ, default: '');
			});
		});
		return '';
	}

	Function of ClassInfo is resolveBaseClass(ClassInfo is cls, String is bname, Map of String to ClassInfo is clsMap){
		if({ b:collidingNames:has(key: bname) }, {
			local String is resolvedIr: resolveCollidingInScope(scopeCls: cls, bareName: bname, excludeSelf: true);
			if({ resolvedIr != '' && clsMap:has(key: resolvedIr) }, {
				return clsMap:get(key: resolvedIr, default: cls);
			});
		});
		if({ clsMap:has(key: bname) }, {
			local ClassInfo is cand: clsMap:get(key: bname, default: cls);
			if({ b:fullClassKey(cls: cand) != b:fullClassKey(cls: cls) }, {
				return cand;
			});
		});
		if({ cls:outerName != '' }, {
			if({ (cls:outerName == bname || cls:outerName:endsWith(suffix: ':' . bname)) && clsMap:has(key: cls:outerName) }, {
				return clsMap:get(key: cls:outerName, default: cls);
			});
			local String is sib: "{{cls:outerName}}:{{bname}}";
			if({ clsMap:has(key: sib) }, {
				return clsMap:get(key: sib, default: cls);
			});
		});
		return cls;
	}

	Function is addInheritedFields(IrStruct is st, ClassInfo is cls, Map of String to ClassInfo is clsMap, Map of String to Boolean is seenFields){
		times(count: cls:baseClasses:length(), worker: local Function(Int is bi){
			local String is bname: cls:baseClasses:get(index: bi);
			local ClassInfo is bcls: resolveBaseClass(cls: cls, bname: bname, clsMap: clsMap);
			if({ b:fullClassKey(cls: bcls) != b:fullClassKey(cls: cls) }, {
				addInheritedFields(st: st, cls: bcls, clsMap: clsMap, seenFields: seenFields);
			});
		});
		local Array of String is anyArcFields: Array();
		times(count: cls:members:length(), worker: local Function(Int is mi){
			local Member is m: cls:members:get(index: mi);
			local Boolean is isNormalField: m:kind == MemberKind:FIELD && m:name != 'using' && m:name != 'namespace' && m:name != 'castable';
			if({ isNormalField && !m:hasModifier(kw: Keyword:HELD) && !seenFields:has(key: m:name) }, {
				seenFields:set(key: m:name, value: true);
				local IrType is fty: b:irTypeFor(specType: m:memberType:name);
				if({ fty == IrType:Void }, { fty: IrType:Ptr; });
				local Boolean is fIsArc: b:isArcTypeNode(t: m:memberType);
				times(count: cls:typeParams:length(), worker: local Function(Int is bti){
					if({ cls:typeParams:get(index: bti) == m:memberType:name }, { fIsArc: false; });
				});
				local Int is fIdx: st:addFieldArc(name: m:name, ty: fty, isArc: fIsArc);
				b:fieldSpecTypes:set(key: "{{st:name}}:{{m:name}}", value: m:memberType:name);
				if({ m:memberType:isUnion() }, {
					b:fieldSemTypes:set(key: "{{st:name}}:{{m:name}}", value: SemTypes:fromAstType(t: m:memberType));
				});
				if({ !m:name:startsWith(prefix: '_import_') }, {
					local Int is fflags: 0;
					if({ fIsArc }, { fflags: fflags + 1; });
					if({ fty == IrType:I1 }, { fflags: fflags + 2; });
					if({ fty == IrType:F64 }, { fflags: fflags + 4; });
					if({ fty == IrType:I64 }, { fflags: fflags + 8; });
					if({ fty == IrType:Ptr }, { fflags: fflags + 16; });
					if({ m:hasModifier(kw: Keyword:LOCAL) }, { fflags: fflags + 128; });
					st:metaFieldNames:push(item: m:name);
					st:metaFieldTypes:push(item: m:memberType:name);
					st:metaFieldIndices:push(item: fIdx);
					st:metaFieldFlags:push(item: fflags);
				});
				if({ m:hasInit && b:isLazyCallExpr(expr: m:initExpr) }, {
					st:addField(name: '_lazy_state_' . m:name, ty: IrType:I64);
					local String is ownerSname: b:irStructNameForClass(cls: cls);
					b:lazyFields:set(key: "{{st:name}}:{{m:name}}", value: ownerSname);
					b:lazyFields:set(key: "{{cls:name}}:{{m:name}}", value: ownerSname);
				});
				if({ !b:isUnmanagedClass && m:memberType:isAny() && !m:name:startsWith(prefix: '_import_') }, {
					anyArcFields:add(item: m:name);
				});
			});
		});
		times(count: anyArcFields:length(), worker: local Function(Int is ai){
			st:addField(name: '_arc_' . anyArcFields:get(index: ai), ty: IrType:I1);
		});
	}

	Function is buildVtable(IrStruct is st, ClassInfo is cls, Map of String to ClassInfo is clsMap){
		if({ b:bindings:isSysinternal(cls: cls) }, { return; });
		if({ st:vtableMethodNames:length() == 0 && b:globalVtableNames:length() > 0 }, {
			range(start: 0, end: b:globalVtableNames:length(), worker: local Function(Int is gi){
				st:vtableMethodNames:push(item: b:globalVtableNames:get(index: gi, default: ''));
				st:vtableFns:push(item: 'null');
			});
		});
		times(count: cls:baseClasses:length(), worker: local Function(Int is bi){
			local String is bname: cls:baseClasses:get(index: bi);
			local ClassInfo is bcls: resolveBaseClass(cls: cls, bname: bname, clsMap: clsMap);
			if({ b:fullClassKey(cls: bcls) != b:fullClassKey(cls: cls) }, {
				buildVtable(st: st, cls: bcls, clsMap: clsMap);
			});
		});
		local String is sname: b:irStructNameForClass(cls: cls);
		local Map of String to Int is mCounts: Map();
		times(count: cls:members:length(), worker: local Function(Int is mi){
			local Member is m: cls:members:get(index: mi);
			if({ m:kind == MemberKind:METHOD }, {
				local Int is ovIdx: mCounts:get(key: m:name, default: 0);
				mCounts:set(key: m:name, value: ovIdx + 1);
				if({ m:name != 'init' && m:name != 'destroy' && !m:hasModifier(kw: Keyword:HELD) }, {
					local String is vkey: if({ ovIdx > 0 }, { "{{m:name}}_{{(ovIdx + 1)}}" }, { m:name });
					if({ b:globalVtableMap:has(key: vkey) }, {
						local String is fnSym: "{{sname}}_{{vkey}}";
						st:setVtableMethod(mname: vkey, fnName: fnSym);
					});
				});
			});
		});
	}

	local Function of Boolean is reachInheritsFrom(String is sname, String is ancestor, Map of String to Boolean is visited){
		if({ sname == ancestor }, { return true; });
		if({ visited:has(key: sname) }, { return false; });
		visited:set(key: sname, value: true);
		local [String] is ps: parentsOf:get(key: sname, default: []);
		local Int is pi: 0;
		while({ pi < ps:length() }, {
			if({ reachInheritsFrom(sname: ps:get(index: pi), ancestor: ancestor, visited: visited) }, {
				return true;
			});
			pi++;
		});
		return false;
	}

	local Function is enqueueReachKey(String is cmKey){
		if({ !seenKeys:has(key: cmKey) }, {
			seenKeys:set(key: cmKey, value: true);
			queue:push(item: cmKey);
		});
	}

	local Function is markMethodUp(String is sname, String is mname, Map of String to Int is headByKey, Map of String to Boolean is vis){
		if({ sname == '' || vis:has(key: sname) }, { return; });
		vis:set(key: sname, value: true);
		local String is k: "{{sname}}:{{mname}}";
		if({ headByKey:has(key: k) }, {
			enqueueReachKey(cmKey: k);
		});
		local [String] is ps: parentsOf:get(key: sname, default: []);
		local Int is pi: 0;
		while({ pi < ps:length() }, {
			markMethodUp(sname: ps:get(index: pi), mname: mname, headByKey: headByKey, vis: vis);
			pi++;
		});
	}

	local Function is markMethodDown(
		String is sname,
		String is mname,
		Map of String to [String] is childrenOf,
		Map of String to Int is headByKey,
		Map of String to Boolean is vis
	){
		if({ sname == '' || vis:has(key: sname) }, { return; });
		vis:set(key: sname, value: true);
		local String is k: "{{sname}}:{{mname}}";
		if({ headByKey:has(key: k) }, {
			enqueueReachKey(cmKey: k);
		});
		local [String] is cs: childrenOf:get(key: sname, default: []);
		local Int is ci: 0;
		while({ ci < cs:length() }, {
			markMethodDown(sname: cs:get(index: ci), mname: mname, childrenOf: childrenOf, headByKey: headByKey, vis: vis);
			ci++;
		});
	}

	local Function is markClassMethodHierarchy(String is sname, String is mname){
		if({ mname == '' }, { return; });
		if({ sname != '' }, {
			markMethodUp(sname: sname, mname: mname, headByKey: headByKey, vis: Map());
			markMethodDown(sname: sname, mname: mname, childrenOf: childrenOf, headByKey: headByKey, vis: Map());
			return;
		});
		local [String] is owners: ownersByName:get(key: mname, default: []);
		local Int is oi: 0;
		while({ oi < owners:length() }, {
			enqueueReachKey(cmKey: "{{owners:get(index: oi)}}:{{mname}}");
			oi++;
		});
	}

	local Function of String is resolveReachStruct(String is rawName){
		if({ rawName == '' || rawName == 'Any' || rawName == 'Void' }, { return ''; });
		local String is sn: b:cStructName(qname: rawName);
		if({ knownStructs:has(key: sn) }, { return sn; });
		if({ b:clsQNameMap:has(key: rawName) }, {
			local String is qn: b:cStructName(qname: b:clsQNameMap:get(key: rawName, default: ''));
			if({ knownStructs:has(key: qn) }, { return qn; });
		});
		return '';
	}

	local Function is collectRefsInExpr(Expression is expr, String is curSname){
		match(on: expr, when: [
			Expression:Ident: local Function(String is name){
				if({ name != '' && name != ':' }, {
					local String is sn: resolveReachStruct(rawName: name);
					if({ sn != '' }, {
						markClassMethodHierarchy(sname: sn, mname: 'init');
					});
					if({ curSname != '' }, {
						markClassMethodHierarchy(sname: curSname, mname: name);
					});
				});
			},
			Expression:Path: local Function([String] is segments){
				if({ segments:length() >= 2 }, {
					local String is lastSeg: segments:get(index: segments:length() - 1);
					local String is prevSeg: segments:get(index: segments:length() - 2);
					local String is recvSn: resolveReachStruct(rawName: prevSeg);
					markClassMethodHierarchy(sname: recvSn, mname: lastSeg);
				});
			},
			Expression:FieldAccess: local Function(Expression is target, String is fieldName){
				local String is tSn: resolveReachStruct(rawName: target:semType:baseName());
				markClassMethodHierarchy(sname: tSn, mname: fieldName);
				collectRefsInExpr(expr: target, curSname: curSname);
			},
			Expression:Call: local Function(CallData is call){
				local String is recvSn: '';
				if({ call:bareProvider != '' }, {
					recvSn: resolveReachStruct(rawName: call:bareProvider);
				}, {
					if({ call:isBareCall }, {
						recvSn: curSname;
					}, {
						match(on: call:target, when: [
							Expression:Ident: local Function(String is tname){
								if({ tname == ':' }, {
									recvSn: curSname;
								}, {
									recvSn: resolveReachStruct(rawName: tname);
								});
							}
						], default: {});
						if({ recvSn == '' && !call:target:semType:isEmpty() && !call:target:semType:isAny() }, {
							recvSn: resolveReachStruct(rawName: call:target:semType:baseName());
						});
					});
				});
				if({ call:name != '' }, {
					markClassMethodHierarchy(sname: recvSn, mname: call:name);
				}, {
					if({ recvSn != '' }, {
						markClassMethodHierarchy(sname: recvSn, mname: 'init');
					});
				});
				collectRefsInExpr(expr: call:target, curSname: curSname);
				times(count: call:args:length(), worker: local Function(Int is ai){
					collectRefsInExpr(expr: call:args:get(index: ai):value, curSname: curSname);
				});
			},
			Expression:ArrayLit: local Function([Expression] is items){
				times(count: items:length(), worker: local Function(Int is ii){
					collectRefsInExpr(expr: items:get(index: ii), curSname: curSname);
				});
			},
			Expression:MapLit: local Function([Expression] is keys, [Expression] is values){
				times(count: keys:length(), worker: local Function(Int is ki){
					collectRefsInExpr(expr: keys:get(index: ki), curSname: curSname);
				});
				times(count: values:length(), worker: local Function(Int is vi){
					collectRefsInExpr(expr: values:get(index: vi), curSname: curSname);
				});
			},
			Expression:Cast: local Function(Expression is inner, String is target, [Expression] is args){
				collectRefsInExpr(expr: inner, curSname: curSname);
				times(count: args:length(), worker: local Function(Int is ai){
					collectRefsInExpr(expr: args:get(index: ai), curSname: curSname);
				});
			},
			Expression:Index: local Function(Expression is target, Expression is index){
				collectRefsInExpr(expr: target, curSname: curSname);
				collectRefsInExpr(expr: index, curSname: curSname);
			},
			Expression:Binary: local Function(String is op, Expression is left, Expression is right){
				collectRefsInExpr(expr: left, curSname: curSname);
				collectRefsInExpr(expr: right, curSname: curSname);
			},
			Expression:Unary: local Function(String is op, Expression is operand){
				collectRefsInExpr(expr: operand, curSname: curSname);
			},
			Expression:AnonFn: local Function(Type is returnType, [Parameter] is params, [Statement] is body){
				times(count: params:length(), worker: local Function(Int is pi){
					local Parameter is p: params:get(index: pi);
					if({ p:hasDefault }, {
						collectRefsInExpr(expr: p:defaultExpr, curSname: curSname);
					});
				});
				collectRefsInStmts(stmts: body, curSname: curSname);
			},
			Expression:UsingAs: local Function(String is className, [NamedArg] is args){
				local String is sn: resolveReachStruct(rawName: className);
				if({ sn != '' }, {
					markClassMethodHierarchy(sname: sn, mname: 'init');
				});
				times(count: args:length(), worker: local Function(Int is ai){
					collectRefsInExpr(expr: args:get(index: ai):value, curSname: curSname);
				});
			}
		], default: {});
	}

	local Function is collectRefsInStmts([Statement] is stmts, String is curSname){
		local Int is si: 0;
		while({ si < stmts:length() }, {
			match(on: stmts:get(index: si), when: [
				Statement:VarDecl: local Function([String] is modifiers, Type is varType, String is varName, Expression is initExpr, Boolean is hasInit){
					if({ hasInit }, {
						collectRefsInExpr(expr: initExpr, curSname: curSname);
					});
				},
				Statement:Assign: local Function(Expression is assignTarget, Expression is assignValue){
					collectRefsInExpr(expr: assignTarget, curSname: curSname);
					collectRefsInExpr(expr: assignValue, curSname: curSname);
				},
				Statement:Return: local Function(Expression is returnExpr, Boolean is hasReturnExpr){
					if({ hasReturnExpr }, {
						collectRefsInExpr(expr: returnExpr, curSname: curSname);
					});
				},
				Statement:Expr: local Function(Expression is exprStmt){
					collectRefsInExpr(expr: exprStmt, curSname: curSname);
				},
				Statement:Forward: local Function([NamedArg] is forwardArgs){
					times(count: forwardArgs:length(), worker: local Function(Int is fi){
						collectRefsInExpr(expr: forwardArgs:get(index: fi):value, curSname: curSname);
					});
				}
			], default: {});
			si++;
		});
	}

	Function of Boolean is isAlwaysKeepReachClass(String is sname, Boolean is isSysCls){
		if({ isSysCls }, { return true; });
		if({ sname == 'Array' || sname == 'Map' || sname == 'List' || sname == 'String' || sname == 'Str' || sname == 'Math' }, { return true; });
		if({ sname == 'Conditional' || sname == 'Loops' || sname == 'Task' || sname == 'ThreadScope' }, { return true; });
		if({ sname == 'SpecError' || sname == 'Error' || sname == 'SourceLocation' || sname == 'StackFrame' }, { return true; });
		if({ sname == 'Print' || sname == 'Stdout' || sname == 'Stderr' || sname == 'CliArgs' }, { return true; });
		local String is sb: b:specBaseMap:get(key: sname, default: '');
		return sb == 'Array' || sb == 'Map' || sb == 'List';
	}

	Function of Map of String to Boolean is computeReachableMethods([ClassInfo] is allClasses, Map of String to ClassInfo is clsMap){
		knownStructs: Map();
		parentsOf: Map();
		childrenOf: Map();
		headByKey: Map();
		ownersByName: Map();
		seenKeys: Map();
		queue: [];
		local [Member] is allMethods: [];
		local [String] is allMethodOwners: [];
		local [Int] is nextSameKey: [];

		local Int is ci: 0;
		while({ ci < allClasses:length() }, {
			local ClassInfo is cls: allClasses:get(index: ci);
			local String is sname: b:irStructNameForClass(cls: cls);
			knownStructs:set(key: sname, value: true);
			ci++;
		});

		ci: 0;
		while({ ci < allClasses:length() }, {
			local ClassInfo is cls: allClasses:get(index: ci);
			local String is sname: b:irStructNameForClass(cls: cls);
			local [String] is ps: [];
			times(count: cls:baseClasses:length(), worker: local Function(Int is bi){
				local ClassInfo is bcls: resolveBaseClass(cls: cls, bname: cls:baseClasses:get(index: bi), clsMap: clsMap);
				local String is bsname: b:irStructNameForClass(cls: bcls);
				if({ bsname != sname && knownStructs:has(key: bsname) }, {
					ps:push(item: bsname);
					local [String] is chs: childrenOf:get(key: bsname, default: []);
					chs:push(item: sname);
					childrenOf:set(key: bsname, value: chs);
				});
			});
			parentsOf:set(key: sname, value: ps);
			ci++;
		});

		ci: 0;
		while({ ci < allClasses:length() }, {
			local ClassInfo is cls: allClasses:get(index: ci);
			local String is sname: b:irStructNameForClass(cls: cls);
			local Int is mi: 0;
			while({ mi < cls:members:length() }, {
				local Member is m: cls:members:get(index: mi);
				if({ m:kind == MemberKind:METHOD }, {
					local String is cmKey: "{{sname}}:{{m:name}}";
					local Int is idx: allMethods:length();
					allMethods:push(item: m);
					allMethodOwners:push(item: sname);
					local Int is prevHead: headByKey:get(key: cmKey, default: -1);
					nextSameKey:push(item: prevHead);
					headByKey:set(key: cmKey, value: idx);
					if({ prevHead < 0 }, {
						local [String] is ow: ownersByName:get(key: m:name, default: []);
						ow:push(item: sname);
						ownersByName:set(key: m:name, value: ow);
					});
				});
				mi++;
			});
			ci++;
		});

		seedReachableRoots(allClasses: allClasses);

		local Int is qHead: 0;
		local Boolean is introExpanded: false;
		while({ qHead < queue:length() }, {
			local String is curKey: queue:get(index: qHead);
			qHead++;
			local Int is mIdx: headByKey:get(key: curKey, default: -1);
			while({ mIdx >= 0 }, {
				local Member is mm: allMethods:get(index: mIdx);
				local String is ownerSn: allMethodOwners:get(index: mIdx);
				times(count: mm:params:length(), worker: local Function(Int is pi){
					local Parameter is p: mm:params:get(index: pi);
					if({ p:hasDefault }, {
						collectRefsInExpr(expr: p:defaultExpr, curSname: ownerSn);
					});
				});
				collectRefsInStmts(stmts: mm:body, curSname: ownerSn);
				mIdx: nextSameKey:get(index: mIdx);
			});
			# Structural reflection contract: if Introspection:invokeVoid is reachable,
			# any non-local zero-parameter Void (or zero-arg Function) method may be invoked dynamically.
			if({ !introExpanded && qHead == queue:length() && seenKeys:has(key: 'Introspection:invokeVoid') }, {
				introExpanded: true;
				expandIntrospectionReachable(allClasses: allClasses);
			});
		});

		return seenKeys;
	}

	local Function is seedReachableRoots([ClassInfo] is allClasses){
		local Int is ci: 0;
		while({ ci < allClasses:length() }, {
			local ClassInfo is cls: allClasses:get(index: ci);
			local String is sname: b:irStructNameForClass(cls: cls);
			local Boolean is isSysCls: b:bindings:isSysinternal(cls: cls);
			local Boolean is keepAll: isAlwaysKeepReachClass(sname: sname, isSysCls: isSysCls);
			local Map of String to Int is mCountsSeed: Map();
			local Int is mi: 0;
			while({ mi < cls:members:length() }, {
				local Member is m: cls:members:get(index: mi);
				if({ m:kind == MemberKind:FIELD && m:hasInit && m:name != 'using' && m:name != 'namespace' && m:name != 'castable' }, {
					collectRefsInExpr(expr: m:initExpr, curSname: sname);
				});
				if({ m:kind == MemberKind:METHOD }, {
					local Int is ovSeed: mCountsSeed:get(key: m:name, default: 0);
					mCountsSeed:set(key: m:name, value: ovSeed + 1);
					local String is vkeySeed: if({ ovSeed > 0 }, { "{{m:name}}_{{(ovSeed + 1)}}" }, { m:name });
					local Boolean is isLifecycle: m:name == 'init' || m:name == 'destroy' || m:name == 'visitArc' || m:name == 'toString';
					local Boolean is isSpecial: m:name == 'SpecErrorHandler' || m:name == 'resolveHeld';
					local Boolean is isOverride: m:hasModifier(kw: Keyword:REPLACE) || m:hasModifier(kw: Keyword:MERGE);
					if({ keepAll || isLifecycle || isSpecial || isOverride || b:globalVtableMap:has(key: vkeySeed) }, {
						enqueueReachKey(cmKey: "{{sname}}:{{m:name}}");
					});
				});
				mi++;
			});
			ci++;
		});
	}

	local Function is expandIntrospectionReachable([ClassInfo] is allClasses){
		local Int is rci: 0;
		while({ rci < allClasses:length() }, {
			local ClassInfo is rcls: allClasses:get(index: rci);
			local String is rsname: b:irStructNameForClass(cls: rcls);
			local Int is rmi: 0;
			while({ rmi < rcls:members:length() }, {
				local Member is rm: rcls:members:get(index: rmi);
				local Boolean is isVoidOrFn: rm:memberType:name == 'Void' || (rm:memberType:name == 'Function' && rm:memberType:params:length() == 0);
				if({ rm:kind == MemberKind:METHOD && !rm:hasModifier(kw: Keyword:LOCAL) && rm:params:length() == 0 && isVoidOrFn }, {
					enqueueReachKey(cmKey: "{{rsname}}:{{rm:name}}");
				});
				rmi++;
			});
			rci++;
		});
	}

	Function is collectAllClasses(ClassInfo is cls, [ClassInfo] is out){
		out:push(item: cls);
		times(count: cls:members:length(), worker: local Function(Int is mi){
			local Member is m: cls:members:get(index: mi);
			if({ m:kind == MemberKind:CLASS }, {
				collectAllClasses(cls: m:nestedClass, out: out);
			});
		});
	}

	## Marks every template whose bare spelling survives anywhere in
	## loaded members — signature types (fields, returns, parameters),
	## local declarations, and expression result types (receiver
	## spellings, bare constructor targets). Such a template's copy
	## stays in emission: with the bare spelling live, the copy is the
	## only code that can serve those sites.
	Function is scanBareTemplateUse([ClassInfo] is classes){
		times(count: classes:length(), worker: local Function(Int is ci){
			local ClassInfo is cls: classes:get(index: ci);
			times(count: cls:members:length(), worker: local Function(Int is mi){
				local Member is m: cls:members:get(index: mi);
				if({ m:name != 'using' && m:name != 'namespace' && m:name != 'castable' }, {
					if({ m:kind == MemberKind:FIELD || m:kind == MemberKind:METHOD }, {
						markBareTypeUse(t: m:memberType);
						times(count: m:params:length(), worker: local Function(Int is pi){
							markBareTypeUse(t: m:params:get(index: pi):paramType);
						});
					});
					if({ m:kind == MemberKind:METHOD && m:body:length() > 0 }, {
						markBareStmtUse(stmts: m:body);
					});
					if({ m:kind == MemberKind:FIELD && m:hasInit }, {
						markBareExprUse(expr: m:initExpr);
					});
				});
			});
		});
	}

	local Function is markBareTypeUse(Type is t){
		if({ t:name == '' }, { return; });
		if({ t:params:length() == 0 && b:templateNames:has(key: t:name) }, {
			b:bareTemplateUsed:set(key: t:name, value: true);
		});
		times(count: t:params:length(), worker: local Function(Int is i){
			markBareTypeUse(t: t:params:get(index: i));
		});
	}

	local Function is markBareStmtUse([Statement] is stmts){
		times(count: stmts:length(), worker: local Function(Int is si){
			local Statement is st: stmts:get(index: si);
			match(on: st, when: [
				Statement:VarDecl: local Function([String] is _mods, Type is t, String is _name, Expression is initExpr, Boolean is hasInit){
					markBareTypeUse(t: t);
					if({ hasInit }, { markBareExprUse(expr: initExpr); });
				},
				Statement:Assign: local Function(Expression is t, Expression is v){
					markBareExprUse(expr: t);
					markBareExprUse(expr: v);
				},
				Statement:Expr: local Function(Expression is e){
					markBareExprUse(expr: e);
				},
				Statement:Return: local Function(Expression is e, Boolean is hasE){
					if({ hasE }, { markBareExprUse(expr: e); });
				}
			], default: {});
		});
	}

	local Function is markBareExprUse(Expression is expr){
		# A receiver or operand spelled in the bare template form names
		# the template's own symbols at the lowering site — except a
		# bare-name constructor: construction is served by the
		# construction machinery, not the template copy.
		local String is rt: expr:getSemType():toKey();
		match(on: expr, when: [
			Expression:Call: local Function(CallData is cd){
				local String is ctorName: '';
				match(on: cd:target, when: [
					Expression:Ident: local Function(String is tn){ ctorName: tn; }
				], default: {});
				if({ b:templateNames:has(key: ctorName) }, {
					times(count: cd:args:length(), worker: local Function(Int is ai){
						markBareExprUse(expr: cd:args:get(index: ai, default: NamedArg(name: '', value: Expression:Unknown)):value);
					});
					return;
				});
				if({ b:templateNames:has(key: rt) }, {
					b:bareTemplateUsed:set(key: rt, value: true);
				});
				markBareExprUse(expr: cd:target);
				times(count: cd:args:length(), worker: local Function(Int is aj){
					markBareExprUse(expr: cd:args:get(index: aj, default: NamedArg(name: '', value: Expression:Unknown)):value);
				});
			},
			Expression:Ident: local Function(String is name){
				if({ b:templateNames:has(key: name) }, {
					b:bareTemplateUsed:set(key: name, value: true);
				});
			},
			Expression:Path: local Function([String] is segs){
				if({ segs:length() > 0 && b:templateNames:has(key: segs:get(index: 0)) }, {
					b:bareTemplateUsed:set(key: segs:get(index: 0), value: true);
				});
			},
			Expression:AnonFn: local Function(Type is rt, [Parameter] is ps, [Statement] is bd){
				markBareTypeUse(t: rt);
				times(count: ps:length(), worker: local Function(Int is pi){
					markBareTypeUse(t: ps:get(index: pi, default: Parameter(name: '', paramType: Type(name: ''))):paramType);
				});
				markBareStmtUse(stmts: bd);
			},
			Expression:Cast: local Function(Expression is inner, String is target, [Expression] is args){
				if({ b:templateNames:has(key: target) }, {
					b:bareTemplateUsed:set(key: target, value: true);
				});
				markBareExprUse(expr: inner);
				times(count: args:length(), worker: local Function(Int is ai){
					markBareExprUse(expr: args:get(index: ai, default: Expression:Unknown));
				});
			},
			Expression:ArrayLit: local Function([Expression] is items){
				times(count: items:length(), worker: local Function(Int is ii){
					markBareExprUse(expr: items:get(index: ii, default: Expression:Unknown));
				});
			},
			Expression:MapLit: local Function([Expression] is keys, [Expression] is vals){
				times(count: keys:length(), worker: local Function(Int is ii){
					markBareExprUse(expr: keys:get(index: ii, default: Expression:Unknown));
					markBareExprUse(expr: vals:get(index: ii, default: Expression:Unknown));
				});
			}
		], default: {});
	}

}
