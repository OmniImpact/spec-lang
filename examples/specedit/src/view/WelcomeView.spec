#! Package specedit:view
#! Empty-state welcome view shown when no documents are open.

Class is WelcomeView{
	replace [String] is namespace: ['specedit', 'view'];

	replace [[String]] is using: [
		['base', 'struct', Array],
		['base', 'sew', SewNode],
		['base', 'sew', Center],
		['base', 'sew', Row],
		['base', 'sew', ZStack],
		['base', 'scrap', ScrapPanel],
		['base', 'scrap', ScrapButton],
		['specedit', 'viewmodel', EditorViewModel],
		['specedit', 'util', SpecEditNumerics],
		['specedit', 'util', SpecEditStrings]
	];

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
