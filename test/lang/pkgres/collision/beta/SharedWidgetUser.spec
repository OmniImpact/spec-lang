#! Package test:lang:pkgres:collision:beta
#! Consumer of beta:SharedWidget (which inherits from alpha:SharedWidget).

Class is SharedWidgetUser{
	replace [String] is namespace: ['test', 'lang', 'pkgres', 'collision', 'beta'];

	merge [[String]] is using: [
		['test', 'lang', 'pkgres', 'collision', 'beta', SharedWidget]
	];

	Function of String is runSummary(){
		local SharedWidget is w: SharedWidget(label: 'stitch', count: 7);
		return w:summary();
	}

	Function of String is runTag(){
		local SharedWidget is w: SharedWidget(label: 'stitch', count: 7);
		return w:tag();
	}
}
