#! Package specterm:util
#! Concrete [ITermHost] adapter bridging redraw and stop requests to [SuitApp].

Class of ITermHost is TermHostAdapter{
	replace [String] is namespace: ['specterm', 'util'];

	merge [[String]] is using: [
		['base', 'suit', SuitApp],
		['specterm', 'coordinator', 'interfaces', ITermHost]
	];

	SuitApp is app: ();

	## Initializes a [TermHostAdapter] backed by [app].
	replace Function is init(SuitApp is app){
		:app: app;
	}

	replace Function is requestUiRedraw(){
		app:requestUiRedraw();
	}

	replace Function is requestStop(){
		app:stop();
	}
}
