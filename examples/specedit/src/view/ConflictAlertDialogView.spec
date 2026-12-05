#! Package specedit:view
#! Alert dialog for confirming disk conflict actions (Reload / Overwrite) and Open As New notice.

Class of Dialog is ConflictAlertDialogView{
	replace [String] is namespace: ['specedit', 'view'];

	merge [[String]] is using: [
		['base', 'signal', SignalBag],
		['base', 'suit', 'layout', [Node, Column, Row, Center, Padding]],
		['base', 'scrap', Dialog],
		['base', 'stitch', [Button, Label]],
		['specedit', 'viewmodel', ConflictViewModel],
		['specedit', 'util', SpecEditStrings]
	];

	ConflictViewModel is vm: ConflictViewModel();
	SignalBag is signalBag: SignalBag();

	replace Function is init(ConflictViewModel is vm){
		:vm: vm;
		:title: vm:alertTitle:current();
		:open: vm:alertOpen;
		:widthPt: 380.0;
		:heightPt: 156.0;
		:minWidthPt: 320.0;
		:minHeightPt: 136.0;
		:hasContent: true;
		:content: Padding(
			all: 16.0,
			child: Column(
				gapPt: 14.0,
				flexFlags: Array([true, false]),
				children: Array([
					Center(child: Label(text: vm:alertMessage, wrap: true)),
					Row(
						gapPt: 8.0,
						flexFlags: Array([true, false, false]),
						children: Array([
							Node(),
							Button(
								label: SpecEditStrings:CONFLICT_CANCEL,
								enabled: vm:alertShowCancel,
								onClick: local Function(){ vm:dismissAlert(); }
							),
							Button(
								label: vm:alertConfirmLabel,
								onClick: local Function(){ vm:confirmAlert(); }
							)
						])
					)
				])
			)
		);
		:signalBag:track(
			slot: 'alert_title',
			emitter: vm:alertTitle,
			collector: vm:alertTitle:collect(onEmit: local Function(String is next){
				:title: next;
				:requestRedraw();
			})
		);
	}
}
