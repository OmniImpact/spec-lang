#! Package base:compiler:lower
#! Clones and type-substitutes AST nodes (Type, SemType, Statement, Expression, Member)
#! during generic monomorphization.

Class is GenericAstTransformer{
	replace [String] is namespace: ['base', 'compiler', 'lower'];

	merge [[String]] is using: [
		['base', 'compiler', 'lower', GenericSpecializer],
		['base', 'compiler', 'ast', [ClassInfo, Member, MemberKind, Parameter, Primitive, Type, SemType, Statement, Expression, CallData, NamedArg]],
		['base', 'compiler', 'checker', as SemTypes()],
		['base', 'struct', Map]
	];

	GenericSpecializer is gs;
	Map of Type is subst: Map();
	Map of Boolean is tplParams: Map();
	String is selfTemplateName: '';
	String is selfSpecName: '';
	Boolean is omitMethodBodies: false;

	replace Function is init(
		GenericSpecializer is gs,
		Map of Type is subst: Map(),
		Map of Boolean is tplParams: Map(),
		String is selfTemplateName: '',
		String is selfSpecName: '',
		Boolean is omitMethodBodies: false
	){
		:gs: gs;
		:subst: subst;
		:tplParams: tplParams;
		:selfTemplateName: selfTemplateName;
		:selfSpecName: selfSpecName;
		:omitMethodBodies: omitMethodBodies;
	}

	## Transforms a structured [Type] AST node directly over its [params] array.
	Function of Type is transformType(Type is t){
		if { t:isReadOnly() && t:params:length() >= 1 } then {
			return Type:readOnly(inner: :transformType(t: t:params:get(index: 0)));
		}
		if { t:isQueue() && t:params:length() >= 1 } then {
			return Type:queue(elem: :transformType(t: t:params:get(index: 0)));
		}
		if { t:isAtomic() && t:params:length() >= 1 } then {
			return Type:atomic(scalar: :transformType(t: t:params:get(index: 0)));
		}
		if { t:isLocked() && t:params:length() >= 1 } then {
			return Type:locked(inner: :transformType(t: t:params:get(index: 0)));
		}
		if { t:name == '' } then { return Type(name: ''); }
		if { subst:has(key: t:name) && t:params:length() == 0 } then {
			local Type is mapped: gs:cloneType(t: subst:get(key: t:name, default: t));
			return GenericAstTransformer(gs: gs, tplParams: tplParams):transformType(t: mapped);
		}
		local [Type] is newParams: [];
		times t:params:length() { (Int is i)
			newParams:push(item: :transformType(t: t:params:get(index: i)));
		}
		local String is bName: t:name;
		if { subst:has(key: bName) } then {
			bName: subst:get(key: bName, default: t):name;
		}
		local String is tplKey: gs:resolveTemplateKey(name: bName);
		if { tplKey != '' } then {
			local ClassInfo is tpl: gs:findTemplate(key: tplKey);
			if { newParams:length() > 0 && newParams:length() < tpl:typeParams:length() && tpl:typeParamDefaults:length() == tpl:typeParams:length() } then {
				newParams: tpl:expandTypeArgs(supplied: newParams);
			}
			if { newParams:length() == tpl:typeParams:length() && newParams:length() > 0 } then {
				if { bName == 'List' && selfTemplateName == 'Array' } then {
					gs:bareTemplateUsed:set(key: 'List', value: true);
					return Type(name: 'List');
				}
				if { gs:areAllConcreteTypes(types: newParams, tplParams: tplParams) } then {
					local String is mangled: gs:ensureSpecialized(baseName: tplKey, typeArgs: newParams);
					return Type(name: mangled);
				}
			}
			if { bName == selfTemplateName && selfSpecName != '' && newParams:length() == 0 } then {
				return Type(name: selfSpecName);
			}
			if { newParams:length() == 0 } then {
				gs:bareTemplateUsed:set(key: bName, value: true);
			}
		}
		local Type is outT: gs:makeType(name: bName, params: newParams);
		if { t:hasFnParams } then {
			local [Type] is nfp: [];
			times t:fnParams:length() { (Int is fi)
				nfp:push(item: :transformType(t: t:fnParams:get(index: fi)));
			}
			outT:fnParams: nfp;
			outT:hasFnParams: true;
		}
		return outT;
	}

	local Function of Boolean is isConcreteSemType(SemType is st){
		return match(on: st, when: [
			SemType:Empty: { false },
			SemType:Prim: local Function of Boolean(Primitive is kind){ return kind != Primitive:VOID; },
			SemType:StrView: { true },
			SemType:ArrayOf: local Function of Boolean(SemType is elem){
				if { elem:isEmpty() } then { return true; }
				return :isConcreteSemType(st: elem);
			},
			SemType:ListOf: local Function of Boolean(SemType is elem){
				if { elem:isEmpty() } then { return true; }
				return :isConcreteSemType(st: elem);
			},
			SemType:MapOf: local Function of Boolean(SemType is key, SemType is val){
				if { key:isEmpty() || val:isEmpty() } then { return true; }
				return :isConcreteSemType(st: key) && :isConcreteSemType(st: val);
			},
			SemType:FnOf: local Function of Boolean(SemType is ret, [SemType] is fp, Boolean is hp){
				if { !ret:isEmpty() && !ret:isVoid() && !:isConcreteSemType(st: ret) } then {
					return false;
				}
				if { hp } then {
					local Int is fi: 0;
					while { fi < fp:length() } {
						if { !:isConcreteSemType(st: fp:get(index: fi)) } then { return false; }
						fi++;
					}
				}
				return true;
			},
			SemType:Named: local Function of Boolean([String] is path, [SemType] is params){
				local String is nm: if({ path:length() == 1 }, { path:get(index: 0) }, { st:baseName() });
				if { nm == '' || nm == 'Void' || tplParams:has(key: nm) || (!gs:seenClassNames:has(key: nm) && !gs:templates:has(key: nm)) } then {
					return false;
				}
				local Int is i: 0;
				while { i < params:length() } {
					if { !:isConcreteSemType(st: params:get(index: i)) } then {
						return false;
					}
					i++;
				}
				return true;
			},
			SemType:UnionOf: local Function of Boolean([SemType] is members){
				local Int is i: 0;
				while { i < members:length() } {
					if { !:isConcreteSemType(st: members:get(index: i)) } then {
						return false;
					}
					i++;
				}
				return members:length() > 0;
			},
			SemType:ReadOnlyOf: local Function of Boolean(SemType is inner){
				return :isConcreteSemType(st: inner);
			},
			SemType:QueueOf: local Function of Boolean(SemType is elem){
				return :isConcreteSemType(st: elem);
			},
			SemType:AtomicOf: local Function of Boolean(SemType is scalar){
				return :isConcreteSemType(st: scalar);
			},
			SemType:LockedOf: local Function of Boolean(SemType is inner){
				return :isConcreteSemType(st: inner);
			}
		]);
	}

	## Transforms a [SemType] directly without round-tripping through AST [Type] nodes.
	## Non-template, non-substituted primitives and named classes return [st] unchanged
	## with zero allocations.
	Function of SemType is transformSemType(SemType is st){
		return match(on: st, when: [
			SemType:Empty: { st },
			SemType:Prim: local Function of SemType(Primitive is kind){ return st; },
			SemType:StrView: { st },
			SemType:ArrayOf: local Function of SemType(SemType is elem){
				if { elem:isEmpty() } then {
					if { selfTemplateName == 'Array' && selfSpecName != '' } then {
						return gs:cachedNamedSemType(name: selfSpecName);
					}
					if { gs:templates:has(key: 'Array') } then {
						gs:bareTemplateUsed:set(key: 'Array', value: true);
					}
					return st;
				}
				local SemType is ne: :transformSemType(st: elem);
				if { gs:templates:has(key: 'Array') } then {
					local ClassInfo is tpl: gs:templates:get(key: 'Array', default: ClassInfo(name: '', baseClass: '', members: []));
					if { tpl:typeParams:length() == 1 && :isConcreteSemType(st: ne) } then {
						local String is mangled: gs:ensureSpecialized(baseName: 'Array', typeArgs: [ne:toAstType()]);
						return gs:cachedNamedSemType(name: mangled);
					}
				}
				return SemType:ArrayOf(elem: ne);
			},
			SemType:ListOf: local Function of SemType(SemType is elem){
				if { elem:isEmpty() } then {
					if { selfTemplateName == 'List' && selfSpecName != '' } then {
						return gs:cachedNamedSemType(name: selfSpecName);
					}
					if { gs:templates:has(key: 'List') } then {
						gs:bareTemplateUsed:set(key: 'List', value: true);
					}
					return st;
				}
				local SemType is ne: :transformSemType(st: elem);
				if { gs:templates:has(key: 'List') } then {
					local ClassInfo is tpl: gs:templates:get(key: 'List', default: ClassInfo(name: '', baseClass: '', members: []));
					if { tpl:typeParams:length() == 1 } then {
						if { selfTemplateName == 'Array' } then {
							gs:bareTemplateUsed:set(key: 'List', value: true);
							return SemTypes:BARE_LIST;
						}
						if { :isConcreteSemType(st: ne) } then {
							local String is mangled: gs:ensureSpecialized(baseName: 'List', typeArgs: [ne:toAstType()]);
							return gs:cachedNamedSemType(name: mangled);
						}
					}
				}
				return SemType:ListOf(elem: ne);
			},
			SemType:MapOf: local Function of SemType(SemType is key, SemType is val){
				if { key:isEmpty() || val:isEmpty() } then {
					if { selfTemplateName == 'Map' && selfSpecName != '' } then {
						return gs:cachedNamedSemType(name: selfSpecName);
					}
					if { gs:templates:has(key: 'Map') } then {
						gs:bareTemplateUsed:set(key: 'Map', value: true);
					}
					return st;
				}
				local SemType is nk: :transformSemType(st: key);
				local SemType is nv: :transformSemType(st: val);
				if { gs:templates:has(key: 'Map') } then {
					local ClassInfo is tpl: gs:templates:get(key: 'Map', default: ClassInfo(name: '', baseClass: '', members: []));
					if { tpl:typeParams:length() == 2 && :isConcreteSemType(st: nk) && :isConcreteSemType(st: nv) } then {
						local String is mangled: gs:ensureSpecialized(baseName: 'Map', typeArgs: [nk:toAstType(), nv:toAstType()]);
						return gs:cachedNamedSemType(name: mangled);
					}
				}
				return SemType:MapOf(key: nk, val: nv);
			},
			SemType:FnOf: local Function of SemType(SemType is ret, [SemType] is fp, Boolean is hp){
				local SemType is nr: if({ ret:isEmpty() || ret:isVoid() }, { ret }, { :transformSemType(st: ret) });
				if { !hp } then {
					if { ret:isEmpty() || ret:isVoid() } then { return st; }
					return SemType:FnOf(ret: nr, fnParams: [], hasFnParams: false);
				}
				local [SemType] is nfp: [];
				times fp:length() { (Int is fi)
					nfp:push(item: :transformSemType(st: fp:get(index: fi)));
				}
				return SemType:FnOf(ret: nr, fnParams: nfp, hasFnParams: true);
			},
			SemType:Named: local Function of SemType([String] is path, [SemType] is params){
				local String is bName: if({ path:length() == 1 }, { path:get(index: 0) }, { st:baseName() });
				if { params:length() == 0 } then {
					if { !subst:has(key: bName) && !gs:templates:has(key: bName) } then {
						return st;
					}
					if { subst:has(key: bName) } then {
						local Type is mapped: gs:cloneType(t: subst:get(key: bName, default: Type(name: bName)));
						local Type is tr: GenericAstTransformer(gs: gs, tplParams: tplParams):transformType(t: mapped);
						return gs:cachedSemType(t: tr);
					}
					if { bName == selfTemplateName && selfSpecName != '' } then {
						return gs:cachedNamedSemType(name: selfSpecName);
					}
					gs:bareTemplateUsed:set(key: bName, value: true);
					return st;
				}
				local [SemType] is newParams: [];
				times params:length() { (Int is i)
					newParams:push(item: :transformSemType(st: params:get(index: i)));
				}
				local [String] is newPath: path;
				if { subst:has(key: bName) } then {
					bName: subst:get(key: bName, default: Type(name: bName)):name;
					newPath: [bName];
				}
				local String is tplKey: gs:resolveTemplateKey(name: bName);
				if { tplKey != '' } then {
					local ClassInfo is tpl: gs:findTemplate(key: tplKey);
					if { newParams:length() == tpl:typeParams:length() } then {
						local Boolean is allC: true;
						local Int is ci: 0;
						while { ci < newParams:length() && allC } {
							if { !:isConcreteSemType(st: newParams:get(index: ci)) } then {
								allC: false;
							}
							ci++;
						}
						if { allC } then {
							local [Type] is astArgs: [];
							times newParams:length() { (Int is ai)
								astArgs:push(item: newParams:get(index: ai):toAstType());
							}
							local String is mangled: gs:ensureSpecialized(baseName: tplKey, typeArgs: astArgs);
							return gs:cachedNamedSemType(name: mangled);
						}
					}
				}
				return SemType:Named(path: newPath, params: newParams);
			},
			SemType:UnionOf: local Function of SemType([SemType] is members){
				local [SemType] is newMems: [];
				times members:length() { (Int is i)
					newMems:push(item: :transformSemType(st: members:get(index: i)));
				}
				return SemType:UnionOf(members: newMems);
			},
			SemType:ReadOnlyOf: local Function of SemType(SemType is inner){
				return SemType:ReadOnlyOf(inner: :transformSemType(st: inner):unwrapReadOnly());
			},
			SemType:QueueOf: local Function of SemType(SemType is elem){
				return SemType:QueueOf(elem: :transformSemType(st: elem):unwrapReadOnly());
			},
			SemType:AtomicOf: local Function of SemType(SemType is scalar){
				return SemType:AtomicOf(scalar: :transformSemType(st: scalar));
			},
			SemType:LockedOf: local Function of SemType(SemType is inner){
				return SemType:LockedOf(inner: :transformSemType(st: inner));
			}
		]);
	}

	## Substitutes a single class/type-param identifier using [subst] without string parsing.
	local Function of String is transformClassName(String is s){
		if { s == '' } then { return ''; }
		if { subst:has(key: s) } then {
			local Type is subT: :transformType(t: subst:get(key: s, default: Type(name: s)));
			return gs:cachedSemType(t: subT):toKey();
		}
		return s;
	}

	Function of Parameter is transformParam(Parameter is p){
		local Type is newPT: :transformType(t: p:paramType);
		local Parameter is np: (name: p:name, paramType: newPT);
		np:isVariadic: p:isVariadic;
		if { p:hasDefault } then {
			np:setDefault(expr: :transformExpr(expr: p:defaultExpr));
		}
		return np;
	}

	Function of [Statement] is transformStmts([Statement] is stmts){
		local [Statement] is out: [];
		times stmts:length() { (Int is i)
			out:push(item: :transformStmt(stmt: stmts:get(index: i)));
		}
		return out;
	}

	Function of Statement is transformStmt(Statement is stmt){
		local Int is ln: stmt:line;
		local Statement is res: match(on: stmt, when: [
			Statement:VarDecl: local Function of Statement([String] is mods, Type is vt, String is vn, Expression is ie, Boolean is hi){
				local Type is nvt: :transformType(t: vt);
				local Expression is nie: if({ hi }, { :transformExpr(expr: ie) }, { Expression:Unknown });
				# Bare nested-variant construction (`local Maybe2 of String is
				# n: Maybe2:None;`): the init path names the TEMPLATE's
				# variant while the declared type grounds the instantiation —
				# rewrite the head so the emitter constructs the SPEC class's
				# variant (concrete layout, matching typename).
				if { hi && nvt:name != '' && vt:name != nvt:name } then {
					match nie when [
						Expression:Path: local Function([String] is psegs){
							if { psegs:length() >= 2 && vt:name != '' && psegs:get(index: 0) == vt:name } then {
								local [String] is nsegs: [nvt:name];
								local Int is psi: 1;
								while { psi < psegs:length() } {
									nsegs:push(item: psegs:get(index: psi));
									psi++;
								}
								nie: Expression:Path(segments: nsegs);
								nie:setSemType(st: gs:cachedSemType(t: nvt));
							}
						}
					] default {}
				}
				return Statement:VarDecl(modifiers: mods, varType: nvt, varName: vn, initExpr: nie, hasInit: hi);
			},
			Statement:Assign: local Function of Statement(Expression is at, Expression is av){
				return Statement:Assign(
					assignTarget: :transformExpr(expr: at),
					assignValue: :transformExpr(expr: av)
				);
			},
			Statement:Return: local Function of Statement(Expression is re, Boolean is hr){
				local Expression is nre: if({ hr }, { :transformExpr(expr: re) }, { Expression:Unknown });
				return Statement:Return(returnExpr: nre, hasReturnExpr: hr);
			},
			Statement:Expr: local Function of Statement(Expression is es){
				return Statement:Expr(exprStmt: :transformExpr(expr: es));
			},
			Statement:Forward: local Function of Statement([NamedArg] is fargs){
				local [NamedArg] is nf: [];
				times fargs:length() { (Int is fi)
					local NamedArg is na: fargs:get(index: fi);
					nf:push(item: NamedArg(name: na:name, value: :transformExpr(expr: na:value)));
				}
				return Statement:Forward(forwardArgs: nf);
			},
			else: { stmt }
		]);
		res:setLine(line: ln, col: stmt:col);
		return res;
	}

	local Function of Type is extractBoundFromTypePair(Type is pat, Type is conc, String is tpName){
		if { pat:name == tpName && pat:params:length() == 0 } then {
			return conc;
		}
		if { pat:isReadOnly() && pat:params:length() >= 1 } then {
			local Type is cInner: if({ conc:isReadOnly() && conc:params:length() >= 1 }, { conc:params:get(index: 0) }, { conc });
			return extractBoundFromTypePair(pat: pat:params:get(index: 0), conc: cInner, tpName: tpName);
		}
		if { pat:isQueue() && pat:params:length() >= 1 && conc:isQueue() && conc:params:length() >= 1 } then {
			return extractBoundFromTypePair(pat: pat:params:get(index: 0), conc: conc:params:get(index: 0), tpName: tpName);
		}
		if { conc:params:length() == 0 && pat:params:length() > 0 && gs:specClassArgsMap:has(key: conc:name) } then {
			local [Type] is emptyT: [];
			local [Type] is specArgs: gs:specClassArgsMap:get(key: conc:name, default: emptyT);
			if { specArgs:length() == pat:params:length() } then {
				local Int is si: 0;
				while { si < pat:params:length() } {
					local Type is sr: extractBoundFromTypePair(pat: pat:params:get(index: si), conc: specArgs:get(index: si), tpName: tpName);
					if { sr:name != '' } then { return sr; }
					si++;
				}
			}
		}
		if { pat:params:length() == conc:params:length() && pat:params:length() > 0 } then {
			local Int is i: 0;
			while { i < pat:params:length() } {
				local Type is r: extractBoundFromTypePair(pat: pat:params:get(index: i), conc: conc:params:get(index: i), tpName: tpName);
				if { r:name != '' } then { return r; }
				i++;
			}
		}
		if { pat:hasFnParams && conc:hasFnParams && pat:fnParams:length() == conc:fnParams:length() } then {
			local Int is fi: 0;
			while { fi < pat:fnParams:length() } {
				local Type is fr: extractBoundFromTypePair(pat: pat:fnParams:get(index: fi), conc: conc:fnParams:get(index: fi), tpName: tpName);
				if { fr:name != '' } then { return fr; }
				fi++;
			}
		}
		return Type(name: '');
	}

	local Function of Type is inferGenericMethodArgType(Member is gm, String is tpName, [NamedArg] is nargs){
		local Type is boundType: (name: '');
		local Int is pi: 0;
		while { pi < gm:params:length() && boundType:name == '' } {
			local Parameter is p: gm:params:get(index: pi);
			local NamedArg is na: (name: '', value: Expression:Unknown);
			local Boolean is hasNa: false;
			times nargs:length() { (Int is ni)
				local NamedArg is cand: nargs:get(index: ni);
				if { cand:name == p:name && p:name != '' } then {
					na: cand;
					hasNa: true;
				}
			}
			if { !hasNa && pi < nargs:length() && nargs:get(index: pi):name == '' } then {
				na: nargs:get(index: pi);
				hasNa: true;
			}
			if { hasNa } then {
				if { p:paramType:name == 'Function' && p:paramType:params:length() > 0 } then {
					local Type is pRet: p:paramType:params:get(index: 0);
					if { pRet:name == tpName } then {
						match na:value when [
							Expression:AnonFn: local Function(Type is fnRet, [Parameter] is _ps, [Statement] is _bd){
								if { fnRet:name == 'Function' && fnRet:params:length() > 0 } then {
									boundType: fnRet:params:get(index: 0);
								} else {
									if { fnRet:name != '' && fnRet:name != 'Void' && fnRet:name != 'Function' } then {
										boundType: fnRet;
									}
								}
							}
						] default {}
						local SemType is naSem: na:value:getSemType();
						if { boundType:name == '' && naSem:hasFunctionReturn() } then {
							boundType: naSem:functionReturn():toAstType();
						}
					}
				}
				local SemType is naSem2: na:value:getSemType();
				if { boundType:name == '' && p:paramType:name == tpName && !naSem2:isEmpty() && !naSem2:isVoid() } then {
					boundType: naSem2:toAstType();
				}
				if { boundType:name == '' && !naSem2:isEmpty() } then {
					boundType: extractBoundFromTypePair(pat: p:paramType, conc: naSem2:unwrapReadOnly():toAstType(), tpName: tpName);
				}
				if { boundType:name == '' } then {
					match na:value when [
						Expression:AnonClass: local Function(ClassInfo is aCls, [NamedArg] is _inArgs){
							times aCls:baseTypeNodes:length() { (Int is bi)
								if { boundType:name == '' } then {
									boundType: extractBoundFromTypePair(pat: p:paramType, conc: aCls:baseTypeNodes:get(index: bi), tpName: tpName);
								}
							}
						}
					] default {}
				}
			}
			pi++;
		}
		return boundType;
	}

	Function of Expression is transformExpr(Expression is expr){
		local Int is ln: expr:line;
		local SemType is newResSem: :transformSemType(st: expr:getSemType());
		local Expression is res: match(on: expr, when: [
			Expression:StringLit: local Function of Expression(String is v){ return Expression:StringLit(value: v); },
			Expression:NumberLit: local Function of Expression(Int is v, String is t){ return Expression:NumberLit(value: v, text: t); },
			Expression:FloatLit: local Function of Expression(String is t){ return Expression:FloatLit(text: t); },
			Expression:BoolLit: local Function of Expression(Boolean is v){ return Expression:BoolLit(value: v); },
			Expression:Ident: local Function of Expression(String is name){ return Expression:Ident(name: name); },
			Expression:Path: local Function of Expression([String] is segs){
				local Expression is np: Expression:Path(segments: segs);
				if { expr:pathRootType != '' } then {
					np:pathRootType: :transformClassName(s: expr:pathRootType);
				}
				return np;
			},
			Expression:ArrayLit: local Function of Expression([Expression] is items){
				local [Expression] is nitems: [];
				times items:length() { (Int is i)
					nitems:push(item: :transformExpr(expr: items:get(index: i)));
				}
				return Expression:ArrayLit(items: nitems);
			},
			Expression:MapLit: local Function of Expression([Expression] is keys, [Expression] is vals){
				local [Expression] is nkeys: [];
				local [Expression] is nvals: [];
				times keys:length() { (Int is i)
					nkeys:push(item: :transformExpr(expr: keys:get(index: i)));
					nvals:push(item: :transformExpr(expr: vals:get(index: i)));
				}
				return Expression:MapLit(keys: nkeys, values: nvals);
			},
			Expression:Cast: local Function of Expression(Expression is inner, String is target, [Expression] is args){
				local Expression is ninner: :transformExpr(expr: inner);
				local Boolean is isFmtTarget: target == 'Hex' || target == 'Bin' || target == 'Oct';
				local String is ntarget: if({ isFmtTarget }, { target }, {
					if({ !newResSem:isEmpty() }, { newResSem:toKey() }, { :transformClassName(s: target) })
				});
				local [Expression] is nargs: [];
				times args:length() { (Int is i)
					nargs:push(item: :transformExpr(expr: args:get(index: i)));
				}
				local Expression is ncast: Expression:Cast(inner: ninner, target: ntarget, args: nargs);
				if { !expr:castTargetType:isEmpty() } then {
					ncast:castTargetType: :transformType(t: expr:castTargetType);
				}
				return ncast;
			},
			Expression:FieldAccess: local Function of Expression(Expression is target, String is fname){
				return Expression:FieldAccess(
					target: :transformExpr(expr: target),
					fieldName: fname
				);
			},
			Expression:Index: local Function of Expression(Expression is target, Expression is idx){
				return Expression:Index(
					target: :transformExpr(expr: target),
					index: :transformExpr(expr: idx)
				);
			},
			Expression:Binary: local Function of Expression(String is op, Expression is l, Expression is r){
				return Expression:Binary(
					op: op,
					left: :transformExpr(expr: l),
					right: :transformExpr(expr: r)
				);
			},
			Expression:Unary: local Function of Expression(String is op, Expression is opnd){
				return Expression:Unary(
					op: op,
					operand: :transformExpr(expr: opnd)
				);
			},
			Expression:AnonFn: local Function of Expression(Type is rt, [Parameter] is ps, [Statement] is bd){
				local Type is nrt: :transformType(t: rt);
				local [Parameter] is nps: [];
				times ps:length() { (Int is pi)
					nps:push(item: :transformParam(p: ps:get(index: pi)));
				}
				local [Statement] is nbd: :transformStmts(stmts: bd);
				local Expression is nfn: Expression:AnonFn(returnType: nrt, params: nps, body: nbd);
				nfn:isConcurrentTask: expr:isConcurrentTask;
				return nfn;
			},
			Expression:AnonClass: local Function of Expression(ClassInfo is anonCls, [NamedArg] is inputArgs){
				local [NamedArg] is nArgs: [];
				times inputArgs:length() { (Int is ai)
					local NamedArg is ia: inputArgs:get(index: ai);
					nArgs:push(item: NamedArg(name: ia:name, value: :transformExpr(expr: ia:value)));
				}
				return Expression:AnonClass(cls: anonCls, inputArgs: nArgs);
			},
			Expression:Call: local Function of Expression(CallData is call){
				return transformCallExpr(call: call, ln: ln, newResSemIn: newResSem);
			},
			else: { expr }
		]);
		copyExprMetadata(expr: expr, res: res, ln: ln, newResSem: newResSem);
		return res;
	}

	local Function is copyExprMetadata(Expression is expr, Expression is res, Int is ln, SemType is newResSem){
		res:setLine(line: ln);
		res:col: expr:col;
		res:length: expr:length;
		if { expr:pathRootType != '' } then {
			res:pathRootType: :transformClassName(s: expr:pathRootType);
		}
		res:parenthesized: expr:parenthesized;
		if { expr:methodRefName != '' } then {
			res:methodRefOwner: :transformClassName(s: expr:methodRefOwner);
			res:methodRefName: expr:methodRefName;
			res:methodRefOverload: expr:methodRefOverload;
			res:methodRefIsHeld: expr:methodRefIsHeld;
			res:methodRefIsCtor: expr:methodRefIsCtor;
			res:isSysAbiFnPtr: expr:isSysAbiFnPtr;
			res:methodRefBoundArity: expr:methodRefBoundArity;
		}
		if { expr:implicitCtorType != '' } then {
			local String is nIcType: :transformClassName(s: expr:implicitCtorType);
			local String is icTplKey: gs:resolveTemplateKey(name: expr:implicitCtorType);
			if { icTplKey != '' } then {
				local String is newResBase: newResSem:baseName();
				local String is icPref: gs:templateManglePrefix(key: icTplKey);
				if { newResBase:startsWith(prefix: icPref . '__') } then {
					nIcType: newResBase;
				}
			}
			res:implicitCtorType: nIcType;
			res:implicitCtorOverload: expr:implicitCtorOverload;
			res:implicitCtorInnerSem: :transformSemType(st: expr:implicitCtorInnerSem);
			res:setSemType(st: newResSem);
		} else {
			if { res:getSemType():isEmpty() } then {
				res:setSemType(st: newResSem);
			}
		}
	}

	local Function of Expression is transformCallExpr(CallData is call, Int is ln, SemType is newResSemIn){
		local SemType is newResSem: newResSemIn;
		local Expression is ntarget: Expression:Unknown;
		local Boolean is targetRewritten: false;
		if { call:name == 'init' } then {
			match call:target when [
				Expression:Ident: local Function(String is tname){
					local String is tKey: gs:resolveTemplateKey(name: tname);
					if { tKey != '' } then {
						local String is newResBase: newResSem:baseName();
						local String is tPref: gs:templateManglePrefix(key: tKey);
						if { newResBase:startsWith(prefix: tPref . '__') } then {
							ntarget: Expression:Ident(name: newResBase);
							ntarget:setLine(line: ln);
							ntarget:setSemType(st: newResSem);
							targetRewritten: true;
						} else {
							if { tname == selfTemplateName && selfSpecName != '' } then {
								local SemType is selfSem: gs:cachedNamedSemType(name: selfSpecName);
								ntarget: Expression:Ident(name: selfSpecName);
								ntarget:setLine(line: ln);
								ntarget:setSemType(st: selfSem);
								newResSem: selfSem;
								targetRewritten: true;
							}
						}
					}
				}
			] default {}
		}
		if { !targetRewritten } then {
			ntarget: transformExpr(expr: call:target);
			match ntarget when [
				Expression:Ident: local Function(String is tname){
					local String is tKey: gs:resolveTemplateKey(name: tname);
					if { tKey != '' } then {
						local String is newResBase: newResSem:baseName();
						local String is tPref: gs:templateManglePrefix(key: tKey);
						if { newResBase:startsWith(prefix: tPref . '__') } then {
							ntarget: Expression:Ident(name: newResBase);
							ntarget:setLine(line: ln);
							ntarget:setSemType(st: newResSem);
						} else {
							if { tname == selfTemplateName && selfSpecName != '' } then {
								local SemType is selfSem: gs:cachedNamedSemType(name: selfSpecName);
								ntarget: Expression:Ident(name: selfSpecName);
								ntarget:setLine(line: ln);
								ntarget:setSemType(st: selfSem);
								if { call:name == 'init' } then { newResSem: selfSem; }
							}
						}
					}
				},
				Expression:Path: local Function([String] is psegs){
					ntarget: rewritePathCallTarget(orig: ntarget, psegs: psegs, ln: ln, newResSem: newResSem);
				}
			] default {}
		}
		local [NamedArg] is nargs: [];
		times call:args:length() { (Int is ai)
			local NamedArg is na: call:args:get(index: ai);
			nargs:push(item: NamedArg(name: na:name, value: transformExpr(expr: na:value)));
		}
		local String is callName: call:name;
		local Int is ovIdx: call:overloadIndex;
		local String is recvCls: if({ call:bareProvider != '' }, { call:bareProvider }, { ntarget:getSemType():toKey() });
		if { recvCls == '' || recvCls == ':' } then { recvCls: gs:curOwnerClassName; }
		local [String] is gmPair: resolveGenericMethodKey(recvCls: recvCls, callName: callName);
		local String is gmOwner: gmPair:get(index: 0);
		local String is gmKey: gmPair:get(index: 1);
		if { gs:genericMethods:has(key: gmKey) } then {
			local Member is gm: gs:genericMethods:get(key: gmKey, default: Member(kind: MemberKind:METHOD));
			local [String] is emptyTps: [];
			local [String] is tpNames: gs:genericMethodTypeParams:get(key: gmKey, default: emptyTps);
			local [Type] is boundTypes: inferAllGenericMethodArgTypes(gm: gm, tpNames: tpNames, nargs: nargs);
			if { boundTypes:length() == 0 && !gmKey:endsWith(suffix: 'Typed') && gs:genericMethods:has(key: gmKey . 'Typed') } then {
				gmKey: gmKey . 'Typed';
				gm: gs:genericMethods:get(key: gmKey, default: Member(kind: MemberKind:METHOD));
				tpNames: gs:genericMethodTypeParams:get(key: gmKey, default: emptyTps);
				boundTypes: inferAllGenericMethodArgTypes(gm: gm, tpNames: tpNames, nargs: nargs);
			}
			local [Type] is specBounds: [];
			if { boundTypes:length() > 0 && boundTypes:length() == tpNames:length() } then {
				specBounds: collectConcreteSpecBounds(boundTypes: boundTypes);
			}
			if { specBounds:length() > 0 && specBounds:length() == tpNames:length() } then {
				callName: gs:ensureSpecializedMethod(ownerClassName: gmOwner, methodName: gm:name, argTypes: specBounds);
				newResSem: computeSpecializedReturnSem(gm: gm, tpNames: tpNames, specBounds: specBounds, fallbackSem: newResSem);
			}
			ovIdx: 0;
		}
		local CallData is ncall: (target: ntarget, name: callName, args: nargs);
		ncall:bareProvider: call:bareProvider;
		ncall:isBareCall: call:isBareCall;
		ncall:scopedRemainder: call:scopedRemainder;
		ncall:overloadIndex: ovIdx;
		local Expression is callRes: Expression:Call(call: ncall);
		callRes:setSemType(st: newResSem);
		return callRes;
	}

	local Function of Expression is rewritePathCallTarget(Expression is orig, [String] is psegs, Int is ln, SemType is newResSem){
		if { psegs:length() == 0 } then { return orig; }
		local String is phead: psegs:get(index: 0);
		local String is pKey: gs:resolveTemplateKey(name: phead);
		if { pKey == '' && !(phead == selfTemplateName && selfSpecName != '') } then { return orig; }
		local String is newResBase: newResSem:baseName();
		local String is specHead: '';
		local String is pPref: if({ pKey != '' }, { gs:templateManglePrefix(key: pKey) }, { phead });
		if { newResBase:startsWith(prefix: pPref . '__') } then {
			specHead: newResBase;
		} else {
			if { phead == selfTemplateName && selfSpecName != '' } then { specHead: selfSpecName; }
		}
		if { specHead == '' } then { return orig; }
		local [String] is nsegs: [specHead];
		local Int is si: 1;
		while { si < psegs:length() } {
			nsegs:push(item: psegs:get(index: si));
			si++;
		}
		local Expression is res: Expression:Path(segments: nsegs);
		res:setLine(line: ln);
		res:setSemType(st: newResSem);
		return res;
	}

	local Function of [String] is resolveGenericMethodKey(String is recvCls, String is callName){
		local String is resolvedRecv: gs:resolveGenericMethodOwner(recvCls: recvCls);
		local String is gmOwner: resolvedRecv;
		local String is gmKey: "{{resolvedRecv}}:{{callName}}";
		if { !gs:genericMethods:has(key: gmKey) && gs:genericMethods:has(key: gmKey . 'Typed') } then {
			gmKey: gmKey . 'Typed';
		}
		if { !gs:genericMethods:has(key: gmKey) && resolvedRecv != recvCls } then {
			gmOwner: recvCls;
			gmKey: "{{recvCls}}:{{callName}}";
			if { !gs:genericMethods:has(key: gmKey) && gs:genericMethods:has(key: gmKey . 'Typed') } then {
				gmKey: gmKey . 'Typed';
			}
		}
		if { !gs:genericMethods:has(key: gmKey) && gs:specBaseMap:has(key: recvCls) } then {
			local String is baseRecv: gs:specBaseMap:get(key: recvCls, default: '');
			gmOwner: recvCls;
			if { gs:genericMethods:has(key: "{{baseRecv}}:{{callName}}") } then {
				gmKey: "{{baseRecv}}:{{callName}}";
			} else {
				if { gs:genericMethods:has(key: "{{baseRecv}}:{{callName}}Typed") } then {
					gmKey: "{{baseRecv}}:{{callName}}Typed";
				}
			}
		}
		return [gmOwner, gmKey];
	}

	local Function of [Type] is inferAllGenericMethodArgTypes(Member is gm, [String] is tpNames, [NamedArg] is nargs){
		if { tpNames:length() == 0 } then { return []; }
		local [Type] is boundTypes: [];
		local Int is tpi: 0;
		while { tpi < tpNames:length() } {
			local Type is bt: inferGenericMethodArgType(gm: gm, tpName: tpNames:get(index: tpi), nargs: nargs);
			if { bt:name == '' } then { return []; }
			boundTypes:push(item: bt);
			tpi++;
		}
		return boundTypes;
	}

	local Function of [Type] is collectConcreteSpecBounds([Type] is boundTypes){
		local [Type] is specBounds: [];
		local Int is ci: 0;
		while { ci < boundTypes:length() } {
			local Type is cb: boundTypes:get(index: ci);
			if { !gs:isConcreteType(t: cb, tplParams: tplParams) } then { return []; }
			specBounds:push(item: transformType(t: cb));
			ci++;
		}
		return specBounds;
	}

	local Function of SemType is computeSpecializedReturnSem(Member is gm, [String] is tpNames, [Type] is specBounds, SemType is fallbackSem){
		local Map of Type is retSubst: Map();
		times tpNames:length() { (Int is ri)
			retSubst:set(key: tpNames:get(index: ri), value: specBounds:get(index: ri));
		}
		local GenericAstTransformer is retTx: (
			gs: gs, subst: retSubst, tplParams: tplParams, selfTemplateName: selfTemplateName, selfSpecName: selfSpecName
		);
		local Type is specRet: retTx:transformType(t: gm:memberType);
		if { specRet:name == 'Function' && specRet:params:length() > 0 } then {
			return gs:cachedSemType(t: specRet:params:get(index: 0));
		}
		if { specRet:name != '' } then { return gs:cachedSemType(t: specRet); }
		return fallbackSem;
	}

	local Function of Boolean is stmtsHaveCallerControl([Statement] is stmts){
		local Boolean is hit: false;
		times stmts:length() { (Int is i)
			if { !hit } then {
				match stmts:get(index: i) when [
					Statement:VarDecl: local Function([String] is _m, Type is _t, String is _n, Expression is ie, Boolean is hi){
						if { hi && exprHasCallerControl(expr: ie) } then { hit: true; }
					},
					Statement:Assign: local Function(Expression is tg, Expression is ve){
						if { exprHasCallerControl(expr: tg) || exprHasCallerControl(expr: ve) } then { hit: true; }
					},
					Statement:Return: local Function(Expression is re, Boolean is hr){
						if { hr && exprHasCallerControl(expr: re) } then { hit: true; }
					},
					Statement:Expr: local Function(Expression is e){
						if { exprHasCallerControl(expr: e) } then { hit: true; }
					},
					else: {}
				]
			}
		}
		return hit;
	}

	local Function of Boolean is exprHasCallerControl(Expression is expr){
		return match(on: expr, when: [
			Expression:Call: local Function of Boolean(CallData is cd){
				if { cd:name == 'returnCaller' || cd:name == 'breakLoop' || cd:name == 'continueLoop' } then {
					return true;
				}
				if { !cd:isBareCall && exprHasCallerControl(expr: cd:target) } then { return true; }
				local Boolean is hit: false;
				times cd:args:length() { (Int is ai)
					if { !hit && exprHasCallerControl(expr: cd:args:get(index: ai):value) } then { hit: true; }
				}
				return hit;
			},
			Expression:AnonFn: local Function of Boolean(Type is _rt, [Parameter] is _ps, [Statement] is body){
				return stmtsHaveCallerControl(stmts: body);
			},
			Expression:MapLit: local Function of Boolean([Expression] is ks, [Expression] is vs){
				local Boolean is hit: false;
				times vs:length() { (Int is i)
					if { !hit && exprHasCallerControl(expr: vs:get(index: i)) } then { hit: true; }
				}
				return hit;
			},
			Expression:Cast: local Function of Boolean(Expression is inner, String is _t, [Expression] is _a){
				return exprHasCallerControl(expr: inner);
			},
			Expression:Binary: local Function of Boolean(String is _op, Expression is l, Expression is r){
				return exprHasCallerControl(expr: l) || exprHasCallerControl(expr: r);
			},
			Expression:Unary: local Function of Boolean(String is _op, Expression is op){
				return exprHasCallerControl(expr: op);
			},
			else: { false }
		]);
	}

	Function of Member is transformMember(Member is m){
		if { m:name == 'using' || m:name == 'namespace' || m:name == 'castable' } then {
			return m;
		}
		local Member is nm: (kind: m:kind);
		nm:setLine(line: m:line);
		nm:setSourceFile(file: m:sourceFile);
		nm:name: m:name;
		nm:modifiers: m:modifiers;
		if { m:kind == MemberKind:FIELD } then {
			nm:memberType: :transformType(t: m:memberType);
			nm:hasInit: m:hasInit;
			if { m:hasInit } then {
				nm:initExpr: :transformExpr(expr: m:initExpr);
			}
			return nm;
		}
		if { m:kind == MemberKind:METHOD } then {
			nm:memberType: :transformType(t: m:memberType);
			local [Parameter] is nps: [];
			times m:params:length() { (Int is pi)
				nps:push(item: :transformParam(p: m:params:get(index: pi)));
			}
			nm:params: nps;
			nm:isAbstract: m:isAbstract;
			if { !omitMethodBodies || (m:body:length() > 0 && stmtsHaveCallerControl(stmts: m:body)) } then {
				nm:body: :transformStmts(stmts: m:body);
			}
			return nm;
		}
		if { m:kind == MemberKind:CLASS } then {
			# Generic gs:templates: descend into nested classes (enum variants,
			# inner classes) so the specialization carries CONCRETE members.
			# The template's own nested shape stays unspecialized — only the
			# mangled instantiation gets the substituted clone.
			local ClassInfo is sub: m:nestedClass;
			if { sub:name == '' } then {
				return m;
			}
			local [Member] is subMembers: [];
			times sub:members:length() { (Int is smi)
				subMembers:push(item: :transformMember(m: sub:members:get(index: smi)));
			}
			local [String] is subBases: [];
			times sub:baseClasses:length() { (Int is sbi)
				local String is sbn: sub:baseClasses:get(index: sbi);
				if { selfTemplateName != '' && selfSpecName != '' && sbn == selfTemplateName } then {
					subBases:push(item: selfSpecName);
				} else {
					subBases:push(item: sbn);
				}
			}
			local String is subBase: if({ selfTemplateName != '' && selfSpecName != '' && sub:baseClass == selfTemplateName }, { selfSpecName }, { sub:baseClass });
			local ClassInfo is nsub: (name: sub:name, baseClass: subBase, members: subMembers);
			nsub:withBaseClasses(name: sub:name, baseClasses: subBases, members: subMembers);
			nsub:setLine(line: sub:line);
			nsub:setSourceFile(file: sub:sourceFile);
			nsub:setTypeParams(params: []);
			if { omitMethodBodies } then {
				nsub:bodiesOmitted: true;
			}
			if { selfSpecName != '' } then {
				nsub:setOuter(name: selfSpecName);
				nsub:isSpecializedGeneric: true;
			} else {
				nsub:setOuter(name: sub:outerName);
			}
			local Member is nest: (kind: MemberKind:CLASS);
			nest:setLine(line: m:line);
			nest:setSourceFile(file: m:sourceFile);
			nest:name: m:name;
			nest:modifiers: m:modifiers;
			nest:nestedClass: nsub;
			nest:line: m:line;
			return nest;
		}
		return m;
	}
}
