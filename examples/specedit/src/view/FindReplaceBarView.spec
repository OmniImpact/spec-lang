#! Package specedit:view
#! Pure declarative bottom Find & Replace bar driven by [IFindReplaceViewModel].

Class of SuitView is FindReplaceBarView{
	replace [String] is namespace: ['specedit', 'view'];

	merge [[String]] is using: [
		['base', 'signal', SignalBag],
		['base', 'stitch', [Button, Label, Panel, SuitView, Switch, TextInput]],
		['specedit', 'util', SpecEditStrings],
		['specedit', 'viewmodel', 'interfaces', IFindReplaceViewModel]
	];

	IFindReplaceViewModel is vm: ();
	Panel is container: ();
	TextInput is findInput: ();
	TextInput is replaceInput: ();
	Label is countLabel: ();
	Column is inputsCol: (gapPt: 4.0);
	Column is actionsCol: (gapPt: 4.0);
	Row is findActionsRow: ();
	Row is replaceActionsRow: ();
	SignalBag is signalBag: ();

	replace Function is init(IFindReplaceViewModel is vm: ()){
		:vm: vm;
		findInput: TextInput(
			placeholder: SpecEditStrings:FIND_PLACEHOLDER,
			clearable: true,
			onChange: local Function(String is val){ vm:onFindQueryChanged(query: val); },
			onSubmit: local Function(String is _val){ vm:findNext(); }
		);
		replaceInput: TextInput(
			placeholder: SpecEditStrings:REPLACE_PLACEHOLDER,
			clearable: true,
			onChange: local Function(String is val){ vm:onReplaceQueryChanged(replacement: val); },
			onSubmit: local Function(String is _val){ vm:replaceCurrent(); }
		);
		countLabel: Label(text: vm:getCountText(), muted: true);

		findActionsRow: Row(
			gapPt: 4.0,
			children: Array([
				Button(
					label: SpecEditStrings:FIND_CASE_LABEL,
					compact: true,
					tooltip: SpecEditStrings:TOOLTIP_FIND_CASE,
					onClick: local Function(){ vm:toggleMatchCase(); }
				),
				Button(
					label: SpecEditStrings:FIND_WORD_LABEL,
					compact: true,
					tooltip: SpecEditStrings:TOOLTIP_FIND_WORD,
					onClick: local Function(){ vm:toggleWholeWord(); }
				),
				Button(
					label: SpecEditStrings:FIND_REGEX_LABEL,
					compact: true,
					tooltip: SpecEditStrings:TOOLTIP_FIND_REGEX,
					onClick: local Function(){ vm:toggleRegex(); }
				),
				Button(
					label: SpecEditStrings:FIND_PREV_LABEL,
					enabled: vm:getHasMatches(),
					compact: true,
					tooltip: SpecEditStrings:TOOLTIP_FIND_PREV,
					onClick: local Function(){ vm:findPrev(); }
				),
				Button(
					label: SpecEditStrings:FIND_NEXT_LABEL,
					enabled: vm:getHasMatches(),
					compact: true,
					tooltip: SpecEditStrings:TOOLTIP_FIND_NEXT,
					onClick: local Function(){ vm:findNext(); }
				),
				countLabel,
				Label(text: SpecEditStrings:ITEM_REPLACE_LABEL, muted: true),
				Switch(checked: vm:getReplaceMode(), onChange: local Function(Boolean is next){ vm:setReplaceMode(next: next); }),
				Button(label: SpecEditStrings:FIND_CLOSE_LABEL, compact: true, tooltip: SpecEditStrings:TOOLTIP_FIND_CLOSE, onClick: local Function(){ vm:close(); })
			])
		);
		replaceActionsRow: Row(
			gapPt: 4.0,
			children: Array([
				Button(
					label: SpecEditStrings:REPLACE_ONE_LABEL,
					enabled: vm:getReplaceEnabled(),
					compact: true,
					onClick: local Function(){ vm:replaceCurrent(); }
				),
				Button(
					label: SpecEditStrings:REPLACE_ALL_LABEL,
					enabled: vm:getReplaceEnabled(),
					compact: true,
					onClick: local Function(){ vm:replaceAll(); }
				)
			])
		);

		inputsCol: Column(gapPt: 4.0, flexFlags: Array([false]), children: Array([findInput]));
		actionsCol: Column(gapPt: 4.0, flexFlags: Array([false]), children: Array([findActionsRow]));
		container: Panel(
			paddingPt: 6.0,
			visible: vm:getOpen(),
			child: Row(
				gapPt: 6.0,
				flexFlags: Array([true, false]),
				children: Array([inputsCol, actionsCol])
			)
		);

		signalBag:track(
			slot: 'find_bar_open',
			emitter: vm:getOpen(),
			collector: vm:getOpen():collect(onEmit: local Function(Boolean is isOpen){
				findInput:setFocused(next: isOpen);
				if { !isOpen } then { replaceInput:setFocused(next: false); }
				container:markLayoutDirty();
			})
		);
		signalBag:track(
			slot: 'find_bar_replace_mode',
			emitter: vm:getReplaceMode(),
			collector: vm:getReplaceMode():collect(onEmit: local Function(Boolean is nextReplace){
				syncReplaceRows(showReplace: nextReplace);
			})
		);
	}

	local Function is syncReplaceRows(Boolean is showReplace){
		if { showReplace } then {
			inputsCol:flexFlags: Array([false, false]);
			actionsCol:flexFlags: Array([false, false]);
			inputsCol:setChildren(children: Array([findInput, replaceInput]));
			actionsCol:setChildren(children: Array([findActionsRow, replaceActionsRow]));
		} else {
			inputsCol:flexFlags: Array([false]);
			actionsCol:flexFlags: Array([false]);
			inputsCol:setChildren(children: Array([findInput]));
			actionsCol:setChildren(children: Array([findActionsRow]));
		}
		container:markLayoutDirty();
	}
}
