#! Package suitshowcase:view
#! Showcase page for CodeEditorView (syntax highlighting, word wrap) and TreeView.

Class is TextTreePageView{
	replace [String] is namespace: ['suitshowcase', 'view'];

	replace [[String]] is using: [
		['base', 'struct', Array],
		['base', 'signal', BoolEmitter],
		['base', 'signal', TextEmitter],
		['base', 'sew', SewNode],
		['base', 'sew', Column],
		['base', 'sew', Grid],
		['base', 'sew', Row],
		['base', 'fabric', TextStyle],
		['base', 'scrap', Frame],
		['base', 'scrap', Label],
		['base', 'scrap', ScrapButton],
		['base', 'scrap', Switch],
		['base', 'scrap', Popover],
		['base', 'scrap', ScrollView],
		['base', 'scrap', SectionV],
		['base', 'scrap', SectionH],
		['base', 'scrap', 'text', CodeEditorView],
		['base', 'scrap', 'tree', TreeNode],
		['base', 'scrap', 'tree', TreeView],
		['base', 'wardrobe', 'file', [FileDialog, FileTree]],
		['suitshowcase', 'viewmodel', ShowcaseViewModel]
	];

	ShowcaseViewModel is vm: ShowcaseViewModel();
	BoolEmitter is fileDlgOpen: BoolEmitter(initial: false);
	BoolEmitter is fileDlgSaveMode: BoolEmitter(initial: false);
	BoolEmitter is fileDlgDirMode: BoolEmitter(initial: false);
	TextEmitter is fileDlgTitle: TextEmitter(initial: 'Open File');
	FileDialog is fileDlg: FileDialog();

	replace Function is init(ShowcaseViewModel is vm){
		:vm: vm;
	}

	Function of SewNode is build(){
		local CodeEditorView is editor: CodeEditorView(
			text: vm:demoCodeText,
			filePath: TextEmitter(initial: 'Demo.spec'),
			wrap: vm:demoWrap,
			lineNumbers: vm:demoNums,
			monospace: vm:demoMono
		);

		local TreeNode is rootA: TreeNode(
			id: 'spec',
			label: 'Spec Repository',
			expanded: true,
			children: Array([
				TreeNode(
					id: 'lib',
					label: 'spec/lib/base',
					expanded: true,
					children: Array([
						TreeNode(
							id: 'fabric',
							label: 'fabric',
							expanded: true,
							children: Array([
								TreeNode(id: 'color', label: 'Color.spec'),
								TreeNode(id: 'theme', label: 'Theme.spec'),
								TreeNode(id: 'draw', label: 'DrawContext.spec')
							])
						),
						TreeNode(
							id: 'sew',
							label: 'sew',
							expanded: false,
							children: Array([
								TreeNode(id: 'node', label: 'SewNode.spec'),
								TreeNode(id: 'col', label: 'Column.spec'),
								TreeNode(id: 'row', label: 'Row.spec'),
								TreeNode(id: 'nav', label: 'nav/NavStack.spec')
							])
						),
						TreeNode(
							id: 'scrap',
							label: 'scrap',
							expanded: true,
							children: Array([
								TreeNode(id: 'btn', label: 'ScrapButton.spec'),
								TreeNode(id: 'slider', label: 'Slider.spec'),
								TreeNode(id: 'csel', label: 'ColorSelector.spec'),
								TreeNode(id: 'tv', label: 'text/TextView.spec')
							])
						)
					])
				),
				TreeNode(
					id: 'examples',
					label: 'examples',
					expanded: true,
					children: Array([
						TreeNode(
							id: 'specedit',
							label: 'specedit',
							expanded: false,
							children: Array([
								TreeNode(id: 'se_main', label: 'SpecEdit.spec'),
								TreeNode(id: 'se_vm', label: 'EditorViewModel.spec')
							])
						),
						TreeNode(
							id: 'suitshowcase',
							label: 'suitshowcase',
							expanded: true,
							children: Array([
								TreeNode(id: 'ss_main', label: 'SuitShowcase.spec'),
								TreeNode(id: 'ss_view', label: 'ShowcaseView.spec')
							])
						)
					])
				)
			])
		);
		local TreeView is tree: TreeView(
			roots: Array([rootA])
		);

		local FileTree is fileTree: FileTree(
			onOpenFile: local Function(String is path){
				vm:statusText:emit(value: 'FileTree opened: ' . path);
			}
		);

		:fileDlg: FileDialog(
			title: fileDlgTitle:current(),
			open: fileDlgOpen,
			saveMode: fileDlgSaveMode,
			directoryMode: fileDlgDirMode,
			dialogTitle: fileDlgTitle,
			onSelect: local Function(Array of String is paths){
				if({ paths:length() > 0 }, {
					local String is picked: paths:get(index: 0);
					vm:statusText:emit(value: 'Selected: ' . picked);
					if({ fileDlgDirMode:current() }, {
						fileTree:setRootDir(dirPath: picked);
					});
				});
			},
			onCancel: local Function(){
				vm:statusText:emit(value: 'File dialog cancelled');
			}
		);

		local Popover is fixedPopover: Popover(
			anchor: ScrapButton(label: 'Fixed Popover', tooltip: 'Opens a non-resizable draggable Popover card'),
			resizable: false,
			scrollable: false,
			maxWidthPt: 520.0,
			maxHeightPt: 380.0,
			content: Frame(
				title: 'Fixed Popover',
				child: Column(
					gapPt: 6.0,
					children: Array([
						Label(text: 'Drag the top grip to move (fixed size, no scrollbars).'),
						ScrapButton(label: 'Action inside Popover', onClick: local Function(){
							vm:statusText:emit(value: 'Fixed Popover action clicked');
						})
					])
				)
			)
		);

		local Popover is resizablePopover: Popover(
			anchor: ScrapButton(label: 'Resizable Popover', tooltip: 'Opens a resizable, draggable Popover card'),
			resizable: true,
			scrollable: false,
			content: Frame(
				title: 'Resizable Popover',
				child: Column(
					gapPt: 6.0,
					children: Array([
						Label(text: 'Drag the top grip to move, or right/bottom/corner edges to resize.'),
						ScrapButton(label: 'Action inside Resizable Popover', onClick: local Function(){
							vm:statusText:emit(value: 'Resizable Popover action clicked');
						})
					])
				)
			)
		);

		return SectionV(
			children: Array([
				Label(text: 'Advanced', style: TextStyle:H1),
				Frame(
					title: 'CodeEditorView',
					child: SectionV(
						children: Array([
							SectionH(
								children: Array([
									SectionH(children: Array([
										Switch(checked: vm:demoWrap:current(), onToggle: local Function(Boolean is v){ vm:demoWrap:emit(value: v); }),
										Label(text: 'Wrap')
									])),
									SectionH(children: Array([
										Switch(checked: vm:demoNums:current(), onToggle: local Function(Boolean is v){ vm:demoNums:emit(value: v); }),
										Label(text: 'Line Numbers')
									])),
									SectionH(children: Array([
										Switch(checked: vm:demoMono:current(), onToggle: local Function(Boolean is v){ vm:demoMono:emit(value: v); }),
										Label(text: 'Mono')
									]))
								])
							),
							Frame(padPt: 0.0, child: ScrollView(heightPt: 150.0, child: editor))
						])
					)
				),
				Grid(
					columns: 2,
					equalCols: true,
					colGapPt: 10.0,
					children: Array([
						Frame(
							title: 'TreeView',
							child: Frame(padPt: 0.0, child: ScrollView(heightPt: 160.0, child: tree))
						),
						Frame(
							title: 'FileTree',
							child: Frame(padPt: 0.0, child: ScrollView(heightPt: 160.0, child: fileTree))
						)
					])
				),
				Frame(
					title: 'File & Folder Dialogs',
					child: Row(
						gapPt: 10.0,
						children: Array([
							ScrapButton(
								label: 'Select File...',
								tooltip: 'Open standard FileDialog in file mode',
								onClick: local Function(){
									fileDlgDirMode:emit(value: false);
									fileDlgTitle:emit(value: 'Select File');
									fileDlgOpen:emit(value: true);
								}
							),
							ScrapButton(
								label: 'Select Folder...',
								tooltip: 'Open standard FileDialog in folder mode',
								onClick: local Function(){
									fileDlgDirMode:emit(value: true);
									fileDlgTitle:emit(value: 'Select Folder');
									fileDlgOpen:emit(value: true);
								}
							)
						])
					)
				),
				Frame(
					title: 'Popovers (Non-Resizable & Resizable)',
					child: Row(
						gapPt: 10.0,
						children: Array([fixedPopover, resizablePopover])
					)
				)
			])
		);
	}
}
