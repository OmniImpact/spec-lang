#! Package base:plugin:specobj
#! Desugars a VALUE enum (variants without payloads) into the class
#! model: the variants become HELD members holding
#! enum instances constructed with their tags, the backing value rides
#! a synthesized instance field, and the per-enum contract methods
#! (value/of/values/toString) are synthesized as plain Spec members.
#! name/ordinal are NOT synthesized — the Enum root implements the
#! identity scan reflectively over the held metadata. The tagged shape
#! (variants with parameters) desugars to nested subclasses whose
#! constant-returning name()/ordinal() overrides replace the root's
#! reflective scan with zero per-instance tag/name field overhead.

Class is EnumDesugar{
	replace [String] is namespace: ['base', 'plugin', 'specobj'];

	merge [[String]] is using: [
		['base', 'compiler', 'ast', [ClassInfo, Member, MemberKind, Type, Parameter, Expression, CallData, Statement, NamedArg]]
	];

	## Rewrites a parsed enum into its class-model form, in place.
	## Value enums (payload-less variants) desugar to held members; tagged
	## enums (variants with parameters) desugar to nested subclasses —
	## the payload fields are real fields, the base carries the tag
	## machinery, and the variant constructors resolve as nested-class
	## construction shorthand (`Result:Ok(data: 'x')`).
	##
	## @param c: The parsed enum ClassInfo (baseClass stays the enum root).
	## @param backingType: The sugar's `of` type (Int when unspelled).
	## @return: The same ClassInfo, desugared.
	Function of Boolean is isArrayExpr(Expression is expr){
		return match(on: expr, when: [
			Expression:ArrayLit: local Function of Boolean([Expression] is items){ return true; },
			else: { false }
		]);
	}

	local Function of Boolean is hasStaticMod(Member is m){
		local Boolean is found: false;
		local Int is i: 0;
		while { !found && i < m:modifiers:length() } {
			if { m:modifiers:get(index: i) == 'static' } then { found: true; }
			i++;
		}
		return found;
	}

	Function of ClassInfo is desugar(ClassInfo is c, String is backingType){
		local Boolean is isTagged: false;
		local Int is mi: 0;
		while { !isTagged && mi < c:members:length() } {
			local Member is m: c:members:get(index: mi);
			local Boolean is isVariant: hasStaticMod(m: m);
			if { isVariant && m:params:length() > 0 } then {
				isTagged: true;
			}
			mi++;
		}
		if { isTagged } then {
			return desugarTagged(c: c);
		}
		return desugarValue(c: c, backingType: backingType);
	}

	## The tagged desugaring: the base carries the tag machinery, each
	## variant becomes a nested subclass with real payload fields.
	##
	## @param c: The parsed enum ClassInfo.
	## @return: The same ClassInfo, desugared.
	Function of ClassInfo is desugarTagged(ClassInfo is c){
		local String is name: c:name;
		local [Member] is out: [];
		local [Member] is variants: [];
		local [Member] is common: [];
		times c:members:length() { (Int is mi)
			local Member is m: c:members:get(index: mi);
			if { m:hasInit && isArrayExpr(expr: m:initExpr) && m:params:length() == 0 } then {
				out:push(item: m);
			} else {
				if { hasStaticMod(m: m) } then {
					variants:push(item: m);
				} else {
					common:push(item: m);
				}
			}
		}

		# Base fallback overrides (avoid reflective held scan on tagged enums);
		# each concrete variant subclass overrides name() and ordinal() with constants.
		local Member is nameFn: (kind: MemberKind:METHOD);
		nameFn:modifiers: ['replace'];
		nameFn:memberType: Type(name: 'String');
		nameFn:name: 'name';
		local [Statement] is nameBody: [];
		nameBody:push(item: tailReturn(expr: strLit(text: '')));
		nameFn:body: nameBody;
		out:push(item: nameFn);
		local Member is ordFn: (kind: MemberKind:METHOD);
		ordFn:modifiers: ['replace'];
		ordFn:memberType: Type(name: 'Int');
		ordFn:name: 'ordinal';
		local [Statement] is ordBody: [];
		ordBody:push(item: tailReturn(expr: Expression:NumberLit(value: -1, text: '-1')));
		ordFn:body: ordBody;
		out:push(item: ordFn);

		# Shared product members (common fields and methods).
		times common:length() { (Int is ci)
			out:push(item: common:get(index: ci));
		}

		# The variants: nested subclasses carrying real payload fields,
		# their constructors stamping the tag and the variant name.
		times variants:length() { (Int is idx)
			local Member is m: variants:get(index: idx);
			local ClassInfo is sub: (name: m:name, baseClass: name, members: []);
			sub:setLine(line: m:line);
			sub:setSourceFile(file: c:sourceFile);
			local [Member] is subMembers: [];
			times m:params:length() { (Int is pi)
				local Parameter is p: m:params:get(index: pi);
				local Member is pf: (kind: MemberKind:FIELD);
				pf:memberType: p:paramType;
				pf:name: p:name;
				subMembers:push(item: pf);
			}
			local Member is subInit: (kind: MemberKind:METHOD);
			subInit:memberType: Type(name: '');
			subInit:name: 'init';
			subInit:params: m:params;
			# Generic enums: the nested variant checks as its own class, so it
			# carries the root's type parameters — payload field types bound
			# to them pass validation and substitute at instantiation.
			sub:setTypeParams(params: c:typeParams);
			sub:setTypeParamDefaults(defaults: c:typeParamDefaults);
			local [Statement] is initBody: [];
			times m:params:length() { (Int is pi)
				local Parameter is p: m:params:get(index: pi);
				local Statement is a: Statement:Assign(assignTarget: selfPath(member: p:name), assignValue: ident(name: p:name));
				initBody:push(item: a);
			}
			subInit:body: initBody;
			subMembers:push(item: subInit);
			local Member is subNameFn: (kind: MemberKind:METHOD);
			subNameFn:modifiers: ['replace'];
			subNameFn:memberType: Type(name: 'String');
			subNameFn:name: 'name';
			local [Statement] is subNameBody: [];
			subNameBody:push(item: tailReturn(expr: strLit(text: m:name)));
			subNameFn:body: subNameBody;
			subMembers:push(item: subNameFn);
			local Member is subOrdFn: (kind: MemberKind:METHOD);
			subOrdFn:modifiers: ['replace'];
			subOrdFn:memberType: Type(name: 'Int');
			subOrdFn:name: 'ordinal';
			local [Statement] is subOrdBody: [];
			subOrdBody:push(item: tailReturn(expr: Expression:NumberLit(value: idx, text: '' . idx)));
			subOrdFn:body: subOrdBody;
			subMembers:push(item: subOrdFn);
			sub:members: subMembers;
			local Member is nest: (kind: MemberKind:CLASS);
			nest:name: m:name;
			nest:nestedClass: sub;
			nest:line: m:line;
			out:push(item: nest);
		}

		c:members: out;
		return c;
	}

	local Function of Boolean is exprHasUsingAs(Expression is expr, String is target){
		return match(on: expr, when: [
			Expression:UsingAs: local Function of Boolean(String is clsName, [NamedArg] is _a){
				return clsName == target;
			},
			Expression:ArrayLit: local Function of Boolean([Expression] is items){
				local Boolean is hit: false;
				times items:length() { (Int is ii)
					if { !hit && exprHasUsingAs(expr: items:get(index: ii), target: target) } then {
						hit: true;
					}
				}
				return hit;
			},
			else: { false }
		]);
	}

	## The value-enum desugaring.
	##
	## @param c: The parsed enum ClassInfo.
	## @param backingType: The sugar's `of` type (Int when unspelled).
	## @return: The same ClassInfo, desugared.
	Function of ClassInfo is desugarValue(ClassInfo is c, String is backingType){
		local String is name: c:name;
		local [Member] is out: [];
		local [Member] is variants: [];
		local [Member] is common: [];
		local Boolean is hasExistingUsing: false;
		# Loader directives (array-valued members) stay plain members;
		# variants collect for the held rewrite; common members preserved.
		times c:members:length() { (Int is mi)
			local Member is m: c:members:get(index: mi);
			if { m:hasInit && isArrayExpr(expr: m:initExpr) && m:params:length() == 0 } then {
				if { m:name == 'using' } then {
					hasExistingUsing: true;
				}
				out:push(item: m);
			} else {
				if { hasStaticMod(m: m) } then {
					variants:push(item: m);
				} else {
					common:push(item: m);
				}
			}
		}

		# Record enum metadata for compile-time `:variants()` specialization.
		c:enumBackingType: backingType;
		local [String] is vNames: [];
		local [Expression] is vTags: [];
		times variants:length() { (Int is vi)
			local Member is vm: variants:get(index: vi);
			vNames:push(item: vm:name);
			vTags:push(item: vm:initExpr);
		}
		c:enumVariantNames: vNames;
		c:enumVariantTags: vTags;

		# The synthesized contract methods call `Conditional:if` — the
		# class gains the as-import (the standard Conditional grant).
		local [Expression] is entryItems: [];
		entryItems:push(item: strLit(text: 'base'));
		entryItems:push(item: strLit(text: 'sys'));
		local [NamedArg] is emptyAsArgs: [];
		local Expression is asFn: Expression:UsingAs(className: 'Conditional', args: emptyAsArgs);
		entryItems:push(item: asFn);
		local Expression is entry: Expression:ArrayLit(items: entryItems);
		if { !hasExistingUsing } then {
			local Member is using: (kind: MemberKind:FIELD);
			local Type is usingInner: (name: 'List');
			usingInner:params: [Type(name: 'String')];
			local Type is usingType: (name: 'List');
			usingType:params: [usingInner];
			using:memberType: usingType;
			using:name: 'using';
			local [Expression] is usingItems: [entry];
			local Expression is usingArr: Expression:ArrayLit(items: usingItems);
			using:initExpr: usingArr;
			using:hasInit: true;
			out:push(item: using);
		} else {
			times out:length() { (Int is oi)
				local Member is om: out:get(index: oi);
				if { om:name == 'using' && !exprHasUsingAs(expr: om:initExpr, target: 'Conditional') } then {
					match om:initExpr when [
						Expression:ArrayLit: local Function([Expression] is items){
							items:push(item: entry);
						},
						else: {}
					]
				}
			}
		}

		# The synthesized backing field and constructor: the tag travels
		# as the instance's own data.
		local Member is backing: (kind: MemberKind:FIELD);
		backing:memberType: Type(name: backingType);
		backing:name: '_backing';
		out:push(item: backing);

		local Member is ctor: (kind: MemberKind:METHOD);
		ctor:memberType: Type(name: '');
		ctor:name: 'init';
		local [Parameter] is ctorParams: [];
		local Parameter is cp: (name: 'v', paramType: Type(name: backingType));
		ctorParams:push(item: cp);
		ctor:params: ctorParams;
		local [Statement] is ctorBody: [];
		local Statement is assign: Statement:Assign(assignTarget: selfPath(member: '_backing'), assignValue: ident(name: 'v'));
		ctorBody:push(item: assign);
		ctor:body: ctorBody;
		out:push(item: ctor);

		# The variants: held members holding instances constructed with
		# their tags. Untagged variants keep their ordinal-as-tag.
		times variants:length() { (Int is vi)
			local Member is m: variants:get(index: vi);
			local Member is hv: (kind: MemberKind:FIELD);
			hv:modifiers: ['held'];
			hv:memberType: Type(name: name);
			hv:name: m:name;
			hv:initExpr: ctorCall(enumName: name, tagExpr: m:initExpr);
			hv:hasInit: true;
			hv:line: m:line;
			out:push(item: hv);
		}

		# The contract methods, synthesized from the variant list.
		# name/ordinal are NOT synthesized: the Enum root implements the
		# identity scan reflectively over the held metadata (the variants
		# are the held fields in declaration order), and every desugared
		# enum inherits it.
		out:push(item: synthValue(backingType: backingType));
		out:push(item: synthOf(name: name, backingType: backingType, variants: variants));
		out:push(item: synthValues(name: name, variants: variants));
		# The sugar's render contract: variants render their NAME (the
		# legacy emission's behavior), not the default TypeName@hash —
		# unless the user already supplied a custom toString().
		local Boolean is hasUserToString: false;
		times common:length() { (Int is ui)
			if { common:get(index: ui):name == 'toString' } then {
				hasUserToString: true;
			}
		}
		if { !hasUserToString } then {
			local [Statement] is tsBody: [];
			times variants:length() { (Int is vi)
				local Member is v: variants:get(index: vi);
				local Expression is cond: eq(left: ident(name: ':'), right: variantRef(enumName: name, variant: v:name));
				tsBody:push(item: guardIf(cond: cond, val: strLit(text: v:name)));
			}
			tsBody:push(item: tailReturn(expr: strLit(text: name)));
			out:push(item: synthToString(body: tsBody));
		}

		times common:length() { (Int is ci)
			out:push(item: common:get(index: ci));
		}

		c:members: out;
		return c;
	}

	## Builds `Name:init(tag)` — the variant's holding initializer.
	Function of Expression is ctorCall(String is enumName, Expression is tagExpr){
		local [NamedArg] is args: [];
		args:push(item: NamedArg(name: '', value: tagExpr));
		return Expression:Call(call: CallData(target: ident(name: enumName), name: 'init', args: args));
	}

	Function of Expression is ident(String is name){
		return Expression:Ident(name: name);
	}

	Function of Expression is selfPath(String is member){
		return Expression:Path(segments: [':', member]);
	}

	## Builds `Name:Variant` — the qualified held reference.
	Function of Expression is variantRef(String is enumName, String is variant){
		return Expression:Path(segments: [enumName, variant]);
	}

	## Builds the equality `left == right`.
	Function of Expression is eq(Expression is left, Expression is right){
		return Expression:Binary(op: '==', left: left, right: right);
	}

	## Builds `{ return <expr>; }` — the single-statement closure body.
	Function of [Statement] is returnBody(Expression is expr){
		local [Statement] is body: [];
		local Statement is r: Statement:Return(returnExpr: expr, hasReturnExpr: true);
		body:push(item: r);
		return body;
	}

	## Builds `if({ <cond> }, { return <val>; });`
	## as an expression statement.
	Function of Statement is guardIf(Expression is cond, Expression is val){
		local [NamedArg] is args: [];
		local [Parameter] is emptyParams: [];
		local Expression is checkFn: Expression:AnonFn(returnType: Type(name: ''), params: emptyParams, body: returnBody(expr: cond));
		args:push(item: NamedArg(name: 'check', value: checkFn));
		local Expression is thenFn: Expression:AnonFn(returnType: Type(name: ''), params: emptyParams, body: returnBody(expr: val));
		args:push(item: NamedArg(name: 'then', value: thenFn));
		local Expression is call: Expression:Call(call: CallData(target: ident(name: 'Conditional'), name: 'if', args: args));
		local Statement is s: Statement:Expr(exprStmt: call);
		return s;
	}

	## value(): the backing tag rides the instance.
	Function of Member is synthValue(String is backingType){
		local Member is m: (kind: MemberKind:METHOD);
		m:memberType: Type(name: backingType);
		m:name: 'value';
		local [Statement] is body: [];
		body:push(item: tailReturn(expr: selfPath(member: '_backing')));
		m:body: body;
		return m;
	}

	## of(v): the reverse lookup over the tags; the first variant is the
	## no-match default (the sugar's historical empty-tag default).
	## HELD: the class-name dispatch is receiver-free.
	Function of Member is synthOf(String is name, String is backingType, [Member] is variants){
		local Member is m: (kind: MemberKind:METHOD);
		m:modifiers: ['held'];
		m:memberType: Type(name: name);
		m:name: 'of';
		local [Parameter] is params: [];
		# The parameter is 'value' — the sugar's call convention
		# (Color:of(value: ...)). The call-argument formatter matches
		# call-site names against parameter names, so any other spelling
		# drops the argument and every lookup degenerates to the
		# no-match default.
		params:push(item: Parameter(name: 'value', paramType: Type(name: backingType)));
		m:params: params;
		local [Statement] is body: [];
		if { variants:length() > 0 } then {
			local Member is first: variants:get(index: 0);
			times variants:length() { (Int is vi)
				local Member is v: variants:get(index: vi);
				local Expression is cond: eq(left: ident(name: 'value'), right: v:initExpr);
				body:push(item: guardIf(cond: cond, val: variantRef(enumName: name, variant: v:name)));
			}
			body:push(item: tailReturn(expr: variantRef(enumName: name, variant: first:name)));
		}
		m:body: body;
		return m;
	}

	## toString(): the variant name — the sugar's render contract. The
	## name() dispatch needs the variants, so the caller wires the body.
	Function of Member is synthToString([Statement] is body){
		local Member is m: (kind: MemberKind:METHOD);
		m:modifiers: ['replace'];
		m:memberType: Type(name: 'String');
		m:name: 'toString';
		m:body: body;
		return m;
	}

	## values(): the instances in declaration order. HELD: receiver-free.
	Function of Member is synthValues(String is name, [Member] is variants){
		local Member is m: (kind: MemberKind:METHOD);
		m:modifiers: ['held'];
		local Type is listT: (name: 'List');
		listT:params: [Type(name: name)];
		m:memberType: listT;
		m:name: 'values';
		local [Statement] is body: [];
		local Type is declT: (name: 'List');
		declT:params: [Type(name: name)];
		local [Expression] is emptyItems: [];
		local Statement is decl: Statement:VarDecl(
			modifiers: ['local'], varType: declT, varName: 'all',
			initExpr: Expression:ArrayLit(items: emptyItems), hasInit: true
		);
		body:push(item: decl);
		times variants:length() { (Int is vi)
			local Member is v: variants:get(index: vi);
			local [NamedArg] is args: [];
			args:push(item: NamedArg(name: 'item', value: variantRef(enumName: name, variant: v:name)));
			local Expression is call: Expression:Call(call: CallData(target: ident(name: 'all'), name: 'push', args: args));
			local Statement is s: Statement:Expr(exprStmt: call);
			body:push(item: s);
		}
		body:push(item: tailReturn(expr: ident(name: 'all')));
		m:body: body;
		return m;
	}

	Function of Expression is strLit(String is text){
		return Expression:StringLit(value: text);
	}

	## The final `return <expr>;` of a synthesized body.
	Function of Statement is tailReturn(Expression is expr){
		local Statement is r: Statement:Return(returnExpr: expr, hasReturnExpr: true);
		return r;
	}
}
