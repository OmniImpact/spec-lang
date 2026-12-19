#! Package specifide:view:editor
#! Pure CIMV declarative bottom Find & Replace bar driven by [IFindReplaceCoordinator].

## Builds the reactive Find & Replace bar node tree.
Class is FindReplaceBarView{
	replace [String] is namespace: ['specifide', 'view', 'editor'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'stitch', [Button, Label, Panel, Switch, TextInput]],
		['base', 'suit', 'layout', [Column, Node, Row]],
		['specifide', 'coordinator', 'interfaces', IFindReplaceCoordinator]
	];

	## Builds the reactive Find & Replace bar node tree.
	held Function of Node is build(IFindReplaceCoordinator is coord){
		return Panel(
			paddingPt: 6.0,
			visible: coord:getOpen(),
			child: Row(
				gapPt: 6.0,
				flexFlags: Array([true, false]),
				children: Array([
					Column(
						gapPt: 4.0,
						flexFlags: Array([false, false]),
						children: Array([
							TextInput(
								placeholder: 'Find...',
								clearable: true,
								focused: coord:getFindInputFocused(),
								onChange: coord:onFindQueryChanged,
								onSubmit: coord:onFindSubmit
							) as Node,
							TextInput(
								placeholder: 'Replace...',
								clearable: true,
								visible: coord:getReplaceMode(),
								focused: coord:getReplaceInputFocused(),
								onChange: coord:onReplaceQueryChanged,
								onSubmit: coord:onReplaceSubmit
							) as Node
						])
					) as Node,
					Column(
						gapPt: 4.0,
						flexFlags: Array([false, false]),
						children: Array([
							Row(
								gapPt: 4.0,
								children: Array([
									Button(label: 'Aa', selected: coord:getMatchCase(), compact: true, tooltip: 'Match Case', onClick: coord:toggleMatchCase) as Node,
									Button(label: 'W', selected: coord:getWholeWord(), compact: true, tooltip: 'Whole Word', onClick: coord:toggleWholeWord) as Node,
									Button(label: '.*', selected: coord:getUseRegex(), compact: true, tooltip: 'Regular Expression', onClick: coord:toggleRegex) as Node,
									Button(label: '<', enabled: coord:getHasMatches(), compact: true, tooltip: 'Previous Match', onClick: coord:findPrev) as Node,
									Button(label: '>', enabled: coord:getHasMatches(), compact: true, tooltip: 'Next Match', onClick: coord:findNext) as Node,
									Label(text: coord:getCountText(), muted: true) as Node,
									Label(text: 'Replace', muted: true) as Node,
									Switch(checked: coord:getReplaceMode(), onChange: coord:setReplaceMode) as Node,
									Button(label: 'x', compact: true, tooltip: 'Close', onClick: coord:close) as Node
								])
							) as Node,
							Panel(
								paddingPt: 0.0,
								visible: coord:getReplaceMode(),
								child: Row(
									gapPt: 4.0,
									children: Array([
										Button(label: 'Replace', enabled: coord:getReplaceEnabled(), compact: true, onClick: coord:replaceCurrent) as Node,
										Button(label: 'Replace All', enabled: coord:getReplaceEnabled(), compact: true, onClick: coord:replaceAll) as Node
									])
								) as Node
							) as Node
						])
					) as Node
				])
			) as Node
		) as Node;
	}
}
