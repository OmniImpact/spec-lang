#! Package specifide:model
#! Planned output file (relative path + content) for wizard preview and creation.

## Represents a single file to be generated during project creation.
Form is PlannedFile{
	replace [String] is namespace: ['specifide', 'model'];

	String is relPath: '';
	String is content: '';
}
