#! Package base:media
#! Internal mutex-guarded state for [MediaRegistry].

Class is MediaRegistryState{
	replace [String] is namespace: ['base', 'media'];

	merge [[String]] is using: [
		['base', 'media', MediaBackend]
	];

	[MediaBackend] is backends: [];
	String is libsDir: '';
	Boolean is libsExtracted: false;
}
