#! Package test:lang:pkgres:collision:beta
#! Derived SharedWidget extending alpha:SharedWidget with the same bare class name.

Class of SharedWidget is SharedWidget{
	replace [String] is namespace: ['test', 'lang', 'pkgres', 'collision', 'beta'];

	merge [[String]] is using: [
		['test', 'lang', 'pkgres', 'collision', 'alpha', SharedWidget]
	];

	Int is count: 0;

	replace Function is init(String is label: 'beta', Int is count: 0){
		:label: label;
		:count: count;
	}

	Function of String is summary(){
		return :greet() . ':' . (:count as String);
	}

	replace Function of String is tag(){
		return 'beta';
	}
}
