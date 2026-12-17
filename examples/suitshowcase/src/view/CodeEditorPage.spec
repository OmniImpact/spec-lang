#! Package suitshowcase:view
#! CodeEditorView showcase page: syntax highlighting, wrap, line numbers, monospace, and cursor status.

Class of SuitView is CodeEditorPage{
	replace [String] is namespace: ['suitshowcase', 'view'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'suit', Theme],
		['base', 'stitch', SuitView],
		['base', 'wardrobe', CodeEditorView],
		['suitshowcase', 'util', ShowcaseIcons],
		['suitshowcase', 'coordinator', 'interfaces', [ICodeEditorCoordinator, IShowcaseCoordinator]]
	];

	held Function of Node is build(IShowcaseCoordinator is vm, Theme is theme){
		local ICodeEditorCoordinator is coord: vm:codeEditor();
		local CodeEditorView is editor: (
			text: coord:docText(),
			language: coord:language(),
			wrap: coord:wrap(),
			lineNumbers: coord:lineNumbers(),
			monospace: coord:monospace(),
			showBackground: coord:showBackground(),
			cursorStatus: coord:cursorStatus()
		);
		editor:addGutterBar(startLine: 1, endLine: 3, fill: theme:tints:positive);
		editor:addGutterLineBackground(startLine: 5, endLine: 7, fill: coord:demoGutterFill());
		editor:setGutterIcon(line: 5, svg: ShowcaseIcons:FILLED_STAR_SVG);

		ScrollView(
			showEndCaps: true,
			showJumpButtons: true,
			child: Padding(
				all: 12.0,
				child: Column(
					gapPt: 10.0,
					children: Array([
						Label(text: 'CodeEditorView', sizeMultiplier: 1.25, bold: true),
						Label(text: 'Ported TextView & CodeEditorView with pluggable highlighters, parallel wrap pre-measurement, incremental wrap cache, line numbers, and undo/redo.', muted: true),
						FlowH(
							mainGapPt: 10.0,
							crossGapPt: 6.0,
							children: Array([
								Row(gapPt: 6.0, children: Array([
									Switch(checked: coord:wrap(), onChange: coord:setWrap),
									Label(text: 'Wrap')
								])),
								Row(gapPt: 6.0, children: Array([
									Switch(checked: coord:lineNumbers(), onChange: coord:setLineNumbers),
									Label(text: 'Line Numbers')
								])),
								Row(gapPt: 6.0, children: Array([
									Switch(checked: coord:monospace(), onChange: coord:setMonospace),
									Label(text: 'Monospace')
								])),
								Row(gapPt: 6.0, children: Array([
									Switch(checked: coord:showBackground(), onChange: coord:setShowBackground),
									Label(text: 'Background')
								])),
								Row(gapPt: 6.0, children: Array([
									Label(text: 'Language:'),
									SelectDropdown(
										options: coord:languages(),
										selectedIndex: 0,
										onSelect: coord:selectLanguage
									)
								])),
								Button(label: 'Undo', onClick: editor:undo),
								Button(label: 'Redo', onClick: editor:redo)
							])
						),
						Panel(
							heightPt: 260.0,
							paddingPt: 2.0,
							child: ScrollView(
								child: editor,
								horizontal: coord:horizontalScroll(),
								compact: true,
								showEndCaps: true,
								showJumpButtons: true
							)
						),
						Label(text: coord:cursorStatus(), muted: true)
					])
				)
			)
		)
	}
}
