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
	held Function of Node is build(IConflictCoordinator is coord){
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
				Button(label: SpecEditStrings:CONFLICT_BTN_RELOAD, compact: true, onClick: coord:requestReload),
				Button(label: SpecEditStrings:CONFLICT_BTN_OVERWRITE, compact: true, onClick: coord:requestOverwrite),
				Button(label: SpecEditStrings:CONFLICT_BTN_OPEN_NEW, compact: true, onClick: coord:openAsNewTab)
			])
		)
	}
}
