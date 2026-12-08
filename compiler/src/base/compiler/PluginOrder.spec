#! Package base:compiler
#! Shared deterministic (order, name) comparator for compiler plugin registries.

Class is PluginOrder{
	replace [String] is namespace: ['base', 'compiler'];

	merge [[String]] is using: [
		['base', 'sys', Conditional]
	];

	## Returns true when plugin (aOrder, aName) should run before (bOrder, bName).
	held Function of Boolean is precedes(Int is aOrder, String is aName, Int is bOrder, String is bName){
		Conditional:if(check: { aOrder != bOrder }, then: { return aOrder < bOrder; });
		return aName < bName;
	}
}
