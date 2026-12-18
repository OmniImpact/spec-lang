#! Package specifide:coordinator:interfaces
#! Outbound host port for window exit, UI redraw, and folder-picker presentation.

## Outbound host port isolating `SuitApp` and platform window operations from [IdeCoordinator].
Interface is IIdeHost{
	replace [String] is namespace: ['specifide', 'coordinator', 'interfaces'];

	## Requests that the host exit the application event loop.
	Function is requestExit();

	## Requests an asynchronous UI redraw.
	Function is requestUiRedraw();

	## Marshals [action] onto the UI thread for safe widget/emitter updates.
	Function is postUi(Function() is action);
}

## No-op [IIdeHost] implementation for headless unit tests and teardown.
Class of IIdeHost is NoOpIdeHost{
	replace [String] is namespace: ['specifide', 'coordinator', 'interfaces'];

	merge [[String]] is using: [
		['specifide', 'coordinator', 'interfaces', IIdeHost]
	];

	Boolean is exitRequested: false;
	Int is redrawCount: 0;

	replace Function is requestExit(){
		exitRequested: true;
	}

	replace Function is requestUiRedraw(){
		redrawCount: redrawCount + 1;
	}

	replace Function is postUi(Function() is action){
		action();
	}
}
