#! Package specifide:model
#! Metadata for a single tab inside the dockable `Terminals` tool window.

## Tracks identity, display title, working directory, and scroll-lock flag for a terminal tab.
Class is TerminalTabModel{
	replace [String] is namespace: ['specifide', 'model'];

	Int is id: 0;
	String is title: '';
	Boolean is isRunTab: false;
	String is cwd: '';
	Boolean is scrollLocked: false;
}
