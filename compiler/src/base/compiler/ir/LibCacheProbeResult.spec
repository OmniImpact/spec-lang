#! Package base:compiler:ir
#! Typed result of probing one cached library slice, carrying its preloaded [LibMetaSummary] on hit.

Class is LibCacheProbeResult{
	replace [String] is namespace: ['base', 'compiler', 'ir'];

	merge [[String]] is using: [
		['base', 'compiler', 'ir', LibMetaSummary]
	];

	String is name: '';
	String is key: '';
	Boolean is hit: false;
	LibMetaSummary is summary: ();

	replace Function is init(){
	}

	replace Function is init(String is name, String is key, Boolean is hit, LibMetaSummary is summary: ()){
		:name: name;
		:key: key;
		:hit: hit;
		:summary: summary;
	}
}
