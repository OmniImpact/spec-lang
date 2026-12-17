#! Package theojack:coordinator:interfaces
#! Pure display DTO for a styled content block in [RulesFrame].

## Immutable display representation of one rules block for [RulesFrame].
Class is RuleBlockDisplay{
	replace [String] is namespace: ['theojack', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['theojack', 'coordinator', 'interfaces', [CardDisplay, RuleBlockKind]]
	];

	RuleBlockKind is kind: RuleBlockKind:TEXT;
	String is text: '';
	[String] is bullets: [];
	[CardDisplay] is cards: [];
}
