#! Package base:sys
#! Reactive [Collector] adapter forwarding [FileWatchEvent] emissions to a callback closure.

Class of Collector is FileWatchCollector{
	replace [String] is namespace: ['base', 'sys'];

	replace [[String]] is using: [
		['base', 'signal', Collector],
		['base', 'sys', FileWatchEvent]
	];

	Function is handler: local Function(FileWatchEvent is ev){};

	replace Function is init(Function is handler){
		:active: true;
		:handler: handler;
	}

	replace Function is onSignal(Any is value){
		:handler(value as FileWatchEvent);
	}
}
