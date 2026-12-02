#! Package suitshowcase:view
#! FileTreeView showcase page: pinned-locations dropdown, lazy directory loading, dirty file markers, and live refresh.

Class is FileTreeViewPage{
	replace [String] is namespace: ['suitshowcase', 'view'];

	merge [[String]] is using: [
		['base', 'sys', as Conditional()],
		['base', 'struct', Array],
		['base', 'suit', 'layout', [Node, Row, Column, FlowH, Padding]],
		['base', 'scrap', [Label, Button, Switch, ScrollView]],
		['base', 'wardrobe', FileTreeView],
		['suitshowcase', 'viewmodel', ShowcaseViewModel]
	];

	held Function of Node is build(ShowcaseViewModel is vm){
		local Label is statusLbl: Label(text: 'Select a pinned location or double-click a file.', muted: true);
		local FileTreeView is ftv: FileTreeView(
			rootDir: 'spec/lib/base/wardrobe',
			minWidthPt: 360.0,
			heightPt: 260.0,
			onSelectFile: local Function(String is path, Boolean is isDir){
				statusLbl:setText(next: Conditional:if({ isDir }, { 'Dir: ' }, { 'File: ' }) . path);
				vm:requestRedraw();
			},
			onOpenFile: local Function(String is path){
				statusLbl:setText(next: 'Opened file: ' . path);
				vm:requestRedraw();
			}
		);

		ScrollView(
			showEndCaps: true,
			showJumpButtons: true,
			child: Padding(
				all: 12.0,
				child: Column(
					gapPt: 12.0,
					children: Array([
						Label(text: 'FileTreeView', sizeMultiplier: 1.25, bold: true),
						Label(text: 'Ported Wardrobe FileTree: pinned-locations dropdown, lazy directory loading, dirty-file markers (•), and refreshOpenNodes().', muted: true),
						FlowH(
							mainGapPt: 8.0,
							crossGapPt: 6.0,
							children: Array([
								Button(label: 'base:wardrobe', onClick: local Function(){
									ftv:setRootDir(dirPath: 'spec/lib/base/wardrobe');
									statusLbl:setText(next: 'Root: spec/lib/base/wardrobe');
									vm:requestRedraw();
								}),
								Button(label: 'base:suit', onClick: local Function(){
									ftv:setRootDir(dirPath: 'spec/lib/base/suit2');
									statusLbl:setText(next: 'Root: spec/lib/base/suit2');
									vm:requestRedraw();
								}),
								Button(label: 'suitshowcase', onClick: local Function(){
									ftv:setRootDir(dirPath: 'examples/suitshowcase');
									statusLbl:setText(next: 'Root: examples/suitshowcase');
									vm:requestRedraw();
								}),
								Button(label: 'Mark Dirty', onClick: local Function(){
									ftv:setDirtyPaths(paths: Array(['spec/lib/base/wardrobe/TreeView.spec', 'spec/lib/base/wardrobe/FileTreeView.spec']));
									statusLbl:setText(next: 'Marked TreeView.spec & FileTreeView.spec dirty');
									vm:requestRedraw();
								}),
								Button(label: 'Refresh', onClick: local Function(){
									ftv:refreshOpenNodes();
									statusLbl:setText(next: 'Refreshed open nodes');
									vm:requestRedraw();
								}),
								Row(gapPt: 6.0, children: Array([
									Switch(checked: false, onChange: local Function(Boolean is next){
										ftv:setShowHidden(next: next);
										vm:requestRedraw();
									}),
									Label(text: 'Show Hidden')
								]))
							])
						),
						ftv,
						statusLbl
					])
				)
			)
		)
	}
}
