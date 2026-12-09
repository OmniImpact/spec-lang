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

	replace Function is init(
		Function is addErrorFn,
		Function of ClassInfo is findClassFn,
		Function of Boolean is isImplicitRootFn
	){
		:addErrorFn: addErrorFn;
		:findClassFn: findClassFn;
		:isImplicitRootFn: isImplicitRootFn;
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

	## True when [m] is a bodyless (abstract / interface) method signature.
	Function of Boolean is isAbstractMethod(Member is m){
		return m:kind == MemberKind:METHOD && m:body:length() == 0 && !m:hasDeferredBody;
	}
}
