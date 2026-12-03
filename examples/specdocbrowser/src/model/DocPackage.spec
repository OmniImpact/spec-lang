#! Package specdocbrowser:model
#! Aggregated package entry grouping `README.md`, `DOCS.md`, and `.spec` files.

Class is DocPackage{
	replace [String] is namespace: ['specdocbrowser', 'model'];

	merge [[String]] is using: [
		['base', 'struct', Array]
	];

	String is name: '';
	String is dirPath: '';
	String is readmePath: '';
	String is docsPath: '';
	Array of String is specFiles: Array();
	Array of String is linkedDocs: Array();

	replace Function is init(
		String is name: '',
		String is dirPath: '',
		String is readmePath: '',
		String is docsPath: '',
		Array of String is specFiles: Array(),
		Array of String is linkedDocs: Array()
	){
		:name: name;
		:dirPath: dirPath;
		:readmePath: readmePath;
		:docsPath: docsPath;
		:specFiles: specFiles;
		:linkedDocs: linkedDocs;
	}
}
