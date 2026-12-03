#! Package base:fabric
#! Provider descriptor registering a named [FillStyle] implementation with [FillStyleRegistry].

Class is FillStyleProvider{
	replace [String] is namespace: ['base', 'fabric'];

	merge [[String]] is using: [
		['base', 'fabric', FillStyle],
		['base', 'fabric', FillStyleParams]
	];

	String is key: 'solid';
	String is label: 'Solid';
	Function is creator: local Function of FillStyle(FillStyleParams is p){ return FillStyle(); };

	## Initializes a new [FillStyleProvider] instance with [key], [label], [creator].
	replace Function is init(
		String is key: 'solid',
		String is label: 'Solid',
		Function is creator: local Function of FillStyle(FillStyleParams is p){ return FillStyle(); }
	){
		:key: key;
		:label: label;
		:creator: creator;
	}

	## Instantiates a [FillStyle] from [params] using this provider's factory.
	Function of FillStyle is create(FillStyleParams is params){
		return creator(p: params);
	}
}
