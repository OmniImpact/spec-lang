#! Package theoedit:view
#! Root Frame for the Theo simple text editor, bound to [IEditorCoordinator].

## Pure CIMV editor frame composing [TopBar], [EditorBody], [MessagePanel], and [BottomActionBar].
Class of Frame is EditorFrame{
	replace [String] is namespace: ['theoedit', 'view'];

	merge [[String]] is using: [
		['base', 'theo', [Frame, Widget, Grid, GridPane, Orientation, FocusTarget, KeyEvent]],
		['theoedit', 'coordinator', 'interfaces', IEditorCoordinator],
		['theoedit', 'util', EditorFocus],
		['theoedit', 'view', [TopBar, EditorBody, MessagePanel, BottomActionBar]]
	];

	IEditorCoordinator is coord;

	FocusTarget is editorFocus: (initial: true);
	FocusTarget is saveFocus: ();
	FocusTarget is saveAsFocus: ();
	FocusTarget is openFocus: ();
	FocusTarget is exitFocus: ();

	FocusTarget is msgSaveFocus: ();
	FocusTarget is msgDiscardFocus: ();
	FocusTarget is msgCancelFocus: ();

	## Initializes the editor frame with its hoisted [IEditorCoordinator] interface.
	##
	## @param coord: Editor coordinator contract.
	replace Function is init(IEditorCoordinator is coord){
		:coord: coord;

		local [FocusTarget] is targets: [editorFocus, saveFocus, saveAsFocus, openFocus, exitFocus, msgSaveFocus, msgDiscardFocus, msgCancelFocus];
		local [EditorFocus] is focusIds: [
			EditorFocus:EDITOR,
			EditorFocus:SAVE,
			EditorFocus:SAVE_AS,
			EditorFocus:OPEN,
			EditorFocus:QUIT,
			EditorFocus:PROMPT_SAVE,
			EditorFocus:PROMPT_DISCARD,
			EditorFocus:PROMPT_CANCEL
		];

		times targets:length() { (Int is i)
			local FocusTarget is ft: targets:get(index: i);
			local EditorFocus is fid: focusIds:get(index: i);
			ft:onFocus(handler: {
				coord:setFocus(target: fid);
			});
			ft:onHover(handler: {
				coord:setHover(target: fid, isHovered: ft:hovered);
			});
		}

		coord:focus():collect(onEmit: {
			local EditorFocus is cur: coord:focus():current();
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

	## Routes `Esc` and `Ctrl/Alt+M` key events to [coord].
	##
	## @param event: Incoming [KeyEvent].
	## @return: `true` if handled.
	replace Function of Boolean is onKey(KeyEvent is event){
		if { ((event:ctrl || event:alt) && event:key == 'm') || event:isEsc() } then {
			coord:toggleMenuOrCancelPrompt();
			return true;
		}
		false;
	}

	## Builds the main editor layout.
	##
	## @return: Root [Widget] tree.
	replace Function of Widget is ui(){
		local Array of GridPane is panes: Array([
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
			)
		]);
		if { coord:hasMessage() } then {
			panes:add(item: Grid:fixed(
				size: 3,
				child: MessagePanel(
					messageText: coord:messageText(),
					saveFocus: msgSaveFocus,
					discardFocus: msgDiscardFocus,
					cancelFocus: msgCancelFocus,
					onSave: coord:triggerPromptSave,
					onDiscard: coord:triggerPromptDiscard,
					onCancel: coord:triggerPromptCancel
				)
			));
		}
		panes:add(item: Grid:fixed(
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
				onReturnToEditor: editorFocus:requestFocus
			)
		));
		Grid(
			orientation: Orientation:VERTICAL,
			panes: panes
		);
	}
}
