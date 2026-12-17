#! Package theoedit:view
#! Root Frame for the Theo simple text editor, bound to [IEditorCoordinator].

## Pure CIMV editor frame composing [TopBar], [EditorBody], [MessagePanel], and [BottomActionBar].
Class of Frame is EditorFrame{
	replace [String] is namespace: ['theoedit', 'view'];

	merge [[String]] is using: [
		['base', 'theo', [Frame, Widget, Grid, Orientation, FocusTarget, KeyEvent]],
		['theoedit', 'coordinator', 'interfaces', IEditorCoordinator],
		['theoedit', 'util', EditorFocus],
		['theoedit', 'view', [TopBar, EditorBody, MessagePanel, BottomActionBar]]
	];

	IEditorCoordinator is coord;

	FocusTarget is editorFocus: ();
	FocusTarget is saveFocus: ();
	FocusTarget is saveAsFocus: ();
	FocusTarget is openFocus: ();
	FocusTarget is exitFocus: ();

	FocusTarget is msgSaveFocus: ();
	FocusTarget is msgDiscardFocus: ();
	FocusTarget is msgCancelFocus: ();

	## Wires focus and hover listeners for [ft] to [coord] under [target].
	local Function is bindFocus(FocusTarget is ft, EditorFocus is target){
		ft:onFocus(handler: {
			coord:setFocus(target: target);
		});
		ft:onHover(handler: {
			coord:setHover(target: target, isHovered: ft:hovered);
		});
	}

	## Initializes the editor frame with its hoisted [IEditorCoordinator] interface.
	##
	## @param coord: Editor coordinator contract.
	replace Function is init(IEditorCoordinator is coord){
		:coord: coord;
		editorFocus: FocusTarget(active: coord:focusActive(target: EditorFocus:EDITOR));
		saveFocus: FocusTarget(active: coord:focusActive(target: EditorFocus:SAVE));
		saveAsFocus: FocusTarget(active: coord:focusActive(target: EditorFocus:SAVE_AS));
		openFocus: FocusTarget(active: coord:focusActive(target: EditorFocus:OPEN));
		exitFocus: FocusTarget(active: coord:focusActive(target: EditorFocus:QUIT));
		msgSaveFocus: FocusTarget(active: coord:focusActive(target: EditorFocus:PROMPT_SAVE));
		msgDiscardFocus: FocusTarget(active: coord:focusActive(target: EditorFocus:PROMPT_DISCARD));
		msgCancelFocus: FocusTarget(active: coord:focusActive(target: EditorFocus:PROMPT_CANCEL));

		bindFocus(ft: editorFocus, target: EditorFocus:EDITOR);
		bindFocus(ft: saveFocus, target: EditorFocus:SAVE);
		bindFocus(ft: saveAsFocus, target: EditorFocus:SAVE_AS);
		bindFocus(ft: openFocus, target: EditorFocus:OPEN);
		bindFocus(ft: exitFocus, target: EditorFocus:QUIT);
		bindFocus(ft: msgSaveFocus, target: EditorFocus:PROMPT_SAVE);
		bindFocus(ft: msgDiscardFocus, target: EditorFocus:PROMPT_DISCARD);
		bindFocus(ft: msgCancelFocus, target: EditorFocus:PROMPT_CANCEL);
	}

	## Releases focus target subscriptions owned by this frame.
	merge Function is dispose(){
		();
		editorFocus:dispose();
		saveFocus:dispose();
		saveAsFocus:dispose();
		openFocus:dispose();
		exitFocus:dispose();
		msgSaveFocus:dispose();
		msgDiscardFocus:dispose();
		msgCancelFocus:dispose();
	}

	## Routes key events to [coord].
	##
	## @param event: Incoming [KeyEvent].
	## @return: `true` if handled.
	replace Function of Boolean is onKey(KeyEvent is event){
		coord:handleKey(key: event:key, ctrl: event:ctrl, alt: event:alt, isEsc: event:isEsc());
	}

	## Builds the main editor layout.
	##
	## @return: Root [Widget] tree.
	replace Function of Widget is ui(){
		Grid(
			orientation: Orientation:VERTICAL,
			panes: Array([
				Grid:fixed(
					size: 3,
					child: TopBar(
						title: coord:title(),
						status: coord:status()
					)
				),
				Grid:weight(
					weight: 1.0,
					child: EditorBody(
						content: coord:content(),
						currentPath: coord:currentPath(),
						focusTarget: editorFocus,
						onChange: coord:onTextChanged
					)
				),
				Grid:fixed(
					size: 3,
					child: MessagePanel(
						visible: coord:messageVisible(),
						messageText: coord:messageText(),
						saveFocus: msgSaveFocus,
						discardFocus: msgDiscardFocus,
						cancelFocus: msgCancelFocus,
						onSave: coord:triggerPromptSave,
						onDiscard: coord:triggerPromptDiscard,
						onCancel: coord:triggerPromptCancel,
						onKeyIntent: coord:handleMessageKey
					)
				),
				Grid:fixed(
					size: 3,
					child: BottomActionBar(
						saveFocus: saveFocus,
						saveAsFocus: saveAsFocus,
						openFocus: openFocus,
						exitFocus: exitFocus,
						onSave: coord:triggerSave,
						onSaveAs: coord:triggerSaveAs,
						onOpen: coord:triggerOpen,
						onQuit: coord:triggerQuit,
						onKeyIntent: coord:handleActionBarKey
					)
				)
			])
		);
	}
}
