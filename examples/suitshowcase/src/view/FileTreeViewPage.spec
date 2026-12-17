#! Package suitshowcase:view
#! FileTreeView showcase page: pinned-locations dropdown, lazy directory loading, dirty file markers, and live refresh.

Class of SuitView is FileTreeViewPage{
	replace [String] is namespace: ['suitshowcase', 'view'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'stitch', SuitView],
		['base', 'wardrobe', FileTreeView],
		['suitshowcase', 'coordinator', 'interfaces', IFileTreeCoordinator]
	];

	held Function of Node is build(IFileTreeCoordinator is coord){
		local FileTreeView is ftv: (
			rootDir: 'spec/lib/base/wardrobe',
			minWidthPt: 360.0,
			heightPt: 260.0,
			onSelectFile: coord:onSelectFile,
			onOpenFile: coord:onOpenFile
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
									coord:onRootChanged(dirPath: 'spec/lib/base/wardrobe');
								}),
								Button(label: 'base:suit', onClick: {
									ftv:setRootDir(dirPath: 'spec/lib/base/suit');
									coord:onRootChanged(dirPath: 'spec/lib/base/suit');
								}),
								Button(label: 'suitshowcase', onClick: {
									ftv:setRootDir(dirPath: 'examples/suitshowcase');
									coord:onRootChanged(dirPath: 'examples/suitshowcase');
								}),
								Button(label: 'Mark Dirty', onClick: {
									ftv:setDirtyPaths(paths: coord:sampleDirtyPaths());
									coord:onMarkedDirty();
								}),
								Button(label: 'Refresh', onClick: {
									ftv:refreshOpenNodes();
									coord:onRefreshed();
								}),
								Row(gapPt: 6.0, children: Array([
									Switch(checked: false, onChange: local Function(Boolean is next){
										ftv:setShowHidden(next: next);
										coord:onShowHiddenChanged();
									}),
									Label(text: 'Show Hidden')
								]))
							])
						),
						ftv,
						Label(text: coord:statusText(), muted: true)
					])
				)
			)
		)
	}
}
