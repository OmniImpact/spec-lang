#! Package specedit:view
#! Pure declarative floating popover for Find Across Files driven by [IFileSearchViewModel].

Class of SuitView is FileSearchPopoverView{
	replace [String] is namespace: ['specedit', 'view'];

	merge [[String]] is using: [
		['base', 'signal', SignalBag],
		['base', 'stitch', [Button, Label, SelectDropdown, SuitView, TextInput]],
		['base', 'wardrobe', [ListView, Popover]],
		['specedit', 'util', SpecEditStrings],
		['specedit', 'viewmodel', 'interfaces', IFileSearchViewModel]
	];

	IFileSearchViewModel is vm: ();
	Popover is popover: ();
	TextInput is queryInput: ();
	TextInput is filterInput: ();
	SelectDropdown is locationDropdown: ();
	Label is statusLabel: ();
	ListView is resultsList: ();
	SignalBag is signalBag: ();

	replace Function is init(IFileSearchViewModel is vm: (), Node is anchor: ()){
		:vm: vm;
		queryInput: TextInput(
			placeholder: SpecEditStrings:FILE_SEARCH_QUERY_PLACEHOLDER,
			clearable: true,
			onChange: local Function(String is val){ vm:onQueryChanged(query: val); },
			onSubmit: local Function(String is _val){ vm:runSearch(); }
		);
		filterInput: TextInput(
			placeholder: SpecEditStrings:FILE_SEARCH_FILTER_PLACEHOLDER,
			clearable: true,
			onChange: local Function(String is val){ vm:onFilterChanged(filter: val); },
			onSubmit: local Function(String is _val){ vm:runSearch(); }
		);
		locationDropdown: SelectDropdown(
			compact: true,
			optionsEmitter: vm:getLocationLabels(),
			selectedIndex: vm:getSelectedLocationIndex(),
			onSelect: local Function(Int is idx){ vm:selectLocation(idx: idx); }
		);
		statusLabel: Label(text: vm:getStatusText(), muted: true);
		resultsList: ListView(
			minWidthPt: 460.0,
			heightPt: 220.0,
			onSelect: local Function(Int is idx){ vm:selectResult(idx: idx); }
		);

		popover: Popover(
			anchor: anchor,
			open: vm:getOpen(),
			content: Column(
				gapPt: 6.0,
				flexFlags: Array([false, false, false, false, true]),
				children: Array([
					Row(
						gapPt: 6.0,
						children: Array([Label(text: SpecEditStrings:FILE_SEARCH_TITLE, bold: true)])
					),
					Row(
						gapPt: 4.0,
						flexFlags: Array([true, false, false, false]),
						children: Array([
							queryInput,
							Button(
								label: 'Aa',
								compact: true,
								tooltip: 'Match Case',
								onClick: local Function(){ vm:toggleMatchCase(); }
							),
							Button(
								label: 'W',
								compact: true,
								tooltip: 'Whole Word',
								onClick: local Function(){ vm:toggleWholeWord(); }
							),
							Button(
								label: SpecEditStrings:FILE_SEARCH_BTN_LABEL,
								compact: true,
								onClick: local Function(){ vm:runSearch(); }
							)
						])
					),
					Row(
						gapPt: 6.0,
						flexFlags: Array([false, false, true]),
						children: Array([
							Label(text: SpecEditStrings:FILE_SEARCH_IN_LABEL, muted: true),
							locationDropdown,
							filterInput
						])
					),
					statusLabel,
					resultsList
				])
			),
			scrollable: false,
			toggleOnAnchorClick: false,
			closeOnOutsideClick: true,
			resizable: true,
			maxWidthPt: 580.0,
			maxHeightPt: 420.0
		);

		signalBag:track(
			slot: 'file_search_open',
			emitter: vm:getOpen(),
			collector: vm:getOpen():collect(onEmit: local Function(Boolean is isOpen){
				queryInput:setFocused(next: isOpen);
				if { !isOpen } then { filterInput:setFocused(next: false); }
			})
		);
		signalBag:track(
			slot: 'file_search_results',
			emitter: vm:getResultLabels(),
			collector: vm:getResultLabels():collect(onEmit: local Function([String] is rows){
				local Array of String is arr: Array();
				times rows:length() { (Int is i) arr:add(item: rows:get(index: i)); }
				resultsList:setItems(next: arr);
			})
		);
	}
}
