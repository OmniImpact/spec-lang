#! Package base:compiler:ir
#! Typed work item for parallel library cache key probing.

Class is LibCacheProbeJob{
	replace [String] is namespace: ['base', 'compiler', 'ir'];

	String is name: '';
	String is layout: '';
	[String] is paths: [];

	replace Function is init(){
	}

	replace Function is init(String is name, String is layout, [String] is paths){
		:name: name;
		:layout: layout;
		:paths: paths;
	}
}
