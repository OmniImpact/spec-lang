#! Package base:suit
#! Base View class providing lifecycle hooks (`onCreate`, `onShow`, `onHide`, `onDestroy`)
#! and default `base:suit`, `base:suit:layout`, and `base:scrap` package imports.

Class is SuitView{
	replace [String] is namespace: ['base', 'suit'];

	replace [[String]] is using: [
		['base', 'struct', Array],
		['base', 'suit'],
		['base', 'suit', 'layout'],
		['base', 'scrap']
	];

	## Called when the view is attached to a [SuitApp] before [onCreate].
	Function is onAttach(SuitApp is app){}

	## Composes and returns the root [Node] tree for this view.
	Function of Node is onCreate(){
		Node()
	}

	## Returns secondary [Dialog] windows to register with [SuitApp] when this view is attached.
	Function of Array of Dialog is dialogs(){
		Array()
	}

	## Called after the view's root [Node] is attached and shown.
	Function is onShow(){}

	## Called when the view is deactivated or hidden.
	Function is onHide(){}

	## Called when the view is torn down.
	Function is onDestroy(){}
}
