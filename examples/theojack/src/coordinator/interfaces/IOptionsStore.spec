#! Package theojack:coordinator:interfaces
#! Outbound options persistence port interface for [OptionsCoordinator].

## Port interface decoupling [OptionsCoordinator] from JSON file persistence ([OptionsStorage]).
Interface is IOptionsStore{
	replace [String] is namespace: ['theojack', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['theojack', 'model', CardStyle]
	];

	## Maps a display [name] to its corresponding [CardStyle].
	Function of CardStyle is styleFromName(String is name);

	## Persists [style], [startingAmount], and [numRounds].
	Function is save(CardStyle is style, Int is startingAmount: 500, Int is numRounds: 10);
}
