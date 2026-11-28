#! Package specedit:view
#! Empty-state welcome view shown when no documents are open.

Class of BaseView is WelcomeView{
	replace [String] is namespace: ['specedit', 'view'];

	merge [[String]] is using: [
		['base', 'sew', [Center, ZStack]],
		['base', 'scrap', ScrapPanel],
		['specedit', 'viewmodel', EditorViewModel]
	];

	## Builds the empty-state welcome view with Open and New Document actions.
	##
	## @param vm: Main [EditorViewModel] handling open/new commands.
	## @return: Centered [SewNode] layout.
	Function of SewNode is build(EditorViewModel is vm){
		return ZStack(
			children: Array([
				ScrapPanel() as SewNode,
				Center(
					child: Row(
						gapPt: SpecEditNumerics:WELCOME_BTN_GAP_PT,
						children: Array([
							ScrapButton(
								label: SpecEditStrings:ITEM_OPEN_LABEL,
								onClick: local Function(){ vm:requestOpen(); }
							) as SewNode,
							ScrapButton(
								label: SpecEditStrings:ITEM_NEW_LABEL,
								onClick: local Function(){ vm:newDocument(); }
							) as SewNode
						])
					)
				) as SewNode
			])
		);
	}
}
