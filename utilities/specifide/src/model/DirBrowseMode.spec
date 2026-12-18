#! Package specifide:model
#! Enum identifying which action opened the shared file/directory picker dialog.

## Target slot for the shared [FileDialog] in `specifide`.
Enum is DirBrowseMode{
	replace [String] is namespace: ['specifide', 'model'];

	OPEN_PROJECT,
	WIZARD_DIR,
	CUSTOM_STDLIB,
	SPECLINT,
	SPECUNIT,
	SPECBUILD,
	SPEC_SOURCE
}
