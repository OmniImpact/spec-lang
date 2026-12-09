#! Package specedit:view
#! Pure CIMV empty-state welcome view shown when no documents are open.

Class of BaseView is WelcomeView{
	replace [String] is namespace: ['specedit', 'view'];

	merge [[String]] is using: [
		['specedit', 'util', SpecEditStrings],
		['specedit', 'coordinator', 'interfaces', IEditorCoordinator]
	];

	## Builds the empty-state welcome view with Open and New Document actions.
	Function of Node is build(IEditorCoordinator is coord){
		ZStack(
			children: Array([
				Panel(),
				Center(
					child: Row(
						gapPt: SpecEditNumerics:WELCOME_BTN_GAP_PT,
						children: Array([
							Button(
								label: SpecEditStrings:ITEM_OPEN_LABEL,
								onClick: coord:requestOpen
							),
							Button(
								label: SpecEditStrings:ITEM_NEW_LABEL,
								onClick: coord:newDocument
							)
						])
					)
				)
			])
		)
	}
}
