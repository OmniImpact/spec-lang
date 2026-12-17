#! Package specterm:view
#! Top [MenuBar] for [SpecTerm] bound to hoisted [ISpecTermCoordinator].

Class is TermMenuBar{
	replace [String] is namespace: ['specterm', 'view'];

	merge [[String]] is using: [
		['base', 'scrap', MenuBar],
		['specterm', 'coordinator', 'interfaces', ISpecTermCoordinator]
	];

	MenuBar is menuBar: ();

	## Builds the [TermMenuBar] bound to [coord].
	held Function of TermMenuBar is build(ISpecTermCoordinator is coord){
		local TermMenuBar is out: ();
		out:menuBar: MenuBar(menus: coord:menuBarMenus());
		return out;
	}
}
