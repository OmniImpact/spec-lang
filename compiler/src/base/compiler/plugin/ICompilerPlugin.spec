#! Package base:compiler:plugin
#! Compiler plugin contract for declaration kinds, desugaring, and validation.

Interface is ICompilerPlugin{
	replace [String] is namespace: ['base', 'compiler', 'plugin'];

	merge [[String]] is using: [
		['base', 'compiler', 'ast', ClassInfo],
		['base', 'compiler', 'plugin', PluginCheckContext]
	];

	## Returns the unique human-readable name of this compiler plugin.
	Function of String is pluginName();

	## Returns declaration header tokens recognized as class-form declarations
	## (e.g. `['Any', 'Object', 'Class', 'Partial', 'Interface']`).
	Function of [String] is declarationHeaders();

	## Returns declaration header tokens recognized as enum-form declarations
	## (e.g. `['Enum']`).
	Function of [String] is enumHeaders();

	## Returns declaration header tokens that carry flat value-type semantics
	## (copy-by-value, read-only methods, structural equality; e.g. `['Form']`).
	Function of [String] is valueTypeHeaders();

	## Returns the class name backing `[T]` list type shorthand (e.g. `'List'`),
	## or `''` if this plugin does not configure it.
	Function of String is listType();

	## Returns the class name backing `[K: V]` table type shorthand (e.g. `'Table'`),
	## or `''` if this plugin does not configure it.
	Function of String is tableType();

	## Desugars an enum-form declaration into its lowered class members.
	## Return [cls] unchanged if this plugin does not handle [cls:declKind].
	Function of ClassInfo is onDesugarEnum(ClassInfo is cls, String is backingType);

	## Validates a parsed declaration during type checking.
	##
	## @param cls: The class/enum/interface declaration being checked.
	## @param ctx: Narrow checker facade for diagnostics and lattice queries.
	Function is onCheckClass(ClassInfo is cls, PluginCheckContext is ctx);

	## Returns the implicit parent class name for [cls] (e.g. `'Class'`, `'Partial'`,
	## `'Interface'`, `'Object'`), or `''` when this plugin does not assign one.
	Function of String is implicitParentFor(ClassInfo is cls);

	## Returns implicit root class names contributed by this plugin (excluded from
	## user-parent unification, e.g. `['Object', 'Class', 'Partial', 'Interface', 'Enum']`).
	Function of [String] is implicitRootClasses();

	## Validates direct instantiation (`Foo(...)`) or constructor reference (`Foo:init`).
	##
	## @param cls: The target class being instantiated or referenced.
	## @param site: Human-readable site kind ('construct' or 'ctor-ref').
	## @param ctx: Narrow checker facade for diagnostics.
	Function is onCheckInstantiate(ClassInfo is cls, String is site, PluginCheckContext is ctx);
}
