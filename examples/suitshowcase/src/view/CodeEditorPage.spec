#! Package suitshowcase:view
#! CodeEditorView showcase page: syntax highlighting, wrap, line numbers, monospace, and cursor status.

Class is CodeEditorPage{
	replace [String] is namespace: ['suitshowcase', 'view'];

	merge [[String]] is using: [
		['base', 'sys', as Conditional()],
		['base', 'struct', Array],
		['base', 'signal', [TextEmitter, BoolEmitter]],
		['base', 'fabric', [Color, FillStyle, SolidFill]],
		['base', 'suit', 'layout', [Node, Row, Column, FlowH, Padding]],
		['base', 'scrap', [Label, Button, Switch, SelectDropdown, Panel, ScrollView]],
		['base', 'wardrobe', CodeEditorView],
		['suitshowcase', 'util', ShowcaseIcons],
		['suitshowcase', 'viewmodel', ShowcaseViewModel]
	];

	held Function of Node is build(ShowcaseViewModel is vm){
		local TextEmitter is docText: TextEmitter(initial: "#! Spec syntax highlighting demo\nClass is Greeter{\n\tString is name: 'World';\n\tInt is count: 42;\n\n\tFunction is greet(){\n\t\t# Print a greeting\n\t\tlocal String is msg: 'Hello, ' . :name;\n\t}\n}\n");
		local TextEmitter is langEm: TextEmitter(initial: 'spec');
		local BoolEmitter is wrapEm: BoolEmitter(initial: true);
		local BoolEmitter is numsEm: BoolEmitter(initial: true);
		local BoolEmitter is monoEm: BoolEmitter(initial: true);
		local BoolEmitter is bgEm: BoolEmitter(initial: true);
		local TextEmitter is cursorEm: TextEmitter(initial: 'Ln 1, Col 1');

		local Label is cursorLbl: Label(text: cursorEm:current(), muted: true);
		cursorEm:collect(onEmit: local Function(String is next){
			cursorLbl:setText(next: next);
			vm:requestRedraw();
		});

		local CodeEditorView is editor: CodeEditorView(
			text: docText,
			language: langEm,
			wrap: wrapEm,
			lineNumbers: numsEm,
			monospace: monoEm,
			showBackground: bgEm,
			cursorStatus: cursorEm
		);
		editor:addGutterBar(startLine: 1, endLine: 3, fill: vm:theme:tints:positive);
		editor:addGutterLineBackground(startLine: 5, endLine: 7, fill: SolidFill(colorA: vm:theme:tints:hint:baseColorA():withAlphaByte(a: 80)) as FillStyle);
		editor:setGutterIcon(line: 5, svg: ShowcaseIcons:FILLED_STAR_SVG);

		local Array of String is langs: Array(['spec', 'json', 'python', 'c', 'markdown', 'plain']);
		local ScrollView is editorScroll: ScrollView(child: editor, horizontal: !wrapEm:current(), compact: true, showEndCaps: true, showJumpButtons: true);
		wrapEm:collect(onEmit: local Function(){
			editorScroll:setHorizontal(next: !wrapEm:current());
			vm:requestRedraw();
		});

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
									Switch(checked: true, onChange: local Function(Boolean is next){ wrapEm:emit(value: next); vm:requestRedraw(); }),
									Label(text: 'Wrap')
								])),
								Row(gapPt: 6.0, children: Array([
									Switch(checked: true, onChange: local Function(Boolean is next){ numsEm:emit(value: next); vm:requestRedraw(); }),
									Label(text: 'Line Numbers')
								])),
								Row(gapPt: 6.0, children: Array([
									Switch(checked: true, onChange: local Function(Boolean is next){ monoEm:emit(value: next); vm:requestRedraw(); }),
									Label(text: 'Monospace')
								])),
								Row(gapPt: 6.0, children: Array([
									Switch(checked: true, onChange: local Function(Boolean is next){ bgEm:emit(value: next); vm:requestRedraw(); }),
									Label(text: 'Background')
								])),
								Row(gapPt: 6.0, children: Array([
									Label(text: 'Language:'),
									SelectDropdown(
										options: langs,
										selectedIndex: 0,
										onSelect: local Function(Int is idx){
											Conditional:if({ idx >= 0 && idx < langs:length() }, {
												langEm:emit(value: langs:get(index: idx));
												vm:requestRedraw();
											});
										}
									)
								])),
								Button(label: 'Undo', onClick: local Function(){ editor:undo(); vm:requestRedraw(); }),
								Button(label: 'Redo', onClick: local Function(){ editor:redo(); vm:requestRedraw(); })
							])
						),
						Panel(
							heightPt: 260.0,
							paddingPt: 2.0,
							child: editorScroll
						),
						cursorLbl
					])
				)
			)
		)
	}
}
