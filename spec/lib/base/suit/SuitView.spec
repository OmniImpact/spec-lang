#! Package base:suit
#! Base View class providing lifecycle hooks (`onCreate`, `onShow`, `onHide`, `onDestroy`)
#! and default `base:suit`, `base:suit:layout`, and `base:scrap` package imports.

Class is SuitView{
	replace [String] is namespace: ['base', 'suit'];

	replace [[String]] is using: [
		['base', 'suit'],
		['base', 'suit', 'layout'],
		['base', 'scrap']
	];

	## Composes and returns the root [Node] tree for this view.
	Function of Node is onCreate(){
		return Node();
	}

	## Called after the view's root [Node] is attached and shown.
	Function is onShow(){}

	## Called when the view is deactivated or hidden.
	Function is onHide(){}

	## Called when the view is torn down.
	Function is onDestroy(){}
}
