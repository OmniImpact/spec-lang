#! Package specedit:view
#! Top warning banner displayed when the active file changes externally on disk.

Class of SuitView is ConflictBannerView{
	replace [String] is namespace: ['specedit', 'view'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'stitch', SuitView],
		['specedit', 'viewmodel', ConflictViewModel],
		['specedit', 'util', SpecEditStrings]
	];

	## Builds the reactive conflict warning banner composed with [Bar], [Badge], [Label], and action [Button]s.
	held Function of Node is build(
		ConflictViewModel is vm,
		Function is onReload: local Function(){},
		Function is onOverwrite: local Function(){},
		Function is onOpenNew: local Function(){}
	){
		Bar(
			visible: vm:bannerOpen,
			drawTopBorder: false,
			drawBottomBorder: true,
			compact: false,
			leftWidgets: Array([
				Badge(text: '!', tint: 'alert'),
				Label(text: vm:bannerMessage)
			]),
			rightWidgets: Array([
				Button(label: SpecEditStrings:CONFLICT_BTN_RELOAD, compact: true, onClick: onReload),
				Button(label: SpecEditStrings:CONFLICT_BTN_OVERWRITE, compact: true, onClick: onOverwrite),
				Button(label: SpecEditStrings:CONFLICT_BTN_OPEN_NEW, compact: true, onClick: onOpenNew)
			])
		)
	}
}
