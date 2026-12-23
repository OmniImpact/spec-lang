#! Package base:wardrobe
#! Button descriptor for [RecentDocumentsView] action rows.

Class is RecentAction{
	replace [String] is namespace: ['base', 'wardrobe'];

	## Button text label.
	String is label: '';

	## When `true`, styles the button as the primary selected action.
	Boolean is primary: false;

	## Callback invoked when the button is clicked.
	Function is onClick: local Function(){};
}
