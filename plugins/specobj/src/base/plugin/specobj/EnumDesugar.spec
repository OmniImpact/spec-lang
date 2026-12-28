#! Package base:plugin:specobj
#! Desugars a VALUE enum (variants without payloads) into the class
#! model: the variants become zero-field HELD singleton members and
#! variant metadata is recorded on [ClassInfo] for compile-time
#! specialization of [Enum]'s contract methods (`name`, `ordinal`,
#! `value`, `values`, `of`). Tagged enums (variants with parameters)
#! desugar to nested subclasses with constant-returning `name()` and
#! `ordinal()` overrides.

Class is EnumDesugar{
	replace [String] is namespace: ['base', 'plugin', 'specobj'];

	merge [[String]] is using: [
		['base', 'compiler', 'ast', [ClassInfo, Member, MemberKind, Type, Parameter, Expression, CallData, Statement, NamedArg]]
	];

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

	## Rewrites a parsed enum into its class-model form, in place.
	##
	## @param c: The parsed enum ClassInfo (baseClass stays the enum root).
	## @param backingType: The sugar's `of` type (Int when unspelled).
	## @return: The same ClassInfo, desugared.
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

	## The tagged desugaring: each variant becomes a nested subclass with
	## real payload fields and constant-returning `name()` / `ordinal()`.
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

		# Base fallback overrides; each concrete variant subclass overrides
		# name() and ordinal() with constants.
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

		# The variants: nested subclasses carrying real payload fields.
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

	## The value-enum desugaring: zero synthesized fields and zero
	## synthesized contract methods. Emits `held` singletons and records
	## variant metadata on [ClassInfo] for [ScopeSpecializer].
	##
	## @param c: The parsed enum ClassInfo.
	## @param backingType: The sugar's `of` type (Int when unspelled).
	## @return: The same ClassInfo, desugared.
	Function of ClassInfo is desugarValue(ClassInfo is c, String is backingType){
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

		# Zero-field constructor and held variant singletons: `held Name is Variant: Name:init()`.
		local Member is ctor: (kind: MemberKind:METHOD);
		ctor:memberType: Type(name: '');
		ctor:name: 'init';
		ctor:body: [];
		out:push(item: ctor);

		times variants:length() { (Int is vi)
			local Member is m: variants:get(index: vi);
			local Member is hv: (kind: MemberKind:FIELD);
			hv:modifiers: ['held'];
			hv:memberType: Type(name: name);
			hv:name: m:name;
			hv:initExpr: zeroArgCtorCall(enumName: name);
			hv:hasInit: true;
			hv:line: m:line;
			out:push(item: hv);
		}

		times common:length() { (Int is ci)
			out:push(item: common:get(index: ci));
		}

		c:members: out;
		return c;
	}

	## Builds `Name:init()` — the zero-field singleton initializer.
	local Function of Expression is zeroArgCtorCall(String is enumName){
		local [NamedArg] is args: [];
		return Expression:Call(call: CallData(target: ident(name: enumName), name: 'init', args: args));
	}

	local Function of Expression is ident(String is name){
		return Expression:Ident(name: name);
	}

	local Function of Expression is selfPath(String is member){
		return Expression:Path(segments: [':', member]);
	}

	local Function of Expression is strLit(String is text){
		return Expression:StringLit(value: text);
	}

	local Function of Statement is tailReturn(Expression is expr){
		local Statement is r: Statement:Return(returnExpr: expr, hasReturnExpr: true);
		return r;
	}
}
