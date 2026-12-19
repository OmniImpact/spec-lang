#! Package specifide:model
#! Enumerates request kinds dispatched to the background headless parser service.

## Operation requested from [IParserService].
Enum is ParserRequestKind{
	replace [String] is namespace: ['specifide', 'model'];

	SCAN_PROJECT_ENTRY_POINTS,
	PARSE_FILE,
	STOP
}
