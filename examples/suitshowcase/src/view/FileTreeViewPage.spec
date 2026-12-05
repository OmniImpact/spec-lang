#! Package suitshowcase:view
#! FileTreeView showcase page: pinned-locations dropdown, lazy directory loading, dirty file markers, and live refresh.

Class of SuitView is FileTreeViewPage{
	replace [String] is namespace: ['suitshowcase', 'view'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'signal', TextEmitter],
		['base', 'stitch', SuitView],
		['base', 'wardrobe', FileTreeView],
		['suitshowcase', 'viewmodel', ShowcaseViewModel]
	];

	held Function of Node is build(ShowcaseViewModel is vm){
		local TextEmitter is statusEm: TextEmitter(initial: 'Select a pinned location or double-click a file.');
		local FileTreeView is ftv: FileTreeView(
			rootDir: 'spec/lib/base/wardrobe',
			minWidthPt: 360.0,
			heightPt: 260.0,
			onSelectFile: local Function(String is path, Boolean is isDir){
				statusEm:emit(value: Conditional:if({ isDir }, { 'Dir: ' }, { 'File: ' }) . path);
			},
			onOpenFile: local Function(String is path){
				statusEm:emit(value: "Opened file: {{path}}");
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
								Button(label: 'base:wardrobe', onClick: {
									ftv:setRootDir(dirPath: 'spec/lib/base/wardrobe');
									statusEm:emit(value: 'Root: spec/lib/base/wardrobe');
								}),
								Button(label: 'base:suit', onClick: {
									ftv:setRootDir(dirPath: 'spec/lib/base/suit2');
									statusEm:emit(value: 'Root: spec/lib/base/suit2');
								}),
								Button(label: 'suitshowcase', onClick: {
									ftv:setRootDir(dirPath: 'examples/suitshowcase');
									statusEm:emit(value: 'Root: examples/suitshowcase');
								}),
								Button(label: 'Mark Dirty', onClick: {
									ftv:setDirtyPaths(paths: Array(['spec/lib/base/wardrobe/TreeView.spec', 'spec/lib/base/wardrobe/FileTreeView.spec']));
									statusEm:emit(value: 'Marked TreeView.spec & FileTreeView.spec dirty');
								}),
								Button(label: 'Refresh', onClick: {
									ftv:refreshOpenNodes();
									statusEm:emit(value: 'Refreshed open nodes');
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
						Label(text: statusEm, muted: true)
					])
				)
			)
		)
	}
}
