#! Package specterm:view
#! Bottom status [Bar] for [SpecTerm] bound to [ISpecTermCoordinator] reactive emitters.

Class is TermStatusBar{
	replace [String] is namespace: ['specterm', 'view'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'signal', SignalBag],
		['base', 'suit', 'layout', Node],
		['base', 'scrap', [Bar, Button]],
		['specterm', 'coordinator', 'interfaces', ISpecTermCoordinator],
		['specterm', 'util', TermStrings]
	];

	Bar is bar: ();
	Button is scrollLockBtn: ();
	Button is insertModeBtn: ();
	local SignalBag is signals: ();

	## Builds a [TermStatusBar] bound to [coord] emitters and toggle intents.
	held Function of TermStatusBar is build(ISpecTermCoordinator is coord){
		local TermStatusBar is out: ();
		local Button is slBtn: (
			label: TermStrings:STATUS_SCROLL_LOCK,
			compact: true,
			selected: coord:scrollLocked():current(),
			onClick: coord:toggleScrollLock
		);
		local Button is imBtn: (
			label: coord:insertModeLabel():current(),
			compact: true,
			selected: coord:overwriteMode():current(),
			onClick: coord:toggleOverwriteMode
		);
		local Bar is barNode: (
			leftText: coord:statusSummary():current(),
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

		out:signals:track(
			slot: 'statusSummary',
			emitter: coord:statusSummary(),
			collector: coord:statusSummary():collect(onEmit: local Function(String is next){
				barNode:setLeftText(next: next);
			})
		);
		out:signals:track(
			slot: 'scrollLocked',
			emitter: coord:scrollLocked(),
			collector: coord:scrollLocked():collect(onEmit: local Function(Boolean is next){
				slBtn:selected: next;
			})
		);
		out:signals:track(
			slot: 'overwriteMode',
			emitter: coord:overwriteMode(),
			collector: coord:overwriteMode():collect(onEmit: local Function(Boolean is next){
				imBtn:selected: next;
			})
		);
		out:signals:track(
			slot: 'insertModeLabel',
			emitter: coord:insertModeLabel(),
			collector: coord:insertModeLabel():collect(onEmit: local Function(String is next){
				imBtn:label: next;
			})
		);
		return out;
	}

	## Detaches all reactive signal subscriptions owned by this status bar.
	Function is dispose(){
		signals:clear();
	}
}
