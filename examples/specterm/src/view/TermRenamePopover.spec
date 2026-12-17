#! Package specterm:view
#! Floating [Popover] anchored to the standalone [TabBar] for renaming a shell tab.

Class is TermRenamePopover{
	replace [String] is namespace: ['specterm', 'view'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'signal', SignalBag],
		['base', 'suit', 'layout', [Align, Column, Node, Row]],
		['base', 'scrap', [Button, Label, TextInput]],
		['base', 'wardrobe', Popover],
		['specterm', 'coordinator', 'interfaces', ISpecTermCoordinator],
		['specterm', 'util', TermStrings]
	];

	Popover is popover: ();
	TextInput is input: ();
	ISpecTermCoordinator is coord;
	local SignalBag is bag: ();

	## Initializes a [TermRenamePopover] anchored to [anchor] and bound to [coord].
	replace Function is init(
		ISpecTermCoordinator is coord,
		Node is anchor: ()
	){
		:coord: coord;

		local Function is commitRename: local Function(){
			coord:commitRename(nextTitle: input:text);
		};

		input: TextInput(
			placeholder: TermStrings:RENAME_TAB_PLACEHOLDER,
			minWidthPt: 210.0,
			onSubmit: local Function(String is _val){ commitRename(); }
		);

		local Row is btnRow: (
			gapPt: 6.0,
			flexFlags: Array([true, false, false]),
			children: Array([
				Node(),
				Button(label: TermStrings:BTN_CANCEL, compact: true, onClick: coord:cancelRename) as Node,
				Button(label: TermStrings:BTN_RENAME, compact: true, selected: true, onClick: commitRename) as Node
			])
		);

		local Column is content: (
			gapPt: 8.0,
			crossAlign: Align:STRETCH,
			children: Array([
				Label(text: TermStrings:RENAME_TAB_TITLE) as Node,
				input as Node,
				btnRow as Node
			])
		);

		popover: Popover(
			anchor: anchor,
			content: content,
			open: false,
			toggleOnAnchorClick: false,
			closeOnOutsideClick: true,
			scrollable: false,
			draggable: true,
			showCloseButton: true,
			maxWidthPt: 280.0,
			maxHeightPt: 150.0,
			onOpenChange: coord:onRenameOpenChange
		);

		bag:track(slot: 'renameText', emitter: coord:renameText(), collector: coord:renameText():collect(onEmit: local Function(String is next){
			input:text: next;
			input:cursor: next:length();
			input:selAnchor: 0;
		}));
		bag:track(slot: 'renameOpen', emitter: coord:renameOpen(), collector: coord:renameOpen():collect(onEmit: local Function(Boolean is isOpen){
			input:setFocused(next: isOpen);
			popover:setOpen(next: isOpen);
		}));
	}

	## Opens the rename popover pre-filled with [currentTitle] for tab [idx].
	Function is openForTab(Int is idx, String is currentTitle){
		coord:startRenameTab(idx: idx, currentTitle: currentTitle);
	}

	## Detaches reactive signal subscriptions owned by this popover.
	Function is dispose(){
		bag:clear();
		input:onSubmit: local Function(String is _val){};
		popover:dispose();
	}
}
