#! Package theojack:coordinator:interfaces
#! Display block kind for a rendered section in [RulesFrame].

## Enumerates visual block kinds rendered by [RulesFrame] without model dependencies.
Enum of String is RuleBlockKind{
	replace [String] is namespace: ['theojack', 'coordinator', 'interfaces'];

	HEADER: 'header',
	TEXT: 'text',
	BULLET: 'bullet',
	CARDS: 'cards'
}
