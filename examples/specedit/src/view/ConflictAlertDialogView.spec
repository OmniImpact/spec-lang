#! Package specedit:view
#! Alert dialog for confirming disk conflict actions (Reload / Overwrite) and Open As New notice.

Class of Dialog is ConflictAlertDialogView{
	replace [String] is namespace: ['specedit', 'view'];

	merge [[String]] is using: [
		['base', 'signal', SignalBag],
		['base', 'suit', 'layout', [Node, Column, Row, Center, Padding]],
		['base', 'scrap', [Dialog, Button, Label]],
		['specedit', 'viewmodel', ConflictViewModel],
		['specedit', 'util', SpecEditStrings]
	];

	ConflictViewModel is vm: ConflictViewModel();
	Button is cancelBtn: Button();
	Button is confirmBtn: Button();
	Label is msgLbl: Label();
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
		:cancelBtn: Button(
			label: SpecEditStrings:CONFLICT_CANCEL,
			enabled: vm:alertShowCancel:current(),
			onClick: local Function(){ vm:dismissAlert(); }
		);
		:confirmBtn: Button(
			label: vm:alertConfirmLabel:current(),
			onClick: local Function(){ vm:confirmAlert(); }
		);
		:msgLbl: Label(text: vm:alertMessage:current(), wrap: true);
		:content: Padding(
			all: 16.0,
			child: Column(
				gapPt: 14.0,
				flexFlags: Array([true, false]),
				children: Array([
					Center(child: :msgLbl),
					Row(
						gapPt: 8.0,
						flexFlags: Array([true, false, false]),
						children: Array([
							Node(),
							:cancelBtn,
							:confirmBtn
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
		:signalBag:track(
			slot: 'alert_msg',
			emitter: vm:alertMessage,
			collector: vm:alertMessage:collect(onEmit: local Function(String is next){
				:msgLbl:setText(next: next);
				:requestRedraw();
			})
		);
		:signalBag:track(
			slot: 'alert_btn_label',
			emitter: vm:alertConfirmLabel,
			collector: vm:alertConfirmLabel:collect(onEmit: local Function(String is next){
				:confirmBtn:label: next;
				:requestRedraw();
			})
		);
		:signalBag:track(
			slot: 'alert_show_cancel',
			emitter: vm:alertShowCancel,
			collector: vm:alertShowCancel:collect(onEmit: local Function(){
				:cancelBtn:enabled: vm:alertShowCancel:current();
				:requestRedraw();
			})
		);
	}
}
