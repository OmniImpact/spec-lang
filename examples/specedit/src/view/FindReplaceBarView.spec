#! Package specedit:view
#! Pure CIMV declarative bottom Find & Replace bar driven by [IFindReplaceCoordinator].

Class of SuitView is FindReplaceBarView{
	replace [String] is namespace: ['specedit', 'view'];

	merge [[String]] is using: [
		['base', 'stitch', [Button, Label, Panel, SuitView, Switch, TextInput]],
		['specedit', 'util', SpecEditStrings],
		['specedit', 'coordinator', 'interfaces', IFindReplaceCoordinator]
	];

	## Builds the reactive Find & Replace bar node tree.
	held Function of Node is build(IFindReplaceCoordinator is coord){
		Panel(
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
								placeholder: SpecEditStrings:FIND_PLACEHOLDER,
								clearable: true,
								focused: coord:getFindInputFocused(),
								onChange: coord:onFindQueryChanged,
								onSubmit: coord:onFindSubmit
							),
							TextInput(
								placeholder: SpecEditStrings:REPLACE_PLACEHOLDER,
								clearable: true,
								visible: coord:getReplaceMode(),
								focused: coord:getReplaceInputFocused(),
								onChange: coord:onReplaceQueryChanged,
								onSubmit: coord:onReplaceSubmit
							)
						])
					),
					Column(
						gapPt: 4.0,
						flexFlags: Array([false, false]),
						children: Array([
							Row(
								gapPt: 4.0,
								children: Array([
									Button(
										label: SpecEditStrings:FIND_CASE_LABEL,
										compact: true,
										tooltip: SpecEditStrings:TOOLTIP_FIND_CASE,
										onClick: coord:toggleMatchCase
									),
									Button(
										label: SpecEditStrings:FIND_WORD_LABEL,
										compact: true,
										tooltip: SpecEditStrings:TOOLTIP_FIND_WORD,
										onClick: coord:toggleWholeWord
									),
									Button(
										label: SpecEditStrings:FIND_REGEX_LABEL,
										compact: true,
										tooltip: SpecEditStrings:TOOLTIP_FIND_REGEX,
										onClick: coord:toggleRegex
									),
									Button(
										label: SpecEditStrings:FIND_PREV_LABEL,
										enabled: coord:getHasMatches(),
										compact: true,
										tooltip: SpecEditStrings:TOOLTIP_FIND_PREV,
										onClick: coord:findPrev
									),
									Button(
										label: SpecEditStrings:FIND_NEXT_LABEL,
										enabled: coord:getHasMatches(),
										compact: true,
										tooltip: SpecEditStrings:TOOLTIP_FIND_NEXT,
										onClick: coord:findNext
									),
									Label(text: coord:getCountText(), muted: true),
									Label(text: SpecEditStrings:ITEM_REPLACE_LABEL, muted: true),
									Switch(checked: coord:getReplaceMode(), onChange: coord:setReplaceMode),
									Button(
										label: SpecEditStrings:FIND_CLOSE_LABEL,
										compact: true,
										tooltip: SpecEditStrings:TOOLTIP_FIND_CLOSE,
										onClick: coord:close
									)
								])
							),
							Panel(
								paddingPt: 0.0,
								visible: coord:getReplaceMode(),
								child: Row(
									gapPt: 4.0,
									children: Array([
										Button(
											label: SpecEditStrings:REPLACE_ONE_LABEL,
											enabled: coord:getReplaceEnabled(),
											compact: true,
											onClick: coord:replaceCurrent
										),
										Button(
											label: SpecEditStrings:REPLACE_ALL_LABEL,
											enabled: coord:getReplaceEnabled(),
											compact: true,
											onClick: coord:replaceAll
										)
									])
								)
							)
						])
					)
				])
			)
		)
	}
}
