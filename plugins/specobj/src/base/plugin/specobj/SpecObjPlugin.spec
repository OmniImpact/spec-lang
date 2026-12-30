#! Package base:plugin:specobj
#! Standard OOP compiler plugin for Spec: provides the Object, Class, Partial,
#! Interface, and Enum declaration kinds, Enum desugaring, and contract checks.

Class of ICompilerPlugin is SpecObjPlugin{
	replace [String] is namespace: ['base', 'plugin', 'specobj'];

	merge [[String]] is using: [
		['base', 'compiler', 'ast', [ClassInfo, Member, MemberKind, Type]],
		['base', 'compiler', 'lexer', Keyword],
		['base', 'compiler', 'plugin', [ICompilerPlugin, PluginCheckContext]],
		['base', 'plugin', 'specobj', EnumDesugar],
		['base', 'struct', Map]
	];

	replace Function of String is pluginName(){
		return 'specobj';
	}

	replace Function of [String] is declarationHeaders(){
		return ['Any', 'Object', 'Class', 'Partial', 'Interface', 'Form'];
	}

	replace Function of [String] is enumHeaders(){
		return ['Enum'];
	}

	replace Function of [String] is valueTypeHeaders(){
		return ['Form'];
	}

	replace Function of String is listType(){
		return '';
	}

	replace Function of String is tableType(){
		return '';
	}

	replace Function of ClassInfo is onDesugarEnum(ClassInfo is cls, String is backingType){
		if { cls:declKind != 'Enum' } then {
			return cls;
		}
		return EnumDesugar():desugar(c: cls, backingType: backingType);
	}

	local Function of Boolean is isSysInternalClass(ClassInfo is cls){
		local String is ns: cls:namespaceJoined();
		if { ns == 'base:sysinternal' || ns:startsWith(prefix: 'base:sysinternal:') } then {
			return true;
		}
		return cls:sourceFile:contains(needle: 'base/sysinternal/');
	}

	replace Function is onCheckClass(ClassInfo is cls, PluginCheckContext is ctx){
		if { cls:declKind == 'Interface' } then {
			checkInterfaceDecl(cls: cls, ctx: ctx);
		} else if { cls:declKind == 'Form' } then {
			checkFormDecl(cls: cls, ctx: ctx);
		} else {
			if { cls:declKind == 'Class' && !ctx:isImplicitRoot(name: cls:name) && !isSysInternalClass(cls: cls) } then {
				checkConcreteClassNoAbstracts(cls: cls, ctx: ctx);
				checkConcreteClassImplementsAbstracts(cls: cls, ctx: ctx);
			}
		}
	}

	local Function of Boolean is isSimpleValueEnum(ClassInfo is ecls){
		if { ecls:name == '' || ecls:declKind != 'Enum' } then { return false; }
		local Boolean is simple: true;
		times ecls:members:length() { (Int is mi)
			local Member is em: ecls:members:get(index: mi);
			if { em:kind == MemberKind:CLASS } then {
				simple: false;
			}
		}
		return simple;
	}

	local Function of String is unwrappedFieldTypeName(Type is ft){
		if { ft:isReadOnly() && ft:params:length() > 0 } then {
			return ft:params:get(index: 0):name;
		}
		return ft:name;
	}

	local Function of Boolean is hasFormCycle(String is curName, String is targetName, PluginCheckContext is ctx, Map of Boolean is visited){
		if { curName == targetName } then { return true; }
		if { visited:has(key: curName) } then { return false; }
		visited:set(key: curName, value: true);
		local ClassInfo is c: ctx:findClass(name: curName);
		if { c:name == '' || c:declKind != 'Form' } then { return false; }
		local Boolean is found: false;
		times c:members:length() { (Int is mi)
			local Member is m: c:members:get(index: mi);
			local String is fn: if({ m:kind == MemberKind:FIELD && !m:hasModifier(kw: Keyword:HELD) }, { unwrappedFieldTypeName(ft: m:memberType) }, { '' });
			if { !found && fn != '' && fn != 'namespace' && fn != 'using' && fn != 'castable' } then {
				local ClassInfo is fc: ctx:findClass(name: fn);
				if { fc:name != '' && fc:declKind == 'Form' && hasFormCycle(curName: fc:name, targetName: targetName, ctx: ctx, visited: visited) } then {
					found: true;
				}
			}
		}
		return found;
	}

	local Function is checkFormFieldMember(ClassInfo is cls, Member is m, PluginCheckContext is ctx){
		local Boolean is isMeta: m:name == 'namespace' || m:name == 'using' || m:name == 'castable';
		if { isMeta } then { return; }
		if { m:memberType:isScalarPrimitive() } then { return; }
		local String is ftn: unwrappedFieldTypeName(ft: m:memberType);
		if { ftn != '' } then {
			local ClassInfo is fcls: ctx:findClass(name: ftn);
			if { fcls:name != '' && fcls:declKind == 'Form' } then {
				if { hasFormCycle(curName: fcls:name, targetName: cls:name, ctx: ctx, visited: Map()) } then {
					ctx:addError(
						line: m:line,
						msg: "Form '{{cls:name}}' field '{{m:name}}' creates a recursive value cycle via '{{fcls:name}}'."
					);
				}
				return;
			}
			if { m:memberType:isReadOnly() } then { return; }
			if { isSimpleValueEnum(ecls: fcls) || ctx:isImmutableClass(name: ftn) } then { return; }
		} else if { m:memberType:isReadOnly() } then {
			return;
		}
		ctx:addError(
			line: m:line,
			msg: "Form '{{cls:name}}' field '{{m:name}}' has mutable or unsupported type '{{ftn}}'; Form fields must be scalar primitives, simple value Enums, Forms, read-only '<<T>>', or structurally immutable classes."
		);
	}

	local Function is checkFormDecl(ClassInfo is cls, PluginCheckContext is ctx){
		times cls:baseClasses:length() { (Int is bi)
			local String is bn: cls:baseClasses:get(index: bi);
			if { bn != '' && !ctx:isImplicitRoot(name: bn) } then {
				ctx:addError(
					line: cls:line,
					msg: "Form '{{cls:name}}' cannot extend '{{bn}}'; forms are flat value types and do not support inheritance."
				);
			}
		}
		times cls:members:length() { (Int is mi)
			local Member is m: cls:members:get(index: mi);
			if { m:kind == MemberKind:METHOD && !m:hasModifier(kw: Keyword:HELD) && ctx:isAbstractMethod(m: m) } then {
				ctx:addError(
					line: m:line,
					msg: "Form '{{cls:name}}' cannot declare abstract method '{{m:name}}'."
				);
			} else if { m:kind == MemberKind:FIELD && !m:hasModifier(kw: Keyword:HELD) } then {
				checkFormFieldMember(cls: cls, m: m, ctx: ctx);
			}
		}
	}

	replace Function of String is implicitParentFor(ClassInfo is cls){
		if { cls:declKind == 'Object' } then {
			return 'Object';
		}
		if { cls:declKind == 'Interface' || cls:declKind == 'Partial' } then {
			return cls:declKind;
		}
		if { cls:declKind == 'Class' || cls:declKind == 'Form' } then {
			return 'Class';
		}
		return '';
	}

	replace Function of [String] is implicitRootClasses(){
		return ['Object', 'Class', 'Partial', 'Interface', 'Enum'];
	}

	replace Function is onCheckInstantiate(ClassInfo is cls, String is site, PluginCheckContext is ctx){
		if { cls:declKind == 'Interface' } then {
			local String is iMsg: if({ site == 'ctor-ref' }, {
				"Cannot reference constructor 'init' on interface '{{cls:name}}'."
			}, {
				"Cannot instantiate interface '{{cls:name}}'."
			});
			ctx:addError(line: cls:line, msg: iMsg);
			return;
		}
		if { cls:declKind == 'Partial' } then {
			local String is pMsg: if({ site == 'ctor-ref' }, {
				"Cannot reference constructor 'init' on partial class '{{cls:name}}'."
			}, {
				"Cannot instantiate partial class '{{cls:name}}'; extend it with a concrete Class."
			});
			ctx:addError(line: cls:line, msg: pMsg);
			return;
		}
		if { cls:declKind == 'Enum' && site == 'ctor-ref' } then {
			ctx:addError(line: cls:line, msg: "Cannot reference constructor 'init' on enum '{{cls:name}}'.");
		}
	}

	local Function is checkInterfaceDecl(ClassInfo is cls, PluginCheckContext is ctx){
		times cls:baseClasses:length() { (Int is bi)
			local String is bn: cls:baseClasses:get(index: bi);
			if { bn != '' && !ctx:isImplicitRoot(name: bn) } then {
				local ClassInfo is parent: ctx:findClass(name: bn);
				if { parent:name != '' && parent:declKind != 'Interface' } then {
					ctx:addError(
						line: cls:line,
						msg: "Interface '{{cls:name}}' cannot extend {{parent:declKind}} '{{parent:name}}'; interfaces may only extend other interfaces."
					);
				}
			}
		}
		times cls:members:length() { (Int is mi)
			local Member is m: cls:members:get(index: mi);
			if { m:kind == MemberKind:METHOD && !m:hasModifier(kw: Keyword:HELD) } then {
				if { !ctx:isAbstractMethod(m: m) } then {
					ctx:addError(
						line: m:line,
						msg: "Interface '{{cls:name}}' method '{{m:name}}' cannot have a body; declare it with ';'."
					);
				}
			} else {
				if { m:kind == MemberKind:FIELD && !m:hasModifier(kw: Keyword:HELD) } then {
					local Boolean is isMeta: m:name == 'namespace' || m:name == 'using' || m:name == 'castable';
					if { !isMeta } then {
						if { m:hasModifier(kw: Keyword:LOCAL) || m:hasModifier(kw: Keyword:CONTAINED) } then {
							local String is vis: if({ m:hasModifier(kw: Keyword:LOCAL) }, { 'local' }, { 'contained' });
							ctx:addError(
								line: m:line,
								msg: "Interface '{{cls:name}}' cannot declare {{vis}} field '{{m:name}}'."
							);
						} else if { m:hasInit } then {
							ctx:addError(
								line: m:line,
								msg: "Interface '{{cls:name}}' field '{{m:name}}' cannot have an initializer; declare it with ';'."
							);
						}
					}
				}
			}
		}
	}

	local Function is checkConcreteClassNoAbstracts(ClassInfo is cls, PluginCheckContext is ctx){
		times cls:members:length() { (Int is mi)
			local Member is m: cls:members:get(index: mi);
			if { !m:hasModifier(kw: Keyword:HELD) && ctx:isAbstractMethod(m: m) } then {
				ctx:addError(
					line: m:line,
					msg: "Concrete Class '{{cls:name}}' cannot declare abstract method '{{m:name}}'; use 'Partial' or 'Interface' instead."
				);
			}
		}
	}

	local Function of [ClassInfo] is collectAncestors(ClassInfo is cls, PluginCheckContext is ctx){
		local [ClassInfo] is out: [];
		local [String] is queue: [];
		local Map of Boolean is queued: Map();
		if { cls:name != '' } then { queued[cls:name]: true; }
		times cls:baseClasses:length() { (Int is bi)
			local String is bn: cls:baseClasses:get(index: bi);
			if { bn != '' && !queued:has(key: bn) } then {
				queued[bn]: true;
				queue:push(item: bn);
			}
		}
		local Int is qi: 0;
		while { qi < queue:length() } {
			local ClassInfo is anc: ctx:findClass(name: queue:get(index: qi));
			if { anc:name != '' } then {
				out:push(item: anc);
				times anc:baseClasses:length() { (Int is abi)
					local String is abn: anc:baseClasses:get(index: abi);
					if { abn != '' && !queued:has(key: abn) } then {
						queued[abn]: true;
						queue:push(item: abn);
					}
				}
			}
			qi++;
		}
		return out;
	}

	## Verifies that a concrete `Class` extending an `Interface` or `Partial`
	## implements every abstract method and interface field declared on any transitive ancestor.
	local Function is checkConcreteClassImplementsAbstracts(ClassInfo is cls, PluginCheckContext is ctx){
		local [ClassInfo] is ancestors: collectAncestors(cls: cls, ctx: ctx);
		local Map of Boolean is reported: Map();
		local Map of Boolean is reportedFields: Map();
		times ancestors:length() { (Int is ai)
			local ClassInfo is anc: ancestors:get(index: ai);
			if { anc:declKind == 'Interface' || anc:declKind == 'Partial' } then {
				times anc:members:length() { (Int is pmi)
					local Member is pm: anc:members:get(index: pmi);
					if { !pm:hasModifier(kw: Keyword:HELD) && ctx:isAbstractMethod(m: pm) && !reported:has(key: pm:name) } then {
						if { !hasConcreteImpl(cls: cls, ancestors: ancestors, methodName: pm:name, ctx: ctx) } then {
							reported[pm:name]: true;
							ctx:addError(
								line: cls:line,
								msg: "Class '{{cls:name}}' must implement abstract method '{{anc:name}}:{{pm:name}}'."
							);
						}
					} else if { anc:declKind == 'Interface' && pm:kind == MemberKind:FIELD && !pm:hasModifier(kw: Keyword:HELD) } then {
						local Boolean is isMeta: pm:name == 'namespace' || pm:name == 'using' || pm:name == 'castable';
						if { !isMeta && !reportedFields:has(key: pm:name) } then {
							local String is fErr: checkConcreteFieldImpl(cls: cls, ancestors: ancestors, ancName: anc:name, fieldName: pm:name);
							if { fErr != '' } then {
								reportedFields[pm:name]: true;
								ctx:addError(line: cls:line, msg: fErr);
							}
						}
					}
				}
			}
		}
	}

	local Function of String is checkConcreteFieldImpl(ClassInfo is cls, [ClassInfo] is ancestors, String is ancName, String is fieldName){
		local Int is mi: 0;
		while { mi < cls:members:length() } {
			local Member is m: cls:members:get(index: mi);
			if { m:kind == MemberKind:FIELD && !m:hasModifier(kw: Keyword:HELD) && m:name == fieldName } then {
				if { m:hasModifier(kw: Keyword:LOCAL) || m:hasModifier(kw: Keyword:CONTAINED) } then {
					return "Class '{{cls:name}}' cannot satisfy interface field '{{ancName}}:{{fieldName}}' with a non-public field.";
				}
				return '';
			}
			mi++;
		}
		local Int is ai: 0;
		while { ai < ancestors:length() } {
			local ClassInfo is anc: ancestors:get(index: ai);
			if { anc:declKind != 'Interface' } then {
				local Int is ami: 0;
				while { ami < anc:members:length() } {
					local Member is am: anc:members:get(index: ami);
					if { am:kind == MemberKind:FIELD && !am:hasModifier(kw: Keyword:HELD) && am:name == fieldName } then {
						if { am:hasModifier(kw: Keyword:LOCAL) || am:hasModifier(kw: Keyword:CONTAINED) } then {
							return "Class '{{cls:name}}' cannot satisfy interface field '{{ancName}}:{{fieldName}}' with a non-public field.";
						}
						return '';
					}
					ami++;
				}
			}
			ai++;
		}
		return "Class '{{cls:name}}' must implement interface field '{{ancName}}:{{fieldName}}'.";
	}

	local Function of Boolean is hasConcreteImpl(ClassInfo is cls, [ClassInfo] is ancestors, String is methodName, PluginCheckContext is ctx){
		local Int is mi: 0;
		while { mi < cls:members:length() } {
			local Member is m: cls:members:get(index: mi);
			if { m:kind == MemberKind:METHOD && m:name == methodName && !ctx:isAbstractMethod(m: m) } then {
				return true;
			}
			mi++;
		}
		local Int is ai: 0;
		while { ai < ancestors:length() } {
			local ClassInfo is anc: ancestors:get(index: ai);
			if { anc:declKind != 'Interface' } then {
				local Int is ami: 0;
				while { ami < anc:members:length() } {
					local Member is am: anc:members:get(index: ami);
					if { am:kind == MemberKind:METHOD && am:name == methodName && !ctx:isAbstractMethod(m: am) } then {
						return true;
					}
					ami++;
				}
			}
			ai++;
		}
		return false;
	}
}
