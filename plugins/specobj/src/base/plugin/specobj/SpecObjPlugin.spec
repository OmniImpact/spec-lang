#! Package base:plugin:specobj
#! Standard OOP compiler plugin for Spec: provides the Object, Class, Partial,
#! Interface, and Enum declaration kinds, Enum desugaring, and contract checks.

Class of ICompilerPlugin is SpecObjPlugin{
	replace [String] is namespace: ['base', 'plugin', 'specobj'];

	merge [[String]] is using: [
		['base', 'compiler', 'ast', [ClassInfo, Member, MemberKind]],
		['base', 'compiler', 'lexer', Keyword],
		['base', 'compiler', 'plugin', [ICompilerPlugin, PluginCheckContext]],
		['base', 'plugin', 'specobj', EnumDesugar]
	];

	replace Function of String is pluginName(){
		return 'specobj';
	}

	replace Function of [String] is declarationHeaders(){
		return ['Any', 'Object', 'Class', 'Partial', 'Interface'];
	}

	replace Function of [String] is enumHeaders(){
		return ['Enum'];
	}

	replace Function of ClassInfo is onDesugarEnum(ClassInfo is cls, String is backingType){
		if { cls:declKind != 'Enum' } then {
			return cls;
		}
		return EnumDesugar():desugar(c: cls, backingType: backingType);
	}

	replace Function is onCheckClass(ClassInfo is cls, PluginCheckContext is ctx){
		if { cls:declKind == 'Interface' } then {
			checkInterfaceDecl(cls: cls, ctx: ctx);
		} else {
			if { cls:declKind == 'Class' && !ctx:isImplicitRoot(name: cls:name) } then {
				checkConcreteClassImplementsAbstracts(cls: cls, ctx: ctx);
			}
		}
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
						ctx:addError(
							line: m:line,
							msg: "Interface '{{cls:name}}' cannot declare instance field '{{m:name}}'."
						);
					}
				}
			}
		}
	}

	## Verifies that a concrete `Class` extending an `Interface` or `Partial`
	## implements every abstract method declared on those parents.
	local Function is checkConcreteClassImplementsAbstracts(ClassInfo is cls, PluginCheckContext is ctx){
		times cls:baseClasses:length() { (Int is bi)
			local ClassInfo is parent: ctx:findClass(name: cls:baseClasses:get(index: bi));
			if { parent:name != '' && (parent:declKind == 'Interface' || parent:declKind == 'Partial') } then {
				times parent:members:length() { (Int is pmi)
					local Member is pm: parent:members:get(index: pmi);
					if { !pm:hasModifier(kw: Keyword:HELD) && ctx:isAbstractMethod(m: pm) } then {
						if { !hasConcreteImpl(cls: cls, methodName: pm:name, ctx: ctx) } then {
							ctx:addError(
								line: cls:line,
								msg: "Class '{{cls:name}}' must implement abstract method '{{parent:name}}:{{pm:name}}'."
							);
						}
					}
				}
			}
		}
	}

	local Function of Boolean is hasConcreteImpl(ClassInfo is cls, String is methodName, PluginCheckContext is ctx){
		local Int is mi: 0;
		while { mi < cls:members:length() } {
			local Member is m: cls:members:get(index: mi);
			if { m:kind == MemberKind:METHOD && m:name == methodName && !ctx:isAbstractMethod(m: m) } then {
				return true;
			}
			mi++;
		}
		local Int is bi: 0;
		while { bi < cls:baseClasses:length() } {
			local ClassInfo is parent: ctx:findClass(name: cls:baseClasses:get(index: bi));
			if { parent:name != '' && parent:declKind != 'Interface' } then {
				if { hasConcreteImpl(cls: parent, methodName: methodName, ctx: ctx) } then {
					return true;
				}
			}
			bi++;
		}
		return false;
	}
}
