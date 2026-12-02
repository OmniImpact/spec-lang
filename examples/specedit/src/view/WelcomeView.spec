#! Package specedit:view
#! Empty-state welcome view shown when no documents are open.

Class of BaseView is WelcomeView{
	replace [String] is namespace: ['specedit', 'view'];

	merge [[String]] is using: [
		['base', 'suit', 'layout', [Center, ZStack]],
		['base', 'scrap', Panel],
		['specedit', 'viewmodel', EditorViewModel]
	];

	## Builds the empty-state welcome view with Open and New Document actions.
	Function of Node is build(EditorViewModel is vm){
		ZStack(
			children: Array([
				Panel(),
				Center(
					child: Row(
						gapPt: SpecEditNumerics:WELCOME_BTN_GAP_PT,
						children: Array([
							Button(
								label: SpecEditStrings:ITEM_OPEN_LABEL,
								onClick: local Function(){ vm:requestOpen(); }
							),
							Button(
								label: SpecEditStrings:ITEM_NEW_LABEL,
								onClick: local Function(){ vm:newDocument(); }
							)
						])
					)
				)
			])
		)
	}
}
