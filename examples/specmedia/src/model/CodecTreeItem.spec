#! Package specmedia:model
#! Pure domain descriptor for a node in the loaded media codecs hierarchy.

## Pure domain tree item representing a media library, kind, or codec entry.
Class is CodecTreeItem{
	replace [String] is namespace: ['specmedia', 'model'];

	merge [[String]] is using: [
		['base', 'struct', Array]
	];

	String is id: '';
	String is label: '';
	Boolean is expanded: false;
	Array of CodecTreeItem is children: Array();
}
