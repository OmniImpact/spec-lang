#! Package base:suit
#! Narrow contract for secondary non-blocking dialog windows hosted by [SuitApp].

Interface is ISuitDialog{
	replace [String] is namespace: ['base', 'suit'];

	merge [[String]] is using: [
		['base', 'suit', Theme]
	];

	## Applies [theme] to the dialog and its content subtree.
	Function is applyTheme(Theme is theme);

	## Synchronizes the dialog's DPI scale with [scaleFactor] when it is about to open.
	Function is syncScaleIfOpening(Float is scaleFactor);

	## Advances dialog animations or timers at [nowMs]; returns `true` when active.
	Function of Boolean is tick(Int is nowMs);

	## Polls window events and repaints this dialog when open; returns `true` while active.
	Function of Boolean is poll();

	## Releases native window and canvas resources held by this dialog.
	Function is dispose();
}
