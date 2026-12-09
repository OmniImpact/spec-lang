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

	FocusTarget is listFocus: (initial: true);
	FocusTarget is inputFocus: ();
	FocusTarget is okFocus: ();
	FocusTarget is cancelFocus: ();

	## Initializes the file manager frame with its hoisted [IFileManagerCoordinator] interface.
	##
	## @param coord: File manager coordinator contract.
	replace Function is init(IFileManagerCoordinator is coord){
		:coord: coord;
		if { coord:isSaveAs() } then {
			listFocus: FocusTarget(initial: false);
			inputFocus: FocusTarget(initial: true);
		}

		local [FocusTarget] is targets: [listFocus, inputFocus, okFocus, cancelFocus];
		local [FileManagerFocus] is focusIds: [FileManagerFocus:LIST, FileManagerFocus:INPUT, FileManagerFocus:OK, FileManagerFocus:CANCEL];

		times targets:length() { (Int is i)
			local FocusTarget is ft: targets:get(index: i);
			local FileManagerFocus is fid: focusIds:get(index: i);
			ft:onFocus(handler: {
				coord:setFocus(target: fid);
			});
			ft:onHover(handler: {
				coord:setHover(target: fid, isHovered: ft:hovered);
			});
		}

		coord:focus():collect(onEmit: {
			local FileManagerFocus is cur: coord:focus():current();
			times targets:length() { (Int is i)
				local FocusTarget is ft: targets:get(index: i);
				if { focusIds:get(index: i) == cur } then {
					if { !ft:focused } then {
						ft:requestFocus();
					}
				} else {
					ft:focused: false;
				}
			}
		});
	}

	## Routes `Esc`, `Ctrl/Alt+M`, `Ctrl/Alt+F`, and `Up` key events to [coord].
	##
	## @param event: Incoming [KeyEvent].
	## @return: `true` if handled.
	replace Function of Boolean is onKey(KeyEvent is event){
		if { event:isEsc() } then {
			coord:handleEscKey();
			return true;
		}
		if { (event:ctrl || event:alt) && event:key == 'm' } then {
			coord:handleMenuKey();
			return true;
		}
		if { (event:ctrl || event:alt) && event:key == 'f' } then {
			coord:handleFocusToggleKey();
			return true;
		}
		if { event:isUp() } then {
			return coord:handleUpFromActions();
		}
		false;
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
