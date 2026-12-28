#! Package base:compiler:loader
#! Bounded compile-time specialization for `:` scope types (`TypeKind:SELF`)
#! and static `:variants()` / `:fields()` / `:firstVariant()` unrolling.

## Specializes base-class compile-time template methods onto concrete subclasses
## and resolves `:` (`TypeKind:SELF`) in type positions on all classes before
## type checking.

Class is ScopeSpecializer{
	replace [String] is namespace: ['base', 'compiler', 'loader'];

	merge [[String]] is using: [
		['base', 'compiler', 'ast', [ClassInfo, Member, MemberKind, Parameter, Type, Statement, Expression, CallData, NamedArg]],
		['base', 'compiler', 'lexer', Keyword],
		['base', 'struct', Map]
	];

	## Runs scope specialization across [classes] in place.
	Function is specializeClasses([ClassInfo] is classes){
		local Map of ClassInfo is byName: Map();
		each classes { (ClassInfo is cls)
			if { cls:name != '' && !byName:has(key: cls:name) } then {
				byName:set(key: cls:name, value: cls);
			}
		}

		# 1. Identify scope-template methods on base/declaring classes and
		# preserve them in `cls:scopeTemplates` so repeated `--compile-batch`
		# invocations reusing cached stdlib ClassInfo objects remain idempotent.
		each classes { (ClassInfo is cls)
			each cls:members { (Member is m)
				if { m:kind == MemberKind:METHOD && !m:isAbstract && m:body:length() > 0 } then {
					local Boolean is hasMeta: methodHasMetaLoop(m: m);
					local Boolean is hasSelf: methodHasSelfOrBackingType(m: m);
					if { hasMeta } then {
						cls:hasScopeTemplate: true;
						m:isScopeTemplate: true;
						cls:scopeTemplates:push(item: m);
					} else if { hasSelf } then {
						if { cls:name == 'Enum' || cls:declKind == 'Partial' || cls:declKind == 'Interface' } then {
							cls:hasScopeTemplate: true;
							m:isScopeTemplate: true;
							cls:scopeTemplates:push(item: m);
						} else {
							# Concrete class using `:` directly in its own method: substitute in place.
							substituteMemberTypesInPlace(m: m, selfName: cls:name, backingType: cls:enumBackingType);
						}
					}
				}
			}
		}

		# 2. Specialize inherited scope-template methods onto each concrete class
		# (including cached library classes whose own bodies were omitted, since
		# they still expose specialized methods like Enum's value/values/of).
		each classes { (ClassInfo is cls)
			if { cls:declKind != 'Interface' && cls:declKind != 'Partial' && cls:name != 'Enum' } then {
				specializeForClass(cls: cls, byName: byName);
			}
		}

		# 3. Finalize template methods on their declaring classes so downstream
		# passes never see unspecialized templates or duplicate overloads.
		each classes { (ClassInfo is cls)
			if { cls:hasScopeTemplate } then {
				finalizeTemplateDeclarer(cls: cls);
			}
		}
	}

	local Function of Member is cloneStubMember(Member is m, Boolean is makeAbstract, [Statement] is stubBody){
		local Member is out: (kind: MemberKind:METHOD);
		out:line: m:line;
		out:sourceFile: m:sourceFile;
		out:modifiers: m:modifiers;
		out:memberType: m:memberType;
		out:name: m:name;
		out:params: m:params;
		out:isAbstract: makeAbstract;
		out:isScopeTemplate: false;
		out:body: stubBody;
		return out;
	}

	local Function is finalizeTemplateDeclarer(ClassInfo is cls){
		local [Member] is fields: collectInstanceFields(cls: cls);
		local [Member] is kept: [];
		each cls:members { (Member is m)
			if { !m:isScopeTemplate } then {
				kept:push(item: m);
			} else if { !signatureHasSelfOrBacking(m: m) } then {
				if { cls:declKind == 'Interface' || cls:declKind == 'Partial' } then {
					kept:push(item: cloneStubMember(m: m, makeAbstract: true, stubBody: []));
				} else if { cls:name == 'Enum' } then {
					kept:push(item: cloneStubMember(m: m, makeAbstract: false, stubBody: defaultStubBody(retType: m:memberType)));
				} else {
					local Member is spec: specializeMethod(tpl: m, cls: cls, fields: fields, addReplace: false);
					kept:push(item: spec);
				}
			}
		}
		cls:members: kept;
	}

	local Function of [Statement] is defaultStubBody(Type is retType){
		local String is rn: retType:name;
		if { rn == 'Function' && retType:params:length() > 0 } then {
			rn: retType:params:get(index: 0):name;
		}
		if { rn == 'String' || rn == 'Str' } then {
			return [Statement:Return(returnExpr: Expression:StringLit(value: ''), hasReturnExpr: true)];
		}
		if { rn == 'Int' || rn == 'Int64' || rn == 'Int32' } then {
			return [Statement:Return(returnExpr: Expression:NumberLit(value: 0, text: '0'), hasReturnExpr: true)];
		}
		if { rn == 'Boolean' || rn == 'Bool' } then {
			return [Statement:Return(returnExpr: Expression:BoolLit(value: false), hasReturnExpr: true)];
		}
		return [];
	}

	local Function of Boolean is signatureHasSelfOrBacking(Member is m){
		if { typeHasSelfOrBacking(t: m:memberType) } then { return true; }
		local Boolean is hit: false;
		each m:params { (Parameter is p)
			if { !hit && typeHasSelfOrBacking(t: p:paramType) } then { hit: true; }
		}
		return hit;
	}

	local Function is specializeForClass(ClassInfo is cls, Map of ClassInfo is byName){
		local Map of Boolean is owned: Map();
		each cls:members { (Member is m)
			if { m:kind == MemberKind:METHOD && !m:isScopeTemplate } then {
				owned:set(key: m:name, value: true);
			}
		}
		local [Member] is templates: [];
		local Map of Boolean is seenTpl: Map();
		local Map of Boolean is visitedCls: Map();
		visitedCls:set(key: cls:name, value: true);
		each cls:baseClasses { (String is bn)
			if { bn != '' && byName:has(key: bn) } then {
				collectTemplateMethods(
					cls: byName:get(key: bn, default: ClassInfo:EMPTY),
					byName: byName, out: templates, seen: seenTpl, visited: visitedCls
				);
			}
		}
		if { templates:length() == 0 } then { return; }

		local [Member] is fields: collectInstanceFields(cls: cls);
		each templates { (Member is tpl)
			if { !owned:has(key: tpl:name) } then {
				local Boolean is needsVariants: methodUsesVariants(m: tpl) || methodUsesBackingType(m: tpl);
				if { !needsVariants || cls:enumVariantNames:length() > 0 } then {
					local Boolean is needsReplace: !signatureHasSelfOrBacking(m: tpl);
					local Member is spec: specializeMethod(tpl: tpl, cls: cls, fields: fields, addReplace: needsReplace);
					cls:members:push(item: spec);
					owned:set(key: tpl:name, value: true);
				}
			}
		}
	}

	local Function is collectTemplateMethods(ClassInfo is cls, Map of ClassInfo is byName, [Member] is out, Map of Boolean is seen, Map of Boolean is visited){
		if { cls:name == '' || visited:has(key: cls:name) } then { return; }
		visited:set(key: cls:name, value: true);
		each cls:scopeTemplates { (Member is m)
			if { !seen:has(key: m:name) } then {
				seen:set(key: m:name, value: true);
				out:push(item: m);
			}
		}
		each cls:members { (Member is m)
			if { m:kind == MemberKind:METHOD && m:isScopeTemplate && !seen:has(key: m:name) } then {
				seen:set(key: m:name, value: true);
				out:push(item: m);
			}
		}
		each cls:baseClasses { (String is bn)
			if { bn != '' && byName:has(key: bn) } then {
				collectTemplateMethods(
					cls: byName:get(key: bn, default: ClassInfo:EMPTY),
					byName: byName, out: out, seen: seen, visited: visited
				);
			}
		}
	}

	local Function of [Member] is collectInstanceFields(ClassInfo is cls){
		local [Member] is out: [];
		each cls:members { (Member is m)
			if { m:kind == MemberKind:FIELD && !m:hasModifier(kw: Keyword:HELD)
				&& m:name != 'namespace' && m:name != 'using' && m:name != 'castable' } then {
				out:push(item: m);
			}
		}
		return out;
	}

	local Function of Boolean is typeHasSelfOrBacking(Type is t){
		if { t:isSelfType() || t:name == 'BackingType' } then { return true; }
		local Boolean is hit: false;
		each t:params { (Type is p)
			if { !hit && typeHasSelfOrBacking(t: p) } then { hit: true; }
		}
		each t:fnParams { (Type is fp)
			if { !hit && typeHasSelfOrBacking(t: fp) } then { hit: true; }
		}
		return hit;
	}

	local Function of Boolean is typeHasBacking(Type is t){
		if { t:name == 'BackingType' } then { return true; }
		local Boolean is hit: false;
		each t:params { (Type is p)
			if { !hit && typeHasBacking(t: p) } then { hit: true; }
		}
		return hit;
	}

	local Function of Boolean is methodUsesBackingType(Member is m){
		if { typeHasBacking(t: m:memberType) } then { return true; }
		local Boolean is hit: false;
		each m:params { (Parameter is p)
			if { !hit && typeHasBacking(t: p:paramType) } then { hit: true; }
		}
		return hit;
	}

	local Function of Boolean is methodHasSelfOrBackingType(Member is m){
		if { typeHasSelfOrBacking(t: m:memberType) } then { return true; }
		local Boolean is hit: false;
		each m:params { (Parameter is p)
			if { !hit && typeHasSelfOrBacking(t: p:paramType) } then { hit: true; }
		}
		if { !hit && stmtsHaveSelfOrBacking(stmts: m:body) } then { hit: true; }
		return hit;
	}

	local Function of Boolean is stmtsHaveSelfOrBacking([Statement] is stmts){
		local Boolean is hit: false;
		each stmts { (Statement is st)
			if { !hit } then {
				hit: match(on: st, when: [
					Statement:VarDecl: local Function of Boolean([String] is _m, Type is vt, String is _n, Expression is _ie, Boolean is _hi){
						return typeHasSelfOrBacking(t: vt);
					},
					else: { false }
				]);
			}
		}
		return hit;
	}

	local Function of Boolean is methodHasMetaLoop(Member is m){
		return stmtsHaveMetaCall(stmts: m:body, targetKind: '');
	}

	local Function of Boolean is methodUsesVariants(Member is m){
		return stmtsHaveMetaCall(stmts: m:body, targetKind: 'variants');
	}

	local Function of Boolean is stmtsHaveMetaCall([Statement] is stmts, String is targetKind){
		local Boolean is hit: false;
		each stmts { (Statement is st)
			if { !hit && stmtHasMetaCall(st: st, targetKind: targetKind) } then { hit: true; }
		}
		return hit;
	}

	local Function of Boolean is stmtHasMetaCall(Statement is st, String is targetKind){
		return match(on: st, when: [
			Statement:Expr: local Function of Boolean(Expression is e){ return exprHasMetaCall(e: e, targetKind: targetKind); },
			Statement:Return: local Function of Boolean(Expression is e, Boolean is h){ return h && exprHasMetaCall(e: e, targetKind: targetKind); },
			Statement:VarDecl: local Function of Boolean([String] is _m, Type is _t, String is _n, Expression is ie, Boolean is hi){
				return hi && exprHasMetaCall(e: ie, targetKind: targetKind);
			},
			Statement:Assign: local Function of Boolean(Expression is t, Expression is v){
				return exprHasMetaCall(e: t, targetKind: targetKind) || exprHasMetaCall(e: v, targetKind: targetKind);
			},
			Statement:Forward: local Function of Boolean([NamedArg] is fargs){
				local Boolean is ah: false;
				each fargs { (NamedArg is na)
					if { !ah && exprHasMetaCall(e: na:value, targetKind: targetKind) } then { ah: true; }
				}
				return ah;
			},
			else: { false }
		]);
	}

	local Function of Boolean is exprHasMetaCall(Expression is e, String is targetKind){
		return match(on: e, when: [
			Expression:Call: local Function of Boolean(CallData is cd){
				local Boolean is selfTarget: isSelfIdentExpr(e: cd:target);
				if { selfTarget } then {
					if { targetKind == '' && (cd:name == 'variants' || cd:name == 'fields' || cd:name == 'firstVariant') } then { return true; }
					if { targetKind == 'variants' && (cd:name == 'variants' || cd:name == 'firstVariant') } then { return true; }
				}
				if { exprHasMetaCall(e: cd:target, targetKind: targetKind) } then { return true; }
				local Boolean is ah: false;
				each cd:args { (NamedArg is na)
					if { !ah && exprHasMetaCall(e: na:value, targetKind: targetKind) } then { ah: true; }
				}
				return ah;
			},
			Expression:AnonFn: local Function of Boolean(Type is _rt, [Parameter] is _ps, [Statement] is body){
				return stmtsHaveMetaCall(stmts: body, targetKind: targetKind);
			},
			Expression:Binary: local Function of Boolean(String is _op, Expression is l, Expression is r){
				return exprHasMetaCall(e: l, targetKind: targetKind) || exprHasMetaCall(e: r, targetKind: targetKind);
			},
			Expression:Unary: local Function of Boolean(String is _op, Expression is opd){
				return exprHasMetaCall(e: opd, targetKind: targetKind);
			},
			Expression:FieldAccess: local Function of Boolean(Expression is t, String is _f){
				return exprHasMetaCall(e: t, targetKind: targetKind);
			},
			Expression:ArrayLit: local Function of Boolean([Expression] is items){
				local Boolean is ah: false;
				each items { (Expression is it)
					if { !ah && exprHasMetaCall(e: it, targetKind: targetKind) } then { ah: true; }
				}
				return ah;
			},
			Expression:MapLit: local Function of Boolean([Expression] is ks, [Expression] is vs){
				local Boolean is ah: false;
				each ks { (Expression is k)
					if { !ah && exprHasMetaCall(e: k, targetKind: targetKind) } then { ah: true; }
				}
				each vs { (Expression is v)
					if { !ah && exprHasMetaCall(e: v, targetKind: targetKind) } then { ah: true; }
				}
				return ah;
			},
			Expression:Cast: local Function of Boolean(Expression is inner, String is _tgt, [Expression] is args){
				if { exprHasMetaCall(e: inner, targetKind: targetKind) } then { return true; }
				local Boolean is ah: false;
				each args { (Expression is a)
					if { !ah && exprHasMetaCall(e: a, targetKind: targetKind) } then { ah: true; }
				}
				return ah;
			},
			Expression:Index: local Function of Boolean(Expression is tgt, Expression is idx){
				return exprHasMetaCall(e: tgt, targetKind: targetKind) || exprHasMetaCall(e: idx, targetKind: targetKind);
			},
			else: { false }
		]);
	}

	local Function of Boolean is isSelfIdentExpr(Expression is e){
		return match(on: e, when: [
			Expression:Ident: local Function of Boolean(String is nm){ return nm == ':'; },
			else: { false }
		]);
	}

	local Function of Type is substType(Type is t, String is selfName, String is backingType){
		if { t:isSelfType() } then {
			return Type(name: selfName);
		}
		if { t:name == 'BackingType' && backingType != '' } then {
			return Type(name: backingType);
		}
		local [Type] is ps: [];
		each t:params { (Type is p)
			ps:push(item: substType(t: p, selfName: selfName, backingType: backingType));
		}
		local Type is out: (name: t:name);
		out:kind: t:kind;
		out:params: ps;
		if { t:hasFnParams } then {
			local [Type] is fps: [];
			each t:fnParams { (Type is fp)
				fps:push(item: substType(t: fp, selfName: selfName, backingType: backingType));
			}
			out:fnParams: fps;
			out:hasFnParams: true;
		}
		return out;
	}

	local Function is substituteMemberTypesInPlace(Member is m, String is selfName, String is backingType){
		m:memberType: substType(t: m:memberType, selfName: selfName, backingType: backingType);
		each m:params { (Parameter is p)
			p:paramType: substType(t: p:paramType, selfName: selfName, backingType: backingType);
		}
		m:body: rewriteStmts(
			stmts: m:body, cls: ClassInfo(name: selfName, baseClass: '', members: []),
			fields: [], varName: '', itemKind: '', itemName: '', itemType: '', itemIdx: -1, itemTag: Expression:Unknown
		);
	}

	local Function of Member is specializeMethod(Member is tpl, ClassInfo is cls, [Member] is fields, Boolean is addReplace){
		local Member is out: (kind: MemberKind:METHOD);
		out:line: tpl:line;
		out:sourceFile: tpl:sourceFile;
		local [String] is mods: [];
		local Boolean is hasRep: false;
		each tpl:modifiers { (String is md)
			if { md == 'replace' } then { hasRep: true; }
			mods:push(item: md);
		}
		if { addReplace && !hasRep } then {
			mods:push(item: 'replace');
		}
		out:modifiers: mods;
		out:memberType: substType(t: tpl:memberType, selfName: cls:name, backingType: cls:enumBackingType);
		out:name: tpl:name;
		local [Parameter] is ps: [];
		each tpl:params { (Parameter is p)
			local Parameter is np: (name: p:name, paramType: substType(t: p:paramType, selfName: cls:name, backingType: cls:enumBackingType));
			np:hasDefault: p:hasDefault;
			np:defaultExpr: p:defaultExpr;
			np:isVariadic: p:isVariadic;
			ps:push(item: np);
		}
		out:params: ps;
		out:body: rewriteStmts(
			stmts: tpl:body, cls: cls, fields: fields,
			varName: '', itemKind: '', itemName: '', itemType: '', itemIdx: -1, itemTag: Expression:Unknown
		);
		return out;
	}

	local Function of [Statement] is rewriteStmts(
		[Statement] is stmts,
		ClassInfo is cls,
		[Member] is fields,
		String is varName,
		String is itemKind,
		String is itemName,
		String is itemType,
		Int is itemIdx,
		Expression is itemTag
	){
		local [Statement] is out: [];
		each stmts { (Statement is st)
			local [Statement] is expanded: tryExpandMetaEachStmt(st: st, cls: cls, fields: fields);
			if { expanded:length() > 0 } then {
				each expanded { (Statement is es) out:push(item: es); }
			} else if { !isEmptyMetaEachStmt(st: st) } then {
				out:push(item: rewriteStmt(
					st: st, cls: cls, fields: fields,
					varName: varName, itemKind: itemKind, itemName: itemName, itemType: itemType, itemIdx: itemIdx, itemTag: itemTag
				));
			}
		}
		return out;
	}

	local Function of Boolean is isEmptyMetaEachStmt(Statement is st){
		return match(on: st, when: [
			Statement:Expr: local Function of Boolean(Expression is e){
				return extractMetaEachKind(e: e) != '';
			},
			else: { false }
		]);
	}

	local Function of String is extractMetaEachKind(Expression is e){
		return match(on: e, when: [
			Expression:Call: local Function of String(CallData is cd){
				if { cd:name != 'each' || cd:args:length() < 2 } then { return ''; }
				local Expression is src: cd:args:get(index: 0):value;
				return match(on: src, when: [
					Expression:Call: local Function of String(CallData is sc){
						if { isSelfIdentExpr(e: sc:target) && (sc:name == 'variants' || sc:name == 'fields') } then {
							return sc:name;
						}
						return '';
					},
					else: { '' }
				]);
			},
			else: { '' }
		]);
	}

	local Function of [Statement] is tryExpandMetaEachStmt(Statement is st, ClassInfo is cls, [Member] is fields){
		local [Statement] is empty: [];
		return match(on: st, when: [
			Statement:Expr: local Function of [Statement](Expression is e){
				local String is kind: extractMetaEachKind(e: e);
				if { kind == '' } then { return empty; }
				return match(on: e, when: [
					Expression:Call: local Function of [Statement](CallData is cd){
						local Expression is bodyFn: cd:args:get(index: 1):value;
						return match(on: bodyFn, when: [
							Expression:AnonFn: local Function of [Statement](Type is _rt, [Parameter] is ps, [Statement] is body){
								local String is loopVar: if({ ps:length() > 0 }, { ps:get(index: 0):name }, { '_v' });
								local [Statement] is unrolled: [];
								if { kind == 'variants' } then {
									times cls:enumVariantNames:length() { (Int is vi)
										local String is vn: cls:enumVariantNames:get(index: vi);
										local Expression is vt: if({ vi < cls:enumVariantTags:length() }, {
											cls:enumVariantTags:get(index: vi)
										}, {
											Expression:NumberLit(value: vi, text: '' . vi)
										});
										local [Statement] is iterStmts: rewriteStmts(
											stmts: body, cls: cls, fields: fields,
											varName: loopVar, itemKind: 'variant', itemName: vn, itemType: '', itemIdx: vi, itemTag: vt
										);
										each iterStmts { (Statement is is2) unrolled:push(item: is2); }
									}
								} else {
									times fields:length() { (Int is fi)
										local Member is fm: fields:get(index: fi);
										local [Statement] is iterStmts: rewriteStmts(
											stmts: body, cls: cls, fields: fields,
											varName: loopVar, itemKind: 'field', itemName: fm:name, itemType: fm:memberType:toString(), itemIdx: fi, itemTag: Expression:Unknown
										);
										each iterStmts { (Statement is is2) unrolled:push(item: is2); }
									}
								}
								return unrolled;
							},
							else: { empty }
						]);
					},
					else: { empty }
				]);
			},
			else: { empty }
		]);
	}

	local Function of Statement is rewriteStmt(
		Statement is st,
		ClassInfo is cls,
		[Member] is fields,
		String is varName,
		String is itemKind,
		String is itemName,
		String is itemType,
		Int is itemIdx,
		Expression is itemTag
	){
		local Statement is res: match(on: st, when: [
			Statement:Expr: local Function of Statement(Expression is e){
				if { itemKind == 'field' && varName != '' } then {
					local Statement is setSt: tryRewriteFieldSet(
						e: e, cls: cls, fields: fields, varName: varName,
						itemName: itemName, itemType: itemType, itemIdx: itemIdx, itemTag: itemTag
					);
					local Boolean is isAssign: match(on: setSt, when: [
						Statement:Assign: local Function of Boolean(Expression is _a, Expression is _b){ return true; },
						else: { false }
					]);
					if { isAssign } then { return setSt; }
				}
				return Statement:Expr(exprStmt: rewriteExpr(
					e: e, cls: cls, fields: fields,
					varName: varName, itemKind: itemKind, itemName: itemName, itemType: itemType, itemIdx: itemIdx, itemTag: itemTag
				));
			},
			Statement:Return: local Function of Statement(Expression is e, Boolean is h){
				local Expression is ne: if({ h }, {
					rewriteExpr(
						e: e, cls: cls, fields: fields, varName: varName,
						itemKind: itemKind, itemName: itemName, itemType: itemType, itemIdx: itemIdx, itemTag: itemTag
					)
				}, { e });
				return Statement:Return(returnExpr: ne, hasReturnExpr: h);
			},
			Statement:VarDecl: local Function of Statement([String] is mods, Type is vt, String is vn, Expression is ie, Boolean is hi){
				local Type is nvt: substType(t: vt, selfName: cls:name, backingType: cls:enumBackingType);
				local Expression is nie: if({ hi }, {
					rewriteExpr(
						e: ie, cls: cls, fields: fields, varName: varName,
						itemKind: itemKind, itemName: itemName, itemType: itemType, itemIdx: itemIdx, itemTag: itemTag
					)
				}, { ie });
				return Statement:VarDecl(modifiers: mods, varType: nvt, varName: vn, initExpr: nie, hasInit: hi);
			},
			Statement:Assign: local Function of Statement(Expression is t, Expression is v){
				local Expression is nt: rewriteExpr(
					e: t, cls: cls, fields: fields, varName: varName,
					itemKind: itemKind, itemName: itemName, itemType: itemType, itemIdx: itemIdx, itemTag: itemTag
				);
				local Expression is nv: rewriteExpr(
					e: v, cls: cls, fields: fields, varName: varName,
					itemKind: itemKind, itemName: itemName, itemType: itemType, itemIdx: itemIdx, itemTag: itemTag
				);
				return Statement:Assign(assignTarget: nt, assignValue: nv);
			},
			Statement:Forward: local Function of Statement([NamedArg] is fargs){
				local [NamedArg] is nfargs: [];
				each fargs { (NamedArg is na)
					local Expression is nav: rewriteExpr(
						e: na:value, cls: cls, fields: fields, varName: varName,
						itemKind: itemKind, itemName: itemName, itemType: itemType, itemIdx: itemIdx, itemTag: itemTag
					);
					nfargs:push(item: NamedArg(name: na:name, value: nav));
				}
				return Statement:Forward(forwardArgs: nfargs);
			},
			else: { st }
		]);
		res:line: st:line;
		return res;
	}

	local Function of Statement is tryRewriteFieldSet(
		Expression is e,
		ClassInfo is cls,
		[Member] is fields,
		String is varName,
		String is itemName,
		String is itemType,
		Int is itemIdx,
		Expression is itemTag
	){
		return match(on: e, when: [
			Expression:Call: local Function of Statement(CallData is cd){
				local Boolean is hitVar: match(on: cd:target, when: [
					Expression:Ident: local Function of Boolean(String is tn){ return tn == varName; },
					else: { false }
				]);
				if { hitVar && cd:name == 'set' && cd:args:length() >= 2 } then {
					local Expression is objE: rewriteExpr(
						e: cd:args:get(index: 0):value, cls: cls, fields: fields, varName: varName,
						itemKind: 'field', itemName: itemName, itemType: itemType, itemIdx: itemIdx, itemTag: itemTag
					);
					local Expression is valE: rewriteExpr(
						e: cd:args:get(index: 1):value, cls: cls, fields: fields, varName: varName,
						itemKind: 'field', itemName: itemName, itemType: itemType, itemIdx: itemIdx, itemTag: itemTag
					);
					return Statement:Assign(assignTarget: Expression:FieldAccess(target: objE, fieldName: itemName), assignValue: valE);
				}
				return Statement:Expr(exprStmt: e);
			},
			else: { Statement:Expr(exprStmt: e) }
		]);
	}

	local Function of Expression is rewriteExpr(
		Expression is e,
		ClassInfo is cls,
		[Member] is fields,
		String is varName,
		String is itemKind,
		String is itemName,
		String is itemType,
		Int is itemIdx,
		Expression is itemTag
	){
		return match(on: e, when: [
			Expression:FieldAccess: local Function of Expression(Expression is t, String is fn){
				local Boolean is hitVar: varName != '' && match(on: t, when: [
					Expression:Ident: local Function of Boolean(String is tn){ return tn == varName; },
					else: { false }
				]);
				if { hitVar } then {
					if { fn == 'name' } then { return Expression:StringLit(value: itemName); }
					if { fn == 'index' } then { return Expression:NumberLit(value: itemIdx, text: '' . itemIdx); }
					if { fn == 'typeName' && itemKind == 'field' } then { return Expression:StringLit(value: itemType); }
				}
				return Expression:FieldAccess(
					target: rewriteExpr(
						e: t, cls: cls, fields: fields, varName: varName,
						itemKind: itemKind, itemName: itemName, itemType: itemType, itemIdx: itemIdx, itemTag: itemTag
					),
					fieldName: fn
				);
			},
			Expression:Path: local Function of Expression([String] is segs){
				if { varName != '' && segs:length() == 2 && segs:get(index: 0) == varName } then {
					local String is fn: segs:get(index: 1);
					if { fn == 'name' } then { return Expression:StringLit(value: itemName); }
					if { fn == 'index' } then { return Expression:NumberLit(value: itemIdx, text: '' . itemIdx); }
					if { fn == 'typeName' && itemKind == 'field' } then { return Expression:StringLit(value: itemType); }
				}
				return Expression:Path(segments: segs);
			},
			Expression:Call: local Function of Expression(CallData is cd){
				# :firstVariant() / :firstVariant():ref() / :firstVariant():tag()
				if { isSelfIdentExpr(e: cd:target) && cd:name == 'firstVariant' && cls:enumVariantNames:length() > 0 } then {
					return Expression:Path(segments: [cls:name, cls:enumVariantNames:get(index: 0)]);
				}
				local Boolean is fvTarget: match(on: cd:target, when: [
					Expression:Call: local Function of Boolean(CallData is innerCd){
						return isSelfIdentExpr(e: innerCd:target) && innerCd:name == 'firstVariant';
					},
					else: { false }
				]);
				if { fvTarget && cls:enumVariantNames:length() > 0 } then {
					if { cd:name == 'tag' } then {
						if { cls:enumVariantTags:length() > 0 } then {
							return cloneLeafExpr(e: cls:enumVariantTags:get(index: 0));
						}
						return Expression:NumberLit(value: 0, text: '0');
					}
					if { cd:name == 'ref' } then { return Expression:Path(segments: [cls:name, cls:enumVariantNames:get(index: 0)]); }
				}
				# v:ref() / v:tag() / f:get(obj: ...)
				local Boolean is hitVar: varName != '' && match(on: cd:target, when: [
					Expression:Ident: local Function of Boolean(String is tn){ return tn == varName; },
					else: { false }
				]);
				if { hitVar && itemKind == 'variant' } then {
					if { cd:name == 'ref' } then { return Expression:Path(segments: [cls:name, itemName]); }
					if { cd:name == 'tag' } then { return cloneLeafExpr(e: itemTag); }
				}
				if { hitVar && itemKind == 'field' && cd:name == 'get' && cd:args:length() >= 1 } then {
					local Expression is objE: rewriteExpr(
						e: cd:args:get(index: 0):value, cls: cls, fields: fields, varName: varName,
						itemKind: itemKind, itemName: itemName, itemType: itemType, itemIdx: itemIdx, itemTag: itemTag
					);
					return Expression:FieldAccess(target: objE, fieldName: itemName);
				}
				local Expression is nt: rewriteExpr(
					e: cd:target, cls: cls, fields: fields, varName: varName,
					itemKind: itemKind, itemName: itemName, itemType: itemType, itemIdx: itemIdx, itemTag: itemTag
				);
				local [NamedArg] is nargs: [];
				each cd:args { (NamedArg is na)
					local Expression is nav: rewriteExpr(
						e: na:value, cls: cls, fields: fields, varName: varName,
						itemKind: itemKind, itemName: itemName, itemType: itemType, itemIdx: itemIdx, itemTag: itemTag
					);
					nargs:push(item: NamedArg(name: na:name, value: nav));
				}
				local CallData is ncd: (target: nt, name: cd:name, args: nargs);
				ncd:bareProvider: cd:bareProvider;
				ncd:isBareCall: cd:isBareCall;
				ncd:isInfixCall: cd:isInfixCall;
				ncd:isImplicitCtor: cd:isImplicitCtor;
				ncd:endedWithBlock: cd:endedWithBlock;
				ncd:scopedRemainder: cd:scopedRemainder;
				return Expression:Call(call: ncd);
			},
			Expression:AnonFn: local Function of Expression(Type is rt, [Parameter] is ps, [Statement] is body){
				local Type is nrt: substType(t: rt, selfName: cls:name, backingType: cls:enumBackingType);
				local [Parameter] is nps: [];
				each ps { (Parameter is p)
					local Parameter is np: (name: p:name, paramType: substType(t: p:paramType, selfName: cls:name, backingType: cls:enumBackingType));
					np:hasDefault: p:hasDefault;
					np:defaultExpr: p:defaultExpr;
					np:isVariadic: p:isVariadic;
					nps:push(item: np);
				}
				local [Statement] is nbody: rewriteStmts(
					stmts: body, cls: cls, fields: fields, varName: varName,
					itemKind: itemKind, itemName: itemName, itemType: itemType, itemIdx: itemIdx, itemTag: itemTag
				);
				return Expression:AnonFn(returnType: nrt, params: nps, body: nbody);
			},
			Expression:Binary: local Function of Expression(String is op, Expression is l, Expression is r){
				local Expression is nl: rewriteExpr(
					e: l, cls: cls, fields: fields, varName: varName,
					itemKind: itemKind, itemName: itemName, itemType: itemType, itemIdx: itemIdx, itemTag: itemTag
				);
				local Expression is nr: rewriteExpr(
					e: r, cls: cls, fields: fields, varName: varName,
					itemKind: itemKind, itemName: itemName, itemType: itemType, itemIdx: itemIdx, itemTag: itemTag
				);
				return Expression:Binary(op: op, left: nl, right: nr);
			},
			Expression:Unary: local Function of Expression(String is op, Expression is opd){
				local Expression is no: rewriteExpr(
					e: opd, cls: cls, fields: fields, varName: varName,
					itemKind: itemKind, itemName: itemName, itemType: itemType, itemIdx: itemIdx, itemTag: itemTag
				);
				return Expression:Unary(op: op, operand: no);
			},
			Expression:ArrayLit: local Function of Expression([Expression] is items){
				local [Expression] is ni: [];
				each items { (Expression is it)
					ni:push(item: rewriteExpr(
						e: it, cls: cls, fields: fields, varName: varName,
						itemKind: itemKind, itemName: itemName, itemType: itemType, itemIdx: itemIdx, itemTag: itemTag
					));
				}
				return Expression:ArrayLit(items: ni);
			},
			Expression:MapLit: local Function of Expression([Expression] is ks, [Expression] is vs){
				local [Expression] is nks: [];
				local [Expression] is nvs: [];
				each ks { (Expression is k)
					nks:push(item: rewriteExpr(
						e: k, cls: cls, fields: fields, varName: varName,
						itemKind: itemKind, itemName: itemName, itemType: itemType, itemIdx: itemIdx, itemTag: itemTag
					));
				}
				each vs { (Expression is v)
					nvs:push(item: rewriteExpr(
						e: v, cls: cls, fields: fields, varName: varName,
						itemKind: itemKind, itemName: itemName, itemType: itemType, itemIdx: itemIdx, itemTag: itemTag
					));
				}
				return Expression:MapLit(keys: nks, values: nvs);
			},
			Expression:Cast: local Function of Expression(Expression is inner, String is tgt, [Expression] is args){
				local String is ntgt: if({ tgt == ':' }, { cls:name }, { if({ tgt == 'BackingType' && cls:enumBackingType != '' }, { cls:enumBackingType }, { tgt }) });
				local [Expression] is nargs: [];
				each args { (Expression is a)
					nargs:push(item: rewriteExpr(
						e: a, cls: cls, fields: fields, varName: varName,
						itemKind: itemKind, itemName: itemName, itemType: itemType, itemIdx: itemIdx, itemTag: itemTag
					));
				}
				return Expression:Cast(
					inner: rewriteExpr(
						e: inner, cls: cls, fields: fields, varName: varName,
						itemKind: itemKind, itemName: itemName, itemType: itemType, itemIdx: itemIdx, itemTag: itemTag
					),
					target: ntgt,
					args: nargs
				);
			},
			Expression:Index: local Function of Expression(Expression is tgt, Expression is idx){
				return Expression:Index(
					target: rewriteExpr(
						e: tgt, cls: cls, fields: fields, varName: varName,
						itemKind: itemKind, itemName: itemName, itemType: itemType, itemIdx: itemIdx, itemTag: itemTag
					),
					index: rewriteExpr(
						e: idx, cls: cls, fields: fields, varName: varName,
						itemKind: itemKind, itemName: itemName, itemType: itemType, itemIdx: itemIdx, itemTag: itemTag
					)
				);
			},
			else: { cloneLeafExpr(e: e) }
		]);
	}

	local Function of Expression is cloneLeafExpr(Expression is e){
		return match(on: e, when: [
			Expression:Ident: local Function of Expression(String is nm){ return Expression:Ident(name: nm); },
			Expression:StringLit: local Function of Expression(String is v){ return Expression:StringLit(value: v); },
			Expression:NumberLit: local Function of Expression(Int is v, String is t){ return Expression:NumberLit(value: v, text: t); },
			Expression:FloatLit: local Function of Expression(String is t){ return Expression:FloatLit(text: t); },
			Expression:BoolLit: local Function of Expression(Boolean is b){ return Expression:BoolLit(value: b); },
			Expression:Path: local Function of Expression([String] is segs){ return Expression:Path(segments: segs); },
			Expression:Unary: local Function of Expression(String is op, Expression is opd){
				return Expression:Unary(op: op, operand: cloneLeafExpr(e: opd));
			},
			else: { e }
		]);
	}
}
