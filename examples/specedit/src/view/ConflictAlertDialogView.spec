#! Package specedit:view
#! Alert dialog for confirming disk conflict actions (Reload / Overwrite) and Open As New notice.

Class of Dialog is ConflictAlertDialogView{
	replace [String] is namespace: ['specedit', 'view'];

	merge [[String]] is using: [
		['base', 'sew', HAlign],
		['base', 'scrap', ScrapPanel],
		['base', 'scrap', 'text', TextScrap],
		['specedit', 'viewmodel', ConflictViewModel],
		['specedit', 'util', SpecEditStrings]
	];

	ConflictViewModel is vm: ConflictViewModel();
	ScrapButton is cancelBtn: ScrapButton();
	ScrapButton is confirmBtn: ScrapButton();

	replace Function is init(ConflictViewModel is vm){
		:vm: vm;
		:title: vm:alertTitle:current();
		:open: vm:alertOpen;
		:widthPt: 380.0;
		:heightPt: 156.0;
		:minWidthPt: 320.0;
		:minHeightPt: 136.0;
		:hasContent: true;
		:cancelBtn: ScrapButton(
			label: SpecEditStrings:CONFLICT_CANCEL,
			minWidthPt: 68.0,
			enabled: vm:alertShowCancel:current(),
			onClick: local Function(){ vm:dismissAlert(); }
		);
		:confirmBtn: ScrapButton(
			label: vm:alertConfirmLabel:current(),
			minWidthPt: 76.0,
			onClick: local Function(){ vm:confirmAlert(); }
		);
		:content: Padding(
			padPt: 24.0,
			child: Column(
				gapPt: 14.0,
				flexFlags: Array([true, false]),
				children: Array([
					Column(
						flexFlags: Array([true, false, true]),
						children: Array([
							SewNode(),
							TextScrap(text: vm:alertMessage, align: HAlign:CENTER, wrap: true) as SewNode,
							SewNode()
						])
					) as SewNode,
					Row(
						gapPt: 8.0,
						flexFlags: Array([true, false, false]),
						children: Array([
							ScrapPanel(bgColor: 0, useThemeBg: false, heightPt: 1.0) as SewNode,
							cancelBtn as SewNode,
							confirmBtn as SewNode
						])
					) as SewNode
				])
			)
		);
		signalBag:track(
			slot: 'alert_title',
			emitter: vm:alertTitle,
			collector: vm:alertTitle:collect(onEmit: local Function(String is next){
				:title: next;
				:isDirty: true;
			})
		);
		signalBag:track(
			slot: 'alert_btn_label',
			emitter: vm:alertConfirmLabel,
			collector: vm:alertConfirmLabel:collect(onEmit: local Function(String is next){
				confirmBtn:setLabel(next: next);
				:isDirty: true;
			})
		);
		signalBag:track(
			slot: 'alert_show_cancel',
			emitter: vm:alertShowCancel,
			collector: vm:alertShowCancel:collect(onEmit: local Function(){
				cancelBtn:setEnabled(next: vm:alertShowCancel:current());
				:isDirty: true;
			})
		);
	}
}
