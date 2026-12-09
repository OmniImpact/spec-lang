#! Package specedit:view
#! Pure CIMV alert dialog for confirming disk conflict and unsaved-close actions, driven by [IConflictCoordinator].

Class of Dialog is ConflictAlertDialogView{
	replace [String] is namespace: ['specedit', 'view'];

	merge [[String]] is using: [
		['base', 'suit', 'layout', [Node, Column, Row, Center, Padding]],
		['base', 'stitch', [Button, Dialog, Label]],
		['specedit', 'coordinator', 'interfaces', IConflictCoordinator],
		['specedit', 'util', SpecEditStrings]
	];

	merge Function is init(IConflictCoordinator is coord){
		local Node is body: buildContent(coord: coord);
		(
			title: coord:getAlertTitle(),
			open: coord:getAlertOpen(),
			widthPt: 380.0,
			heightPt: 156.0,
			minWidthPt: 320.0,
			minHeightPt: 136.0,
			hasContent: true,
			content: body
		);
	}

	local Function of Node is buildContent(IConflictCoordinator is coord){
		Padding(
			all: 16.0,
			child: Column(
				gapPt: 14.0,
				flexFlags: Array([true, false]),
				children: Array([
					Center(child: Label(text: coord:getAlertMessage(), wrap: true)),
					Row(
						gapPt: 8.0,
						flexFlags: Array([true, false, false]),
						children: Array([
							Node(),
							Button(
								label: SpecEditStrings:CONFLICT_CANCEL,
								enabled: coord:getAlertShowCancel(),
								onClick: coord:dismissAlert
							),
							Button(
								label: coord:getAlertConfirmLabel(),
								onClick: coord:confirmAlert
							)
						])
					)
				])
			)
		)
	}
}
