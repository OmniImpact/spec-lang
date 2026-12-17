#! Package theojack:coordinator
#! In-memory [IRulesStore] implementation for headless testing and default initialization.

## Pure in-memory [IRulesStore] returning a caller-supplied list of [RuleItem]s.
Class of IRulesStore is InMemoryRulesStore{
	replace [String] is namespace: ['theojack', 'coordinator'];

	merge [[String]] is using: [
		['theojack', 'coordinator', 'interfaces', IRulesStore],
		['theojack', 'model', RuleItem]
	];

	[RuleItem] is items: [];

	replace Function of [RuleItem] is loadItems(){ items }
}
