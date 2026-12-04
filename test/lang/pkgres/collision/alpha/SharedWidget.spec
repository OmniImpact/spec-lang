#! Package test:lang:pkgres:collision:alpha
#! Base SharedWidget for cross-namespace same-name inheritance tests.

Class is SharedWidget{
	replace [String] is namespace: ['test', 'lang', 'pkgres', 'collision', 'alpha'];

	String is label: 'alpha';

	replace Function is init(String is label: 'alpha'){
		:label: label;
	}

	Function of String is greet(){
		return 'alpha:' . :label;
	}

	Function of String is tag(){
		return 'base';
	}
}
