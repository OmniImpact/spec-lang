#! Package base:compiler:plugin
#! Read-only backend view over declaration-only AST metadata (method bodies
#! detached after IR construction). Backends opt in via [IBackendPlugin:needsThinAst]
#! and MUST check [hasAst] because cached/IR-only builds may supply an empty view.

Interface is IBackendAstView{
	replace [String] is namespace: ['base', 'compiler', 'plugin'];

	merge [[String]] is using: [
		['base', 'compiler', 'ast', ClassInfo]
	];

	## True when a declaration-only AST snapshot is attached to this build.
	Function of Boolean is hasAst();

	## True when a class matching [name] (bare or qualified) exists in this view.
	Function of Boolean is hasClass(String is name);

	## Returns the declaration-only [ClassInfo] for [name], or [ClassInfo:EMPTY] if absent.
	Function of ClassInfo is findClass(String is name);

	## True when [className] is declared as a value type (e.g. `Form`).
	Function of Boolean is isValueType(String is className);

	## True when [fieldName] on [className] is declared read-only (value-type field or `held`).
	Function of Boolean is isReadOnlyField(String is className, String is fieldName);

	## Returns all primary class names registered in this view.
	Function of [String] is classNames();
}
