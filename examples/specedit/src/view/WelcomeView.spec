#! Package specedit:view
#! Pure CIMV empty-state welcome view shown when no documents are open.

Class of BaseView is WelcomeView{
	replace [String] is namespace: ['specedit', 'view'];

	merge [[String]] is using: [
		['base', 'wardrobe', [RecentAction, RecentDocumentsView]],
		['specedit', 'util', SpecEditStrings],
		['specedit', 'coordinator', 'interfaces', IEditorCoordinator]
	];

	## Builds the empty-state welcome view with New Document and Open actions.
	Function of Node is build(IEditorCoordinator is coord){
		ZStack(
			children: Array([
				Panel(),
				Center(
					child: RecentDocumentsView(
						showRecent: false,
						heightPt: 260.0,
						actions: Array([
							RecentAction(
								label: SpecEditStrings:ITEM_NEW_LABEL,
								primary: true,
								onClick: coord:newDocument
							),
							RecentAction(
								label: SpecEditStrings:ITEM_OPEN_LABEL,
								onClick: coord:requestOpen
							)
						])
					) as Node
				)
			])
		)
	}
}
