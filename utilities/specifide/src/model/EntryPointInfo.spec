#! Package specifide:model
#! Describes a runnable Spec entry-point class discovered in the active project.

## Metadata for a runnable entry point shown in the Run toolbar dropdown.
Class is EntryPointInfo{
	replace [String] is namespace: ['specifide', 'model'];

	merge [[String]] is using: [
		['specifide', 'model', AppKind]
	];

	String is filePath: '';
	String is relPath: '';
	String is className: '';
	String is label: '';
	Boolean is isManifestSource: false;
	AppKind is appKind: AppKind:UNKNOWN;
}
