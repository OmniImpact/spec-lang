#! Package theojack:coordinator
#! In-memory [IOptionsStore] implementation for headless testing and default initialization.

## Pure in-memory [IOptionsStore] with zero filesystem I/O.
Class of IOptionsStore is InMemoryOptionsStore{
	replace [String] is namespace: ['theojack', 'coordinator'];

	merge [[String]] is using: [
		['theojack', 'coordinator', 'interfaces', IOptionsStore],
		['theojack', 'model', CardStyle]
	];

	CardStyle is cardStyle: CardStyle:WIREFRAME;
	Int is startingAmount: 500;
	Int is numRounds: 10;

	replace Function of CardStyle is styleFromName(String is name){
		if { name == CardStyle:BLACK:value() } then { return CardStyle:BLACK; }
		if { name == CardStyle:WHITE:value() } then { return CardStyle:WHITE; }
		if { name == CardStyle:METALLIC:value() } then { return CardStyle:METALLIC; }
		return CardStyle:WIREFRAME;
	}

	replace Function is save(CardStyle is style, Int is startingAmount: 500, Int is numRounds: 10){
		cardStyle: style;
		:startingAmount: startingAmount;
		:numRounds: numRounds;
	}
}
