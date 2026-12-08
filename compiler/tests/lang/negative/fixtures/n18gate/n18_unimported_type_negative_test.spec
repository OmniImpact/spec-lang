#! specunit: helper
#! expect: 'GTarget' is not imported by 'N18UnimportedType'

#! N18: a dependency's dependency is loaded but not yours — type positions
#! and construction require the import (§I.6, Option A).

Class is N18UnimportedType {
	replace [[String]] is using: [
		['base', 'sys', as Output()]
	];

	replace Function is init(Map of String is args) {
		local GTarget is t: ();
		Output:line((t:n as String));
	}
}
