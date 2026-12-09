#! Package specedit:view
#! Pure CIMV top warning banner displayed when the active file changes externally on disk.

Class of SuitView is ConflictBannerView{
	replace [String] is namespace: ['specedit', 'view'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'stitch', SuitView],
		['specedit', 'coordinator', 'interfaces', IConflictCoordinator],
		['specedit', 'util', SpecEditStrings]
	];

	## Builds the reactive conflict warning banner composed with [Bar], [Badge], [Label], and action [Button]s.
	held Function of Node is build(
		IConflictCoordinator is coord,
		Function is onReload: local Function(){},
		Function is onOverwrite: local Function(){},
		Function is onOpenNew: local Function(){}
	){
		Bar(
			visible: coord:getBannerOpen(),
			drawTopBorder: false,
			drawBottomBorder: true,
			compact: false,
			leftWidgets: Array([
				Badge(text: '!', tint: 'alert'),
				Label(text: coord:getBannerMessage())
			]),
			rightWidgets: Array([
				Button(label: SpecEditStrings:CONFLICT_BTN_RELOAD, compact: true, onClick: onReload),
				Button(label: SpecEditStrings:CONFLICT_BTN_OVERWRITE, compact: true, onClick: onOverwrite),
				Button(label: SpecEditStrings:CONFLICT_BTN_OPEN_NEW, compact: true, onClick: onOpenNew)
			])
		)
	}
}
