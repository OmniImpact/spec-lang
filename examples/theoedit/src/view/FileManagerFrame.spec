#! Package theoedit:view
#! File manager screen for Open and Save As, pushed onto [TheoScreen].
#! Pure CIMV view bound to [IFileManagerCoordinator].

## Renders the directory listing, filename input, and Cancel/Open/Save actions via [IFileManagerCoordinator].
Class of Frame is FileManagerFrame{
	replace [String] is namespace: ['theoedit', 'view'];

	merge [[String]] is using: [
		['base', 'theo', '*'],
		['theoedit', 'coordinator', 'interfaces', IFileManagerCoordinator],
		['theoedit', 'util', [EditorStrings, FileManagerFocus]]
	];

	IFileManagerCoordinator is coord;

	FocusTarget is listFocus: ();
	FocusTarget is inputFocus: ();
	FocusTarget is okFocus: ();
	FocusTarget is cancelFocus: ();

	## Wires focus and hover listeners for [ft] to [coord] under [target].
	local Function is bindFocus(FocusTarget is ft, FileManagerFocus is target){
		ft:onFocus(handler: {
			coord:setFocus(target: target);
		});
		ft:onHover(handler: {
			coord:setHover(target: target, isHovered: ft:hovered);
		});
	}

	## Initializes the file manager frame with its hoisted [IFileManagerCoordinator] interface.
	##
	## @param coord: File manager coordinator contract.
	replace Function is init(IFileManagerCoordinator is coord){
		:coord: coord;
		listFocus: FocusTarget(active: coord:focusActive(target: FileManagerFocus:LIST));
		inputFocus: FocusTarget(active: coord:focusActive(target: FileManagerFocus:INPUT));
		okFocus: FocusTarget(active: coord:focusActive(target: FileManagerFocus:OK));
		cancelFocus: FocusTarget(active: coord:focusActive(target: FileManagerFocus:CANCEL));

		bindFocus(ft: listFocus, target: FileManagerFocus:LIST);
		bindFocus(ft: inputFocus, target: FileManagerFocus:INPUT);
		bindFocus(ft: okFocus, target: FileManagerFocus:OK);
		bindFocus(ft: cancelFocus, target: FileManagerFocus:CANCEL);
	}

	## Releases focus target subscriptions owned by this frame.
	merge Function is dispose(){
		();
		listFocus:dispose();
		inputFocus:dispose();
		okFocus:dispose();
		cancelFocus:dispose();
	}

	## Routes key events to [coord].
	##
	## @param event: Incoming [KeyEvent].
	## @return: `true` if handled.
	replace Function of Boolean is onKey(KeyEvent is event){
		coord:handleKey(key: event:key, ctrl: event:ctrl, alt: event:alt, isEsc: event:isEsc(), isUp: event:isUp());
	}

	## Builds the file manager widget tree.
	##
	## @return: Root [Widget] tree.
	replace Function of Widget is ui(){
		Grid(
			orientation: Orientation:VERTICAL,
			panes: Array([
				Grid:fixed(
					size: 3,
					child: Panel(
						border: true,
						padX: 1,
						padY: 0,
						child: Row(
							children: Array([
								TextLine(
									value: coord:headerTitle(),
									color: activeTheme:titleColor,
									bold: true
								),
								Spacer(weight: 1.0),
								TextLine(
									value: EditorStrings:FILE_MANAGER_HINTS,
									color: activeTheme:mutedColor
								)
							])
						)
					)
				),
				Grid:weight(
					weight: 1.0,
					child: Panel(
						border: true,
						padX: 1,
						padY: 0,
						scrollable: true,
						child: ListView:fromEmitter(
							items: coord:entries(),
							focusTarget: listFocus,
							onActivate: coord:activateEntry,
							onSelectChange: coord:selectEntry
						)
					)
				),
				Grid:fixed(
					size: 3,
					child: Panel(
						border: true,
						padX: 1,
						padY: 0,
						child: Row(
							gap: 1,
							children: Array([
								TextLine(
									value: EditorStrings:FILE_MANAGER_NAME_LABEL,
									color: activeTheme:mutedColor
								),
								TextInput(
									value: coord:fileName(),
									placeholder: EditorStrings:FILE_MANAGER_PLACEHOLDER,
									focusTarget: inputFocus,
									onChange: coord:onNameChanged,
									onSubmit: coord:confirm
								)
							])
						)
					)
				),
				Grid:fixed(
					size: 3,
					child: Panel(
						border: true,
						padX: 1,
						padY: 0,
						child: Row(
							gap: 2,
							arrowFocus: true,
							children: Array([
								Button(
									label: EditorStrings:LABEL_CANCEL,
									shortcutKey: EditorStrings:KEY_CANCEL,
									focusTarget: cancelFocus,
									onClick: coord:cancel
								),
								Spacer(weight: 1.0),
								Button(
									label: coord:actionLabel(),
									shortcutKey: coord:actionKey(),
									focusTarget: okFocus,
									onClick: coord:confirmCurrent
								)
							])
						)
					)
				)
			])
		);
	}
}
