#! Package specifide:model
#! Message sent from the UI thread to the background parser service worker.

## Request envelope queued onto the background parser worker channel.
Class is ParserRequest{
	replace [String] is namespace: ['specifide', 'model'];

	merge [[String]] is using: [
		['specifide', 'model', ParserRequestKind]
	];

	Int is requestId: 0;
	ParserRequestKind is kind: ParserRequestKind:STOP;
	String is projectDir: '';
	String is manifestPath: '';
	String is filePath: '';
	String is contentOverride: '';
}
