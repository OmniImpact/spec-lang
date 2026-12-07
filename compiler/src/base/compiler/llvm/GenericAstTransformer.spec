#! Package base:compiler:llvm
#! Clones and type-substitutes AST nodes (Type, SemType, Statement, Expression, Member)
#! during generic monomorphization.

Class is GenericAstTransformer{
	replace [String] is namespace: ['base', 'compiler', 'llvm'];

	merge [[String]] is using: [
		['base', 'compiler', 'llvm', GenericSpecializer],
		['base', 'compiler', 'ast', [ClassInfo, Member, MemberKind, Parameter, Primitive, Type, SemType, Statement, Expression, CallData, NamedArg]],
		['base', 'compiler', 'checker', as SemTypes()],
		['base', 'struct', [Array, Map]]
	];

	GenericSpecializer is gs;
	Map of String to Type is subst: Map();
	Map of String to Boolean is tplParams: Map();
	String is selfTemplateName: '';
	String is selfSpecName: '';

	replace Function is init(
		GenericSpecializer is gs,
		Map of String to Type is subst: Map(),
		Map of String to Boolean is tplParams: Map(),
		String is selfTemplateName: '',
		String is selfSpecName: ''
	){
		:gs: gs;
		:subst: subst;
		:tplParams: tplParams;
		:selfTemplateName: selfTemplateName;
		:selfSpecName: selfSpecName;
	}

	## Transforms a structured [Type] AST node directly over its [params] array.
	Function of Type is transformType(Type is t){
		if({ t:name == '' }, { return Type(name: ''); });
		if({ subst:has(key: t:name) && t:params:length() == 0 }, {
			local Type is mapped: gs:cloneType(t: subst:get(key: t:name, default: t));
			return GenericAstTransformer(gs: gs, tplParams: tplParams):transformType(t: mapped);
		});
		local [Type] is newParams: [];
		times(count: t:params:length(), worker: local Function(Int is i){
			newParams:push(item: :transformType(t: t:params:get(index: i)));
		});
		local String is bName: t:name;
		if({ subst:has(key: bName) }, {
			bName: subst:get(key: bName, default: t):name;
		});
		if({ gs:templates:has(key: bName) }, {
			local ClassInfo is tpl: gs:templates:get(key: bName, default: ClassInfo(name: '', baseClass: '', members: []));
			if({ newParams:length() > 0 && newParams:length() < tpl:typeParams:length() }, {
				if({ tpl:typeParamDefaults:length() == tpl:typeParams:length() }, {
					newParams: tpl:expandTypeArgs(supplied: newParams);
				}, {
					if({ bName == 'Map' && newParams:length() == 1 }, {
						newParams: [Type(name: 'String'), newParams:get(index: 0)];
					});
				});
			});
			if({ newParams:length() == tpl:typeParams:length() && newParams:length() > 0 }, {
				if({ bName == 'List' && selfTemplateName == 'Array' }, {
					gs:bareTemplateUsed:set(key: 'List', value: true);
					return Type(name: 'List');
				});
				if({ gs:areAllConcreteTypes(types: newParams, tplParams: tplParams) }, {
					local String is mangled: gs:ensureSpecialized(baseName: bName, typeArgs: newParams);
					return Type(name: mangled);
				});
			});
			if({ bName == selfTemplateName && selfSpecName != '' && newParams:length() == 0 }, {
				return Type(name: selfSpecName);
			});
			if({ newParams:length() == 0 }, {
				gs:bareTemplateUsed:set(key: bName, value: true);
			});
		});
		return gs:makeType(name: bName, params: newParams);
	}

	local Function of Boolean is isConcreteSemType(SemType is st){
		return match(on: st, when: [
			SemType:Empty: { false },
			SemType:Prim: local Function of Boolean(Primitive is kind){ return kind != Primitive:VOID; },
			SemType:StrView: { true },
			SemType:ArrayOf: local Function of Boolean(SemType is elem){
				if({ elem:isEmpty() }, { return true; });
				return :isConcreteSemType(st: elem);
			},
			SemType:ListOf: local Function of Boolean(SemType is elem){
				if({ elem:isEmpty() }, { return true; });
				return :isConcreteSemType(st: elem);
			},
			SemType:MapOf: local Function of Boolean(SemType is key, SemType is val){
				if({ key:isEmpty() || val:isEmpty() }, { return true; });
				return :isConcreteSemType(st: key) && :isConcreteSemType(st: val);
			},
			SemType:FnOf: local Function of Boolean(SemType is ret){
				if({ ret:isEmpty() || ret:isVoid() }, { return true; });
				return :isConcreteSemType(st: ret);
			},
			SemType:Named: local Function of Boolean([String] is path, [SemType] is params){
				local String is nm: if({ path:length() == 1 }, { path:get(index: 0) }, { st:baseName() });
				if({ nm == '' || nm == 'Void' || tplParams:has(key: nm) || (!gs:seenClassNames:has(key: nm) && !gs:templates:has(key: nm)) }, {
					return false;
				});
				local Int is i: 0;
				while({ i < params:length() }, {
					if({ !:isConcreteSemType(st: params:get(index: i)) }, {
						return false;
					});
					i++;
				});
				return true;
			},
			SemType:UnionOf: local Function of Boolean([SemType] is members){
				local Int is i: 0;
				while({ i < members:length() }, {
					if({ !:isConcreteSemType(st: members:get(index: i)) }, {
						return false;
					});
					i++;
				});
				return members:length() > 0;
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
				if({ elem:isEmpty() }, {
					if({ selfTemplateName == 'Array' && selfSpecName != '' }, {
						return gs:cachedNamedSemType(name: selfSpecName);
					});
					if({ gs:templates:has(key: 'Array') }, {
						gs:bareTemplateUsed:set(key: 'Array', value: true);
					});
					return st;
				});
				local SemType is ne: :transformSemType(st: elem);
				if({ gs:templates:has(key: 'Array') }, {
					local ClassInfo is tpl: gs:templates:get(key: 'Array', default: ClassInfo(name: '', baseClass: '', members: []));
					if({ tpl:typeParams:length() == 1 && :isConcreteSemType(st: ne) }, {
						local String is mangled: gs:ensureSpecialized(baseName: 'Array', typeArgs: [ne:toAstType()]);
						return gs:cachedNamedSemType(name: mangled);
					});
				});
				return SemType:ArrayOf(elem: ne);
			},
			SemType:ListOf: local Function of SemType(SemType is elem){
				if({ elem:isEmpty() }, {
					if({ selfTemplateName == 'List' && selfSpecName != '' }, {
						return gs:cachedNamedSemType(name: selfSpecName);
					});
					if({ gs:templates:has(key: 'List') }, {
						gs:bareTemplateUsed:set(key: 'List', value: true);
					});
					return st;
				});
				local SemType is ne: :transformSemType(st: elem);
				if({ gs:templates:has(key: 'List') }, {
					local ClassInfo is tpl: gs:templates:get(key: 'List', default: ClassInfo(name: '', baseClass: '', members: []));
					if({ tpl:typeParams:length() == 1 }, {
						if({ selfTemplateName == 'Array' }, {
							gs:bareTemplateUsed:set(key: 'List', value: true);
							return SemTypes:BARE_LIST;
						});
						if({ :isConcreteSemType(st: ne) }, {
							local String is mangled: gs:ensureSpecialized(baseName: 'List', typeArgs: [ne:toAstType()]);
							return gs:cachedNamedSemType(name: mangled);
						});
					});
				});
				return SemType:ListOf(elem: ne);
			},
			SemType:MapOf: local Function of SemType(SemType is key, SemType is val){
				if({ key:isEmpty() || val:isEmpty() }, {
					if({ selfTemplateName == 'Map' && selfSpecName != '' }, {
						return gs:cachedNamedSemType(name: selfSpecName);
					});
					if({ gs:templates:has(key: 'Map') }, {
						gs:bareTemplateUsed:set(key: 'Map', value: true);
					});
					return st;
				});
				local SemType is nk: :transformSemType(st: key);
				local SemType is nv: :transformSemType(st: val);
				if({ gs:templates:has(key: 'Map') }, {
					local ClassInfo is tpl: gs:templates:get(key: 'Map', default: ClassInfo(name: '', baseClass: '', members: []));
					if({ tpl:typeParams:length() == 2 && :isConcreteSemType(st: nk) && :isConcreteSemType(st: nv) }, {
						local String is mangled: gs:ensureSpecialized(baseName: 'Map', typeArgs: [nk:toAstType(), nv:toAstType()]);
						return gs:cachedNamedSemType(name: mangled);
					});
				});
				return SemType:MapOf(key: nk, val: nv);
			},
			SemType:FnOf: local Function of SemType(SemType is ret){
				if({ ret:isEmpty() || ret:isVoid() }, { return st; });
				local SemType is nr: :transformSemType(st: ret);
				return SemType:FnOf(ret: nr);
			},
			SemType:Named: local Function of SemType([String] is path, [SemType] is params){
				local String is bName: if({ path:length() == 1 }, { path:get(index: 0) }, { st:baseName() });
				if({ params:length() == 0 }, {
					if({ !subst:has(key: bName) && !gs:templates:has(key: bName) }, {
						return st;
					});
					if({ subst:has(key: bName) }, {
						local Type is mapped: gs:cloneType(t: subst:get(key: bName, default: Type(name: bName)));
						local Type is tr: GenericAstTransformer(gs: gs, tplParams: tplParams):transformType(t: mapped);
						return gs:cachedSemType(t: tr);
					});
					if({ bName == selfTemplateName && selfSpecName != '' }, {
						return gs:cachedNamedSemType(name: selfSpecName);
					});
					gs:bareTemplateUsed:set(key: bName, value: true);
					return st;
				});
				local [SemType] is newParams: [];
				times(count: params:length(), worker: local Function(Int is i){
					newParams:push(item: :transformSemType(st: params:get(index: i)));
				});
				local [String] is newPath: path;
				if({ subst:has(key: bName) }, {
					bName: subst:get(key: bName, default: Type(name: bName)):name;
					newPath: [bName];
				});
				if({ gs:templates:has(key: bName) }, {
					local ClassInfo is tpl: gs:templates:get(key: bName, default: ClassInfo(name: '', baseClass: '', members: []));
					if({ newParams:length() == tpl:typeParams:length() }, {
						local Boolean is allC: true;
						local Int is ci: 0;
						while({ ci < newParams:length() && allC }, {
							if({ !:isConcreteSemType(st: newParams:get(index: ci)) }, {
								allC: false;
							});
							ci++;
						});
						if({ allC }, {
							local [Type] is astArgs: [];
							times(count: newParams:length(), worker: local Function(Int is ai){
								astArgs:push(item: newParams:get(index: ai):toAstType());
							});
							local String is mangled: gs:ensureSpecialized(baseName: bName, typeArgs: astArgs);
							return gs:cachedNamedSemType(name: mangled);
						});
					});
				});
				return SemType:Named(path: newPath, params: newParams);
			},
			SemType:UnionOf: local Function of SemType([SemType] is members){
				local [SemType] is newMems: [];
				times(count: members:length(), worker: local Function(Int is i){
					newMems:push(item: :transformSemType(st: members:get(index: i)));
				});
				return SemType:UnionOf(members: newMems);
			}
		]);
	}

	## Converts a checker resolvedType tag into a structured [Type] tree, transforms it,
	## and formats the resulting [Type].
	local Function of Type is resolvedStrToType(String is s){
		if({ s == '' }, { return Type(name: ''); });
		if({ subst:has(key: s) }, {
			return gs:cloneType(t: subst:get(key: s, default: Type(name: s)));
		});
		local String is norm: s:replaceAll(search: ' of ', replacement: ':'):replaceAll(search: ' to ', replacement: ':');
		local Array of String is rawParts: norm:split(delimiter: ':');
		# Greedy pass first; on an ill-formed outer type (an arity-1
		# container absorbing a sibling argument of the outer generic),
		# retry with the hardcoded containers parsed bare. Mirrors the
		# checker's rebuildTypeNode repair.
		local Type is parsedT: :rebuildResolvedType(rawParts: rawParts, subst: subst, bareContainers: false);
		if({ parsedT:name == '' }, {
			parsedT: :rebuildResolvedType(rawParts: rawParts, subst: subst, bareContainers: true);
		});
		if({ parsedT:name != '' }, {
			return parsedT;
		});
		return Type(name: s);
	}

	local Function of Int is segArity(String is seg, Boolean is bareContainers){
		if({ gs:templates:has(key: seg) }, {
			local ClassInfo is tpl: gs:templates:get(key: seg, default: ClassInfo(name: '', baseClass: '', members: []));
			return tpl:typeParams:length();
		});
		if({ seg == 'Array' || seg == 'List' || seg == 'Function' }, {
			return if({ bareContainers }, { 0 }, { 1 });
		});
		if({ seg == 'Map' }, {
			return 2;
		});
		return 0;
	}

	local Function of Type is rebuildResolvedType(Array of String is rawParts, Map of String to Type is subst, Boolean is bareContainers){
		local [Type] is stack: [];
		rangeStep(start: rawParts:length() - 1, end: -1, step: -1, worker: local Function(Int is idx){
			local String is seg: rawParts:get(index: idx, default: '');
			if({ subst:has(key: seg) }, {
				stack:push(item: gs:cloneType(t: subst:get(key: seg, default: Type(name: seg))));
			}, {
				local Int is arity: :segArity(seg: seg, bareContainers: bareContainers);
				if({ arity > 0 && stack:length() >= arity }, {
					local [Type] is tArgs: [];
					repeat(count: arity, worker: {
						tArgs:push(item: stack:pop());
					});
					stack:push(item: gs:makeType(name: seg, params: tArgs));
				}, {
					stack:push(item: Type(name: seg));
				});
			});
		});
		if({ stack:length() == 0 }, {
			return Type(name: '');
		});
		local Type is top: stack:get(index: stack:length() - 1);
		local Int is topArity: :segArity(seg: top:name, bareContainers: bareContainers);
		if({ topArity > 0 && top:params:length() != topArity }, {
			return Type(name: '');
		});
		return top;
	}

	Function of String is transformTypeStr(String is s){
		if({ s == '' }, { return ''; });
		local Type is parsed: :resolvedStrToType(s: s);
		local Type is specT: :transformType(t: parsed);
		return gs:typeToResolvedStr(t: specT);
	}

	Function of Parameter is transformParam(Parameter is p){
		local Type is newPT: :transformType(t: p:paramType);
		local Parameter is np: Parameter(name: p:name, paramType: newPT);
		np:isVariadic: p:isVariadic;
		if({ p:hasDefault }, {
			np:setDefault(expr: :transformExpr(expr: p:defaultExpr));
		});
		return np;
	}

	Function of [Statement] is transformStmts([Statement] is stmts){
		local [Statement] is out: [];
		times(count: stmts:length(), worker: local Function(Int is i){
			out:push(item: :transformStmt(stmt: stmts:get(index: i)));
		});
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
				if({ hi && nvt:name != '' && vt:name != nvt:name }, {
					match(on: nie, when: [
						Expression:Path: local Function([String] is psegs){
							if({ psegs:length() >= 2 && vt:name != '' && psegs:get(index: 0) == vt:name }, {
								local [String] is nsegs: [nvt:name];
								range(start: 1, end: psegs:length(), action: local Function(Int is psi){
									nsegs:push(item: psegs:get(index: psi));
								});
								nie: Expression:Path(segments: nsegs);
								nie:setSemType(st: gs:cachedSemType(t: nvt));
							});
						}
					], default: {});
				});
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
				times(count: fargs:length(), worker: local Function(Int is fi){
					local NamedArg is na: fargs:get(index: fi);
					nf:push(item: NamedArg(name: na:name, value: :transformExpr(expr: na:value)));
				});
				return Statement:Forward(forwardArgs: nf);
			},
			else: { stmt }
		]);
		res:setLine(line: ln);
		return res;
	}

	local Function of Type is inferGenericMethodArgType(Member is gm, String is tpName, [NamedArg] is nargs){
		local Type is boundType: Type(name: '');
		local Int is pi: 0;
		while({ pi < gm:params:length() && boundType:name == '' }, {
			local Parameter is p: gm:params:get(index: pi);
			if({ pi < nargs:length() }, {
				local NamedArg is na: nargs:get(index: pi);
				if({ p:paramType:name == 'Function' && p:paramType:params:length() > 0 }, {
					local Type is pRet: p:paramType:params:get(index: 0);
					if({ pRet:name == tpName }, {
						match(on: na:value, when: [
							Expression:AnonFn: local Function(Type is fnRet, [Parameter] is _ps, [Statement] is _bd){
								if({ fnRet:name == 'Function' && fnRet:params:length() > 0 }, {
									boundType: fnRet:params:get(index: 0);
								}, {
									if({ fnRet:name != '' && fnRet:name != 'Void' && fnRet:name != 'Function' }, {
										boundType: fnRet;
									});
								});
							}
						], default: {});
						local SemType is naSem: na:value:getSemType();
						if({ boundType:name == '' && naSem:hasFunctionReturn() }, {
							boundType: naSem:functionReturn():toAstType();
						});
					});
				});
				local SemType is naSem2: na:value:getSemType();
				if({ p:paramType:name == tpName && !naSem2:isEmpty() && !naSem2:isVoid() }, {
					boundType: naSem2:toAstType();
				});
			});
			pi++;
		});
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
			Expression:Path: local Function of Expression([String] is segs){ return Expression:Path(segments: segs); },
			Expression:ArrayLit: local Function of Expression([Expression] is items){
				local [Expression] is nitems: [];
				times(count: items:length(), worker: local Function(Int is i){
					nitems:push(item: :transformExpr(expr: items:get(index: i)));
				});
				return Expression:ArrayLit(items: nitems);
			},
			Expression:MapLit: local Function of Expression([Expression] is keys, [Expression] is vals){
				local [Expression] is nkeys: [];
				local [Expression] is nvals: [];
				times(count: keys:length(), worker: local Function(Int is i){
					nkeys:push(item: :transformExpr(expr: keys:get(index: i)));
					nvals:push(item: :transformExpr(expr: vals:get(index: i)));
				});
				return Expression:MapLit(keys: nkeys, values: nvals);
			},
			Expression:Cast: local Function of Expression(Expression is inner, String is target, [Expression] is args){
				local Expression is ninner: :transformExpr(expr: inner);
				local String is ntarget: :transformTypeStr(s: target);
				local [Expression] is nargs: [];
				times(count: args:length(), worker: local Function(Int is i){
					nargs:push(item: :transformExpr(expr: args:get(index: i)));
				});
				return Expression:Cast(inner: ninner, target: ntarget, args: nargs);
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
				times(count: ps:length(), worker: local Function(Int is pi){
					nps:push(item: :transformParam(p: ps:get(index: pi)));
				});
				local [Statement] is nbd: :transformStmts(stmts: bd);
				return Expression:AnonFn(returnType: nrt, params: nps, body: nbd);
			},
			Expression:Call: local Function of Expression(CallData is call){
				return transformCallExpr(call: call, ln: ln, newResSemIn: newResSem);
			},
			else: { expr }
		]);
		res:setLine(line: ln);
		if({ res:getSemType():isEmpty() }, {
			res:setSemType(st: newResSem);
		});
		return res;
	}

	local Function of Expression is transformCallExpr(CallData is call, Int is ln, SemType is newResSemIn){
		local SemType is newResSem: newResSemIn;
		local Expression is ntarget: transformExpr(expr: call:target);
		local [NamedArg] is nargs: [];
		times(count: call:args:length(), worker: local Function(Int is ai){
			local NamedArg is na: call:args:get(index: ai);
			nargs:push(item: NamedArg(name: na:name, value: transformExpr(expr: na:value)));
		});
		match(on: ntarget, when: [
			Expression:Ident: local Function(String is tname){
				if({ gs:templates:has(key: tname) }, {
					local String is newResBase: newResSem:baseName();
					if({ newResBase:startsWith(prefix: tname . '__') }, {
						ntarget: Expression:Ident(name: newResBase);
						ntarget:setLine(line: ln);
						ntarget:setSemType(st: newResSem);
					}, {
						if({ tname == selfTemplateName && selfSpecName != '' }, {
							local SemType is selfSem: gs:cachedNamedSemType(name: selfSpecName);
							ntarget: Expression:Ident(name: selfSpecName);
							ntarget:setLine(line: ln);
							ntarget:setSemType(st: selfSem);
							if({ call:name == 'init' }, { newResSem: selfSem; });
						});
					});
				});
			},
			Expression:Path: local Function([String] is psegs){
				if({ psegs:length() > 0 }, {
					local String is phead: psegs:get(index: 0);
					if({ gs:templates:has(key: phead) || (phead == selfTemplateName && selfSpecName != '') }, {
						local String is newResBase: newResSem:baseName();
						local String is specHead: '';
						if({ newResBase:startsWith(prefix: phead . '__') }, {
							specHead: newResBase;
						}, {
							if({ phead == selfTemplateName && selfSpecName != '' }, { specHead: selfSpecName; });
						});
						if({ specHead != '' }, {
							local [String] is nsegs: [specHead];
							range(start: 1, end: psegs:length(), action: local Function(Int is si){
								nsegs:push(item: psegs:get(index: si));
							});
							ntarget: Expression:Path(segments: nsegs);
							ntarget:setLine(line: ln);
							ntarget:setSemType(st: newResSem);
						});
					});
				});
			}
		], default: {});
		local String is callName: call:name;
		local Int is ovIdx: call:overloadIndex;
		local String is recvCls: ntarget:getSemType():toKey();
		if({ recvCls == '' || recvCls == ':' }, { recvCls: gs:curOwnerClassName; });
		local String is gmKey: "{{recvCls}}:{{callName}}";
		if({ !gs:genericMethods:has(key: gmKey) && gs:genericMethods:has(key: gmKey . 'Typed') }, {
			gmKey: gmKey . 'Typed';
		});
		if({ !gs:genericMethods:has(key: gmKey) && gs:specBaseMap:has(key: recvCls) }, {
			local String is baseRecv: gs:specBaseMap:get(key: recvCls, default: '');
			if({ gs:genericMethods:has(key: "{{baseRecv}}:{{callName}}") }, {
				gmKey: "{{baseRecv}}:{{callName}}";
			}, {
				if({ gs:genericMethods:has(key: "{{baseRecv}}:{{callName}}Typed") }, {
					gmKey: "{{baseRecv}}:{{callName}}Typed";
				});
			});
		});
		if({ gs:genericMethods:has(key: gmKey) }, {
			local Member is gm: gs:genericMethods:get(key: gmKey, default: Member(kind: MemberKind:METHOD));
			local String is tpName: gs:genericMethodTypeParam:get(key: gmKey, default: '');
			local Type is boundType: inferGenericMethodArgType(gm: gm, tpName: tpName, nargs: nargs);
			if({ boundType:name != '' && gs:isConcreteType(t: boundType, tplParams: tplParams) }, {
				local Type is specBound: transformType(t: boundType);
				callName: gs:ensureSpecializedMethod(ownerClassName: recvCls, methodName: gm:name, argType: specBound);
				local Map of String to Type is retSubst: Map();
				retSubst:set(key: tpName, value: specBound);
				local GenericAstTransformer is retTx: GenericAstTransformer(
					gs: gs, subst: retSubst, tplParams: tplParams, selfTemplateName: selfTemplateName, selfSpecName: selfSpecName
				);
				local Type is specRet: retTx:transformType(t: gm:memberType);
				if({ specRet:name == 'Function' && specRet:params:length() > 0 }, {
					newResSem: gs:cachedSemType(t: specRet:params:get(index: 0));
				}, {
					if({ specRet:name != '' }, { newResSem: gs:cachedSemType(t: specRet); });
				});
				ovIdx: 0;
			}, {
				ovIdx: 0;
			});
		});
		local CallData is ncall: CallData(target: ntarget, name: callName, args: nargs);
		ncall:bareProvider: call:bareProvider;
		ncall:isBareCall: call:isBareCall;
		ncall:scopedRemainder: call:scopedRemainder;
		ncall:overloadIndex: ovIdx;
		local Expression is callRes: Expression:Call(call: ncall);
		callRes:setSemType(st: newResSem);
		return callRes;
	}

	Function of Member is transformMember(Member is m){
		if({ m:name == 'using' || m:name == 'namespace' || m:name == 'castable' }, {
			return m;
		});
		local Member is nm: Member(kind: m:kind);
		nm:setLine(line: m:line);
		nm:setSourceFile(file: m:sourceFile);
		nm:name: m:name;
		nm:modifiers: m:modifiers;
		if({ m:kind == MemberKind:FIELD }, {
			nm:memberType: :transformType(t: m:memberType);
			nm:hasInit: m:hasInit;
			if({ m:hasInit }, {
				nm:initExpr: :transformExpr(expr: m:initExpr);
			});
			return nm;
		});
		if({ m:kind == MemberKind:METHOD }, {
			nm:memberType: :transformType(t: m:memberType);
			local [Parameter] is nps: [];
			times(count: m:params:length(), worker: local Function(Int is pi){
				nps:push(item: :transformParam(p: m:params:get(index: pi)));
			});
			nm:params: nps;
			nm:body: :transformStmts(stmts: m:body);
			return nm;
		});
		if({ m:kind == MemberKind:CLASS }, {
			# Generic gs:templates: descend into nested classes (enum variants,
			# inner classes) so the specialization carries CONCRETE members.
			# The template's own nested shape stays unspecialized — only the
			# mangled instantiation gets the substituted clone.
			local ClassInfo is sub: m:nestedClass;
			if({ sub:name == '' }, {
				return m;
			});
			local [Member] is subMembers: [];
			times(count: sub:members:length(), worker: local Function(Int is smi){
				subMembers:push(item: :transformMember(m: sub:members:get(index: smi)));
			});
			local ClassInfo is nsub: ClassInfo(name: sub:name, baseClass: sub:baseClass, members: subMembers);
			nsub:withBaseClasses(name: sub:name, baseClasses: sub:baseClasses, members: subMembers);
			nsub:setLine(line: sub:line);
			nsub:setSourceFile(file: sub:sourceFile);
			nsub:setTypeParams(params: []);
			if({ selfSpecName != '' }, {
				nsub:setOuter(name: selfSpecName);
			}, {
				nsub:setOuter(name: sub:outerName);
			});
			local Member is nest: Member(kind: MemberKind:CLASS);
			nest:setLine(line: m:line);
			nest:setSourceFile(file: m:sourceFile);
			nest:name: m:name;
			nest:modifiers: m:modifiers;
			nest:nestedClass: nsub;
			nest:line: m:line;
			return nest;
		});
		return m;
	}
}
