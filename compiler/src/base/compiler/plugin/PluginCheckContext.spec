#! Package base:compiler:plugin
#! Narrow checker facade passed to compiler plugins during class and instantiation validation.

Class is PluginCheckContext{
	replace [String] is namespace: ['base', 'compiler', 'plugin'];

	merge [[String]] is using: [
		['base', 'compiler', 'ast', [ClassInfo, Member, MemberKind]]
	];

	local Function is addErrorFn;
	local Function of ClassInfo is findClassFn;
	local Function of Boolean is isImplicitRootFn;
	local Function of Boolean is isImmutableClassFn;

	replace Function is init(
		Function is addErrorFn,
		Function of ClassInfo is findClassFn,
		Function of Boolean is isImplicitRootFn,
		Function of Boolean is isImmutableClassFn: local Function of Boolean(String is _n){ false }
	){
		:addErrorFn: addErrorFn;
		:findClassFn: findClassFn;
		:isImplicitRootFn: isImplicitRootFn;
		:isImmutableClassFn: isImmutableClassFn;
	}

	## Records a compile-time error at [line].
	Function is addError(Int is line, String is msg){
		addErrorFn(line, msg);
	}

	## Looks up a registered [ClassInfo] by name, or [ClassInfo:EMPTY] if absent.
	Function of ClassInfo is findClass(String is name){
		return findClassFn(name);
	}

	## True when [name] is an implicit compiler/stdlib root class.
	Function of Boolean is isImplicitRoot(String is name){
		return isImplicitRootFn(name);
	}

	## True when [name] is a structurally immutable class (zero non-init mutations, value-safe fields, no mutable subclasses).
	Function of Boolean is isImmutableClass(String is name){
		return isImmutableClassFn(name);
	}

	## True when [m] is a bodyless (abstract / interface) method signature.
	Function of Boolean is isAbstractMethod(Member is m){
		return m:kind == MemberKind:METHOD && m:isAbstract;
	}
}
