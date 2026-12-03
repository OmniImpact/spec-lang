#! Package specdocbrowser:model
#! A single documented symbol (class, enum, method, or field) extracted from a `.spec` file.

Class is DocSymbol{
	replace [String] is namespace: ['specdocbrowser', 'model'];

	merge [[String]] is using: [
		['base', 'struct', Array]
	];

	String is kind: 'method';
	String is name: '';
	String is qualifiedName: '';
	String is signature: '';
	String is docComment: '';
	Int is lineNumber: 0;
	Array of String is paramNames: Array();

	replace Function is init(
		String is kind: 'method',
		String is name: '',
		String is qualifiedName: '',
		String is signature: '',
		String is docComment: '',
		Int is lineNumber: 0,
		Array of String is paramNames: Array()
	){
		:kind: kind;
		:name: name;
		:qualifiedName: qualifiedName;
		:signature: signature;
		:docComment: docComment;
		:lineNumber: lineNumber;
		:paramNames: paramNames;
	}
}
