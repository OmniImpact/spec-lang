#! Package specifide:model
#! Pure toolkit-independent descriptor for context-menu entries emitted by coordinators.

## Describes a single context-menu item or separator without importing `base:scrap:MenuEntry`.
Class is MenuActionDescriptor{
	replace [String] is namespace: ['specifide', 'model'];

	String is label: '';
	String is shortcut: '';
	Boolean is enabled: true;
	Boolean is isSeparator: false;
	Function() is onSelect: local Function(){};

	## Returns a separator descriptor.
	held Function of MenuActionDescriptor is separator(){
		return MenuActionDescriptor(isSeparator: true);
	}
}
