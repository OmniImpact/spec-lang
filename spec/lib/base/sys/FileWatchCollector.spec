#! Package base:sys
#! Reactive [Collector] adapter forwarding [FileWatchEvent] emissions to a callback closure.

Class of Collector is FileWatchCollector{
	replace [String] is namespace: ['base', 'sys'];

	replace [[String]] is using: [
		['base', 'signal', Collector],
		['base', 'sys', FileWatchEvent]
	];

	Function is handler: local Function(FileWatchEvent is ev){};

	## Initializes a new [FileWatchCollector] instance with [handler].
	replace Function is init(Function is handler){
		:active: true;
		:handler: handler;
	}

	## Handles the signal callback with [value].
	replace Function is onSignal(Any is value){
		:handler(value as FileWatchEvent);
	}
}
