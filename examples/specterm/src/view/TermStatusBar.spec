#! Package specterm:view
#! Bottom status [Bar] for [SpecTerm] bound to [ISpecTermCoordinator] reactive emitters.

Class is TermStatusBar{
	replace [String] is namespace: ['specterm', 'view'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'suit', 'layout', Node],
		['base', 'stitch', [Bar, Button]],
		['specterm', 'coordinator', 'interfaces', ISpecTermCoordinator],
		['specterm', 'util', TermStrings]
	];

	Bar is bar: ();
	Button is scrollLockBtn: ();
	Button is insertModeBtn: ();

	## Builds a [TermStatusBar] bound to [coord] emitters and toggle intents.
	held Function of TermStatusBar is build(ISpecTermCoordinator is coord){
		local TermStatusBar is out: ();
		local Button is slBtn: (
			label: TermStrings:STATUS_SCROLL_LOCK,
			compact: true,
			selected: coord:scrollLocked(),
			onClick: coord:toggleScrollLock
		);
		local Button is imBtn: (
			label: coord:insertModeLabel(),
			compact: true,
			selected: coord:overwriteMode(),
			onClick: coord:toggleOverwriteMode
		);
		local Bar is barNode: (
			leftText: coord:statusSummary(),
			drawTopBorder: true,
			drawBottomBorder: false,
			compact: true,
			rightWidgets: Array([
				slBtn as Node,
				imBtn as Node
			])
		);
		out:scrollLockBtn: slBtn;
		out:insertModeBtn: imBtn;
		out:bar: barNode;
		return out;
	}

	## Detaches all reactive signal subscriptions owned by this status bar.
	Function is dispose(){
		bar:dispose();
	}
}
