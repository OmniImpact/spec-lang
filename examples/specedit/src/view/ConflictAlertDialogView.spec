#! Package specedit:view
#! Alert dialog for confirming disk conflict actions (Reload / Overwrite) and Open As New notice.

Class of Dialog is ConflictAlertDialogView{
	replace [String] is namespace: ['specedit', 'view'];

	replace [[String]] is using: [
		['base', 'sys', as Conditional()],
		['base', 'struct', Array],
		['base', 'sew', SewNode],
		['base', 'sew', Column],
		['base', 'sew', Row],
		['base', 'sew', Padding],
		['base', 'scrap', Dialog],
		['base', 'scrap', ScrapButton],
		['base', 'scrap', ScrapPanel],
		['base', 'scrap', 'text', TextScrap],
		['specedit', 'viewmodel', EditorViewModel],
		['specedit', 'util', SpecEditStrings]
	];

	EditorViewModel is vm: EditorViewModel();
	ScrapButton is cancelBtn: ScrapButton();
	ScrapButton is confirmBtn: ScrapButton();

	replace Function is init(EditorViewModel is vm){
		:vm: vm;
		:title: vm:alertTitle:current();
		:open: vm:alertOpen;
		:widthPt: 400.0;
		:heightPt: 150.0;
		:minWidthPt: 340.0;
		:minHeightPt: 130.0;
		:hasContent: true;
		:cancelBtn: ScrapButton(
			label: SpecEditStrings:CONFLICT_CANCEL,
			minWidthPt: 68.0,
			onClick: local Function(){ vm:dismissAlert(); }
		);
		:confirmBtn: ScrapButton(
			label: vm:alertConfirmLabel:current(),
			minWidthPt: 76.0,
			onClick: local Function(){ vm:confirmAlert(); }
		);
		:content: Padding(
			useThemePad: true,
			padScale: 1.5,
			child: Column(
				gapPt: 12.0,
				flexFlags: Array([true, false]),
				children: Array([
					TextScrap(text: vm:alertMessage, wrap: true) as SewNode,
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
			collector: vm:alertShowCancel:collect(onEmit: local Function(Boolean is show){
				cancelBtn:setEnabled(next: show);
				:isDirty: true;
			})
		);
	}
}
