#! Package specterm:view
#! Floating [Popover] anchored to the standalone [TabBar] for renaming a shell tab.

Class is TermRenamePopover{
	replace [String] is namespace: ['specterm', 'view'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'suit', 'layout', [Align, Column, Node, Row]],
		['base', 'scrap', [Button, Label, TextInput]],
		['base', 'wardrobe', Popover],
		['specterm', 'util', TermStrings]
	];

	Popover is popover: Popover();
	TextInput is input: TextInput();
	Int is targetIndex: -1;
	Function is onRename: local Function(Int is _idx, String is _name){};
	Function is onClose: local Function(){};

	## Initializes a [TermRenamePopover] anchored to [anchor] with [onRename] and [onClose] callbacks.
	replace Function is init(
		Node is anchor: Node(),
		Function is onRename: local Function(Int is _idx, String is _name){},
		Function is onClose: local Function(){}
	){
		:onRename: onRename;
		:onClose: onClose;

		local Function is commitRename: local Function(){
			local String is nextName: input:text:trim();
			if { targetIndex >= 0 && nextName:length() > 0 } then {
				local Function is cb: :onRename;
				cb(targetIndex, nextName);
			}
			input:setFocused(next: false);
			popover:setOpen(next: false);
		};

		local Function is cancelRename: local Function(){
			input:setFocused(next: false);
			popover:setOpen(next: false);
		};

		input: TextInput(
			placeholder: TermStrings:RENAME_TAB_PLACEHOLDER,
			minWidthPt: 210.0,
			onSubmit: local Function(String is _val){ commitRename(); }
		);

		local Row is btnRow: Row(
			gapPt: 6.0,
			flexFlags: Array([true, false, false]),
			children: Array([
				Node(),
				Button(label: TermStrings:BTN_CANCEL, compact: true, onClick: cancelRename) as Node,
				Button(label: TermStrings:BTN_RENAME, compact: true, selected: true, onClick: commitRename) as Node
			])
		);

		local Column is content: Column(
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
			onOpenChange: local Function(Boolean is isOpen){
				if { !isOpen } then {
					input:setFocused(next: false);
					local Function is closeCb: :onClose;
					closeCb();
				}
			}
		);
	}

	## Opens the rename popover pre-filled with [currentTitle] for tab [idx].
	Function is openForTab(Int is idx, String is currentTitle){
		targetIndex: idx;
		input:text: currentTitle;
		input:cursor: currentTitle:length();
		input:selAnchor: 0;
		input:setFocused(next: true);
		popover:setOpen(next: true);
	}
}
