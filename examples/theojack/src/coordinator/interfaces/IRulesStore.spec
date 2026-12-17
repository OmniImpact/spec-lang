#! Package theojack:coordinator:interfaces
#! Outbound rules-loading port interface for [RulesCoordinator].

## Port interface decoupling [RulesCoordinator] from filesystem/bundle JSON loading ([RulesLoader]).
Interface is IRulesStore{
	replace [String] is namespace: ['theojack', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['theojack', 'model', RuleItem]
	];

	## Loads and returns the ordered list of [RuleItem]s.
	Function of [RuleItem] is loadItems();
}
