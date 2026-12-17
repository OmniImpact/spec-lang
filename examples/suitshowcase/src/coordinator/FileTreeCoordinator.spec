#! Package suitshowcase:coordinator
#! Sub-Coordinator owning the FileTreeView gallery page state.

Class of IFileTreeCoordinator is FileTreeCoordinator{
	replace [String] is namespace: ['suitshowcase', 'coordinator'];

	merge [[String]] is using: [
		['base', 'struct', Array],
		['base', 'signal', TextEmitter],
		['suitshowcase', 'coordinator', 'interfaces', IFileTreeCoordinator]
	];

	Function is onRedraw: local Function(){};

	local TextEmitter is statusEm: (initial: 'Select a pinned location or double-click a file.');

	replace Function of TextEmitter is statusText(){ return statusEm; }

	replace Function of Array of String is sampleDirtyPaths(){
		return Array(['spec/lib/base/wardrobe/TreeView.spec', 'spec/lib/base/wardrobe/FileTreeView.spec']);
	}

	replace Function is onSelectFile(String is path, Boolean is isDir){
		local String is prefix: if({ isDir }, { 'Dir: ' }, { 'File: ' });
		statusEm:emit(value: "{{prefix}}{{path}}");
	}

	replace Function is onOpenFile(String is path){
		statusEm:emit(value: "Opened file: {{path}}");
	}

	replace Function is onRootChanged(String is dirPath){
		statusEm:emit(value: "Root: {{dirPath}}");
	}

	replace Function is onMarkedDirty(){
		statusEm:emit(value: 'Marked TreeView.spec & FileTreeView.spec dirty');
	}

	replace Function is onRefreshed(){
		statusEm:emit(value: 'Refreshed open nodes');
	}

	replace Function is onShowHiddenChanged(){
		onRedraw();
	}
}
